"""Vraies formes des meubles, des objets et des portes de l'entrée, décrites une seule fois : les images (rendu.py, par 3d/formes.py)
et la 3D de la page (vue3d.py, par commun/formes.js) dessinent les mêmes objets au même endroit.

Les planches, les poignées et les places viennent des fiches (meubles/) et de la version (document.py, victor.py) ; le volume simple
reste la mesure, une forme tient dedans, sauf ce que HORS_VOLUME annonce. Murs, sol, plinthes des murs et peinture restent en volumes.

Aucun fichier de fabricant : la PAX est redessinée d'après les cotes de sa fiche et l'allure du produit. Ce que la fiche ne dit pas
(forme des poignées, combiné, images des cadres) est indicatif.
"""
import math
from dataclasses import dataclass
from functools import cache

from commun.formes import barre, bande, boite, contour, coussin, tour, tube
from pieces.entree import piece
from pieces.entree.amenagement import document
from pieces.entree.amenagement import elements as E

ARETE = 0.12                             # arêtes d'un panneau : à peine cassées
BORD = 0.3                               # celles qu'on touche : plateau, assise, façade
DEBOUT, COUCHE = (("y", 90),), (("y", -90),)    # une forme dessinée à plat puis dressée contre un mur ouest, ou est


@dataclass(frozen=True)
class Partie:
    """Des formes d'une même matière, pour un élément de la 3D. mobile : ce qui l'ouvre ; mur : la lettre du mur qui la porte,
    pour les vues en coupe des images ; tours : ((axe, degrés), …), faits autour de l'origine."""
    element: str
    matiere: str
    formes: list
    mobile: str = ""
    mur: str = ""
    tours: tuple = ()


def _portes_battantes():
    return [p for p in piece.PORTES if p["type"] == "battante" and p["nom"] in E.VOISINES]


# élément : (côtés où il dépasse, rangs de la boîte), ce que la fiche en dit
HORS_VOLUME = {E.VOISINES[p["nom"]]: ((2, 3) if p["mur"] in "ns" else (0, 1), "Béquilles indicatives.") for p in _portes_battantes()}
HORS_VOLUME["Penderie PAX, tringle"] = ((0, 1, 2, 3), "Cadre indicatif autour des deux barres du plan.")


# ------------------------------------------------------------------ les meubles
def nom_element(m, p):
    """Le nom de l'élément qu'on touche, pour une planche de fiche : les panneaux d'un caisson n'en font qu'un."""
    if p.mobile:
        return E.nom_mobile(m, p.mobile)
    seuls = {"Plinthe": "plinthe", "Pied": "pieds", "Tringle": "tringle"}
    nom = p.piece.lower() if p.piece.startswith("Coffre") else "caisson" if p.piece in ("Côté", "Fond", "Bas", "Haut", "Traverse") else p.nom
    return f"{m.fiche.nom}, {seuls.get(p.piece, nom)}"


def _matiere(version, m, p):
    if p.piece in ("Plinthe", "Coussin"):
        return p.piece.lower()
    if m.fiche.nom == "Penderie PAX":
        return "pax" if version == "principale" else "india_l"
    return "bois_v" if p.mobile else "bois"


def _tour_du_bord(x0, x1, y0, y1, z, r, n=5):
    """Une ligne fermée à coins ronds, partie du milieu d'un côté."""
    pts = [((x0 + x1) / 2, y0, z)]
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts += [(cx + r * math.cos(a), cy + r * math.sin(a), z) for a in (math.radians(a0 + 90 * k / n) for k in range(n + 1))]
    return [*pts, pts[0]]


def _galette(x0, x1, y0, y1, z0, z1):
    """Un coussin plat à passepoil, en haut et en bas."""
    e, r = 0.3, 1.4
    corps = coussin(x0 + e, x1 - e, y0 + e, y1 - e, z0, z1, r)
    return [corps, *(tube(_tour_du_bord(x0 + e, x1 - e, y0 + e, y1 - e, z, r), 0.26) for z in (z0 + r, z1 - r))]


def _etagere_a_chaussures(m, p):
    """Une tôle à nervures, son bord avant roulé vers le haut."""
    (a, b), (y0, y1), (z0, z1) = p.x, p.y, p.z
    r, e, avant = (z1 - z0) / 2 - 0.15, 0.3, lambda x: m.pose.point(x, 0)[1 if m.pose.long == "x" else 0]
    ligne = [(a, z0 + 0.15), (b - r - 0.15, z0 + 0.15)]
    ligne += [(b - r - 0.15 + r * math.sin(t), z0 + 0.15 + r - r * math.cos(t)) for t in (math.pi * k / 8 for k in range(1, 9))]
    bouts = sorted(m.pose.debut + y for y in (y0, y1))
    nervures = [m.pose.boite((x, x + 0.6), (y0 + 5, y1 - 5), (z0 + e, z0 + e + 0.2)) for x in (a + (b - a) * k / 8 for k in range(1, 7))]
    return [bande([(avant(x), z) for x, z in ligne], *bouts, e, m.pose.long), *(boite(*n) for n in nervures)]


