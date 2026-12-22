"""Contrôles de la chambre : ouvertures, chevauchements, passages autour du lit, porte, placard, tiroirs, fenêtre, climatisation,
plan du mur est (appuis, flèche, sens du fil), niche, tête de lit, basculement, ce qui manque aux fiches, cotes supposées.

Mêmes niveaux et même présentation que les contrôles d'un meuble (commun/meuble_controles.py), de la cuisine et de l'entrée. Un
problème trouvé se signale avec toutes ses solutions ; rien n'est corrigé ici. Aucune charge admissible n'est annoncée : les
flèches sont calculées à la densité et à la raideur du chêne (commun/meuble.py), et un mur inconnu se dit inconnu.
"""
import itertools
import math
from functools import cache
from types import SimpleNamespace

from commun.meuble import PHYSIQUE, Cotes, cote
from commun.meuble_controles import NIVEAUX, Alerte
from commun.meuble_pages import vue_controles
from meubles import commode_chambre as commode
from meubles import lit_chambre as lit
from meubles import plan_chambre as plan
from meubles import tete_lit_chambre as tete
from pieces.chambre.amenagement import document as M
from pieces.chambre.amenagement import elements as E
from pieces.cuisine.amenagement.elements import se_touchent, solide
from pieces.entree import piece as entree

SAINT_GOBAIN = ("La Maison Saint-Gobain, aménager sa chambre",
                "https://www.lamaisonsaintgobain.fr/chambres/conseils/decoration-de-la-chambre/comment-amenager-sa-chambre")
IKEA = ("IKEA, livret sur la stabilité des meubles",
        "https://www.ikea.com/be/fr/files/pdf/40/df/40df6b04/ikbe26_stability_knowledge-booklet_r1_fr_s.pdf")
DAIKIN = ("Daikin, notice de pose CTXF-F", "https://www.daikin.eu/content/dam/document-library/installation-manuals/ac/split/ctxf-f/"
          "CTXF-F_Installation%20manual_3PFR748643-11M_French.pdf")
BOIS = ("LRDB et France Bois Forêt, fiches C13", "https://franceboisforet.fr/wp-content/uploads/2024/04/Fiches-C13-LRDB_6-pages_2018.pdf")
CHENE = PHYSIQUE["chene"]
AUTOUR_DU_LIT = 60           # cm, Saint-Gobain
CLIM_HAUT, CLIM_COTE, CLIM_SOL = 3, 5, 180     # cm, Daikin : sous le plafond, de chaque côté, au-dessus du sol
RETRAIT = 0.33               # % par point d'humidité, chêne, sens tangentiel (fiche C13) : le plus grand des deux
LITERIE_COURTE = 190


def _seuil(ok, niveau, titre, detail, *sources):
    return Alerte("ok" if ok else niveau, titre, detail, sources)


def _n(v):
    return cote(round(v, 1))


def _minuscule(nom):
    return nom[0].lower() + nom[1:]


# ------------------------------------------------------------------ ouvertures et chevauchements
@cache
def butees():
    """{ouverture: ce qu'elle touche en s'ouvrant, seule, tout le reste fermé}."""
    ms, res = E.mobiles(), {}
    fixes = [(n, solide(b)) for n, b in E.fixes()]
    for m in ms:
        # une fenêtre et un placard coulissent dans leur mur ; un tiroir, dans son meuble
        siens = {"Fenêtre, vantail coulissant": "Fenêtre, vantail fixe"}.get(m.nom, m.nom.split(", tiroir")[0])
        autres = [(n, s) for n, s in fixes if n != siens]
        autres += [(a.nom, s) for a in ms if a is not m and {a.nom, m.nom} != {"Placard, vantail nord", "Placard, vantail sud"}
                   for s in a.solides(0)]
        for s in (s for k in range(1, 31) for s in m.solides(k / 30)):
            for nom, autre in autres:
                if se_touchent(s, autre):
                    res.setdefault(m.nom, {})[nom] = True
    return {k: list(v) for k, v in res.items()}


