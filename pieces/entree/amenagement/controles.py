"""Contrôles de l'entrée, une version à la fois : porte d'entrée, ouvertures, chevauchements, passages, prise fibre et
interphone, basculement, meuble haut, cotes supposées.

Mêmes niveaux et même présentation que les contrôles d'un meuble (commun/meuble_controles.py) et de la cuisine. Un problème
trouvé se signale ; rien n'est corrigé ici. Une charge ou un poids dit d'où il vient ; un mur inconnu se dit inconnu, sans
cheville conseillée.
"""
import importlib
import itertools
import math
from dataclasses import replace
from functools import cache
from types import SimpleNamespace

from commun.meuble import PHYSIQUE, Cotes, Tiroir, cote
from commun.meuble_controles import NIVEAUX, Alerte, controler
from commun.meuble_pages import vue_controles
from meubles import meuble_haut_entree, penderie_pax
from pieces.cuisine.amenagement.elements import bornes, se_touchent, solide
from pieces.entree import piece
from pieces.entree.amenagement import elements as E

NKBA = ("NKBA (États-Unis), règle 7 : passage de 91", "https://kb.nkba.org/uploads/2022/05/Kitchen-Planning-Guidelines.pdf")
PAX = ("IKEA, fiche du caisson PAX", penderie_pax.PAX)
ACCURIDE = ("Accuride, tiroirs larges et peu profonds", "https://help.accuride-europe.com/knowledge/"
            "potential-problems-of-using-slides-on-wide-and-deep-drawers-and-ball-migration-and-inching-issues")
CHENE = PHYSIQUE["chene"]["source"]
PASSAGE = 91                 # cm, usage américain pour une cuisine, faute de règle française relue pour un couloir
ARRONDI = 1
# où lire la largeur de la même porte dans l'autre pièce
AILLEURS = {"salon": "salon", "chambre": "chambre", "ouest": "bureau", "cuisine": "cuisine", "sdb": "sdb"}


def _seuil(ok, niveau, titre, detail, *sources):
    return Alerte("ok" if ok else niveau, titre, detail, sources)


def _minuscule(nom):
    return nom if nom[:3] == "PAX" else nom[0].lower() + nom[1:]


def _n(v, d=None):
    return cote(round(v, 1), d)


# ------------------------------------------------------------------ ce qui est dans le couloir
@cache
def _fixes(version):
    """(nom, boîte) de ce qui ne bouge pas : murs, planches des meubles, objets. Les peintures ne comptent pas."""
    res = [("un mur" if b.role == "mur" else "un linteau", bornes(b)) for b in piece.ENVELOPPE if b.role != "porte"]
    res += [(m.fiche.nom, m.boite(p)) for m in E.meubles(version) for p in m.fiche.planches if not p.mobile]
    noms = {"interphone": "Interphone", "miroir": "Miroir", "applique": "Applique", "patere": "Patères", "cadre_mur": "Cadres",
            "plateau": "Étagère flottante"}
    return tuple(res + [(noms[b.role], bornes(b)) for b in E.VERSIONS[version].MEUBLES
                        if b.role in noms and b.nom != "vide_poche"])


@cache
def butees(version):
    """{ouverture: ce qu'elle touche en s'ouvrant, seule, tout le reste fermé}. Les portes des pièces tournent dans leur mur :
    le mur et le linteau ne comptent pas pour elles."""
    ms, res = E.mobiles(version), {}
    fixes = [(n, solide(b)) for n, b in _fixes(version)]
    for m in ms:
        de_piece = m.nom in E.VOISINES.values()
        autres = [(n, s) for n, s in fixes if not (de_piece and n in ("un mur", "un linteau"))
                  and not (not de_piece and m.nom.startswith(n + ","))]          # son caisson : contrôlé avec le meuble
        autres += [(a.nom, s) for a in ms if a is not m for s in a.solides(0)]
        for s in (s for k in range(1, 31) for s in m.solides(k / 30)):
            for nom, autre in autres:
                if se_touchent(s, autre):
                    res.setdefault(m.nom, {})[nom] = True
    return {k: list(v) for k, v in res.items()}


