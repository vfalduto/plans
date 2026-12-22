"""Contrôles de la cuisine : appareils dans leur niche, ouvertures, chevauchements, passages, plan de travail, hauteurs,
électricité, air, cotes supposées.

Mêmes niveaux et même présentation que les contrôles d'un meuble (commun/meuble_controles.py). Un problème trouvé se
signale ; rien n'est corrigé ici. Chaque seuil vient d'une source relue le 22/12/2026. Une notice d'appareil ou la norme
électrique peut bloquer ; un guide de fabricant se vérifie ; un usage étranger (NKBA, États-Unis) reste un conseil.
Une cote ou un appareil inconnu se dit inconnu.
"""
import itertools
import math
from functools import cache
from types import SimpleNamespace

from commun.meuble import Cotes
from commun.meuble_controles import NIVEAUX, Alerte
from commun.meuble_pages import vue_controles
from pieces.cuisine import modele as M
from pieces.cuisine import piece
from pieces.cuisine.amenagement import elements as E
from pieces.cuisine.amenagement import reprise
from pieces.cuisine.dessin import virg
from pieces.cuisine.volumes import complements

BOSCH_FICHE = ("Bosch, fiche du SMV4EVX36F", "https://media3.bosch-home.com/Documents/specsheet/fr-FR/SMV4EVX36F.pdf")
BOSCH_PAGE = ("Bosch, page du SMV4EVX36F", "https://www.bosch-home.fr/fr/product/SMV4EVX36F")
BOSCH_PLAQUE = ("Bosch, installer une plaque", "https://www.bosch-home.fr/nos-services/aide-en-ligne/assistance-plaques-de-cuisson/installation")
BOSCH_HOTTE = ("Bosch, hauteur de la hotte", "https://www.bosch-home.fr/nos-astuces/nos-conseils/hottes/a-quelle-hauteur-installer-sa-hotte")
BOSCH_FROID = ("Bosch, installer un réfrigérateur", "https://www.bosch-home.fr/nos-produits/le-froid/refrigerateurs/installation-faq")
SIEMENS_LV = ("Siemens, place du lave-vaisselle", "https://www.siemens-home.bsh-group.com/be/fr/inspiration/kitchen-planning/amenagement-cuisine/lave-vaisselle")
SIEMENS_PLAQUE = ("Siemens, table de cuisson", "https://www.siemens-home.bsh-group.com/fr/inspiration-siemens/design/votre-projet-cuisine/table-de-cuisson")
IKEA = ("IKEA Belgique, raccordements", "https://www.ikea.com/be/fr/files/pdf/74/aa/74aa641a/nutsvoorziening_be_fr.pdf")
LEGRAND = ("Legrand, résumé de la NF C 15-100", "https://www.legrand.fr/questions-frequentes/quelle-est-la-norme-nf-c-15-100-pour-la-cuisine-en-2026")
XPAIR = ("Xpair, résumé de l'arrêté du 24 mars 1982", "https://conseils.xpair.com/consulter_savoir_faire/ventilation-habitat-qualite-air/arrete-mars-1982-octobre-1983.htm")


def nkba(n):
    return (f"NKBA (États-Unis), règle {n}", "https://kb.nkba.org/uploads/2022/05/Kitchen-Planning-Guidelines.pdf")


ARRONDI = 1                  # cm : tolérance sur les seuils convertis des pouces, jamais sur une notice
# éléments qui se croisent exprès : un appareil dans son meuble, un objet sur son crochet
NORMAUX = [{"Mur nord", "Mur ouest"}, {"Évier", "Plan de travail"}, {"Évier", "B5, caisson"}, {"Hotte, dans H1", "H1, caisson"},
           {"Étagère au-dessus de la banquette", "Papier peint"}, {"Plante", "Papier peint"}, {"Plante", "Mur sud"},
           {"Mur ouest", "Fenêtre"}]


def _bloc(nom):
    return next(b for b in (*M.ENVELOPPE, *M.MEUBLES) if b.nom == nom)


def _role(role):
    return next(b for b in M.MEUBLES if b.role == role)


def _boite(b):
    return (b.cx - b.r, b.cx + b.r, b.cy - b.r, b.cy + b.r, b.z0, b.z1) if isinstance(b, M.Cyl) else E.bornes(b)


