"""La 3D de la page de la chambre (pieces/chambre/amenagement/vue3d.py, elements.py) : tout ce que le plan montre y est, et ce qui
s'ouvre s'ouvre comme sur le plan et les élévations."""
import pytest

from commun.formes import emprise
from pieces.chambre.amenagement import document as M
from pieces.chambre.amenagement import elements as E
from pieces.chambre.amenagement import formes, vue3d

D = vue3d.donnees()
MODELE = D["modele"]
MOBILES = {m.nom: m for m in E.mobiles()}


def _boites(nom):
    return [p["b"] for p in MODELE["planches"] if p["n"] == nom]


def _union(boites):
    return [f(b[i] for b in boites) for i, f in enumerate((min, max) * 3)]


def _ouvert(nom):
    """L'emprise de la façade ou du vantail, ouvert."""
    o, axes = MOBILES[nom].solides(1)[0]
    demi = [sum(abs(a[i]) for a in axes) for i in range(3)]
    return [round(o[i] + s * demi[i], 3) for i in range(3) for s in (-1, 1)]


def test_tout_est_dessine_et_nomme():
    noms = {p["n"] for p in MODELE["planches"]}
    assert set(MODELE["fiches"]) == noms
    assert {x["m"] for x in (*MODELE["planches"], *MODELE["formes"])} == set(D["matieres"])
    assert {m["n"] for m in MODELE["mobiles"]} == set(MOBILES) <= noms
    assert {"Lit", "Tête de lit", "Chevet ouest", "Chevet est", "Plan du mur est", "Joue du plan", "Climatisation", "Décroché"} <= noms


@pytest.mark.parametrize("nom, m", [("Lit", M.LIT), ("Tête de lit", M.TETE), ("Chevet ouest", M.CHEVET_OUEST), ("Chevet est", M.CHEVET_EST),
                                    ("Joue du plan", M.JOUE), ("Climatisation", M.CLIM), ("Commode sud, corps", M.COMMODE_SUD)])
def test_chaque_meuble_est_a_sa_place(nom, m):
    x0, x1, y0, y1, z0, z1 = _union(_boites(nom))
    if "corps" in nom:
        x0 -= 2                                  # la façade des tiroirs est à part
    assert (x0, x1, y0, y1, z0, z1) == (m["x0"], m["x1"], m["y0"], m["y1"], m.get("z0", 0), m["z1"])


def test_porte_du_couloir_comme_sur_le_plan():
    """Ouverte, elle longe le mur nord, dans la pièce : le vantail du plan va de x 0 à la largeur de la porte, à y 3."""
    x0, x1, y0, *_ = _ouvert("Porte du couloir")
    assert (x0, x1, y0) == (0, M.PORTE["b"] - M.PORTE["a"], M.PORTE["a"])


def test_la_porte_reste_visible_quand_son_mur_s_efface():
    assert not [p for p in MODELE["planches"] if p["n"] == "Porte du couloir" and "v" in p]


def test_placard_et_fenetre():
    a, b = M.PLACARD["porte"]
    nord, sud = _ouvert("Placard, vantail nord"), _ouvert("Placard, vantail sud")
    assert nord[3] == b and sud[2] == a                             # chacun va jusqu'à l'autre bout de l'ouverture
    fe, ouverte = M.FENETRE, _ouvert("Fenêtre, vantail coulissant")
    assert ouverte[2] == fe["y0"] and MOBILES["Fenêtre, vantail coulissant"].course[1] < 0      # vers le nord


def test_tiroirs_comme_sur_le_plan():
    for cote in ("nord", "sud"):
        for i in range(1, 5):
            assert _ouvert(f"Commode {cote}, tiroir {i}")[0] == M.TIROIR_OUVERT["x0"]
    hauts = [_union([MOBILES[f"Commode nord, tiroir {i}"].boites[0][1]])[4] for i in range(1, 5)]
    assert hauts == [62, 41, 20, 0]                                 # 1 : celui du haut


def test_ouvrir_n_ouvre_rien_qui_se_gene():
    ouverts = {i for i, m in enumerate(MODELE["mobiles"]) if m["n"] in D["ouverts"]}
    assert not any({a, b} <= ouverts for a, b in MODELE["genes"])
    assert len(ouverts) == len(MODELE["mobiles"]) - 1               # un seul vantail du placard


def test_ce_qui_est_ajoute_est_dit_indicatif():
    for nom in ("Couette et oreillers", "Pantalons", "Vêtements portés", "Commode nord, tiroir 1"):
        assert "ndicatif" in " ".join(MODELE["fiches"][nom])
    assert "supposée" in " ".join(MODELE["fiches"]["Porte du couloir"])


# ------------------------------------------------------------------ les vraies formes
HABILLES = sorted({f["n"] for f in MODELE["formes"]})


@pytest.mark.parametrize("nom", HABILLES)
def test_les_formes_tiennent_dans_le_volume(nom):
    """Et touchent presque chaque bord : aucun meuble rétréci."""
    volume = _union(_boites(nom))
    e = emprise([d for f in MODELE["formes"] if f["n"] == nom for d in MODELE["dessins"][f["o"]]])
    rangs, saillie, phrase = formes.HORS_VOLUME.get(nom, ((), 0, None))
    assert phrase is None or phrase in MODELE["fiches"][nom]
    for i in range(6):
        dehors = (volume[i] - e[i]) * (1 if i % 2 == 0 else -1)
        assert dehors <= (saillie if i in rangs else 0) + 0.011, i
        assert dehors >= -(3.1 if nom in ("Vêtements portés", "Applique ouest", "Applique est") else 0.6), i


def test_seule_l_enveloppe_reste_en_volume_simple():
    assert {p["n"] for p in MODELE["planches"]} - set(HABILLES) == {
        "Sol", "Plafond", "Décroché", "Placard, cloison", *(f"Mur {m}" for m in ("nord", "sud", "ouest", "est"))}


def test_chaque_forme_s_ouvre_avec_son_element():
    rangs = {m["n"]: i for i, m in enumerate(MODELE["mobiles"])}
    for f in MODELE["formes"]:
        assert f.get("k") == rangs.get(f["n"]), f["n"]


def test_la_poignee_de_la_porte_ne_touche_pas_le_mur_nord():
    assert formes.BEQUILLE < M.PORTE["a"]


def test_les_choix_en_attente_ne_sont_pas_dessines():
    """Ni poignée aux chevets, ni attache aux barres de la niche."""
    assert {f["m"] for f in MODELE["formes"] if f["n"].startswith("Chevet")} == {"meuble", "joint"}
    assert all(len(MODELE["dessins"][f["o"]]) == 1 for f in MODELE["formes"] if f["n"].startswith("Niche, "))
    assert sum(f["n"].startswith("Niche, ") for f in MODELE["formes"]) == 2