# ------------------------------------------------------------------ portes
def porte_entree(version):
    o = E.ouverture(version)
    voisin = {"principale": "meuble à chaussures", "pax-couloir": "penderie PAX"}[version]
    res = [_seuil(o["max"] >= 90, "bloquant", f"Porte d'entrée : s'ouvre à {_n(o['max'])}°",
                  f"Au-delà, {o['cause']}. Butoir de sol proposé à {o['butoir']}°."),
           _seuil(min(o["jeu_vantail"], o["jeu_meuble"]) >= 5, "verifier",
                  f"Porte d'entrée ouverte à 90° : {_n(o['jeu_vantail'])} jusqu'au meuble",
                  f"{_n(o['jeu_meuble'])} entre sa poignée et : {voisin}. Largeur de la porte, place des charnières et de la "
                  "poignée : à relever sur place.")]
    return res


def ouvertures(version):
    ms, res = E.mobiles(version), []
    for nom, quoi in butees(version).items():
        res.append(Alerte("bloquant", f"{nom} : ne s'ouvre pas en entier", "Touche : " + ", ".join(map(_minuscule, quoi)) + "."))
    if not res:
        res.append(Alerte("ok", "Portes, tiroirs et abattants s'ouvrent sans toucher un mur ni un meuble",
                          f"{len(ms)} ouvertures essayées une par une, tout le reste fermé. Les portes des pièces ne sont regardées que "
                          "côté couloir."))
    paires = [f"{_minuscule(ms[i].nom)} et {_minuscule(ms[j].nom)}" for i, j in E.conflits(version)]
    if paires:
        res.append(Alerte("conseil", "À ouvrir l'un après l'autre", "Se gênent, ouverts ensemble : " + " ; ".join(paires) + "."))
    return res


# ------------------------------------------------------------------ chevauchements
def chevauchements(version):
    """{(a, b): (dx, dy, dz)} : deux choses différentes à la même place."""
    res = {}
    tous = [*_fixes(version), *((m.nom.split(",")[0], b) for m in E.mobiles(version) if m.nom not in E.VOISINES.values()
                               for _, b in m.boites)]
    for (a, p), (b, q) in itertools.combinations(tous, 2):
        d = [min(p[k + 1], q[k + 1]) - max(p[k], q[k]) for k in (0, 2, 4)]
        if a != b and not {a, b} <= {"un mur", "un linteau"} and min(d) > 0.1:
            res.setdefault((a, b), d)
    return res


def _sur_plinthe(version):
    """Les meubles posés là où passe la plinthe des murs."""
    plinthes = [b for *_, b in piece.plinthes_murales()]
    return [m.fiche.nom for m in E.meubles(version)
            if any(min(min(p[k + 1], q[k + 1]) - max(p[k], q[k]) for k in (0, 2, 4)) > 0.1
                   for q in plinthes for p in (m.pose.boite(*b) for p in m.fiche.planches for b in p.boites))]


def places(version):
    res = [Alerte("bloquant", f"{a} et {_minuscule(b)} se traversent",
                  f"De {' × '.join(_n(v) for v in d)} sur le dessin : l'un des deux est à déplacer.")
           for (a, b), d in chevauchements(version).items()]
    res = res or [Alerte("ok", "Aucun meuble ni objet n'en traverse un autre", "Meubles fermés, toutes les paires comparées.")]
    noms = _sur_plinthe(version)
    if noms:
        res.append(Alerte("verifier", "Plinthe des murs derrière les meubles",
                          f"Le dessin colle au mur : {', '.join(map(_minuscule, noms))}. La plinthe dessinée fait {_n(piece.PLINTHE_MUR['ep'])} "
                          "d'épaisseur : il faut l'arrêter au bord du meuble, ou l'entailler derrière lui."))
    return res