def _volumes():
    """(objet, élément, boîte) de tout ce qui est dans la pièce, murs compris."""
    res = [(f"{b.role}__{b.nom}", _boite(b)) for b in (*M.ENVELOPPE, *M.MEUBLES, M.BALLON)]
    res += [(n, tuple(c)) for n, *c in complements() if not n.startswith("ext_")]
    return [(n, E.element(n)[0], b) for n, b in res]


def _seuil(ok, niveau, titre, detail, *sources):
    return Alerte("ok" if ok else niveau, titre, detail, sources)


def _minuscule(nom):
    """« Banquette » → « banquette », mais « B2 », « C1 » restent."""
    return nom if nom[1:2].isdigit() else nom[0].lower() + nom[1:]


def _phrase(morceaux):
    t = " ; ".join(morceaux)
    return t[0].upper() + t[1:] + "."


# ------------------------------------------------------------------ appareils
def appareils():
    lv, c1 = M.LV, _bloc("caisson_c1")
    dedans, haut = round(c1.y1 - c1.y0 - 2 * M.EP_METOD, 2), M.MO_Z0 - M.LV_Z0
    fond, facade = M.X_LV_RES - (M.COL_X + M.FACADE), M.MO_Z0 - M.LV_PORTE_Z0
    (l0, l1), (h0, h1), (p0, p1) = lv["niche_l"], lv["niche_h"], lv["porte"]
    plinthe = M.LV_PORTE_Z0 - M.LV_Z0
    res = [_seuil(l0 <= dedans <= l1, "bloquant", f"Lave-vaisselle dans C1 : {virg(dedans)} de large, il en faut {virg(l0)}",
                  f"C1 fait {virg(c1.y1 - c1.y0)}, panneaux de {virg(M.EP_METOD)} compris. La niche acceptée va jusqu'à {virg(l1)}.",
                  BOSCH_FICHE, BOSCH_PAGE),
           _seuil(h0 <= haut <= h1 and fond >= lv["niche_p"], "bloquant", "Lave-vaisselle : hauteur et profondeur de la niche",
                  f"Hauteur {virg(haut)} pour {virg(h0)} à {virg(h1)} ; profondeur {virg(fond)} jusqu'aux tuyaux pour "
                  f"{virg(lv['niche_p'])}.", BOSCH_FICHE, BOSCH_PAGE),
           _seuil(p0 <= facade <= p1 and lv["plinthe"][0] <= plinthe <= lv["plinthe"][1], "bloquant",
                  "Lave-vaisselle : hauteur de sa façade et de la plinthe",
                  f"Façade {virg(facade)} pour {virg(p0)} à {virg(p1)} ; dessous, {virg(plinthe)} pour {virg(lv['plinthe'][0])} à "
                  f"{virg(lv['plinthe'][1])}.", BOSCH_FICHE)]
    if haut - h0 < 2 * M.EP_METOD:
        res.append(Alerte("verifier", "Lave-vaisselle : le support n'est pas dessiné",
                          f"La niche a {virg(haut - h0)} de plus que le minimum. La tablette qui porte l'appareil et celle du "
                          "micro-ondes ne sont pas comptées : leur épaisseur doit être prise ailleurs que dans la niche. " + reprise.texte(),
                          (BOSCH_FICHE,)))
    res.append(Alerte("verifier", "Lave-vaisselle : le bas de sa porte peut toucher la façade du tiroir",
                      f"Sur le schéma de Bosch, la plinthe est en retrait de 10 ; ici, la façade du tiroir dessous est dans le même "
                      f"plan que la porte. L'appareil n'a pas la porte à glissières. Sa façade doit aussi peser "
                      f"{virg(lv['porte_kg'][0])} à {virg(lv['porte_kg'][1])} kg : son poids n'est pas dans le modèle.",
                      (BOSCH_FICHE, BOSCH_PAGE)))
    res.append(Alerte("verifier", "Four, plaque, hotte, réfrigérateur, micro-ondes : modèles pas choisis",
                      "Leurs places sont celles du dessin. La notice de chaque appareil dira si sa niche, son air et l'ouverture de "
                      "sa porte conviennent."))
    plan, plaque, hotte = _bloc("plan_nord"), _role("plaque"), _role("hotte")
    ecart, epais = hotte.z0 - plaque.z1, plan.z1 - plan.z0
    res.append(_seuil(ecart >= 50, "verifier", f"Plaque → hotte : {virg(ecart)}",
                      "Au moins 50 au-dessus d'une plaque électrique pour un groupe filtrant.", BOSCH_HOTTE))
    res.append(_seuil(epais >= 3.7, "verifier", f"Plan au-dessus du four : {virg(epais)} d'épaisseur",
                      "3,7 conseillés avec un four sous la plaque.", BOSCH_PLAQUE))
    return res


