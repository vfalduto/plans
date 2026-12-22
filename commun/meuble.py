"""Moteur des meubles : une fiche (meubles/<meuble>.py) décrit ses planches une seule fois, ce module en tire le débit, le
plan de découpe, les achats, le poids et les volumes 3D (vues iso, Blender, 3D de la page). Guide : docs/meubles.md.

Une planche est une boîte dans le repère du meuble, en cm : x depuis le mur vers la pièce, y vers la droite du mur vu
de dos (le sud pour l'enfilade), z depuis le sol. Tout le reste (longueur, largeur, épaisseur, repère) s'en déduit.
Les dessins sont dans commun/meuble_dessins.py, les contrôles dans commun/meuble_controles.py, les vues de la page dans
commun/meuble_pages.py. Ni HTML, ni SVG, ni Blender ici.
"""
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from commun.dessin import f, virg

NATURES = ("possédé", "acheté", "modifié", "fabriqué")


def cote(v, n=None):
    """Cote affichée : 1 décimale au plus, virgule, sans « ,0 » ; n : nombre de décimales imposé (comme virg)."""
    return f(v).replace(".", ",") if n is None else virg(v, n)


def cote_juste(v):
    """Une cote de fiche, sans l'arrondir : 1,27 reste 1,27 ; un texte reste tel quel."""
    return v if isinstance(v, str) else cote(v, 2 if abs(v - round(v, 1)) > 1e-9 else None)


def bas(v):
    """Arrondi au mm inférieur : une pièce arrondie ne déborde jamais de sa place."""
    return math.floor(v * 10 + 1e-6) / 10


def prix(v):
    return f"{v:,.2f}".replace(",", " ").replace(".", ",") + " €"


# ------------------------------------------------------------------ matières
MATIERES = {   # clé : (face avant x1, côté y1, dessus z1) pour le dessin iso ; matériau Blender
    "chene":    (("#B7834B", "#9C6C3A", "#CFA06B"), "s_chene"),     # fil horizontal (dessus, tablettes, côtés)
    "chene_v":  (("#B7834B", "#9C6C3A", "#CFA06B"), "s_chene_v"),   # fil vertical (portes, façades)
    "pin_noir": (("#2A2A2E", "#1E1E21", "#3A3A3F"), "s_pin_noir"),  # pin peint noir mat
    "acier":    (("#8E9399", "#73787E", "#A9AEB4"), "noir"),        # chevilles peintes en noir
    "melamine": (("#F2F0EA", "#DAD7CF", "#FBFAF6"), "s_melamine"),  # mélaminé blanc
    "melamine_chene": (("#C39A68", "#AB8351", "#D6B284"), "s_chene"),        # mélaminé décor chêne
    "contreplaque": (("#D9BF94", "#C2A678", "#E6D2AE"), "s_chene"),          # peuplier
    "noir_gris": (("#4A4B4D", "#3B3C3E", "#5A5B5D"), "noir"),       # aggloméré mélaminé noir-gris (METOD)
    "fibre":    (("#8C6B4E", "#7A5C42", "#9E7C5E"), "s_fibre"),     # panneau de fibres dures (dos)
    "noir":     (("#26262A", "#1B1B1E", "#34343A"), "noir"),        # pieds, quincaillerie visible
}
_EC5 = "https://www.universityofgalway.ie/media/timberengineeringresearchgroup/Design-of-timber-structures_Volume2_Rules-and-formulas-according-to-Eurocode-5.pdf"
_EN338 = "https://roymech.org/Related/Construction/Timber.html"
# rho : kg/dm³ ; E : module moyen en flexion, MPa ; kdef : fluage en intérieur sec (Eurocode 5, classe de service 1).
# Densité du chêne : valeur de l'ancienne page. Contreplaqué : classe non connue, E prudent (E50).
PHYSIQUE = {
    "chene": dict(rho=0.7, E=10000, kdef=0.6, source=("EN 338, chêne D30", _EN338)),
    "contreplaque": dict(rho=0.45, E=5000, kdef=0.8, source=("EN 12369-2, classe E50 supposée", _EC5)),
    "melamine": dict(rho=0.65, E=2900, kdef=2.25, source=("EN 12369-1, aggloméré P4", _EC5)),
    "fibre": dict(rho=0.9, E=5000, kdef=2.25, source=("EN 12369-1, fibres dures", _EC5)),
}
PHYSIQUE["melamine_chene"] = PHYSIQUE["noir_gris"] = PHYSIQUE["melamine"]


