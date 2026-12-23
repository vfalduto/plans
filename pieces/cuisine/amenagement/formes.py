"""Vraies formes des appareils, de la chaise, de la lampe et des objets posés de la cuisine, décrites une seule fois : le rendu
(rendu.py, par 3d/formes.py) et la 3D de la page (vue3d.py, par commun/formes.js) dessinent les mêmes objets au même endroit.

ELEMENTS habille un élément du modèle (nom de elements.py) ; son volume simple reste la mesure, une forme tient dedans, sauf ce que
HORS_VOLUME annonce. DECOR ajoute des objets que le modèle ne porte pas : ni achats, ni plans, ni contrôles ; un test vérifie leur
appui et qu'ils ne gênent rien.

Une fonction rend [(matière de matieres.py, liste de formes, ou (modèle libre, sa place))]. Cotes lues dans modele.py ; formes
indicatives, aucun fichier de fabricant. Modèles libres : commun/modeles/SOURCES.md.
"""
import math
from dataclasses import dataclass
from typing import Callable

from commun.formes import asseoir, bande, barre, boite, coussin, poser, tour, tube
from pieces.cuisine import modele as M

# élément : (côtés où il dépasse, rangs de la boîte), ce que la fiche en dit
HORS_VOLUME = {"Mitigeur": ((1, 3), "Bec et levier indicatifs : le plan ne donne que la colonne.")}


def bloc(nom):
    return next(b for b in M.MEUBLES if b.nom == nom)


def _cercle(cx, cy, r, n=64):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)] + [(cx + r, cy)]


def _boule(cx, cy, cz, r, n=14):
    return tour(cx, cy, [(max(0.01, r * math.sin(math.pi * k / n)), cz - r * math.cos(math.pi * k / n)) for k in range(n + 1)])


def _courbe(points, n=6):
    """Une ligne souple qui passe par tous les points (Catmull-Rom)."""
    q, res = [points[0], *points, points[-1]], []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for k in range(n):
            t = k / n
            res.append(tuple(0.5 * (2 * v + (w - u) * t + (2 * u - 5 * v + 4 * w - x) * t * t + (3 * v - u - 3 * w + x) * t ** 3)
                             for u, v, w, x in zip(a, b, c, d)))
    return [*res, tuple(points[-1])]


# ------------------------------------------------------------------ la suspension
AMPOULE_R = 4.5


def ampoule():
    """(x, y, z) du centre de l'ampoule : le rendu y met sa lumière."""
    b = bloc("suspension")
    return b.cx, b.cy, b.z0 + AMPOULE_R + 2


def suspension():
    """Toile tendue, doublure dorée, ourlets ; une ampoule globe opale pend au milieu, visible d'en bas."""
    b, fil, rosace = bloc("suspension"), bloc("fil_suspension"), bloc("rosace_suspension")
    x, y, z = ampoule()
    zc, ourlet = b.z1 - 1.5, 0.7
    anneau = lambda dehors, e, z0, z1: bande(_cercle(x, y, dehors - e / 2), z0, z1, e, "z")  # noqa: E731
    bras = [barre((x, y, zc), (x + (b.r - 0.4) * math.cos(a), y + (b.r - 0.4) * math.sin(a), zc), 0.15)
            for a in (0.4 + 2 * math.pi * k / 3 for k in range(3))]
    haut = z + AMPOULE_R - 0.6
    return [("toile", [anneau(b.r - 0.1, 0.2, b.z0, b.z1)]), ("doublure", [anneau(b.r - 0.32, 0.1, b.z0 + 0.1, b.z1 - 0.1)]),
            ("ourlet", [anneau(b.r, 0.5, b.z0, b.z0 + ourlet), anneau(b.r, 0.5, b.z1 - ourlet, b.z1)]),
            ("laiton", [*bras, tour(x, y, [(1.9, haut), (1.9, zc), (1.9, zc), (0.9, b.z1)])]),
            ("ampoule", [_boule(x, y, z, AMPOULE_R)]),
            ("noir", [barre((x, y, b.z1), (x, y, fil.z1), fil.r),
                      tour(x, y, [(rosace.r, rosace.z0), (rosace.r, rosace.z1)])])]


