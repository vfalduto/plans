"""Contrôles de la chambre-bureau : ouvertures, chevauchements, passages, porte, armoire à fixer, coffre du lit, fenêtre, lumière et
prises du bureau, ce qui manque aux fiches, cotes supposées.

Mêmes niveaux et même présentation que la chambre et les meubles (commun/meuble_controles.py). Les passages viennent de
degagements.py. Un problème trouvé se signale avec toutes ses solutions ; rien n'est corrigé ici.
"""
import itertools
import math
from functools import cache
from types import SimpleNamespace

from commun.meuble import Cotes
from commun.meuble_controles import NIVEAUX, Alerte
from commun.meuble_pages import vue_controles
from meubles import armoire_bureau as armoire
from meubles import lit_bureau as lit
from pieces.bureau import piece as M
from pieces.bureau.amenagement import degagements as D
from pieces.bureau.amenagement import elements as E
from pieces.bureau.amenagement import p1
from pieces.bureau.amenagement.degagements import n
from pieces.cuisine.amenagement.elements import se_touchent, solide

IKEA = ("IKEA, livret sur la stabilité des meubles",
        "https://www.ikea.com/be/fr/files/pdf/40/df/40df6b04/ikbe26_stability_knowledge-booklet_r1_fr_s.pdf")
BEST = ("Best Mobilier, choisir un lit coffre", "https://bestmobilier.com/blog/lit-coffre-avantages-inconvenients-comment-choisir-s438")
INRS = ("INRS, travail sur écran, ED 6538", "https://inrs.fr/dam/inrs/CataloguePapier/ED/TI-ED-6538.pdf")
OUVRIR_COFFRE = 70           # cm, Best Mobilier : 70 à 80 du côté où un 140 × 190 s'ouvre
ECRAN_FENETRE = 150          # cm, INRS


def _seuil(ok, niveau, titre, detail, *sources):
    return Alerte("ok" if ok else niveau, titre, detail, sources)


def _minuscule(nom):
    return nom[0].lower() + nom[1:]


# ------------------------------------------------------------------ ouvertures et chevauchements
@cache
def butees():
    """{ouverture: ce qu'elle touche en s'ouvrant, seule, tout le reste fermé}."""
    ms, res = E.mobiles(), {}
    fixes = [(nom, solide(b)) for nom, b in E.fixes()]
    for m in ms:
        autres = [f for f in fixes if f[0] != m.nom.split(", ")[0]]              # une porte d'armoire, sur son corps
        autres += [(a.nom, s) for a in ms if a is not m for s in a.solides(0)]
        for s in (s for k in range(1, 31) for s in m.solides(k / 30)):
            for nom, autre in autres:
                if se_touchent(s, autre):
                    res.setdefault(m.nom, {})[nom] = True
    return {k: list(v) for k, v in res.items()}


def ouvertures():
    ms = E.mobiles()
    res = [Alerte("bloquant", f"{nom} : ne s'ouvre pas en entier", "Touche : " + ", ".join(map(_minuscule, quoi)) + ".") for nom, quoi in butees().items()]
    res = res or [Alerte("ok", "Porte, armoire, coffre du lit et fenêtre s'ouvrent sans rien toucher",
                         f"{len(ms)} ouvertures essayées une par une, chaise à sa place, tout le reste fermé. Poignées et objets posés non comptés.")]
    paires = [Alerte("bloquant", f"{ms[i].nom} et {_minuscule(ms[j].nom)} se gênent", "Ouverts ensemble, ils se touchent.") for i, j in E.conflits()]
    return res + (paires or [Alerte("ok", "Tout peut être ouvert en même temps", "Toutes les paires d'ouvertures essayées.")])


def chevauchements():
    """{(a, b): (dx, dy, dz)} : deux choses différentes à la même place."""
    res = {}
    tous = [*E.fixes(), *((m.nom, b) for m in E.mobiles() for _, b in m.boites)]
    for (a, p), (b, q) in itertools.combinations(tous, 2):
        d = [min(p[k + 1], q[k + 1]) - max(p[k], q[k]) for k in (0, 2, 4)]
        if a != b and min(d) > 0.1:
            res.setdefault((a, b), d)
    return res


def places():
    res = [Alerte("bloquant", f"{a} et {_minuscule(b)} se traversent", f"De {' × '.join(n(v) for v in d)} : l'un des deux est à déplacer.")
           for (a, b), d in chevauchements().items()]
    return res or [Alerte("ok", "Rien n'en traverse un autre", "Murs, meubles et chaise, toutes les paires comparées.")]


