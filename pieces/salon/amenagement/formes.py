"""Formes des meubles et de la décoration du salon pour l'onglet 3D, aux cotes du plan (commun/formes.py en dit le format).

Dessinées ici, d'après les cotes et l'allure de chaque meuble : aucun fichier de fabricant n'est repris. Plantes en pot, vases et bols :
modèles CC0 allégés (commun/modeles/SOURCES.md). Les volumes simples du plan restent la mesure ; une forme tient dans l'emprise de son
élément, sauf ce que HORS_VOLUME annonce.

`de(nom, blocs)` rend [(matière ou "", formes ou modèle posé)] ; `blocs` : {nom du bloc: (x0, x1, y0, y1, z0, z1)}.
"""
import math
import random

from commun.formes import bande, barre, boite, contour, coussin, feuille, poser, tour
from pieces.salon.amenagement import document as M

# élément : (côtés où il dépasse, rangs de la boîte), ce que la fiche en dit
HORS_VOLUME = {
    "Canapé": ((4,), "Pieds indicatifs : le plan ne les dessine pas."),
    "Suspension": ((5,), "Fil indicatif, jusqu'au plafond."),
    "Chilienne": ((4,), "Montants indicatifs, jusqu'au sol."),
    "Baie": ((0, 1), "Cadres indicatifs."),
}
LIVRES = ("livre_a", "livre_b", "livre_c", "lin", "nuit", "livre_d", "image")      # dos des livres, couleurs d'écran indicatives


def canape():
    """(tissu, pieds) : socle, deux coussins d'assise, deux grands coussins de dossier inclinés, deux petits, accoudoirs minces."""
    c = M.CANAPE
    x0, x1, p, a, h, dos = c["x0"], c["x1"], c["p"], c["accoudoir"], c["assise"], c["dos"]
    haut = next(b.z1 for b in M.MEUBLES if b.nom == "canape_accoudoir_o")
    milieu, bas = (x0 + x1) / 2, 13
    tissu = [coussin(x0 + a - 2, x1 - a + 2, 4, p - 1, bas, h - 12, 4), coussin(x0 + 2, x1 - 2, 0, 9, bas, haut, 4)]
    tissu += [coussin(x, x + a, 0, p - 5, bas, haut, a / 2) for x in (x0, x1 - a)]
    for g, d in ((x0 + a, milieu), (milieu, x1 - a)):
        tissu.append(coussin(g + 0.3, d - 0.3, 9, p, h - 14, h, 6, 2.5))
        tissu.append(coussin(g + 3, d - 3, 16, 32, h - 1, dos - 1, 7, 4.5, ("x", 13, (g, 24, h))))
        tissu.append(coussin(g + 17, d - 17, 32, 44, h - 1, h + 25, 5, 3.5, ("x", 20, (g, 38, h))))
    pieds = [barre((x, y, 0), (x, y, bas + 1), 1.2) for x in (x0 + 9, x1 - 9) for y in (9, p - 9)]
    return tissu, pieds


def table_basse(config):
    """Plateau mince tenu entre quatre pieds ronds qui s'affinent, deux longues traverses et deux courtes ; rangée debout, la même
    sur son grand côté, le plateau vers la pièce."""
    t = M.TABLE_BASSE
    x0, y0, *_ = t["pos"][config]
    l, p, h = t["l"], t["p"], t["z1"]
    ici = (lambda u, v, z: (x0 + u, y0 + v, z)) if config == "f" else (lambda u, v, z: (x0 + z, y0 + u, v))

    def boite(u0, u1, v0, v1, z0, z1, r):
        a, b = ici(u0, v0, z0), ici(u1, v1, z1)
        return coussin(*(v for q in zip(a, b) for v in q), r)

    entree, r = next(b.x0 for b in M.MEUBLES if b.nom.startswith("table_basse_f_pied")) - t["pos"]["f"][0] + 1.5, 2.2
    res = [boite(0, l, r, p - r, h - 2.5, h - 0.5, 0.8)]
    for v in (r, p - r):
        res += [barre(ici(u, v, 0), ici(u, v, h), 1.4, r) for u in (entree, l - entree)]
        res.append(boite(entree, l - entree, v - 0.9, v + 0.9, h - 8.5, h - 4.5, 0.6))
    return res + [boite(u - 0.9, u + 0.9, r, p - r, h - 8.5, h - 4.5, 0.6) for u in (entree, l - entree)]


