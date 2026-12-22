"""Moteur des meubles (commun/meuble*.py) : des règles, vérifiées sur un petit meuble inventé."""
import json
import re

import pytest

from commun import meuble_controles as controles
from commun.meuble import (Charge, Cotes, Meuble, Planche, Porte, Tiroir, calepiner, chiffrage, debit, hors_tout, pieces,
                           poids, volumes)
from commun.meuble_dessins import trois_vues
from commun.meuble_pages import vue_3d, vue_controles
from tests.outils import RACINE

PANNEAU = dict(nom="Tablette 100 × 40", court="chêne 18", L=100, l=40, ep=1.8, prix=20, ref="x", mag="a", statut="relevé", url=None,
               matiere="chene", bois=True)


def petit(largeur=60, **plus):
    """Un caisson de 60 × 30 × 40, une étagère, une porte (charnières à y = 0) et un tiroir au-dessus d'elle."""
    e, y1 = 1.8, largeur - 1.8
    p = lambda nom, piece, x, y, z, fil, **k: Planche(piece, nom, "M", x, y, z, fil, "caisson", "C", **k)  # noqa: E731
    champs = dict(
        planches=[p("côté g", "Côté", (0, 30), (0, e), (0, 40), "z"), p("côté d", "Côté", (0, 30), (y1, largeur), (0, 40), "z"),
                  p("étagère", "Étagère", (0, 30), (e, y1), (18, 18 + e), "y"),
                  p("porte", "Porte", (30, 31.8), (0, largeur), (0, 18), "z", mobile="porte"),
                  p("tiroir", "Façade", (30, 31.8), (0, largeur), (20, 40), "y", mobile="tiroir")],
        mobiles=[Porte("porte", 30.9, -0.9, 1), Tiroir("tiroir", 25)], panneaux={"C": PANNEAU},
        magasins={"a": dict(nom="A", url="")}, groupes={"caisson": ("A", "Caisson")})
    return Meuble("Petit", "fabriqué", **(champs | plus))


def titres(alertes, niveau):
    return [a.titre for a in alertes if a.niveau == niveau]


def test_debit_deduit_des_boites():
    m = petit()
    lignes = debit(m, pieces(m))
    assert [(d["rep"], d["nom"], d["n"], d["L"], d["l"], d["ep"]) for d in lignes] == [
        ("A1", "Côté", 2, 40, 30, 1.8), ("A2", "Étagère", 1, 56.4, 30, 1.8), ("A3", "Porte", 1, 18, 60, 1.8),
        ("A4", "Façade", 1, 60, 20, 1.8)]
    assert poids(m) == pytest.approx(sum(d["n"] * d["L"] * d["l"] * d["ep"] * 0.7 for d in lignes) / 1000)
    assert hors_tout(m.planches) == (31.8, 60, 40)


def test_la_fiche_refuse_les_fautes_de_frappe():
    with pytest.raises(ValueError, match="nature"):
        Meuble("x", "bricolé", [])
    p = petit().planches
    with pytest.raises(ValueError, match="même nom"):
        petit(planches=p + p[:1])
    with pytest.raises(ValueError, match="non déclaré"):
        petit(mobiles=[])
    with pytest.raises(ValueError, match="origine"):
        Cotes()("Largeur", 60, "au pif")


def test_calepinage_sans_perte_ni_debordement():
    lst = [(f"A{i}", lg, lr) for i, (lg, lr) in enumerate([(60, 20), (45, 20), (39, 12), (90, 38), (10, 5), (55, 19)])]
    poses = []
    for pan in calepiner(lst, PANNEAU, 0.3):
        for b in pan["bandes"]:
            assert b["y"] >= 0 and b["y"] + b["w"] <= PANNEAU["l"] + 1e-6
            fin = 0
            for rep, lg, lr, x in b["poses"]:
                assert x >= fin and x + lg <= PANNEAU["L"] + 1e-6 and lr <= b["w"]
                fin = x + lg
                poses.append((rep, lg, lr))
    assert sorted(poses) == sorted(lst)


def test_piece_trop_grande():
    m = petit(largeur=120)
    ch = chiffrage(m)                                        # ne s'arrête pas : la page doit pouvoir le dire
    assert {p["planche"] for p in ch["refusees"]} == {"étagère", "tiroir", "porte"}   # la porte : 120 en travers du fil
    bloquants = titres(controles.controler(m), "bloquant")
    assert any(t.startswith("Étagère (A2) : ne tient pas") for t in bloquants)
    assert not titres(controles.panneaux(petit(largeur=39), chiffrage(petit(largeur=39))), "bloquant")


def test_pieces_qui_se_traversent():
    p = petit().planches
    m = petit(planches=p + [Planche("Cale", "cale", "M", (5, 8), (10, 20), (17, 19), panneau="C", groupe="caisson")])
    assert controles.chevauchements(petit()) == []
    assert controles.chevauchements(m) == [("étagère", "cale")]
    assert "étagère et cale se traversent" in titres(controles.controler(m), "bloquant")


def test_ouverture_contre_un_mur():
    m = petit()
    mur = lambda y, **k: controles.Obstacle("mur", (0, 200), (y - 5, y), (0, 250), **k)  # noqa: E731
    assert not [a for a in controles.ouvertures(m, []) if a.titre.startswith("porte")]
    # loin : rien ; à 8 cm : au-delà de 90°, à vérifier ; un voisin en face, trop près : bloquant
    assert controles.angle_libre(m, "porte", [mur(-90)]) == 110
    assert 90 <= controles.angle_libre(m, "porte", [mur(-8)]) < 110
    (a,) = [a for a in controles.ouvertures(m, [mur(-8)]) if a.titre.startswith("porte")]
    assert a.niveau == "verifier"
    voisin = controles.Obstacle("canapé", (50, 100), (0, 60), (0, 40))
    graves = titres(controles.ouvertures(m, [voisin]), "bloquant")
    assert [t.split(" :")[0] for t in graves] == ["porte", "tiroir"]
    parfois = controles.Obstacle("table", (50, 100), (0, 60), (0, 40), quand="table ouverte")
    assert not titres(controles.ouvertures(m, [parfois]), "bloquant")


