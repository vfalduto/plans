"""Vraies formes de l'onglet 3D du salon (pieces/salon/amenagement/formes.py) : elles tiennent dans les volumes du plan, qui restent la mesure."""
import pytest

from commun.formes import barre, coussin, emprise, tour
from pieces.salon.amenagement import formes, vue3d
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


@pytest.mark.parametrize("f", MODELE["formes"], ids=lambda f: f"{f['o']}-{f['n']}-{f.get('si', '')}")
def test_une_forme_tient_dans_son_volume(f):
    v, e = _volume(f), list(emprise(MODELE["dessins"][f["o"]]))
    if "a" in f:                                  # une chaise tournée : le volume est donné avant de tourner, autour de son milieu
        v = [v[0] - f["p"][0], v[1] - f["p"][0], v[2] - f["p"][1], v[3] - f["p"][1], *v[4:]]
    for i in range(6):
        depasse = (v[i] - e[i]) if i % 2 == 0 else (e[i] - v[i])
        if depasse > 0.15:                        # seul ce qui est annoncé dans la fiche dépasse, et vers le sol seulement
            assert i == 4 and formes.HORS_VOLUME[f["n"]] in " ".join(MODELE["fiches"][f["n"]])


def test_une_forme_remplit_son_volume():
    """Aucun meuble rétréci : toutes les formes d'un élément couvrent son emprise au sol."""
    for nom in ("Canapé", "Table fermée", "Table ouverte", "Table basse", "Table basse, rangée debout"):
        siennes = [f for f in MODELE["formes"] if f["n"] == nom]
        e = emprise([d for f in siennes for d in MODELE["dessins"][f["o"]]])
        assert e[:4] == pytest.approx(_volume(siennes[0])[:4], abs=0.1) and e[5] == pytest.approx(_volume(siennes[0])[5], abs=2), nom


def test_un_canape_plus_long_suit():
    m = modele_3d(essai("pieces.salon.amenagement.document", "l=198, p=99, assise=40", "l=210, p=99, assise=40"))
    x0, x1, *_ = emprise(m["dessins"]["canape"])
    assert x1 - x0 == pytest.approx(210)
