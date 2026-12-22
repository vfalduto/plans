"""Formes des meubles du salon pour l'onglet 3D, aux cotes du plan (commun/formes.py en dit le format).

Dessinées ici, d'après les cotes et l'allure de chaque meuble : aucun fichier de fabricant n'est repris. Les volumes simples du
plan restent la mesure ; une forme tient dans l'emprise de son élément, sauf ce que HORS_VOLUME annonce.
"""
import math

from commun.formes import barre, contour, coussin, tour
from pieces.salon.amenagement import document as M

HORS_VOLUME = {"Canapé": "Pieds indicatifs : le plan ne les dessine pas."}     # élément : ce que la fiche en dit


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
