"""Contrôles du salon : passages, table fermée et ouverte, portes et tiroirs de l'enfilade, butée du mur nord, baie et rideau,
climatisation, faisceau du projecteur, étagères (renvoi à leur page), cotes supposées.

Mêmes niveaux et même présentation que les contrôles d'un meuble (commun/meuble_controles.py) et des autres pièces. Un problème
trouvé se signale avec toutes ses solutions ; rien n'est corrigé ici. Aucune charge n'est annoncée pour les étagères. Les places
libres sont calculées sur les blocs du plan ; les guides cités sont ceux de marchands de meubles, pas des normes.
"""
import heapq
import itertools
import math
from functools import cache
from types import SimpleNamespace

from commun import meuble_controles
from commun.meuble import Cotes, cote
from commun.meuble_controles import NIVEAUX, Alerte
from commun.meuble_pages import vue_controles
from meubles import enfilade
from pieces.chambre.amenagement.controles import CLIM_COTE, CLIM_HAUT, CLIM_SOL, DAIKIN
from pieces.cuisine.amenagement.elements import bornes, se_touchent, solide
from pieces.entree import piece as entree
from pieces.salon import piece
from pieces.salon.amenagement import document as M
from pieces.salon.amenagement import elements as E
from pieces.salon.amenagement import options, projection

WOODUP = ("Woodup, espace autour d'une table", "https://www.woodup.fr/blog/post/quel-espace-prevoir-autour-d-une-table-a-manger-.html")
PFISTER = ("Pfister, tables de salle à manger", "https://www.pfister.ch/fr/kompetenz/online-ratgeber/esszimmer/esstische")
ETAGERES, ENFILADE = ("page Étagères", "../etageres/"), ("page Enfilade", "../enfilade/")
PASSER, SE_LEVER = 60, 30    # cm : passer derrière une chaise (Woodup, Pfister) ; se lever de table (Pfister)
TABLE_BASSE = 45             # cm entre un canapé et une table basse (Woodup : de 45 à 60)
TETE = 190                   # cm : une lampe plus basse se heurte debout ; choix de ce contrôle, sans source
PAS = 4                      # cm : maille des trajets ; la largeur trouvée est ensuite mesurée entre les deux obstacles
ETATS = tuple(itertools.product(E.TABLES, E.SIEGES))


def _seuil(ok, niveau, titre, detail, *sources):
    return Alerte("ok" if ok else niveau, titre, detail, sources)


def _n(v):
    return cote(round(v, 1))


def _majuscule(t):
    return t[0].upper() + t[1:]


def _minuscule(nom):
    return nom if nom.startswith("DYV") else nom[0].lower() + nom[1:]


def _liste(noms):
    return ", ".join(_minuscule(n) for n in noms)


# ------------------------------------------------------------------ les chaises, tournées
def _chaise(x, y, angle, recul=0.0):
    """Une chaise en deux solides, reculée de `recul` : l'assise et ce qui est dessous, le dossier."""
    c, s, h = math.cos(math.radians(angle)), math.sin(math.radians(angle)), M.CHAISE["l"] / 2
    x, y, ep = x + c * recul, y + s * recul, 4
    solides = []
    for a, demi, z0, z1 in ((0, h, 0, M.CHAISE["assise"]), (h - ep / 2, ep / 2, M.CHAISE["assise"], M.CHAISE["dos"])):
        solides.append(((x + c * a, y + s * a, (z0 + z1) / 2), ((c * demi, s * demi, 0), (-s * h, c * h, 0), (0, 0, (z1 - z0) / 2))))
    return solides


@cache
def _solides(table, siege, deco=False):
    """(élément, rôle, solide, rond) de tout ce qui est dans la pièce dans cet état, chaises tournées comprises ; rond : (x, y, rayon)
    d'un volume rond, None sinon."""
    res = [(E.element(b)[0], b.role, solide(bornes(b)), None) for b in M.ENVELOPPE if b.role != "papier_peint"]
    res += [("Plinthe", "plinthe", solide(b), None) for _, b in E.plinthes()]
    for b in E.presents(table, siege, deco):
        if not E.des_fiches(b) and b.role not in ("chaise", "projection"):
            res.append((E.element(b)[0], b.role, solide(bornes(b)), (b.cx, b.cy, b.r) if isinstance(b, M.Cyl) else None))
    for nom, m in E.meubles():
        res += [(nom, "fiche", solide(E.boite(m, p.bornes)), None) for p in m.planches]
    for i, c in enumerate(M.CHAISES[table]):
        res += [(f"Chaise {i + 1}", "chaise", s, None) for s in _chaise(*c)]
    return tuple(res)