# ------------------------------------------------------------------ volumes 3D (boîtes placées dans la pièce)
@dataclass
class Piece:
    nom: str
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float
    matiere: str = "chene"
    groupe: str = ""     # morceaux d'une même pièce de bois (tablette entaillée) : pas de joint entre eux
    forme: str = ""      # "" boîte ; "cyl_y" : rond d'axe y inscrit dans la boîte (chevilles en acier rond)
    angle: float = 0     # degrés, de x vers y : la boîte tournée autour de l'axe vertical de son centre

    @property
    def coins(self):
        """Ses quatre coins vus de dessus, tournés."""
        return tourner(((self.x0, self.x1), (self.y0, self.y1)), self.angle)


def evider(boite, trous):
    """Ce qui reste d'une boîte moins des boîtes, en boîtes sans chevauchement : les morceaux d'une pièce entaillée
    ou rainurée."""
    reste = [boite]
    for t in trous:
        suite = []
        for b in reste:
            if any(min(b1, t1) - max(b0, t0) <= 1e-6 for (b0, b1), (t0, t1) in zip(b, t)):
                suite.append(b)
                continue
            b = list(b)
            for i in range(3):                             # on détache ce qui dépasse du trou, axe par axe
                (b0, b1), (t0, t1) = b[i], t[i]
                suite += [tuple(b[:i] + [m] + b[i + 1:]) for m in ((b0, t0), (t1, b1)) if m[1] - m[0] > 1e-6]
                b[i] = (max(b0, t0), min(b1, t1))
        reste = suite
    return tuple(reste)


def tourner(boite, angle, centre=None):
    """Les quatre coins, vus de dessus, d'une boîte ((x0, x1), (y0, y1), …) tournée de `angle` degrés autour de `centre`
    (son milieu par défaut)."""
    (x0, x1), (y0, y1) = boite[:2]
    cx, cy = centre or ((x0 + x1) / 2, (y0 + y1) / 2)
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c)
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def derriere(a, b):
    """a est caché par b (vue depuis +x, +y, +z) : séparés sur un axe, a du côté bas."""
    if a.angle or b.angle:                                  # tournées : on compare leurs emprises
        (ax, ay), (bx, by) = zip(*a.coins), zip(*b.coins)
        return max(ax) <= min(bx) + 1e-6 or max(ay) <= min(by) + 1e-6 or a.z1 <= b.z0 + 1e-6
    return a.x1 <= b.x0 + 1e-6 or a.y1 <= b.y0 + 1e-6 or a.z1 <= b.z0 + 1e-6


def ordre(ps):
    """Ordre du peintre : tri topologique sur « derrière », repli sur la somme des centres en cas de cycle."""
    reste = sorted(ps, key=lambda p: p.x0 + p.x1 + p.y0 + p.y1 + p.z0 + p.z1)
    sortie = []
    while reste:
        for i, a in enumerate(reste):
            if not any(derriere(b, a) and not derriere(a, b) for b in reste if b is not a):
                sortie.append(reste.pop(i))
                break
        else:
            sortie.append(reste.pop(0))
    return sortie