def table(config):
    """Plateau au bord adouci, rond ou ovale, et quatre pieds ronds qui s'affinent vers le bas."""
    t = M.TABLE
    pieds = [b for b in M.MEUBLES if b.nom.startswith(f"table_pied_{config}")]
    bas, haut, r = t["z1"] - t["ep"], t["z1"], t["r"]
    if config == "f":
        cx, cy = t["ronde"]
        plateau = tour(cx, cy, [(r - 1.5, bas), (r - 0.4, bas + 0.6), (r, bas + 1.5), (r - 0.4, haut - 0.6), (r - 1.2, haut)])
    else:
        s, angles = M.CONFIGS["o"]["s"], [math.pi * k / 16 for k in range(17)]
        bord = [(t["cx"] + s + r * math.sin(a), t["cy"] - r * math.cos(a)) for a in angles]
        bord += [(t["cx"] - s - r * math.sin(a), t["cy"] + r * math.cos(a)) for a in angles]
        plateau = contour(bord, bas, haut, 1.3)
    return [plateau] + [barre((b.cx, b.cy, 0), (b.cx, b.cy, bas), b.r * 0.65, b.r) for b in pieds]


def chaise():
    """Une chaise autour de (0, 0), dossier vers l'est : assise adoucie, quatre pieds minces qui s'écartent vers le bas, deux
    montants et un dossier légèrement penchés."""
    c, h = M.CHAISE, M.CHAISE["l"] / 2
    z, dos = c["assise"], c["dos"]
    res = [coussin(-h, h - 2, -h, h, z - 3, z, 1.4)]
    res += [barre((s * (h - 1.2), t * (h - 1.2), 0), (s * (h - 5), t * (h - 5), z - 2.5), 1.1, 1.7) for s in (-1, 1) for t in (-1, 1)]
    res += [barre((h - 5, t * (h - 5), z - 1), (h - 1.8, t * (h - 5), dos - 5), 1.5, 1.1) for t in (-1, 1)]
    return res + [coussin(h - 4, h - 1.8, -h, h, dos - 21, dos - 0.5, 1, 0, ("y", 5, (h - 3, 0, dos - 10)))]


# ------------------------------------------------------------------ sièges
def dyvlinge(blocs):
    """Coque mince, assise bombée, dossier penché vers l'arrière, pied central et étoile de quatre barres. Tourné vers l'ouest."""
    x0, x1, y0, y1, z0, z1 = next(b for n, b in blocs.items() if n.endswith("assise"))
    *_, haut = next(b for n, b in blocs.items() if n.endswith("dos"))
    ex0, ex1, ey0, ey1, *_ = next(b for n, b in blocs.items() if n.endswith("etoile"))
    cx, cy, r = (ex0 + ex1) / 2, (ey0 + ey1) / 2, (ex1 - ex0) / 2 - 1.5
    tissu = [coussin(x0 + 1, x1 - 14, y0, y1, z0 + 3, z1, 6, 2),
             coussin(x1 - 19, x1 - 6, y0, y1, z1 - 5, haut - 1, 6, 2.5, ("y", 14, (x1 - 13, cy, z1 - 3)))]
    pied = [coussin(x0 + 4, x1 - 13, y0 + 3, y1 - 3, z0, z0 + 3.5, 1.7), barre((cx, cy, 3), (cx, cy, z0 + 1), 2.5)]
    pied += [barre((cx + a * r * 0.7, cy + b * r * 0.7, 1.3), (cx, cy, 5), 1.2, 1.8) for a in (-1, 1) for b in (-1, 1)]
    return [("siege", tissu), ("acier", pied)]


