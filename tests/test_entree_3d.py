"""La 3D de la page de l'entrée (pieces/entree/amenagement/vue3d.py, elements.py) : tous les volumes des deux versions y
sont, et ce qui s'ouvre s'ouvre comme sur le plan."""
from types import SimpleNamespace

import pytest

from commun import meuble_pages
from commun.meuble import Porte
from pieces.entree import piece
from pieces.entree.amenagement import document, vue3d
from pieces.entree.amenagement import elements as E

V = ("principale", "pax-couloir")
D = {v: vue3d.donnees(v) for v in V}


def _mobile(version, nom):
    return next(m for m in E.mobiles(version) if m.nom == nom)


@pytest.mark.parametrize("v", V)
def test_tout_est_dessine_et_nomme(v):
    modele = D[v]["modele"]
    noms = {p["n"] for p in modele["planches"]}
    assert set(modele["fiches"]) == noms
    assert {p["m"] for p in (*modele["planches"], *modele["formes"])} == set(D[v]["matieres"])
    assert {m.nom for m in E.mobiles(v)} == {m["n"] for m in modele["mobiles"]} <= noms
    boites = [tuple(p["b"]) for p in modele["planches"]]
    for b in E.VERSIONS[v].MEUBLES:                # chaque objet de la version est là, ou couvert par une fiche de meuble
        if b.role in vue3d.OBJETS and b.nom != "vide_poche" or b.role.startswith("india"):
            assert pytest.approx(E.bornes(b), abs=0.01) in boites, b.nom


@pytest.mark.parametrize("v", V)
def test_teintes_de_la_page(v):
    """Les couleurs au choix sont des variables CSS, celles des options du document."""
    options = {o.css for o in document.DOCUMENT.options}
    variables = {c for c in D[v]["matieres"].values() if c.startswith("--")}
    assert variables <= options
    assert {"--bois", "--india", "--mur", "--plinthe"} <= variables
    assert ("--coussin" in variables) == (v == "pax-couloir")


@pytest.mark.parametrize("v", V)
def test_ouvertures_du_cote_de_la_piece(v):
    """Porte, tiroir ou abattant d'un meuble : ouvert, il va vers le couloir, jamais dans le mur."""
    for m in E.meubles(v):
        for x in m.fiche.mobiles:
            mob = _mobile(v, E.nom_mobile(m, x.nom))
            (x0, x1, y0, y1, *_), axe = mob.boites[0][1], 1 if m.pose.long == "x" else 0
            ferme = ((x0 + x1) / 2, (y0 + y1) / 2)
            centre, _ = mob.solides(1)[0]
            assert (centre[axe] - ferme[axe]) * m.pose.sens > 5, mob.nom


def test_portes_comme_sur_le_plan():
    # la porte d'entrée s'arrête au butoir, du côté du couloir ; les autres suivent « vers » de piece.PORTES
    for v in V:
        entree = _mobile(v, "Porte d'entrée")
        assert -entree.angle == E.ouverture(v)["butoir"] <= 110
        # ouverte, elle est dans le couloir, à la même place que le vantail du plan
        coins = document.vantail(-entree.angle)
        centre = tuple(sum(p[i] for p in coins) / 4 for i in (0, 1))
        assert entree.solides(1)[0][0][:2] == pytest.approx(centre, abs=0.01) and centre[1] < 374
        for p in piece.PORTES:
            if p["type"] == "battante" and p["nom"] in E.VOISINES and p["nom"] != "entree":
                m = _mobile(v, E.VOISINES[p["nom"]])
                (cx, cy, _), _ = m.solides(1)[0]
                dx, dy = E.DEHORS[p["mur"]]
                dehors = (cx - m.pivot[0]) * dx + (cy - m.pivot[1]) * dy
                assert dehors > 5 if p["vers"] == "piece" else dehors < -5, p["nom"]


def test_ouverture_de_la_principale_inchangee():
    assert {k: E.ouverture("principale")[k] for k in ("max", "butoir")} == {k: document.OUVERTURE[k] for k in ("max", "butoir")}


@pytest.mark.parametrize("v", V)
def test_ce_qu_ouvrir_ouvre_ne_se_gene_pas(v):
    noms = [m.nom for m in E.mobiles(v)]
    rangs = [noms.index(n) for n in D[v]["ouverts"]]
    assert not [g for g in E.conflits(v) if set(g) <= set(rangs)]


def test_porte_arretee_avant_90():
    """Une porte arrêtée à 86° s'ouvre à 86° dans la 3D ; les autres ne reçoivent pas d'angle."""
    m = SimpleNamespace(planches=[], mobiles=[Porte("a", 0, 0, -1, angle=86), Porte("b", 0, 0, 1)])
    import commun.meuble_pages as mp
    pieces, conflits = mp.pieces, mp.conflits
    try:
        mp.pieces, mp.conflits = (lambda m: []), (lambda m: [])
        a, b = meuble_pages._modele(m, {})["mobiles"]
    finally:
        mp.pieces, mp.conflits = pieces, conflits
    assert a["angle"] == -86 and "angle" not in b