def ouvertures():
    res = [Alerte("bloquant", f"{nom} : ne s'ouvre pas en entier", "Touche : " + ", ".join(map(_minuscule, quoi)) + ".")
           for nom, quoi in butees().items()]
    return res or [Alerte("ok", "Porte, placard, fenêtre et tiroirs s'ouvrent sans rien toucher",
                          f"{len(E.mobiles())} ouvertures essayées une par une, tout le reste fermé. Poignées non comptées. Le tiroir des "
                          "chevets n'est pas essayé : sa sortie n'est pas connue.")]


def chevauchements():
    """{(a, b): (dx, dy, dz)} : deux choses différentes à la même place."""
    res = {}
    tous = [*E.fixes(), *((m.nom.split(", tiroir")[0], b) for m in E.mobiles() for _, b in m.boites)]
    for (a, p), (b, q) in itertools.combinations(tous, 2):
        d = [min(p[k + 1], q[k + 1]) - max(p[k], q[k]) for k in (0, 2, 4)]
        if a != b and min(d) > 0.1:
            res.setdefault((a, b), d)
    return res


def places():
    res = [Alerte("bloquant", f"{a} et {_minuscule(b)} se traversent", f"De {' × '.join(_n(v) for v in d)} : l'un des deux est à déplacer.")
           for (a, b), d in chevauchements().items()]
    return res or [Alerte("ok", "Rien n'en traverse un autre", "Murs, meubles et objets, toutes les paires comparées.")]


# ------------------------------------------------------------------ autour du lit
def passages():
    pied, est = M.LIT["y0"], M.PLAN["x0"] - M.LIT["x1"]
    ouest, chevet = M.LIT["x0"] - M.PLACARD["x1"], M.CHEVET_OUEST["x0"] - M.PLACARD["x1"]
    court = lit.P - LITERIE_COURTE
    options = (f"Solutions : garder {_n(pied)} ; prendre une literie de {LITERIE_COURTE}, ce qui donne {_n(pied + court)} ; supprimer la tête "
               f"de lit, {_n(pied + tete.EP)} ; faire les deux, {_n(pied + court + tete.EP)}.")
    return [_seuil(pied >= AUTOUR_DU_LIT, "verifier", f"Passage au pied du lit : {_n(pied)}",
                   f"{AUTOUR_DU_LIT} conseillés autour d'un lit. " + (options if pied < AUTOUR_DU_LIT else ""), SAINT_GOBAIN),
            _seuil(min(est, ouest, chevet) >= AUTOUR_DU_LIT, "verifier", f"De chaque côté du lit : {_n(ouest)} à l'ouest, {_n(est)} à l'est",
                   f"{AUTOUR_DU_LIT} conseillés. Devant le chevet ouest, il reste {_n(chevet)} jusqu'au placard.", SAINT_GOBAIN)]


def porte():
    p = M.PORTE
    large, la = p["b"] - p["a"], largeur_entree()
    bout = p["a"] + la
    return [_seuil(large == la and bout <= M.PLACARD["y0"], "verifier", f"Porte de la chambre : {_n(large)} ici, {_n(la)} dans la page de l'entrée",
                   f"Pas mesurée. À {_n(la)}, avec les charnières à la même place, elle irait jusqu'à {_n(bout)} du mur nord ; le placard commence à "
                   f"{_n(M.PLACARD['y0'])}. Les deux pages placent aussi ses charnières de deux côtés différents : à regarder sur place.")]


def largeur_entree():
    p = next(p for p in entree.PORTES if p["nom"] == "chambre")
    return p["b"] - p["a"]


