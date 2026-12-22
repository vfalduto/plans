"""Les éléments du salon tels qu'on les touche : murs, meubles, objets, et ce qui s'ouvre. Lu par la 3D de la page (vue3d.py) et
par les contrôles (controles.py).

L'enfilade et les étagères viennent de leurs fiches (meubles/enfilade.py, meubles/etageres.py) ; les autres meubles, des blocs du
plan (document.py). Repère de la pièce : x vers l'est, y vers le sud, z vers le haut, en cm.
"""
import itertools
import re
from functools import cache

from commun.meuble import Porte
from commun.meuble_controles import conflits
from meubles import enfilade, etageres
from pieces.cuisine.amenagement.elements import Mobile, bornes, se_touchent, solide
from pieces.salon import piece
from pieces.salon.amenagement import document as M

NORD, SUD, OUEST, EST = (0, -1), (0, 1), (-1, 0), (1, 0)   # le dehors de chaque mur
TABLES, SIEGES = {"f": "table fermée", "o": "table ouverte"}, {"dyv": "DYVLINGE", "chil": "chilienne"}

# bloc de l'enveloppe : (élément, matière, mur qui le porte)
_ENVELOPPE = {
    "mur_nord": ("Mur nord", "mur", NORD), "mur_nord_decroche": ("Mur nord, décroché", "mur", NORD), "mur_sud": ("Mur sud", "mur", SUD),
    "mur_ouest_n": ("Mur ouest", "mur", OUEST), "mur_ouest_s": ("Mur ouest", "mur", OUEST), "linteau_passage": ("Mur ouest", "mur", OUEST),
    "coffre_so": ("Coffre de l'angle", "mur", SUD), "poutre_sud": ("Poutre", "mur", SUD),
    "cadre_passage_n": ("Cadre du passage", "cadre", OUEST), "cadre_passage_s": ("Cadre du passage", "cadre", OUEST),
    "mur_est_n": ("Mur est", "mur", EST), "mur_est_s": ("Mur est", "mur", EST), "linteau_baie": ("Mur est", "mur", EST),
    "papier_desserte": ("Papier peint", "papier", NORD), "clim": ("Climatisation", "blanc", SUD),
}
# (motif sur le nom du bloc, élément, matière) : le premier qui correspond ; une matière vide est celle du rôle
_MEUBLES = (
    (r"canape_\w+", "Canapé", "canape"),
    (r"desserte_roulette_.+", "Desserte", "noir"), (r"desserte_\w+", "Desserte", "bois"), (r"vinyles_\d+", "Vinyles", "noir"),
    (r"platine", "Platine vinyle", "noir"),
    (r"console_pied_.+", "Meuble bas", "noir"), (r"console_\w+", "Meuble bas", "bois"),
    (r"ecran", "Écran du plan", "image"), (r"projecteur(_tige)?", "Projecteur", "noir"),
    (r"table_(plateau|pied)_f.*", "Table fermée", "table"), (r"table_(plateau|pied)_o.*", "Table ouverte", "table"),
    (r"suspension", "Suspension", "lampe"),
    (r"table_basse_f.*", "Table basse", "bois"), (r"table_basse_o", "Table basse, rangée debout", "bois"),
    (r"dyvlinge_\w_(pied|etoile)", "Siège DYVLINGE", "noir"), (r"dyvlinge_\w+", "Siège DYVLINGE", "siege"),
    (r"chilienne_pliee", "Chilienne pliée", "siege"), (r"chilienne_\w+", "Chilienne", "siege"),
    (r"tapis_salon", "Tapis", "tapis"), (r"lampadaire_abat_jour", "Lampadaire", "lampe"), (r"lampadaire_\w+", "Lampadaire", "noir"),
    (r"lampe_enfilade_abat_jour", "Lampe de l'enfilade", "lampe"), (r"lampe_enfilade_\w+", "Lampe de l'enfilade", "noir"),
    (r"lampe_desserte_abat_jour", "Lampe de la desserte", "lampe"), (r"lampe_desserte_\w+", "Lampe de la desserte", "noir"),
    (r"pot_sud", "Grande plante", "pot"), (r"plante_sud", "Grande plante", "plante"),
    (r"vase_enfilade", "Branches sur l'enfilade", "pot"), (r"branches_enfilade", "Branches sur l'enfilade", "plante"),
    (r"cadre_[01]", "Cadres du canapé", "noir"), (r"cadre_2", "Cadre de la desserte", "noir"),
    (r"livres_\d+_\d+", "Livres des étagères", "livre"), (r"plante_\w+", "Objets des étagères", "plante"),
    (r"(objet|pot)_\w+|vase_haut", "Objets des étagères", "pot"),
    (r"livre_tb_\d|bol_tb", "Objets de la table basse", "pot"), (r"vase_table", "Vase de la table", "pot"),
    (r"rideau_baie", "Rideau", "rideau"), (r"rail_rideau", "Rail du rideau", "noir"),
)
# ce qui est accroché à un mur s'efface avec lui
_MUR = {"cadre_0": NORD, "cadre_1": NORD, "cadre_2": NORD, "rideau_baie": EST, "rail_rideau": EST, "ecran": SUD}