# ------------------------------------------------------------------ rien n'en traverse un autre
def _rectangle(s):
    """Le rectangle au sol d'un solide debout : centre, demi-côtés, angle."""
    (cx, cy, _), (u, v, _) = s
    return cx, cy, math.hypot(*u[:2]), math.hypot(*v[:2]), math.degrees(math.atan2(u[1], u[0]))


def _se_croisent(p, q, jeu):
    """Deux volumes (solide, rond) à la même place, de plus de `jeu`."""
    (a, ra), (b, rb) = p, q
    if not se_touchent(a, b, jeu):
        return False
    if ra and rb:
        return math.dist(ra[:2], rb[:2]) < ra[2] + rb[2] - jeu
    if ra or rb:
        (x, y, r), droit = (ra, b) if ra else (rb, a)
        return _vers(_rectangle(droit), x, y)[0] < r - jeu
    return True


@cache
def chevauchements():
    """{(a, b): états} : deux choses à la même place, de plus de 2 cm. Le tapis est fait pour être sous les meubles."""
    res, murs = {}, {"mur", "linteau", "poutre", "cadre", "baie", "plinthe"}
    for table, siege in ETATS:
        tous = [t for t in _solides(table, siege, True) if t[1] != "tapis"]
        for (a, ra, p, dp), (b, rb, q, dq) in itertools.combinations(tous, 2):
            if a != b and not (ra in murs and rb in murs) and (a, b) not in res and _se_croisent((p, dp), (q, dq), 2):
                res[a, b] = f"{E.TABLES[table]}, {E.SIEGES[siege]}"
    return res


def places():
    res = [Alerte("verifier", f"{a} et {_minuscule(b)} se traversent", f"{_majuscule(etat)}. L'un des deux est à déplacer.")
           for (a, b), etat in chevauchements().items()]
    return res or [Alerte("ok", "Rien n'en traverse un autre", "Murs, meubles et décoration, toutes les paires comparées, table fermée et ouverte, avec les deux sièges.")]


# ------------------------------------------------------------------ passages
def _au_sol(table, siege):
    """(élément, rectangle au sol) de ce qui gêne un passage, sans la décoration : centre, demi-côtés, angle."""
    boites = [(E.element(b)[0], bornes(b)) for b in M.ENVELOPPE if b.role not in ("papier_peint", "linteau")]
    boites += [("Enfilade" if b in M.BLOCS_ENFILADE else E.element(b)[0], bornes(b)) for b in E.presents(table, siege)
               if b not in M.BLOCS_ETAGERES and b.role not in ("chaise", "projection")]
    res = [(n, ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[1] - b[0]) / 2, (b[3] - b[2]) / 2, 0)) for n, b in boites if b[4] < TETE - 50]
    h = M.CHAISE["l"] / 2
    return res + [(f"Chaise {i + 1}", (x, y, h, h, a)) for i, (x, y, a) in enumerate(M.CHAISES[table])]


def _vers(r, x, y):
    """(distance, dx, dy) du point au rectangle."""
    cx, cy, hx, hy, a = r
    u, v = x - cx, y - cy
    if a:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        u, v = u * c + v * s, v * c - u * s
    du, dv = min(max(u, -hx), hx) - u, min(max(v, -hy), hy) - v
    return math.hypot(du, dv), *((du * c - dv * s, du * s + dv * c) if a else (du, dv))


def _ecart(r, q):
    """La place entre deux rectangles qui ne se touchent pas."""
    def coins(t):
        cx, cy, hx, hy, a = t
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return [(cx + i * hx * c - j * hy * s, cy + i * hx * s + j * hy * c) for i in (-1, 1) for j in (-1, 1)]
    return min([_vers(q, *p)[0] for p in coins(r)] + [_vers(r, *p)[0] for p in coins(q)])


