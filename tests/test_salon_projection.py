"""Vue Projection du salon : le plus grand écran du mur sud pour chaque position du vidéoprojecteur."""
import math

from commun import modele
from pieces.salon import piece
from pieces.salon.amenagement import document, projection as P

VUES = document.DOCUMENT.generer("")


def test_vue_apres_explication():
    assert modele.vues_du_document("amenagement", VUES)[-3:] == ("explication", "projection", "controles")
    assert [e.k for e in VUES["projection"].elements] == [p[0] for p in P.POSITIONS]
    modele.verifier(document.DOCUMENT, VUES)


def test_ecran_sous_la_poutre_et_centre_sur_le_canape():
    for k, *_ in P.POSITIONS:
        c = P.calcul(k)
        assert P.BAS + c["hauteur"] <= piece.POUTRE["z0"] - P.MARGE_POUTRE + 0.5
        assert P.PROJECTEUR["rapport"][0] <= c["rapport"] <= P.PROJECTEUR["rapport"][1]
        assert 0 < c["part"] <= 1


def test_plafond_sans_correction():
    """Au plafond, à l'envers, au droit du canapé : le zoom optique suffit, toute la puce sert."""
    c = P.calcul("plafond")
    assert c["largeur"] == P.LARGEUR_MAX and c["part"] > 0.99
    assert math.isclose(c["rapport"], c["distance"] / c["largeur"], abs_tol=0.01)


def test_mur_ouest_en_biais():
    """De l'enfilade et des tablettes, la correction trapézoïdale coûte au moins un quart de la puce."""
    for k in ("sur-enfilade", "t122", "t157", "t192"):
        c = P.calcul(k)
        assert c["part"] < 0.75 and abs(c["lacet"]) > 15


def test_cadre_brut_contient_l_image():
    for k, *_ in P.POSITIONS:
        c = P.calcul(k)
        xs, zs = [x for x, _ in c["brut"]], [z for _, z in c["brut"]]
        assert min(xs) <= P.CENTRE - c["largeur"] / 2 + 0.5 and max(xs) >= P.CENTRE + c["largeur"] / 2 - 0.5
        assert min(zs) <= P.BAS + 0.5 and max(zs) >= P.BAS + c["hauteur"] - 0.5


def test_scene_sans_l_ecran_du_plan():
    for e in VUES["projection"].elements:
        assert 'class="faisc"' in e.scene and 'class="ecr"' in e.scene and 'class="proj"' not in e.scene


def test_tableau_xgimi_donne_le_rapport_de_la_fiche():
    """Distance / largeur 16/9 de chaque ligne du tableau XGIMI : dans 0,98 → 1,30 à ±0,01."""
    for diag, (dmin, dmax) in P.DISTANCES_XGIMI.items():
        largeur = diag * 2.54 * 16 / math.hypot(16, 9) / 100
        assert abs(dmin / largeur - P.PROJECTEUR["rapport"][0]) < 0.01
        assert abs(dmax / largeur - P.PROJECTEUR["rapport"][1]) < 0.01


def test_dans_les_limites_de_la_fiche_son_video():
    """Biais sous l'angle latéral de la correction automatique, diagonale dans la plage conseillée (60″ à 150″)."""
    for k, *_ in P.POSITIONS:
        c = P.calcul(k)
        assert abs(c["lacet"]) <= P.LATERAL_MAX
        assert P.DIAGONALE_CONSEILLEE[0] <= c["pouces"] <= P.DIAGONALE_CONSEILLEE[1]


def test_aucune_position_ne_porte_le_nom_d_un_meuble():
    """#plan?k=<meuble> : site.js ouvrirait l'onglet Projection à la place de la fiche."""
    from pieces.salon.amenagement import zones
    assert not {p[0] for p in P.POSITIONS} & {z.id for z in zones.zones()}
