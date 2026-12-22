# Salon, aménagement (page salon-v4.html) : les meubles qui ne sont pas fabriqués (canapé, desserte, meuble bas,
# table, chaises, table basse, siège), la déco, les finitions, les dégagements, la recherche de tables, les rendus,
# VERSION et CHANGEMENTS. La pièce est dans ../piece.py ; l'enfilade et les étagères, qui ont leur document, sont
# importées de meubles/enfilade.py et de meubles/etageres.py (une seule source pour leur emprise).
#
# Ce fichier ne contient que des données, reprises de 3d/salon/modele.py (V4.26) dans le même ordre : MEUBLES est la
# liste de l'ancien modèle, bloc pour bloc. Toute modification se fait ici, jamais dans le HTML.
#
# Cotes en cm : x vers l'est depuis le mur ouest, y vers le sud depuis le mur nord, z depuis le sol fini.

import math

from commun.rendu_cache import CacheRendu
from meubles.enfilade import BLOCS as BLOCS_ENFILADE, ENFILADE, MODULES, VOLUME_ENFILADE  # noqa: F401
from meubles.etageres import (BLOCS as BLOCS_ETAGERES, CHARGE_LIVRES, DISPOSITIONS, ETAGERES,  # noqa: F401
                              METRES_ETAGERES, MONTANTS, NIVEAUX, TABLETTES)
from pieces.salon.piece import (BAIE, CLIM, COFFRE, DECROCHE, ENVELOPPE, EP, PASSAGE, POUTRE, Bloc, Cyl, H,  # noqa: F401
                                L, P)

VERSION = "V4.39"

# versions figées de l'aménagement, déjà dans archives/ (une copie chacune) : (version affichée par la page, chemin
# sous site/). La V3.1 est celle que la V4.0 a archivée.
FIGEES_ANCIENNES = (("V3.1", "archives/salon-amenagement-v3.1.html"), ("V2.1", "archives/salon-amenagement-v2.html"),
                    ("V1", "archives/salon-amenagement-v1.html"))

# coupes de la page (plan.py) : position du plan de coupe
COUPE_A = 70     # x, regard vers l'ouest : enfilade et étagères
COUPE_B = 480    # x, regard vers l'est : desserte et baie
COUPE_D = 300    # y, regard vers le sud : meuble bas, écran, clim

# ------------------------------------------------------------------ finitions
# sol : le carrelage de l'entrée (V4.27), effet travertin beige d'après photo, carreaux de 60 × 60, pose droite ;
# murs : même blanc chaud que la cuisine (piste Farrow & Ball Wimborne White) ; plinthes de l'entrée (8 × 1,5, Galet)
from pieces.entree.amenagement.document import CARRELAGE  # noqa: E402
PLINTHES = dict(h=8, ep=1.5, couleur="#EBE7E4", nom="Galet (Plum Living), comme dans l'entrée")
FINITION_MURS = dict(couleur="#EFE9DC", nom="Blanc chaud, comme la cuisine (piste Farrow & Ball Wimborne White)")
# mur derrière la desserte (mur nord du décroché, x 414 → 544) : papier peint de la cuisine, Hermione (4murs,
# intissé, cerise noire et vert-de-gris), motif ≈ 64 cm répété en miroir dans la hauteur
PAPIER_PEINT = dict(nom="Hermione (4murs), intissé cerise noire et vert-de-gris, comme l'essai de la cuisine",
                    image="3d/textures/papier-hermione.png", motif=64, couleur="#4B2E3B")

# ------------------------------------------------------------------ meubles
# ① enfilade et ② étagères : leurs documents ; le reste ci-dessous, dans l'ordre de l'ancien modèle
MEUBLES = BLOCS_ENFILADE + BLOCS_ETAGERES

# ------------------------------------------------------------------ ③ canapé, mur nord, dans l'angle de la bibliothèque
# Dos au mur nord, tourné vers le sud ; une allée de 60 devant l'enfilade pour en ouvrir les portes.
ALLEE_ENFILADE = 60
# IKEA SÖDERHAMN 3 places avec accoudoirs, housse Gunnared gris moyen : 198 × 99 × 83, assise 186 × 48 à 40, 519 €
CANAPE = dict(x0=ENFILADE["p"] + ALLEE_ENFILADE, l=198, p=99, assise=40, dos=83, accoudoir=6, dossier=22,
              nom="IKEA SÖDERHAMN 3 places, Gunnared gris moyen", prix=519,
              url="https://www.ikea.com/fr/fr/p/soederhamn-canape-3-places-gunnared-gris-moyen-s69528099/")
CANAPE["x1"] = CANAPE["x0"] + CANAPE["l"]
_c = CANAPE
MEUBLES += [
    Bloc("canape", "canape_assise", _c["x0"], _c["x1"], 0, _c["p"], 10, _c["assise"], etiq="③"),
    Bloc("canape", "canape_dossier", _c["x0"], _c["x1"], 0, _c["dossier"], _c["assise"], _c["dos"]),
    Bloc("canape", "canape_accoudoir_o", _c["x0"], _c["x0"] + _c["accoudoir"], 0, _c["p"], _c["assise"], 62),
    Bloc("canape", "canape_accoudoir_e", _c["x1"] - _c["accoudoir"], _c["x1"], 0, _c["p"], _c["assise"], 62),
]

# ------------------------------------------------------------------ ④ desserte et platine vinyle, à côté de la baie
# Contre le mur nord, dans le décroché nord-est (x 414 → 544), à côté de la baie : rien devant le vitrage (V4.3).
# Façade vers le sud ; les vinyles sont rangés en rangées est-ouest, dos vers la pièce.
# Sur 4 roulettes (Ø 5, 8 de haut, deux à frein côté façade) : on la tire pour le ménage ou pour la sortir du coin.
# Deux niveaux de vinyles debout (pochettes 31,5 + 2 de jeu pour les attraper), platine sur le dessus.
DESSERTE = dict(x0=DECROCHE["x0"] + 1, x1=L - 1, y0=DECROCHE["y"] + 1, y1=DECROCHE["y"] + 46, z1=82, roulettes=8,
                niveaux=[10, 46], ep=2)
_d = DESSERTE
MEUBLES.append(Bloc("desserte", "desserte_dessus", _d["x0"], _d["x1"], _d["y0"], _d["y1"], _d["z1"] - _d["ep"], _d["z1"],
                    etiq="④"))
for z in _d["niveaux"]:
    MEUBLES.append(Bloc("desserte", f"desserte_tablette_{z}", _d["x0"], _d["x1"], _d["y0"], _d["y1"], z - _d["ep"], z))
for x in (_d["x0"], _d["x1"] - _d["ep"]):
    MEUBLES.append(Bloc("desserte", f"desserte_joue_{x}", x, x + _d["ep"], _d["y0"], _d["y1"], _d["roulettes"], _d["z1"]))
for x in (_d["x0"] + 5, _d["x1"] - 5):
    for y in (_d["y0"] + 5, _d["y1"] - 5):
        MEUBLES.append(Cyl("pied", f"desserte_roulette_{x}_{y}", x, y, 2.5, 0, _d["roulettes"]))