def _buts():
    d = M.DESSERTE
    return {"la baie": (piece.L - 30, M.BAIE["milieu"]), "la desserte": ((d["x0"] + d["x1"]) / 2, d["y1"] + 35),
            "le canapé": (M.CANAPE["x0"] + 30, M.CANAPE["p"] + 20)}


def trajets(obstacles):
    """{but: (largeur, a, b)} : depuis le couloir, le trajet le plus large, et les deux obstacles qui le serrent le plus.
    Autour du départ et du but, à moins de 45, la largeur ne compte pas : on y est."""
    depart, largeurs = (0, (M.PASSAGE["y0"] + M.PASSAGE["y1"]) / 2), {}
    pres = lambda c, p: math.dist((c[0] * PAS, c[1] * PAS), p) < 45  # noqa: E731

    def large(c, but):
        if c not in largeurs:
            dedans = 0 < c[0] * PAS < piece.L and 0 < c[1] * PAS < piece.P
            largeurs[c] = 2 * min(_vers(r, c[0] * PAS, c[1] * PAS)[0] for _, r in obstacles) if dedans else 0
        return 999 if largeurs[c] > 0 and (pres(c, depart) or pres(c, but)) else largeurs[c]

    res = {}
    for but, point in _buts().items():
        tas = [(-999, (1, round(depart[1] / PAS)), None)]
        vus = set()
        res[but] = (0, "", "")
        while tas:
            w, c, serre = heapq.heappop(tas)
            if c in vus:
                continue
            vus.add(c)
            if pres(c, point):
                res[but] = _etroit(obstacles, serre, -w)
                break
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                v = c[0] + d[0], c[1] + d[1]
                if v not in vus and (n := large(v, point)) > 0:
                    heapq.heappush(tas, (max(w, -n), v, v if n < -w else serre))
    return res


@cache
def _trajets(table, siege):
    return trajets(_au_sol(table, siege))


def _au_plus_serre(obstacles):
    return min(w for w, *_ in trajets(obstacles).values())


def _etroit(obstacles, cellule, largeur):
    """La largeur exacte au point le plus serré, entre l'obstacle le plus proche et celui d'en face."""
    if cellule is None:
        return largeur, "", ""
    x, y = cellule[0] * PAS, cellule[1] * PAS
    vus = sorted((*_vers(r, x, y), k) for k, (_, r) in enumerate(obstacles))
    d, dx, dy, k = vus[0]
    face = next((q for q in vus[1:] if q[1] * dx + q[2] * dy < 0), vus[1])
    return _ecart(obstacles[k][1], obstacles[face[3]][1]), obstacles[k][0], obstacles[face[3]][0]


def _passage(table, siege):
    serres = _trajets(table, siege)
    w = min(v[0] for v in serres.values())
    detail = " ; ".join(f"vers {but}, {_n(v)}" + (f" entre : {_minuscule(a)} et {_minuscule(b)}" if a else "") for but, (v, a, b) in serres.items())
    solutions = {"f": _solutions_siege, "o": _solutions_table}[table](siege) if w < PASSER else ""
    avec = f", {'siège ' if siege == 'dyv' else ''}{E.SIEGES[siege]}" if table == "f" else ""
    return _seuil(w >= PASSER, "verifier", f"{_majuscule(E.TABLES[table])}{avec} : passage de {_n(w)} au plus serré",
                  f"Trajet le plus large depuis le couloir, chaises en place : {detail}. {PASSER} conseillés pour passer.{solutions}", WOODUP, PFISTER)


def passages():
    """Les trajets depuis le couloir, puis la table basse et l'allée de l'enfilade."""
    res, cn, tb, e = [], M.CANAPE, M.TABLE_BASSE, enfilade.ENFILADE
    res = [_passage("f", s) for s in E.SIEGES] + [_passage("o", min(E.SIEGES, key=lambda s: min(v[0] for v in _trajets("o", s).values())))]
    manque = TABLE_BASSE - tb["ecart"]
    res.append(_seuil(manque <= 0, "conseil", f"Entre le canapé et la table basse : {_n(tb['ecart'])}",
                      f"De {TABLE_BASSE} à 60 conseillés." + ("" if manque <= 0 else
                      f" Solutions : garder {_n(tb['ecart'])}, plus près pour poser un verre ; ou reculer la table basse de {_n(manque)}, il "
                      f"resterait {_n(M.CONSOLE['y0'] - tb['pos']['f'][3] - manque)} devant le meuble bas."), WOODUP))
    allee = cn["x0"] - e["p"]
    res.append(_seuil(allee >= PASSER, "verifier", f"Allée entre l'enfilade et le canapé : {_n(allee)}", f"{PASSER} conseillés pour passer, enfilade fermée.", WOODUP))
    return res


