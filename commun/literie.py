"""Une literie pour l'onglet 3D (formes de commun/formes.py) : matelas, couette, oreillers, à n'importe quelle taille.

Chaque fonction reçoit la boîte (x0, x1, y0, y1, z0, z1) de l'objet dans la pièce, en cm, lue dans la fiche du lit, et rend
[(matière, liste de formes)]. Les formes remplissent cette boîte et n'en sortent pas. Formes indicatives, aucun modèle de fabricant.
Matières à déclarer dans la page : celles de MATIERES, ou d'autres couleurs sous les mêmes noms.
"""
import math
import random

from commun.formes import coussin, relief, tube

MATIERES = {"matelas": "#E9E5DB", "couture": "#C9C1B1", "couette": "#A9C0CC", "revers": "#DDE5E8", "oreiller": "#ECE8DF"}
MAILLE = 5                                        # finesse de la surface du tissu
REVERS = 26                                       # indicatif : largeur du bord replié


def _tour_arrondi(x0, x1, y0, y1, z, r, n=5):
    """Le contour d'un rectangle aux coins arrondis, à la hauteur z, fermé au milieu d'un côté."""
    points = [((x0 + x1) / 2, y0, z)]
    for cx, cy, d in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        angles = [math.radians(d + 90 * k / n) for k in range(n + 1)]
        points += [(cx + r * math.cos(a), cy + r * math.sin(a), z) for a in angles]
    return [*points, points[0]]


def matelas(boite):
    """Un bloc aux arêtes rondes, à peine bombé, un passepoil en haut et en bas."""
    x0, x1, y0, y1, z0, z1 = boite
    e, p = z1 - z0, 0.5                           # p : rayon du passepoil, qui fait le bord de la boîte
    r, creux = min(4, e / 5), min(0.8, e / 25)
    bord = (x0 + p, x1 - p, y0 + p, y1 - p)
    return [("matelas", [coussin(x0 + p * 0.8, x1 - p * 0.8, y0 + p * 0.8, y1 - p * 0.8, z0, z1, r, creux)]),
            ("couture", [tube(_tour_arrondi(*bord, z, r), p) for z in (z0 + creux + r, z1 - creux - r)])]


def oreiller(boite):
    """Gonflé au milieu, mince aux coins."""
    e = boite[5] - boite[4]
    return [("oreiller", [coussin(*boite, e * 0.3, e * 0.3)])]


def _pas(a, b, r):
    """Des repères de a à b, serrés près des bords, qui s'arrondissent."""
    n = max(2, round((b - a - 2 * r) / MAILLE))
    bord = [r * t for t in (0, 0.08, 0.3, 0.62)]
    return [a + t for t in bord] + [a + r + (b - a - 2 * r) * k / n for k in range(n + 1)] + [b - t for t in reversed(bord)]


def _tissu(boite, graine, plis):
    """Un tissu rembourré : bords ronds, dessus gonflé, quelques plis au hasard, toujours les mêmes pour une même graine."""
    x0, x1, y0, y1, z0, z1 = boite
    alea, e, r = random.Random(graine), z1 - z0, min((z1 - z0) * 0.9, (x1 - x0) / 4, (y1 - y0) / 4)
    traits = [(alea.uniform(x0, x1), alea.uniform(y0, y1), alea.uniform(0, math.pi), alea.uniform(16, 45), alea.uniform(4, 7), alea.uniform(0.3, 1))
              for _ in range(plis)]

    def froisse(x, y):
        s = 0.35 * math.sin(x / 19 + graine) * math.cos(y / 23)
        for cx, cy, a, l, w, h in traits:
            u, v = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), (y - cy) * math.cos(a) - (x - cx) * math.sin(a)
            v += 5 * math.sin(u / 17)                                                # un pli n'est jamais droit
            s += h * math.exp(-(u / l) ** 2 - (v / w) ** 2)
        return s

    def bord(x, y):
        a, b = max(0, r - min(x - x0, x1 - x)), max(0, r - min(y - y0, y1 - y))
        return math.sqrt(max(0, 1 - (a * a + b * b) / (r * r)))

    xs, ys = _pas(x0, x1, r), _pas(y0, y1, r)
    creux = [[froisse(x, y) for y in ys] for x in xs]
    bas, haut = min(map(min, creux)), max(map(max, creux))
    brut = [[bord(x, y) * (0.4 + 0.6 * (c - bas) / (haut - bas)) for y, c in zip(ys, rang)] for x, rang in zip(xs, creux)]
    plein = max(map(max, brut))
    return relief(xs, ys, z0, [[round(z0 + e * v / plein, 1) for v in rang] for rang in brut])


def couette(boite, tete):
    """Une couette froissée, et son bord replié du côté de la tête. tete : la direction de la tête du lit, (dx, dy), par exemple
    (0, 1) si elle est au sud."""
    b, z0, z1 = list(boite[:4]), *boite[4:]
    axe = 0 if tete[0] else 2
    vers = tete[0] + tete[1] > 0
    pli, corps, repli = min(REVERS, (b[axe + 1] - b[axe]) / 3), list(b), list(b)
    trait = b[axe + 1] - pli if vers else b[axe] + pli                               # où le bord replié s'arrête
    repli[axe + (not vers)], corps[axe + vers] = trait, trait + (4 if vers else -4)   # la couette finit sous lui
    return [("couette", [_tissu((*corps, z0, z0 + (z1 - z0) * 0.85), 3, 34)]), ("revers", [_tissu((*repli, z0, z1), 8, 7)])]