for z0 in _d["niveaux"]:
    MEUBLES.append(Bloc("vinyles", f"vinyles_{z0}", _d["x0"] + _d["ep"] + 2, _d["x1"] - _d["ep"] - 2,
                        _d["y0"] + 6, _d["y0"] + 6 + 31.5, z0, z0 + 31.5, contenu="vinyles"))
_xm = (_d["x0"] + _d["x1"]) / 2
PLATINE = Bloc("platine", "platine", _xm - 22.5, _xm + 22.5, _d["y0"] + 4, _d["y0"] + 40, _d["z1"], _d["z1"] + 14)
MEUBLES.append(PLATINE)
CM_VINYLES = 2 * (_d["x1"] - _d["x0"] - 2 * _d["ep"] - 4)         # deux rangées de 31,5 de profondeur
VINYLES = round(CM_VINYLES / 0.35)                                   # ≈ 3,5 mm par disque sous pochette

# ------------------------------------------------------------------ ⑧ meuble bas face au canapé, écran de projection
# Le mur sud, en face du canapé, sert d'écran : un meuble bas style enfilade scandinave, peu profond (35) pour laisser
# la place à la table ouverte, centré sur le canapé ; l'image commence 25 au-dessus.
CONSOLE = dict(l=160, p=35, z1=55, pieds=15)
CONSOLE["x0"] = (CANAPE["x0"] + CANAPE["x1"]) / 2 - CONSOLE["l"] / 2
CONSOLE["x1"] = CONSOLE["x0"] + CONSOLE["l"]
CONSOLE["y1"] = P - 1
CONSOLE["y0"] = CONSOLE["y1"] - CONSOLE["p"]
_k = CONSOLE
MEUBLES.append(Bloc("caisson", "console_caisson", _k["x0"], _k["x1"], _k["y0"] + 2, _k["y1"], _k["pieds"], _k["z1"],
                    etiq="⑧"))
for k in range(3):     # trois façades : deux portes et un abattant au milieu (box, lecteur, câbles)
    a = _k["x0"] + _k["l"] * k / 3
    MEUBLES.append(Bloc("facade", f"console_facade_{k}", a + 0.2, a + _k["l"] / 3 - 0.2, _k["y0"], _k["y0"] + 2,
                        _k["pieds"] + 0.2, _k["z1"] - 0.2, contenu="box, câbles" if k == 1 else ""))
for x in (_k["x0"] + 8, _k["x1"] - 10):
    for y in (_k["y0"] + 6, _k["y1"] - 8):
        MEUBLES.append(Cyl("pied", f"console_pied_{x}_{y}", x, y, 1.6, 0, _k["pieds"]))
# image 16/9 de 200 de large, centrée sur le canapé ; vidéoprojecteur au plafond au-dessus du canapé
ECRAN = dict(l=200, bas=CONSOLE["z1"] + 25)
ECRAN["h"] = round(ECRAN["l"] * 9 / 16)
ECRAN["x0"] = (CANAPE["x0"] + CANAPE["x1"]) / 2 - ECRAN["l"] / 2
ECRAN["x1"] = ECRAN["x0"] + ECRAN["l"]
PROJECTEUR = dict(cx=(CANAPE["x0"] + CANAPE["x1"]) / 2, cy=50, l=30, p=25, z0=226)
PROJECTEUR["recul"] = P - PROJECTEUR["cy"]                            # distance de projection
PROJECTEUR["rapport"] = PROJECTEUR["recul"] / ECRAN["l"]             # rapport de projection nécessaire
MEUBLES += [
    Bloc("projection", "ecran", ECRAN["x0"], ECRAN["x1"], P - 1, P, ECRAN["bas"], ECRAN["bas"] + ECRAN["h"]),
    Bloc("projecteur", "projecteur", PROJECTEUR["cx"] - PROJECTEUR["l"] / 2, PROJECTEUR["cx"] + PROJECTEUR["l"] / 2,
         PROJECTEUR["cy"] - PROJECTEUR["p"] / 2, PROJECTEUR["cy"] + PROJECTEUR["p"] / 2, PROJECTEUR["z0"],
         PROJECTEUR["z0"] + 12),
    Cyl("pied", "projecteur_tige", PROJECTEUR["cx"], PROJECTEUR["cy"], 1.5, PROJECTEUR["z0"] + 12, H),
]


# ------------------------------------------------------------------ ⑤ table ronde à volets et allonges
# Type « Louis-Philippe » (souvent d'occasion). Au quotidien, ronde Ø 100 (volets levés) avec 4 chaises, dans l'angle
# sud-est, face à la baie ; pour recevoir, on la tire au milieu et on ajoute 4 allonges de 45 : ovale 280 × 100
# est-ouest, entre le canapé et le meuble bas. Une Ø 90 plafonne vers 190 ouverte (8 à 10 couverts).
# Les 8 chaises pliantes de plus sont rangées dans le kafoutche extérieur.
# ouverte : centrée entre l'enfilade et le mur est ; ronde : à 104 du mur est et 96 du mur sud (V4.17, recalée sur
# les murs relevés)
TABLE = dict(cx=(ENFILADE["p"] + L) / 2, d=100, allonges=4, allonge=45, z1=75, ep=3, pied=(18, 18),
             ronde=(L - 104, P - 96))
TABLE["cy"] = (CANAPE["p"] + CONSOLE["y0"]) / 2                      # à égale distance du canapé et du meuble bas
TABLE["r"] = TABLE["d"] / 2
TABLE["ouvert"] = TABLE["d"] + TABLE["allonges"] * TABLE["allonge"]
CONFIGS = {"f": dict(nom="quotidien", chaises=4), "o": dict(nom="ouverte", chaises=12, long=TABLE["ouvert"])}
_t = TABLE
_rx, _ry = TABLE["ronde"]
MEUBLES.append(Bloc("table", "table_plateau_f", _rx - _t["r"], _rx + _t["r"], _ry - _t["r"], _ry + _t["r"],
                    _t["z1"] - _t["ep"], _t["z1"], etiq="⑤", config="f"))
for sx in (-1, 1):
    for sy in (-1, 1):
        MEUBLES.append(Cyl("pied", f"table_pied_f_{sx}_{sy}", _rx + sx * _t["pied"][0], _ry + sy * _t["pied"][1], 2.5,
                           0, _t["z1"] - _t["ep"], config="f"))
# ouverte
_s = (TABLE["ouvert"] - TABLE["d"]) / 2                             # demi-longueur des allonges
CONFIGS["o"]["s"] = _s
MEUBLES.append(Bloc("table", "table_plateau_o", _t["cx"] - _s - _t["r"], _t["cx"] + _s + _t["r"],
                    _t["cy"] - _t["r"], _t["cy"] + _t["r"], _t["z1"] - _t["ep"], _t["z1"], etiq="⑤", config="o"))
for sx in (-1, 1):
    for sy in (-1, 1):
        MEUBLES.append(Cyl("pied", f"table_pied_o_{sx}_{sy}", _t["cx"] + sx * (_s + _t["pied"][0]),
                           _t["cy"] + sy * _t["pied"][1], 2.5, 0, _t["z1"] - _t["ep"], config="o"))

# chaises 45 × 45, assise à 46, dossier à 85 ; centre à 12,5 au-delà du bord (assise glissée de 10 sous le plateau)
CHAISE = dict(l=45, assise=46, dos=85, recul=12.5)


