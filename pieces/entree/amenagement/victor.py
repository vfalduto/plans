# Entrée, version Victor : variante de la V4.3 (document.py), même relevé, même entrée en India.
#
# Lu par les vues de l'entrée (vues.py, dessin_victor.py ; just site entree/amenagement) et par rendu.py (ENTREE_VARIANTE=victor,
# just rendu entree/amenagement). Les meubles sont décrits chacun dans son fichier (meubles/) ; ici, l'étagère flottante, le mur
# ouest et les petits objets.
#
# Différences avec la V4.3, dont elle est partie (celles avec la principale d'aujourd'hui : tableau de vues.py) :
#   - rien sous le tableau électrique (mur nord libre) ;
#   - meuble à chaussures bas à abattants à la place de la penderie, contre la face nord de la salle de bain, terminé
#     par un arrondi qui rejoint la façade du PAX ; deux étagères flottantes au-dessus ;
#   - penderie IKEA PAX contre la cloison de la salle de bain, à la place du premier module du meuble à chaussures et
#     du meuble haut ; angle arrondi retiré ;
#   - second module du meuble à chaussures retiré, sol libre sous les patères (planche retirée à la V1.6) ;
#   - miroir et cadres sur le mur ouest de l'entrée ;
#   - V1.6 : console sous le tableau électrique, coussin sur le banc, meuble haut au-dessus du banc.

import math
import sys

from meubles import banc_chaussures, console_entree, meuble_haut_entree, penderie_pax
from pieces.entree.amenagement import document
# noms de la pièce et de la principale que les dessins, les vues et rendu.py lisent à travers ce module (M.SOL,
# M.CARRELAGE…), comme dans document.py
from pieces.entree.piece import Bloc, EP, ENVELOPPE, H, H_PORTE, MURS, PORTES, SOL, SURFACE  # noqa: F401
from pieces.entree.amenagement.document import (CARRELAGE, INDIA, INTERPHONE, MUR_COULEUR, MUR_TEINTE,  # noqa: F401
                                                PATERE, PATERES, TABLEAU)

VERSION = "V2.10"

# ------------------------------------------------------------------ les meubles : un fichier chacun, dans meubles/
# Ces noms sont ceux que lisent le plan, les coupes et les textes ; leurs valeurs viennent des fiches.
CHAUSSURES = banc_chaussures.CHAUSSURES                          # ① le banc à chaussures, à abattants
COUSSIN = banc_chaussures.COUSSIN
COUSSIN_TEINTES, COUSSIN_DEFAUT = banc_chaussures.COUSSIN_TEINTES, banc_chaussures.COUSSIN_DEFAUT
CONSOLE = console_entree.CONSOLE                                 # ② console en face du banc, sous le tableau électrique
PENDERIE = penderie_pax.emprise("pax-couloir")                   # ③ penderie IKEA PAX
MEUBLE_HAUT = meuble_haut_entree.emprise("pax-couloir")          # ④ meuble haut, au-dessus de l'étagère
BANDEAU = dict(z0=PENDERIE["z1"], z1=H)
IKEA = penderie_pax.IKEA["pax-couloir"]
_haut, _haut_facades = meuble_haut_entree.blocs("pax-couloir")
_penderie, _penderie_facades = penderie_pax.blocs("pax-couloir")
POIGNEES = [*penderie_pax.poignees("pax-couloir"), *banc_chaussures.POIGNEES, *console_entree.POIGNEES,
            *meuble_haut_entree.poignees("pax-couloir")]

# ------------------------------------------------------------------ étagère flottante au-dessus du meuble à chaussures
# Fixations invisibles dans la cloison ; 25 de profondeur, à 160 pour garder la tête libre assis.
# V1.6 : l'étagère du haut (195) est retirée, le meuble haut prend sa place ; celle qui reste suit la forme du meuble
# (bout ouest au nu du PAX, coin nord-ouest R 12).
ETAGERES = dict(x0=CHAUSSURES["x0"], x1=192, y0=CHAUSSURES["y1"] - 25, y1=CHAUSSURES["y1"], z=(160,), ep=3, r=12)

