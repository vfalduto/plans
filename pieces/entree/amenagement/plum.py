# Palette Plum Living (plum-living.com), relevée le 13/11/2026 :
#   laques de façade : JSON de la page d'accueil (colorCode, colorName, colorHex) ;
#   peintures murales : /fr/peinture, code couleur lu sur chaque fiche produit (/fr/products/<réf>).
# Valeurs d'écran, à confirmer sur échantillon. Une teinte commune aux deux gammes a le même code dans les deux.
# (code, nom, hex, laque de façade, référence de la peinture murale ou None)
PALETTE = [
    ('color_bleu_lagon', 'Bleu lagon', '#3C6676', True, '2500P-S02'),
    ('color_bleu_nuit', 'Bleu nuit', '#1C3249', True, '2500P-S03'),
    ('color_bleu_gris', 'Bleu gris', '#405268', True, '2500P-S10'),
    ('color_ciel_voile', 'Ciel voilé', '#B8C9D0', True, '2500P-S17'),
    ('color_bleu_paon', 'Bleu paon', '#57696D', True, '2500P-S13'),
    ('color_baltic', 'Baltic', '#335262', True, None),
    ('color_givre', 'Givre', '#9CB1AE', True, None),
    ('color_amandier_grise', 'Amandier grisé', '#BDC3C1', True, '2500P-S05'),
    ('color_sombre_forest', 'Sombre forest', '#24352F', True, '2500P-S07'),
    ('color_vert_de_gris', 'Vert de gris', '#708073', True, '2500P-S11'),
    ('color_stone', 'Stone', '#969C92', True, '2500P-S23'),
    ('color_olive', 'Olive', '#40472B', True, '2500P-S24'),
    ('color_clay', 'Clay', '#B6B1A1', True, None),
    ('color_moss', 'Moss', '#706C58', True, None),
    ('color_canopee', 'Canopée', '#3C524C', True, None),
    ('color_bronze', 'Bronze', '#847539', True, None),
    ('color_opale', 'Opale', '#AAAB7F', True, None),
    ('color_blanc_pur', 'Blanc pur', '#F0F0EB', True, '2500P-S18'),
    ('color_asphalte', 'Asphalte', '#1C2029', True, None),
    ('color_smoke', 'Smoke', '#C5BFB9', True, None),
    ('color_beige_rose', 'Beige rosé', '#DFD4D2', True, None),
    ('color_sable', 'Sable', '#DBCEAE', True, None),
    ('color_moka', 'Moka', '#D6BBA6', True, '2500P-S21'),
    ('color_lin', 'Lin', '#E8DDD1', True, '2500P-S26'),
    ('color_vert_lave', 'Vert lavé', '#E1E7CC', True, None),
    ('color_jaune_voile', 'Jaune voilé', '#FCF8D5', True, None),
    ('color_ciment', 'Ciment', '#B8B8B6', True, None),
    ('color_ivoire', 'Ivoire', '#F7F1E7', True, '2500P-S27'),
    ('color_galet', 'Galet', '#EBE7E4', True, '2500P-S28'),
    ('color_milk', 'Milk', '#EDE4D4', True, None),
    ('color_india', 'India', '#F5D58C', True, None),
    ('color_argile', 'Argile', '#B7756C', True, '2500P-S30'),
    ('color_blush', 'Blush', '#E2B0A1', True, '2500P-S31'),
    ('color_sorbet', 'Sorbet', '#FFDCDC', True, None),
    ('color_fauve', 'Fauve', '#B05A37', True, '1000P-S43'),
    ('color_piment', 'Piment', '#E03D1F', True, None),
    ('color_blossom', 'Blossom', '#C29F99', True, None),
    ('color_caramel', 'Caramel', '#945700', True, None),
    ('color_grenat', 'Grenat', '#5C1727', True, None),
    ('color_espresso', 'Espresso', '#62371D', True, None),
    ('color_electric', 'Electric', '#0043AE', False, '2500P-S32'),
    ('color_vert_sauvage', 'Vert sauvage', '#004A4D', False, '2500P-S22'),
    ('color_jungle', 'Jungle', '#27583F', False, '2500P-S25'),
    ('color_celadon', 'Celadon', '#B1CDC1', False, '2500P-S33'),
    ('color_leaf', 'Leaf', '#009C65', False, '2500P-S35'),
    ('color_storm', 'Storm', '#5B646E', False, '2500P-S29'),
    ('color_lilas', 'Lilas', '#DACDE7', False, '1000P-S40'),
    ('color_terra', 'Terra', '#A7554E', False, '2500P-S09'),
    ('color_tuile', 'Tuile', '#682222', False, '1000P-S39'),
    ('color_oranger', 'Oranger', '#FF873E', False, '1000P-S42'),
    ('color_blanc_opale', 'Blanc opale', '#F6F6F1', False, '2500P-S50'),
    ('color_blanc_ecume', 'Blanc écume', '#F8F1E3', False, '2500P-S51'),
]
PAR_CODE = {c[0]: c for c in PALETTE}
DEFAUT = "color_india"
URL_PEINTURE = "https://plum-living.com/fr/products/"