def _chaises_table(s, n):
    """n chaises à pas égal sur le contour décalé de l'ovale, une à chaque bout : (x, y, angle vers l'extérieur)."""
    r = TABLE["r"] + CHAISE["recul"]
    cx, cy = TABLE["cx"], TABLE["cy"]
    arc = math.pi * r
    per = 4 * s + 2 * arc
    o = []
    for k in range(n):
        d = (k * per / n) % per                                      # depuis le bout est, vers le sud
        if d < arc / 2:                                              # demi-cercle est, moitié sud
            a = d / r
            o.append((cx + s + r * math.cos(a), cy + r * math.sin(a), math.degrees(a)))
        elif d < arc / 2 + 2 * s:                                    # grand côté sud, vers l'ouest
            o.append((cx + s - (d - arc / 2), cy + r, 90))
        elif d < 1.5 * arc + 2 * s:                                  # demi-cercle ouest
            a = math.pi / 2 + (d - arc / 2 - 2 * s) / r
            o.append((cx - s + r * math.cos(a), cy + r * math.sin(a), math.degrees(a)))
        elif d < 1.5 * arc + 4 * s:                                  # grand côté nord, vers l'est
            o.append((cx - s + (d - 1.5 * arc - 2 * s), cy - r, -90))
        else:                                                        # demi-cercle est, moitié nord
            a = 1.5 * math.pi + (d - 1.5 * arc - 4 * s) / r
            o.append((cx + s + r * math.cos(a), cy + r * math.sin(a), math.degrees(a)))
    return o


_rc = TABLE["r"] + CHAISE["recul"]
CHAISES = {"f": [(_rx + _rc * math.cos(math.radians(a)), _ry + _rc * math.sin(math.radians(a)), a)
                 for a in (45, 135, 225, 315)],
           "o": _chaises_table(_s, CONFIGS["o"]["chaises"])}
CHAISES_PLIANTES = CONFIGS["o"]["chaises"] - CONFIGS["f"]["chaises"]
PAS_CHAISES = (4 * _s + 2 * math.pi * (TABLE["r"] + CHAISE["recul"])) / CONFIGS["o"]["chaises"]


def chaise_blocs(cx, cy, a, cfg, i):
    """Emprise d'une chaise tournée (assise, puis dossier côté extérieur) pour les coupes."""
    n = f"chaise_{cfg}_{i}"
    c, s, h = math.cos(math.radians(a)), math.sin(math.radians(a)), CHAISE["l"] / 2
    ex, ey = h * (abs(c) + abs(s)), h * (abs(s) + abs(c))
    bx, by = cx + c * (h - 2), cy + s * (h - 2)                  # milieu du dossier
    dx, dy = h * abs(s) + 2, h * abs(c) + 2
    return [Bloc("chaise", n, cx - ex, cx + ex, cy - ey, cy + ey, 0, CHAISE["assise"], config=cfg),
            Bloc("chaise", n + "_dos", bx - dx, bx + dx, by - dy, by + dy, CHAISE["assise"], CHAISE["dos"],
                 config=cfg)]


for cfg, lst in CHAISES.items():
    for i, (x, y, a) in enumerate(lst):
        MEUBLES += chaise_blocs(x, y, a, cfg, i)

# suspension au-dessus de la table du quotidien : Ø ≈ moitié de la table, 75 au-dessus du plateau
SUSPENSION = dict(d=50, z0=150, z1=172)
MEUBLES.append(Cyl("lampe", "suspension", _rx, _ry, SUSPENSION["d"] / 2, SUSPENSION["z0"], SUSPENSION["z1"]))

# ------------------------------------------------------------------ ⑥ table basse, ⑦ siège (DYVLINGE ou chilienne)
# IKEA UGGLERUM plaqué noyer, 130 × 65 × 43 (149 €, modèle 3D sur la fiche) : 2/3 du canapé, angles adoucis,
# pieds effilés ; dessus à 43, à peine au-dessus de l'assise (40) ; à 40 du canapé.
# Table ouverte, elle se range debout sur son grand côté dans l'allée devant le module nord de l'enfilade
# (43 d'épaisseur, 65 de haut).
TABLE_BASSE = dict(l=130, p=65, z1=43, ecart=40, nom="IKEA UGGLERUM plaqué noyer", prix=149,
                   url="https://www.ikea.com/fr/fr/p/ugglerum-table-basse-plaque-noyer-60627980/")
_tb = TABLE_BASSE
_tbx = (CANAPE["x0"] + CANAPE["x1"]) / 2 - _tb["l"] / 2
_tby = CANAPE["p"] + _tb["ecart"]
_ax = ENFILADE["p"] + (ALLEE_ENFILADE - _tb["z1"]) / 2
TABLE_BASSE["pos"] = {"f": (_tbx, _tby, _tbx + _tb["l"], _tby + _tb["p"]), "o": (_ax, 2, _ax + _tb["z1"], 2 + _tb["l"])}
_x0, _y0, _x1, _y1 = TABLE_BASSE["pos"]["f"]
MEUBLES.append(Bloc("table_basse", "table_basse_f", _x0, _x1, _y0, _y1, _tb["z1"] - 10, _tb["z1"], etiq="⑥", config="f"))
for px in (_x0 + 20, _x1 - 23):
    for py in (_y0 + 2, _y1 - 5):
        MEUBLES.append(Bloc("pied", f"table_basse_f_pied_{px}_{py}", px, px + 3, py, py + 3, 0, _tb["z1"] - 10, config="f"))
_x0, _y0, _x1, _y1 = TABLE_BASSE["pos"]["o"]
MEUBLES.append(Bloc("table_basse", "table_basse_o", _x0, _x1, _y0, _y1, 0, _tb["p"], etiq="⑥", config="o"))
# ⑦ siège pivotant IKEA DYVLINGE (63 × 75 × 68, assise 43), tourné vers le canapé, pieds avant sur le tapis ;
# table ouverte, il recule contre le mur nord, à côté de la desserte.
DYVLINGE = dict(l=63, p=75, h=68, assise=43, prix=189,
                url="https://www.ikea.com/fr/fr/p/dyvlinge-siege-pivotant-kelinge-orange-00581918/",
                pos={"f": (322, 108), "o": (340, 52)})                 # angle nord-ouest de l'emprise


def _dyvlinge(cfg, x0, y0):
    d = DYVLINGE
    x1, y1 = x0 + d["p"], y0 + d["l"]
    return [Bloc("fauteuil", f"dyvlinge_{cfg}_assise", x0, x1, y0, y1, 25, d["assise"], etiq="⑦", config=cfg,
                 assise="dyv"),
            Bloc("fauteuil", f"dyvlinge_{cfg}_dos", x1 - 18, x1, y0, y1, d["assise"], d["h"], config=cfg, assise="dyv"),
            Cyl("pied", f"dyvlinge_{cfg}_pied", (x0 + x1) / 2, (y0 + y1) / 2, 2.5, 3, 25, config=cfg, assise="dyv"),
            Cyl("pied", f"dyvlinge_{cfg}_etoile", (x0 + x1) / 2, (y0 + y1) / 2, 30, 0, 3, config=cfg, assise="dyv")]


for cfg, (x0, y0) in DYVLINGE["pos"].items():
    MEUBLES += _dyvlinge(cfg, x0, y0)