def _tringle(m, p):
    """Une barre ronde, au milieu de la hauteur du plan."""
    y, z, r = sum(p.y) / 2, sum(p.z) / 2, (p.y[1] - p.y[0]) / 2
    return [barre((*m.pose.point(p.x[0], y), z), (*m.pose.point(p.x[1], y), z), r)]


def _cadre_tringle(m):
    """Le cadre qui porte les barres, d'un côté à l'autre du caisson."""
    barres = [p for p in m.fiche.planches if p.piece == "Tringle"]
    cotes = [p for p in m.fiche.planches if p.piece == "Côté"]
    (x0, x1), z = barres[0].x, barres[0].z
    y0, y1, e = min(p.y[1] for p in cotes), max(p.y[0] for p in cotes), 1.5
    morceaux = [((x0 - e, x0), (y0, y1)), ((x1 - 0.5, x1 - 0.5 + e), (y0, y1))]
    morceaux += [((x0, x1 - 0.5), y) for y in ((y0, y0 + e), (y1 - e, y1))]
    return [coussin(*m.pose.boite(x, y, z), ARETE) for x, y in morceaux]


def _planche(m, p):
    b, r = m.boite(p), m.arrondi(p)
    if r:
        x0, x1, y0, y1, z0, z1 = b
        return [contour(piece.contour_arrondi(x0, x1, y0, y1, r), z0, z1, BORD if p.piece == "Plateau" else ARETE)]
    if p.morceaux:                               # une pièce entaillée : des morceaux jointifs, sans arête cassée
        return [boite(*m.pose.boite(*q)) for q in p.morceaux]
    if p.piece == "Coussin":
        return _galette(*b)
    if p.piece == "Tringle":
        return _tringle(m, p)
    if p.piece == "Étagère à chaussures":
        return _etagere_a_chaussures(m, p)
    return [coussin(*b, BORD if p.mobile or p.piece in ("Assise", "Plateau", "Pied") else ARETE)]


def _poignee(m, b):
    """Une barre sur deux pattes, dans le volume du plan : le modèle n'est pas choisi."""
    axe = max(range(3), key=lambda i: b[2 * i + 1] - b[2 * i])
    avant = 1 if m.pose.long == "x" else 0
    a0, a1 = b[2 * avant], b[2 * avant + 1]
    e = min(0.8, (a1 - a0) * 0.6)
    nu, dehors = ((a0, a1 - e), (a1 - e, a1)) if m.pose.sens > 0 else ((a0 + e, a1), (a0, a0 + e))
    tige, long = [list(b[2 * i:2 * i + 2]) for i in range(3)], b[2 * axe + 1] - b[2 * axe]
    tige[avant] = list(dehors)
    formes = [coussin(*(v for q in tige for v in q), 0.35)]
    for debut in (b[2 * axe] + 0.1 * long, b[2 * axe + 1] - 0.1 * long - 0.8):
        patte = [[q[0] + 0.1, q[1] - 0.1] for q in tige]
        patte[avant], patte[axe] = list(nu), [debut, debut + 0.8]
        formes.append(boite(*(v for q in patte for v in q)))
    return formes


def bac(m, x):
    """Le bac d'un tiroir, derrière sa façade : indicatif. Sa profondeur est la course ; sa hauteur, 5 de moins que la façade."""
    f = next(p for p in m.fiche.planches if p.mobile == x.nom)
    (x1, _), (ya, yb), (za, zb) = f.bornes
    e, x0, ya, yb, za, zb = 1.2, x1 - x.course, ya + 4, yb - 4, za + 2, zb - 3
    return [m.pose.boite(*b) for b in (
        ((x0, x1), (ya, yb), (za, za + e)), ((x0, x0 + e), (ya, yb), (za + e, zb)), ((x1 - e, x1), (ya, yb), (za + e, zb)),
        ((x0 + e, x1 - e), (ya, ya + e), (za + e, zb)), ((x0 + e, x1 - e), (yb - e, yb), (za + e, zb)))]


def _meubles(version):
    ouvrants = {x.nom: x for x in E.mobiles(version)}
    for m in E.meubles(version):
        mur = m.blocs[0].mur
        for p in m.fiche.planches:
            nom = nom_element(m, p)
            yield Partie(nom, _matiere(version, m, p), _planche(m, p), nom if p.mobile else "", mur)
        if any(p.piece == "Tringle" for p in m.fiche.planches):
            yield Partie(f"{m.fiche.nom}, tringle", _matiere(version, m, m.fiche.planches[1]), _cadre_tringle(m), "", mur)
        for x in m.fiche.mobiles:
            nom = E.nom_mobile(m, x.nom)
            siennes = [f for quoi, b in ouvrants[nom].boites if quoi == "poignée" for f in _poignee(m, b)]
            if siennes:
                yield Partie(nom, "noir", siennes, nom, mur)
            if hasattr(x, "course"):
                yield Partie(nom, "bac", [boite(*b) for b in bac(m, x)], nom, mur)


