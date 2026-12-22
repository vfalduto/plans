"""Les éléments de l'entrée tels qu'on les touche, pour chaque version : ses meubles (meubles/), ses objets, et ce qui s'ouvre.

Lu par la 3D de la page (vue3d.py) et par les contrôles (controles.py). Une ouverture est un `Mobile`, comme dans la
cuisine. Repère du couloir : x vers l'est, y vers le sud, z vers le haut, en cm.
"""
import itertools
from dataclasses import dataclass
from functools import cache

from commun.meuble import Meuble, Porte, Tiroir
from meubles import banc_chaussures, banc_entree, console_entree, meuble_chaussures, meuble_haut_entree, penderie_pax
from pieces.cuisine.amenagement.elements import Mobile, bornes, se_touchent
from pieces.entree import piece
from pieces.entree.amenagement import document, victor
from pieces.entree.pose import Pose

VERSIONS = {"principale": document, "pax-couloir": victor}
DEHORS = {"n": (0, -1), "s": (0, 1), "o": (-1, 0), "e": (1, 0)}   # le dehors de chaque mur
VOISINES = {"cuisine": "Porte de la cuisine", "wc": "Porte du WC", "chambre": "Porte de la chambre",
            "sdb": "Porte de la salle de bain", "entree": "Porte d'entrée", "ouest": "Porte de la pièce ouest"}
COURSE_CUISINE = -83         # la porte à galandage glisse vers l'ouest de sa largeur (pieces/cuisine/modele.py, ENTREE)


@dataclass(frozen=True)
class Pose3D:
    """Un meuble de la version : sa fiche, sa place, ses volumes dessinés (pour les arrondis), ses poignées, ce qui manque."""
    fiche: Meuble
    pose: Pose
    blocs: tuple
    poignees: tuple
    manque: tuple

    def boite(self, p):
        return self.pose.boite(*p.bornes)

    def arrondi(self, p):
        """Le rayon du coin arrondi d'une planche : celui du volume dessiné à la même place."""
        return next((b.arrondi for b in self.blocs if b.arrondi and bornes(b) == self.boite(p)), 0)


@cache
def meubles(version) -> tuple:
    haut = Pose3D(meuble_haut_entree.fiche(version), meuble_haut_entree.REGLAGES[version]["pose"],
                  tuple(meuble_haut_entree.blocs(version)[0]), tuple(meuble_haut_entree.poignees(version)), meuble_haut_entree.MANQUE)
    penderie = Pose3D(penderie_pax.fiche(version), penderie_pax.REGLAGES[version]["pose"], tuple(penderie_pax.blocs(version)[0]),
                      tuple(penderie_pax.poignees(version)), penderie_pax.MANQUE)
    seuls = {"principale": (banc_entree, meuble_chaussures), "pax-couloir": (console_entree, banc_chaussures)}[version]
    return (*(Pose3D(m.fiche(), m.POSE, (*getattr(m, "SOCLES", ()), *m.CORPS), tuple(getattr(m, "POIGNEES", ())), m.MANQUE)
              for m in seuls), haut, penderie)


# ------------------------------------------------------------------ ce qui s'ouvre
def nom_mobile(m, nom):
    return f"{m.fiche.nom}, {nom}"


def _mobile(m, x):
    """Une porte, un tiroir ou un abattant de fiche, à sa place dans le couloir."""
    pose = m.pose
    boites = [m.boite(p) for p in m.fiche.planches if p.mobile == x.nom]
    f = boites[0]
    siennes = [b for _, *b in m.poignees if all(f[i] - 2 < (b[i] + b[i + 1]) / 2 < f[i + 1] + 2 for i in (0, 2, 4))]
    boites = tuple((nom, tuple(b)) for nom, b in [("façade", b) for b in boites] + [("poignée", b) for b in siennes])
    nom = nom_mobile(m, x.nom)
    if isinstance(x, Tiroir):
        course = pose.sens * x.course
        return Mobile(nom, boites, course=(0, course) if pose.long == "x" else (course, 0))
    if isinstance(x, Porte):                       # le quart de tour ou le miroir de la pose peut renverser le sens
        return Mobile(nom, boites, "z", (*pose.point(x.x, x.y), 0), 90 * x.sens * (pose.sens if pose.long == "y" else -pose.sens))
    px, py = pose.point(x.x, 0)
    return Mobile(nom, boites, pose.long, (px, py, x.z), x.angle * (pose.sens if pose.long == "x" else -pose.sens))


def _porte(p, butoir):
    """Une porte du couloir. Celle de l'entrée suit VANTAIL et BEQUILLE, comme sur le plan, jusqu'à son butoir."""
    nom, d = VOISINES[p["nom"]], DEHORS[p["mur"]]
    b = bornes(next(x for x in piece.ENVELOPPE if x.nom == f"porte_{p['nom']}"))
    if p["type"] == "coulissante":
        return Mobile(nom, (("porte", b),), course=(COURSE_CUISINE, 0))
    if p["nom"] == "entree":
        v, q = document.VANTAIL, document.BEQUILLE
        x, y = v["pivot"]
        axe = x - v["l"] + q["axe"]
        b = (x - v["l"], x, y, y + v["ep"], 0, v["h"])
        levier = [(axe - 0.8, axe + 0.8, y - q["saillie"], y, q["z"] - 0.8, q["z"] + 0.8),
                  (axe, axe + q["long"], y - q["saillie"], y - q["saillie"] + 1.6, q["z"] - 0.8, q["z"] + 0.8)]
        return Mobile(nom, (("porte", b), *(("poignée", c) for c in levier)), "z", (x, y, 0), -butoir)
    s = 1 if p["vers"] == "piece" else -1          # du côté où elle s'ouvre
    gond = p["a"] if p["gond"] == "a" else p["b"]
    if p["mur"] in "ns":
        pivot = (gond, b[3] if s * d[1] > 0 else b[2], 0)
        bout = lambda m: m.place((b[0] + b[1] - gond, pivot[1], 0), 1)[1] * s * d[1]  # noqa: E731
    else:
        pivot = (b[1] if s * d[0] > 0 else b[0], gond, 0)
        bout = lambda m: m.place((pivot[0], b[2] + b[3] - gond, 0), 1)[0] * s * d[0]  # noqa: E731
    return max((Mobile(nom, (("porte", b),), "z", pivot, a) for a in (90, -90)), key=bout)


@cache
def ouverture(version) -> dict:
    """La porte d'entrée contre les meubles de la version (document.ouverture)."""
    M = VERSIONS[version]
    proche = M.CHAUSSURES if version == "principale" else M.PENDERIE
    return document.ouverture(M.MEUBLES, proche)


@cache
def mobiles(version) -> tuple:
    res = [_mobile(m, x) for m in meubles(version) for x in m.fiche.mobiles]
    return (*res, *(_porte(p, ouverture(version)["butoir"]) for p in piece.PORTES if p["type"] != "passage"))


def _se_genent(a, b):
    """L'un touche l'autre, ouvert, au cours de sa propre ouverture."""
    for m, n in ((a, b), (b, a)):
        ouvert = n.solides(1)
        if any(se_touchent(s, o) for k in range(1, 9) for s in m.solides(k / 8) for o in ouvert):
            return True
    return False


@cache
def conflits(version) -> tuple:
    """Paires d'indices de mobiles() qui ne s'ouvrent pas ensemble."""
    ms = mobiles(version)
    return tuple((i, j) for i, j in itertools.combinations(range(len(ms)), 2) if _se_genent(ms[i], ms[j]))
