"""Onglet 3D du salon (pieces/salon/amenagement/vue3d.py) : tout ce que le plan dessine y est, à sa place et à ses cotes, dans chaque
état de la page ; portes et tiroirs viennent des fiches."""
import itertools
import json
import re
import subprocess
import sys

import pytest

from meubles import enfilade, etageres
from pieces.cuisine.amenagement.elements import bornes
from pieces.salon import piece
from pieces.salon.amenagement import document as M
from pieces.salon.amenagement import elements as E
from pieces.salon.amenagement import options, projection, vue3d
from tests.outils import RACINE

DONNEES = vue3d.donnees()
PLANCHES, MOBILES = DONNEES["modele"]["planches"], DONNEES["modele"]["mobiles"]
FICHES = DONNEES["modele"]["fiches"]


def _boites(nom, si=None):
    return [p["b"] for p in PLANCHES if p["n"] == nom and (si is None or p.get("si") == si)]


def _union(boites):
    return [round(f(b[i] for b in boites), 2) for i, f in enumerate((min, max) * 3)]


def test_chaque_bloc_a_un_element_nomme():
    for b in M.MEUBLES + M.ENVELOPPE:
        if E.des_fiches(b) or b.role in ("chaise", "baie"):
            continue
        connu = b.nom in E._ENVELOPPE or any(re.fullmatch(motif, b.nom) for motif, *_ in E._MEUBLES)
        assert connu, b.nom
    assert set(FICHES) == {p["n"] for p in PLANCHES}
    assert all(lignes and all(lignes) for lignes in FICHES.values())


def test_blocs_du_plan_a_leur_place():
    """Un bloc du plan, un volume aux mêmes cotes et dans le même état ; les chaises et le projecteur sont à part."""
    volumes = [(tuple(p["b"]), p.get("si", "")) for p in PLANCHES]
    for b in M.MEUBLES:
        if E.des_fiches(b) or b.role == "chaise":
            continue
        si = "projecteur:plafond" if b.nom.startswith("projecteur") else vue3d._jetons(b)
        assert (tuple(vue3d._r(v) for v in bornes(b)), si) in volumes, b.nom


@pytest.mark.parametrize("nom,m", E.meubles())
def test_meubles_des_fiches(nom, m):
    """Les planches de la fiche, décalées de sa position : la même emprise que les blocs du plan."""
    siennes = [p for p in PLANCHES if p["n"].startswith(nom + ", ")]
    assert len(siennes) == len(m.planches)
    blocs = enfilade.BLOCS if nom == "Enfilade" else etageres.BLOCS
    meuble = [p["b"] for p in siennes if "butée" not in p["n"] and "chevilles" not in p["n"]]
    assert _union(meuble) == pytest.approx(_union([bornes(b) for b in blocs]), abs=0.05)


def test_ouvertures_des_fiches():
    assert [m["n"] for m in MOBILES] == [f"Enfilade, {x.nom}" for x in enfilade.meuble(enfilade.RETENUE).mobiles]
    for i, m in enumerate(MOBILES):
        assert any(p.get("k") == i for p in PLANCHES), m["n"]
    # la table basse rangée debout est devant les modules nord et milieu : on ne les ouvre pas quand la table est ouverte
    assert {m["n"] for m in MOBILES if m.get("sauf")} == {n for t in ("dyv", "chil") for n in E.touches("o", t)}
    assert all(m.get("sauf", ["table:ouverte"]) == ["table:ouverte"] for m in MOBILES)


def test_chaises_tournees_comme_sur_le_plan():
    for config, chaises in M.CHAISES.items():
        for i, (x, y, a) in enumerate(chaises):
            (p,) = [p for p in PLANCHES if p["n"] == f"Chaise {i + 1}" and p["si"] == options.JETON_TABLE[config]]
            x0, x1, y0, y1, _, z1 = p["b"]
            assert ((x0 + x1) / 2, (y0 + y1) / 2, p["a"], z1) == pytest.approx((x, y, a, M.CHAISE["dos"]), abs=0.02)


def test_jetons_connus():
    connus = {f"{o.id}:{v.code}" for o in options.OPTIONS for v in o.valeurs} | {f"projecteur:{p[0]}" for p in projection.POSITIONS}
    assert {j for p in PLANCHES for j in p.get("si", "").split()} <= connus
    assert set(vue3d.MATIERES["bois"]) == {f"bois:{v.code}" for v in options.BOIS.valeurs}
    assert {p["m"] for p in PLANCHES} | {f["m"] for f in DONNEES["modele"]["formes"] if "m" in f} == set(DONNEES["matieres"])