# ⑦ variante : chilienne (transat), 130 × 60 dépliée, tête à l'est ; table ouverte, pliée contre le mur sud.
CHILIENNE = dict(l=60, long=130, x0=318, y0=100, pliee=12)
_ch = CHILIENNE
MEUBLES += [
    Bloc("chilienne", "chilienne_toile", _ch["x0"], _ch["x0"] + _ch["long"], _ch["y0"], _ch["y0"] + _ch["l"], 25, 40,
         etiq="⑦", config="f", assise="chil"),
    Bloc("chilienne", "chilienne_dos", _ch["x0"] + _ch["long"] - 40, _ch["x0"] + _ch["long"], _ch["y0"],
         _ch["y0"] + _ch["l"], 40, 95, config="f", assise="chil"),
    Bloc("chilienne", "chilienne_pliee", 60, 60 + _ch["l"], P - 1 - _ch["pliee"], P - 1, 0, 120,
         etiq="⑦", config="o", assise="chil"),
]

# ------------------------------------------------------------------ décoration (bouton Déco)
# Tapis, luminaires, plantes, cadres et livres : indicatifs, ils ne comptent pas dans les dégagements.
DECO = []
# tapis : un seul, sous le coin canapé (pas sous la table à manger). 250 × 180 : 25 de plus que le canapé de chaque
# côté, pieds avant du canapé dessus (20), il dépasse la table basse de 65 et reçoit les pieds avant du siège :
# il réunit le canapé, la table basse et le siège en un seul coin.
TAPIS = dict(l=250, p=180, sous_canape=20)
TAPIS["x0"] = (CANAPE["x0"] + CANAPE["x1"]) / 2 - TAPIS["l"] / 2
TAPIS["x1"] = TAPIS["x0"] + TAPIS["l"]
TAPIS["y0"] = CANAPE["p"] - TAPIS["sous_canape"]
TAPIS["y1"] = TAPIS["y0"] + TAPIS["p"]
DECO.append(Bloc("tapis", "tapis_salon", TAPIS["x0"], TAPIS["x1"], TAPIS["y0"], TAPIS["y1"], 0, 1, deco=True))
# luminaires : lampadaire de lecture contre l'accoudoir est du canapé, derrière l'épaule de qui est dans le siège
# (hors du passage devant la desserte) ; lampe à poser sur l'enfilade (sous la 1re tablette) ; petite lampe au bout
# est de la desserte
LAMPADAIRE = dict(cx=CANAPE["x1"] + 17, cy=62, base=15, abat=20, z=(118, 142))
DECO += [Cyl("lampe_pied", "lampadaire_socle", LAMPADAIRE["cx"], LAMPADAIRE["cy"], LAMPADAIRE["base"], 0, 3, deco=True),
         Cyl("lampe_pied", "lampadaire_tige", LAMPADAIRE["cx"], LAMPADAIRE["cy"], 1, 3, LAMPADAIRE["z"][0], deco=True),
         Cyl("lampe", "lampadaire_abat_jour", LAMPADAIRE["cx"], LAMPADAIRE["cy"], LAMPADAIRE["abat"], *LAMPADAIRE["z"],
             deco=True)]
for nom, cx, cy, z0, h, r in (("enfilade", 22, 40, ENFILADE["z1"], 36, 14), ("desserte", DESSERTE["x1"] - 16, DESSERTE["y0"] + 18, DESSERTE["z1"], 35, 11)):
    DECO += [Cyl("lampe_pied", f"lampe_{nom}_pied", cx, cy, 5, z0, z0 + h - 16, deco=True),
             Cyl("lampe", f"lampe_{nom}_abat_jour", cx, cy, r, z0 + h - 18, z0 + h, deco=True)]
# plantes : une grande à droite du meuble bas, hors de l'image et loin de la clim (air froid et sec) ;
# des branches sur l'enfilade
for nom, cx, cy, r, h in (("sud", CONSOLE["x1"] + 52, P - 21, 16, 160),):
    DECO += [Cyl("pot", f"pot_{nom}", cx, cy, r, 0, 35, deco=True),
             Cyl("plante", f"plante_{nom}", cx, cy, r + 6, 35, h, deco=True)]
DECO += [Cyl("pot", "vase_enfilade", 22, 205, 8, ENFILADE["z1"], ENFILADE["z1"] + 28, deco=True),
         Cyl("plante", "branches_enfilade", 22, 205, 12, ENFILADE["z1"] + 28, ENFILADE["z1"] + 36, deco=True)]
# cadres : au-dessus du canapé, une paire 55 × 70 espacée de 8 (118 de large ≈ 2/3 du canapé), centrée, bas à 20 du
# dossier ; au-dessus de la desserte, 80 × 60 centré, bas à 135 pour ouvrir le capot de la platine. Mur sud : écran.
_xc = (CANAPE["x0"] + CANAPE["x1"]) / 2
_zc = CANAPE["dos"] + 20
CADRES = [(_xc - 59, _xc - 4, 0, _zc, _zc + 70), (_xc + 4, _xc + 59, 0, _zc, _zc + 70),
          (_xm - 40, _xm + 40, DECROCHE["y"], 135, 195)]
for i, (x0, x1, y, z0, z1) in enumerate(CADRES):
    DECO.append(Bloc("cadre_mur", f"cadre_{i}", x0, x1, y, y + 3, z0, z1, deco=True))
# livres sur les tablettes (sauf celle du haut, à 32 du plafond) : rangées de hauteurs variées, des vides pour les
# objets ; les livres se posent devant les montants (et devant les chevilles arrière)
_alea = [23, 27, 30, 21, 25, 28, 24, 22, 29, 26]
_bx0, _bx1 = MONTANTS["p"] + 1, ETAGERES["x1"] - 4
_haut = ETAGERES["zs"][-1]
for k, (z, ty0, ty1, _) in enumerate(ETAGERES["tablettes"]):
    if z == _haut:
        continue
    y, n = ty0 + 4, 0
    while y < ty1 - 40:                                   # le bout sud de chaque tablette reçoit un objet
        l = 26 + 10 * ((k + n) % 4)                       # longueur de la rangée
        h = _alea[(k * 3 + n) % len(_alea)]
        DECO.append(Bloc("livres", f"livres_{k}_{n}", _bx0, _bx1, y, min(y + l, ty1 - 30), z, z + h, deco=True))
        y += l + (14 if (k + n) % 3 == 0 else 3)
        n += 1
# objets : un au bout sud de chaque tablette à livres, et la tablette du haut garnie de deux petites plantes
# retombantes et d'un vase ; hauteurs ≤ 2/3 de l'espace libre pour que les objets respirent
_xo = (MONTANTS["p"] + ETAGERES["x1"]) / 2
_objets = [("objet", 7, 22), ("pot", 7, 11), ("objet", 11, 8), ("objet", 6, 16)]
for k, (z, ty0, ty1, _) in enumerate(t for t in ETAGERES["tablettes"] if t[0] != _haut):
    role, r, h = _objets[k % len(_objets)]
    DECO.append(Cyl(role, f"objet_e{k}", _xo, ty1 - 18, r, z, z + h, deco=True))
    if role == "pot":
        DECO.append(Cyl("plante", f"plante_e{k}", _xo, ty1 - 18, 10, z + h, z + h + 13, deco=True))