# ------------------------------------------------------------------ appareils
def _tasse(x, y, z):
    corps = tour(x, y, [(2, z), (2.3, z + 0.4), (3.2, z + 3), (3.4, z + 5.8), (3.4, z + 5.8), (3.1, z + 5.8), (3.1, z + 5.8),
                        (2.9, z + 3), (2, z + 0.8), (0.1, z + 0.7)])
    anse = [(x + 3 + 1.6 * math.sin(math.pi * k / 8), y, z + 3.2 - 1.6 * math.cos(math.pi * k / 8)) for k in range(9)]
    return [corps, tube(anse, 0.32)]


def machine_a_cafe():
    """Expresso automatique, façade au sud : tête, niche, bec, bac et grille, une tasse sous le bec."""
    b = bloc("machine_cafe")
    x0, x1, y0, y1, z0, z1 = b.x0, b.x1, b.y0, b.y1, b.z0, b.z1
    xm = (x0 + x1) / 2
    # des largeurs un peu différentes : deux faces dans le même plan laissent des taches au rendu
    corps = [coussin(x0, x1, y0, y1, z0 + 0.6, z0 + 6.5, 1.2), coussin(x0 + 0.12, x1 - 0.12, y0, y0 + 20, z0 + 2, z1 - 0.6, 1.2),
             coussin(x0, x1, y0, y1 - 1, z0 + 21.5, z1 - 0.6, 1.5)]
    corps += [coussin(a, a + 2.6, y0 + 4, y1 - 2, z0 + 3, z1 - 4, 1) for a in (x0 + 0.06, x1 - 2.66)]
    noir = [boite(x, x + 2, y, y + 2, z0, z0 + 1) for x in (x0 + 2, x1 - 4) for y in (y0 + 2, y1 - 5)]
    noir += [coussin(x0 + 1.5, x1 - 1.5, y1 - 1.2, y1 - 0.5, z0 + 23.5, z1 - 2.5, 0.3), coussin(xm - 4, xm + 4, y0 + 24, y0 + 32, z0 + 16, z0 + 22, 0.8),
             coussin(x0 + 2.8, x1 - 2.8, y0 + 20.5, y1 - 0.1, z0 + 5, z0 + 7.2, 0.4), coussin(x0 + 3, x1 - 3, y0 + 3, y0 + 14, z1 - 0.9, z1 - 0.1, 0.35)]
    acier = [boite(x0 + 2.6, x1 - 2.6, y0 + 20, y0 + 20.3, z0 + 7, z0 + 22)]
    acier += [barre((xm + (k - 1.5) * 4, y1 - 0.6, z0 + 25.5), (xm + (k - 1.5) * 4, y1 - 0.1, z0 + 25.5), 0.8) for k in range(4)]
    acier += [barre((xm + d, y0 + 29, z0 + 14.8), (xm + d, y0 + 29, z0 + 16.5), 0.55, 0.75) for d in (-1.8, 1.8)]
    acier += [boite(x0 + 3.6, x1 - 3.6, y0 + 22 + 1.6 * k, y0 + 22.6 + 1.6 * k, z0 + 7.2, z0 + 7.6) for k in range(9)]
    return [("machine", corps), ("machine_noir", noir), ("acier", acier),
            ("ecran", [boite(xm - 3.5, xm + 3.5, y1 - 0.55, y1 - 0.45, z1 - 7.5, z1 - 4)]), ("faience", _tasse(xm, y0 + 29, z0 + 7.6))]


