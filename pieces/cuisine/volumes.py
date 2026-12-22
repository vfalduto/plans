# Volumes de la cuisine, tirés de modele.py en Python pur : ce que Blender (amenagement/rendu.py) assemble.
#
# volumes() rend [(« rôle__nom », morceaux)] ; le rôle choisit le matériau du rendu. Un morceau = (sommets, faces) : une
# surface lisse d'un seul tenant (un dessus, un pan, le tour d'un cylindre), pour que l'arête entre deux morceaux reste
# vive. Repère : x vers l'est, y vers le NORD (l'opposé du modèle), z vers le haut, en cm ; faces tournées vers
# l'extérieur.

import math

from pieces.cuisine import modele as M

COTES_CERCLE, COTES_ANGLE = 126, 32     # facettes d'un cylindre, d'un angle arrondi


def _bande(bas, haut, ferme=False):
    """Surface entre deux lignes de points, le dehors à droite quand on suit la ligne."""
    n = len(bas)
    return list(bas) + list(haut), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n if ferme else n - 1)]


def _prisme(lignes, z0, z1, ferme=False):
    """Prisme vertical : lignes du contour, bout à bout, dans le sens inverse des aiguilles d'une montre."""
    a = lambda pts, z: [(x, y, z) for x, y in pts]  # noqa: E731
    tour = lignes[0] if ferme else [p for li in lignes for p in li[:-1]]
    n = range(len(tour))
    return [(a(tour, z1), [tuple(n)]), (a(tour, z0), [tuple(reversed(n))])] + [
        _bande(a(li, z0), a(li, z1), ferme) for li in lignes]


def _rectangle(x0, x1, y0, y1):
    """Contour (x, y du modèle) dans le repère des volumes : sud-ouest, sud-est, nord-est, nord-ouest."""
    return [(x0, -y1), (x1, -y1), (x1, -y0), (x0, -y0)]


def _polygone(pts):
    return [[a, b] for a, b in zip(pts, pts[1:] + pts[:1])]


def _arrondi(pts, rayons):
    """Rectangle aux angles arrondis (rayon 0 : angle vif)."""
    lignes, bouts = [], []
    for k, ((x, y), r) in enumerate(zip(pts, rayons)):
        cx, cy = x + (r if k in (0, 3) else -r), y + (r if k in (0, 1) else -r)
        arc = [(cx + r * math.cos(t), cy + r * math.sin(t))
               for t in (math.pi + math.pi / 2 * (k + i / COTES_ANGLE) for i in range(COTES_ANGLE + 1))]
        bouts.append(arc if r else [(x, y)])
    for k, arc in enumerate(bouts):
        lignes += [arc] if len(arc) > 1 else []
        lignes.append([arc[-1], bouts[(k + 1) % 4][0]])
    return lignes


def _creuse(b, trou, fond):
    """Bloc percé d'un trou rectangulaire (x0, x1, y0, y1), de part en part ou jusqu'à la hauteur `fond`."""
    dehors, dedans = _rectangle(b.x0, b.x1, b.y0, b.y1), _rectangle(*trou)
    assert b.x0 < trou[0] < trou[1] < b.x1 and b.y0 < trou[2] < trou[3] < b.y1, f"{b.nom} : trou hors du bloc"
    a = lambda pts, z: [(x, y, z) for x, y in pts]  # noqa: E731
    perce = fond <= b.z0
    bas = b.z0 if perce else fond
    haut, sous, *tour = _prisme(_polygone(dehors), b.z0, b.z1)
    if perce:
        sous = _bande(a(dedans, b.z0), a(dehors, b.z0), True)
    return [_bande(a(dehors, b.z1), a(dedans, b.z1), True), sous, *tour,
            *(_bande(a(li[::-1], bas), a(li[::-1], b.z1)) for li in _polygone(dedans)),
            *([] if perce else [(a(dedans, fond), [(0, 1, 2, 3)])])]


def _cylindre(c):
    pts = [(c.cx + c.r * math.cos(t), -c.cy + c.r * math.sin(t))
           for t in (2 * math.pi * k / COTES_CERCLE for k in range(COTES_CERCLE))]
    return _prisme([pts], c.z0, c.z1, True)


def _tuyau(a, b, z, r):
    """Cylindre horizontal de a à b (x, y du modèle)."""
    (ax, ay), (bx, by) = a, b
    lg = math.dist(a, b)
    ux, uy = (bx - ax) / lg, -(by - ay) / lg
    angles = [2 * math.pi * k / COTES_CERCLE for k in range(COTES_CERCLE)]
    bouts = [[(x + uy * r * math.sin(t), -y - ux * r * math.sin(t), z + r * math.cos(t)) for t in angles]
             for x, y in (a, b)]
    n = tuple(range(COTES_CERCLE))
    return [(bouts[1], [n]), (bouts[0], [n[::-1]]), _bande(*bouts, True)]


def _volume(b, cuves):
    if isinstance(b, M.Cyl):
        return _cylindre(b)
    if isinstance(b, M.Pan):                # panneau en biais : épaisseur centrée sur l'axe a → b
        (ax, ay), (bx, by) = b.a, b.b
        lg = math.dist(b.a, b.b)
        nx, ny = (by - ay) / lg * b.ep / 2, (bx - ax) / lg * b.ep / 2
        return _prisme(_polygone([(ax - nx, -ay - ny), (bx - nx, -by - ny), (bx + nx, -by + ny), (ax + nx, -ay + ny)]),
                       b.z0, b.z1)
    if b.role == "cuve":                    # parois et fond de 0,5
        return _creuse(b, (b.x0 + 0.5, b.x1 - 0.5, b.y0 + 0.5, b.y1 - 0.5), b.z0 + 0.5)
    if b.role in ("plan", "evier", "caisson"):   # percés à l'emprise du bac (jeu 0,6 : pas de faces confondues)
        for c in cuves:
            if c.x0 < b.x1 and c.x1 > b.x0 and c.y0 < b.y1 and c.y1 > b.y0 and c.z0 < b.z1:
                return _creuse(b, (c.x0 - 0.6, c.x1 + 0.6, c.y0 - 0.6, c.y1 + 0.6), c.z0)
    pts = _rectangle(b.x0, b.x1, b.y0, b.y1)
    if b.arrondi:
        return _prisme(_arrondi(pts, [b.arrondi] * 4 if b.coins == "tous" else [b.arrondi, 0, 0, 0]), b.z0, b.z1)
    return _prisme(_polygone(pts), b.z0, b.z1)


def volumes():
    cuves = [b for b in M.MEUBLES if b.role == "cuve"]
    res = [(f"{b.role}__{b.nom}", _volume(b, cuves)) for b in [*M.ENVELOPPE, *M.MEUBLES, M.BALLON]]
    # réseaux d'eau : un cylindre par tronçon
    res += [(f"{role}__{nom}_{k + 1}", _tuyau(a, b, z, r)) for role, nom, p, z, r in M.RESEAUX
            for k, (a, b) in enumerate(zip(p, p[1:]))]
    # sols : 2 d'épaisseur sous le sol fini (contours du modèle dans le sens des aiguilles d'une montre, vus de dessus)
    for nom, poly in (("sol_parquet__chambre", M.SOL_PARQUET), ("sol_ciment__cellier_placard", M.SOL_CIMENT)):
        res.append((nom, _prisme(_polygone([(x, -y) for x, y in poly][::-1]), -2, 0)))
    return res