_, _ty0, _ty1, _ = next(t for t in ETAGERES["tablettes"] if t[0] == _haut)
DECO.append(Cyl("objet", "vase_haut", _xo, (_ty0 + _ty1) / 2, 6, _haut, _haut + 17, deco=True))
for nom, y in (("ha", _ty0 + 22), ("hb", _ty1 - 22)):
    DECO += [Cyl("pot", f"pot_{nom}", _xo, y, 8, _haut, _haut + 11, deco=True),
             Cyl("plante", f"plante_{nom}", _xo, y, 12, _haut + 11, _haut + 21, deco=True)]
# table basse : pile de deux livres d'art et un bol en bois (un tiers du plateau au plus, le reste libre pour poser)
_tx0, _ty0, _tx1, _ty1 = TABLE_BASSE["pos"]["f"]
_zt = TABLE_BASSE["z1"]
DECO += [Bloc("livre", "livre_tb_1", _tx0 + 18, _tx0 + 50, _ty0 + 14, _ty0 + 39, _zt, _zt + 3, deco=True, config="f"),
         Bloc("livre", "livre_tb_2", _tx0 + 21, _tx0 + 47, _ty0 + 17, _ty0 + 37, _zt + 3, _zt + 5.5, deco=True, config="f"),
         Cyl("objet", "bol_tb", _tx1 - 35, (_ty0 + _ty1) / 2, 13, _zt, _zt + 8, deco=True, config="f")]
# table ronde : un vase bas au centre (sous la suspension, ≤ 30 de haut pour se voir par-dessus)
DECO.append(Cyl("objet", "vase_table", *TABLE["ronde"], 6, TABLE["z1"], TABLE["z1"] + 24, deco=True, config="f"))
# baie : un seul rideau de lin écru, sur rail sous le plafond, tiré au sud sur le trumeau (au nord, la desserte) ;
# replié, ≈ 60 de plis dont 15 sur le bord du vitrage ; déplié, il couvre toute la baie (≈ 2 fois sa largeur de tissu)
RIDEAU = dict(y0=BAIE["y1"] - 15, y1=BAIE["y1"] + 45, p=12, rail=250, nom="lin écru lavé, sur rail au plafond")
DECO += [Bloc("rideau", "rideau_baie", L - 2 - RIDEAU["p"], L - 2, RIDEAU["y0"], RIDEAU["y1"], 0.5, RIDEAU["rail"] - 1,
              deco=True),
         Bloc("tringle", "rail_rideau", L - 10, L - 6, BAIE["y0"] - 8, RIDEAU["y1"], RIDEAU["rail"] - 1, RIDEAU["rail"] + 1,
              deco=True)]
# pistes non dessinées (page, section Déco)
PISTES_DECO = [
    ("Plaid", "sur le dossier du DYVLINGE ou l'accoudoir ouest du canapé, laine ou lin épais, ton rouille ou olive pour "
              "répondre à l'orange du siège"),
    ("Enceintes", "pour la platine : une paire d'enceintes bibliothèque sur pieds de part et d'autre de la desserte, ou "
                  "actives sur ses deux bouts (la petite lampe passe alors sur l'enfilade)"),
    ("Pochette du moment", "une tablette porte-vinyles fine (≈ 4 cm) sur le papier peint, à côté du cadre, pour exposer "
                           "l'album qui tourne"),
    ("Panier", "un grand panier en osier pour les plaids, au pied du meuble bas, côté ouest"),
    ("Bougies", "bougeoirs en laiton ou céramique sur l'enfilade et la table ronde, pour le soir"),
]
MEUBLES += DECO

# ------------------------------------------------------------------ dégagements (cotés sur le plan)
_o = CONFIGS["o"]
DEGAGEMENTS = dict(
    canape_table=TABLE["cy"] - TABLE["r"] - CANAPE["p"],
    table_sud=CONSOLE["y0"] - TABLE["cy"] - TABLE["r"],
    bout_ouest=TABLE["cx"] - _o["long"] / 2 - ENFILADE["p"],
    bout_est=L - (TABLE["cx"] + _o["long"] / 2),
    derriere_chaises=TABLE["cy"] - TABLE["r"] - CHAISE["recul"] - CHAISE["l"] / 2 - CANAPE["p"],
    canape_basse=TABLE_BASSE["ecart"],
    canape_console=CONSOLE["y0"] - CANAPE["p"],
)

# ------------------------------------------------------------------ tables qui se replient (recherche du 11/10/2026)
# (type, modèle, repliée, ouverte, places, prix, source)
TABLES_REPLIABLES = [
    ("Ronde à volets et allonges", "dessin V4.6 (à chiner)", "Ø 100 (≈ 50 de large volets baissés)",
     "280 × 100 avec 4 allonges de 45", "4 / 12 (serré)", "—", ""),
    ("Ronde extensible Ø 90", "Kaufland PERO (stratifié, pied hêtre)", "Ø 90", "Ø 190", "4 à 10", "409 €",
     "https://www.kaufland.fr/product/501274403/"),
    ("Ronde Louis-Philippe Ø 120", "reproduction chêne, 4 allonges de 50 (1stDibs)", "Ø 120", "≈ 320 × 120", "12",
     "—", "https://www.1stdibs.com/fr/meubles/tables/tables-de-salle-%C3%A0-manger/table-ronde-extensible-de-style-louis-philippe-en-ch%C3%AAne-massif-et-4-feuilles/id-f_24516482"),
    ("Ovale à volets et allonges", "Louis-Philippe, antiquaire (exemple)", "59 × 118 (volets baissés)",
     "100 × 118, 229 avec 3 allonges", "12 annoncées (serré)", "2 200 €",
     "https://www.antiguedades-en-francia.es/item/120656/small-oval-table-with-3-extensions-xixth"),
    ("Console extensible", "Konte Design Gaiole (bois, acier oxydé)", "90 × 45", "295 × 90 (5 rallonges de 50)",
     "12", "789 € (soldé)", "https://www.kontedesign.com/fr/p/console-gaiole-en-bois-et-acier-oxyde-90x45-cm-extensible-a-90x295-cm/"),
    ("Console extensible", "Vente-unique Evolve (frêne blanc)", "90 × 42", "302 × 90 (5 rallonges de 52, rangées dans la console)",
     "12 à 14", "840 €", "https://www.vente-unique.com/p/console-extensible-90x42-302-cm-evolve-frene-blanc"),
    ("Rectangulaire extensible", "IKEA TJÄRKIL (plaqué noyer, acier noir)", "180 × 100", "235 puis 290 × 100 (2 allonges)",
     "8 annoncées (12 en serrant) ; essayée en V4.16, jugée moche", "599 €",
     "https://www.ikea.com/fr/fr/p/tjaerkil-table-extensible-noir-plaque-noyer-70630454/"),
    ("Rectangulaire extensible", "IKEA KARSKÄR (hévéa massif)", "240 × 100", "300 × 100", "6 à 10 annoncées", "499 €",
     "https://www.ikea.com/fr/fr/p/karskaer-table-extensible-hevea-00611265/"),
    ("Rectangulaire extensible", "IKEA STRANDTORP (brun, pieds acier)", "150 × 95", "205 puis 260 × 95", "4 à 10", "549 €",
     "https://www.ikea.com/fr/fr/p/strandtorp-table-extensible-brun-80388587/"),
    ("Ronde extensible", "IKEA SKANSNÄS (hêtre plaqué brun)", "Ø 115", "170 × 115", "4 à 6 (8 ouverte)", "699 €",
     "https://www.ikea.com/fr/fr/p/skansnaes-table-extensible-brun-hetre-plaque-70563237/"),
    ("Table à abattants", "IKEA NORDEN", "26 × 80", "152 × 80", "2 à 4 (6 serrés)", "—",
     "https://www.dimensions.com/element/ikea-norden-gateleg-table"),
]
# rendus 3D : (titre, version du modèle rendue, [(vue, nom de la variante)])
RENDUS = [("Vue isométrique depuis le sud-est (murs sud et est coupés) : table ronde, DYVLINGE, UGGLERUM, déco (rideau coupé avec le mur est) ; étagères sur montants percés de la page Étagères", "V4.25",
           [("iso", "Chêne"), ("iso_noyer", "Noyer")]),
          ("Vue isométrique opposée, depuis le nord-ouest (murs nord et ouest coupés, avec les cadres et le papier peint) : "
           "écran et meuble bas, baie et rideau, table ronde", "V4.20",
           [("iso_no", "Chêne"), ("iso_no_noyer", "Noyer")])]

