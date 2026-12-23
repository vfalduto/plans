"""La 3D de la chambre-bureau (pieces/bureau/amenagement/vue3d.py, elements.py) : tout ce que le plan montre y est, et ce qui s'ouvre
s'ouvre comme sur le plan."""
import pytest

from pieces.bureau import piece
from pieces.bureau.amenagement import elements as E
from pieces.bureau.amenagement import p1, vue3d
from pieces.cuisine.amenagement.elements import se_touchent, solide

D = vue3d.donnees()
MODELE = D["modele"]
MOBILES = {m.nom: m for m in E.mobiles()}


def _union(boites):
    return [f(b[i] for b in boites) for i, f in enumerate((min, max) * 3)]


def _ouvert(nom, i=0, t=1):
    o, axes = MOBILES[nom].solides(t)[i]
    demi = [sum(abs(a[j]) for a in axes) for j in range(3)]
    return [round(o[j] + s * demi[j], 2) for j in range(3) for s in (-1, 1)]


def test_tout_est_dessine_et_nomme():
    noms = {p["n"] for p in MODELE["planches"]}
    assert set(MODELE["fiches"]) == noms and {p["m"] for p in [*MODELE["planches"], *MODELE["formes"]]} == set(D["matieres"])
    assert {m["n"] for m in MODELE["mobiles"]} == set(MOBILES) == set(D["ouverts"]) and MODELE["genes"] == ()
    assert {"Bureau", "Lit, coffre", "Tête de lit-tablette", "Chaise", "Valise", "Décroché, fond"} <= noms


@pytest.mark.parametrize("prefixe, m", [("Bureau", p1.BUREAU), ("Tête de lit-tablette", p1.TETE)])
def test_chaque_meuble_est_a_sa_place(prefixe, m):
    assert _union([p["b"] for p in MODELE["planches"] if p["n"] == prefixe]) == [m["x0"], m["x1"], m["y0"], m["y1"], 0, m["z1"]]


def test_porte_comme_sur_le_plan():
    po = piece.PORTE
    x0, x1, _, y1, *_ = _ouvert(E.PORTE)
    assert (x0, x1, y1) == (piece.L - (po["b"] - po["a"]), piece.L, po["b"])
    fond = E.porte(180).solides(1)[0]
    assert not se_touchent(fond, solide((p1.TETE["x0"], p1.TETE["x1"], p1.TETE["y0"], p1.TETE["y1"], 0, p1.TETE["z1"])))
    demi = [sum(abs(a[j]) for a in fond[1]) for j in range(3)]
    assert [round(fond[0][j] + s * demi[j], 2) for j in range(3) for s in (-1, 1)] == [round(v, 2) for v in E.porte_a_fond()]


def test_portes_de_l_armoire_vers_la_piece():
    a = p1.ARMOIRE
    assert _ouvert("Armoire, porte de 50")[:4] == [a["x0"], a["x0"] + 2, a["y1"], a["y1"] + 50]
    assert _ouvert("Armoire, porte de 25")[:4] == [a["x1"] - 2, a["x1"], a["y1"], a["y1"] + 25]


def test_sommier_leve_sans_entrer_dans_le_mur():
    for i in (0, 1):
        *_, y1, z0, z1 = _ouvert(E.COFFRE, i)
        assert y1 <= piece.P and z1 < piece.H
    assert _ouvert(E.COFFRE, 0)[5] > 100


def test_fenetre_vers_la_piece():
    assert _ouvert("Fenêtre, battant nord")[:4] == [0, 62, 25, 29] and _ouvert("Fenêtre, battant sud")[:4] == [0, 62, 145, 149]


def test_ce_qui_est_suppose_se_dit():
    f = {k: " ".join(v).lower() for k, v in MODELE["fiches"].items()}
    for nom in (E.PORTE, "Fenêtre, battant nord", E.COFFRE, "Plafond"):
        assert "suppos" in f[nom], nom
    for nom in ("Chaise", "Valise", "Armoire, intérieur"):
        assert "indicati" in f[nom], nom
    assert "Porte à fond" in vue3d.vue().elements[0].scene and "resterait 7 avant" in f[vue3d.A_FOND]
