"""Moteur des meubles (commun/meuble*.py) : des règles, vérifiées sur un petit meuble inventé."""
import json
import re

import pytest

from commun import meuble_controles as controles
from commun.meuble import (Charge, Cotes, Coulissante, Meuble, Planche, Porte, Tiroir, calepiner, chiffrage, debit, hors_tout, pieces,
                           poids, volumes)
from commun.meuble_dessins import iso_svg, trois_vues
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


def test_fleche_sur_plusieurs_appuis():
    """Une travée seule redonne la formule ; la continuité raidit ; un bout qui dépasse compte, et peut être le pire."""
    seule = lambda q, lg: 5 * q * lg ** 4 / 384  # noqa: E731
    ((simple, ref, _),) = controles.fleche_appuis(1, 0.2, 550, 550)
    assert (simple, ref) == (pytest.approx(seule(0.2, 550)), 550)
    ((deux, *_),) = controles.fleche_appuis(1, 0.2, 1100, 550)               # une travée sur deux chargée : 0,70 de la simple
    assert deux == pytest.approx(0.70 * simple, rel=0.02)
    (milieu, *_), (bout, ref, ou) = controles.fleche_appuis(1, 0.2, 790, 550)   # une travée et deux bouts de 120
    assert milieu == pytest.approx(simple) and ref == 240 and "bout" in ou
    # bout chargé seul : q a³ (4 L + 3 a) / 24 ; la travée chargée le relève, elle ne compte pas ; l'autre bout l'abaisse
    assert bout == pytest.approx(0.2 * 120 ** 3 * (4 * 550 + 3 * 120) / 24 + 0.2 * 120 ** 2 / 2 * 550 / 6 * 120)
    (milieu, r1, _), (bout, r2, _) = controles.fleche_appuis(1, 0.2, 1500, 550)          # deux travées, deux bouts de 200
    assert bout / r2 > milieu / r1


def test_charge_avec_ou_sans_portee():
    longue = [Planche("Étagère", "longue", "", (0, 30), (0, 100), (0, 1.8), "y", "caisson", "C")]
    fl = lambda **k: controles.fleches(petit(planches=longue, mobiles=[], charges=[Charge("Étagère", 20, "livres", **k)]))[0]  # noqa: E731
    assert "l/" in fl().detail and "Portée de 100," in fl().detail             # sans portée : toute la longueur
    assert "appuis tous les 40" in fl(portee=40).detail and fl(portee=40).niveau == "ok" != fl().niveau
    assert fl(portee=100) == fl()                                             # portée entière : le même calcul


def test_piece_entaillee():
    """La boîte se coupe et s'achète ; les morceaux se dessinent, d'un seul tenant, et laissent passer le montant."""
    entaillee = lambda **k: Planche("Tablette", "T1", "", (0, 30), (0, 60), (20, 21.8), "y", "caisson", "C", **k)  # noqa: E731
    morceaux = (((5, 30), (0, 60), (20, 21.8)), ((0, 5), (0, 28), (20, 21.8)), ((0, 5), (32, 60), (20, 21.8)))
    montant = Planche("Montant", "montant", "", (0, 5), (28, 32), (0, 40), "z", matiere="noir")
    pleine, creuse = (petit(planches=[entaillee(**k), montant], mobiles=[]) for k in ({}, dict(morceaux=morceaux)))
    assert controles.chevauchements(pleine) == [("T1", "montant")] and controles.chevauchements(creuse) == []
    assert pieces(pleine) == pieces(creuse) and hors_tout(pleine.planches) == hors_tout(creuse.planches)
    vols = volumes(creuse)
    assert len(vols) == 4 and {v.groupe for v in vols} == {"T1", ""} and len(volumes(pleine)) == 2
    mur = controles.Obstacle("tuyau", (0, 4), (29, 31), (0, 60))
    assert "T1" not in controles.volumes(creuse, [mur])[-1].detail and "T1" in controles.volumes(pleine, [mur])[-1].detail
    with pytest.raises(ValueError, match="hors de sa pièce"):
        petit(planches=[entaillee(morceaux=(((0, 31), (0, 60), (20, 21.8)),))], mobiles=[])


def test_rond_et_repere_choisi():
    rond = lambda n, y1: Planche("Cheville", n, "", (0, 1), (0, y1), (0, 1), "y", "caisson", "C", forme="cyl_y", repere="C",  # noqa: E731
                                 morceaux=(((0, 1), (0, 2), (0, 1)), ((0, 1), (4, y1), (0, 1))))
    m = petit(planches=[rond("c1", 7), rond("c2", 7)], mobiles=[])
    assert [(d["rep"], d["n"]) for d in debit(m, pieces(m))] == [("C", 2)]
    assert {(v.forme, v.groupe) for v in volumes(m)} == {("cyl_y", "")} and len(volumes(m)) == 4
    with pytest.raises(ValueError, match="repère C"):
        pieces(petit(planches=[rond("c1", 7), rond("c2", 8)], mobiles=[]))