COUPE_C = TABLE["cy"]  # y, regard vers le nord : à travers la table (plan.py)

CHANGEMENTS = [
    ("V4.39", "22/12/2026",
     "Onglet 3D : tout le mobilier et la décoration ont de vraies formes (siège, chilienne, lampes, rideau, desserte et vinyles, meuble bas, "
     "livres, cadres, plantes, vases, projecteur, baie). Si une forme ne se charge pas, son volume simple revient. Aucune cote ne change."),
    ("V4.38", "22/12/2026",
     "Onglet 3D : le canapé, la table basse, la table à manger et les chaises ont de vraies formes, redessinées d'après les cotes. "
     "La table basse y est en noyer, comme son modèle ; elle ne suit plus le choix du bois. Aucune cote ne change."),
    ("V4.37", "22/12/2026",
     "Nouvel onglet Contrôles : passages table fermée et ouverte, place derrière les chaises, portes et tiroirs de l'enfilade contre la table "
     "basse et le canapé, butée du mur nord, baie et rideau, climatisation, faisceau du projecteur depuis ses sept places, et l'origine des "
     "cotes. Un défaut s'y lit avec ses solutions ; rien n'est corrigé. Aucun meuble ni cote ne change."),
    ("V4.36", "22/12/2026",
     "Nouvel onglet 3D : le salon à tourner, avec l'enfilade et les étagères de leurs fiches (portes et tiroirs s'ouvrent), les autres "
     "meubles en volumes simples, les murs effacés et les mesures au toucher. La table, le siège, la décoration et le bois suivent "
     "« Personnaliser » ; le projecteur se place comme dans l'onglet Projection, avec son faisceau. Aucun meuble ni cote ne change."),
    ("V4.35", "22/12/2026",
     "Vues iso : le dos des meubles posés contre un mur coupé (enfilade, étagères, canapé, desserte, meuble bas) n'est plus noir, "
     "une lumière d'appoint l'éclaire ; la tache noire au sol, sous la baie, a disparu (ombre du rideau coupé). "
     "Aucun meuble ni cote ne change. Rendus 3D refaits."),
    ("V4.34", "22/12/2026",
     "Enfilade : ses douze pieds carrés noirs, lus dans sa fiche, remplacent les quatre pieds ronds en bois sur les coupes et les rendus. "
     "Rendus 3D refaits."),
    ("V4.33", "22/12/2026",
     "Liens réparés : « Montrer sur le plan » et les adresses de l'enfilade et du canapé ouvrent de nouveau la fiche du meuble, "
     "et non l'onglet Projection. Aucune position ni cote ne change."),
    ("V4.32", "30/11/2026",
     "Projection : fiche Son-Vidéo intégrée. Montage au plafond prévu par XGIMI (plafond avant et arrière) ; angle de "
     "projection latérale de 40° au plus pour la correction automatique (note de la fiche 4K : les sept positions "
     "restent sous 25°) ; image conseillée de 60″ à 150″ (≈ 118″ partout) ; 1600 lumens mesurés en mode "
     "Performance, les nits sont un plafond ; contraste, bruit, poids, consommation et prix (749 € au Black "
     "Friday, 999 € d'habitude)."),
    ("V4.31", "30/11/2026",
     "Projection : le décalage vertical s'appuie sur le relevé d'un propriétaire (avis Reddit republié par XGIMI : "
     "à plat, bas de l'image à peu près à la hauteur du projecteur) ; sensibilité donnée (±12 : 7 points de puce au "
     "plus, même ordre des positions) ; perte de résolution de la correction et du zoom numérique sourcée."),
    ("V4.30", "30/11/2026",
     "Projection : tableau des distances recommandées par XGIMI (100″ à 150″), qui confirme le rapport 0,98 → 1,30 ; "
     "la correction ±40° est retirée (elle venait d'une fiche de l'ancien Elfin Flip, pas du 4K) ; le manuel V1.0 "
     "(guide de démarrage) ne donne pas le décalage vertical, qui reste à mesurer."),
    ("V4.29", "30/11/2026",
     "Projection : le faisceau part de l'objectif vers les quatre coins de l'image brute, le trapèze tireté est "
     "nommé « avant correction », le rectangle « après correction ». La fiche sépare les faits sourcés (rapport, "
     "lumens, montage au plafond à l'envers) de ce qui n'est publié nulle part (décalage vertical). "
     "Aucune visée ne dépasse la correction de ±40°."),
    ("V4.28", "30/11/2026",
     "Onglet Projection, après l'Explication : pour le vidéoprojecteur XGIMI Elfin Flip 4K, sept positions (plafond "
     "et tablette au-dessus du canapé, table d'appoint, enfilade, tablettes 122, 157 et 192), chacune avec le plus "
     "grand écran du mur sud sur la coupe D-D, le faisceau, le cadre brut avant correction, la part de la puce "
     "utilisée et la luminosité."),
    ("V4.27", "17/11/2026",
     "Rendus refaits avec le sol de l'entrée (carrelage effet travertin beige d'après photo, 60 × 60) et des plinthes "
     "visibles au pied des murs, 8 de haut, teinte Galet comme dans l'entrée."),
    ("V4.26", "30/10/2026",
     "Enfilade de 60 de profond au lieu de 45 (demande du client). L'allée de 60 devant elle est gardée : le canapé, "
     "la table basse, le tapis, le meuble bas, l'écran et le projecteur, centrés sur le canapé, glissent de 15 vers "
     "l'est ; la table, centrée entre l'enfilade et le mur est, de 7,5. Rendus 3D non refaits."),
    ("V4.25", "29/10/2026",
     "Enfilade : trois caissons de 80 (240 au lieu de 257,6), centrée sur le mur ouest avec 8,8 libres de chaque "
     "côté ; les étagères, centrées sur le même axe, ne bougent pas."),
    ("V4.25", "29/10/2026",
     "Rendu iso (chêne et noyer) refait avec les étagères de la page Étagères : montants noirs, tablettes d'une seule "
     "pièce entaillées autour des montants, arêtes arrondies, chevilles rondes. Le rendu prend désormais les étagères "
     "dans etageres.pieces_3d(). Vue nord-ouest non refaite (V4.20)."),
    ("V4.24", "29/10/2026",
     "Les meubles à fabriquer ont leur page, comme le meuble linge de la salle de bain : Étagères (montants percés "
     "et tablettes entaillées) et Enfilade, avec plans, matériaux, débit, achats et prix. L'étude des étagères "
     "quitte cette page pour la page Étagères ; ici, un résumé et les liens."),
    ("V4.23", "29/10/2026",
     "Étagères : tablette entaillée autour des montants (choix du client) à la place des broches. La tablette va "
     "jusqu'au mur (32 de profondeur, entaille 4,7 × 7,1 à chaque montant) ; deux chevilles en acier Ø 10 par "
     "montant la pincent : une devant, dessous, qui porte, une derrière, dessus, qui l'empêche de basculer. Les "
     "montants ont deux colonnes de trous sur leurs flancs. Profil, vues de dessus, charges et achats refaits."),
    ("V4.22", "29/10/2026",
     "Étude des étagères : vues de dessus niveau par niveau (montants, tablettes, broches, enfilade dessous), avec "
     "les entraxes et les profondeurs. Modèle inchangé."),
    ("V4.21", "29/10/2026",
     "Étude des étagères sur montants percés, d'après un modèle vu par le client : 5 montants en pin massif peint en "
     "noir, 4,5 × 7, espacés de 55, vissés au mur au-dessus de l'enfilade sans toucher ni le sol ni le meuble "
     "(z 110 → 229), percés tous les 5 ; 5 tablettes en chêne massif de 2,7, décalées, posées chacune sur 2 à 5 "
     "montants par des broches en acier Ø 12 enfilées dans leur chant arrière (7,8 m de tablettes au lieu de 10,3). "
     "Section d'étude : mécanisme, charges, fixation selon la cloison, débit, achats estimés. Rendus non refaits."),
    ("V4.20", "11/10/2026",
     "Rendu 3D : vue isométrique opposée, depuis le nord-ouest (murs nord et ouest et plafond coupés), en chêne et en "
     "noyer. Modèle inchangé."),
    ("V4.19", "11/10/2026",
     "Variante TJÄRKIL retirée (bouton Modèle et rendus) ; la page Relevé est supprimée, toutes ses cotes sont dans le "
     "modèle. Passe déco : rideau de lin écru tiré au sud de la baie sur rail au plafond ; objets sur les étagères "
     "(vase, petite plante, bol, et la tablette du haut garnie de deux plantes retombantes et d'un vase) ; deux livres "
     "d'art et un bol sur la table basse ; vase au centre de la table ronde. Pistes non dessinées : plaid, enceintes, "
     "pochette du moment, panier, bougies. Rendus refaits."),
    ("V4.18", "11/10/2026",
     "Rendus refaits avec les cotes relevées et le mobilier recalé (V4.12 → V4.17) : vue iso (chêne et noyer) et "
     "variante TJÄRKIL (fermée et ouverte)."),
    ("V4.17", "11/10/2026",
     "Mobilier recalé sur les cotes relevées (547 × 367) : table ronde à 104 du mur est et 96 du mur sud, comme "
     "avant (centre 443, 271, suspension au-dessus) ; table ouverte centrée entre l'enfilade et le mur est (296) ; "
     "grande plante et lampe de la desserte recollées au mur. Le reste se calait déjà sur les murs."),
    ("V4.16", "11/10/2026",
     "Bouton Modèle : table Louis-Philippe ou IKEA TJÄRKIL (plaqué noyer, bouts arrondis, 599 €). TJÄRKIL fermée "
     "180 × 100 nord-sud dans l'angle sud-est, 4 chaises ; ouverte 290 × 100 à la place de la Louis-Philippe ouverte, "
     "12 chaises (5 par côté à pas de 52, une à chaque bout). Rendus de la variante (modèle 3D IKEA, fermée en "
     "retirant les allonges) : fermée et ouverte. Les rendus iso et iso_noyer datent de la V4.11."),
    ("V4.15", "11/10/2026",
     "Hauteur sous plafond relevée : 254,5 (au lieu de 250). Poutre tout le long du mur sud, dessous à 231,7 (22,8 "
     "de retombée), même saillie que le coffre sud-ouest (17, supposée). La clim (cotes toujours supposées) descend "
     "sous la poutre : 200 → 230."),
    ("V4.14", "11/10/2026",
     "Décroché nord-est relevé : 131 de long (B), il commence à 416 du mur ouest (au lieu de 414). La desserte, "
     "calée dans le décroché, passe à 129 de large."),
    ("V4.13", "11/10/2026",
     "Passage : un cadre de chaque côté, le cadre sud collé au coffre. Les deux cadres se partagent les 10,4 qui "
     "restent (367 − 17 − 257,6 − 82), soit 5,2 chacun ; le passage de 82 va de 262,8 à 344,8."),
    ("V4.12", "11/10/2026",
     "Cotes de la pièce corrigées d'après le relevé du client (page Relevé) : 547 × 367 (au lieu de 544 × 358) ; "
     "décroché nord-est de 10 (au lieu de 3) ; baie à 62,5 du décroché et 90 du coin sud, soit 204,5 de large ; "
     "passage de 82 à 257,6 + 10 du coin nord, sans cadre au sud ; coffre plein 32 × 17 dans l'angle sud-ouest. "
     "Le mobilier garde ses positions ; rendus non refaits."),
    ("V4.11", "11/10/2026",
     "Coussins jaunes retirés. Table basse = IKEA UGGLERUM plaqué noyer 130 × 65 × 43 (149 €), modèle 3D de la fiche "
     "dans le rendu ; table ouverte, elle se range debout sur son grand côté dans l'allée de l'enfilade. Desserte "
     "vinyle sur 4 roulettes (8 de haut) : dessus à 82, niveaux de vinyles à 10 et 46. Tables extensibles IKEA "
     "ajoutées à la recherche (TJÄRKIL 180 → 290 × 100, KARSKÄR 240 → 300, STRANDTORP 150 → 260, SKANSNÄS ronde "
     "Ø 115 → 170) : aucune ronde ne dépasse 170 ouverte, aucune n'est annoncée pour 12."),
    ("V4.10", "11/10/2026",
     "Rendu : variante noyer (vue iso_noyer) où tout le chêne (enfilade, étagères, desserte, table basse, meuble "
     "bas) passe en noyer ; bouton Chêne / Noyer sous le titre du rendu."),
    ("V4.9", "11/10/2026",
     "Canapé SÖDERHAMN en housse Gunnared gris moyen (519 €, assise à 40 relevée sur la fiche). Trois coussins "
     "velours jaune moutarde (déco). Mur derrière la desserte (mur nord du décroché) en papier peint Hermione, celui "
     "essayé dans la cuisine. Rendu iso refait (la fiche Gunnared n'a pas de modèle 3D : géométrie du modèle Fridtuna, "
     "tissu reteinté en gris)."),
    ("V4.8", "11/10/2026",
     "Canapé = IKEA SÖDERHAMN 3 places avec accoudoirs, 198 × 99 × 83 (au lieu de 200 × 90) : la table ouverte "
     "se recentre entre lui et le meuble bas (61,5 de chaque côté). Rendu : modèles 3D IKEA du SÖDERHAMN et du "
     "DYVLINGE (fichiers .glb de la vue 3D des fiches produit, 3d/modeles/ikea/) à la place des volumes simplifiés."),
    ("V4.7", "11/10/2026",
     "Sol carrelé (grès cérame 60 × 60 effet pierre claire, pose droite, teinte à choisir) ; murs et plinthes du même "
     "blanc chaud que la cuisine (#EFE9DC, piste Wimborne White). Premier rendu 3D : vue isométrique depuis le "
     "sud-est (3d/salon/rendu.py, just salon-rendu), table ronde, DYVLINGE, déco."),
    ("V4.6", "11/10/2026",
     "Mur sud = écran de projection : meuble bas style enfilade scandinave 160 × 35 × 55 face au canapé, image "
     "200 × 112 au-dessus, vidéoprojecteur au plafond au-dessus du canapé (recul 308). Clim existante sur le mur "
     "sud, tout à l'est (plante déplacée hors du souffle). Table Ø 100 au lieu de 120 (Ø 90 : 190 ouverte au plus, "
     "8 à 10 couverts) : 280 × 100 ouverte avec 4 allonges, entre le canapé et le meuble bas. Siège pivotant IKEA "
     "DYVLINGE à la place de la chilienne, bouton Siège DYVLINGE / chilienne. Lampadaire déplacé contre "
     "l'accoudoir est du canapé (il gênait le passage devant la desserte). Table ouverte : table basse debout dans "
     "l'allée de l'enfilade, DYVLINGE contre le mur nord. Coupe D-D sur le mur sud."),
    ("V4.5", "11/10/2026",
     "Plus de tapis sous la table à manger. Proportions revues : tapis 250 × 180 (25 de plus que le canapé de chaque "
     "côté, pieds avant du canapé et de la chilienne dessus) ; table basse ovale 105 × 55 × 38 ; paire de cadres "
     "55 × 70 au-dessus du canapé (118 de large, bas à 20 du dossier) ; cadre 80 × 60 au-dessus de la desserte, bas à "
     "135 pour le capot de la platine ; cadre à côté de la baie retiré (la grande plante suffit) ; lampadaire de "
     "lecture abaissé (abat-jour 104 → 128, sous le cadre de la desserte) ; suspension Ø 60 au-dessus de la table ronde."),
    ("V4.4", "11/10/2026",
     "Bouton Déco (barre du haut) : tapis sous la table basse, "
     "lampadaire liseuse près de la chilienne, lampes à poser sur l'enfilade et la desserte, plantes (angle sud-est, mur sud, branches sur l'enfilade) ; chilienne pliée contre le mur sud quand la table est ouverte, quatre "
     "cadres (au-dessus du canapé, de la desserte, à côté de la baie au-dessus de la plante) et des livres sur les étagères, sur le plan "
     "et les coupes."),
    ("V4.3", "11/10/2026",
     "Desserte contre le mur nord, dans le décroché nord-est : 128 × 45, façade au sud, à côté de la baie sans la "
     "masquer (≈ 700 vinyles). Table à volets et allonges laissée ronde au quotidien : Ø 120 avec 4 chaises dans "
     "l'angle sud-est, face à la baie, suspension au-dessus ; ouverte au milieu pour 12, les 8 chaises pliantes de "
     "plus sortent du kafoutche extérieur. Chilienne tournée vers le canapé, tête à l'est ; table basse poussée "
     "à côté du canapé quand la table est ouverte. Bouton Table ronde / ouverte."),
    ("V4.2", "11/10/2026",
     "Desserte 65 × 44 contre le trumeau nord de la baie (y 5 → 70). Table basse 100 × 50 devant le canapé (à 40) et "
     "chilienne 60 × 130 tournée vers lui. Table ovale à volets et allonges (type Louis-Philippe) : repliée 120 × 60 "
     "contre le mur sud au quotidien, ouverte 300 × 120 avec 4 allonges de 45 au milieu pour 12 ; ouverte, la table "
     "basse va dans l'angle nord-est et la chilienne se plie contre le mur est. Bouton Table repliée / ouverte. "
     "Section « Tables qui se replient » : consoles extensibles, table à volets, table à abattants, avec sources."),
    ("V4.1", "11/10/2026",
     "Desserte déplacée : elle n'est plus devant la baie mais contre le trumeau sud du mur est, au ras de la baie "
     "(80 × 45). Table ovale 110 de large à deux rallonges de 60 : 200 fermée (6 couverts), 320 ouverte (12 "
     "couverts, chaises à pas de 70) ; bouton Table ouverte / fermée sur le plan et la coupe C-C, à la place de "
     "4 / 12 couverts. Table recentrée (295, 224) : 79 entre le canapé et la table, 79 au sud."),
    ("V4.0", "11/10/2026",
     "Nouveau départ (source unique 3d/salon/modele.py → plan et coupes générés). Bibliothèque du mur ouest validée "
     "à sa place (258 utiles) : enfilade 258 × 45 × 80 sur pieds, trois modules de 86, et quatre étagères suspendues "
     "au-dessus (fixation à étudier). Canapé 200 × 90 dos au mur nord, dans l'angle de la bibliothèque. Desserte "
     "120 × 45 avec la platine vinyle devant le vantail nord de la baie. Table ronde Ø 130 à trois allonges "
     "(295 × 130, 12 couverts), bouton 4 / 12 couverts sur le plan et les coupes. La V3.1 est archivée."),
]