# ------------------------------------------------------------------ passages
def passages(version):
    cotes_plan = [(math.dist(p["a"], p["b"]), p) for p in E.VERSIONS[version].PASSAGES]
    etroits = [d for d, _ in cotes_plan if d < PASSAGE - ARRONDI]
    liste = " ; ".join(_n(d) for d, _ in sorted(cotes_plan, key=lambda t: t[0]))
    res = [_seuil(not etroits, "conseil", f"Passage le plus étroit : {_n(min(d for d, _ in cotes_plan))}",
                  f"Mesurés sur le plan : {liste}. {PASSAGE} conseillés par un guide de cuisine américain ; pas de règle française "
                  "relue pour un couloir d'appartement. Les poignées des meubles prennent encore 1,5.", NKBA)]
    libre = piece.H - penderie_pax.CALE
    res.append(_seuil(libre >= 237, "bloquant", f"Penderie PAX : {_n(libre)} de haut au-dessus de sa cale",
                      "IKEA demande 237 au moins pour monter le caisson debout. Hauteur du plafond supposée.", PAX))
    return res


# ------------------------------------------------------------------ prise fibre, interphone, tableau
def _dedans(boite, x, y, z):
    return all(a <= v[0] + 1e-6 and v[1] - 1e-6 <= b for (a, b), v in zip(((boite[0], boite[1]), (boite[2], boite[3]), (boite[4], boite[5])), (x, y, z)))


def acces(version):
    f, res = piece.PRISE_FIBRE, []
    x, y, z = (f["x"] - 1, f["x"]), (f["y0"], f["y1"]), (f["z0"], f["z1"])
    for m in E.meubles(version):
        bs = [m.boite(p) for p in m.fiche.planches if not p.mobile]
        emprise = tuple(g(b[i] for b in bs) for i, g in enumerate((min, max) * 3))
        if not _dedans(emprise, x, y, z):
            continue
        devant = [p.nom for p in m.fiche.planches if not p.mobile and "Plinthe" not in p.piece
                  and min(m.boite(p)[3], y[1]) - max(m.boite(p)[2], y[0]) > 1 and min(m.boite(p)[5], z[1]) - max(m.boite(p)[4], z[0]) > 1]
        res.append(Alerte("verifier", f"Prise fibre : cachée par : {_minuscule(m.fiche.nom)}",
                          (f"Ces panneaux la couvrent : {', '.join(devant)}. Ils doivent se démonter à la main ou être découpés." if devant else
                           "Une fois la porte ouverte, rien ne la couvre.")
                          + " Place à relever, puis câble et box à prévoir avant de fixer le meuble."))
    if not res:
        res.append(Alerte("ok", "Prise fibre accessible", "Aucun meuble devant."))
    i = next(b for b in E.VERSIONS[version].MEUBLES if b.role == "interphone")
    # devant l'interphone : 60 de libre, jusqu'à 2 m du sol
    zone = (i.x1, i.x1 + 60, i.y0, i.y1, 5, 200)
    genent = [n for n, b in _fixes(version) if n != "Interphone" and min(min(zone[k + 1], b[k + 1]) - max(zone[k], b[k]) for k in (0, 2, 4)) > 0.1]
    entree = next(m for m in E.mobiles(version) if m.nom == "Porte d'entrée")
    touche = any(se_touchent(s, solide(bornes(i))) for k in range(31) for s in entree.solides(k / 30))
    res.append(_seuil(not genent and not touche, "bloquant", "Interphone accessible" if not genent and not touche else "Interphone gêné",
                      f"Milieu à {_n((i.z0 + i.z1) / 2)} du sol, 60 libres devant, hors du passage de la porte. Place et taille à relever."
                      if not genent and not touche else "Devant lui : " + ", ".join(genent or ["la porte d'entrée"]) + "."))
    t = E.VERSIONS[version].TABLEAU
    dessous = [m.fiche.nom for m in E.meubles(version) if m.pose.long == "x" and m.pose.mur == 0
               and min(m.pose.debut + max(p.bornes[1][1] for p in m.fiche.planches), t["x1"]) > max(m.pose.debut, t["x0"])]
    if dessous:
        res.append(Alerte("verifier", f"Tableau électrique : {_minuscule(dessous[0])} dessous",
                          f"Rien n'est devant le tableau ({_n(t['z0'])} à {_n(t['z1'])} du sol, à relever). Le meuble dessous doit rester mobile, "
                          "sans fixation au mur. Un électricien confirme que cette place peut être occupée : la norme elle-même n'a pas été lue."))
    return res