def avec_butee(x, saillie=3.8, mur=-8):
    """La porte s'ouvre vers y < 0 ; un mur à y = `mur`, et une butée posée dessus à `x`."""
    p = petit().planches
    m = petit(planches=p + [Planche("Butée", "butée", "mur", (x - 2, x + 2), (mur, mur + saillie), (5, 10), matiere="noir",
                                    butee="porte")])
    alertes = controles.ouvertures(m, [controles.Obstacle("mur", (0, 200), (mur - 5, mur), (0, 250))])
    return m, next(a for a in alertes if a.titre.startswith("porte"))


def test_butee_de_porte():
    m, a = avec_butee(71)                                             # aux deux tiers d'une porte de 60
    sans = controles.angle_libre(petit(), "porte", [controles.Obstacle("mur", (0, 200), (-13, -8), (0, 250))])
    assert 90 <= controles.arret(m, "porte") < sans and a.niveau == "ok"
    assert hors_tout(m.planches) == hors_tout(petit().planches)       # posée au mur : hors du meuble
    assert "butée" in [p.nom for p in volumes(m)]                     # mais dessinée
    assert avec_butee(71, saillie=0.2)[1].niveau == "verifier"        # trop courte : la porte passe trop près du mur
    assert avec_butee(71, saillie=7.5)[1].niveau == "bloquant"        # trop longue : moins de 90°
    assert avec_butee(45, saillie=6)[1].niveau == "verifier"          # trop près de l'axe : elle ferait levier
    with pytest.raises(ValueError, match="non déclaré"):
        petit(planches=petit().planches + [Planche("Butée", "b", "", (0, 1), (0, 1), (0, 1), butee="autre")])


def test_fleche_selon_la_formule():
    m = petit()
    p = next(p for p in m.planches if p.nom == "étagère")
    inst, fin = controles.fleche(m, p, 20)
    # 5 q L⁴ / (384 E I) : q = 196,2 N / 564 mm, E = 10 000 MPa, I = 300 × 18³ / 12
    assert inst * 10 == pytest.approx(5 * (196.2 / 564) * 564 ** 4 / (384 * 10000 * 300 * 18 ** 3 / 12))
    assert fin == pytest.approx(inst * 1.6)
    assert controles.fleche(m, p, 40)[0] == pytest.approx(2 * inst)
    niveaux = [controles.fleches(petit(charges=[Charge("Étagère", kg, "essai")]))[0].niveau for kg in (10, 100, 200, 500)]
    assert niveaux == sorted(niveaux, key=["ok", "conseil", "verifier", "bloquant"].index) and niveaux[-1] == "bloquant"


def test_cote_critique_supposee():
    c = Cotes()
    assert c("Niche", 60, "supposée", "à mesurer", critique=True) == 60
    c("Vis", 4, "supposée")
    assert titres(controles.cotes_supposees(petit(cotes=c)), "verifier") == ["Niche : 60, supposé"]


def test_portes_et_tiroirs_ouverts():
    m = petit(position=(100, 200))
    ferme, ouvert = ({p.nom: p for p in volumes(m, o)} for o in ((), ("porte", "tiroir")))
    p, t = ouvert["porte (ouverte)"], ouvert["tiroir (sorti)"]
    assert (p.x0, p.x1, p.y0, p.y1) == (131.8, 191.8, 198.2, 200)      # à 90°, devant la façade, du côté des charnières
    assert t.x0 == ferme["tiroir"].x0 + 25 and (t.y0, t.y1) == (ferme["tiroir"].y0, ferme["tiroir"].y1)


def test_meuble_possede_sans_rien_de_plus():
    """Le cas le plus simple : un nom, une nature, une boîte."""
    m = Meuble("Commode", "possédé", [Planche("Commode", "commode", "", (0, 48), (0, 80), (0, 78), matiere="melamine")])
    assert pieces(m) == [] and chiffrage(m)["total"] == 0
    assert not titres(controles.controler(m), "bloquant")
    vues = trois_vues(m)
    assert set(vues) == {"face", "profil", "dessus"} and ">80<" in vues["face"] and ">48<" in vues["profil"]
    assert vue_3d(m, "Commode").elements and vue_controles(m, controles.controler(m)).elements


def test_l_exemple_du_guide_fonctionne():
    guide = (RACINE / "docs/meubles.md").read_text(encoding="utf-8")
    (code,) = re.findall(r"```python\n(.*?)```", guide, re.S)
    ns = {}
    exec(code, ns)
    m = ns["modifiee"]
    assert [(d["nom"], d["L"], d["l"]) for d in debit(m, pieces(m))] == [("Dessus", 80, 40)] and chiffrage(m)["total"] == 50
    assert not titres(controles.controler(m), "bloquant")


def test_modele_3d_porte_les_memes_boites():
    m = petit()
    (e,) = vue_3d(m, "Petit", "10 € </script>").elements
    (texte,) = re.findall(r'<script type="application/json">(.*?)</script>', e.scene, re.S)
    modele = json.loads(texte)["modele"]
    assert [(p["n"], p["b"]) for p in modele["planches"]] == [(p.nom, [v for axe in p.bornes for v in axe]) for p in m.planches]
    assert [x["n"] for x in modele["mobiles"]] == ["porte", "tiroir"]
    assert "€ </script>" not in e.scene