def test_porte_coulissante():
    p = lambda nom, x, y: Planche("Porte", nom, "", x, y, (0, 20), "z", "caisson", "C", mobile=nom)  # noqa: E731
    deux = [p("porte g", (30, 31), (0, 32)), p("porte d", (31.5, 32.5), (28, 60))]
    m = petit(planches=petit().planches[:3] + deux, mobiles=[Coulissante("porte g", 28), Coulissante("porte d", -28)])
    alertes = controles.ouvertures(m, [])
    assert not titres(alertes, "bloquant") and controles.conflits(m) == []       # deux rails : elles se croisent sans se toucher
    assert chiffrage(m)["c"]["portes"] == 2 and chiffrage(m)["c"]["tiroirs"] == 0
    ouverte = next(v for v in volumes(m, ["porte d"]) if v.nom.startswith("porte d"))
    assert (ouverte.y0, ouverte.y1, ouverte.x0) == (0, 32, 31.5) and "ouverte" in ouverte.nom
    (t,) = titres(controles.ouvertures(m, [controles.Obstacle("tuyau", (31, 33), (10, 12), (0, 9))]), "bloquant")
    assert t.startswith("porte d : s'arrête à 15,7 cm sur 28, contre : tuyau")
    memes = petit(planches=petit().planches[:3] + [deux[0], p("porte d", (30, 31), (32.5, 58.2))],
                  mobiles=[Coulissante("porte g", 28), Coulissante("porte d", -28)])
    assert titres(controles.ouvertures(memes, []), "bloquant")                   # même rail : l'une arrête l'autre


def avec_bac(y=(10, 50), **k):
    bac = Planche("Bac", "bac", "", (2, 28), y, (1, 12), matiere="noir", mobile="bac")
    return petit(planches=petit().planches + [bac],
                 mobiles=[Porte("porte", 30.9, -0.9, 1), Tiroir("tiroir", 25), Tiroir("bac", 40, **k)])


def test_bac_derriere_une_porte():
    """La porte s'ouvre d'abord ; le bac sort si elle s'ouvre assez, et passe à côté d'elle."""
    mur = lambda y, **k: controles.Obstacle("mur", (0, 200), (y - 5, y), (0, 250), **k)  # noqa: E731
    bac = lambda m, *o: [a for a in controles.ouvertures(m, o) if "bac" in a.titre + a.detail]  # noqa: E731
    assert [a.niveau for a in bac(avec_bac())] == ["bloquant", "conseil"]         # sans `derriere` : il bute sur la porte fermée
    m = avec_bac(derriere="porte")
    assert bac(m) == [] and ("porte", "bac") not in controles.conflits(m)
    table = lambda **k: controles.Obstacle("table", (45, 90), (-5, 70), (13, 17), **k)  # noqa: E731
    (a,) = bac(m, table())                                                       # la porte s'ouvre à peine ; le bac passe dessous
    assert a.niveau == "bloquant" and "porte ouverte à" in a.titre
    (a,) = bac(m, table(quand="vantail ouvert"))
    assert a.niveau == "conseil" and a.titre.startswith("Vantail ouvert")
    assert bac(avec_bac((-0.5, 40), derriere="porte"), mur(-1.5))                 # porte à 90° au plus : ce bac la frôle
    with pytest.raises(ValueError, match="derrière une porte non déclarée"):
        avec_bac(derriere="trappe")


def test_planche_de_biais():
    """Un panneau de 20 posé à 45° dans l'angle : le débit ne change pas, les croisements suivent sa vraie place."""
    biais = lambda angle, **k: Planche("Panneau", "panneau", "", (4, 24), (13, 14.8), (0, 30), "z", "caisson", "C", angle=angle, **k)  # noqa: E731
    droit, tourne = (petit(planches=[biais(a)], mobiles=[]) for a in (0, 45))
    assert pieces(droit) == pieces(tourne) and hors_tout(droit.planches) == (20, 1.8, 30)
    assert hors_tout(tourne.planches) == (pytest.approx(21.8 / 2 ** 0.5, abs=0.01),) * 2 + (30,)
    coin = lambda x, y: Planche("Cale", "cale", "", (x, x + 2), (y, y + 2), (0, 5), "z", matiere="noir")  # noqa: E731
    croise = lambda p, x, y: controles.chevauchements(petit(planches=[p, coin(x, y)], mobiles=[]))  # noqa: E731
    assert croise(biais(45), 19, 18) and not croise(biais(0), 19, 18)            # au bout tourné vers +x et +y
    assert not croise(biais(45), 8, 18) and not croise(biais(-45), 19, 18)       # dans l'emprise, mais à côté du panneau
    mur = lambda x, y: [controles.Obstacle("mur", (x, x + 2), (y, y + 2), (0, 30))]  # noqa: E731
    assert titres(controles.volumes(tourne, mur(19, 18)), "bloquant") and not titres(controles.volumes(tourne, mur(8, 18)), "bloquant")
    (v,) = volumes(tourne)
    assert v.angle == 45 and (v.x0, v.x1) == (4, 24)
    demi = volumes(petit(planches=[biais(90, morceaux=(((4, 14), (13, 14.8), (0, 30)),))], mobiles=[]))[0]
    xs, ys = zip(*demi.coins)
    assert [round(k, 2) for k in (min(xs), max(xs), min(ys), max(ys))] == [13.1, 14.9, 3.9, 13.9]   # le morceau suit la planche
    assert iso_svg(volumes(petit(planches=[biais(30)], mobiles=[])), "biais").count("<polygon") == 3 and trois_vues(tourne)
    with pytest.raises(ValueError, match="de biais"):
        petit(planches=[biais(45, mobile="porte")], mobiles=[Porte("porte", 0, 0, 1)])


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


