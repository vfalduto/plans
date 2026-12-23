"""Les meubles de l'entrée : un fichier chacun dans meubles/, posé dans le couloir par pieces/entree/pose.py."""
import subprocess
import sys
from html import escape

import pytest

from commun.meuble import chiffrage
from commun.meuble_controles import controler
from meubles import banc_chaussures, banc_entree, console_entree, meuble_chaussures, meuble_haut_entree, penderie_pax
from pieces.entree.amenagement import document, victor
from pieces.entree.pose import Pose
from tests.outils import RACINE

V = ("principale", "pax-couloir")
MEUBLES = {   # nom : (fiche, pose, volumes des dessins, façades)
    "banc": (banc_entree.fiche(), banc_entree.POSE, banc_entree.CORPS, []),
    "chaussures": (meuble_chaussures.fiche(), meuble_chaussures.POSE, meuble_chaussures.CORPS, meuble_chaussures.FACADES),
    "banc à chaussures": (banc_chaussures.fiche(), banc_chaussures.POSE, banc_chaussures.SOCLES + banc_chaussures.CORPS,
                          banc_chaussures.FACADES),
    "console": (console_entree.fiche(), console_entree.POSE, console_entree.CORPS, console_entree.CORPS[-1:]),
    **{f"haut {v}": (meuble_haut_entree.fiche(v), meuble_haut_entree.REGLAGES[v]["pose"], *meuble_haut_entree.blocs(v)) for v in V},
    **{f"penderie {v}": (penderie_pax.fiche(v), penderie_pax.REGLAGES[v]["pose"], *penderie_pax.blocs(v)) for v in V},
}


def _boite(b):
    return (b.x0, b.x1, b.y0, b.y1, b.z0, b.z1)


def _union(boites):
    return tuple(f(b[i] for b in boites) for i, f in enumerate((min, max) * 3))


def test_pose_quatre_murs():
    # 10 de profond, de 20 à 30 le long du mur, contre chacun des murs
    boite = ((0, 10), (20, 30), (0, 5))
    assert Pose("x", 100, 0, 1).boite(*boite) == (120, 130, 0, 10, 0, 5)        # mur nord
    assert Pose("x", 100, 208, -1).boite(*boite) == (120, 130, 198, 208, 0, 5)  # mur sud
    assert Pose("y", 100, 0, 1).boite(*boite) == (0, 10, 120, 130, 0, 5)        # mur ouest
    assert Pose("y", 100, 110, -1).boite(*boite) == (100, 110, 120, 130, 0, 5)  # mur est


@pytest.mark.parametrize("nom", MEUBLES)
def test_fiche_et_dessins_decrivent_le_meme_meuble(nom):
    m, pose, corps, facades = MEUBLES[nom]
    pieces = [pose.boite(*p.bornes) for p in m.planches]
    assert _union(pieces) == pytest.approx(_union([_boite(b) for b in corps + facades]))
    # chaque façade dessinée est la porte, le tiroir ou l'abattant de la fiche
    mobiles = sorted(pose.boite(*p.bornes) for p in m.planches if p.mobile)
    assert [pytest.approx(b) for b in mobiles] == sorted(_boite(b) for b in facades)


@pytest.mark.parametrize("nom", [n for n in MEUBLES if n != "banc"])          # le banc a son plan de fabrication
def test_fiche_sans_debit_ni_achat_invente(nom):
    m, *_ = MEUBLES[nom]
    ch = chiffrage(m)
    assert (ch["ps"], ch["lignes"], ch["total"]) == ([], [], 0)
    assert "plan de fabrication" in m.etat or m.nature == "modifié"
    assert not [a.titre for a in controler(m) if a.niveau == "bloquant"]


def test_manques_dits():
    for module in (meuble_chaussures, banc_chaussures, console_entree, meuble_haut_entree, penderie_pax):
        assert module.MANQUE and all(isinstance(t, str) for t in module.MANQUE), module.__name__


def test_les_versions_lisent_les_fiches():
    for M, corps in ((document, [*meuble_chaussures.CORPS, *banc_entree.CORPS]), (victor, [*banc_chaussures.CORPS, *console_entree.CORPS])):
        assert all(b in M.MEUBLES for b in corps)
    assert document.PENDERIE["y0"] == 170 and victor.PENDERIE["x0"] == 73