# ------------------------------------------------------------------ poids et basculement
def masse(planches):
    """(kg, x du centre) des planches, à la densité de leur bois (commun/meuble.py)."""
    def kg(p):
        return math.prod(p.dims) * PHYSIQUE["chene" if p.matiere.startswith("chene") else "melamine"]["rho"] / 1000
    total = sum(map(kg, planches))
    return total, sum(kg(p) * sum(p.bornes[0]) / 2 for p in planches) / total


def _pousse(m):
    """(kg à vide, kg qu'il faut tirer au bord haut pour qu'il parte en avant, tout ouvert). Il tourne sur le devant de son
    pied ; portes et tiroirs ouverts comptent à leur place ouverte, vides."""
    ps = m.fiche.planches
    corps = [p for p in ps if not p.mobile]
    kg, x = masse(corps)
    moment = kg * x
    pied = max(p.bornes[0][1] for p in corps if p.bornes[2][0] < 0.1)
    for mob in m.fiche.mobiles:
        siennes = [p for p in ps if p.mobile == mob.nom]
        k, xf = masse(siennes)
        if isinstance(mob, Tiroir):
            xo = xf + mob.course
        else:
            (xa, xb), (ya, yb), _ = mob.deplacer(siennes[0].bornes)
            xo = (xa + xb) / 2
        kg, moment = kg + k, moment + k * xo
    haut = max(p.bornes[2][1] for p in ps)
    return kg, (kg * pied - moment) / haut


def basculement(version):
    res = []
    for m in E.meubles(version):
        if min(p.bornes[2][0] for p in m.fiche.planches) > 0.1:
            continue                                           # suspendu : meuble_haut()
        nom, modifie = m.fiche.nom, m.fiche.nature == "modifié"
        kg, force = _pousse(m)
        if modifie:
            res.append(Alerte("verifier", f"{nom} : à fixer au mur, sans exception",
                              "Haute et peu profonde. IKEA la vend avec deux fixations murales. Mur de nature inconnue : percer un "
                              "trou d'essai avant de choisir.", (PAX,)))
            continue
        ouvre = " tout ouvert," if m.fiche.mobiles else ""
        detail = (f"Environ {kg:.0f} kg à vide, calculé d'après les épaisseurs de la fiche et la densité du chêne. "
                  f"Vide,{ouvre} " + (f"il part en avant si on tire de {force:.0f} kg en haut." if force > 0 else "il part en avant tout seul."))
        haut = max(p.bornes[2][1] for p in m.fiche.planches)
        if haut < 60:
            res.append(_seuil(force > 5, "verifier", f"{nom} : bas, il reste debout", detail, CHENE))
        else:
            res.append(Alerte("bloquant" if force <= 0 else "verifier", f"{nom} : à fixer au mur contre le basculement",
                              detail + " Un enfant qui grimpe ou un tiroir plein suffit. Mur de nature inconnue : percer un trou d'essai avant "
                              "de choisir la fixation.", (CHENE,)))
    return res


def meuble_haut(version):
    m = next(m for m in E.meubles(version) if m.fiche.nom == "Meuble haut")
    # le fileur est dessiné plein ; ce sera une planche, à l'avant
    ps = [replace(p, x=(p.x[1] - meuble_haut_entree.EP, p.x[1])) if p.piece == "Fileur" else p for p in m.fiche.planches]
    kg, x = masse(ps)
    bout, _ = masse([p for p in ps if p.piece == "Bout arrondi"])
    z0, z1 = min(p.bornes[2][0] for p in ps), max(p.bornes[2][1] for p in ps if p.piece == "Côté")
    arrache = kg * x / (z1 - z0)
    return [Alerte("verifier", f"Meuble haut : environ {kg:.0f} kg à vide, accroche à concevoir",
                   f"Dont {bout:.0f} kg pour le bout arrondi s'il est plein ; fileur compté en planche de {_n(meuble_haut_entree.EP)}. Épaisseurs supposées, densité du chêne. Vide, il tire déjà le haut du "
                   f"mur de {arrache:.0f} kg vers l'avant, en plus de son poids ; chaque kilo rangé s'ajoute. Aucune charge n'est annoncée : "
                   "la fixation se choisit après un trou d'essai (principe dans l'onglet Explication).", (CHENE,)),
            Alerte("verifier", "Meuble haut : mur de nature inconnue",
                   "Plaque de plâtre, carreau de plâtre ou brique : la fixation n'est pas la même. Percer un trou d'essai à l'endroit du rail, "
                   "regarder la poussière et l'épaisseur, puis choisir. Aucune cheville n'est proposée avant."),
            _seuil(z0 >= 190, "conseil", f"Meuble haut : bas des portes à {_n(z0)}",
                   "Ouverte, une porte dont le bas est sous 190 se prend dans la tête : à refermer après usage.")]


