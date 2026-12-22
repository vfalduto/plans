"""Les éléments de la chambre tels qu'on les touche : murs, placard, meubles (leurs fiches, dans meubles/), objets, et ce qui
s'ouvre. Lu par la 3D de la page (vue3d.py) et par les contrôles (controles.py).

Une ouverture est un `Mobile`, comme dans la cuisine. Repère de la pièce : x vers l'est, y vers le sud, z vers le haut, en cm.
Les épaisseurs marquées « indicatif » ne servent qu'à dessiner : la page ne les donne pas.
"""
import itertools
from dataclasses import dataclass
from functools import cache

from commun.meuble import Meuble
from meubles import chevets_chambre, commode_chambre, lit_chambre, niche_chambre, plan_chambre, tete_lit_chambre
from pieces.chambre.amenagement import document as M
from pieces.chambre.pose import Pose, net
from pieces.cuisine.amenagement.elements import Mobile, se_touchent

NORD, SUD, OUEST, EST = (0, -1), (0, 1), (-1, 0), (1, 0)   # le dehors de chaque mur
EP_PORTE = 4                 # indicatif : vantail de la porte du couloir
EP_VANTAIL = 1.6             # indicatif : vantaux du placard et de la fenêtre
RAILS_PLACARD = (2.5, 4.5)   # derrière le nu de la cloison, comme sur le plan : vantail nord, vantail sud
RAILS_FENETRE = (4, 8)       # dans l'épaisseur du mur, comme sur le plan : vantail fixe, vantail coulissant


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
    suite = (("lit", "Lit", lit_chambre.fiche(), lit_chambre), ("tete", "Tête de lit", tete_lit_chambre.fiche(), tete_lit_chambre),
             ("chevet_ouest", "Chevet ouest", chevets_chambre.fiche("ouest"), chevets_chambre),
             ("chevet_est", "Chevet est", chevets_chambre.fiche("est"), chevets_chambre),
             ("plan", "Plan du mur est", plan_chambre.fiche(), plan_chambre),
             ("commode_nord", "Commode nord", commode_chambre.fiche("Commode nord"), commode_chambre),
             ("commode_sud", "Commode sud", commode_chambre.fiche("Commode sud"), commode_chambre),
             ("niche", "Niche à pantalons", niche_chambre.fiche(), niche_chambre))
    return tuple(Pose3D(cle, nom, fiche, M.POSES[cle], module.MANQUE) for cle, nom, fiche, module in suite)


# ------------------------------------------------------------------ la pièce
@cache
def enveloppe() -> tuple:
    """(élément, matière, mur qui le porte, boîte) : murs, linteaux, cloison du placard, vantail fixe de la fenêtre."""
    L, P, H, ep, po, pl, fe, d = M.L, M.P, M.H, M.EP, M.PORTE, M.PLACARD, M.FENETRE, M.DECROCHE
    a, b = pl["porte"]
    fond, dehors = pl["x1"] - pl["jambage"], L + ep["e"]
    mur = lambda nom, v, *boite: (nom, "mur", v, boite)  # noqa: E731
    return (
        mur("Mur nord", NORD, -ep["o"], dehors, -ep["n"], 0, 0, H), mur("Mur sud", SUD, -ep["o"], dehors, P, P + ep["s"], 0, H),
        mur("Mur ouest", OUEST, -ep["o"], 0, 0, po["a"], 0, H), mur("Mur ouest", OUEST, -ep["o"], 0, po["b"], P, 0, H),
        mur("Mur ouest", OUEST, -ep["o"], 0, po["a"], po["b"], M.H_PORTE, H),
        mur("Mur est", EST, L, dehors, 0, fe["y0"], 0, H), mur("Mur est", EST, L, dehors, fe["y1"], P, 0, H),
        mur("Mur est", EST, L, dehors, fe["y0"], fe["y1"], 0, fe["allege"]), mur("Mur est", EST, L, dehors, fe["y0"], fe["y1"], fe["linteau"], H),
        mur("Décroché", EST, d["x0"], d["x1"], d["y0"], d["y1"], 0, H),
        mur("Placard, cloison", None, pl["x0"], pl["x1"], pl["y0"], pl["y0"] + pl["cloison"], 0, H),
        mur("Placard, cloison", None, fond, pl["x1"], pl["y0"] + pl["cloison"], a, 0, H),
        mur("Placard, cloison", None, fond, pl["x1"], b, pl["y1"], 0, H),
        mur("Placard, cloison", None, fond, pl["x1"], a, b, M.H_PORTE, H),
        ("Fenêtre, vantail fixe", "verre", EST, _vantail_fenetre(0)),
    )


