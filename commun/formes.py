"""Formes arrondies de l'onglet 3D : coussin, pièce tournée, barre, plateau. Une description en cm, dans le repère du modèle, que
commun/formes.js dessine. Le volume simple reste la mesure de référence : `emprise` dit la place que prend une forme.
"""
import math


def coussin(x0, x1, y0, y1, z0, z1, r, creux=0, incline=None):
    """Une boîte aux arêtes arrondies de `r` ; `creux` : les bords sont plus minces que le milieu, de chaque côté.
    incline : (axe, degrés, (x, y, z)), autour d'un axe passant par ce point."""
    d = dict(f="coussin", b=[x0, x1, y0, y1, z0, z1], r=r)
    return d | ({"g": creux} if creux else {}) | ({"i": [incline[0], incline[1], *incline[2]]} if incline else {})


def tour(x, y, profil):
    """Une pièce ronde debout : profil [(rayon, z), …] de bas en haut ; un point écrit deux fois fait une arête vive."""
    return dict(f="tour", c=[x, y], p=[list(q) for q in profil])


def barre(bas, haut, r0, r1=None):
    return dict(f="barre", d=list(bas), a=list(haut), r=[r0, r0 if r1 is None else r1])


def contour(points, z0, z1, r):
    return dict(f="contour", p=[[round(x, 2), round(y, 2)] for x, y in points], z=[z0, z1], r=r)


def _tourner(p, incline):
    axe, degres, *o = incline
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axe]
    c, s, q = math.cos(math.radians(degres)), math.sin(math.radians(degres)), list(p)
    u, v = p[i] - o[i], p[j] - o[j]
    q[i], q[j] = o[i] + u * c - v * s, o[j] + u * s + v * c
    return q


def _points(f):
    if f["f"] == "coussin":                      # les huit coins, arrondi compris : la sphère de chaque coin
        b, r = f["b"], min(f["r"], *((f["b"][2 * i + 1] - f["b"][2 * i]) / 2 for i in range(3)))
        coins = [[b[i] + (r if not i % 2 else -r) for i in (a, c, e)] for a in (0, 1) for c in (2, 3) for e in (4, 5)]
        return [_tourner(p, f["i"]) if "i" in f else p for p in coins], [r] * 3
    if f["f"] == "tour":
        r = max(q[0] for q in f["p"])
        return [[f["c"][0] + a * r, f["c"][1] + b * r, z] for a in (-1, 1) for b in (-1, 1) for _, z in f["p"]], [0] * 3
    if f["f"] == "contour":
        return [[x, y, z] for x, y in f["p"] for z in f["z"]], [0] * 3
    l = math.dist(f["d"], f["a"])
    bords = [math.sqrt(max(0, 1 - ((a - d) / l) ** 2)) for d, a in zip(f["d"], f["a"])]
    return [[v + s * r * k for v, k in zip(q, bords)] for q, r in zip((f["d"], f["a"]), f["r"]) for s in (-1, 1)], [0] * 3


def emprise(formes):
    """(x0, x1, y0, y1, z0, z1) d'une liste de formes, par excès de moins de 1 cm pour un coussin incliné."""
    bornes = []
    for f in formes:
        points, r = _points(f)
        bornes.append([v for i in range(3) for v in (min(p[i] for p in points) - r[i], max(p[i] for p in points) + r[i])])
    return tuple(g(b[i] for b in bornes) for i, g in enumerate((min, max) * 3))