def _solutions_siege(siege):
    """Table fermée, le passage est trop étroit : chaque solution est essayée sur le plan."""
    obstacles = _au_sol("f", siege)
    serre = [n for t in _trajets("f", siege).values() for n in t[1:] if n.startswith("Chaise")]
    textes = ["garder ainsi, et rentrer les chaises sous la table"]
    if siege == "dyv":
        (x0, y0), (xo, yo) = M.DYVLINGE["pos"]["f"], M.DYVLINGE["pos"]["o"]
        recule = [(n, (r[0] + xo - x0, r[1] + yo - y0, *r[2:]) if n == "Siège DYVLINGE" else r) for n, r in obstacles]
        textes.append(f"laisser le siège à sa place de table ouverte, contre le mur nord : {_n(_au_plus_serre(recule))}")
        textes.append(f"prendre la chilienne : {_n(_au_plus_serre(_au_sol('f', 'chil')))}")
    if serre:
        textes.append(f"enlever la {_minuscule(serre[0])} : {_n(_au_plus_serre([o for o in obstacles if o[0] != serre[0]]))}")
    return " Solutions : " + " ; ".join(textes[:-1]) + " ; ou " + textes[-1] + "." if len(textes) > 1 else f" Solution : {textes[0]}."


def _solutions_table(siege):
    """Table ouverte, chaises en place : on ne passe plus derrière. Chaque solution est essayée sur le plan."""
    obstacles, t, h = _au_sol("o", siege), M.TABLE, M.CHAISE["l"] / 2
    sud = [f"Chaise {i + 1}" for i, c in enumerate(M.CHAISES["o"]) if c[1] > t["cy"] + t["r"] / 2]
    sans = _au_plus_serre([o for o in obstacles if o[0] not in sud])
    pousse = M.CONSOLE["y0"] - max(c[1] for c in M.CHAISES["o"]) - h
    decale = [(n, (r[0], r[1] + pousse, *r[2:]) if n.startswith(("Chaise ", "Table ouverte")) else r) for n, r in obstacles]
    return (f" Solutions : garder ainsi, et se lever pour laisser passer ; retirer les {len(sud)} chaises côté meuble bas : {_n(sans)}, pour "
            f"{M.CONFIGS['o']['chaises'] - len(sud)} couverts ; ou pousser la table de {_n(pousse)} contre le meuble bas : {_n(_au_plus_serre(decale))}, mais les "
            "chaises de ce côté ne reculent plus.")


# ------------------------------------------------------------------ autour de la table
@cache
def reculs(table):
    """[(place derrière la chaise, ce qu'elle touche)], une par chaise : elle recule tout droit jusqu'au premier obstacle, les
    autres chaises mises à part."""
    autres = dict.fromkeys((n, s) for t, siege in ETATS if t == table for n, r, s, _ in _solides(table, siege) if r not in ("table", "pied", "lampe", "chaise", "fiche"))
    res = []
    for c in M.CHAISES[table]:
        for recul in range(1, 101):
            touche = next((n for n, s in autres if any(se_touchent(x, s, 0) for x in _chaise(*c, recul))), None)
            if touche:
                break
        res.append((recul - 1 if touche else 100, touche or ""))
    return res