def aretes(p, face, ps):
    """Arêtes visibles d'une face (avant x1, côté y1 ou dessus z1) : moins les portions communes avec une face
    coplanaire et contiguë d'un morceau du même groupe (le joint n'existe pas dans le bois)."""
    ax = {"x": 0, "y": 1, "z": 2}[face]
    lo = lambda q: (q.x0, q.y0, q.z0)  # noqa: E731
    hi = lambda q: (q.x1, q.y1, q.z1)  # noqa: E731
    a, b = [i for i in range(3) if i != ax]                 # axes de la face
    plan = hi(p)[ax]
    voisins = [q for q in ps if q is not p and p.groupe and q.groupe == p.groupe and abs(hi(q)[ax] - plan) < 1e-6]
    seg = []
    for fixe, cote in ((a, 0), (a, 1), (b, 0), (b, 1)):
        libre = b if fixe == a else a
        val = (lo(p), hi(p))[cote][fixe]
        morceaux = [(lo(p)[libre], hi(p)[libre])]
        for q in voisins:                                   # q touche p de l'autre côté de cette arête
            if abs((hi(q), lo(q))[cote][fixe] - val) > 1e-6:
                continue
            c0, c1 = lo(q)[libre], hi(q)[libre]
            morceaux = [m for u0, u1 in morceaux for m in ((u0, min(u1, c0)), (max(u0, c1), u1)) if m[1] - m[0] > 1e-6]
        for u0, u1 in morceaux:
            k0, k1 = [0, 0, 0], [0, 0, 0]
            k0[ax] = k1[ax] = plan
            k0[fixe] = k1[fixe] = val
            k0[libre], k1[libre] = u0, u1
            seg.append((tuple(k0), tuple(k1)))
    return seg


# ------------------------------------------------------------------ la fiche d'un meuble
@dataclass(frozen=True)
class Planche:
    """Une pièce du meuble. `piece` : son nom au débit (« Côté ») ; `nom` : unique dans le meuble (« M1 côté nord ») ;
    `fil` : l'axe de sa longueur. `panneau` : clé du panneau où elle se coupe ; un tuple : le premier assez large ;
    vide : pièce qu'on ne coupe pas (pied, meuble entier). `matiere` : celle du panneau si elle est vide. `mobile` : la
    porte ou le tiroir dont elle fait partie. `butee` : la porte qu'elle arrête ; elle est alors posée au mur, hors du
    meuble : comptée au débit et dans les volumes, pas dans ses cotes hors tout.
    `morceaux` : une pièce entaillée ou rainurée, en boîtes (x, y, z) sans chevauchement ; x, y, z restent la pièce à
    couper (débit, panneau, cotes hors tout, poids), les morceaux font l'iso, la 3D, Blender et les chevauchements.
    `forme` : « cyl_y » pour un rond d'axe y. `repere` : son repère au débit, s'il est choisi par la fiche.
    `angle` : une planche fixe posée de biais, en degrés de x vers y ; x, y, z et les morceaux la décrivent droite, puis
    tout tourne ensemble autour de l'axe vertical de son milieu. Le débit n'en dépend pas."""
    piece: str
    nom: str
    ou: str
    x: tuple
    y: tuple
    z: tuple
    fil: str = "y"
    groupe: str = ""
    panneau: str | tuple = ""
    matiere: str = ""
    note: str = ""
    mobile: str = ""
    butee: str = ""
    morceaux: tuple = ()
    forme: str = ""
    repere: str = ""
    angle: float = 0

    @property
    def bornes(self):
        return self.x, self.y, self.z

    @property
    def centre(self):
        return sum(self.x) / 2, sum(self.y) / 2

    def coins(self, boite=None):
        """Les quatre coins de la planche (ou d'un de ses morceaux), vus de dessus, à sa place."""
        return tourner(boite or self.bornes, self.angle, self.centre)

    @property
    def emprise(self):
        """La boîte droite qui contient la planche : ses bornes, sauf si elle est tournée."""
        if not self.angle:
            return self.bornes
        xs, ys = zip(*self.coins())
        return (min(xs), max(xs)), (min(ys), max(ys)), self.z

    @property
    def boites(self):
        """Le bois tel qu'il est : ses morceaux, ou sa boîte entière."""
        return self.morceaux or (self.bornes,)

    @property
    def dims(self):
        """(longueur dans le sens du fil, largeur, épaisseur), au mm."""
        cotes = {a: round(b1 - b0, 2) for a, (b0, b1) in zip("xyz", self.bornes)}
        lg = cotes.pop(self.fil)
        ep, lr = sorted(cotes.values())
        return round(lg, 1), round(lr, 1), ep


