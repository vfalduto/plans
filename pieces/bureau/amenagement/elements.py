"""Les éléments de la chambre-bureau tels qu'on les touche : murs, meubles (leurs fiches, dans meubles/) et ce qui s'ouvre. Lu par
la 3D de la page (vue3d.py) et par les contrôles (controles.py).

Une ouverture est un `Mobile`, comme dans la cuisine. Repère de la pièce : x vers l'est, y vers le sud, z vers le haut, en cm.
Les valeurs marquées « indicatif » ne servent qu'à dessiner.
"""
import itertools
from dataclasses import dataclass
from functools import cache

from commun.meuble import Meuble
from meubles import armoire_bureau, lit_bureau, table_bureau, tete_lit_bureau
from pieces.bureau import piece as M
from pieces.bureau.amenagement import p1
from pieces.chambre.pose import Pose
from pieces.cuisine.amenagement.elements import EST, NORD, OUEST, SUD, Mobile, se_touchent

EP_PORTE = 4                 # indicatif : vantail de la porte du couloir
EP_BATTANT = 4               # indicatif : battants de la fenêtre
PORTE, COFFRE = "Porte du couloir", "Lit, sommier et matelas"


@dataclass(frozen=True)
class Pose3D:
    """Un meuble à sa place : son nom dans la pièce, sa fiche, sa pose, ce que sa fiche dit manquer."""
    cle: str
    nom: str
    fiche: Meuble
    pose: Pose
    manque: tuple

    def boite(self, p):
        return self.pose.boite(*p.bornes)


@cache
def meubles() -> tuple:
    suite = (("bureau", "Bureau", table_bureau), ("armoire", "Armoire", armoire_bureau), ("lit", "Lit", lit_bureau),
             ("tete", "Tête de lit-tablette", tete_lit_bureau))
    return tuple(Pose3D(cle, nom, module.fiche(), p1.POSES[cle], module.MANQUE) for cle, nom, module in suite)


@cache
def enveloppe() -> tuple:
    """(élément, mur qui le porte, boîte) : les murs du plan, linteaux et allège compris."""
    L, P, H, ep, po, fe, de = M.L, M.P, M.H, M.EP, M.PORTE, M.FENETRE, M.DECROCHE
    o, est = ep["o"], L + ep["e"]
    x, xs, y0, y1 = de["x"], de["x_sud"], de["y0"], de["y1"]
    return (
        ("Mur nord", NORD, (-o, est, -ep["n"], 0, 0, H)), ("Mur sud", SUD, (xs - o, est, P, P + ep["s"], 0, H)),
        ("Mur est", EST, (L, est, 0, po["a"], 0, H)), ("Mur est", EST, (L, est, po["b"], P, 0, H)),
        ("Mur est", EST, (L, est, po["a"], po["b"], M.H_PORTE, H)),
        ("Mur ouest", OUEST, (-o, 0, 0, fe["y0"], 0, H)), ("Mur ouest", OUEST, (-o, 0, fe["y1"], y0, 0, H)),
        ("Mur ouest", OUEST, (-o, 0, fe["y0"], fe["y1"], 0, fe["allege"])), ("Mur ouest", OUEST, (-o, 0, fe["y0"], fe["y1"], fe["linteau"], H)),
        ("Décroché, retour nord", OUEST, (x - o, -o, y0 - o, y0, 0, H)), ("Décroché, fond", OUEST, (x - o, x, y0, y1, 0, H)),
        ("Décroché, ressaut", SUD, (x - o, xs - o, y1, y1 + o, 0, H)), ("Décroché, retour sud", OUEST, (xs - o, xs, y1, P, 0, H)),
    )


@cache
def chaise() -> tuple:
    """Boîtes de la chaise, face au bureau, à la place du plan. Hauteurs et épaisseurs indicatives."""
    c, b = table_bureau.CHAISE, p1.BUREAU
    xm, y0 = (b["x0"] + b["x1"]) / 2, b["y1"] + 6
    x0, x1, y1 = xm - c["l"] / 2, xm + c["l"] / 2, y0 + c["p"]
    pieds = [(x, x + 3, y, y + 3, 0, 43) for x in (x0 + 2, x1 - 5) for y in (y0 + 2, y1 - 5)]
    return ((x0, x1, y0, y1, 43, 47), (x0, x1, y1 - 4, y1, 47, 88), *pieds)


@cache
def fixes() -> tuple:
    """(élément, boîte) de tout ce qui ne bouge pas : la pièce, les meubles, la chaise."""
    res = [(nom, boite) for nom, _, boite in enveloppe()] + [("Chaise", b) for b in chaise()]
    return tuple(res + [(f"{m.nom}, coffre" if m.cle == "lit" else m.nom, m.boite(p)) for m in meubles() for p in m.fiche.planches
                        if not p.mobile and p.nom not in ("sommier", "matelas")])


# ------------------------------------------------------------------ ce qui s'ouvre
def porte(angle=90):
    po = M.PORTE
    return Mobile(PORTE, (("porte", (M.L, M.L + EP_PORTE, po["a"], po["b"], 0, M.H_PORTE)),), "z", (M.L, po["b"], 0), angle)


def porte_a_fond():
    """Boîte du vantail rabattu contre le mur est, à 180°."""
    po = M.PORTE
    return M.L - EP_PORTE, M.L, po["b"], 2 * po["b"] - po["a"], 0, M.H_PORTE


def _battant(k):
    """Un battant de la fenêtre, nord (0) ou sud (1) : deux battants vers l'intérieur, le type n'est pas relevé."""
    fe = M.FENETRE
    milieu = (fe["y0"] + fe["y1"]) / 2
    y0, y1 = (milieu, fe["y1"]) if k else (fe["y0"], milieu)
    return Mobile(f"Fenêtre, battant {'sud' if k else 'nord'}", (("verre", (-EP_BATTANT, 0, y0, y1, fe["allege"], fe["linteau"])),), "z",
                  (0, y1 if k else y0, 0), -90 if k else 90)


def _sommier():
    """Le sommier et le matelas se lèvent ensemble depuis le côté libre ; axe au mur sud, en haut du matelas."""
    lit = next(m for m in meubles() if m.cle == "lit")
    boites = tuple((p.nom, lit.boite(p)) for p in lit.fiche.planches if p.nom in ("sommier", "matelas"))
    return Mobile(COFFRE, boites, "x", (0, M.P, lit_bureau.Z1), lit_bureau.ANGLE)


def _portes_armoire():
    m = next(m for m in meubles() if m.cle == "armoire")
    for x in m.fiche.mobiles:
        boites = tuple(("façade", m.boite(p)) for p in m.fiche.planches if p.mobile == x.nom)
        yield Mobile(f"{m.nom}, {x.nom}", boites, "z", (*m.pose.point(x.x, x.y), 0), -90 * x.sens)


@cache
def mobiles() -> tuple:
    return (porte(), *_portes_armoire(), _sommier(), _battant(0), _battant(1))


@cache
def conflits() -> tuple:
    """Paires d'indices de mobiles() dont l'un touche l'autre, ouvert, en s'ouvrant."""
    def genent(a, b):
        return any(se_touchent(s, o) for m, n in ((a, b), (b, a)) for o in n.solides(1) for k in range(1, 13) for s in m.solides(k / 12))
    ms = mobiles()
    return tuple((i, j) for i, j in itertools.combinations(range(len(ms)), 2) if genent(ms[i], ms[j]))