def element(b) -> tuple:
    """(élément, matière, mur ou None) d'un bloc du plan."""
    if b.nom in _ENVELOPPE:
        return _ENVELOPPE[b.nom]
    for motif, nom, matiere in _MEUBLES:
        if re.fullmatch(motif, b.nom):
            return nom, matiere, _MUR.get(b.nom)
    return b.nom.replace("_", " ").capitalize(), "pot", None      # un bloc neuf reste touchable ; le test le réclame


def des_fiches(b) -> bool:
    """Ce bloc est l'emprise simplifiée d'un meuble qui a sa fiche : la fiche le remplace."""
    return b in M.BLOCS_ENFILADE or b in M.BLOCS_ETAGERES


def presents(table="", siege="", deco=False) -> list:
    """Les blocs du plan dans un état de la page, enfilade et étagères comprises."""
    return [b for b in M.MEUBLES if b.config in ("", table) and b.assise in ("", siege) and (deco or not b.deco)]


# ------------------------------------------------------------------ les deux meubles qui ont une fiche
@cache
def meubles() -> tuple:
    """(nom, fiche) de l'enfilade retenue et des étagères dans leur disposition actuelle."""
    return ("Enfilade", enfilade.meuble(enfilade.RETENUE)), ("Étagères", etageres.etat(etageres.CLES[0]).m)


def boite(m, b):
    """Une boîte de la fiche, à sa place dans le salon."""
    (x0, x1), (y0, y1), (z0, z1) = b
    dx, dy = m.position[:2]
    return x0 + dx, x1 + dx, y0 + dy, y1 + dy, z0, z1


@cache
def mobiles() -> tuple:
    """Les portes et les tiroirs des fiches. Une porte s'ouvre ici à 90°, comme dans la 3D du meuble."""
    res = []
    for nom, m in meubles():
        dx, dy = m.position[:2]
        for x in m.mobiles:
            boites = tuple((p.nom, boite(m, p.bornes)) for p in m.planches if p.mobile == x.nom)
            if isinstance(x, Porte):
                res.append(Mobile(f"{nom}, {x.nom}", boites, "z", (x.x + dx, x.y + dy, 0), x.sens * min(x.angle, 90)))
            else:
                res.append(Mobile(f"{nom}, {x.nom}", boites, course=(x.course, 0)))
    return tuple(res)


@cache
def genes() -> tuple:
    """Paires d'indices de mobiles() qui ne s'ouvrent pas ensemble, d'après les fiches."""
    rang = {m.nom: i for i, m in enumerate(mobiles())}
    return tuple((rang[f"{nom}, {a}"], rang[f"{nom}, {b}"]) for nom, m in meubles() for a, b in conflits(m))


@cache
def touches(table, siege) -> dict:
    """{ouverture: ce qu'elle touche dans cet état, dans l'ordre} : chaque ouverture essayée seule, tout le reste fermé.
    La pièce, puis les meubles ; sans la décoration, posée ou déplaçable."""
    autres = [(element(b)[0], solide(bornes(b))) for b in M.ENVELOPPE if b.role != "papier_peint"]
    autres += [(element(b)[0], solide(bornes(b))) for b in presents(table, siege) if not des_fiches(b)]
    autres += [("Étagères", solide(boite(m, p.bornes))) for nom, m in meubles() if nom == "Étagères" for p in m.planches]
    res = {}
    for m in mobiles():
        vus = {nom for k, (nom, s) in itertools.product(range(1, 31), autres) if any(se_touchent(x, s) for x in m.solides(k / 30))}
        if vus:
            res[m.nom] = tuple(dict.fromkeys(nom for nom, _ in autres if nom in vus))
    return res


# ------------------------------------------------------------------ la pièce
def baie() -> list:
    """Les deux vantaux de la baie, chacun sur son rail. Leur épaisseur et le vantail qui glisse sont indicatifs."""
    b, m = M.BAIE, M.BAIE["milieu"]
    return [(piece.L + 3, piece.L + 5, b["y0"], m, 0, b["h"]), (piece.L + 6, piece.L + 8, m, b["y1"], 0, b["h"])]


def plinthes() -> list:
    """(mur, boîte) des plinthes, le long du contour du sol, coupées aux ouvertures et au cadre du passage."""
    e, h, res = M.PLINTHES["ep"], M.PLINTHES["h"], []
    pa, ba = piece.PASSAGE, piece.BAIE
    trous = {OUEST: (pa["y0"] - pa["cadre"], pa["y1"] + pa["cadre"]), EST: (ba["y0"], ba["y1"])}
    for (xa, ya), (xb, yb) in zip(piece.SOL, piece.SOL[1:] + piece.SOL[:1]):
        if ya == yb:                                              # vers l'est : la pièce est au sud du mur
            mur, dedans = (NORD, 1) if xb > xa else (SUD, -1)
            morceaux = [(*sorted((xa, xb)), *sorted((ya, ya + dedans * e)))]
        else:                                                     # vers le sud : la pièce est à l'ouest du mur
            mur, dedans = (EST, -1) if yb > ya else (OUEST, 1)
            a, b = sorted((ya, yb))
            t0, t1 = trous[mur] if xa in (0, piece.L) else (b, b)
            morceaux = [(*sorted((xa, xa + dedans * e)), p, q) for p, q in ((a, min(b, t0)), (max(a, t1), b)) if q > p]
        res += [(mur, (*m, 0, h)) for m in morceaux]
    return res
