"""La chambre-bureau (pieces/bureau/) : le relevé, la proposition P1 posée dans la pièce, ses dégagements et ses pages.

Les essais changent une cote dans un fichier sans l'écrire, puis reconstruisent les textes : la cote doit suivre partout, et une cote
impossible doit se dire."""
import html
import math
import re
import subprocess
import sys

import pytest

from commun.meuble import chiffrage
from commun.meuble_controles import controler
from meubles import armoire_bureau, lit_bureau, table_bureau, tete_lit_bureau
from pieces.bureau import piece
from pieces.bureau.amenagement import degagements, document, elevations, p1, rangements, vues
from tests.outils import RACINE

MODULES = {"bureau": table_bureau, "armoire": armoire_bureau, "lit": lit_bureau, "tete": tete_lit_bureau}
EMPRISES = {"bureau": p1.BUREAU, "armoire": p1.ARMOIRE, "lit": p1.LIT, "tete": p1.TETE}


def test_piece_depuis_le_releve():
    assert (piece.L, piece.P, piece.P_OUEST) == (225.4, 378, 375.6)
    assert piece.SOL == [(0, 0), (225.4, 0), (225.4, 378), (-18, 378), (-18, 314), (-60, 314), (-60, 202), (0, 202)]
    assert math.isclose(piece.SURFACE, 9.30732)
    assert (piece.PORTE["a"], piece.PORTE["b"]) == (85, 158) and (piece.FENETRE["y0"], piece.FENETRE["y1"]) == (25, 149)


@pytest.mark.parametrize("nom", MODULES)
def test_fiche_et_dessin_decrivent_le_meme_meuble(nom):
    boites = [p1.POSES[nom].boite(*p.bornes) for p in MODULES[nom].fiche().planches]
    union = [f(b[i] for b in boites) for i, f in enumerate((min, max) * 3)]
    e = EMPRISES[nom]
    assert union == [e["x0"], e["x1"], e["y0"], e["y1"], 0, e["z1"]]


def test_ni_debit_ni_achat_invente_et_le_manque_est_dit():
    page = vues.vues("")["explication"].elements[0].scene
    for module in MODULES.values():
        m = module.fiche()
        ch = chiffrage(m)
        assert (ch["ps"], ch["lignes"], ch["total"]) == ([], [], 0) and m.etat
        assert not [a.titre for a in controler(m) if a.niveau == "bloquant"]
        assert module.MANQUE and all(t in page for t in module.MANQUE)


def test_p1_dans_la_piece():
    b, a, li, t = p1.BUREAU, p1.ARMOIRE, p1.LIT, p1.TETE
    assert (b["x0"], b["y0"], b["x1"], b["y1"]) == (0, 0, 130, 75)
    assert (a["x0"], a["x1"], a["y1"]) == (150.4, 225.4, 35)
    assert (li["x0"], li["x1"], li["y0"], li["y1"]) == (20.4, 210.4, 238, 378) and (t["x0"], t["x1"]) == (210.4, 225.4)


def test_degagements_aujourd_hui():
    m = {k: round(v, 1) for k, v in degagements.MESURES.items()}
    assert m == dict(chaise_fond=88, bureau_armoire=20.4, armoire_fond=203, porte_fond=80, armoire_porte=50, armoire_vantail=123,
                     chaise_porte=52.4)
    niveaux = {a.titre: a.niveau for a in degagements.alertes()}
    assert niveaux == {"Devant l'armoire : 50 quand la porte de la pièce passe": "verifier",
                       "Entre la chaise reculée et la porte ouverte : 52,4": "verifier", "Le long du lit : 80, porte ouverte": "ok",
                       "La chaise recule de 75 sans toucher ni la porte ni le lit": "ok",
                       "Porte de la pièce : 73 ici, 77 dans la page de l'entrée": "verifier",
                       "Avec les portes de l'armoire et un cadre de lit : 44 au plus juste": "verifier"}


def test_tableau_des_rangements():
    tenues = {p["k"]: {k: v[1] for k, v in p["verif"].items()} for p in rangements.PROPOSITIONS}
    assert tenues == {"P1": dict(lit=True, chaise=True, armoire=None, passage=None),
                      "P2": dict(lit=True, chaise=True, armoire=True, passage=True),
                      "P3": dict(lit=True, chaise=True, armoire=None, passage=None)}
    page = rangements.page()
    assert re.findall(r'<section class="carte( retenue)?" id="(P\d)"', page) == [(" retenue", "P1"), ("", "P2"), ("", "P3")]
    assert "Sans travaux : bureau au nord, armoire peu profonde à l&#x27;entrée (choisie)" in page
    for perime in ("209,1", "sont à revoir", "63 × 116", "1,77 m", "79 côté nord"):
        assert perime not in page


