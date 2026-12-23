"""Formes des meubles et des objets de la chambre-bureau pour l'onglet 3D, aux cotes du plan (commun/formes.py en dit le format).

Dessinées ici, sans modèle de commerce : l'armoire, le lit et la tablette restent neutres, leur choix est en attente. Les volumes simples
restent la mesure ; une forme tient dans l'emprise de son élément, sauf ce que HORS_VOLUME annonce.

`de(nom, blocs)` rend [(matière, formes)] ; `blocs` : {matière du volume: [(x0, x1, y0, y1, z0, z1), …]}.
"""
import math

from commun import literie
from commun.formes import bande, barre, boite, coussin, tour, tube
from pieces.bureau.amenagement.elevations import _POIGNEE_PORTE

# élément : (côtés où il dépasse, rangs de la boîte), ce que la fiche en dit
HORS_VOLUME = {
    "Porte du couloir": ((0, 1), "Poignées indicatives, en plus de l'épaisseur."),
    "Fenêtre, battant sud": ((1,), "Poignée indicative, en plus de l'épaisseur."),
}


def _panneaux(boites, r=0.4):
    return [coussin(*b, r) for b in boites]


def bureau(blocs):
    """Plateau au bord adouci sur quatre pieds carrés, aux coins comme sur la fiche."""
    return [("bois", _panneaux(blocs["bois"], 0.8)), ("noir", _panneaux(blocs["noir"], 0.5))]


def tablette(blocs):
    """Le volume de la fiche, arêtes adoucies : rien ne dit encore ce qu'il y a dessous."""
    return [("bois", _panneaux(blocs["bois"], 0.8))]


def chaise(blocs):
    """Une chaise de bureau : assise et dossier rembourrés, colonne, étoile de cinq branches à roulettes. Dossier au sud."""
    assise, dos = blocs["chaise"][:2]
    x0, x1, y0, y1, _, z = assise
    haut, xm, ym, r = dos[5], (x0 + x1) / 2, (y0 + y1) / 2, 2.6
    bout = min(x1 - x0, y1 - y0) / 2 - r                             # l'étoile tient sous l'assise, roulettes comprises
    tissu = [coussin(x0, x1, y0, y1 - 4, z - 6, z, 2.8, 1), coussin(x0 + 3, x1 - 3, y1 - 5.5, y1, z + 9, haut, 2.6, 0.8)]
    noir = [coussin(xm - 10, xm + 10, ym - 10, ym + 10, z - 8, z - 5.5, 1), barre((xm, ym, 7), (xm, ym, z - 7), 2.8, 1.9),
            tube([(xm, ym + 6, z - 7), (xm, y1 - 8, z - 7), (xm, y1 - 3.5, z - 3), (xm, y1 - 3.5, z + 16)], 1.5)]
    for k in range(5):
        a = math.radians(90 + 72 * k)
        c, s = math.cos(a), math.sin(a)
        x, y = xm + bout * c, ym + bout * s
        noir += [barre((xm, ym, 8.5), (x, y, 6.6), 2, 1.2), barre((x - 1.4 * s, y + 1.4 * c, r), (x + 1.4 * s, y - 1.4 * c, r), r)]
    return [("chaise", tissu), ("noir", noir)]


def armoire_interieur(blocs):
    """Caisson, tablette et tringles de face, ronds."""
    tringles = [barre(((x0 + x1) / 2, y0, (z0 + z1) / 2), ((x0 + x1) / 2, y1, (z0 + z1) / 2), (z1 - z0) / 2) for x0, x1, y0, y1, z0, z1 in blocs["acier"]]
    return [("meuble", _panneaux(blocs["meuble"], 0.3)), ("dedans", _panneaux(blocs["dedans"], 0.3)), ("acier", tringles)]


def armoire_porte(blocs):
    """Façade unie, un jeu tout autour, une poignée barre sur deux plots."""
    j, (x0, x1, y0, y1, z0, z1) = 0.3, blocs["meuble"][0]
    noir = []
    for a0, a1, b0, b1, c0, c1 in blocs["noir"]:
        x, r = (a0 + a1) / 2, (a1 - a0) / 2
        noir.append(barre((x, b1 - r, c0), (x, b1 - r, c1), r))
        noir += [barre((x, b0 - 0.1, z), (x, b1 - r, z), r * 0.8) for z in (c0 + 3, c1 - 3)]
    return [("meuble", [coussin(x0 + j, x1 - j, y0 + 0.1, y1, z0 + j, z1 - j, 0.3)]), ("noir", noir)]