@pytest.mark.parametrize("k", [p[0] for p in projection.POSITIONS])
def test_projecteur_et_faisceau(k):
    """L'objectif est la pointe du faisceau ; sa base est l'image de l'onglet Projection."""
    c, si = projection.calcul(k), f"projecteur:{k}"
    (f,) = [p for p in PLANCHES if p["n"] == "Faisceau" and p["si"] == si]
    assert f["g"]["p"][:3] == pytest.approx(c["objectif"], abs=0.01)
    x0, x1, _, _, z0, z1 = _union(_boites("Image projetée", si))
    assert (x1 - x0, z1 - z0) == pytest.approx((c["largeur"], c["hauteur"]), abs=0.02)
    assert _boites(vue3d.nom_projecteur(k), si)


def test_plinthes_coupees_aux_ouvertures():
    pa, ba = piece.PASSAGE, piece.BAIE
    for mur, (x0, x1, y0, y1, *_) in E.plinthes():
        assert x1 - x0 > 0 and y1 - y0 > 0
        if mur == E.OUEST and x0 == 0:
            assert y1 <= pa["y0"] - pa["cadre"] + 0.01 or y0 >= pa["y1"]
        if mur == E.EST and x1 == piece.L:
            assert y1 <= ba["y0"] or y0 >= ba["y1"]


def test_l_accroche_reste_a_revoir_sans_charge():
    for nom, lignes in FICHES.items():
        if nom.startswith("Étagères"):
            assert "à revoir" in " ".join(lignes)
            assert not re.search(r"\bkg\b|charge", " ".join(lignes)), nom
    assert [m["t"] for m in DONNEES["modele"]["marques"]] == ["accroche à revoir"]
    assert 'href="../etageres/"' in vue3d.vue().elements[0].fiche


_ESSAI = """
import pathlib, sys, types, json
sys.path.insert(0, ".")
fichier, module, avant, apres = sys.argv[1:5]
source = pathlib.Path(fichier).read_text()
assert source.count(avant) == 1, avant
import importlib
paquet, _, nom = module.rpartition(".")
m = types.ModuleType(module)
m.__file__ = fichier
sys.modules[module] = m
setattr(importlib.import_module(paquet), nom, m)
exec(compile(source.replace(avant, apres), fichier, "exec"), m.__dict__)
from pieces.salon.amenagement import vues
VUES = vues.vues("")
print(json.dumps({k: "".join(e.scene + e.fiche for e in v.elements) for k, v in VUES.items()}))
"""


def essai(module, avant, apres):
    """{vue: son HTML} de la page construite avec une valeur changée dans un module, sans l'écrire."""
    r = subprocess.run([sys.executable, "-c", _ESSAI, module.replace(".", "/") + ".py", module, avant, apres], cwd=RACINE,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def modele_3d(page):
    return json.loads(re.search(r'<script type="application/json">(.*?)</script>', page["3d"], re.S)[1])["modele"]


def test_une_cote_changee_suit_dans_la_3d():
    page = essai("pieces.salon.amenagement.document", "l=198, p=99, assise=40", "l=210, p=99, assise=40")
    m = modele_3d(page)
    assert m["fiches"]["Canapé"][0].startswith("210 × 99") and "210 × 99" in page["plan"]
    x0, x1, *_ = _union([p["b"] for p in m["planches"] if p["n"] == "Canapé"])
    assert x1 - x0 == 210
    # la table basse, le meuble bas, l'image et le projecteur sont centrés sur le canapé : ils suivent
    ancien, neuf = ([p["b"][0] for p in ps if p["n"] == "Table basse"][0] for ps in (PLANCHES, m["planches"]))
    assert neuf - ancien == pytest.approx(6)


def test_paires_qui_se_genent_dans_les_bornes():
    n = len(MOBILES)
    assert all(0 <= i < n and 0 <= j < n and i != j for i, j in DONNEES["modele"]["genes"])
    ouverts = [i for i, m in enumerate(MOBILES) if m["n"] in DONNEES["ouverts"]]
    genes = {tuple(sorted(g)) for g in DONNEES["modele"]["genes"]}
    assert ouverts and not any(c in genes for c in itertools.combinations(ouverts, 2))