# ------------------------------------------------------------------ mur ouest de l'entrée (V1.1) : cadres et miroir
# Du jambage de la pièce ouest (y 160) à l'interphone (y 335) : miroir 50 × 100 à coins arrondis juste au nord de
# l'interphone, puis une galerie de 4 cadres 30 × 40 (grille 2 × 2, 6 d'écart : cadres identiques, écarts égaux et
# serrés), centrée sur le mur libre entre la porte et le miroir et à la même hauteur que le centre du miroir (160).
MIROIR = dict(y0=INTERPHONE["y0"] - 8 - 50, y1=INTERPHONE["y0"] - 8, z0=110, z1=210, r=12)
CADRES = dict(l=30, h=40, ecart=6, colonnes=2, rangs=2, zc=(MIROIR["z0"] + MIROIR["z1"]) / 2, ep=2.5)
_lg = CADRES["colonnes"] * CADRES["l"] + (CADRES["colonnes"] - 1) * CADRES["ecart"]
_hg = CADRES["rangs"] * CADRES["h"] + (CADRES["rangs"] - 1) * CADRES["ecart"]
CADRES["yc"] = (160 + MIROIR["y0"]) / 2
CADRES["y0"], CADRES["y1"] = CADRES["yc"] - _lg / 2, CADRES["yc"] + _lg / 2
CADRES["z0"], CADRES["z1"] = CADRES["zc"] - _hg / 2, CADRES["zc"] + _hg / 2
APPLIQUE = dict(y=338, z=220)           # au-dessus des patères
# V1.6 : planche à chaussures retirée, il reste le banc. V1.9 : le bas de la PAX compte aussi : son fond, sous les
# manteaux (sous la tringle), reçoit une rangée de chaussures sur 75, autant qu'une
# étagère KOMPLEMENT 75 × 35 (3 paires, fiche IKEA).
PAIRES_MEUBLE = banc_chaussures.PAIRES
PAIRES_PAX = 3
PAIRES = PAIRES_MEUBLE + PAIRES_PAX

MEUBLES = [
    Bloc("tableau", "tableau", TABLEAU["x0"], TABLEAU["x1"], -1, 0.5, TABLEAU["z0"], TABLEAU["z1"], "tableau", mur="n"),
    *banc_chaussures.SOCLES, _penderie[0], *banc_chaussures.CORPS, *_haut, *console_entree.CORPS, *_penderie[1:],
    # mur ouest : miroir, interphone ; mur de la salle de bain : applique
    Bloc("miroir", "miroir", 0, 0.6, MIROIR["y0"], MIROIR["y1"], MIROIR["z0"], MIROIR["z1"], mur="o"),
    Bloc("interphone", "interphone", 0, 3, INTERPHONE["y0"], INTERPHONE["y1"], INTERPHONE["z0"], INTERPHONE["z1"], mur="o"),
    Bloc("applique", "applique", 104, 110, APPLIQUE["y"] - 6, APPLIQUE["y"] + 6, APPLIQUE["z"] - 6, APPLIQUE["z"] + 6, mur="e"),
] + [Bloc("plateau", f"etagere_{z}", ETAGERES["x0"], ETAGERES["x1"], ETAGERES["y0"], ETAGERES["y1"], z, z + ETAGERES["ep"],
          arrondi=ETAGERES["r"])
     for z in ETAGERES["z"]] \
  + [Bloc("patere", f"patere_{k}", 110 - PATERE["saillie"], 110, y - PATERE["d"] / 2, y + PATERE["d"] / 2,
          PATERE["z"] - PATERE["d"] / 2, PATERE["z"] + PATERE["d"] / 2, mur="e") for k, y in enumerate(PATERES)]

for i in range(CADRES["colonnes"]):
    for j in range(CADRES["rangs"]):
        _yc = CADRES["y0"] + i * (CADRES["l"] + CADRES["ecart"])
        _zc = CADRES["z0"] + j * (CADRES["h"] + CADRES["ecart"])
        MEUBLES.append(Bloc("cadre_mur", f"cadre_{i}{j}", 0, CADRES["ep"], _yc, _yc + CADRES["l"], _zc, _zc + CADRES["h"], mur="o"))

# façades : abattants, portes du meuble haut, portes de la penderie
MEUBLES += [*banc_chaussures.FACADES, *_haut_facades, *_penderie_facades]

