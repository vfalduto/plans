"""Les meubles de la chambre : un fichier chacun dans meubles/, posé dans la pièce par pieces/chambre/pose.py."""
import re
import subprocess
import sys

import pytest

from commun.meuble import chiffrage
from commun.meuble_controles import controler
from meubles import chevets_chambre, commode_chambre, lit_chambre, niche_chambre, plan_chambre, tete_lit_chambre
from pieces.chambre.amenagement import document as M
from pieces.chambre.pose import Pose
from tests.outils import RACINE

MODULES = (chevets_chambre, commode_chambre, lit_chambre, niche_chambre, plan_chambre, tete_lit_chambre)
FICHES = {   # place dans la pièce : (fiche, emprise lue par le plan et les élévations)
    "lit": (lit_chambre.fiche(), M.LIT), "tete": (tete_lit_chambre.fiche(), M.TETE),
    "chevet_ouest": (chevets_chambre.fiche("ouest"), M.CHEVET_OUEST), "chevet_est": (chevets_chambre.fiche("est"), M.CHEVET_EST),
    "commode_nord": (commode_chambre.fiche(), M.COMMODE_NORD), "commode_sud": (commode_chambre.fiche(), M.COMMODE_SUD),
}


def _union(boites):
    return tuple(f(b[i] for b in boites) for i, f in enumerate((min, max) * 3))


def _boite(m):
    return tuple(m.get(k, 0) for k in ("x0", "x1", "y0", "y1", "z0", "z1"))


def test_pose_quatre_murs():
    boite = ((0, 10), (20, 30), (0, 5))              # 10 de profond, de 20 à 30 le long du mur
    assert Pose("x", 100, 0, 1).boite(*boite) == (120, 130, 0, 10, 0, 5)        # mur nord
    assert Pose("x", 100, 251, -1).boite(*boite) == (120, 130, 241, 251, 0, 5)  # mur sud
    assert Pose("y", 100, 0, 1).boite(*boite) == (0, 10, 120, 130, 0, 5)        # mur ouest
    assert Pose("y", 100, 441, -1).boite(*boite) == (431, 441, 120, 130, 0, 5)  # mur est


@pytest.mark.parametrize("nom", FICHES)
def test_fiche_et_dessin_decrivent_le_meme_meuble(nom):
    m, emprise = FICHES[nom]
    assert _union([M.POSES[nom].boite(*p.bornes) for p in m.planches]) == _boite(emprise)


def test_plan_joue_et_barres():
    plan, joue = (M.POSES["plan"].boite(*p.bornes) for p in plan_chambre.fiche().planches)
    assert plan == (M.PLAN["x0"], M.PLAN["x1"], M.PLAN["y0"], M.PLAN["y1"], M.PLAN["z1"] - M.PLAN["ep"], M.PLAN["z1"])
    assert joue == _boite(M.JOUE)
    for p, (x, z) in zip(niche_chambre.fiche().planches, M.NICHE["barres"], strict=True):
        x0, x1, y0, y1, z0, z1 = M.POSES["niche"].boite(*p.bornes)
        assert ((x0 + x1) / 2, (z0 + z1) / 2, y0, y1) == (x, z, M.NICHE["y0"], M.NICHE["y1"])


def test_ni_debit_ni_achat_invente_et_le_manque_est_dit():
    for m in (*(m for m, _ in FICHES.values()), plan_chambre.fiche(), niche_chambre.fiche()):
        ch = chiffrage(m)
        assert (ch["ps"], ch["lignes"], ch["total"]) == ([], [], 0)
        assert m.etat and not [a.titre for a in controler(m) if a.niveau == "bloquant"]
    for module in MODULES:
        assert module.MANQUE and all(isinstance(t, str) for t in module.MANQUE), module.__name__


_ESSAI = """
import pathlib, re, sys, types
sys.path.insert(0, ".")
nom, avant, apres = sys.argv[1:4]
source = pathlib.Path("meubles", nom + ".py").read_text()
assert source.count(avant) == 1, avant
import meubles
module = types.ModuleType("meubles." + nom)
sys.modules["meubles." + nom] = module
setattr(meubles, nom, module)
exec(compile(source.replace(avant, apres), nom, "exec"), module.__dict__)
from pieces.chambre.amenagement import vues
for cle, v in vues.vues("").items():
    for e in v.elements:
        print("@@" + cle + (":" + e.k if e.k else "") + "@@" + re.sub(r"<[^>]*>", " ", e.scene + e.fiche + v.fiche) + e.scene)
"""


def essai(nom, avant, apres):
    """{vue: son texte} de la page construite avec une cote changée dans un fichier de meuble, sans l'écrire."""
    r = subprocess.run([sys.executable, "-c", _ESSAI, nom, avant, apres], cwd=RACINE, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    morceaux = re.split(r"@@([\w:]+)@@", r.stdout)
    return dict(zip(morceaux[1::2], morceaux[2::2]))


def test_commode_plus_haute_suit_partout():
    page = essai("commode_chambre", 'COTES("Commode, hauteur", 82', 'COTES("Commode, hauteur", 90')
    assert "h 93, 2 commodes 80 × 40 h 90" in page["coupes:est"] and "Le plan à 93 reste" in page["coupes:est"]
    assert "plan h 93" in page["coupes:sud"]
    assert "dessus à 93" in page["explication"] and "de 80 × 40, h 90" in page["explication"]


def test_commode_plus_large_reduit_la_niche():
    page = essai("commode_chambre", 'COTES("Commode, largeur", 80', 'COTES("Commode, largeur", 90')
    assert "une niche de 59 cm" in page["explication"] and "241 − 2 × 90 − 2 = 59" in page["explication"]
    assert "sur 2 commodes 90 × 40" in page["plan"]


def test_tete_de_lit_plus_epaisse_avance_le_lit():
    page = essai("tete_lit_chambre", 'COTES("Tête de lit, épaisseur", 4', 'COTES("Tête de lit, épaisseur", 6')
    assert "Passage au pied du lit : 45 cm" in page["explication"] and "168 × 90, 6 d'épaisseur" in page["explication"]
    assert ">45<" in page["plan"]


def test_matelas_plus_haut_et_chevet_plus_large():
    assert "dessus h 87" in essai("lit_chambre", 'COTES("Lit, matelas", 35', 'COTES("Lit, matelas", 40')["coupes:sud"]
    page = essai("chevets_chambre", 'COTES("Chevet est, largeur", 30', 'COTES("Chevet est, largeur", 33')
    assert "33 × 35" in page["plan"] and "il reste 4 cm" in page["explication"]