def test_elevations():
    v = vues.vues("")["coupes"]
    assert [e.k for e in v.elements] == list(elevations.ELEVATIONS) == ["nord", "est", "sud", "ouest"]
    for e in v.elements:
        assert "supposé" in e.scene and "nan" not in e.scene


def test_version():
    assert document.VERSION == document.CHANGEMENTS[0][0] == "V3.2"


# ------------------------------------------------------------------ une cote change
_ESSAI = """
import importlib, pathlib, re, sys, types
sys.path.insert(0, ".")
nom, avant, apres = sys.argv[1:4]
fichier = pathlib.Path(nom.replace(".", "/") + ".py")
source = fichier.read_text()
assert source.count(avant) == 1, avant
paquet, _, court = nom.rpartition(".")
module = types.ModuleType(nom)
module.__file__ = str(fichier.resolve())
sys.modules[nom] = module
setattr(importlib.import_module(paquet), court, module)
exec(compile(source.replace(avant, apres), nom, "exec"), module.__dict__)
from pieces.bureau.amenagement import degagements, rangements, vues
for a in degagements.alertes():
    print("@@" + a.niveau + "@@" + a.titre)
for cle, v in vues.vues("").items():
    for e in v.elements:
        print("@@" + cle + (":" + e.k if e.k else "") + "@@" + re.sub(r"<[^>]*>", " ", e.scene + e.fiche + v.fiche) + e.scene)
print("@@rangements@@" + rangements.page())
"""


def essai(nom, avant, apres):
    """{vue ou niveau d'alerte: son texte} avec une cote changée dans le module `nom`, sans l'écrire."""
    r = subprocess.run([sys.executable, "-c", _ESSAI, nom, avant, apres], cwd=RACINE, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    morceaux, res = re.split(r"@@([\w:]+)@@", r.stdout), {}
    for k, t in zip(morceaux[1::2], morceaux[2::2]):
        res[k] = res.get(k, "") + t
    return res


def test_armoire_plus_profonde_suit_partout():
    page = essai("meubles.armoire_bureau", 'COTES("Armoire, profondeur", 35', 'COTES("Armoire, profondeur", 37')
    assert "Armoire 75 × 37" in page["plan"] and ">48<" in page["plan"]
    assert "armoire de 75 × 37" in page["explication"] and "Devant l'armoire : 48" in page["verifier"]
    assert ">37<" in page["coupes:est"] and "48 quand la porte" in page["rangements"] and "Armoire 75 × 37" in page["rangements"]


def test_piece_moins_longue_suit_partout():
    page = essai("pieces.bureau.piece", "D=220", "D=217.6")
    assert "77,6" in page["plan"] and "Le long du lit : 77,6, porte ouverte" in page["ok"]
    assert "85,6 derrière la chaise" in page["verifier"] or "85,6" in page["explication"]
    assert "77,6 côté nord" in page["rangements"] and "77,6" in page["coupes:est"]


def test_porte_a_77():
    page = essai("pieces.bureau.piece", "B=85, C=73, D=220", "B=81, C=77, D=220")
    assert "Devant l'armoire : 46" in page["verifier"] and "la porte ouverte : 48,4" in page["verifier"]
    assert "Porte de la pièce : 77 ici, 77" in page["ok"]


@pytest.mark.parametrize("module, avant, apres, attendu", [
    ("meubles.armoire_bureau", 'largeur", 75', 'largeur", 100', "Le bureau et l'armoire se chevauchent"),
    ("meubles.armoire_bureau", 'profondeur", 35', 'profondeur", 90', "L'armoire bloque la porte"),
    ("meubles.armoire_bureau", 'hauteur", 201', 'hauteur", 260', "L'armoire est plus haute que la pièce"),
    ("meubles.lit_bureau", 'longueur", 190', 'longueur", 280', "Le lit ne tient pas dans la pièce"),
    ("meubles.table_bureau", 'profondeur", 75', 'profondeur", 170', "La chaise ne peut pas reculer"),
    ("meubles.lit_bureau", 'largeur", 140', 'largeur", 230', "Le lit bloque la porte"),
])
def test_une_cote_impossible_se_dit(module, avant, apres, attendu):
    page = essai(module, avant, apres)
    assert attendu in page["bloquant"] and "Bloquant" in page["controles"] and attendu in html.unescape(page["controles"])