# ------------------------------------------------------------------ ouvertures
@cache
def butees():
    """{ouverture: ce qu'elle touche, seule, tout le reste fermé}."""
    ms = E.mobiles()
    objets = {o for m in ms for o, _ in m.boites}
    fixes = [(e, E.solide(b)) for n, e, b in _volumes() if n not in objets]
    res = {}
    for i, m in enumerate(ms):
        autres = fixes + [(a.nom, s) for a in ms if a.nom != m.nom for s in a.solides(0)]
        for s in (s for k in range(1, 31) for s in m.solides(k / 30)):
            for nom, solide in autres:
                if E.se_touchent(s, solide):
                    res.setdefault(m.nom, {})[nom] = True
    if "Porte d'entrée" in res:                                # porte à galandage : elle entre dans son doublage
        res["Porte d'entrée"].pop("Doublage de la porte d'entrée", None)
    return {k: list(v) for k, v in res.items() if v}


def ouvertures():
    ms = E.mobiles()
    res = []
    for nom, quoi in butees().items():
        if nom == "C1, lave-vaisselle" and quoi == ["C1, tiroir"]:
            continue                                           # dit avec l'appareil : le bas de sa porte
        res.append(Alerte("bloquant", f"{nom} : ne s'ouvre pas en entier", "Touche : " + ", ".join(map(_minuscule, quoi)) + "."))
    if not res:
        res.append(Alerte("ok", "Portes et tiroirs s'ouvrent sans toucher un mur ni un meuble",
                          f"{len({m.nom for m in ms})} ouvertures essayées une par une, chaise à sa place. Tiroirs sortis de "
                          f"{virg(E.COURSE_TIROIR)}, course supposée."))
    paires = {}
    for i, j in E.conflits():
        a, b = ms[i].nom, ms[j].nom
        if b == "Porte du cellier":
            a, b = b, a
        paires.setdefault(a, []).append(b)
    for a, bs in paires.items():
        res.append(Alerte("conseil", f"{a} : à fermer avant d'ouvrir autre chose",
                          "Ouvert en même temps, se gêne avec : " + ", ".join(dict.fromkeys(map(_minuscule, bs))) + "."))
    ferme, ouverte = M.FRIGO_ANGLES["entree_fermee"][0], M.FRIGO_ANGLES["entree_ouverte"][0]
    res.append(_seuil(min(ferme, ouverte) >= 90, "verifier",
                      f"Porte du réfrigérateur : {virg(ferme)}° ou {virg(ouverte)}°",
                      "Porte d'entrée fermée, puis ouverte. Estimation ; la notice du réfrigérateur dira l'angle qu'il faut pour "
                      "sortir ses bacs."))
    return res


# ------------------------------------------------------------------ chevauchements
def chevauchements():
    """{(élément, élément): (dx, dy, dz)} qui se traversent sans raison."""
    res = {}
    for (na, a, p), (nb, b, q) in itertools.combinations(_volumes(), 2):
        d = [min(p[k + 1], q[k + 1]) - max(p[k], q[k]) for k in (0, 2, 4)]
        if a != b and min(d) > 0.1 and {a, b} not in NORMAUX:
            res.setdefault((a, b), d)
    return res


def alertes_chevauchements():
    res = [Alerte("verifier" if min(d) < 3 else "bloquant", f"{a} et {_minuscule(b)} se traversent",
                  f"De {' × '.join(virg(round(v, 1)) for v in d)} sur le dessin : l'un des deux est à déplacer.")
           for (a, b), d in chevauchements().items()]
    return res or [Alerte("ok", "Rien ne se traverse", "Hors appareils encastrés, comptés à part.")]


# ------------------------------------------------------------------ passages et reculs
def recul(cote, a, b, depuis):
    """Place libre devant une façade du mur nord (« nord » : a → b en x, vers le sud) ou des colonnes (« est » : a → b en
    y, vers l'ouest), jusqu'au premier objet à moins de 2 m du sol ; les poignées ne comptent pas."""
    libre = math.inf
    for _, _, (x0, x1, y0, y1, z0, z1) in _volumes():
        if z0 >= 200 or z1 <= 0.5:
            continue
        lo, hi, d = (x0, x1, y0 - depuis) if cote == "nord" else (y0, y1, depuis - x1)
        if min(b, hi) - max(a, lo) > 0.1 and d > 5:
            libre = min(libre, d)
    return libre