def chilienne(blocs):
    """Deux cadres de bois croisés, une toile tendue du bas à l'ouest au haut du dossier à l'est."""
    x0, x1, y0, y1, *_ = blocs["chilienne_toile"]
    z, haut = blocs["chilienne_toile"][5], blocs["chilienne_dos"][5]
    bas, dos, creux = (x0 + 3, z - 3), (x1 - 3, haut - 2), (x0 + 72, 14)
    toile = [[(1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b for a, c, b in zip(bas, creux, dos)] for t in (k / 14 for k in range(15))]
    bois = []
    for y in (y0 + 2, y1 - 2):
        bois += [barre((x0 + 14, y, 1), (x1 - 3, y, haut - 2), 1.6), barre((x1 - 14, y, 1), (x0 + 3, y, z - 3), 1.6)]
    bois += [barre((x, y0 + 2, h), (x, y1 - 2, h), 1.4) for x, h in (bas, dos, (x0 + 16, 3), (x1 - 16, 3))]
    return [("siege", [bande(toile, y0 + 5, y1 - 5, 0.6, "y")]), ("bois_clair", bois)]


def chilienne_pliee(blocs):
    x0, x1, y0, y1, _, haut = blocs["chilienne_pliee"]
    m = (y0 + y1) / 2
    bois = [barre((x, y, 0), (x, y2, haut - 1.7), 1.6) for x in (x0 + 2, x1 - 2) for y, y2 in ((y0 + 2, m), (y1 - 2, m + 2.5))]
    bois += [barre((x0 + 2, y, h), (x1 - 2, y, h), 1.4) for y, h in ((m, haut - 2), (m, 6))]
    return [("bois_clair", bois), ("siege", [bande([(m - 1 + 2 * math.sin(k * math.pi / 8), 8 + (haut - 12) * k / 8) for k in range(9)], x0 + 5, x1 - 5, 0.6, "x")])]


# ------------------------------------------------------------------ meubles
def desserte(blocs):
    """Les planches du plan, arêtes adoucies, et quatre roulettes."""
    bois = [coussin(*b, 0.4) for n, b in blocs.items() if "roulette" not in n]
    roues = []
    for n, (x0, x1, y0, y1, z0, z1) in blocs.items():
        if "roulette" in n:
            y, r = (y0 + y1) / 2, (x1 - x0) / 2
            roues += [barre((x0 + 1.2, y, r), (x1 - 1.2, y, r), r), barre(((x0 + x1) / 2, y, r), ((x0 + x1) / 2, y, z1), 0.7)]
    return [("bois", bois), ("noir", roues)]


def vinyles(blocs):
    """Des pochettes debout, par paquets, hauteurs et teintes variées."""
    alea, tas = random.Random(4), {}
    for x0, x1, y0, y1, z0, z1 in blocs.values():
        x = x0
        while x < x1 - 1:
            e = min(alea.uniform(1.2, 3), x1 - x)
            tas.setdefault(alea.choice(("nuit", "nuit", *LIVRES)), []).append(boite(x + 0.06, x + e - 0.06, y0, y1 - alea.uniform(0, 1.2), z0, z1 - alea.uniform(0, 0.8)))
            x += e
    return list(tas.items())


def platine(blocs):
    x0, x1, y0, y1, z0, z1 = blocs["platine"]
    cx, cy, h = x0 + 19, (y0 + y1) / 2, z0 + 9
    bras = (x1 - 5, y0 + 8)
    noir = [coussin(x0, x1, y0, y1, z0 + 2, h, 1.2), tour(cx, cy, [(15.2, h), (15.2, h + 1.6), (15.2, h + 1.6), (0.3, h + 1.7)])]
    noir += [barre((x, y, z0), (x, y, z0 + 2.2), 2) for x in (x0 + 5, x1 - 5) for y in (y0 + 5, y1 - 5)]
    acier = [barre((*bras, h), (*bras, h + 4), 1.6), barre((*bras, h + 3.4), (cx + 10, cy + 6, h + 2.4), 0.5), tour(cx, cy, [(0.4, h + 1.6), (0.4, h + 3)]),
             boite(cx + 8.6, cx + 11, cy + 5, cy + 8, h + 1.8, h + 2.8)]
    return [("nuit", noir), ("acier", acier), ("livre_a", [tour(cx, cy, [(5, h + 1.7), (5, h + 1.85)])]),
            ("verre", [boite(x0, x1, y0, y0 + 0.5, h, z1)])]


def meuble_bas(blocs):
    """Caisson, trois façades séparées d'un jeu, une poignée fine en haut de chacune, pieds ronds qui s'affinent."""
    bois = [coussin(*blocs["console_caisson"], 0.6)] + [coussin(*b, 0.5) for n, b in blocs.items() if "facade" in n]
    poignees = [barre(((b[0] + b[1]) / 2 - 7, b[2] + 0.4, b[5] - 5), ((b[0] + b[1]) / 2 + 7, b[2] + 0.4, b[5] - 5), 0.4) for n, b in blocs.items() if "facade" in n]
    pieds = [barre(((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, 0), ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, b[5]), 1, (b[1] - b[0]) / 2) for n, b in blocs.items() if "pied" in n]
    return [("bois", bois + pieds), ("noir", poignees)]


def climatisation(blocs):
    x0, x1, y0, y1, z0, z1 = blocs["clim"]
    return [("blanc", [coussin(x0, x1, y0, y1, z0, z1, 4)]), ("nuit", [boite(x0 + 6, x1 - 6, y0 + 3, y0 + 9, z0 - 0.05, z0 + 0.4)])]


def baie(blocs):
    """Deux vantaux : un cadre blanc de 5 et sa vitre, de part et d'autre de l'emprise du plan."""
    cadres, vitres = [], []
    for x0, x1, y0, y1, z0, z1 in blocs.values():
        c, e = 5, 0.7
        cadres += [boite(x0 - e, x1 + e, y0, y0 + c, z0, z1), boite(x0 - e, x1 + e, y1 - c, y1, z0, z1),
                   boite(x0 - e, x1 + e, y0 + c, y1 - c, z0, z0 + c), boite(x0 - e, x1 + e, y0 + c, y1 - c, z1 - c, z1)]
        vitres.append(boite(x0 + 0.7, x1 - 0.7, y0 + c, y1 - c, z0 + c, z1 - c))
    return [("blanc", cadres), ("verre", vitres)]


# ------------------------------------------------------------------ lampes, textiles, cadres
def _abat_jour(b):
    """Un cône ouvert en haut et en bas, un peu plus étroit en haut."""
    x0, x1, y0, y1, z0, z1 = b
    r = (x1 - x0) / 2
    q = r * 0.86
    return tour((x0 + x1) / 2, (y0 + y1) / 2, [(r - 0.4, z0), (r, z0), (r, z0), (q, z1), (q, z1), (q - 0.4, z1), (q - 0.4, z1), (r - 0.4, z0 + 0.1)])


def _lampe(abat, *pieds):
    x, y, r = (abat[0] + abat[1]) / 2, (abat[2] + abat[3]) / 2, (abat[1] - abat[0]) / 2
    globe = tour(x, y, [(0.3, abat[4] + 3), (3, abat[4] + 4), (4.2, abat[4] + 7), (3, abat[4] + 10), (0.3, abat[4] + 11)])
    croix = [barre((x - r * 0.86, y, abat[5] - 1), (x + r * 0.86, y, abat[5] - 1), 0.25), barre((x, y - r * 0.86, abat[5] - 1), (x, y + r * 0.86, abat[5] - 1), 0.25)]
    return [("lampe", [_abat_jour(abat), globe]), ("noir", [*pieds, *croix])]


def suspension(blocs):
    b = blocs["suspension"]
    x, y = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
    return _lampe(b, barre((x, y, b[4] + 10), (x, y, M.H), 0.35), tour(x, y, [(5, M.H - 2.5), (5, M.H)]))


def lampadaire(blocs):
    s, t = blocs["lampadaire_socle"], blocs["lampadaire_tige"]
    x, y, r = (s[0] + s[1]) / 2, (s[2] + s[3]) / 2, (s[1] - s[0]) / 2
    socle = tour(x, y, [(r - 0.6, 0), (r, 0.6), (r, 1.4), (r - 1.2, 2.2), (2, s[5])])
    return _lampe(blocs["lampadaire_abat_jour"], socle, barre((x, y, 2), (x, y, blocs["lampadaire_abat_jour"][5] - 1), (t[1] - t[0]) / 2))


def lampe_a_poser(blocs):
    p, a = next(b for n, b in blocs.items() if n.endswith("pied")), next(b for n, b in blocs.items() if n.endswith("abat_jour"))
    x, y, r, z, h = (p[0] + p[1]) / 2, (p[2] + p[3]) / 2, (p[1] - p[0]) / 2, p[4], p[5] - p[4]
    corps = tour(x, y, [(r * 0.75, z), (r * 0.8, z + 0.5), (r, z + h * 0.35), (r * 0.85, z + h * 0.6), (r * 0.3, z + h * 0.8), (r * 0.22, p[5])])
    return _lampe(a, corps, barre((x, y, p[5] - 1), (x, y, a[5] - 1), 0.4))


def rideau(blocs):
    """Le tissu replié en vagues, du rail au sol."""
    x0, x1, y0, y1, z0, z1 = blocs["rideau_baie"]
    plis, a, e = round((y1 - y0) / 7), (x1 - x0) / 2 - 0.4, 0.5
    n = plis * 10
    ligne = [((x0 + x1) / 2 + a * math.sin(2 * math.pi * plis * k / n), y0 + e / 2 + (y1 - y0 - e) * k / n) for k in range(n + 1)]
    return [("rideau", [bande(ligne, z0, z1, e, "z")])]


def rail(blocs):
    x0, x1, y0, y1, z0, z1 = blocs["rail_rideau"]
    x, z, r = (x0 + x1) / 2, (z0 + z1) / 2, (z1 - z0) / 2
    bouts = [coussin(x - r, x + r, y, y + 2.5, z0, z1, r) for y in (y0, y1 - 2.5)]
    return [("noir", [barre((x, y0 + 1, z), (x, y1 - 1, z), r * 0.7), *bouts])]


def tapis(blocs):
    return [("tapis", [coussin(*blocs["tapis_salon"], 0.5)])]


def cadres(blocs):
    """Un cadre mince et son image en retrait, contre le mur nord."""
    noir, images = [], {}
    for k, (x0, x1, y0, y1, z0, z1) in enumerate(blocs.values()):
        c = 2.5
        noir += [boite(x0, x0 + c, y0, y1, z0, z1), boite(x1 - c, x1, y0, y1, z0, z1), boite(x0 + c, x1 - c, y0, y1, z0, z0 + c),
                 boite(x0 + c, x1 - c, y0, y1, z1 - c, z1)]
        images.setdefault("livre_d" if k % 2 else "lin", []).append(boite(x0 + c, x1 - c, y0, y1 - 1, z0 + c, z1 - c))
    return [("noir", noir), *images.items()]


# ------------------------------------------------------------------ livres et plantes
def livres(blocs):
    """Des rangées de livres : épaisseurs, profondeurs et hauteurs variées, toujours les mêmes d'une construction à l'autre."""
    alea, tas = random.Random(7), {}
    for x0, x1, y0, y1, z0, z1 in blocs.values():
        y = y0
        while y < y1 - 1:
            e = min(alea.uniform(1.8, 4.5), y1 - y)
            tas.setdefault(alea.choice(LIVRES), []).append(boite(x0, x0 + alea.uniform(15, x1 - x0), y + 0.05, y + e - 0.05, z0, z1 - alea.uniform(0, 7)))
            y += e
    return list(tas.items())


def objets_etageres(blocs):
    """Plantes en pot (le pot et sa plante ensemble), vases et bol, comme dans le rendu."""
    res = []
    for pot, plante in (("objet_e1", "plante_e1"), ("pot_ha", "plante_ha"), ("pot_hb", "plante_hb")):
        a, b = blocs[pot], blocs[plante]
        res.append(("", ("potted_plant_04", poser("potted_plant_04", (*b[:4], a[4], b[5])))))
    for nom, modele in (("objet_e0", "ceramic_vase_04"), ("objet_e3", "ceramic_vase_04"), ("vase_haut", "ceramic_vase_04"), ("objet_e2", "wooden_bowl_01")):
        res.append(("", (modele, poser(modele, blocs[nom]))))
    return res


def objets_table_basse(blocs):
    return [("livre_c", [coussin(*blocs["livre_tb_1"], 0.3)]), ("livre_d", [coussin(*blocs["livre_tb_2"], 0.3)]),
            ("", ("wooden_bowl_01", poser("wooden_bowl_01", blocs["bol_tb"])))]


def vase_table(blocs):
    return [("", ("ceramic_vase_04", poser("ceramic_vase_04", blocs["vase_table"])))]


def _pot(b):
    x, y, r, z0, z1 = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[1] - b[0]) / 2, b[4], b[5]
    return tour(x, y, [(r * 0.7, z0), (r * 0.72, z0 + 0.6), (r * 0.94, z1 - 5), (r, z1 - 5), (r, z1 - 5), (r, z1), (r, z1), (r - 1.5, z1), (r - 1.5, z1), (r - 2, z1 - 3), (0.2, z1 - 3)])


