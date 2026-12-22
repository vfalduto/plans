"""Les éléments de la cuisine tels qu'on les touche : leur nom, leur mur, et ce qui s'ouvre.

Les volumes viennent de pieces/cuisine/volumes.py (« rôle__nom ») ; ici, on dit à quel élément chacun appartient (les
six volumes d'une chaise sont « Chaise »), et comment tournent ou glissent portes, tiroirs et abattants. Lu par la 3D de
la page (vue3d.py). Repère du modèle : x vers l'est, y vers le sud, z vers le haut, en cm.
"""
import itertools
import math
import re
from dataclasses import dataclass
from functools import cache

from pieces.cuisine import modele as M
from pieces.cuisine.volumes import complements

COURSE_TIROIR = 45           # supposée : la fiche des coulisses choisies décidera
NORD, SUD, OUEST, EST = (0, -1), (0, 1), (-1, 0), (1, 0)   # le dehors de chaque mur

# (motif sur le nom du volume, élément, mur qui le porte) ; le premier qui correspond ; les façades : _facades()
_REGLES = [
    (r"nord", "Mur nord", NORD), (r"nord_alcove", "Mur nord, niche du ballon", NORD),
    (r"est_wc", "Mur est", EST), (r"alcove_wc", "Mur du WC, côté cellier", SUD), (r"ouest_wc", "Mur du WC, côté colonnes", EST),
    (r"ouest_(nord|sud)|allege|linteau_fenetre", "Mur ouest", OUEST), (r"fenetre(_\d)?|appui", "Fenêtre", OUEST),
    (r"sud_ouest|sud_est|linteau_entree|decroche_se", "Mur sud", SUD),
    (r"galandage_\w+|linteau_galandage", "Doublage de la porte d'entrée", SUD), (r"entree_vantail", "Porte d'entrée", SUD),
    (r"tableau_noir", "Tableau noir", SUD), (r"zone_aimantee", "Zone aimantée", SUD),
    (r"pan_banquette", "Papier peint", SUD), (r"bas_de_mur", "Bas de mur en chêne", SUD),
    (r"plinthe_doublage", "Plinthe, mur sud", SUD), (r"plinthe_fenetre", "Plinthe, mur ouest", OUEST),
    (r"cloison_cellier", "Petit mur du cellier", None), (r"linteau_cellier", "Linteau de la porte du cellier", None),
    (r"joue_cellier", "Joue de la poche, côté cellier", None), (r"rail_cellier", "Rail de la porte du cellier", None),
    (r"(cale|chevron|gousset|tasseau)_cellier\w*", "Ossature de la porte du cellier", None),
    (r"plafond", "Plafond", None), (r"wc", "Sol du WC", None), (r"chambre", "Sol, parquet", None),
    (r"cellier_placard", "Sol, ciment", None),
    (r"credence", "Crédence, mur nord", NORD), (r"credence_ouest", "Crédence, mur ouest", OUEST),
    (r"credence_est", "Crédence, petit mur du cellier", None),
    (r"socle_(b\d|fileur_est|fileur_ouest)", "Plinthe des meubles bas", None),
    (r"socle_(c\d|fileur_c2)", "Plinthe des colonnes", None),
    (r"fileur_ouest", "Fileur ouest des meubles bas", None), (r"fileur_est", "Fileur est des meubles bas", None),
    (r"plan_nord", "Plan de travail", None), (r"plan_b6", "Plan de travail, sur B6", None),
    (r"induction", "Plaque à induction", None), (r"evier_\w+|egouttoir", "Évier", None), (r"mitigeur", "Mitigeur", None),
    (r"machine_cafe", "Machine à café", None), (r"hotte_integree", "Hotte, dans H1", None),
    (r"led_h\d", "Éclairage sous les meubles hauts", None),
    (r"etagere_mur_(\d)", "Étagère murale {}", None), (r"joue_h_ouest", "Joue des meubles hauts", None),
    (r"fileur_h_est|fileur_hauts", "Fileurs des meubles hauts", None),
    (r"fileur_c2|fileur_colonnes", "Fileurs des colonnes", None), (r"fileur_c1", "Fileur de l'entrée", None),
    (r"banquette_\w+", "Banquette", None), (r"assise|dossier", "Coussins de la banquette", None),
    (r"etagere_banquette", "Étagère au-dessus de la banquette", SUD), (r"enceinte_audio", "Enceinte", SUD),
    (r"pot_plante|plante", "Plante", SUD), (r"\w+_vera|(pied|embase)_table", "Table", None),
    (r"\w*suspension", "Suspension", None), (r"\w+_chaise_\d(_\d)?", "Chaise", None),
    (r"(crochet|manche|tete)_balai_\d", "Balais", None), (r"etag_entretien_(\d)", "Étagère de l'entretien {}", None),
    (r"seau", "Seau", None), (r"montant_nord_\d", "Rayonnage du cellier, montants", None),
    (r"etag_nord_(\d)", "Rayonnage du cellier, tablette {}", None), (r"coffre_technique", "Coffre des tuyaux", None),
    (r"aspirateur_\w+", "Aspirateur", None), (r"ballon_ecs", "Ballon d'eau chaude", None),
    (r"cellier_(premier|second)", "Porte du cellier", None),
    (r"alim_(niche|evier)_\d", "Arrivée d'eau, évier", None), (r"alim_lv_\d", "Arrivée d'eau, lave-vaisselle", None),
    (r"evac_(evier|niche)_\d", "Évacuation, évier", None), (r"evac_lv_\d", "Évacuation, lave-vaisselle", None),
]