# ------------------------------------------------------------------ les portes de la pièce
def _bequilles(p, b):
    """Rosace, tige et levier tourné vers les paumelles, des deux côtés de la porte : cotes de document.BEQUILLE."""
    q, avant = document.BEQUILLE, 1 if p["mur"] in "ns" else 0
    libre, vers = (p["b"], -1) if p["gond"] == "a" else (p["a"], 1)
    axe = libre + vers * q["axe"]
    point = lambda le_long, d: (le_long, d, q["z"]) if avant else (d, le_long, q["z"])  # noqa: E731
    formes = []
    for nu, s in ((b[2 * avant], -1), (b[2 * avant + 1], 1)):
        bout = nu + s * (q["saillie"] - 0.8)
        formes += [barre(point(axe, nu), point(axe, nu + s * 0.8), 2.5), barre(point(axe, nu + s * 0.8), point(axe, bout), 0.8),
                   barre(point(axe - vers * 0.8, bout), point(axe + vers * q["long"], bout), 0.8)]
    return formes


def _portes(version):
    portes = {E.VOISINES[p["nom"]]: p for p in piece.PORTES if p["nom"] in E.VOISINES}
    for x in E.mobiles(version):
        if x.nom in portes:
            p, b = portes[x.nom], x.boites[0][1]
            yield Partie(x.nom, "india_l" if p["nom"] == "entree" else "porte", [coussin(*b, BORD)], x.nom, p["mur"])
            if p["type"] == "battante":
                yield Partie(x.nom, "noir", _bequilles(p, b), x.nom, p["mur"])


# ------------------------------------------------------------------ les objets
def _rect_arrondi(y0, y1, z0, z1, r, n=8):
    """Un rectangle à coins ronds du plan (y, z), écrit couché pour DEBOUT."""
    pts = []
    for cy, cz, a0 in ((y1 - r, z1 - r, 0), (y0 + r, z1 - r, 90), (y0 + r, z0 + r, 180), (y1 - r, z0 + r, 270)):
        pts += [(-(cz + r * math.sin(a)), cy + r * math.cos(a)) for a in (math.radians(a0 + 90 * k / n) for k in range(n + 1))]
    return pts


def _miroir(M, b):
    """La glace, au nu du plan, et un liseré noir autour."""
    x0, x1, *place = b
    r, l = M.MIROIR["r"], 0.8
    dedans = [v + (l if i % 2 == 0 else -l) for i, v in enumerate(place)]
    return [("noir", [contour(_rect_arrondi(*place, r), x0, x1 - 0.1, 0.05)], DEBOUT),
            ("miroir", [contour(_rect_arrondi(*dedans, r - l), x1 - 0.2, x1, 0.05)], DEBOUT)]


IMAGES = (("livre_b", "livre_c"), ("terre_cuite", "livre_c"), ("livre_a", "terre_cuite"), ("feuillage", "livre_b"))   # (sol, soleil)


def _cadre(b, rang):
    """Cadre noir, passe-partout blanc, une image de deux couleurs : aucune image n'est choisie."""
    x0, x1, y0, y1, z0, z1 = b
    e, (sol, rond) = 1.4, IMAGES[rang % len(IMAGES)]
    noir = [coussin(x0, x1, y0, y1, *z, ARETE) for z in ((z0, z0 + e), (z1 - e, z1))]
    noir += [coussin(x0, x1, *y, z0 + e, z1 - e, ARETE) for y in ((y0, y0 + e), (y1 - e, y1))]
    x, ya, yb, za, zb = x1 - 0.8, y0 + 6, y1 - 6, z0 + 7, z1 - 7
    milieu = za + (zb - za) * 0.4
    return [("noir", noir, ()), ("papier", [boite(x0, x, y0 + e, y1 - e, z0 + e, z1 - e)], ()),
            ("lin", [boite(x, x + 0.1, ya, yb, milieu, zb)], ()), (sol, [boite(x, x + 0.1, ya, yb, za, milieu)], ()),
            (rond, [barre((x + 0.05, ya + (yb - ya) * 0.62, milieu + 7), (x + 0.2, ya + (yb - ya) * 0.62, milieu + 7), 3.6)], ())]