def table():
    res = []
    for config, texte in E.TABLES.items():
        rs = reculs(config)
        serrees = [f"chaise {i + 1}, {r} avant : {_minuscule(n)}" for i, (r, n) in enumerate(rs) if r < SE_LEVER]
        detail = f"{SE_LEVER} conseillés derrière la chaise pour se lever."
        if serrees:
            detail += (" En dessous : " + " ; ".join(serrees) + ". Solutions : garder ainsi, la chaise se tire de biais ; déplacer la table ; ou "
                       "enlever ces chaises.")
        res.append(_seuil(not serrees, "conseil", f"{_majuscule(texte)} : {min(r for r, _ in rs)} au moins derrière les chaises", detail, PFISTER))
        h = M.CHAISE["l"] / 2
        carres = [_carre((x, y, h, h, a)) for x, y, a in M.CHAISES[config]]
        serres = [f"{i + 1} et {j + 1}" for (i, a), (j, b) in itertools.combinations(enumerate(carres), 2) if se_touchent(a, b, 0)]
        if serres:
            res.append(Alerte("verifier", f"{_majuscule(texte)} : des chaises se touchent", f"Chaises {', '.join(serres)}, aux coins des assises. Solutions : garder "
                              f"ainsi avec des chaises plus étroites que {_n(M.CHAISE['l'])} ; ou s'arrêter à {len(carres) - 2} couverts, ce qui les écarte."))
    s, t = M.SUSPENSION, M.TABLE
    (cx, cy), r = t["ronde"], s["d"] / 2
    dessous = [i + 1 for i, (x, y, a) in enumerate(M.CHAISES["o"]) if _vers((x, y, M.CHAISE["l"] / 2, M.CHAISE["l"] / 2, a), cx, cy)[0] < r]
    if s["z0"] < TETE and dessous:
        res.append(Alerte("verifier", f"Table ouverte : la suspension pend à {_n(s['z0'])} au-dessus d'une chaise",
                          f"Elle reste centrée sur la table fermée. On s'y cogne en se levant, chaise {', '.join(map(str, dessous))}. Solutions : une suspension "
                          "déplaçable ; la relever ces jours-là ; ou un autre point lumineux au-dessus de la table ouverte."))
    return res


def _carre(r):
    """Un rectangle au sol en solide, pour se_touchent."""
    cx, cy, hx, hy, a = r
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (cx, cy, 0), ((c * hx, s * hx, 0), (-s * hy, c * hy, 0), (0, 0, 1))


# ------------------------------------------------------------------ enfilade
def _reste(nom, element_, table_="f"):
    """La place entre une ouverture sortie en entier et un meuble, vue de dessus."""
    mob = next(m for m in E.mobiles() if m.nom == nom)
    siens = [r for n, r in _au_sol(table_, "dyv") if n == element_]
    vus = [_ecart(_rectangle(s), r) for s in mob.solides(1) for r in siens]
    return min(vus)


def ouvertures():
    """Portes et tiroirs de l'enfilade : les contrôles de sa fiche, puis ce qui reste devant, puis la table basse rangée."""
    m = E.meubles()[0][1]
    fiche = [Alerte(a.niveau, "Enfilade" + (", " + a.titre if a.titre[1:2].isdigit() else " : " + _minuscule(a.titre)), a.detail, (*a.sources, ENFILADE)) for a in meuble_controles.ouvertures(m, enfilade.obstacles())
             if not a.titre.startswith("Table ouverte")]
    res = []
    for config, texte in E.TABLES.items():
        touches = {k: v for s in E.SIEGES for k, v in E.touches(config, s).items()}
        if not touches:
            restes = {n: min((_reste(x.nom, n), x.nom) for x in E.mobiles()) for n in ("Canapé", "Table basse")} if config == "f" else {}
            res.append(Alerte("ok", f"{_majuscule(texte)} : les portes et les tiroirs de l'enfilade s'ouvrent en entier",
                              "Essayés un par un. Au plus juste : " + " ; ".join(f"{_n(v)} jusqu'à : {_minuscule(n)}, {x.split(', ')[1]}" for n, (v, x) in restes.items()) + "."
                              if restes else "Essayés un par un."))
            continue
        noms = [n.split(", ")[1] for n in touches]
        quoi = dict.fromkeys(q for v in touches.values() for q in v)
        res.append(Alerte("bloquant" if config == "f" else "verifier", f"{_majuscule(texte)} : {len(noms)} ouvertures de l'enfilade sont bloquées",
                          f"{', '.join(noms)}. Bute sur : {_liste(quoi)}." + (" " + _solutions_table_basse() if config == "o" else " Déplacer l'un ou l'autre.")))
    return res + fiche + [Alerte("verifier", "Butée du mur nord : nature du mur inconnue", "Percer un trou d'essai avant de la visser.", (ENFILADE,))]