def enceinte():
    """Caisson en bois, deux haut-parleurs vers la pièce (nord) ; au dos, l'évent et les bornes."""
    b = bloc("enceinte_audio")
    xm, y0, y1, z0, z1 = (b.x0 + b.x1) / 2, b.y0, b.y1, b.z0, b.z1
    grave, aigu = z0 + 11, z1 - 6
    noir = [boite(b.x0 + 0.8, b.x1 - 0.8, y0 + 0.4, y0 + 1.2, z0 + 0.8, z1 - 0.8), barre((xm, y1 - 0.2, z1 - 9), (xm, y1 - 0.05, z1 - 9), 3.2),
            boite(xm - 5, xm + 5, y1 - 0.2, y1 - 0.05, z0 + 4, z0 + 11), barre((xm, y0 + 0.05, grave), (xm, y0 + 0.3, grave), 1.6, 2.6)]
    acier = [barre((xm, y0 + 0.25, grave), (xm, y0 + 0.45, grave), 8.4), barre((xm, y0 + 0.2, aigu), (xm, y0 + 0.45, aigu), 3.6)]
    acier += [barre((xm + d, y1 - 0.1, z0 + 7.5), (xm + d, y1, z0 + 7.5), 1) for d in (-2.4, 2.4)]
    membrane = [barre((xm, y0 + 0.15, grave), (xm, y0 + 0.3, grave), 7.6), barre((xm, y0 + 0.1, aigu), (xm, y0 + 0.3, aigu), 1.6, 2.6)]
    return [("bois_clair", [coussin(b.x0, b.x1, y0 + 0.9, y1 - 0.15, z0, z1, 0.4)]), ("noir", noir), ("acier", acier), ("membrane", membrane)]


def mitigeur():
    """Colonne au rayon du plan, bec en col de cygne au-dessus du bac, levier à l'est ; la hauteur du plan est celle du bec."""
    b, r, bec = bloc("mitigeur"), 9, 1.1
    x, y, haut = b.cx, b.cy, b.z1 - bec - r
    arc = [(x, y + r - r * math.cos(math.pi * k / 14), haut + r * math.sin(math.pi * k / 14)) for k in range(15)]
    bout = arc[-1]
    return [("v11_inox", [tour(x, y, [(b.r, b.z0), (b.r, b.z0 + 9.4), (b.r, b.z0 + 9.4), (bec, b.z0 + 10)]), tube([(x, y, b.z0 + 9), *arc, (*bout[:2], haut - 3)], bec),
                          barre((*bout[:2], haut - 5), (*bout[:2], haut - 2.5), 1.35), barre((x + 1, y, b.z0 + 6.5), (x + 3, y, b.z0 + 6.5), 1.1),
                          barre((x + 2.6, y, b.z0 + 6.5), (x + 8, y, b.z0 + 9), 0.45, 0.35)])]


def aspirateur():
    """Traîneau couché, avant à l'ouest : coque, deux grandes roues, poignée ; flexible jusqu'au tube posé devant, brosse au bout."""
    b, t, s = bloc("aspirateur_bloc"), bloc("aspirateur_tube"), bloc("aspirateur_brosse")
    x0, x1, y0, y1, z0, z1 = b.x0, b.x1, b.y0, b.y1, b.z0, b.z1
    ym, yt, r = (y0 + y1) / 2, (t.y0 + t.y1) / 2, (t.z1 - t.z0) / 2
    coque = [coussin(x0 + 1, x1 - 1, y0 + 3, y1 - 3, z0 + 5, z0 + 17, 5), coussin(x0 + 9, x1 - 7, y0 + 5, y1 - 5, z0 + 11, z1 - 3.5, 5)]
    noir = [coussin(x0, x1 - 6, y0 + 2.2, y1 - 2.2, z0 + 3.5, z0 + 8, 2), barre((x0 + 8, ym - 2, 2.5), (x0 + 8, ym + 2, 2.5), 2.5)]
    noir += [barre((x1 - 10, a, 9), (x1 - 10, a + 3.4, 9), 9) for a in (y0, y1 - 3.4)]
    noir += [tube(_courbe([(x0 + 15, ym, z1 - 4.5), (x0 + 18, ym, z1 - 1.6), (x0 + 28, ym, z1 - 1.6), (x0 + 31, ym, z1 - 4.5)]), 1.1),
             tube(_courbe([(x0 + 3, ym, 14), (x0 - 4, ym + 2, 19), (x0 - 7, ym + 8, 17), (x0 + 1, yt - 0.6, 14), (x0 + 22, yt - 0.3, 12), (x0 + 39, yt - 0.3, 9),
                           (t.x1 - 2.2, yt - 0.3, 4.5), (t.x1 - 7, yt, r + 0.4)]), 1.7),
             barre((t.x1 - 13, yt, r), (t.x1 - 5, yt, r), r), coussin(s.x0, s.x1, s.y0, s.y1, 0, 3.2, 1.1)]
    acier = [barre(((s.x0 + s.x1) / 2, yt, r), (t.x1 - 12, yt, r), r * 0.85)]
    acier += [barre((x1 - 10, a, 9), (x1 - 10, a + 0.3, 9), 4.5) for a in (y0 - 0.05, y1 - 0.25)]
    return [("aspirateur", coque), ("noir", noir), ("acier", acier)]


