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


def complements():
    """Ce que MEUBLES ne porte pas, tiré de ses cotes : [(« rôle__nom », x0, x1, y0, y1, z0, z1)], des boîtes dans le
    repère du modèle. Plafond, crédence, fenêtre, porte du cellier repliée, extérieur (« ext_ »), coussins, poignées."""
    res = []
    boite = lambda *b: res.append(b)  # noqa: E731
    # plafond, sol du WC (vu en isométrie)
    boite("plafond__plafond", -20, 494, -20, 262, M.H, M.H + 10)
    boite("sol_wc__wc", 392, 484, 110, 252, -2, 0)
    # crédence zellige entre le plan et les hauts, sur toute la rangée
    boite("credence__credence", 0, M.X_CLOISON, 0, 0.4, M.PT_Z1 + 0.05, M.HAUT_Z0 - 0.05)
    # V13.20 : en retour sur le mur ouest (jusqu'au tableau de la fenêtre) et sur le retour de cloison du cellier, à
    # l'est de la machine à café (jusqu'au bord du plan de B6)
    boite("credence__credence_ouest", 0, 0.4, 0.4, M.CREDENCE_RETOURS["ouest"], M.PT_Z1 + 0.05, M.HAUT_Z0 - 0.05)
    boite("credence__credence_est", M.X_CLOISON - 0.4, M.X_CLOISON, 0.4, M.CREDENCE_RETOURS["est"], M.PT_Z1 + 0.05,
          M.HAUT_Z0 - 0.05)
    # fenêtre coulissante (2 vantaux) dans la baie du mur ouest, alu, à 10 du nu intérieur
    fe = M.FENETRE
    y0, y1, z0, z1 = fe["y0"], fe["y1"], fe["allege"], fe["linteau"]
    ym = (y0 + y1) / 2
    boite("verre__fenetre", -11, -10.6, y0 + 4, y1 - 4, z0 + 4, z1 - 4)
    for k, (a, b, c, d) in enumerate([(y0, y1, z0, z0 + 4), (y0, y1, z1 - 4, z1), (y0, y0 + 4, z0, z1),
                                      (y1 - 4, y1, z0, z1), (ym - 2.5, ym + 2.5, z0, z1)]):
        boite(f"alu__fenetre_{k}", -13, -8, a, b, c, d)
    boite("alu__appui", -13, 1, y0, y1, z0 - 1.5, z0)
    # porte pliante du cellier repliée (montrée quand la porte est ouverte) : deux vantaux côte à côte, côté cuisine
    if M.PLIANTE:
        a = M.PLIANTE
        for k in range(2):
            boite(f"porte__pliante_replie_{k}", a["rail"] - a["l"], a["rail"], a["y0"] + k * (a["ep"] + 0.2),
                  a["y0"] + k * (a["ep"] + 0.2) + a["ep"], a["z0"], a["z1"])
    # extérieur (comme la variante A) : cuisine au 2e étage, rue à -560, immeuble en face à 12 m, mêmes fenêtres
    sol, fx = -560, -1200
    boite("ext_sol__rue", -2400, -20, -1600, 2000, sol - 2, sol)
    boite("ext_pelouse__pelouse", -1100, -250, -1600, 2000, sol, sol + 2)
    boite("ext_facade__facade", fx - 40, fx, -1400, 1800, sol, 1100)
    for etage in range(6):
        z0 = sol + etage * 280 + fe["allege"]
        for k in range(-4, 6):
            a = y0 + k * 330
            boite(f"ext_vitre__{etage}_{k}", fx, fx + 1, a + 5, a + 137, z0 + 5, z0 + 104)
            for n, (b0, b1, c0, c1) in enumerate([(a, a + 142, z0, z0 + 5), (a, a + 142, z0 + 104, z0 + 109),
                                                  (a, a + 5, z0, z0 + 109), (a + 137, a + 142, z0, z0 + 109),
                                                  (a + 68, a + 74, z0, z0 + 109)]):
                boite(f"ext_alu__{etage}_{k}_{n}", fx, fx + 3, b0, b1, c0, c1)
    # banquette : coussins d'assise et de dossier en velours
    bq = M.BANQ
    d = bq["x0"] + bq["dossier"]                     # V13.17 : dossier contre le mur ouest, assise vers l'est
    boite("coussin__assise", d + 0.5, bq["x1"] - 0.5, bq["y0"] + 0.5, bq["y1"] - 0.5, 45, 50)
    boite("coussin__dossier", d + 0.2, d + 6, bq["y0"] + 0.5, bq["y1"] - 0.5, 50, 84)
    # poignées : profilé toute longueur en chêne sur les façades bois, barres inox sur les bas Canopée
    for b in M.MEUBLES:
        pg = getattr(b, "poignee", "")
        if not pg or b.role not in ("facade", "facade_haut", "facade_col"):
            continue
        if b.role == "facade" and pg == "porte":     # porte basse (B6) : barre inox verticale côté est, en haut
            ya, yb = b.y1 + 2.2, b.y1 + 3.4
            boite(f"poignee_inox__{b.nom}", b.x1 - 4.6, b.x1 - 3.4, ya, yb, b.z1 - 24, b.z1 - 4)
        elif b.role == "facade":                     # barre inox Ø 1,2 de 20 ; bas : face au sud, banquette : au nord
            xm, zt = (b.x0 + b.x1) / 2, b.z1 - 4
            nord = b.nom.startswith("tiroir_banquette")
            f0, s = (b.y0, -1) if nord else (b.y1, 1)
            ya, yb = sorted((f0 + s * 2.2, f0 + s * 3.4))
            boite(f"poignee_inox__{b.nom}", xm - 10, xm + 10, ya, yb, zt - 0.6, zt + 0.6)
            for xp in (xm - 9, xm + 9):
                ya, yb = sorted((f0, f0 + s * 2.4))
                boite(f"poignee_inox__{b.nom}_pied{xp:.0f}", xp - 0.5, xp + 0.5, ya, yb, zt - 0.5, zt + 0.5)
        elif b.role == "facade_haut":               # hauts, face au sud : profilé vertical côté est
            boite(f"poignee_bois__{b.nom}", b.x1 - 3, b.x1 - 0.8, b.y1, b.y1 + 1.8, b.z0 + 1, b.z1 - 1)
        else:                                        # colonnes, face à l'ouest (x0)
            if pg == "tiroir":
                boite(f"poignee_bois__{b.nom}", b.x0 - 1.8, b.x0, b.y0 + 1, b.y1 - 1, b.z1 - 3, b.z1 - 0.8)
            else:                                    # porte : C2 (frigo) poignée au nord, C1 au sud
                ya, yb = (b.y0 + 0.8, b.y0 + 3) if b.nom.endswith("_c2") else (b.y1 - 3, b.y1 - 0.8)
                boite(f"poignee_bois__{b.nom}", b.x0 - 1.8, b.x0, ya, yb, b.z0 + 1, b.z1 - 1)
    return res