def tiroirs(version):
    res = []
    for m in E.meubles(version):
        for x in m.fiche.mobiles:
            if isinstance(x, Tiroir):
                f = next(p for p in m.fiche.planches if p.mobile == x.nom)
                large, course = f.bornes[1][1] - f.bornes[1][0], abs(x.course)
                res.append(_seuil(large <= course, "verifier", f"{m.fiche.nom} : tiroir de {_n(large)} de large pour {_n(course)} de course",
                                  "Un tiroir plus large que profond se met de travers. Le fabricant conseille des coulisses au moins aussi longues que "
                                  "le tiroir est large. Course supposée : coulisses pas choisies.", ACCURIDE))
    return res


# ------------------------------------------------------------------ cotes
def largeur_ailleurs(nom):
    """La largeur de la même porte dans le modèle de l'autre pièce ; None si elle n'y est pas."""
    if nom not in AILLEURS:
        return None
    voisine = importlib.import_module(f"pieces.{AILLEURS[nom]}.piece")
    if nom == "sdb":
        return voisine.PORTE["l"]
    p = next(p for p in voisine.PORTES if p["piece"] in ("Entrée", "Couloir"))
    return round(p["b"] - p["a"], 1)


def cotes(version):
    c = Cotes()
    for p in piece.PORTES:
        ici, la = p["b"] - p["a"], largeur_ailleurs(p["nom"])
        ecart = la is not None and la != ici
        if p["nom"] == "entree" or ecart:
            c({"salon": "Passage du salon", "ouest": "Porte de la pièce ouest"}.get(p["nom"]) or E.VOISINES[p["nom"]] + ", largeur", ici, "supposée",
              f"{_n(la)} dans le document de l'autre pièce : à mesurer." if ecart else "À mesurer, elle décide du jeu avec le meuble.", critique=True)
    c("Hauteur sous plafond", piece.H, "supposée", "Reprise de la salle de bain. À mesurer en plusieurs points avant de couper fileur et bandeau.",
      critique=True)
    c("Prise fibre, hauteur", piece.PRISE_FIBRE["axe"], "mesurée", "Indiquée par le propriétaire ; sa place le long du mur reste à relever.")
    i = E.VERSIONS[version].INTERPHONE
    c("Interphone, bas", i["z0"], "supposée", "Place et taille à relever.")
    t = E.VERSIONS[version].TABLEAU
    c("Tableau électrique, bas", t["z0"], "supposée", "Place et taille à relever.")
    return c


def _des_meubles(version):
    """Ce que disent les contrôles de chaque fiche, hors ce qui est déjà regardé dans la pièce."""
    res = []
    for m in E.meubles(version):
        for a in controler(m.fiche):
            if a.niveau != "ok" and a.titre != "Ouvrir l'un après l'autre" and "nature inconnue" not in a.titre and "sous plafond" not in a.titre:
                res.append(Alerte(a.niveau, f"{m.fiche.nom} : {_minuscule(a.titre)}", a.detail, a.sources))
    return res


def alertes(version):
    supposees = [Alerte("verifier", f"{c.nom} : {_n(c.valeur)}, supposé", c.detail) for c in cotes(version) if c.critique]
    toutes = (porte_entree(version) + ouvertures(version) + places(version) + passages(version) + acces(version) + basculement(version)
              + meuble_haut(version) + tiroirs(version) + _des_meubles(version) + supposees)
    return sorted(toutes, key=lambda a: list(NIVEAUX).index(a.niveau))


def vue(version):
    return vue_controles(SimpleNamespace(nom="Entrée", cotes=cotes(version)), alertes(version), "le même modèle que les plans")