def passages():
    c1, c2, table, four = _bloc("caisson_c1"), _bloc("caisson_c2"), M.TABLE, next(o for o in M.OUVERTURES if o[1] == "four")[2]
    lv, frigo = recul("est", c1.y0, c1.y1, M.COL_X), recul("est", c2.y0, c2.y1, M.COL_X)
    plan = recul("nord", 0, M.sur_bas(M.B_EVIER)[1], M.P_PLAN)
    res = [_seuil(lv >= 90, "verifier", f"Devant le lave-vaisselle : {virg(lv)}", "Au moins 90 ; 120 à plusieurs.", SIEMENS_LV),
           _seuil(min(frigo, plan) >= 107 - ARRONDI, "conseil",
                  f"Place pour travailler : {virg(plan)} devant le plan, {virg(frigo)} devant le réfrigérateur",
                  f"107 pour une personne. Porte du four ouverte, il reste {virg(table['y0'] - four[3])} jusqu'à la table.", nkba(6))]
    coin = c1.y0 - M.P_PLAN
    res.append(_seuil(coin >= 53.3, "conseil", f"Lave-vaisselle ouvert → plan de l'évier : {virg(coin)}",
                      "53 conseillés pour se tenir debout entre les deux.", nkba(13)))
    acces = [("coin du plan → C1", M.ACCES_CELLIER, 91), ("porte du cellier", M.PASSAGE_CELLIER, 81),
             ("dans le cellier, entre le rayonnage et C1", M.PASSAGE_ENTREE, 91),
             ("dans le cellier, devant les balais", M.PASSAGE_BALAIS, 91),
             ("porte d'entrée, existante", M.ENTREE["x1"] - M.ENTREE["x0"], 81)]
    for etroit in (True, False):
        lignes = [f"{n} : {virg(round(v))} pour {s}" for n, v, s in acces if (v < s - ARRONDI) == etroit]
        if lignes:
            res.append(_seuil(not etroit, "conseil", "Passages plus étroits que l'usage" if etroit else "Passages assez larges",
                              _phrase(lignes), nkba(1), nkba(7)))
    chaise = recul("est", table["y0"], table["y1"], M.COL_X) + max(b.x1 for b in M.MEUBLES if b.role == "chaise") - table["x1"]
    res.append(_seuil(chaise >= 112 - ARRONDI, "conseil", f"Derrière la chaise : {virg(chaise)} du bord de la table aux colonnes",
                      "112 pour passer derrière une personne assise.", nkba(8)))
    return res


# ------------------------------------------------------------------ porte coulissante du cellier
def porte_cellier():
    p, joue = M.PORTE, _bloc("joue_cellier")
    ms = E.mobiles()
    genes = sorted({ms[b if ms[a].nom == "Porte du cellier" else a].nom for a, b in E.conflits() if "Porte du cellier" in (ms[a].nom, ms[b].nom)})
    essayees = [n for n in ("C1, lave-vaisselle", "C2, réfrigérateur", "B6, porte", "H5, porte basse", "H5, porte haute") if n not in genes]
    res = [Alerte("verifier", "Porte du cellier : à essayer avant de construire", reprise.texte_porte()),
           _seuil(M.PASSAGE_CELLIER == M.BAIE_Y1 - M.BAIE_Y0, "bloquant", f"Porte du cellier ouverte : {virg(M.PASSAGE_CELLIER)} libres",
                  "Rangées, les deux portes ne dépassent pas du petit mur."),
           _seuil(not genes, "conseil", "Rien ne gêne la porte du cellier" if not genes else "Porte du cellier : des ouvertures la gênent",
                  "Elle glisse aussi avec chacun d'eux ouvert : " + " ; ".join(map(_minuscule, essayees)) + "." if not genes else
                  "Se gêne avec : " + ", ".join(map(_minuscule, genes)) + ".")]
    ligne = {M.CLOISON_Y1, M.P_PLAN_ETROIT, M.RAYON_NORD["y1"], joue.y1}
    res.append(_seuil(len(ligne) == 1, "conseil", f"Mur, plan de B6 et étagères finissent à {virg(M.LIGNE_CELLIER)}",
                      "Aucun rebord entre eux." if len(ligne) == 1 else "Fins : " + ", ".join(virg(v) for v in sorted(ligne)) + "."))
    # tuyaux de l'évier : dans l'épaisseur du mur, ils doivent tenir dans le trou, et dans l'encoche des portes rangées
    fond = min(M.TROU_TUYAUX["prof"], p["range"] + M.ENCOCHE_PORTE)
    jeux = [min(fond - (y + r), z - r - M.TROU_TUYAUX["z0"], M.TROU_TUYAUX["z1"] - (z + r))
            for _, _, pts, z, r in M.RESEAUX for (xa, ya), (xb, y) in zip(pts, pts[1:])
            if ya == y and min(xa, xb) < M.X_CLOISON and max(xa, xb) > M.X_CELLIER]
    res.append(_seuil(jeux and min(jeux) >= 0.5, "bloquant", f"Tuyaux dans la poche : {virg(min(jeux))} de jeu au plus juste",
                      f"{len(jeux)} tuyaux longent le mur du fond et passent dans l'encoche des portes. Aucun raccord à cet endroit : une fuite "
                      "s'y verrait tard."))
    return res