def _solutions_table_basse():
    """Les autres façons de ranger la table basse, chacune essayée contre les ouvertures."""
    x0, y0, x1, _ = M.TABLE_BASSE["pos"]["o"]
    debout = solide((x0, x1, y0, y0 + M.TABLE_BASSE["p"], 0, M.TABLE_BASSE["l"]))
    pris = [m.nom.split(", ")[1] for m in E.mobiles() if any(se_touchent(s, debout) for k in range(1, 31) for s in m.solides(k / 30))]
    return ("Solutions : garder ainsi, et sortir la vaisselle avant de ranger la table basse ; la sortir du salon ces jours-là, tout s'ouvre ; ou la dresser au même "
            f"endroit sur son petit côté, haute de {_n(M.TABLE_BASSE['l'])} et à caler, il resterait bloqué : {', '.join(pris) or 'rien'}.")


# ------------------------------------------------------------------ baie, rideau, climatisation
def baie():
    b, r, d = M.BAIE, M.RIDEAU, M.DESSERTE
    x0 = piece.L - 2 - r["p"]
    tire = solide((x0, piece.L - 2, b["y0"] - 8, r["y1"], 0.5, r["rail"] - 1))
    genes = dict.fromkeys(n for t, s in ETATS for n, role, q, _ in _solides(t, s, True) if n not in ("Rideau", "Rail du rideau") and role not in ("plinthe",)
                          and se_touchent(tire, q))
    couvre, desserte = b["y1"] - r["y0"], b["y0"] - d["y1"]
    h = M.CHAISE["l"] / 2
    mur = (piece.L + 1, piece.P / 2, 1, piece.P, 0)
    chaise = min(_ecart((x, y, h, h, a), mur) for x, y, a in M.CHAISES["f"])
    res = [_seuil(desserte >= 0, "bloquant", f"Baie : {_n(desserte)} entre elle et la desserte" if desserte >= 0 else "La desserte passe devant la baie",
                  "Rien n'est posé devant le vitrage."),
           _seuil(not genes, "bloquant", "Rideau : il se tire sans rien toucher" if not genes else "Rideau : il bute en se tirant",
                  (f"Rail de {_n(b['y0'] - 8)} à {_n(r['y1'])} du mur nord. " if not genes else f"Touche : {_liste(genes)}. ") + "Largeur du tissu et rail à choisir."),
           _seuil(couvre <= 0, "conseil", f"Rideau ouvert : il cache {_n(couvre)} de la baie",
                  f"Sur {_n(b['y1'] - b['y0'])}. Solutions : garder ainsi ; ou prolonger le rail de {_n(couvre)} vers le mur sud, où il reste "
                  f"{_n(piece.P - r['y1'])}."),
           _seuil(chaise >= PASSER, "conseil", f"Table fermée : {_n(chaise)} entre la chaise la plus proche et la baie",
                  f"{PASSER} conseillés pour passer. La baie s'ouvre quand même : elle coulisse. Quel vantail glisse n'est pas relevé.", WOODUP)]
    return res


def climatisation():
    c = M.CLIM
    haut, cote_ = M.POUTRE["z0"] - c["z1"], piece.L - c["x1"]
    dessous = [n for n in ("Table fermée", *(f"Chaise {i + 1}" for i in range(len(M.CHAISES["f"])))) for q, r in _au_sol("f", "dyv")
               if q == n and _ecart(r, ((c["x0"] + c["x1"]) / 2, piece.P - 75, (c["x1"] - c["x0"]) / 2, 75, 0)) == 0]
    res = [_seuil(haut >= CLIM_HAUT and cote_ >= CLIM_COTE, "verifier", "Climatisation : dessinée serrée",
                  f"{_n(haut)} sous la poutre et {_n(cote_)} jusqu'au mur est. La notice d'un appareil courant demande {CLIM_HAUT} au-dessus et {CLIM_COTE} de chaque côté. "
                  "Elle est déjà posée : relever sa place et ses dimensions, puis lire sa notice.", DAIKIN),
           _seuil(c["z0"] >= CLIM_SOL, "bloquant", f"Climatisation : bas à {_n(c['z0'])} du sol", f"{CLIM_SOL} au moins.", DAIKIN)]
    if dessous:
        res.append(Alerte("conseil", "Climatisation : elle souffle vers la table fermée",
                          "La table et ses chaises sont devant elle. Solutions : garder ainsi et orienter les volets vers le haut ; poser un déflecteur ; ou déplacer la table."))
    larges = [k for k, *_ in projection.POSITIONS if projection.CENTRE + projection.calcul(k)["largeur"] / 2 > c["x0"]]
    res.append(_seuil(not larges and M.ECRAN["x1"] <= c["x0"], "verifier", "Climatisation : hors de l'image projetée",
                      f"Image du plan : {_n(c['x0'] - M.ECRAN['x1'])} entre les deux."))
    return res