def placard():
    m = next(m for m in E.mobiles() if m.nom == "Placard, vantail nord")
    a, b = M.PLACARD["porte"]
    return [Alerte("conseil", f"Placard : {_n(m.course[1])} d'ouverture à la fois, sur {_n(b - a)}",
                   f"Deux vantaux coulissants : on n'ouvre qu'une moitié. Le lit est à {_n(M.LIT['x0'] - M.PLACARD['x1'])}, le chevet à "
                   f"{_n(M.CHEVET_OUEST['x0'] - M.PLACARD['x1'])}. L'intérieur n'est pas relevé.")]


def tiroirs():
    lit_, chevet = M.TIROIR_OUVERT["x0"] - M.LIT["x1"], M.TIROIR_OUVERT["x0"] - M.CHEVET_EST["x1"]
    if min(lit_, chevet) <= 0:
        return []                                              # dit par ouvertures()
    return [Alerte("verifier", f"Tiroir ouvert : {_n(lit_)} jusqu'au lit, {_n(chevet)} jusqu'au chevet",
                   f"Pour un tiroir qui sort de {_n(commode.COURSE)}, supposé, et sans la poignée, dont la saillie n'est pas connue. Avant "
                   "l'achat, vérifier sortie et poignée ensemble. Pas de source trouvée pour la place à garder devant une commode : à essayer "
                   "avec un carton au sol.")]


# ------------------------------------------------------------------ fenêtre et climatisation
def fenetre():
    fe, haut = M.FENETRE, M.PLAN["z1"]
    reste = fe["allege"] - haut
    return [_seuil(reste >= 0, "bloquant", f"Plan sous la fenêtre : {_n(reste)} de libre" if reste >= 0 else "Le plan monte devant la fenêtre",
                   f"Dessus du plan à {_n(haut)}, bas de la fenêtre à {_n(fe['allege'])}."),
            Alerte("verifier", f"Fenêtre : on l'ouvre par-dessus un plan de {_n(plan.P)}",
                   f"On se tient dans les {_n(M.PLAN['x0'] - M.LIT['x1'])} entre le lit et le plan. La place de la poignée n'est pas relevée : essayer le "
                   f"geste avant de fabriquer. Le bas de la fenêtre n'est qu'à {_n(reste)} au-dessus du plan : un enfant qui monte dessus "
                   "l'atteint.")]


def climatisation():
    c = M.CLIM
    haut, cote_ = M.H - c["z1"], min(M.DECROCHE["x0"] - c["x1"], c["x0"])
    sol = min(M.PLAN["x0"], c["x1"]) - max(M.LIT["x1"], c["x0"])
    return [_seuil(haut >= CLIM_HAUT and cote_ >= CLIM_COTE, "verifier", "Climatisation : dessinée trop serrée",
                   f"Collée au plafond ({_n(haut)}) et au décroché ({_n(cote_)}). La notice d'un appareil courant demande {CLIM_HAUT} au-dessus et {CLIM_COTE} de "
                   "chaque côté. Cotes types : relever l'appareil réel et lire sa notice.", DAIKIN),
            _seuil(c["z0"] >= CLIM_SOL, "bloquant", f"Climatisation : bas à {_n(c['z0'])} du sol", f"{CLIM_SOL} au moins.", DAIKIN),
            Alerte("verifier", f"Climatisation : {_n(sol)} de sol libre dessous, entre son bout ouest et le plan",
                   "Un escabeau doit y tenir pour nettoyer les filtres : à essayer. Le reste de l'appareil est au-dessus du plan.")]


# ------------------------------------------------------------------ plan du mur est
def fleche(portee, kg=0.0):
    """(premier jour, après des années), en mm, au milieu du plan en chêne posé sur deux appuis : son poids seul, ou une charge
    au milieu. E I de la section ; fluage de l'Eurocode 5."""
    lg, raideur = 10 * portee, CHENE["E"] * 10 * plan.P * (10 * plan.EP) ** 3 / 12
    if kg:
        mm = kg * 9.81 * lg ** 3 / (48 * raideur)
    else:
        mm = 5 * (plan.P * plan.EP * CHENE["rho"] / 1000 * 9.81 / 10) * lg ** 4 / (384 * raideur)
    return mm, mm * (1 + CHENE["kdef"])