# ------------------------------------------------------------------ plan de travail
def plan_de_travail():
    plaque, evier = _role("plaque"), _role("evier")
    gauche, milieu, droite = (b - a for a, b in M.PLAN_SEGMENTS)
    res = [_seuil(evier.x0 - plaque.x1 >= 60, "verifier", f"Plaque → évier : {virg(evier.x0 - plaque.x1)}", "Au moins 60.", BOSCH_PLAQUE),
           _seuil(min(gauche, milieu) >= 30 and max(gauche, milieu) >= 38, "conseil",
                  f"Poser une casserole : {virg(gauche)} à gauche de la plaque, {virg(milieu)} à droite",
                  "30 d'un côté et 38 de l'autre au moins.", nkba(17))]
    if min(gauche, milieu) < 50:
        res.append(Alerte("conseil", f"À gauche de la plaque : {virg(gauche)}", "Siemens conseille 50 de chaque côté, plus que "
                          "l'usage américain.", (SIEMENS_PLAQUE,)))
    res.append(_seuil(min(milieu, droite) >= 46 - ARRONDI and max(milieu, droite) >= 61, "conseil",
                      f"Plan de chaque côté de l'évier : {virg(milieu)} et {virg(droite)}", "61 d'un côté et 46 de l'autre.", nkba(11)))
    long = max(milieu, droite)
    res.append(_seuil(long >= 91 - ARRONDI, "conseil", f"Plus long plan d'un seul tenant à côté de l'évier : {virg(long)}",
                      "91 conseillés pour préparer.", nkba(12)))
    res.append(Alerte("conseil", "Rien pour poser à côté du réfrigérateur ni du micro-ondes",
                      "38 de plan conseillés côté poignée, ou juste en face. Ici, C1 et C2 se touchent et la table est plus loin.",
                      (nkba(16), nkba(22))))
    c2 = _bloc("caisson_c2")
    pts = [("réfrigérateur", (M.COL_X, (c2.y0 + c2.y1) / 2)), ("évier", ((_role("cuve").x0 + _role("cuve").x1) / 2, M.P_PLAN)),
           ("plaque", ((plaque.x0 + plaque.x1) / 2, M.P_PLAN))]
    cotes = [(a, b, math.dist(p, q)) for (a, p), (b, q) in itertools.combinations(pts, 2)]
    total = sum(d for *_, d in cotes)
    res.append(_seuil(all(120 <= d <= 274 for *_, d in cotes) and total <= 790, "conseil",
                      f"Trajets entre réfrigérateur, évier et plaque : {virg(round(total))} en tout",
                      _phrase(f"{a} → {b} : {virg(round(d))}" for a, b, d in cotes) + " Conseillé : 120 à 270 chacun, 790 en tout.", nkba(3)))
    return res


# ------------------------------------------------------------------ hauteurs
def hauteurs():
    return [_seuil(M.MO_Z0 <= 137 + ARRONDI, "conseil", f"Bas du micro-ondes : {virg(M.MO_Z0)}", "137 au plus.", nkba(21)),
            _seuil(M.HAUT_JOINT <= 160, "conseil", f"Portes basses des meubles hauts : de {virg(M.HAUT_Z0)} à {virg(M.HAUT_JOINT)}",
                   "Les objets de tous les jours se prennent mieux entre 80 et 160 : les mettre en bas de ces meubles.", SIEMENS_LV),
            Alerte("conseil", f"Plan de travail à {virg(M.PT_Z1)} : choix en attente", f"L'étude propose {virg(M.PT_RECO)}.")]


