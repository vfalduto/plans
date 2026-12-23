"""Vraies formes de l'onglet 3D de la chambre, à la place des volumes simples (commun/formes.py les décrit, commun/formes.js les dessine).

`de(nom, volumes)` reçoit les volumes simples d'un élément de vue3d.py, déjà dans le repère de la pièce, et rend [(matière, formes)].
Les cotes viennent donc du modèle ; une forme tient dans l'emprise de son élément, sauf ce que HORS_VOLUME annonce. Aucun choix en
attente n'est tranché : pas de poignée aux chevets, pas d'attache aux barres de la niche, pas de lames à la tête de lit.
"""
import math

from commun import literie
from commun.formes import bande, barre, boite, coussin, tube
from pieces.chambre.piece import FENETRE

JOINT = 0.15                                      # indicatif : demi-jeu autour d'une façade
GONFLE = 8                                        # indicatif : hauteur de la couette, bord replié compris
BEQUILLE = 2.8                                    # indicatif : saillie des poignées de la porte
TETE = (0, 1)                                     # la tête du lit est au sud

# élément : (rangs de la boîte où il dépasse, de combien, ce que la fiche en dit)
HORS_VOLUME = {"Porte du couloir": ((0, 1), BEQUILLE, "Poignée indicative.")}


def _boites(volumes, matiere=None):
    return [v["b"] for v in volumes if matiere in (None, v["m"])]


def _milieu(a, b):
    return (a + b) / 2


# ------------------------------------------------------------------ le lit
def lit(volumes):
    """Pieds ronds qui s'affinent, sommier tapissé, matelas."""
    pieds = [barre((_milieu(b[0], b[1]), _milieu(b[2], b[3]), b[4]), (_milieu(b[0], b[1]), _milieu(b[2], b[3]), b[5]), (b[1] - b[0]) * 0.32, (b[1] - b[0]) / 2)
             for b in _boites(volumes, "noir")]
    (sommier,), (matelas,) = _boites(volumes, "sommier"), _boites(volumes, "matelas")
    return [("noir", pieds), ("sommier", [coussin(*sommier, 1.5)]), *literie.matelas(matelas)]


def couette_et_oreillers(volumes):
    (c,), oreillers = _boites(volumes, "couette"), _boites(volumes, "matelas")
    return [*literie.couette((*c[:5], c[4] + GONFLE), TETE), *(f for b in oreillers for f in literie.oreiller(b))]


# ------------------------------------------------------------------ meubles
def panneau(volumes):
    """Des panneaux aux arêtes adoucies, à leur matière."""
    return [(v["m"], [coussin(*v["b"], 0.4)]) for v in volumes]


def commode(volumes):
    return [("meuble", [coussin(*b, 0.3) for b in _boites(volumes)])]


def _ombre(x0, x1, y0, y1, z0, z1, r):
    """Le fond sombre d'un joint, en retrait de r."""
    return boite(x0 + r, x1 - r, y0 + r, y1 - r, z0, z1)


def tiroir(volumes):
    """La façade et son jeu, une poignée barre sur deux pattes, le bac."""
    ((x0, x1, y0, y1, z0, z1),), ((p0, p1, q0, q1, h0, h1),) = _boites(volumes, "meuble"), _boites(volumes, "noir")
    r, z = (h1 - h0) * 0.3, _milieu(h0, h1)
    pattes = [barre((p0 + r, y, z), (p1, y, z), r * 0.8) for y in (q0 + 1.5, q1 - 1.5)]
    return [("meuble", [boite(x0, x1, y0 + JOINT, y1 - JOINT, z0 + JOINT, z1 - JOINT)]),
            ("noir", [barre((p0 + r, q0, z), (p0 + r, q1, z), r), *pattes]), ("joint", [_ombre(x0, x1, y0 + JOINT, y1 - JOINT, z0, z1, 0.03)]), ("dedans", [boite(*b) for b in _boites(volumes, "dedans")])]


def chevet(volumes):
    """Le corps et le tiroir, séparés d'un jeu ; ni poignée ni niche : rien n'est décidé."""
    (corps, tiroir) = sorted(_boites(volumes), key=lambda b: b[4])
    (x0, x1, y0, y1, z0, z), z1 = corps, tiroir[5]
    return [("meuble", [boite(x0, x1, y0, y1, z0, z - JOINT), boite(x0, x1, y0, y1, z + JOINT, z1)]),
            ("joint", [_ombre(x0, x1, y0, y1, z - JOINT, z + JOINT, 0.03)])]