@dataclass(frozen=True)
class Porte:
    """Porte battante d'axe vertical (x, y) ; `sens` : 1 si elle s'étend vers +y depuis ses charnières, -1 sinon ;
    `angle` : ouverture de la charnière. Le dessin la montre à 90°."""
    nom: str
    x: float
    y: float
    sens: int
    angle: float = 110
    mot: str = "ouverte"

    def point(self, x, y, angle):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle)) * self.sens
        dx, dy = x - self.x, y - self.y
        return self.x + dx * c + dy * s, self.y + dy * c - dx * s

    def coins(self, bornes, angle):
        """Les quatre coins vus de dessus, la porte ouverte à `angle`."""
        (x0, x1), (y0, y1), _ = bornes
        return [self.point(x, y, angle) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]

    def deplacer(self, bornes):
        xs, ys = zip(*self.coins(bornes, 90))
        return (min(xs), max(xs)), (min(ys), max(ys)), bornes[2]


@dataclass(frozen=True)
class Tiroir:
    """Tiroir ou bac qui sort de `course` vers la pièce. `derriere` : la porte à ouvrir d'abord."""
    nom: str
    course: float
    mot: str = "sorti"
    derriere: str = ""

    def deplacer(self, bornes, part=1):
        (x0, x1), y, z = bornes
        return (x0 + self.course * part, x1 + self.course * part), y, z


@dataclass(frozen=True)
class Coulissante:
    """Porte qui glisse le long du mur, de `course` vers +y (négative : vers -y)."""
    nom: str
    course: float
    mot: str = "ouverte"

    def deplacer(self, bornes, part=1):
        x, (y0, y1), z = bornes
        return x, (y0 + self.course * part, y1 + self.course * part), z


@dataclass(frozen=True)
class Cote:
    """D'où vient une cote : « mesurée » sur place, « fiche » produit ou « supposée » ; `critique` : une erreur empêche
    de poser ou de monter le meuble."""
    nom: str
    valeur: float | str
    origine: str
    detail: str = ""
    critique: bool = False
    url: str = ""


class Cotes(list):
    """Le registre des cotes d'une fiche : `P = COTES("Profondeur", 60, "choisie")` note la cote et rend sa valeur, si
    bien que la valeur et son origine s'écrivent au même endroit."""
    ORIGINES = ("mesurée", "fiche", "supposée", "choisie")

    def __call__(self, nom, valeur, origine, detail="", critique=False, url=""):
        if origine not in self.ORIGINES:
            raise ValueError(f"cote « {nom} » : origine « {origine} » inconnue, attendu {', '.join(self.ORIGINES)}")
        self.append(Cote(nom, valeur, origine, detail, critique, url))
        return valeur


@dataclass(frozen=True)
class Charge:
    """Charge supposée sur les planches dont le nom au débit est `piece`, répartie sur la portée. `portee` : l'écart
    entre deux appuis d'une planche posée sur plusieurs, centrés sur elle ; les bouts dépassent. Sans portée, la planche
    ne repose que sur ses deux bouts."""
    piece: str
    kg: float
    source: str
    url: str = ""
    portee: float = 0