# ------------------------------------------------------------------ projecteur
def _coupe(o, p, b):
    """Le segment o → p traverse la boîte droite b."""
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d, a, z = p[i] - o[i], b[2 * i] + 0.2, b[2 * i + 1] - 0.2
        if abs(d) < 1e-9:
            if not a < o[i] < z:
                return False
            continue
        u, v = sorted(((a - o[i]) / d, (z - o[i]) / d))
        t0, t1 = max(t0, u), min(t1, v)
        if t0 >= t1:
            return False
    return True


@cache
def faisceau(k, largeur=None):
    """{élément: état} de ce que le faisceau traverse, de l'objectif à l'image (de la largeur calculée par l'onglet Projection, ou
    `largeur`) ; état : « », une table, un siège ou « décoration ». Les ronds sont pris pour leur carré ; 25 × 15 rayons."""
    c = projection.calcul(k)
    o, l = c["objectif"], largeur or c["largeur"]
    h = l * 9 / 16
    points = [(projection.CENTRE - l / 2 + l * i / 24, piece.P - 0.5, projection.BAS + h * j / 14) for i in range(25) for j in range(15)]
    res = {}
    for b in M.MEUBLES:
        nom = (f"Tablette {_n(b.z1)}" if b in M.BLOCS_ETAGERES and b.role == "etagere" else "Montants des étagères" if b in M.BLOCS_ETAGERES
               else "Enfilade" if b in M.BLOCS_ENFILADE else "Chaises" if b.role == "chaise" else E.element(b)[0])
        if nom in ("Projecteur", "Écran du plan") or nom in res:
            continue
        if any(_coupe(o, p, bornes(b)) for p in points):
            res[nom] = "décoration" if b.deco else ", ".join(t for t in (E.TABLES.get(b.config), E.SIEGES.get(b.assise)) if t)
    return res


def _dit(vus):
    par = {}
    for quoi, etat in vus.items():
        par.setdefault(etat, []).append("plateau de la table" if quoi in ("Table ouverte", "Table fermée") else quoi)
    return " ; ".join((f"{etat} : " if etat else "") + _liste(noms) for etat, noms in par.items())


@cache
def boitier(k):
    """Ce qui dépasse dans un mur, si l'objectif est au milieu de la face avant : (cm au nord, cm à l'ouest)."""
    c, p = projection.calcul(k), projection.PROJECTEUR
    a = math.radians(c["lacet"])
    coins = [(c["objectif"][0] - math.sin(a) * d + math.cos(a) * w, c["objectif"][1] - math.cos(a) * d - math.sin(a) * w)
             for d in (0, p["h"]) for w in (-p["l"] / 2, p["l"] / 2)]
    return max(0, -min(y for _, y in coins)), max(0, -min(x for x, _ in coins))