def barre_de_niche(volumes):
    ((x0, x1, y0, y1, z0, z1),) = _boites(volumes)
    x, z = _milieu(x0, x1), _milieu(z0, z1)
    return [("acier", [barre((x, y0, z), (x, y1, z), (x1 - x0) / 2)])]


# ------------------------------------------------------------------ vêtements
def pantalons(volumes):
    """Pliés sur leur barre : deux pans qui tombent, l'un un peu plus court."""
    e, tas = 0.6, {"vetement": [], "vetement_b": [], "vetement_c": []}
    for i, (x0, x1, y0, y1, z0, z1) in enumerate(_boites(volumes)):
        x, r = _milieu(x0, x1), (x1 - x0) / 2 - 0.6
        haut = z1 - r - e / 2

        def pan(s, bas, x=x, r=r, haut=haut, i=i):
            return [(x + s * (r - 0.5 * math.sin(math.pi * k / 8) * math.sin(k * 1.3 + i) ** 2), bas + (haut - bas) * k / 8) for k in range(8)]

        arc = [(x - r * math.cos(math.pi * k / 10), haut + r * math.sin(math.pi * k / 10)) for k in range(11)]
        tas[list(tas)[i % 3]].append(bande([*pan(-1, z0 + e / 2), *arc, *reversed(pan(1, z0 + 3 + 2 * (i % 2)))], y0 + 0.4, y1 - 0.4, e, "y"))
    return list(tas.items())


def vetements_portes(volumes):
    """Un haut pendu par le col à chaque patère : épaules tombantes, deux manches, quelques plis devant."""
    res = []
    for i, (x0, x1, y0, y1, z0, z1) in enumerate(_boites(volumes)):
        y, demi, m, bas = _milieu(y0, y1), (y1 - y0) / 2, 1.5, z0 + 3 * (i % 2)
        x, epaule, corps = x1 - m - 0.4, z1 - 5.5, demi - m
        quoi = [coussin(x0 + 0.9, x1, y - corps, y + corps, bas, epaule + 1.4, 1.6, 0.3)]
        for s in (-1, 1):
            quoi += [barre((x, y + s * corps, epaule), (x, y + s, z1 - 1.1), m, 1), barre((x, y + s * corps, epaule + 0.3), (x - 0.8, y + s * corps, z0 + 14), m, 1.2)]
        quoi += [barre((x0 + 1.3, y + d, bas + 1.5), (x - 0.6, y + d * 0.3, z1 - 7), 0.9, 0.5) for d in (-2.4, 0.2, 2.6)]
        res.append((("vetement_b", "vetement_c", "vetement")[i % 3], quoi))
    return res


def patere(volumes):
    """Une platine au mur, une tige, un bouton."""
    ((x0, x1, y0, y1, z0, z1),) = _boites(volumes)
    y, z, r = _milieu(y0, y1), _milieu(z0, z1), (z1 - z0) / 2
    bouton = coussin(x0, x0 + 1.4, y - r * 0.8, y + r * 0.8, z - r * 0.8, z + r * 0.8, 0.7)
    return [("noir", [barre((x1 - 0.6, y, z), (x1, y, z), r), barre((x0 + 0.8, y, z), (x1, y, z), r * 0.4), bouton])]


# ------------------------------------------------------------------ au mur
def climatisation(volumes):
    ((x0, x1, y0, y1, z0, z1),) = _boites(volumes)
    return [("blanc", [coussin(x0, x1, y0, y1, z0, z1, 4), coussin(x0 + 5, x1 - 5, y1 - 9, y1 - 2.5, z0, z0 + 1.2, 0.4)]),
            ("noir", [boite(x0 + 6, x1 - 6, y1 - 10.4, y1 - 9.2, z0, z0 + 0.3)])]