@dataclass
class Meuble:
    """La fiche. Un meuble possédé ou acheté se réduit à son nom, sa nature, sa position et ses boîtes ; le reste ne
    sert qu'à un meuble modifié ou fabriqué."""
    nom: str
    nature: str
    planches: list
    etat: str = ""
    position: tuple = (0, 0)                             # coin du meuble dans le repère de la pièce
    mobiles: list = field(default_factory=list)
    cotes: list = field(default_factory=list)
    charges: list = field(default_factory=list)
    panneaux: dict = field(default_factory=dict)
    quincaillerie: list = field(default_factory=list)
    magasins: dict = field(default_factory=dict)
    groupes: dict = field(default_factory=dict)          # groupe -> (lettre des repères, nom)
    chant: dict = field(default_factory=dict)            # chant à coller : poste, prix, rouleau (m), groupes
    trait: float = 0.3                                   # trait de scie

    def __post_init__(self):
        if self.nature not in NATURES:
            raise ValueError(f"{self.nom} : nature « {self.nature} » inconnue, attendu {', '.join(NATURES)}")
        noms = Counter(p.nom for p in self.planches)
        doubles = [n for n, k in noms.items() if k > 1]
        if doubles:
            raise ValueError(f"{self.nom} : deux pièces portent le même nom : {', '.join(doubles)}")
        inconnus = {n for p in self.planches for n in (p.mobile, p.butee) if n} - {m.nom for m in self.mobiles}
        if inconnus:
            raise ValueError(f"{self.nom} : porte ou tiroir non déclaré : {', '.join(sorted(inconnus))}")
        portes = {x.nom for x in self.mobiles if not isinstance(x, Tiroir)}
        perdus = [x.derriere for x in self.mobiles if isinstance(x, Tiroir) and x.derriere and x.derriere not in portes]
        if perdus:
            raise ValueError(f"{self.nom} : tiroir derrière une porte non déclarée : {', '.join(perdus)}")
        biais = [p.nom for p in self.planches if p.angle and p.mobile]
        if biais:
            raise ValueError(f"{self.nom} : une pièce de porte ou de tiroir ne peut pas être de biais : {', '.join(biais)}")
        dehors = [p.nom for p in self.planches for b in p.morceaux
                  if any(a0 < p0 - 1e-6 or a1 > p1 + 1e-6 or a1 <= a0 for (a0, a1), (p0, p1) in zip(b, p.bornes))]
        if dehors:
            raise ValueError(f"{self.nom} : morceau vide ou hors de sa pièce : {', '.join(dict.fromkeys(dehors))}")

    def cle_panneau(self, p):
        """Le panneau d'une planche ; parmi plusieurs, le premier assez large (le dernier si aucun ne l'est)."""
        if isinstance(p.panneau, str):
            return p.panneau
        return next((c for c in p.panneau if self.panneaux[c]["l"] >= p.dims[1]), p.panneau[-1])

    def matiere(self, p):
        return p.matiere or self.panneaux[self.cle_panneau(p)]["matiere"]


def hors_tout(planches):
    """(x, y, z) : les trois dimensions de la boîte qui contient les planches du meuble (sans une butée posée au mur)."""
    planches = [p for p in planches if not p.butee]
    return tuple(round(max(p.emprise[i][1] for p in planches) - min(p.emprise[i][0] for p in planches), 2)
                 for i in range(3))


def volumes(m, ouverts=()):
    """Les boîtes du meuble dans le repère de la pièce ; `ouverts` : noms des portes et tiroirs à dessiner ouverts. Les
    morceaux d'une pièce entaillée partagent son nom comme `groupe` : sans joint entre eux. Une pièce de biais garde son
    `angle` : chaque boîte est donnée droite, à la place de son propre centre."""
    mobiles = {x.nom: x for x in m.mobiles}
    dx, dy = m.position
    sortie = []
    for p in m.planches:
        nom, boites = p.nom, p.boites
        if p.mobile in ouverts:
            mob = mobiles[p.mobile]
            nom, boites = nom.replace(mob.nom, f"{mob.nom} ({mob.mot})", 1), [mob.deplacer(b) for b in boites]
        if p.angle:
            boites = [_recentrer(p, b) for b in boites]
        for i, ((x0, x1), (y0, y1), (z0, z1)) in enumerate(boites):
            sortie.append(Piece(nom if len(boites) == 1 else f"{nom}, morceau {i + 1}",
                                *(round(v, 3) for v in (dx + x0, dx + x1, dy + y0, dy + y1, z0, z1)), m.matiere(p),
                                nom if len(boites) > 1 and not p.forme else "", p.forme, p.angle))
    return sortie