def projecteur():
    libres, res, petite = [], [], M.ECRAN["l"]
    for k, nom, *_ in projection.POSITIONS:
        vus, l = faisceau(k), projection.calcul(k)["largeur"]
        if not vus:
            libres.append(nom.lower())
            continue
        reste = faisceau(k, petite) if petite < l else vus
        solutions = [f"ôter ou déplacer ce qui coupe ; réduire l'image à celle du plan, {_n(petite)} de large, " +
                     (f"il resterait : {_dit(reste)}" if reste else "tout passe")] if petite < l else ["ôter ou déplacer ce qui coupe"]
        res.append(Alerte("conseil" if set(vus.values()) == {"décoration"} else "verifier", f"Projecteur, {nom.lower()} : le faisceau est coupé",
                          f"Image de {_n(l)}. {_majuscule(_dit(vus))}. Solutions : {solutions[0]} ; ou choisir une autre place."))
    if libres:
        res.append(Alerte("ok", "Projecteur : faisceau libre depuis " + ", ".join(libres), "Meubles, lampes et décoration, table fermée et ouverte. Personne debout n'est compté."))
    trop = [f"{nom.lower()}, {_n(max(boitier(k)))}" for k, nom, *_ in projection.POSITIONS if k != "plafond" and max(boitier(k)) > 1]
    if trop:
        res.append(Alerte("verifier", "Projecteur : le boîtier n'a pas la place derrière l'objectif",
                          f"Si l'objectif est au milieu de la face avant, un boîtier de {_n(projection.PROJECTEUR['h'])} de profondeur entrerait dans le mur : {' ; '.join(trop)}. "
                          "La place de l'objectif sur le boîtier n'est pas trouvée. Solutions : mesurer l'appareil avant d'acheter ; ou avancer le projecteur d'autant.", (("ProjectorCentral, dimensions", projection.PROJECTEUR["source"]),)))
    return res


# ------------------------------------------------------------------ étagères, passage, cotes
def etageres():
    return [Alerte("bloquant", "Étagères : accroche à revoir", "Ne rien percer, fabriquer ni acheter pour elle avant le choix. Les solutions et les contrôles sont sur leur page.",
                   (ETAGERES,))]


def passage():
    p, la = M.PASSAGE, next(q["b"] - q["a"] for q in entree.PORTES if q["nom"] == "salon")
    large = p["y1"] - p["y0"]
    return [_seuil(large == la, "verifier", f"Passage vers le couloir : {_n(large)} ici, {_n(la)} dans la page de l'entrée",
                   "Pas mesuré. À relever sur place, avec ses cadres.")]


def cotes():
    c, p, b, k = Cotes(), M.PASSAGE, M.BAIE, M.CLIM
    c("Salon, d'ouest en est", piece.L, "mesurée")
    c("Salon, du nord au sud", piece.P, "mesurée")
    c("Hauteur sous plafond", piece.H, "mesurée")
    c("Poutre, dessous", M.POUTRE["z0"], "mesurée")
    c("Poutre, saillie", piece.P - M.POUTRE["y0"], "supposée", "La même que le coffre.")
    c("Baie, largeur", b["y1"] - b["y0"], "mesurée", "Déduite des murs relevés.")
    c("Passage, largeur", p["y1"] - p["y0"], "supposée", "Une autre valeur dans la page de l'entrée : à mesurer.", critique=True)
    c("Passage, cadres", p["cadre"], "supposée", "Déduits, supposés égaux.")
    c("Climatisation, bas", k["z0"], "supposée", "À relever.")
    c("Climatisation, largeur", k["x1"] - k["x0"], "supposée", "À relever.")
    c("Climatisation, profondeur", k["p"], "supposée", "À relever.")
    c("Canapé, longueur", M.CANAPE["l"], "fiche", M.CANAPE["nom"], url=M.CANAPE["url"])
    c("Table basse, longueur", M.TABLE_BASSE["l"], "fiche", M.TABLE_BASSE["nom"], url=M.TABLE_BASSE["url"])
    c("Table fermée, diamètre", M.TABLE["d"], "choisie", "Modèle à trouver.")
    c("Table ouverte, longueur", M.TABLE["ouvert"], "choisie", "Modèle à trouver.")
    c("Projecteur, objectif au-dessus de son support", projection.OBJECTIF, "supposée", "Voir l'onglet Projection.")
    return c


def alertes():
    toutes = [*etageres(), *passages(), *table(), *ouvertures(), *places(), *baie(), *climatisation(), *projecteur(), *passage()]
    return sorted(toutes, key=lambda a: list(NIVEAUX).index(a.niveau))


def vue():
    return vue_controles(SimpleNamespace(nom="Salon", cotes=cotes()), alertes(), "les mêmes cotes que le plan, table fermée et ouverte")