def applique(volumes):
    """Un abat-jour ouvert en haut et en bas, tenu par une platine ; le mur est au sud."""
    ((x0, x1, y0, y1, z0, z1),) = _boites(volumes)
    x, r = _milieu(x0, x1), (y1 - y0) * 0.4
    y, z, e = y0 + r, _milieu(z0, z1), 0.25
    cercle = [(x + (r - e / 2) * math.cos(2 * math.pi * k / 32), y + (r - e / 2) * math.sin(2 * math.pi * k / 32)) for k in range(33)]
    return [("lampe", [bande(cercle, z0, z1, e, "z"), barre((x, y, z0 + 1.5), (x, y, z1 - 2), r * 0.45)]),
            ("noir", [coussin(x - 2.2, x + 2.2, y1 - 0.8, y1, z - 3, z + 3, 0.3), barre((x, y1 - 0.5, z), (x, y + r - e, z), 0.5)])]


def prises(volumes):
    """Une plaque et deux puits ; le mur est au sud."""
    ((x0, x1, y0, y1, z0, z1),) = _boites(volumes)
    pas, z = (x1 - x0) / 4, _milieu(z0, z1)
    return [("blanc", [coussin(x0, x1, y0 + 0.1, y1, z0, z1, 0.35)]),
            ("noir", [barre((x, y0, z), (x, y0 + 0.2, z), (z1 - z0) * 0.36) for x in (x0 + pas, x1 - pas)])]


# ------------------------------------------------------------------ ce qui s'ouvre dans les murs
def fenetre(volumes):
    """Un cadre blanc et sa vitre."""
    ((x0, x1, y0, y1, z0, z1),) = _boites(volumes)
    c = FENETRE["cadre"]
    cadre = [boite(x0, x1, y0, y0 + c, z0, z1), boite(x0, x1, y1 - c, y1, z0, z1),
             boite(x0, x1, y0 + c, y1 - c, z0, z0 + c), boite(x0, x1, y0 + c, y1 - c, z1 - c, z1)]
    return [("blanc", cadre), ("verre", [boite(x0 + 0.5, x1 - 0.5, y0 + c, y1 - c, z0 + c, z1 - c)])]


def vantail_de_placard(volumes, nord):
    """Un panneau et sa cuvette, du côté par où on le tire."""
    ((x0, x1, y0, y1, z0, z1),) = _boites(volumes)
    y, z = (y0 + 5) if nord else (y1 - 5), z0 + 100
    return [("porte", [coussin(x0, x1 - 0.1, y0, y1, z0, z1, 0.3)]), ("noir", [coussin(x1 - 0.4, x1, y - 1.5, y + 1.5, z - 7, z + 7, 0.2)])]


def porte(volumes):
    """Un panneau, une béquille de chaque côté, loin des gonds (au nord)."""
    ((x0, x1, y0, y1, z0, z1),) = _boites(volumes)
    y, z, acier = y1 - 6, z0 + 103, []
    for x, s in ((x0, -1), (x1, 1)):
        bout = x + s * (BEQUILLE - 0.7)
        acier += [barre((x, y, z), (x + s * 0.7, y, z), 2.4), tube([(x, y, z), (bout, y, z), (bout, y - 11, z)], 0.7)]
    return [("porte", [coussin(x0, x1, y0 + JOINT, y1 - JOINT, z0 + 0.5, z1 - JOINT, 0.3)]), ("acier", acier)]


_DE = {
    "Lit": lit, "Couette et oreillers": couette_et_oreillers, "Tête de lit": panneau, "Plan du mur est": panneau, "Joue du plan": panneau,
    "Chevet ouest": chevet, "Chevet est": chevet, "Pantalons": pantalons, "Vêtements portés": vetements_portes, "Climatisation": climatisation,
    "Porte du couloir": porte, "Fenêtre, vantail fixe": fenetre, "Fenêtre, vantail coulissant": fenetre,
    "Placard, vantail nord": lambda v: vantail_de_placard(v, True), "Placard, vantail sud": lambda v: vantail_de_placard(v, False),
}
_DEBUTS = {"Applique ": applique, "Prises, ": prises, "Patère ": patere, "Niche, ": barre_de_niche}


def de(nom, volumes):
    """Les formes d'un élément ; vide s'il reste en volume simple (murs, sol, plafond)."""
    if nom.startswith("Commode "):
        return (commode if nom.endswith("corps") else tiroir)(volumes)
    f = _DE.get(nom) or next((f for debut, f in _DEBUTS.items() if nom.startswith(debut)), None)
    return f(volumes) if f else []