# ------------------------------------------------------------------ sélecteur Plum Living (V4.10)
# Un nuancier Plum Living pour une surface du document : murs (toute la palette, groupée par gamme) ou façades de
# meuble (laques seulement). Chaque sélecteur a sa variable CSS (dessins) et son filtre (rendus recolorés par masque).
def _gamme(c):
    if c[3] and c[4]:
        return "laque de façade et peinture murale"
    if c[3]:
        return "laque de façade seulement, peinture à faire teinter"
    return "peinture murale seulement, pas de laque de façade"


# ------------------------------------------------------------------ essences de bois (V4.19)
# Bois massif ou plaqué, huilé : (code, nom, valeur d'écran, veinage des rendus). Valeurs d'écran indicatives, à
# choisir sur échantillon. Le chêne miel est calé sur le rendu texturé d'origine (moyenne du bois de la vue iso SO, rendu
# neutre recoloré = rendu texturé, 30/11/2026) ; le chêne, plus clair et moins orangé ; le noyer, brun foncé. Le veinage
# est celui de la texture de 3d/textures (chêne et chêne miel partagent celle du chêne) ; rendu.py en rend un calque
# par texture.
BOIS = [
    ("bois_chene", "Chêne", "#CDB08C", "chene"),
    ("bois_chene_miel", "Chêne miel", "#BB9067", "chene"),
    ("bois_noyer", "Noyer", "#6E5240", "noyer"),
]
BOIS_DEFAUT = "bois_chene_miel"


def valeurs_bois():
    """Les essences de BOIS en valeurs de nuancier, groupe « Bois »."""
    from commun.modele import Valeur
    return tuple(Valeur(code=c, nom=n, couleur=h, groupe="Bois", grain=g,
                        note="bois huilé, teinte d'écran indicative, à choisir sur échantillon") for c, n, h, g in BOIS)


def selecteur_bois(id, nom, surfaces, defaut=BOIS_DEFAUT, css="", portee="Visible sur le plan, les coupes et les rendus."):
    """Option « nuancier » des essences de bois (BOIS), rendus recolorés et veinés."""
    from commun.modele import Option
    return Option(id=id, nom=nom, surfaces=surfaces, type="nuancier", defaut=defaut, valeurs=valeurs_bois(), css=css,
                  filtre=True, portee=portee)


def selecteur(id, nom, surfaces, defaut=DEFAUT, css="", laques=False, bois=False,
              portee="Visible sur le plan, les coupes et les rendus."):
    """Option « nuancier » des teintes Plum Living : toute la palette (groupée selon la gamme), ou seulement les laques
    de façade (`laques`) ; `bois` : les essences de BOIS en plus, groupe « Bois » à la fin (V4.19)."""
    from commun.modele import Option, Valeur
    groupes = (("Laque et peinture murale", lambda c: c[3] and c[4]),
               ("Laque de façade seulement", lambda c: c[3] and not c[4]),
               ("Peinture murale seulement", lambda c: c[4] and not c[3] and not laques))
    valeurs = tuple(Valeur(code=c[0], nom=c[1], couleur=c[2], groupe=titre, note=_gamme(c),
                           lien=URL_PEINTURE + c[4] if c[4] else "")
                    for titre, garde in groupes for c in PALETTE if garde(c)) + (valeurs_bois() if bois else ())
    return Option(id=id, nom=nom, surfaces=surfaces, type="nuancier", defaut=defaut, valeurs=valeurs, css=css,
                  filtre=True, portee=portee)