# peinture India : comme la V4.3, à partir du nu nord de la penderie de la principale ; la penderie PAX aussi (V1.4)
_y = INDIA["y0"]
MEUBLES += [
    Bloc("india", "india_ouest", 0, 0.3, _y, 374, 0, H, mur="o"),
    Bloc("india", "india_sdb", 109.7, 110, 208, 374, 0, H, mur="e"),
    Bloc("india", "india_sud_o", 0, 2, 373.7, 374, 0, H, mur="s"),
    Bloc("india", "india_sud_e", 77, 110, 373.7, 374, 0, H, mur="s"),
    Bloc("india", "india_sud_linteau", 2, 77, 373.7, 374, H_PORTE, H, mur="s"),
    Bloc("india_plafond", "india_plafond", 0, 110, _y, 374, H - 0.3, H, mur="p"),
] + document.EMBRASURE_ENTREE    # V2.2 : embrasure de la porte d'entrée peinte, comme la principale

# ------------------------------------------------------------------ silhouettes de 1,75 m (rendus, homme semi-transparent
# de rendu.py) : au milieu du couloir devant le meuble à chaussures, et dans la branche d'entrée devant le miroir
POSITIONS_HUMAINS = {"couloir": (150, 95), "entree": (36, 300)}

# ------------------------------------------------------------------ dégagements (cm)
# V1.7 : coin nord-est du banc à chaussures (façade des abattants) → coin du mur qui sépare le salon du couloir et de
# la chambre (x 264, y 104), comme PAX_MUR dans la principale ; la cote 104 passe de x 230 à 310, hors de la diagonale.
BANC_MUR = dict(a=(CHAUSSURES["x1"], CHAUSSURES["y0"]), b=document.PAX_MUR["b"])
BANC_MUR["d"] = math.dist(BANC_MUR["a"], BANC_MUR["b"])
PASSAGES = [
    dict(a=(0, 245), b=(PENDERIE["x0"], 245), label=f"{PENDERIE['x0']}"),
    dict(a=BANC_MUR["a"], b=BANC_MUR["b"], label=f"{BANC_MUR['d']:.0f}"),
    dict(a=(0, 312), b=(110, 312), label="110"),
    dict(a=(150, CONSOLE["y1"]), b=(150, CHAUSSURES["y0"]), label=f"{CHAUSSURES['y0'] - CONSOLE['y1']}"),
    dict(a=(310, 104), b=(310, 208), label="104"),
]

# ------------------------------------------------------------------ vues 3D (rendu.py)
# silhouette de chaque caméra (les caméras elles-mêmes sont celles de la pièce)
HUMAINS = {"iso_no": "entree", "iso_so": "couloir", "iso_se": "entree"}

def volumes_rendu():
    """Ce qui entre dans l'empreinte des images, comme dans document.py : pas les teintes que la page recolore."""
    return document.rendu_de(sys.modules[__name__], "MEUBLES", "APPLIQUE", "CARRELAGE", "HUMAINS",
                             "POSITIONS_HUMAINS") | document.formes_de("pax-couloir")


# meubles touchables du plan, comme dans document.py ; plateau : hauteur plateau compris. Le mur ouest n'est pas un
# meuble et aucune constante ne décrit son décor d'un seul tenant : sa zone (cm) et son texte sont donnés tels quels.
ZONES = (
    dict(meuble="CHAUSSURES", plateau=True, principe=0, coupe="C", iso="no"),
    dict(meuble="PENDERIE", principe=1, coupe="B", iso="no"),
    dict(meuble="CONSOLE", principe=2, coupe="A", iso="so"),
    dict(x0=0, y0=215, x1=9, y1=350, principe=3, cotes="mur ouest de l'entrée", coupe="D", iso="se"),
)
RENDUS = [("iso_no", "Isométrique depuis le nord-ouest : banc à chaussures avec son coussin, étagère et meuble haut, "
                     "penderie PAX sur plinthe, patères au-dessus du sol libre"),
          ("iso_so", "Isométrique depuis le sud-ouest : console sous le tableau, penderie PAX, patères"),
          ("iso_se", "Isométrique depuis le sud-est, cloison de la salle de bain retirée : mur ouest en India avec cadres, "
                     "miroir et interphone ; dos de la penderie, banc, étagère et meuble haut"),
          ("couloir", "Debout devant la porte de la pièce ouest : banc à chaussures et son coussin, étagère, meuble haut, "
                      "penderie PAX sur plinthe")]

