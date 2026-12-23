"""Vraies formes de l'onglet 3D du salon (pieces/salon/amenagement/formes.py) : elles tiennent dans les volumes du plan, qui restent la mesure."""
import json
import re
import subprocess

import pytest

from commun import formes as F
from commun.formes import bande, barre, boite, coussin, emprise, feuille, relief, tour
from pieces.cuisine.amenagement import vue3d as cuisine
from pieces.salon.amenagement import formes, vue3d
from tests.outils import RACINE
from tests.test_salon_3d import essai, modele_3d

MODELE = vue3d.donnees()["modele"]


def _volume(f, planches=MODELE["planches"]):
    boites = [p["b"] for p in planches if p["n"] == f["n"] and p.get("si") == f.get("si")]
    assert boites, f["n"]
    return vue3d._union(boites)


def test_emprise_d_une_forme():
    assert emprise([coussin(0, 10, 0, 20, 0, 5, 2)]) == (0, 10, 0, 20, 0, 5)
    assert emprise([tour(5, 5, [(3, 0), (4, 8)])]) == (1, 9, 1, 9, 0, 8)
    assert emprise([barre((0, 0, 0), (0, 0, 10), 2, 1)]) == (-2, 2, -2, 2, 0, 10)
    assert emprise([coussin(0, 10, -1, 1, 0, 20, 0, 0, ("y", 90, (0, 0, 0)))]) == pytest.approx((0, 20, -1, 1, -10, 0))