@cache
def _facades() -> dict:
    """Façade -> nom : « B3, tiroir du haut », « H2, porte basse », « C1, lave-vaisselle »."""
    noms, par_bas = {}, {}
    for b in M.MEUBLES:
        if m := re.fullmatch(r"facade_(b\d)_\d", b.nom):
            par_bas.setdefault(m[1], []).append(b)
        elif m := re.fullmatch(r"facade_(h\d)_(bas|haut)", b.nom):
            noms[b.nom] = f"{m[1].upper()}, porte {'basse' if m[2] == 'bas' else 'haute'}"
        elif m := re.fullmatch(r"(tiroir_1|lv|micro_onde|porte_haute|frigo)_(c\d)", b.nom):
            noms[b.nom] = f"{m[2].upper()}, " + {"tiroir_1": "tiroir", "lv": "lave-vaisselle", "micro_onde": "micro-ondes",
                                                "porte_haute": "porte haute", "frigo": "réfrigérateur"}[m[1]]
        elif b.nom.startswith("tiroir_banquette"):
            noms[b.nom] = "Banquette, tiroir"
    for code, bs in par_bas.items():
        tiroirs = [b for b in bs if b.role != "four"]
        rang = [""] if len(tiroirs) == 1 else [" du haut", *[" du milieu"] * (len(tiroirs) - 2), " du bas"]
        noms |= {b.nom: f"{code.upper()}, four" for b in bs if b.role == "four"}
        noms |= {b.nom: f"{code.upper()}, {b.poignee}{r}" for b, r in zip(tiroirs, rang)}
    return noms


def element(objet: str) -> tuple:
    """(nom de l'élément, mur qui le porte ou None) d'un volume « rôle__nom »."""
    nom = re.sub(r"_pied\d+$", "", objet.partition("__")[2])     # attaches d'une poignée : celles de sa façade
    if nom in _facades():
        return _facades()[nom], None
    if m := re.fullmatch(r"caisson_(\w\d)", nom):
        return f"{m[1].upper()}, caisson", None
    for motif, texte, mur in _REGLES:
        if m := re.fullmatch(motif, nom):
            return texte.format(*m.groups()), mur
    return nom.replace("_", " ").capitalize(), None              # un volume neuf reste touchable ; le test le réclame


# ------------------------------------------------------------------ ce qui s'ouvre
@dataclass(frozen=True)
class Mobile:
    """Tourne de `angle` degrés autour de l'axe « z », « x » ou « y » passant par `pivot`, ou glisse de `course` (x, y).
    Sens de l'angle : celui de three.js, qui reçoit (x, z, y). `dans` : porté par un autre mobile, ouvert avec lui, course
    ou pivot donnés fermé."""
    nom: str
    boites: tuple            # ((objet, (x0, x1, y0, y1, z0, z1)), ...), fermé
    axe: str = ""
    pivot: tuple = (0, 0, 0)
    angle: float = 0
    course: tuple = (0, 0)
    dans: "Mobile | None" = None

    def place(self, p, t):
        """Le point p, ouvert à t (0 fermé, 1 ouvert)."""
        if self.axe:
            a = math.radians(self.angle * t)
            c, s = math.cos(a), math.sin(a)
            x, y, z = (v - o for v, o in zip(p, self.pivot))
            x, y, z = {"z": (x * c + y * s, y * c - x * s, z), "x": (x, y * c + z * s, z * c - y * s),
                       "y": (x * c - z * s, y, z * c + x * s)}[self.axe]
            p = tuple(v + o for v, o in zip((x, y, z), self.pivot))
        else:
            p = (p[0] + t * self.course[0], p[1] + t * self.course[1], p[2])
        return self.dans.place(p, t) if self.dans else p

    def solides(self, t):
        """Ses boîtes ouvertes à t : (centre, trois demi-axes)."""
        res = []
        for _, (x0, x1, y0, y1, z0, z1) in self.boites:
            c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
            o = self.place(c, t)
            bouts = (self.place(q, t) for q in ((x1, c[1], c[2]), (c[0], y1, c[2]), (c[0], c[1], z1)))
            res.append((o, tuple(tuple(b - a for a, b in zip(o, q)) for q in bouts)))
        return res


def bornes(b):
    return b.x0, b.x1, b.y0, b.y1, b.z0, b.z1