# ------------------------------------------------------------------ le document du site
# Ce qui entre dans l'empreinte des rendus (commun/rendu_cache.py) : la pièce, les étagères (leurs volumes sont rendus
# par rendu.py) et les données de ce module ; le script de rendu, ses volumes et 3d/rendu.py. Une seule variante,
# d'id vide : rendus/<caméra>.jpg, et <caméra>-noyer.jpg pour l'option Bois.
CACHE_RENDU = CacheRendu(variantes={"": ("pieces.salon.piece", "meubles.etageres",
                                         "pieces.salon.amenagement.document")},
                         code=("pieces/salon/amenagement/rendu.py", "pieces/salon/meubles.py", "3d/rendu.py"),
                         script="pieces/salon/amenagement/rendu.py", sortie=("SALON_SORTIE", "3d/sortie"),
                         apercu="SALON_APERCU", png="salon-{camera}.png",
                         reglages="pieces.salon.amenagement.options:essences_rendues")   # un Blender par bois rendu


# Construit à la demande : vues importe ce module.
def _document():
    from commun.modele import Changement, Document, Variante
    from pieces.salon.amenagement import dessins, options, projection, vues
    changements = tuple(Changement(v, d, t.replace(" · ", ", ")) for v, d, t in CHANGEMENTS)
    return Document("salon", "amenagement", "Aménagement", "amenagement",
                    (Variante("", "Principale", VERSION, changements, FIGEES_ANCIENNES),), vues.vues,
                    options=options.OPTIONS, css=dessins.CSS_DESSINS + projection.CSS)


def __getattr__(nom):
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = _document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