_ESSAI = """
import sys
sys.path.insert(0, ".")
import pathlib, types
nom, avant, apres = sys.argv[1:4]
source = pathlib.Path("meubles", nom + ".py").read_text()
assert source.count(avant) == 1, avant
import meubles
module = types.ModuleType("meubles." + nom)
sys.modules["meubles." + nom] = module
setattr(meubles, nom, module)
exec(compile(source.replace(avant, apres), nom, "exec"), module.__dict__)
from pieces.entree.amenagement import vues
for v in ("principale", "pax-couloir"):
    M, D = vues.VARIANTES[v]
    print(v, M.CHAUSSURES["z1"], M.MEUBLE_HAUT["y1"], M.MEUBLE_HAUT["x1"], M.PENDERIE["z1"], M.MEUBLE_HAUT["z1"],
          hash(D.plan_svg(M)) != 0, len(D.coupe_b(M)))
"""


def _essai(*args):
    r = subprocess.run([sys.executable, "-c", _ESSAI, *args], cwd=RACINE, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return [ligne.split() for ligne in r.stdout.splitlines()]


def test_une_cote_changee_suit_partout():
    # le meuble à chaussures raccourci : le meuble haut de la principale suit, l'autre version ne bouge pas
    rien = _essai("meuble_chaussures", 'COTES("Longueur", 121', 'COTES("Longueur", 121')
    court = _essai("meuble_chaussures", 'COTES("Longueur", 121', 'COTES("Longueur", 111')
    assert (rien[0][2], court[0][2]) == ("291", "281")
    assert rien[1] == court[1]
    # la plinthe visible de la penderie, dans les deux versions : la cale et le caisson montent, le meuble haut avec eux
    haute = _essai("penderie_pax", "SOCLE = 8 ", "SOCLE = 10 ")
    assert [ligne[4:6] for ligne in rien] == [["237.6", "237.6"]] * 2 and [ligne[4:6] for ligne in haute] == [["239.6", "239.6"]] * 2


def test_la_penderie_a_la_plinthe_du_bois_voisin():
    """Sous les portes de la PAX, la même hauteur que la plinthe du meuble en bois ; portes au ras du haut du caisson, sous le bandeau."""
    for v, bois in (("principale", meuble_chaussures), ("pax-couloir", banc_chaussures)):
        m, pe = penderie_pax.fiche(v), penderie_pax.emprise(v)
        assert pe["porte_z"][0] == bois.SOCLE == pe["socle"]
        portes = [p for p in m.planches if p.mobile]
        bandeau, cale = (next(p for p in m.planches if p.piece == n) for n in ("Bandeau", "Cale"))
        assert bandeau.x[1] <= min(p.x[0] for p in portes)                   # en retrait : les portes ne frottent pas
        assert 0 <= pe["z1"] - pe["porte_z"][1] <= 0.3
        assert meuble_haut_entree.emprise(v)["z1"] == pe["z1"]                 # le bois et le caisson finissent à la même hauteur
        assert all(p.x[0] >= cale.x[0] and p.x[1] <= cale.x[1] and p.z[0] == cale.z[1] for p in m.planches if p.piece == "Côté")


def test_la_tringle_a_une_barre_au_milieu_de_son_cadre():
    for v in ("principale", "pax-couloir"):
        m = penderie_pax.fiche(v)
        cadre, (barre,) = [p for p in m.planches if p.piece == "Cadre"], [p for p in m.planches if p.piece == "Tringle"]
        cotes = [p for p in m.planches if p.piece == "Côté"]
        y0, y1 = min(p.y[0] for p in cadre), max(p.y[1] for p in cadre)
        assert sum(barre.y) == pytest.approx(y0 + y1) and (y1 - y0, max(p.x[1] for p in cadre) - min(p.x[0] for p in cadre)) == pytest.approx((71.1, 33.3))
        assert min(p.y[1] for p in cotes) <= y0 and y1 <= max(p.y[0] for p in cotes)      # entre les côtés, devant le fond
        assert min(p.x[0] for p in cadre) >= next(p.x[1] for p in m.planches if p.piece == "Fond")


def test_le_retour_du_bandeau_a_un_appui_et_des_vis_accessibles():
    m = penderie_pax.fiche("pax-couloir")
    une = lambda nom: next(p for p in m.planches if p.nom == nom)  # noqa: E731
    retour, haut, bandeau = une("bandeau, retour"), une("haut du caisson"), une("bandeau")
    cote = next(p for p in m.planches if p.piece == "Côté" and p.y[1] == retour.y[1])
    assert retour.z[0] == cote.z[1] and retour.y == cote.y and retour.x == (0, bandeau.x[0])   # posé sur le côté, du mur au bandeau
    for t in (p for p in m.planches if p.piece == "Tasseau"):
        assert t.z[0] == haut.z[1] and haut.y[0] <= t.y[0] and t.y[1] <= haut.y[1]             # vissé par-dessous, à travers le haut
    assert not [p for p in penderie_pax.fiche("principale").planches if p.piece in ("Retour", "Tasseau")]


# ------------------------------------------------------------------ le banc : son plan de fabrication
def test_banc_un_seul_plan_et_rien_de_bloquant():
    m = banc_entree.fiche()
    ch = chiffrage(m)
    assert [li["q"] for li in ch["lignes"] if li["panneau"]] == [1] and not ch["refusees"]
    assert not [a.titre for a in banc_entree.alertes(m, ch) if a.niveau == "bloquant"]
    # le fil : debout dans les joues, dans la longueur pour ce qui plie
    assert {p.piece: p.fil for p in m.planches} == {"Assise": "y", "Joue": "z", "Traverse": "y"}
    assert "plateau du meuble à chaussures" in banc_entree._reste(ch)


def test_banc_percages_dans_le_bois():
    b, t = banc_entree, banc_entree.TRAVERSE
    assert b.TOURILLON["assise"] + 0.5 <= b.EP and b.TOURILLON["assise"] + b.TOURILLON["joue"] >= b.TOURILLON["long"]
    axe = t["x0"] + b.EP / 2
    assert all(t["z0"] + 2 <= z <= b._dessous - 2 for z in b.VIS["z"]) and axe >= 2
    assert min(b.TOURILLONS_JOUE) - axe > 2                            # les tourillons ne croisent pas les vis
    assert all(abs(y - b.VIS["barillet"]) > 3 for y in b.TOURILLONS_TRAVERSE)
    assert b.VIS["lamage"] < b.EP < b.VIS["long"] and b.VIS["long"] - (b.EP - b.VIS["lamage"]) > b.VIS["barillet"]


def test_banc_vis_barillet_et_patins(monkeypatch):
    b = banc_entree
    v, m = b.VIS, b.fiche()
    assert b.EP / 2 + v["barillet_long"] / 2 <= v["trou_max"] <= b.EP - 0.5              # le filet en face de la vis, sans traverser
    assert b.sous_tete(b.poussee()[0]) <= b.FC90
    assert b.basculement(m) >= sum(c.kg for c in b.CHARGES) and b.PATINS["bord"] <= 1
    assert min(b.PATINS_X) - b.PATINS["d"] / 2 >= b.ENTAILLE["x"]                         # aucun patin dans le vide de l'entaille
    # chaque contrôle voit la faute : tête de 10, patin avant trop en arrière
    monkeypatch.setitem(v, "tete", 1)
    monkeypatch.setattr(b, "PATINS_X", (3.5, 20, 33))
    titres = {a.titre.split(" :")[0]: a.niveau for a in b.alertes(m, chiffrage(m))}
    assert titres["Sous la tête des vis"] == titres["Vers l'avant"] == "verifier"


def test_banc_une_plinthe_plus_haute_bloque(monkeypatch):
    # l'entaille trop basse : le banc cognerait la plinthe
    monkeypatch.setitem(banc_entree.ENTAILLE, "z", 6)
    m = banc_entree.fiche()
    assert any("plinthe" in a.titre and a.niveau == "bloquant" for a in banc_entree.alertes(m, chiffrage(m)))


def test_plateau_et_banc_meme_planche_hauteurs_inchangees():
    assert meuble_chaussures.PLATEAU == banc_entree.EP == 2.6
    assert (document.CHAUSSURES["haut"], document.BANC["z1"]) == (123, 45)
    assert meuble_chaussures.Z1 + meuble_chaussures.PLATEAU == pytest.approx(123)


def test_choix_du_bois_et_conception_dans_l_explication():
    from pieces.entree.amenagement import vues
    texte = vues.vues("principale")["explication"].elements[0].scene
    for o in meuble_chaussures.BOIS:
        assert o["nom"] in texte
    assert [round(meuble_chaussures.prix_bois(o)) for o in meuble_chaussures.BOIS] == [572, 480, 306]
    assert all(escape(t) in texte for t, _ in (*meuble_chaussures.CONCEPTION, *meuble_haut_entree.CONCEPTION))
    assert "résultats de recherche" in texte
