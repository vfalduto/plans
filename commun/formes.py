"""Vraies formes de l'onglet 3D : coussin, pièce tournée, barre, plateau, toile, feuille, ou modèle allégé. Une description en cm,
dans le repère du modèle, que commun/formes.js dessine. Le volume simple reste la mesure de référence : `emprise` dit la place que
prend une forme.
"""
import json
import math
from functools import cache
from pathlib import Path

MODELES = Path(__file__).resolve().parent / "modeles"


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


def tube(points, r):
    """Un tube rond le long d'une ligne [(x, y, z), …], coudes d'onglet : piètement, bec de robinet, anse, flexible."""
    return dict(f="tube", p=[list(q) for q in points], r=r)


def contour(points, z0, z1, r):
    return dict(f="contour", p=[[round(x, 2), round(y, 2)] for x, y in points], z=[z0, z1], r=r)


def boite(x0, x1, y0, y1, z0, z1):
    """Une boîte aux arêtes vives : livres, cadres."""
    return dict(f="boite", b=[x0, x1, y0, y1, z0, z1])


def bande(ligne, debut, fin, epaisseur, axe):
    """Une bande souple : une ligne [(x, z), …] étirée selon « y » (toile), [(x, y), …] étirée selon « z » (rideau)
    ou [(y, z), …] étirée selon « x »."""
    return dict(f="bande", p=[list(q) for q in ligne], s=[debut, fin], e=epaisseur, axe=axe)


def relief(xs, ys, z0, hauteurs):
    """Une surface souple posée à plat (couette, coussin froissé) : hauteurs[i][j] au point (xs[i], ys[j]) ; flancs et dessous droits, à z0."""
    return dict(f="relief", x=list(xs), y=list(ys), z=z0, h=[list(r) for r in hauteurs])


def feuille(depart, bout, largeur, arc=0):
    return dict(f="feuille", d=list(depart), a=list(bout), l=largeur, h=arc)


@cache
def boite_modele(nom, tours=()):
    """(x0, x1, y0, y1, z0, z1) d'un modèle allégé de commun/modeles/, en cm, à l'échelle 1.
    tours : ((axe, degrés), …), appliqués dans l'ordre autour de son origine."""
    m = json.loads((MODELES / f"{nom}.json").read_text(encoding="utf-8"))
    if not tours:
        return tuple(m["b"])
    points = [[v / 100 for v in m["p"][i:i + 3]] for i in range(0, len(m["p"]), 3)]
    for axe, degres in tours:
        points = [_tourner(p, (axe, degres, 0, 0, 0)) for p in points]
    return tuple(g(p[i] for p in points) for i in range(3) for g in (min, max))


def poser(nom, volume):
    """La place et l'échelle d'un modèle allégé : le plus grand possible dans `volume`, centré, posé sur son dessous."""
    b, (x0, x1, y0, y1, z0, z1) = boite_modele(nom), volume
    e = min((volume[i + 1] - volume[i]) / (b[i + 1] - b[i]) for i in (0, 2, 4))
    return dict(p=[(x0 + x1) / 2 - e * (b[0] + b[1]) / 2, (y0 + y1) / 2 - e * (b[2] + b[3]) / 2, z0 - e * b[4]], e=e)


def asseoir(nom, x, y, z, e=1, tours=(), dos=None):
    """La place d'un modèle allégé à l'échelle `e` : son milieu en (x, y), son dessous à z ; dos : son bord nord à cet y."""
    b = boite_modele(nom, tuple(tours))
    place = dict(p=[x - e * (b[0] + b[1]) / 2, (y - e * (b[2] + b[3]) / 2) if dos is None else dos - e * b[2], z - e * b[4]], e=e)
    return place | ({"r": [list(t) for t in tours]} if tours else {})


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
    if f["f"] == "tube":
        return f["p"], [f["r"]] * 3
    if f["f"] == "contour":
        return [[x, y, z] for x, y in f["p"] for z in f["z"]], [0] * 3
    if f["f"] == "boite":
        return [[f["b"][i], f["b"][2 + i], f["b"][4 + i]] for i in (0, 1)], [0] * 3
    if f["f"] == "bande":
        e = f["e"] / 2
        place = {"x": lambda u, v, w: [w, u, v], "y": lambda u, v, w: [u, w, v], "z": lambda u, v, w: [u, v, w]}[f["axe"]]
        return [place(u + a, v + b, w) for u, v in f["p"] for w in f["s"] for a in (-e, e) for b in (-e, e)], [0] * 3
    if f["f"] == "relief":
        return [[x, y, z] for x in (f["x"][0], f["x"][-1]) for y in (f["y"][0], f["y"][-1]) for z in (f["z"], max(map(max, f["h"])))], [0] * 3
    if f["f"] == "feuille":
        (x0, y0, z0), (x1, y1, z1), plat = f["d"], f["a"], math.hypot(f["a"][0] - f["d"][0], f["a"][1] - f["d"][1]) or 1
        res = []
        for k in range(8):
            t = k / 7
            w = f["l"] / 2 * math.sin(math.pi * t ** 0.8)
            res += [[x0 + (x1 - x0) * t + s * w * (y1 - y0) / plat, y0 + (y1 - y0) * t - s * w * (x1 - x0) / plat,
                     z0 + (z1 - z0) * t + 4 * f["h"] * t * (1 - t)] for s in (-1, 1)]
        return res, [0] * 3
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