# ------------------------------------------------------------------ électricité et air
def _au_dessus(b):
    """Prises de la crédence au-dessus de b, hors prise de hotte à 180 ou plus."""
    return [n for n, x, y, h, *_, pour, _ in M.PRISES if y == 0 and b.x0 <= x <= b.x1 and h > M.PT_Z1
            and not (pour == "hotte" and h >= 180)]


def prises():
    interdites = _au_dessus(_role("cuve")) + _au_dessus(_role("plaque"))
    total = sum(p[4] for p in M.PRISES)
    plan = [p for p in M.PRISES if p[2] == 0 and p[1] <= M.X_CLOISON and M.PT_Z1 + 8 <= p[3] <= M.HAUT_Z0]
    res = [_seuil(not interdites, "bloquant", "Aucune prise au-dessus de l'évier ni de la plaque" if not interdites else
                  f"Prises mal placées : {', '.join(interdites)}", "Seule la prise de la hotte est admise, à 180 ou plus.", LEGRAND),
           _seuil(total >= 6 and sum(p[4] for p in plan) >= 4, "bloquant",
                  f"Prises : {total}, dont {sum(p[4] for p in plan)} au-dessus du plan de travail",
                  "Au moins 6 dans une cuisine de plus de 4 m², dont 4 au plan, à 8 ou plus au-dessus. Lu dans un résumé de la "
                  "norme : l'électricien confirme.", LEGRAND)]
    return res


def air():
    return [Alerte("verifier", "Air du réfrigérateur : grilles pas dessinées",
                   "Il faut 200 cm² derrière et dessous, une grille dans la plinthe, et une en haut quand l'habillage va jusqu'au "
                   f"plafond : c'est le cas ici (fileur de {virg(M.COL_Z1)} à {virg(M.H)}).", (BOSCH_FROID, IKEA)),
            Alerte("verifier", "Aération de la cuisine : à relever sur place",
                   "Aucune bouche d'air dans le modèle. La hotte recycle l'air, elle ne l'extrait pas. Une hotte à moteur ne se "
                   "raccorde jamais à la VMC.", (XPAIR,))]


# ------------------------------------------------------------------ cotes
def cotes():
    c, lv = Cotes(), M.LV
    c("Lave-vaisselle, largeur", lv["l"], "fiche", BOSCH_FICHE[0], url=BOSCH_FICHE[1])
    c("Lave-vaisselle, largeur de niche", lv["niche_l"][0], "fiche", BOSCH_PAGE[0], url=BOSCH_PAGE[1])
    c("Panneau d'un caisson METOD", M.EP_METOD, "supposée", "Déduit ; il donne la largeur intérieure de C1.")
    c("Hauteur sous plafond", M.H, "supposée", "Le modèle ne dit pas si elle a été mesurée. À mesurer en plusieurs points avant de "
      "commander colonnes et fileurs.", critique=True)
    c("Mur du fond → C1", M.BAIE_Y1, "supposée", "À mesurer en bas, au milieu et en haut avant de couper le mur et les portes du cellier.",
      critique=True)
    c("Poche de la porte du cellier", M.POCHE, "supposée", "Mesurée sur le dessin de la notice du rail double : à vérifier pièce en main.",
      critique=True)
    c("Tiroirs, course", E.COURSE_TIROIR, "supposée", "Les coulisses achetées décideront.", critique=True)
    c("Réfrigérateur, hauteur de niche", M.FRIGO_Z1 - M.SOCLE_COL, "supposée", "Modèle pas choisi.", critique=True)
    c("Micro-ondes, hauteur de niche", M.MO_Z1 - M.MO_Z0, "supposée", "Modèle pas choisi.", critique=True)
    c("Plan de travail, hauteur", M.PT_Z1, "choisie", f"Choix en attente ; {virg(M.PT_RECO)} à l'étude.")
    c("Petit mur du cellier, longueur", M.CLOISON_Y1, "choisie", "Pas encore construit.")
    return c


def alertes():
    supposees = [Alerte("verifier", f"{c.nom} : {virg(c.valeur)}, supposé", c.detail) for c in cotes()
                 if c.critique and c.origine == "supposée"]
    toutes = (appareils() + ouvertures() + alertes_chevauchements() + passages() + porte_cellier() + plan_de_travail() + hauteurs() + prises()
              + air() + supposees)
    return sorted(toutes, key=lambda a: list(NIVEAUX).index(a.niveau))


def vue():
    return vue_controles(SimpleNamespace(nom="Cuisine", cotes=cotes()), alertes(), "le même modèle que les plans")
