"""Vraies formes de la cuisine (pieces/cuisine/amenagement/formes.py) : les mêmes dans les images et dans la 3D, aux cotes du modèle ;
les objets posés tiennent sur leur appui et ne gênent rien."""
import re

import pytest

from commun.formes import asseoir, boite_modele, emprise, tube
from pieces.cuisine.amenagement import elements as E
from pieces.cuisine.amenagement import formes, vue3d
from pieces.cuisine.volumes import volumes
from tests.outils import RACINE

MODELE = vue3d.donnees()["modele"]


def _boites(f):
    return [vue3d._place(q) if isinstance(q, tuple) else emprise(q) for _, q in f()]


@pytest.mark.parametrize("nom", formes.ELEMENTS)
def test_les_formes_tiennent_dans_le_volume(nom):
    """Seul ce que la fiche annonce dépasse, et du seul côté annoncé ; la hauteur du plan est gardée."""
    v = vue3d._union([p["b"] for p in MODELE["planches"] if p["n"] == nom])
    cotes, phrase = formes.HORS_VOLUME.get(nom, ((), ""))
    e = vue3d._union(_boites(formes.ELEMENTS[nom]))
    for i, w in enumerate(e):
        if (v[i] - w if i % 2 == 0 else w - v[i]) > 0.15:
            assert i in cotes and phrase in MODELE["fiches"][nom], (i, w, v[i])
    assert e[4:] == pytest.approx(v[4:], abs=1.2)


def test_suspension_et_machine_gardent_leur_emprise():
    for nom in ("Suspension", "Machine à café", "Enceinte"):
        v = vue3d._union([p["b"] for p in MODELE["planches"] if p["n"] == nom])
        assert vue3d._union(_boites(formes.ELEMENTS[nom])) == pytest.approx(v, abs=0.1), nom


@pytest.mark.parametrize("nom", formes.DECOR)
def test_objet_pose_sur_son_appui_sans_gener(nom):
    """Au-dessus de l'appui, à moins de 1 cm ; ne touche aucun autre volume, ni rien de ce qui s'ouvre, à aucun moment."""
    d, e = formes.DECOR[nom], vue3d._union(_boites(formes.DECOR[nom].formes))
    assert d.sur in dict(volumes())
    b = formes.bloc(d.sur.partition("__")[2])
    assert b.x0 <= e[0] and e[1] <= b.x1 and b.y0 <= e[2] and e[3] <= b.y1 and abs(e[4] - b.z1) < 1
    objet, appui = E.solide(e), E.element(d.sur)[0]
    for p in MODELE["planches"]:
        if p["n"] not in (nom, appui) and p.get("l") != "electricite":
            assert not E.se_touchent(objet, E.solide(p["b"])), p["n"]
    for m in E.mobiles():
        assert not any(E.se_touchent(objet, s) for k in range(9) for s in m.solides(k / 8)), m.nom


def test_decor_ni_dans_le_modele_ni_dans_les_achats():
    noms = {E.element(n)[0] for n, _ in volumes()}
    assert not noms & set(formes.DECOR)
    assert all("Décoration, indicative." in MODELE["fiches"][n] for n in formes.DECOR)


def test_blender_dessine_les_memes_formes():
    """rendu.py lit formes.py et 3d/formes.py connaît chaque genre de forme employé ; l'essai a disparu."""
    dossier = RACINE / "pieces" / "cuisine" / "amenagement"
    rendu, blender = (dossier / "rendu.py").read_text(encoding="utf-8"), (RACINE / "3d" / "formes.py").read_text(encoding="utf-8")
    assert "formes.ELEMENTS" in rendu and "formes.DECOR" in rendu and not (dossier / "realiste.py").exists()
    genres = {f["f"] for d in MODELE["dessins"].values() if isinstance(d, list) for f in d}
    connus = set(re.findall(r'"(boite|coussin|tour|barre|tube|bande)"', blender))
    assert genres <= connus


def test_modele_tourne_et_tube():
    assert emprise([tube([(0, 0, 0), (0, 0, 10), (5, 0, 10)], 1)]) == (-1, 6, -1, 1, -1, 11)
    x0, x1, y0, y1, z0, z1 = boite_modele("wooden_cutting_board")
    assert boite_modele("wooden_cutting_board", (("z", 90),)) == pytest.approx((-y1, -y0, x0, x1, z0, z1), abs=0.01)
    p = asseoir("wooden_cutting_board", 100, 50, 92, 2)
    assert "r" not in p and p["p"][2] == pytest.approx(92 - 2 * z0)