def plan_est():
    niche = plan.NICHE[1] - plan.NICHE[0]
    if niche <= 0:
        return [Alerte("bloquant", "Les commodes et la joue ne tiennent pas sous le plan",
                       f"{plan.COMMODES} × {_n(commode.L)} + {_n(plan.EP_JOUE)} pour {_n(plan.PLACE)} de place.")]
    (_, court), (_, long_) = fleche(niche), fleche(plan.L)
    dix_c, dix_l = fleche(niche, 10)[0], fleche(plan.L, 10)[0]
    kg = plan.L * plan.P * plan.EP * CHENE["rho"] / 1000
    fil = {p.piece: p.fil for p in plan.fiche().planches}
    jeu = plan.PLACE - plan.L
    part = 10 * niche / court
    return [
        _seuil(jeu > 0, "bloquant" if jeu < 0 else "verifier", f"Plan de {_n(plan.L)} : {_n(jeu)} de jeu pour {_n(plan.PLACE)} de place",
               "Il fait exactement la place du relevé, entre le décroché et le mur : il n'entre pas si un mur n'est pas droit. Solutions : le couper "
               "plus court et cacher le jeu ; l'ajuster au mur sur place ; le faire en deux longueurs, jointes sur une commode."),
        Alerte("ok" if part >= 300 else "verifier" if part >= 150 else "bloquant", f"Flèche du plan au-dessus de la niche : {_n(court)} mm sous son poids",
               f"Portée de {_n(niche)}, entre la joue et la commode nord, après des années. 10 kg posés au milieu ajoutent {_n(dix_c)} mm. Calculé pour "
               "du chêne ; l'essence n'est pas choisie.", (CHENE["source"],)),
        Alerte("verifier", f"Le plan doit porter sur les commodes : sans elles, {_n(long_)} mm de flèche",
               f"Sur ses {_n(plan.L)}, tenu aux deux bouts seulement, il se creuse sous son poids ; 10 kg au milieu ajoutent {_n(dix_l)} mm. En chêne, il pèse "
               f"environ {kg:.0f} kg. Ce que le dessus des commodes peut porter n'est pas connu : lire leur notice avant l'achat.", (CHENE["source"],)),
        Alerte("verifier", "Tasseau du mur : pas de place derrière les commodes",
               "Le texte le prévoit, mais les commodes touchent le mur et le dessous du plan. Solutions : un tasseau dans la niche seulement ; avancer les "
               "commodes de son épaisseur, ce qui réduit le passage ; entailler les commodes ; pas de tasseau, le plan étant vissé aux commodes par "
               "des équerres."),
        _seuil(fil == {"Plan": "y", "Joue": "z"}, "bloquant", "Sens du fil : le long du plan, debout pour la joue",
               "C'est le sens où le bois porte et ne change presque pas de longueur."),
        Alerte("verifier", f"Le plan bouge en largeur : {_n(10 * plan.P * RETRAIT / 100)} mm par point d'humidité du bois",
               f"Chêne massif, au plus, sur {_n(plan.P)}. Le fixer aux commodes et à la joue par des trous oblongs, jamais collé.", (BOIS,)),
        Alerte("verifier", f"Joue de {_n(plan.EP_JOUE)} : rien ne la tient debout",
               f"Elle ne touche le décroché que sur {_n(M.DECROCHE['x1'] - M.DECROCHE['x0'])} de ses {_n(commode.P)}. Son assemblage au plan et son appui au mur restent à "
               "dessiner."),
        Alerte("verifier", "Barres de la niche : tenues d'un côté par une commode achetée",
               "Son flanc n'est pas connu, une vis peut le traverser ou ne pas tenir. Solutions : une deuxième joue, contre la commode, et une niche "
               f"de {_n(niche - plan.EP_JOUE)} ; une fixation traversante, après avoir vérifié le flanc ; des supports sous le plan."),
    ]