# ------------------------------------------------------------------ la porte de la pièce
def porte():
    w, w2, tete = D.largeur_porte(), D.largeur_porte_entree(), p1.TETE["y0"]
    reste, reste2 = (tete - M.PORTE["b"] - v for v in (w, w2))
    # d'une paumelle à l'autre, moins les deux vantaux : le pire cas, avec une armoire plus profonde et une porte plus large
    a = p1.ARMOIRE
    y = armoire.P_PAX - armoire.P + a["y1"]
    libres = [math.dist((x, y), (M.L, M.PORTE["b"])) - v - max(w, w2) for x, v in zip((a["x0"], a["x1"]), armoire.PORTES, strict=True)]
    return [
        _seuil(min(libres) > 0, "verifier", f"Portes de l'armoire et porte de la pièce : {n(min(libres))} entre elles, au plus juste",
               f"Compté avec une armoire de {n(armoire.P_PAX)} et une porte de {n(max(w, w2))}, dans toutes leurs positions."),
        _seuil(False, "verifier", f"Porte à fond contre le mur est : {n(reste)} avant la tablette" if reste > 0 else "Porte à fond contre le mur est : la tablette la gêne",
               f"{n(reste2)} avec une porte de {n(w2)}. Rien n'est connu des charnières, de la saillie de la poignée, ni d'un interrupteur sur ce mur : "
               "l'essayer sur place. La case « Porte à fond » de la 3D la montre."),
    ]


# ------------------------------------------------------------------ l'armoire et le lit
def fixation():
    return [Alerte("verifier", f"Armoire : à fixer au mur, {n(armoire.Z1)} de haut pour {n(armoire.P)} de profondeur",
                   "Haute et peu profonde, elle peut basculer quand on ouvre ses portes. Le mur nord est celui de la cuisine, de nature inconnue : "
                   "chercher tuyaux et câbles, puis percer un trou d'essai avant de choisir la fixation. Une plinthe au mur l'écarterait : à relever.", (IKEA,)),
            _seuil(D.H_ARMOIRE_LIBRE >= 0 and math.hypot(armoire.Z1, armoire.P_PAX) <= M.H, "verifier", "Armoire : montée au sol, elle se redresse",
                   f"Sa diagonale fait {n(math.hypot(armoire.Z1, armoire.P_PAX))} pour {n(M.H)} sous plafond, supposés.")]


def coffre():
    place = [D.MESURES["porte_fond"] - c for c in (0, *lit.CADRE)]
    pied = p1.LIT["x0"]
    m = next(m for m in E.mobiles() if m.nom == E.COFFRE)
    haut = max(o[2] + sum(abs(a[2]) for a in axes) for o, axes in m.solides(1))
    return [
        _seuil(min(place) >= OUVRIR_COFFRE, "verifier", f"Coffre du lit : {n(min(place))} à {n(max(place))} devant le grand côté, porte de la pièce ouverte",
               f"{OUVRIR_COFFRE} à 80 conseillés du côté qui s'ouvre. Le plus petit chiffre compte un cadre de {n(max(lit.CADRE))}, supposé.", BEST),
        Alerte("verifier", "Coffre du lit : choisir un modèle qui s'ouvre par le grand côté",
               f"Par les pieds, il ne reste que {n(pied)} jusqu'à l'aplomb du mur de la fenêtre, plus le décroché. Certains lits coffres ne s'ouvrent que "
               f"par là. Levé de {n(lit.ANGLE)}°, supposé, le matelas monte à {n(haut)} pour {n(M.H)} sous plafond. Solutions : ouverture latérale, du côté libre ; "
               "sommier en deux parties ; tiroirs du côté libre.", (BEST,)),
    ]


# ------------------------------------------------------------------ la fenêtre et le bureau
def fenetre():
    fe, b = M.FENETRE, p1.BUREAU
    libre, devant = fe["allege"] - b["z1"], b["y1"] - fe["y0"]
    battant = (fe["y1"] - fe["y0"]) / 2
    res = [_seuil(libre >= 0, "bloquant", f"Bureau sous la fenêtre : {n(libre)} de libre" if libre >= 0 else "Le bureau monte devant la fenêtre",
                  f"Plateau à {n(b['z1'])}, bas de la fenêtre à {n(fe['allege'])}, les deux supposés.")]
    if devant > 0:
        res.append(Alerte("verifier", f"Fenêtre : un battant passe au-dessus du bureau, sur {n(battant)}",
                          f"Si elle s'ouvre vers l'intérieur. Rien de plus haut que {n(libre)} sur le plateau à cet endroit : un écran ou une lampe "
                          f"l'arrête. Le bureau couvre {n(devant)} de ses {n(fe['y1'] - fe['y0'])}. Solutions : poser l'écran au-delà de {n(battant)} du mur de la "
                          "fenêtre ; n'ouvrir que l'autre battant. Si elle coulisse, rien à faire. Type à relever."))
    return res