def _recentrer(p, boite):
    """Un morceau d'une planche de biais : la boîte droite qui, tournée autour de son propre centre, prend sa place."""
    xs, ys = zip(*p.coins(boite))
    cx, cy = sum(xs) / 4, sum(ys) / 4
    (x0, x1), (y0, y1), z = boite
    return (cx - (x1 - x0) / 2, cx + (x1 - x0) / 2), (cy - (y1 - y0) / 2, cy + (y1 - y0) / 2), z


# ------------------------------------------------------------------ débit et plan de découpe
def pieces(m):
    """Une ligne par pièce à couper, repérée : mêmes nom, cotes et épaisseur, même repère (celui de la planche, si elle
    en a un)."""
    lignes, vus, rangs = [], {}, Counter()
    for p in m.planches:
        if not p.panneau:
            continue
        lg, lr, ep = p.dims
        cle = (p.groupe, p.piece, lg, lr, ep)
        if cle not in vus:
            rangs[p.groupe] += 1
            rep = p.repere or f"{m.groupes[p.groupe][0]}{rangs[p.groupe]}"
            if rep in vus.values():
                raise ValueError(f"{m.nom} : deux pièces différentes ont le repère {rep}")
            vus[cle] = rep
        lignes.append(dict(grp=p.groupe, nom=p.piece, L=lg, l=lr, ep=ep, ou=p.ou, note=p.note, rep=vus[cle],
                           panneau=m.cle_panneau(p), planche=p.nom))
    return lignes


def debit(m, ps):
    """Lignes du tableau de débit : une par repère, quantité et modules."""
    par = {}
    for p in ps:
        d = par.setdefault(p["rep"], dict(p, n=0, ous=[]))
        d["n"] += 1
        if p["ou"] not in d["ous"]:
            d["ous"].append(p["ou"])
    return sorted(par.values(), key=lambda d: list(m.groupes).index(d["grp"]))   # dans un groupe, l'ordre des planches


def _rang(rep):
    """A2 avant A10 ; un repère choisi par la fiche se range par son texte."""
    return (rep[0], int(rep[1:])) if rep[0].isalpha() and rep[1:].isdigit() else (rep, 0)


def trop_grande(p, F):
    """La pièce ne tient pas dans le panneau acheté (longueur, largeur dans le sens du fil, ou épaisseur)."""
    if F.get("m2"):                                       # découpé sur mesure par le magasin
        return p["ep"] != F["ep"]
    return p["L"] > F["L"] or p["l"] > F["l"] or p["ep"] != F["ep"]


def calepiner(lst, F, trait):
    """Découpe en bandes (refente puis tronçonnage) : pièces triées par largeur, posées dans la bande la plus
    étroite qui les reçoit, sinon dans une nouvelle bande, sinon sur un nouveau panneau. Une bande de mélaminé
    touche toujours un bord d'usine (`bandes` = 2 : deux bandes au plus par tablette)."""
    pans = []
    for rep, lg, lr in sorted(lst, key=lambda p: (-p[2], -p[1])):
        ok = [(b["w"], b) for pa in pans for b in pa["bandes"] if b["w"] >= lr and b["x"] + lg <= F["L"] + 1e-6]
        if ok:
            b = min(ok, key=lambda t: t[0])[1]
        else:
            libres = [pa for pa in pans if pa["reste"] >= lr and len(pa["bandes"]) < F.get("bandes", 99)]
            if libres:
                pa = min(libres, key=lambda pa: pa["reste"])
            else:
                pa = dict(bandes=[], reste=F["l"])
                pans.append(pa)
            if F.get("bandes") == 2 and pa["bandes"]:
                y = F["l"] - lr                        # deuxième bande : contre l'autre bord d'usine
            else:
                y = F["l"] - pa["reste"]
            b = dict(w=lr, y=y, x=0, poses=[])
            pa["bandes"].append(b)
            pa["reste"] -= lr + trait
        b["poses"].append((rep, lg, lr, b["x"]))
        b["x"] += lg + trait
    return pans