CHANGEMENTS = [
    ("V2.10", "23/12/2026", "Le meuble haut descend au niveau du caisson de la PAX (237,6 au lieu de 244) : même ligne, même hauteur de 12,4 jusqu'au plafond. Il perd 6,4 de hauteur. "
     "Le bandeau de la PAX revient jusqu'au mur du côté des patères : on ne voit plus le vide. Sa plinthe et sa cale prennent la teinte des plinthes. "
     "Tringle dessinée comme chez IKEA : une seule barre au milieu d'un cadre ; IKEA annonce environ 4 vestes et 8 chemises, la page disait 10 manteaux. Images refaites, avec les vraies formes."),
    ("V2.9", "23/12/2026", "Penderie PAX posée plus bas, sur une cale de 1,6 au lieu d'un socle de 8 : la plinthe sous ses portes fait 8, comme celle du banc. "
     "Les portes gardent leur place IKEA sur le caisson (de 8 à 237,4). Le bandeau du plafond passe de 6 à 12,4. "
     "Le meuble haut ne change pas : il dépasse le caisson de la PAX de 6,4."),
    ("V2.8", "23/12/2026", "Penderie PAX : portes remontées à la hauteur du montage IKEA, leur haut au ras du haut du caisson ; il n'y a plus de fente au-dessus. "
     "Elles étaient dessinées centrées, 2,9 trop bas. Le caisson est dessiné avec sa plinthe (6,4 visibles sous les portes) et son fond à la bonne hauteur."),
    ("V2.7", "23/12/2026", "Onglet 3D : vraies formes des meubles, des portes et des objets, à la place des boîtes ; portes, tiroirs et abattants s'ouvrent toujours. "
     "Penderie PAX redessinée d'après sa fiche, sans fichier d'IKEA. Les prochaines images montreront les mêmes formes ; celles de la page datent d'avant."),
    ("V2.6", "22/12/2026", "Onglet Contrôles : porte d'entrée, ouvertures, passages, prise fibre, interphone, basculement, meuble haut "
     "et cotes à mesurer. Changer une teinte ne périme plus les images. 3D : la porte d'entrée s'ouvre du bon côté."),
    ("V2.5", "22/12/2026", "Onglet 3D : la pièce à tourner, portes, tiroirs et abattants à ouvrir, murs effacés devant. Il suit "
     "les teintes et les bois de « Personnaliser »."),
    ("V2.4", "22/12/2026", "Un fichier par meuble : banc à chaussures et console ont le leur ; le meuble haut et la penderie PAX "
     "partagent celui de la version principale, avec leurs réglages. Aucun meuble ne change."),
    ("V2.3", "22/12/2026", "Tableau « Différences » refait : il comparait à une ancienne version principale (penderie "
     "84 × 40, angle R 25, meuble haut en travers de l'entrée, 24 paires). Il compare maintenant à la version principale "
     "en cours et lit ses mesures dans le modèle. Aucun meuble ne change."),
    ("V2.2", "30/11/2026", "Embrasure de la porte d'entrée (tableaux et dessous du linteau) peinte comme l'entrée, "
     "comme dans la principale : plus de bande claire à côté de la porte dans les vues iso."),
    ("V2.1", "30/11/2026", "Essence du bois au choix dans « Personnaliser » : chêne, chêne miel (d'origine) ou noyer, "
     "pour le banc, l'étagère, le meuble haut, son fileur et la console. Coupes et rendus suivent à la volée."),
    ("V2.0", "17/11/2026", "Meuble haut arrêté au haut du caisson de la PAX (244) au lieu du plafond, avec au-dessus un "
     "fileur de chêne de 6 jusqu'au plafond, en retrait de l'épaisseur des portes comme le bandeau de la PAX."),
    ("V1.9", "17/11/2026", "Compte des paires corrigé : il prend aussi le fond de la PAX, sous les manteaux (≈ 3 "
     "paires), soit ≈ 11 paires au lieu de 8."),
    ("V1.8", "17/11/2026", "Plan corrigé : la porte de la pièce ouest s'ouvre vers l'intérieur de cette pièce, pas dans "
     "le couloir."),
    ("V1.7", "17/11/2026", "Plan : cote en diagonale du coin nord-est du banc à chaussures au coin du mur qui sépare le "
     f"salon de la chambre ({BANC_MUR['d']:.0f} cm). Console : un tiroir sous le plateau, entre les pieds (façade de "
     f"{CONSOLE['tiroir']}, {CONSOLE['prof_tiroir']} de profondeur). Plinthes murales le long des murs du couloir "
     "dans les rendus."),
    ("V1.6", "17/11/2026", "Penderie PAX posée sur une plinthe de 8, comme dans la principale, dans le prolongement de "
     "celle du banc (même nu, 4 en retrait des portes) ; caisson de 8 à 244, bandeau de 6. Planche à chaussures sous les "
     "patères retirée : sol libre, 110 de passage. Console de chêne 90 × 30 à 80 sous le tableau électrique, en face du "
     "banc. Coussin de 6 sur le banc, teinte au choix dans « Personnaliser ». Étagère du haut retirée. Bout du banc "
     "repris de la principale : volume plein en chêne au coin arrondi R 12 (au lieu du quart de cercle R 37). Meuble "
     "haut de la même forme que le banc au-dessus de l'étagère, de 195 au plafond, fermé par deux portes de placard "
     "de 42."),
    ("V1.5", "13/11/2026", "Sélecteur « Teinte » dans la barre du haut : les 52 teintes Plum Living (40 laques de "
     "façade, 30 peintures murales, relevées sur plum-living.com), groupées selon la gamme. Il change ensemble toutes "
     "les surfaces India : plan, coupes et vues 3D, sans un rendu par couleur (rendu neutre + masque, recoloré par "
     "un filtre SVG : un mur bien éclairé prend la teinte affichée par Plum Living). Choix gardé d'une page de l'entrée à l'autre. Constat : India "
     "n'existe pas en peinture murale chez Plum Living."),
    ("V1.4", "13/11/2026", "Arrondi retravaillé : le meuble à chaussures prend la profondeur du PAX porte comprise "
     "(37) et son bout est un quart de cercle de rayon 37 centré sur le coin de la salle de bain, tangent à la façade "
     "du PAX et à celle des abattants, sans plat ; socle de 8 en retrait de 4 qui suit le même arc. Étagères flottantes "
     "arrondies au bout ouest (R 25, même centre), prolongées jusqu'au flanc du PAX. PAX (caisson, portes, bandeau) "
     "peint en India comme les murs de l'entrée. Silhouette semi-transparente de 1,75 m dans les vues isométriques."),
    ("V1.3", "13/11/2026", "Banc remplacé par un meuble à chaussures bas, comme celui de la V4.3 mais d'un seul niveau "
     "et plus profond : 35, deux abattants de 42 (≈ 8 paires), plateau vide-poche à 53. Il se prolonge vers l'ouest "
     "jusqu'à la façade du PAX par un quart de cercle plein de rayon 35. Passage de 73 entre l'arrondi et le mur ouest, "
     "173 entre le meuble et le mur nord ; étagères flottantes gardées au-dessus."),
    ("V1.2", "13/11/2026", "Penderie et meuble haut remplacés par une penderie IKEA PAX : caisson 75 × 35 × 236, portes "
     "FORSAND blanches 50 et 25 × 229, tringle KOMPLEMENT pour cintres de face, deux tablettes en haut à la place du "
     "meuble haut, bandeau de 14 jusqu'au plafond (≈ 165 € hors charnières). Passage devant la penderie 73 au lieu de "
     "70. Planche à chaussures allongée à 89 pour reprendre les 8 cm libérés."),
    ("V1.1", "13/11/2026", "Meuble haut déplacé au-dessus de la penderie (mêmes nus, 83 × 40, de 204 au plafond, laque "
     "India) : il ne dépasse plus du coin de la salle de bain. Banc rehaussé à 50 (étagère à chaussures à 24). Angle "
     "arrondi et ses étagères retirés : 110 de passage à cet endroit. Planche à chaussures sous les patères, dessus à 25 "
     "sur deux pieds, chaussures dessous et dessus ; elle sert de butée à la porte d'entrée. Miroir 50 × 100 sur le mur "
     "ouest, à côté de l'interphone, et galerie de 4 cadres 30 × 40 entre la porte de la pièce ouest et le miroir."),
    ("V1.0", "13/11/2026", "Variante tirée de l'entrée V4.3 selon les choix de Victor : plus rien sous le tableau "
     "électrique ; banc à chaussures (84 × 40, deux niveaux de chaussures) et deux étagères flottantes à la place de la "
     "penderie, contre la face nord de la salle de bain ; penderie (83 × 40, haut à 204, laque India) contre la cloison "
     "de la salle de bain juste après l'angle arrondi, à la place du premier module à chaussures ; second module "
     "supprimé, patères gardées. Angle arrondi élargi à R 40 pour suivre la penderie ; miroir sur la porte sud de la "
     "penderie ; applique au-dessus des patères."),
]