def lumiere():
    b = p1.BUREAU
    milieu, bout = (b["x0"] + b["x1"]) / 2, b["x1"]
    return [
        Alerte("ok", "Lumière du bureau : la fenêtre est sur le côté", "Face au mur nord, on a la fenêtre à gauche : l'écran est perpendiculaire à elle, comme "
               "conseillé. Pour un droitier, la main ne fait pas d'ombre.", (INRS,)),
        _seuil(milieu >= ECRAN_FENETRE, "verifier", f"Écran à {n(milieu)} de la fenêtre, au milieu du bureau",
               f"Plus de {ECRAN_FENETRE} conseillés contre les reflets ; le bureau s'arrête à {n(bout)}. Solutions : un store ou un rideau qui se règle ; "
               "l'écran vers l'armoire ; l'accepter si rien ne gêne.", INRS),
        Alerte("verifier", "Le soir : une lampe de bureau, à prévoir", "Le plafonnier n'est pas relevé. S'il est au milieu de la pièce, il est dans le dos et "
               "fait de l'ombre sur le plateau. Lampe à gauche, hors du passage du battant."),
    ]


def prises():
    a = p1.ARMOIRE
    return [
        Alerte("verifier", "Prises du bureau : aucune n'est relevée", "Il en faut pour l'écran, l'ordinateur et la lampe, et l'arrivée internet. Regarder le mur "
               "nord et le mur de la fenêtre, derrière le bureau. Solutions s'il en manque : une goulotte le long du mur, sans traverser le passage ; "
               "une prise ajoutée par un électricien ; une multiprise fixée sous le plateau."),
        Alerte("verifier", "Prises et interrupteur cachés : à regarder avant d'acheter l'armoire",
               f"Elle couvre {n(a['x1'] - a['x0'])} du mur nord et {n(a['y1'])} du mur est, jusqu'à {n(M.PORTE['a'] - a['y1'])} de la porte. Un interrupteur de ce côté "
               f"doit tomber dans ces {n(M.PORTE['a'] - a['y1'])}. La tablette du lit demande aussi une prise."),
    ]


def manques():
    return [Alerte("verifier", f"{m.nom} : ce qui manque dans la fiche", f"{t[0].upper()}{t[1:]}.") for m in E.meubles() for t in [" ; ".join(m.manque)]]


# ------------------------------------------------------------------ cotes
def cotes():
    c, fe = Cotes(), M.FENETRE
    c("Porte de la pièce, largeur", D.largeur_porte(), "supposée", f"{n(D.largeur_porte_entree())} dans la page de l'entrée : à mesurer.", critique=True)
    c("Porte de la pièce, hauteur", M.H_PORTE, "supposée", "À mesurer.")
    c("Hauteur sous plafond", M.H, "supposée", "À mesurer avant d'acheter l'armoire.", critique=True)
    c("Fenêtre, bas", fe["allege"], "supposée", "Comme dans la chambre : à mesurer.", critique=True)
    c("Fenêtre, haut", fe["linteau"], "supposée", "Comme dans la chambre : à mesurer.")
    c("Chaise reculée, largeur", p1.LARGEUR_CHAISE, "supposée", "Cote type : elle décide du passage à côté.")
    for m in E.meubles():
        c.extend(m.fiche.cotes)
    return c


def alertes():
    supposees = [Alerte("verifier", f"{c.nom} : {n(c.valeur)}, supposé", f"{c.detail[0].upper()}{c.detail[1:].rstrip('.')}.") for c in cotes()
                 if c.critique and c.origine == "supposée" and not c.nom.startswith("Porte")]
    toutes = (ouvertures() + places() + D.alertes() + porte() + coffre() + fixation() + fenetre() + lumiere() + prises() + manques() + supposees)
    return sorted(toutes, key=lambda a: list(NIVEAUX).index(a.niveau))


def vue():
    return vue_controles(SimpleNamespace(nom="Chambre-bureau", cotes=cotes()), alertes(), "le même modèle que les plans")