# ------------------------------------------------------------------ achats
def comptes(m, ps):
    """Ce que la quincaillerie compte : portes, tiroirs, façades, étagères, caissons, jonctions, pieds, m² de bois à huiler."""
    portes = sum(not isinstance(x, Tiroir) for x in m.mobiles)
    caissons = len({p.ou for p in m.planches if p.groupe == "caisson"})
    bois = sum(p["L"] * p["l"] for p in ps if m.panneaux[p["panneau"]].get("bois")) / 1e4   # m², une face
    return dict(portes=portes, tiroirs=len(m.mobiles) - portes, facades=len(m.mobiles), bois_m2=bois,
                etageres=sum(p.piece == "Étagère" for p in m.planches), caissons=caissons, jonctions=caissons - 1,
                pieds=sum(p.piece == "Pied" for p in m.planches))


def quantite(q, c):
    """Quantité d'un poste de quincaillerie : `fixe`, ou `par` × le compte, arrondi au `sachet` supérieur."""
    if "fixe" in q:
        return q["fixe"]
    n = q.get("par", 1) * c[q["compte"]]
    return math.ceil(n / q["sachet"]) if "sachet" in q else n


def chiffrage(m):
    """Lignes d'achat (panneaux calepinés, panneaux au m², quincaillerie), découpes et total TTC. `refusees` : les pièces
    qui ne tiennent dans aucun panneau, donc absentes du total (contrôle bloquant de meuble_controles)."""
    ps = pieces(m)
    par, refusees = defaultdict(list), []
    for p in ps:
        (refusees if trop_grande(p, m.panneaux[p["panneau"]]) else par[p["panneau"]]).append(p)
    lignes, cal = [], {}
    mags = list(m.magasins)
    for cle in sorted(par, key=lambda c: (mags.index(m.panneaux[c]["mag"]), list(m.panneaux).index(c))):
        F, lst = m.panneaux[cle], par[cle]
        if F.get("m2"):
            q, unite, note = math.ceil(sum(p["L"] * p["l"] for p in lst) / 1e3) / 10, "m²", "découpe faite par le magasin"
        else:
            cal[cle] = calepiner([(p["rep"], p["L"], p["l"]) for p in lst], F, m.trait)
            q, unite = len(cal[cle]), "u"
            note = "repères " + ", ".join(sorted({p["rep"] for p in lst}, key=_rang))
        lignes.append(dict(poste=F["nom"], ref=F["ref"], mag=F["mag"], q=q, unite=unite, pu=F["prix"],
                           statut=F["statut"], url=F["url"], note=note, panneau=True))
    if m.chant:
        metres = sum(2 * (p["L"] + p["l"]) for p in ps if p["grp"] in m.chant["groupes"]) / 100
        lignes.append(dict(poste=m.chant["poste"], ref="à choisir", mag=m.chant["mag"],
                           q=math.ceil(metres / m.chant["rouleau"]), unite="u", pu=m.chant["prix"],
                           statut=m.chant["statut"], url=None, note=f"{cote(metres)} m de chants coupés", panneau=True))
    c = comptes(m, ps)
    for qd in m.quincaillerie:
        lignes.append(dict(poste=qd["poste"], ref=qd["ref"], mag=qd["mag"], q=quantite(qd["q"], c), unite="u",
                           pu=qd["prix"], statut=qd["statut"], url=qd["url"], note=qd["note"], panneau=False))
    lignes = [li for li in lignes if li["q"]]               # rien à acheter (l'huile d'un meuble sans bois) : pas de ligne
    for li in lignes:
        li["total"] = round(li["q"] * li["pu"], 2)
    total = round(sum(li["total"] for li in lignes), 2)
    rel = round(sum(li["total"] for li in lignes if li["statut"] == "relevé"), 2)
    return dict(m=m, ps=ps, lignes=lignes, cal=cal, total=total, releve=rel, estime=round(total - rel, 2), c=c,
                refusees=refusees)


def poids(m, choisit=lambda p: True):
    """kg des planches coupées que `choisit` retient (toutes par défaut), sans quincaillerie."""
    return sum(math.prod(p.dims) * PHYSIQUE[m.panneaux[m.cle_panneau(p)]["matiere"]]["rho"]
               for p in m.planches if p.panneau and choisit(p)) / 1000