def _vantail_fenetre(k):
    """Vantail fixe (0, au nord) ou coulissant (1, au sud) : la largeur du plan, recouvrement compris."""
    fe, x = M.FENETRE, M.L + RAILS_FENETRE[k]
    large = (fe["y1"] - fe["y0"] + fe["recouvrement"]) / 2
    y0 = fe["y1"] - large if k else fe["y0"]
    return x - EP_VANTAIL / 2, x + EP_VANTAIL / 2, net(y0), net(y0 + large), fe["allege"], fe["linteau"]


def _vantail_placard(k):
    """Vantail nord (0) ou sud (1), fermé."""
    pl = M.PLACARD
    (a, b), x = pl["porte"], pl["x1"] - RAILS_PLACARD[k]
    large = (b - a + pl["recouvrement"]) / 2
    y0 = b - large if k else a
    return net(x - EP_VANTAIL / 2), net(x + EP_VANTAIL / 2), y0, y0 + large, 0, M.H_PORTE


@cache
def fixes() -> tuple:
    """(élément, boîte) de tout ce qui ne bouge pas : la pièce, les meubles, la climatisation, appliques et prises."""
    res = [(nom, boite) for nom, _, _, boite in enveloppe()]
    res += [(m.nom, m.boite(p)) for m in meubles() for p in m.fiche.planches if not p.mobile]
    return tuple(res + [(nom, boite) for nom, _, _, boite in objets()])


@cache
def objets() -> tuple:
    """(élément, matière, mur, boîte) de ce qui est accroché aux murs. Profondeurs indicatives."""
    c, ap, pr, pa = M.CLIM, M.APPLIQUES, M.PRISES, M.PATERES
    res = [("Climatisation", "blanc", NORD, tuple(c[k] for k in ("x0", "x1", "y0", "y1", "z0", "z1")))]
    for cote, x, xp in zip(("ouest", "est"), ap["x"], pr["x"], strict=True):
        res.append((f"Applique {cote}", "lampe", SUD, (x - ap["l"] / 2, x + ap["l"] / 2, M.P - ap["l"], M.P, ap["z0"], ap["z1"])))
        res.append((f"Prises, chevet {cote}", "prise", SUD, (xp - pr["l"] / 2, xp + pr["l"] / 2, M.P - 1, M.P, pr["z0"], pr["z1"])))
    return (*res, *((f"Patère {i + 1}", "noir", EST, (2 * pa["x"] - M.L - 2, M.L, y - 1.6, y + 1.6, pa["z"] - 1.6, pa["z"] + 1.6))
                    for i, y in enumerate(pa["y"])))


# ------------------------------------------------------------------ ce qui s'ouvre
def _tiroirs(m):
    """Les tiroirs d'une commode : ils sortent vers la pièce."""
    for x in m.fiche.mobiles:
        boites = tuple(("façade", m.boite(p)) for p in m.fiche.planches if p.mobile == x.nom)
        course = m.pose.sens * x.course
        yield Mobile(f"{m.nom}, {x.nom}", boites, course=(0, course) if m.pose.long == "x" else (course, 0))


@cache
def mobiles() -> tuple:
    po, pl, fe = M.PORTE, M.PLACARD, M.FENETRE
    gond, sens = (po["a"], -1) if po["gond"] == "a" else (po["b"], 1)
    porte = Mobile("Porte du couloir", (("porte", (-EP_PORTE, 0, po["a"], po["b"], 0, M.H_PORTE)),), "z", (0, gond, 0), -sens * 90)
    nord, sud = _vantail_placard(0), _vantail_placard(1)
    course = pl["porte"][1] - nord[3]
    coulissant, fixe = _vantail_fenetre(1), _vantail_fenetre(0)
    return (porte, Mobile("Placard, vantail nord", (("porte", nord),), course=(0, course)),
            Mobile("Placard, vantail sud", (("porte", sud),), course=(0, -course)),
            Mobile("Fenêtre, vantail coulissant", (("verre", coulissant),), course=(0, fixe[2] - coulissant[2])),
            *(t for m in meubles() if m.fiche.mobiles for t in _tiroirs(m)))


def _se_genent(a, b):
    """L'un touche l'autre, ouvert, au cours de sa propre ouverture."""
    for m, n in ((a, b), (b, a)):
        ouvert = n.solides(1)
        if any(se_touchent(s, o) for k in range(1, 9) for s in m.solides(k / 8) for o in ouvert):
            return True
    return False


@cache
def conflits() -> tuple:
    """Paires d'indices de mobiles() qui ne s'ouvrent pas ensemble. Les deux vantaux du placard se croisent sans se toucher, mais
    ouvrir l'un referme l'autre moitié : on n'en ouvre qu'un."""
    ms = mobiles()
    placard = {"Placard, vantail nord", "Placard, vantail sud"}
    return tuple((i, j) for i, j in itertools.combinations(range(len(ms)), 2)
                 if {ms[i].nom, ms[j].nom} == placard or _se_genent(ms[i], ms[j]))