def _emprise(f, dessins=MODELE["dessins"]):
    """La place d'une forme dans la pièce, avant de tourner autour de son milieu."""
    d, (x, y, z), e = dessins[f["o"]], f.get("p", (0, 0, 0)), f.get("e", 1)
    b = F.boite_modele(re.fullmatch(r"modeles/(\w+)\.json", d["u"])[1]) if "u" in d else emprise(d)
    return [v * e + (x, y, z)[i // 2] for i, v in enumerate(b)]


@pytest.mark.parametrize("cle", sorted({(f["n"], f.get("si", "")) for f in MODELE["formes"]}))
def test_les_formes_tiennent_dans_le_volume(cle):
    """Seul ce que la fiche annonce dépasse, et du seul côté annoncé."""
    siennes = [f for f in MODELE["formes"] if (f["n"], f.get("si", "")) == cle]
    v = _volume(siennes[0])
    cotes, phrase = formes.HORS_VOLUME.get(cle[0], ((), ""))
    for f in siennes:
        for i, w in enumerate(_emprise(f)):
            if (v[i] - w if i % 2 == 0 else w - v[i]) > 0.15:
                assert i in cotes and phrase in MODELE["fiches"][cle[0]], (f["o"], i, w, v[i])


def test_tout_le_mobilier_a_sa_forme():
    """Restent en volumes : murs, plinthes, supports indicatifs, image et faisceau, et les deux meubles dessinés depuis leur fiche."""
    avec = {(f["n"], f.get("si")) for f in MODELE["formes"]}
    sans = {p["n"] for p in MODELE["planches"] if (p["n"], p.get("si")) not in avec}
    assert {n for n in sans if not re.match("Enfilade, |Étagères, |Mur |Support du projecteur", n)} == {
        "Sol, carrelage", "Plafond", "Plinthe", "Cadre du passage", "Papier peint", "Poutre", "Coffre de l'angle", "Écran du plan",
        "Image projetée", "Faisceau"}


def test_emprise_des_formes_minces():
    assert emprise([boite(0, 1, 2, 3, 4, 5)]) == (0, 1, 2, 3, 4, 5)
    assert emprise([bande([(0, 0), (10, 5)], 2, 8, 1, "y")]) == (-0.5, 10.5, 2, 8, -0.5, 5.5)
    assert emprise([bande([(0, 0), (10, 5)], 2, 8, 1, "z")]) == (-0.5, 10.5, -0.5, 5.5, 2, 8)
    assert emprise([relief([0, 5, 9], [2, 4], 1, [[1, 2], [3, 6], [1, 1]])]) == (0, 9, 2, 4, 1, 6)
    x0, x1, y0, y1, z0, z1 = emprise([feuille((0, 0, 0), (10, 0, 0), 4, 3)])
    assert (x0, x1, z0) == pytest.approx((0, 10, 0)) and -2 <= y0 < -1.9 and 1.9 < y1 <= 2 and 2.8 < z1 <= 3


# ------------------------------------------------------------------ modèles libres, et fichiers IKEA jamais publiés
def test_modeles_publies_legers_et_sources():
    publies = sorted((RACINE / "commun" / "modeles").glob("*.json"))
    sources = (RACINE / "commun" / "modeles" / "SOURCES.md").read_text()
    dessins = [*MODELE["dessins"].values(), *cuisine.donnees()["modele"]["dessins"].values()]
    assert {f"modeles/{p.name}" for p in publies} == {d["u"] for d in dessins if isinstance(d, dict)}
    for p in publies:
        m = json.loads(p.read_text())
        assert f"`{p.name}`" in sources and f"polyhaven.com/a/{p.stem}" in sources
        assert set(m) == {"b", "p", "t", "c"} and len(m["p"]) == len(m["c"]) and max(m["t"]) * 3 < len(m["p"])
        assert (RACINE / "site" / "commun" / "modeles" / p.name).read_bytes() == p.read_bytes()      # pas de lien mort
    ajout = sum(p.stat().st_size for p in publies) + (RACINE / "commun" / "formes.js").stat().st_size
    ajout += len(json.dumps([MODELE["formes"], MODELE["dessins"]]))
    assert ajout < 1_500_000


def test_aucun_fichier_ikea_publie():
    """Ni dans git ni dans site/ : pas de modèle brut, pas de lien vers lui, et les seuls modèles convertis sont ceux de SOURCES.md."""
    suivis = subprocess.run(["git", "ls-files"], cwd=RACINE, capture_output=True, text=True, check=True).stdout.split("\n")
    site = [p.relative_to(RACINE).as_posix() for p in (RACINE / "site").rglob("*") if p.is_file()]
    libres = {p.name for p in (RACINE / "commun" / "modeles").glob("*.json")}
    for f in suivis + site:
        assert not re.search(r"\.(glb|gltf|bin)$|^3d/modeles", f), f
        assert not re.search(r"(soderhamn|ugglerum|dyvlinge)[\w-]*\.(json|js)$", f, re.I), f
        assert "/modeles/" not in f or f.endswith("/SOURCES.md") or f.rsplit("/", 1)[1] in libres, f
    for f in site:
        if f.endswith((".html", ".js", ".json")) and "/archives/" not in f:
            texte = (RACINE / f).read_text(encoding="utf-8")
            assert not re.search(r"""["'][^"'<> ]*(modeles/ikea|\.glb|\.gltf)""", texte), f      # un texte peut en parler, pas un lien


def test_une_forme_remplit_son_volume():
    """Aucun meuble rétréci : toutes les formes d'un élément couvrent son emprise au sol."""
    for nom in ("Canapé", "Table fermée", "Table ouverte", "Table basse", "Table basse, rangée debout"):
        siennes = [f for f in MODELE["formes"] if f["n"] == nom]
        e = emprise([d for f in siennes for d in MODELE["dessins"][f["o"]]])
        assert e[:4] == pytest.approx(_volume(siennes[0])[:4], abs=0.1) and e[5] == pytest.approx(_volume(siennes[0])[5], abs=2), nom


def test_un_canape_plus_long_suit():
    m = modele_3d(essai("pieces.salon.amenagement.document", "l=198, p=99, assise=40", "l=210, p=99, assise=40"))
    x0, x1, *_ = emprise(m["dessins"]["Canapé  0"])
    assert x1 - x0 == pytest.approx(210)
