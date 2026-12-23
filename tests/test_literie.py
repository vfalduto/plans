"""La literie de l'onglet 3D (commun/literie.py) : à toute taille, chaque objet remplit sa boîte et n'en sort pas."""
import pytest

from commun import literie
from commun.formes import emprise

TAILLES = [(160, 200, 35), (140, 190, 20), (90, 200, 14)]


def _tout(quoi):
    assert {m for m, _ in quoi} <= set(literie.MATIERES)
    return emprise([f for _, formes in quoi for f in formes])


@pytest.mark.parametrize("l, p, e", TAILLES)
def test_le_matelas_remplit_sa_boite(l, p, e):  # noqa: E741
    for boite in ((10, 10 + l, 20, 20 + p, 47, 47 + e), (10, 10 + p, 20, 20 + l, 47, 47 + e)):
        assert _tout(literie.matelas(boite)) == pytest.approx(boite)


@pytest.mark.parametrize("tete", [(0, 1), (0, -1), (1, 0), (-1, 0)])
def test_la_couette_remplit_sa_boite_et_se_replie_du_cote_de_la_tete(tete):
    boite = (10, 166, 20, 148, 82, 88)
    quoi = dict(literie.couette(boite, tete))
    assert _tout(quoi.items()) == pytest.approx(boite)
    revers, axe = emprise(quoi["revers"]), 0 if tete[0] else 2
    cote = axe + (tete[0] + tete[1] > 0)
    assert revers[cote] == pytest.approx(boite[cote]) and revers[axe + 1] - revers[axe] == pytest.approx(literie.REVERS)


def test_la_couette_est_la_meme_a_chaque_construction():
    boite = (10, 166, 20, 148, 82, 88)
    assert literie.couette(boite, (0, 1)) == literie.couette(boite, (0, 1))


def test_l_oreiller_remplit_sa_boite():
    assert _tout(literie.oreiller((0, 68, 0, 34, 82, 100))) == pytest.approx((0, 68, 0, 34, 82, 100))