# ------------------------------------------------------------------ fixations
def fixations():
    kg = tete.L * tete.H * tete.EP * CHENE["rho"] / 1000
    return [Alerte("verifier", f"Tête de lit : environ {kg:.0f} kg en chêne massif, mur de nature inconnue",
                   "Matière pas choisie ; un panneau plus mince ou creux pèse moins. Percer un trou d'essai avant de choisir la fixation. Aucune "
                   "charge n'est annoncée.", (CHENE["source"],)),
            Alerte("verifier", f"Tête de lit massive : bouge de {_n(10 * tete.H * RETRAIT / 100)} mm par point d'humidité, sur sa hauteur",
                   f"Fil dans la longueur, {_n(tete.H)} en travers. L'accrocher en haut et laisser le bas glisser.", (BOIS,)),
            Alerte("verifier", "Commodes : à fixer au mur contre le basculement",
                   "Ouvrir plusieurs tiroirs à la fois ou poser un objet lourd dessus peut les faire basculer. Le plan ne remplace pas la fixation. Mur de nature "
                   "inconnue : percer un trou d'essai avant de choisir.", (IKEA,)),
            Alerte("verifier", "Patères, appliques et climatisation : même mur inconnu",
                   "Les patères portent des vêtements lourds : trou d'essai à leur place aussi. Plinthes, prises et interrupteurs ne sont pas relevés.")]


def manques():
    res, vus = [], set()
    for m in E.meubles():
        if id(m.manque) not in vus:
            vus.add(id(m.manque))
            nom = {"commode": "Commodes", "chevet": "Chevets"}.get(m.cle.split("_")[0], m.nom)
            texte = " ; ".join(m.manque)
            res.append(Alerte("verifier", f"{nom} : ce qui manque dans la fiche", texte[0].upper() + texte[1:] + "."))
    return res


# ------------------------------------------------------------------ cotes
def cotes():
    c, p, fe = Cotes(), M.PORTE, M.FENETRE
    c("Porte de la chambre, largeur", p["b"] - p["a"], "supposée", f"{_n(largeur_entree())} dans la page de l'entrée : à mesurer.", critique=True)
    c("Hauteur sous plafond", M.H, "supposée", "À mesurer.")
    c("Placard, profondeur", M.PLACARD["x1"], "supposée", "Calculée ; 50,3 au relevé, à mesurer.", critique=True)
    c("Fenêtre, bas", fe["allege"], "supposée", "Comme celle de la cuisine : à mesurer avant de choisir la hauteur des commodes.", critique=True)
    c("Décroché, longueur au mur est", M.DECROCHE["y1"], "supposée", "D'après le relevé.")
    c("Climatisation, largeur", M.CLIM["x1"] - M.CLIM["x0"], "supposée", "Cote type.")
    vus = set()
    for m in E.meubles():
        if id(m.fiche.cotes) not in vus:
            vus.add(id(m.fiche.cotes))
            c.extend(m.fiche.cotes)
    return c


def alertes():
    supposees = [Alerte("verifier", f"{c.nom} : {_n(c.valeur)}, supposé", c.detail) for c in cotes()
                 if c.critique and c.origine == "supposée" and not c.nom.startswith(("Porte", "Commode"))]
    supposees.append(Alerte("verifier", f"Commodes : {_n(commode.L)} × {_n(commode.P)}, h {_n(commode.Z1)}, tiroirs sortis de {_n(commode.COURSE)}, supposé",
                            "Cotes types, modèle pas choisi. Leur hauteur donne celle du plan, leur largeur celle de la niche."))
    toutes = (ouvertures() + places() + passages() + porte() + placard() + tiroirs() + fenetre() + climatisation() + plan_est() + fixations()
              + manques() + supposees)
    return sorted(toutes, key=lambda a: list(NIVEAUX).index(a.niveau))


def vue():
    return vue_controles(SimpleNamespace(nom="Chambre", cotes=cotes()), alertes(), "le même modèle que les plans")