def grande_plante(blocs):
    """Un pot et des tiges qui partent du même pied, une grande feuille au bout de chacune, jusqu'à la hauteur du plan."""
    pot, b = blocs["pot_sud"], blocs["plante_sud"]
    x, y, r, z0, z1 = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[1] - b[0]) / 2, b[4], b[5]
    tiges, feuilles, n = [], [], 17
    for k in range(n):
        a, part = k * 2.39996, (k + 0.5) / n                       # angle d'or : les feuilles ne se recouvrent pas
        haut, ecart = z0 + (z1 - z0 - 34) * (0.12 + 0.88 * part), r * (0.5 - 0.3 * part)
        p = (x + ecart * math.cos(a), y + ecart * math.sin(a), haut)
        bout = min(r - 5, ecart + 16)
        tiges.append(barre((x + 2 * math.cos(a), y + 2 * math.sin(a), z0 - 4), p, 0.7, 0.4))
        feuilles.append(feuille(p, (x + bout * math.cos(a), y + bout * math.sin(a), min(z1, haut + 24 + 10 * part)), 13, 2 * (1 - part)))
    return [("pot", [_pot(pot)]), ("plante", feuilles), ("tige", tiges)]


def branches(blocs):
    """Un vase et un bouquet bas de petites feuilles."""
    v, b = blocs["vase_enfilade"], blocs["branches_enfilade"]
    x, y, r, z0, z1 = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[1] - b[0]) / 2, b[4], b[5]
    q, h = (v[1] - v[0]) / 2, v[5] - v[4]
    vase = tour(x, y, [(q * 0.55, v[4]), (q * 0.9, v[4] + h * 0.2), (q, v[4] + h * 0.42), (q * 0.75, v[4] + h * 0.7), (q * 0.42, v[4] + h * 0.88), (q * 0.5, v[5])])
    feuilles = []
    for k in range(26):
        a, part = k * 2.39996, (k + 0.5) / 26
        d = r * (0.3 + 0.62 * part)
        feuilles.append(feuille((x + 1.5 * math.cos(a), y + 1.5 * math.sin(a), z0 - 1), (x + d * math.cos(a), y + d * math.sin(a), z1 - 6 * part), 4, 0))
    return [("pot", [vase]), ("plante", feuilles)]