def seau():
    """Seau évasé, vide, l'anse rabattue sur le bord."""
    b = bloc("seau")
    x, y, r, h = b.cx, b.cy, b.r, b.z1 - 1.4
    corps = tour(x, y, [(r - 4, 0), (r - 4, 0), (r - 0.9, h - 1.4), (r, h - 1.4), (r, h), (r, h), (r - 1.2, h), (r - 1.2, h), (r - 4.4, 1), (r - 4.4, 1), (0.1, 1)])
    anse = [(x - (r - 0.6) * math.cos(math.pi * k / 16), y + (r - 0.6) * math.sin(math.pi * k / 16), h + 0.5) for k in range(17)]
    return [("seau", [corps]), ("acier", [tube(anse, 0.35)])]


# ------------------------------------------------------------------ chaise et plante
def chaise():
    """Type Cesca (Breuer) : piètement luge en tube chromé Ø 2,5, assise et dossier en cadre chêne et cannage, dossier à l'est."""
    a, dos = bloc("assise_chaise_1"), bloc("dossier_chaise_1")
    x0, x1, y0, y1, h = a.x0, a.x1, a.y0, a.y1, dos.z1 - 1
    chrome = [tube([(x1 - 4, y, 1.3), (x0 + 6, y, 1.3), (x0 + 2, y, 5), (x0 + 2, y, 38), (x0 + 5, y, 42), (x1 - 5, y, 42), (x1 - 2.5, y, 47), (x1 - 1.5, y, h - 0.5)], 1.25)
              for y in (y0 + 2, y1 - 2)]
    # traverses entre les montants : deux pièces au même endroit se rendent en noir
    chrome.append(barre((x1 - 4, y0 + 2, 1.3), (x1 - 4, y1 - 2, 1.3), 1.25))
    cadre = [coussin(x0 + 1, x1 - 3, y, y + 3, 42.5, 45, 0.3) for y in (y0, y1 - 3)] + [coussin(x, x + 3, y0 + 2.9, y1 - 2.9, 42.5, 45, 0.3) for x in (x0 + 1, x1 - 6)]
    cadre += [coussin(x1 - 3, x1 - 0.5, y0 + 3.9, y1 - 3.9, *z, 0.3) for z in ((h - 4, h), (h - 26, h - 23))]
    cadre += [coussin(x1 - 3, x1 - 0.5, y, y + 3, h - 26, h, 0.3) for y in (y0 + 1, y1 - 4)]
    return [("chrome", chrome), ("v11_chene", cadre),
            ("cannage", [boite(x0 + 4, x1 - 6, y0 + 3, y1 - 3, 44, 44.6), boite(x1 - 2, x1 - 1.4, y0 + 4, y1 - 4, h - 23, h - 4)])]


def plante():
    pot, f = bloc("pot_plante"), bloc("plante")
    return [("", ("potted_plant_04", poser("potted_plant_04", (f.x0, f.x1, f.y0, f.y1, pot.z0, f.z1))))]


ELEMENTS = {"Suspension": suspension, "Machine à café": machine_a_cafe, "Enceinte": enceinte, "Mitigeur": mitigeur, "Aspirateur": aspirateur,
            "Seau": seau, "Chaise": chaise, "Plante": plante}


