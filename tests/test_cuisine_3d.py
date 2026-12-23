"""La 3D de la page de la cuisine (pieces/cuisine/amenagement/vue3d.py, elements.py) : tous les volumes du modèle y sont,
nommés, mesurés ; ce qui s'ouvre s'ouvre comme sur le plan."""
import pytest

from pieces.cuisine import modele as M
from pieces.cuisine.amenagement import elements as E
from pieces.cuisine.amenagement import reprise, vue3d
from pieces.cuisine.volumes import complements, volumes

DONNEES = vue3d.donnees()
MODELE = DONNEES["modele"]
MOBILES = {m.nom: m for m in E.mobiles()}


def test_chaque_volume_a_un_nom_ecrit():
    """Un volume neuf du modèle réclame son nom dans elements.py (sinon il s'appellerait comme dans le code)."""
    objets = [n for n, _ in volumes()] + [n for n, *_ in complements() if not n.startswith("ext_")]
    sans = [n for n in objets if E.element(n)[0] == n.partition("__")[2].replace("_", " ").capitalize()
            and E.element(n)[0] not in {texte for _, texte, _ in E._REGLES}]
    assert sans == []


def test_tout_le_modele_est_dessine():
    noms = {p["n"] for p in MODELE["planches"]}
    assert {E.element(f"{b.role}__{b.nom}")[0] for b in (*M.ENVELOPPE, *M.MEUBLES, M.BALLON)} <= noms
    assert set(MODELE["fiches"]) == noms
    assert {f"Prise {p[0]}" for p in M.PRISES} | {f"Interrupteur {i[0]}" for i in M.INTERRUPTEURS} <= noms
    assert {x["m"] for x in (*MODELE["planches"], *MODELE["formes"]) if "m" in x} == set(DONNEES["matieres"])


def test_mailles_refermees_vers_l_exterieur():
    """Volume signé positif : les faces regardent dehors (three.js n'affiche pas l'envers)."""
    for p in MODELE["planches"]:
        if "g" not in p:
            continue
        pts = [p["g"]["p"][3 * i:3 * i + 3] for i in range(len(p["g"]["p"]) // 3)]
        t, v = p["g"]["t"], 0
        for a, b, c in ([pts[i] for i in t[k:k + 3]] for k in range(0, len(t), 3)):
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = ((x, z, y) for x, y, z in (a, b, c))
            v += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
        x0, x1, y0, y1, z0, z1 = p["b"]
        assert 0 < v / 6 <= (x1 - x0) * (y1 - y0) * (z1 - z0) * 1.001, p["n"]


def _emprise(m, t=1):
    pts = [[c + s * sum(abs(a[i]) for a in axes) for i, c in enumerate(o)] for o, axes in m.solides(t) for s in (-1, 1)]
    return [f(p[i] for p in pts) for i in range(3) for f in (min, max)]


@pytest.mark.parametrize("nom, genre, element", [("B2, four", "abattant", "four"), ("Banquette, tiroir", "tiroir", "banquette")])
def test_ouvertures_du_plan(nom, genre, element):
    x0, x1, y0, y1 = next(d for g, n, d in M.OUVERTURES if (g, n) == (genre, element))
    m = MOBILES[nom]
    e = _emprise(type(m)(m.nom, m.boites[:1], m.axe, m.pivot, m.angle, m.course))
    if genre == "abattant":
        assert (e[0], e[1]) == (x0, x1) and e[3] == pytest.approx(y1, abs=0.1)
    else:
        assert e[2] == pytest.approx(y0 - (y1 - y0) + (y1 - y0), abs=4)   # la poignée et l'épaisseur en plus


def test_frigo_et_portes_du_cote_de_leurs_charnieres():
    (hx, hy), _, (ox, oy) = next(d for g, n, d in M.OUVERTURES if n == "frigo")
    m = MOBILES["C2, réfrigérateur"]
    assert m.pivot[:2] == (hx, hy)
    assert m.place((hx, hy - 60, 100), 1) == pytest.approx((ox, oy, 100))
    # portes hautes : charnière à l'opposé de la poignée ; le bout libre vient devant la charnière
    h2 = MOBILES["H2, porte basse"]
    x, y, _ = h2.place((h2.boites[0][1][1], h2.pivot[1], 170), 1)
    assert (round(x), round(y - h2.pivot[1])) == (h2.pivot[0], 60)


@pytest.mark.parametrize("t, etat", [(0, "fermee"), (1, "ouverte")])
def test_portes_du_cellier_comme_le_plan(t, etat):
    """Fermées puis ouvertes, les deux portes de la 3D sont où le plan les dessine (la première est portée par la seconde)."""
    portes = [m for m in E.mobiles() if m.nom == "Porte du cellier"]
    for m, y in zip(portes, M.PORTE_ETATS[etat], strict=True):
        assert _emprise(m, t)[2:4] == pytest.approx([y, y + M.PORTE["l"]], abs=0.01)


def test_ouvrir_n_ouvre_rien_qui_se_gene():
    ouverts = {i for i, m in enumerate(MODELE["mobiles"]) if m["n"] in DONNEES["ouverts"]}
    assert MODELE["genes"] and not any({a, b} <= ouverts for a, b in MODELE["genes"])
    noms = [{MODELE["mobiles"][i]["n"] for i in g} for g in MODELE["genes"]]
    assert {"C1, tiroir", "C1, lave-vaisselle"} in noms


def test_marque_et_couches():
    c1, porte = MODELE["marques"]
    assert c1["t"] == reprise.MARQUE and reprise.texte() in MODELE["fiches"][c1["n"]]
    assert porte["t"] == reprise.MARQUE_PORTE and reprise.texte_porte() in MODELE["fiches"][porte["n"]]
    assert all(reprise.texte() in f for n, f in MODELE["fiches"].items() if n.startswith("C1, "))
    assert vue3d.vue().elements[0].scene.count('data-3d="marques" aria-pressed="true" hidden>Étiquettes<') == 1
    assert {p["l"] for p in MODELE["planches"] if "l" in p} == {c["id"] for c in DONNEES["couches"]}