# ------------------------------------------------------------------ projecteur
def projecteur(l, p, h):
    """Un boîtier adouci autour de (0, 0, 0), l'objectif au milieu de la face sud."""
    r = min(3.2, h * 0.36)
    return [("noir", [coussin(-l / 2, l / 2, -p / 2, p / 2, -h / 2, h / 2, 1.5)]), ("verre_sombre", [barre((0, p / 2 - 1, 0), (0, p / 2 - 0.02, 0), r)]),
            ("acier", [barre((l / 2 - 5, p / 2 - 2, h / 2 - 1.5), (l / 2 - 5, p / 2 - 0.01, h / 2 - 1.5), 0.5)])]


_DE = {
    "Siège DYVLINGE": dyvlinge, "Chilienne": chilienne, "Chilienne pliée": chilienne_pliee, "Desserte": desserte, "Vinyles": vinyles,
    "Platine vinyle": platine, "Meuble bas": meuble_bas, "Climatisation": climatisation, "Baie": baie, "Suspension": suspension,
    "Lampadaire": lampadaire, "Lampe de l'enfilade": lampe_a_poser, "Lampe de la desserte": lampe_a_poser, "Rideau": rideau,
    "Rail du rideau": rail, "Tapis": tapis, "Cadres du canapé": cadres, "Cadre de la desserte": cadres, "Livres des étagères": livres,
    "Objets des étagères": objets_etageres, "Objets de la table basse": objets_table_basse, "Vase de la table": vase_table,
    "Grande plante": grande_plante, "Branches sur l'enfilade": branches,
    "Canapé": lambda _: list(zip(("canape", "acier"), canape())),
    "Table fermée": lambda _: [("table", table("f"))], "Table ouverte": lambda _: [("table", table("o"))],
    "Table basse": lambda _: [("table", table_basse("f"))], "Table basse, rangée debout": lambda _: [("table", table_basse("o"))],
}


def de(nom, blocs):
    """Les formes d'un élément du plan ; vide s'il reste en volume simple."""
    return _DE[nom](blocs) if nom in _DE else []