# ------------------------------------------------------------------ objets posés
def _entre_prises():
    prises = {p[0]: p[1] for p in M.PRISES}
    return prises["P2"], prises["P3"]


def planche():
    """Contre la crédence, entre les prises P2 et P3."""
    a, b = _entre_prises()
    return [("", ("wooden_cutting_board", asseoir("wooden_cutting_board", (a + b) / 2, 0, M.PT_Z1, tours=(("y", 90), ("z", -90), ("x", 7)), dos=0.5)))]


def ustensiles():
    """Pot en grès et trois cuillères, entre la prise P3 et l'évier."""
    x, y, z = (_entre_prises()[1] + 8 + bloc("evier_plage").x0) / 2, 12, M.PT_Z1
    pot = tour(x, y, [(4.3, z), (4.7, z + 0.6), (4.8, z + 14), (4.8, z + 14), (4.4, z + 14), (4.4, z + 14), (4.3, z + 1), (4.3, z + 1), (0.1, z + 1)])
    return [("gres", [pot])] + [("", ("wooden_spoon", asseoir("wooden_spoon", x + dx, y + dy, z + 1.2, tours=(("x", 90), ("z", -b), ("y", a)))))
                                for dx, dy, a, b in ((-1.5, 0.5, -9, 0), (1.6, -0.6, 8, 70), (0.3, 1.5, 2, 150))]


def bocaux():
    """Trois pots en faïence à bouchon de liège, sur l'étagère du bas (« bocaux du quotidien ») : clairs, ce coin est dans l'ombre."""
    e, r = bloc("etagere_mur_1"), 4.2
    y, z, pas, pots, liege = e.y1 - r - 1.5, e.z1, (e.x1 - e.x0) / 3, [], []
    for k, h in enumerate((22, 18, 15)):
        x = e.x0 + pas * (k + 0.5)
        pots.append(tour(x, y, [(r - 0.3, z), (r, z + 0.5), (r, z + h - 3), (r - 0.5, z + h - 2), (r - 0.5, z + h - 2)]))
        liege.append(tour(x, y, [(r - 1, z + h - 2), (r - 0.8, z + h), (r - 0.8, z + h)]))
    return [("faience", pots), ("liege", liege)]


def coupe():
    """Coupe en faïence, deux pommes et deux citrons, au milieu de la table."""
    x, y, z = M.TABLE["cx"], M.TABLE["cy"], bloc("plateau_vera").z1
    bol = tour(x, y, [(5, z), (5.2, z + 0.8), (9, z + 2), (12.5, z + 5), (13.4, z + 7.4), (13, z + 7.5), (11.9, z + 5.2), (8.6, z + 2.7), (4, z + 1.6), (0.1, z + 1.5)])
    fruits = [("food_apple_01", -4.5, -2.5, 2.2, 20), ("food_apple_01", 4.5, -3, 2.2, 140), ("lemon", 0.5, 5, 2.4, 70), ("lemon", 0, -0.5, 7.2, 10)]
    return [("faience", [bol])] + [("", (m, asseoir(m, x + dx, y + dy, z + dz, 0.8, ((("y", 80),) if m == "lemon" else ()) + (("z", -a),))))
                                   for m, dx, dy, dz, a in fruits]


def tasses():
    """Deux tasses sur la machine à café."""
    b = bloc("machine_cafe")
    xm, z = (b.x0 + b.x1) / 2, b.z1 - 0.6
    return [("faience", [*_tasse(xm - 4.5, b.y0 + 26, z), *_tasse(xm + 4.2, b.y0 + 25, z)])]


@dataclass(frozen=True)
class Decor:
    sur: str            # le volume qui le porte (« rôle__nom ») : une vue qui coupe l'un coupe l'autre
    formes: Callable


DECOR = {"Planche à découper": Decor("plan__plan_nord", planche), "Ustensiles": Decor("plan__plan_nord", ustensiles),
         "Bocaux": Decor("etagere_haute__etagere_mur_1", bocaux), "Coupe de fruits": Decor("table__plateau_vera", coupe),
         "Tasses": Decor("cafetiere__machine_cafe", tasses)}
