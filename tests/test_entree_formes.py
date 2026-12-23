"""Vraies formes de l'entrée (pieces/entree/amenagement/formes.py) : elles tiennent dans les volumes du plan, suivent ce qui s'ouvre, et
servent aux images comme à la 3D."""
import itertools

import pytest

from commun.formes import _tourner, emprise
from pieces.entree.amenagement import elements as E
from pieces.entree.amenagement import formes, vue3d

V = ("principale", "pax-couloir")
MODELES = {v: vue3d.donnees(v)["modele"] for v in V}
JEU = 0.21                               # l'épaisseur de l'image, devant un cadre


def _emprise(modele, f):
    b = emprise(modele["dessins"][f["o"]])
    for axe, degres in f.get("r", ()):
        coins = [_tourner(p, (axe, degres, 0, 0, 0)) for p in itertools.product(b[:2], b[2:4], b[4:])]
        b = tuple(g(c[i] for c in coins) for i in range(3) for g in (min, max))
    return b


@pytest.mark.parametrize("v", V)
def test_les_formes_tiennent_dans_leur_volume_et_le_remplissent(v):
    m, places = MODELES[v], {}
    for f in m["formes"]:
        places.setdefault(f["n"], []).append(_emprise(m, f))
    for nom, siennes in places.items():
        volume, prise = vue3d._union([p["b"] for p in m["planches"] if p["n"] == nom]), vue3d._union(siennes)
        cotes, phrase = formes.HORS_VOLUME.get(nom, ((), ""))
        assert not phrase or phrase in m["fiches"][nom]
        for i, (a, b) in enumerate(zip(volume, prise)):
            dehors = a - b if i % 2 == 0 else b - a
            assert dehors <= JEU or i in cotes, (nom, i, a, b)
            assert dehors >= -JEU, ("rétréci", nom, i, a, b)


@pytest.mark.parametrize("v", V)
def test_tout_a_sa_forme_sauf_les_murs(v):
    m = MODELES[v]
    sans = {p["n"] for p in m["planches"]} - {f["n"] for f in m["formes"]}
    assert sans - {"Flanc de la penderie, peint"} == {"Sol, carrelage", "Plafond", "Plinthe des murs", "Plafond de l'entrée",
                                                      "Murs de l'entrée, peints", *(vue3d.MURS.values())}


@pytest.mark.parametrize("v", V)
def test_une_forme_suit_ce_qui_l_ouvre(v):
    """Même rang que les volumes du même élément, et rien d'une porte ne reste sur place."""
    m = MODELES[v]
    rangs = {}
    for p in m["planches"]:
        rangs.setdefault(p["n"], set()).add(p.get("k"))
    for f in m["formes"]:
        assert rangs[f["n"]] == {f.get("k")}, f["n"]
    assert {f["k"] for f in m["formes"] if "k" in f} == set(range(len(E.mobiles(v))))


def test_la_pax_a_toutes_ses_pieces():
    """Une forme par planche de la fiche au moins, à la teinte choisie sur la page."""
    for v, matiere in zip(V, ("pax", "india_l")):
        penderie = next(m for m in E.meubles(v) if m.fiche.nom == "Penderie PAX")
        siennes = [p for p in formes.parties(v) if p.element.startswith("Penderie PAX")]
        assert len([p for p in siennes if p.matiere in (matiere, "plinthe")]) >= len(penderie.fiche.planches)
        assert {p.matiere for p in siennes} == {matiere, "noir", "plinthe"}
        assert {p.element.split(", ")[1] for p in siennes if p.matiere == "plinthe"} == {"cale", "plinthe"}