def coffre(blocs):
    return [("meuble", _panneaux(blocs["meuble"]))]


def sommier_et_matelas(blocs):
    """Un cadre et ses lattes, visibles quand il se lève ; dessus, la literie commune (commun/literie.py), tête à l'est."""
    x0, x1, y0, y1, z0, z1 = blocs["sommier"][0]
    c, pas = 5, 9
    cadre = [coussin(x0, x1, y, y + c, z0, z1, 0.4) for y in (y0, y1 - c)] + [coussin(x, x + c, y0 + c, y1 - c, z0, z1, 0.4) for x in (x0, x1 - c)]
    n = int((x1 - x0 - 2 * c) // pas)
    ecart = (x1 - x0 - 2 * c) / n
    lattes = [coussin(x0 + c + ecart * (k + 0.5) - 3, x0 + c + ecart * (k + 0.5) + 3, y0 + c, y1 - c, z1 - 1.8, z1 - 0.6, 0.4) for k in range(n)]
    res = [("sommier", cadre), ("lattes", lattes), *literie.matelas(blocs["matelas"][0]), *literie.couette(blocs["couette"][0], (1, 0))]
    return res + [(matiere, [f for b in blocs["oreiller"] for m, quoi in literie.oreiller(b) if m == matiere for f in quoi])
                  for matiere, _ in literie.oreiller(blocs["oreiller"][0])]


def porte(blocs):
    """Vantail uni et une béquille de chaque côté, à la hauteur de l'élévation est ; paumelles au sud."""
    x0, x1, y0, y1, z0, z1 = blocs["porte"][0]
    retrait, z = _POIGNEE_PORTE
    y, acier = y0 + retrait, []
    for x, s in ((x0, -1), (x1, 1)):
        acier += [barre((x, y, z), (x + s * 0.8, y, z), 2.6), barre((x, y, z), (x + s * 5, y, z), 0.9),
                  barre((x + s * 4.4, y - 0.6, z), (x + s * 4.4, y + 12, z), 0.9)]
    return [("porte", [coussin(x0, x1, y0 + 0.2, y1 - 0.2, z0 + 0.5, z1 - 0.2, 0.3)]), ("acier", acier)]


def battant(blocs, poignee=False):
    """Un cadre et sa vitre ; la poignée est sur le battant sud, au milieu de la fenêtre."""
    (x0, x1, y0, y1, z0, z1), c = blocs["verre"][0], 6
    cadre = [coussin(x0, x1, y, y + c, z0, z1, 0.5) for y in (y0, y1 - c)]
    cadre += [coussin(x0 + 0.1, x1 - 0.1, y0 + c - 0.5, y1 - c + 0.5, z, z + c, 0.5) for z in (z0, z1 - c)]
    res = [("porte", cadre), ("verre", [boite(x0 + 1.4, x1 - 1.4, y0 + c, y1 - c, z0 + c, z1 - c)])]
    if poignee:
        y, z = y0 + c / 2, (z0 + z1) / 2
        res.append(("acier", [coussin(x1 - 0.1, x1 + 1, y - 1.3, y + 1.3, z - 3.5, z + 3.5, 0.4), barre((x1, y, z), (x1 + 4, y, z), 0.8),
                              barre((x1 + 3.6, y, z + 0.6), (x1 + 3.6, y, z - 11), 0.8)]))
    return res


def valise(blocs):
    """Une valise rigide posée à plat, la poignée vers la pièce."""
    x0, x1, y0, y1, z0, z1 = blocs["valise"][0]
    zm, ym = (z0 + z1) / 2, (y0 + y1) / 2
    coques = [coussin(x0, x1 - 2, y0, y1, a, b, 4) for a, b in ((z0, zm - 0.3), (zm + 0.3, z1))]
    noir = [coussin(x0 + 0.6, x1 - 2.6, y0 + 0.6, y1 - 0.6, zm - 1, zm + 1, 0.9),
            tube([(x1 - 3, ym - 9, zm), (x1 - 0.9, ym - 8, zm), (x1 - 0.9, ym + 8, zm), (x1 - 3, ym + 9, zm)], 0.8)]
    return [("valise", coques), ("noir", noir)]


# ------------------------------------------------------------------ posés ou accrochés : ni sur le plan, ni dans les contrôles
def ecran(blocs):
    """Une dalle mince au bord étroit, tournée vers la chaise, sur un pied."""
    x0, x1, y0, y1, z0, z1 = blocs["ecran"][0]
    xm, ym, bas = (x0 + x1) / 2, (y0 + y1) / 2, z0 + 11
    noir = [coussin(x0, x1, ym - 1.2, ym + 1.2, bas, z1, 0.7), coussin(xm - 12, xm + 12, y0, y1, z0, z0 + 1.2, 0.5),
            coussin(xm - 2.5, xm + 2.5, ym - 3.2, ym - 1, z0 + 0.8, bas + 12, 0.8)]
    return [("noir", noir), ("ecran", [boite(x0 + 0.9, x1 - 0.9, ym + 1.1, ym + 1.25, bas + 1.5, z1 - 0.9)])]


def lampe(blocs):
    """Lampe d'architecte : socle rond, deux bras, une tête qui éclaire vers le bas, du côté de l'écran."""
    x0, x1, y0, y1, z0, z1 = blocs["lampe"][0]
    y, r, rt = (y0 + y1) / 2, (y1 - y0) / 2, 5.5
    pied, coude, tete = (x0 + r, y, z0), (x0 + 1.2, y, z0 + (z1 - z0) * 0.55), (x1 - rt, y, z1 - 1)
    noir = [tour(pied[0], y, [(r, z0), (r, z0 + 1.2), (r, z0 + 1.2), (r - 0.6, z0 + 1.7)]), barre((pied[0], y, z0 + 1.5), coude, 0.6),
            barre(coude, tete, 0.6), barre((coude[0], y - 1.2, coude[2]), (coude[0], y + 1.2, coude[2]), 1.1)]
    abat = tour(tete[0], y, [(rt, z1 - 8), (rt, z1 - 8), (2.2, z1 - 1.5), (1.6, z1)])
    return [("noir", [*noir, abat]), ("ampoule", [tour(tete[0], y, [(rt - 0.5, z1 - 8.1), (rt - 0.5, z1 - 7.9)])])]


def rideaux(blocs):
    """Deux rideaux repliés en vagues de part et d'autre de la fenêtre, et leur tringle."""
    tissu = []
    for x0, x1, y0, y1, z0, z1 in blocs["rideau"]:
        e, plis = 0.4, max(2, round((y1 - y0) / 6))
        a, n = (x1 - x0) / 2 - e, plis * 10
        ligne = [((x0 + x1) / 2 + a * math.sin(2 * math.pi * plis * k / n), y0 + e / 2 + (y1 - y0 - e) * k / n) for k in range(n + 1)]
        tissu.append(bande(ligne, z0, z1, e, "z"))
    x0, x1, y0, y1, z0, z1 = blocs["noir"][0]
    x, z, r = (x0 + x1) / 2, (z0 + z1) / 2, (z1 - z0) / 2
    return [("rideau", tissu), ("noir", [barre((x, y0 + 1, z), (x, y1 - 1, z), r * 0.7), *(coussin(x - r, x + r, a, a + 2.5, z0, z1, r) for a in (y0, y1 - 2.5))])]


_DE = {
    "Bureau": bureau, "Tête de lit-tablette": tablette, "Chaise": chaise, "Armoire, intérieur": armoire_interieur, "Lit, coffre": coffre,
    "Lit, sommier et matelas": sommier_et_matelas,
    "Porte du couloir": porte, "Fenêtre, battant nord": battant, "Fenêtre, battant sud": lambda b: battant(b, True), "Valise": valise,
    "Écran": ecran, "Lampe de bureau": lampe, "Rideaux": rideaux,
}


def de(nom, blocs):
    """[(matière, formes)] de l'élément, ou [] : il garde son volume simple."""
    f = armoire_porte if nom.startswith("Armoire, porte") else _DE.get(nom)
    return f(blocs) if f else []