def solide(b):
    """Une boîte droite (x0, x1, y0, y1, z0, z1), comme un solide de Mobile.solides."""
    x0, x1, y0, y1, z0, z1 = b
    return (((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
            (((x1 - x0) / 2, 0, 0), (0, (y1 - y0) / 2, 0), (0, 0, (z1 - z0) / 2)))


def se_touchent(a, b, jeu=0.3):
    """Deux solides se croisent de plus de `jeu` (axes séparateurs)."""
    d = tuple(q - p for p, q in zip(a[0], b[0]))
    if math.hypot(*d) > sum(math.hypot(*u) for s in (a, b) for u in s[1]):
        return False
    produits = ((u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                for u in a[1] for v in b[1])
    for axe in itertools.chain(a[1], b[1], produits):
        n = math.hypot(*axe)
        if n < 1e-9:
            continue
        point = lambda u: abs(sum(p * q for p, q in zip(u, axe))) / n  # noqa: E731, B023
        if point(d) + jeu > sum(point(u) for s in (a, b) for u in s[1]):
            return False
    return True


def _facade(b, poignees):
    """Le mobile d'une façade : son genre et le côté de sa poignée disent comment elle s'ouvre."""
    objet = f"{b.role}__{b.nom}"
    siennes = [(n, c) for n, c in poignees if re.fullmatch(rf"{b.nom}(_pied\d+)?", n.partition("__")[2])]
    boites = ((objet, bornes(b)), *siennes)
    nom = _facades()[b.nom]
    vers = (-1, 0) if b.role == "facade_col" else (0, -1) if b.nom.startswith("tiroir_banquette") else (0, 1)
    if b.nom.startswith("lv_"):                    # abattant, charnière au nu du caisson (modele.OUVERTURES)
        return Mobile(nom, boites, "y", (b.x1, 0, b.z0), 90)
    if b.poignee == "tiroir":
        _, _, (_, _, y0, y1) = next(o for o in M.OUVERTURES if o[:2] == ("tiroir", "banquette"))
        course = y1 - y0 if b.nom.startswith("tiroir_banquette") else COURSE_TIROIR
        return Mobile(nom, boites, course=(vers[0] * course, vers[1] * course))
    _, (x0, x1, y0, y1, *_) = siennes[0]           # porte : charnière à l'opposé de la poignée, axe au nu de la façade
    if vers == (0, 1):
        ouest = (x0 + x1) / 2 > (b.x0 + b.x1) / 2
        return Mobile(nom, boites, "z", (b.x0 if ouest else b.x1, b.y1, 0), -90 if ouest else 90)
    nord = (y0 + y1) / 2 > (b.y0 + b.y1) / 2
    return Mobile(nom, boites, "z", (b.x0, b.y0 if nord else b.y1, 0), -90 if nord else 90)


@cache
def mobiles() -> tuple:
    poignees = [(n, c) for n, *c in complements() if n.startswith("poignee")]
    res = [_facade(b, poignees) for b in M.MEUBLES
           if b.role in ("facade", "facade_haut", "facade_col") and b.poignee]
    # four : la porte s'abat de la profondeur dessinée sur le plan ; le reste de la façade est le bandeau, fixe
    four = next(b for b in M.MEUBLES if b.role == "four")
    _, _, (_, _, y0, y1) = next(o for o in M.OUVERTURES if o[:2] == ("abattant", "four"))
    x = bornes(four)
    res.append(Mobile(_facades()[four.nom], ((f"four__{four.nom}", (*x[:4], four.z0, four.z0 + y1 - y0)),), "x",
                      (0, four.y1, four.z0), 90))
    vantail = next(b for b in M.ENVELOPPE if b.nom == "entree_vantail")
    res.append(Mobile("Porte d'entrée", (("porte__entree_vantail", bornes(vantail)),),
                      course=(M.ENTREE["ouvert"][0] - M.ENTREE["ferme"][0], 0)))
    # portes coulissantes du cellier : la première est portée par la seconde et fait deux courses. Départ et arrivée sont justes ;
    # en vrai la première roule d'abord seule, puis accroche la seconde (la visionneuse les fait partir ensemble)
    second, premier = (tuple((f"porte__{b.nom}", t) for t in M.tranches(b)) for b in M.ENVELOPPE if b.nom in M.PANNEAUX_PORTE)
    course = (0, -M.PORTE["course"])
    porteuse = Mobile("Porte du cellier", second, course=course)
    return (*res, porteuse, Mobile("Porte du cellier", premier, course=course, dans=porteuse))


def _se_genent(a, b):
    """L'un touche l'autre, ouvert, au cours de sa propre ouverture."""
    for m, n in ((a, b), (b, a)):
        ouvert = n.solides(1)
        for k in range(1, 9):
            if any(se_touchent(s, o) for s in m.solides(k / 8) for o in ouvert):
                return True
    return False


@cache
def conflits() -> tuple:
    """Paires d'indices de mobiles() qui ne s'ouvrent pas ensemble."""
    ms = mobiles()
    return tuple((i, j) for i, j in itertools.combinations(range(len(ms)), 2)
                 if ms[i].nom != ms[j].nom and _se_genent(ms[i], ms[j]))