def test_piece_entaillee_et_rond_dans_la_3d():
    m = Meuble("Essai", "possédé", [
        Planche("Joue", "joue", "", (0, 10), (0, 20), (0, 30), matiere="melamine",
                morceaux=(((0, 10), (0, 20), (0, 15)), ((0, 5), (0, 20), (15, 30)))),
        Planche("Tube", "tube", "", (0, 4), (0, 50), (40, 44), matiere="melamine", forme="cyl_y")])
    scene = vue_3d(m, "Essai").elements[0].scene
    assert '"s":[[0,10,0,20,0,15],[0,5,0,20,15,30]]' in scene and '"c":"y"' in scene


def test_modele_3d_porte_les_memes_boites():
    m = petit()
    (e,) = vue_3d(m, "Petit", "10 € </script>").elements
    (texte,) = re.findall(r'<script type="application/json">(.*?)</script>', e.scene, re.S)
    modele = json.loads(texte)["modele"]
    assert [(p["n"], p["b"]) for p in modele["planches"]] == [(p.nom, [v for axe in p.bornes for v in axe]) for p in m.planches]
    assert [x["n"] for x in modele["mobiles"]] == ["porte", "tiroir"]
    assert "€ </script>" not in e.scene


def test_biais_coulissante_et_bac_dans_la_3d():
    m = petit(planches=[Planche("Panneau", "panneau", "", (4, 24), (13, 14.8), (0, 30), "z", "caisson", "C", angle=45),
                        Planche("Porte", "porte", "", (30, 31), (0, 32), (0, 20), "z", "caisson", "C", mobile="porte"),
                        Planche("Bac", "bac", "", (2, 28), (34, 50), (1, 12), matiere="noir", mobile="bac")],
              mobiles=[Coulissante("porte", 28), Tiroir("bac", 30, derriere="porte")])
    scene = vue_3d(m, "Petit").elements[0].scene
    modele = json.loads(re.search(r"<script[^>]*>(.*?)</script>", scene, re.S).group(1))["modele"]
    assert modele["planches"][0]["a"] == 45 and "a" not in modele["planches"][1]
    assert modele["mobiles"] == [{"n": "porte", "course": [0, 28]}, {"n": "bac", "course": 30, "apres": 0}]


def _sur_pieds(xs, **pied):
    ps = [Planche("Caisse", "caisse", "", (0, 60), (0, 80), (15, 80), matiere="melamine")]
    ps += [Planche("Pied", f"pied {x} {y}", "", (x - 1, x + 1), (y - 1, y + 1), (0, 15), matiere="noir") for x in xs for y in (6, 74)]
    ligne = dict(poste="Pied", ref="", mag="m", prix=1, statut="estimé", url=None, q=dict(compte="pieds"), **pied)
    return Meuble("Essai", "acheté", ps, quincaillerie=[ligne], charges=[Charge("Caisse", 100, "essai")])


def test_charge_par_pied():
    m = _sur_pieds((5, 55), kg=1000)
    kg = list(controles.charges_pieds(m).values())
    total = sum(kg)
    assert max(kg) - min(kg) < 1e-6 and total == pytest.approx(100)
    assert [a.niveau for a in controles.pieds(m)] == ["ok"]
    assert [a.niveau for a in controles.pieds(_sur_pieds((5, 55), kg=total / 4 - 1))] == ["bloquant"]
    assert [a.niveau for a in controles.pieds(_sur_pieds((5, 55)))] == ["verifier"]        # charge admise inconnue
    decales = list(controles.charges_pieds(_sur_pieds((20, 55), kg=1000)).values())
    assert abs(sum(decales) - total) < 1e-6 and decales[0] > decales[-1]                   # le plus près du poids porte plus
    assert "bascule" in controles.pieds(_sur_pieds((45, 55), kg=1000))[0].titre


def test_vis():
    niveaux = lambda *a, **k: [x.niveau for x in controles.vis([controles.Vis("v", *a, **k)])]  # noqa: E731
    assert niveaux(3, 1.8, 1.8, rondelle=0.15) == ["ok"]
    assert niveaux(4, 1.8, 1.8) == ["bloquant"] and niveaux(2, 1.8, 1.8) == ["verifier"]
    assert controles.vis([]) == []
    zone = [("coulisse", (5, 55), (20, 25))]
    assert [a.niveau for a in controles.vis_cachees([("vis", 10, 23)], zone)] == ["bloquant"]
    assert [a.niveau for a in controles.vis_cachees([("vis", 10, 35)], zone)] == ["ok"]