def _patere(b):
    """Une cheville ronde, le bout adouci."""
    x0, x1, y, z, r = b[0], b[1], (b[2] + b[3]) / 2, (b[4] + b[5]) / 2, (b[3] - b[2]) / 2
    return [("bois", [barre((x0 + 0.4, y, z), (x1, y, z), r), barre((x0, y, z), (x0 + 0.4, y, z), r - 0.4, r)], ())]


def _applique(b):
    """Une platine noire ronde et un demi-globe de verre opale."""
    x0, x1, y0, y1, z0, z1 = b
    y, z, r, nu = (y0 + y1) / 2, (z0 + z1) / 2, (z1 - z0) / 2, x1 - 1.4
    angles = [math.pi / 2 * k / 10 for k in range(11)]
    dome = [(max(0.01, (r - 0.4) * math.cos(a)), -nu + (nu - x0) * math.sin(a)) for a in angles]
    return [("noir", [barre((nu, y, z), (x1, y, z), r)], ()), ("globe", [tour(z, y, dome)], COUCHE)]


def _interphone(b):
    """Un socle, le combiné à gauche quand on lui fait face, une grille et une touche à droite."""
    x0, x1, y0, y1, z0, z1 = b
    ya, yb, droite = y1 - 4.6, y1 - 0.8, (y0 + y1 - 5.4) / 2
    blanc = [coussin(x0, x0 + 1.5, y0, y1, z0, z1, 0.6), coussin(x0 + 1.9, x1 - 0.3, ya + 0.4, yb - 0.4, z0 + 2, z1 - 2, 0.4)]
    blanc += [coussin(x0 + 1.2, x1, ya, yb, a, a + 5, 0.8) for a in (z0 + 1, z1 - 6)]
    noir = [boite(x0 + 1.4, x0 + 1.55, droite - 1.4, droite + 1.4, z, z + 0.3) for z in (z1 - 4 - 0.8 * k for k in range(5))]
    return [("blanc", blanc, ()), ("noir", noir, ()), ("gris", [barre((x0 + 1.4, droite, z0 + 6), (x0 + 1.9, droite, z0 + 6), 1.1)], ())]


def _tableau(b):
    """Un cadre, sa porte et son loquet."""
    x0, x1, y0, y1, z0, z1 = b
    porte = coussin(x0 + 2, x1 - 2, y1 - 0.7, y1 - 0.1, z0 + 2, z1 - 2, 0.2)
    return [("blanc", [boite(x0, x1, y0, y1 - 0.4, z0, z1), porte], ()),
            ("gris", [boite(x1 - 6, x1 - 3.5, y1 - 0.2, y1, (z0 + z1) / 2 - 2, (z0 + z1) / 2 + 2)], ())]


def _prise(b):
    x0, x1, y0, y1, z0, z1 = b
    y = (y0 + y1) / 2
    return [("prise", [coussin(x0 + 0.1, x1, y0, y1, z0, z1, 0.5)], ()), ("noir", [boite(x0, x0 + 0.2, y - 1, y + 1, z0 + 1.5, z0 + 2.7)], ())]


OBJETS = {"miroir": "Miroir", "interphone": "Interphone", "applique": "Applique", "patere": "Patère {}", "cadre_mur": "Cadre {}",
          "tableau": "Tableau électrique", "plateau": "Étagère flottante"}


def prise_fibre():
    f = piece.PRISE_FIBRE
    return f["x"] - 2.5, f["x"], f["y0"], f["y1"], f["z0"], f["z1"]


def objets(version):
    """[(nom de l'élément, bloc)] des petits objets de la version, dans l'ordre du modèle."""
    rangs, sortie = {}, []
    for b in E.VERSIONS[version].MEUBLES:
        if b.role in OBJETS and b.nom != "vide_poche":
            rangs[b.role] = rangs.get(b.role, 0) + 1
            sortie.append((OBJETS[b.role].format(rangs[b.role]), b))
    return sortie


def _objets(version):
    M, cadres = E.VERSIONS[version], 0
    dessins = {"interphone": _interphone, "applique": _applique, "patere": _patere, "tableau": _tableau}
    for nom, b in objets(version):
        v = E.bornes(b)
        if b.role == "miroir":
            parties = _miroir(M, v)
        elif b.role == "cadre_mur":
            parties, cadres = _cadre(v, cadres), cadres + 1
        elif b.role == "plateau":
            parties = [("bois", [contour(piece.contour_arrondi(*v[:4], b.arrondi), *v[4:], BORD)], ())]
        else:
            parties = dessins[b.role](v)
        for matiere, formes, tours in parties:
            yield Partie(nom, matiere, formes, "", b.mur, tours)
    for matiere, formes, tours in _prise(prise_fibre()):
        yield Partie("Prise fibre", matiere, formes, "", "e", tours)


@cache
def parties(version) -> tuple:
    """Toutes les formes de la version, une partie par matière."""
    return (*_meubles(version), *_portes(version), *_objets(version))
