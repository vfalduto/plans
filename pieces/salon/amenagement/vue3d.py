"""Onglet 3D du salon : murs, enfilade et étagères (leurs fiches, dans meubles/), les autres meubles en volumes simples aux cotes
du plan, et le projecteur à la place choisie, pour la visionneuse commune (commun/visionneuse.js).

La table, le siège, la décoration et le bois suivent « Personnaliser » : chaque volume porte le jeton de son état (`si`), comme sur le
plan. La place du projecteur suit l'onglet Projection. Ajouté pour la 3D seulement, et dit « indicatif » dans la fiche : les
vantaux de la baie, la forme des chaises, le support du projecteur.
"""
import math
from functools import cache

from commun.blocs import cotes_meuble
from commun.formes import barre
from commun.meuble import MATIERES as MATIERES_MEUBLE
from commun.meuble import cote
from commun.meuble_pages import onglet_3d
from commun.modele import Vue
from meubles import enfilade, etageres
from pieces.cuisine.amenagement.elements import bornes
from pieces.entree.amenagement.vue3d import _prisme
from pieces.salon import piece
from pieces.salon.amenagement import document as M
from pieces.salon.amenagement import elements as E
from pieces.salon.amenagement import formes, options, projection

NOYER = "#6A4630"                                 # teinte d'écran, indicative
_BOIS = {options.jeton(options.BOIS, "chene"): MATIERES_MEUBLE["chene"][0][0], options.jeton(options.BOIS, "noyer"): NOYER}
MATIERES = {   # une couleur, [couleur, opacité], ou une couleur par valeur d'une option de la page
    "mur": M.FINITION_MURS["couleur"], "cadre": "#F4F2EC", "papier": M.PAPIER_PEINT["couleur"], "plinthe": M.PLINTHES["couleur"],
    "sol": M.CARRELAGE["couleur"], "plafond": "#F6F4EF", "verre": ["#BFD9E6", 0.35], "blanc": "#F4F4F2", "bois": _BOIS,
    "dos": MATIERES_MEUBLE["fibre"][0][0], "acier": MATIERES_MEUBLE["acier"][0][0], "noir": MATIERES_MEUBLE["noir"][0][0],
    "canape": "#A3A29E", "table": "#6E4A34", "siege": "#D9772B", "lampe": "#F3E3BF", "tapis": "#B9A88E", "pot": "#C9B8A0",
    "plante": "#6E8B5A", "livre": "#7F8FA0", "rideau": "#DDD3BF", "image": "#FBFBF8", "faisceau": ["#F2C94C", 0.22], "support": "#D8CDB8",
    "bois_clair": "#D9B98A", "tige": "#7A7F4A", "lin": "#E4DAC6", "nuit": "#2A2A2D", "verre_sombre": "#1B2C3E",
    "livre_a": "#8C3B2E", "livre_b": "#2F4F5A", "livre_c": "#C9B27C", "livre_d": "#4F7FA0",
}
_DES_FICHES = {"chene": "bois", "chene_v": "bois", "fibre": "dos", "pin_noir": "noir", "acier": "acier", "noir": "noir"}
DEPART = {"az": 0.78, "el": 0.62}                 # depuis le sud-est, comme la vue iso : enfilade à gauche, canapé au fond
_CHAISE = dict(ep=3, pied=3, bas_dossier=62)      # indicatif : le plan ne donne que l'emprise et les hauteurs
_APPOINT = 40                                     # indicatif : côté du support dessiné sous le projecteur


def _r(v):
    return round(v, 2) + 0.0                      # + 0.0 : pas de « -0.0 »


def _union(boites):
    return tuple(f(b[i] for b in boites) for i, f in enumerate((min, max) * 3))


def _ovale(cx, cy, s, r, z0, z1):
    """Le plateau ouvert : deux demi-cercles de rayon r, écartés de s de part et d'autre du centre."""
    angles = [math.pi * k / 16 for k in range(17)]
    contour = [(cx + s + r * math.sin(a), cy - r * math.cos(a)) for a in angles]
    return _prisme(contour + [(cx - s - r * math.sin(a), cy + r * math.cos(a)) for a in angles], z0, z1)


def _chaise(x, y):
    """Une chaise, dossier vers l'est, en morceaux : l'assise, quatre pieds, le dossier et ses deux montants."""
    c, h, e, p, bas = M.CHAISE, M.CHAISE["l"] / 2, _CHAISE["ep"], _CHAISE["pied"], _CHAISE["bas_dossier"]
    z = c["assise"]
    pieds = [(x + a, x + a + p, y + b, y + b + p, 0, z - e) for a in (-h, h - p) for b in (-h, h - p)]
    montants = [(x + h - p, x + h, y + b, y + b + p, z, bas) for b in (-h, h - p)]
    return [(x - h, x + h, y - h, y + h, z - e, z), *pieds, *montants, (x + h - p, x + h, y - h, y + h, bas, c["dos"])]


# ------------------------------------------------------------------ le projecteur, une place par position de l'onglet Projection
def nom_projecteur(k):
    return f"Projecteur, {next(p[1] for p in projection.POSITIONS if p[0] == k).lower()}"


def _projecteur(k, ajouter):
    c = projection.calcul(k)
    (x, y, z), la, si = c["objectif"], c["lacet"], f"projecteur:{k}"
    if k == "plafond":
        for b in M.MEUBLES:
            if E.element(b)[0] == "Projecteur":
                ajouter(nom_projecteur(k), "noir", bornes(b), si=si, **({"c": "z"} if isinstance(b, M.Cyl) else {}))
    else:
        p, a = projection.PROJECTEUR, math.radians(la)            # l'objectif au milieu de la face avant, tourné vers l'écran
        cx, cy = x - math.sin(a) * p["h"] / 2, y - math.cos(a) * p["h"] / 2
        ajouter(nom_projecteur(k), "noir", (cx - p["l"] / 2, cx + p["l"] / 2, cy - p["h"] / 2, cy + p["h"] / 2, z - p["p"] / 2, z + p["p"] / 2),
                a=_r(-la), si=si)
        dessus = z - projection.OBJECTIF
        if k in ("sur-canape", "appoint"):                        # les autres sont posés sur l'enfilade ou sur une tablette
            h = _APPOINT / 2
            y0 = 0 if k == "sur-canape" else y - h
            bas = dessus - 3 if k == "sur-canape" else 0
            ajouter(f"Support du projecteur, {k.replace('sur-canape', 'tablette').replace('appoint', 'table')}", "support",
                    (x - h, x + h, y0, y0 + (30 if k == "sur-canape" else _APPOINT), bas, dessus), si=si)
    d, h = c["largeur"] / 2, c["hauteur"]
    x0, x1, z0, z1, mur = projection.CENTRE - d, projection.CENTRE + d, projection.BAS, projection.BAS + h, piece.P - 1.2
    ajouter("Image projetée", "image", (x0, x1, mur - 0.4, mur, z0, z1), E.SUD, si=si, l="faisceau")
    points = [(x, y, z), (x0, mur, z0), (x1, mur, z0), (x1, mur, z1), (x0, mur, z1)]
    # les quatre flancs du faisceau, tournés vers le dehors dans le repère de la visionneuse
    ajouter("Faisceau", "faisceau", _union([(px, px, py, py, pz, pz) for px, py, pz in points]), si=si, l="faisceau", f=1,
            g=dict(p=[_r(v) for q in points for v in q], t=[0, 2, 1, 0, 3, 2, 0, 4, 3, 0, 1, 4]))


# ------------------------------------------------------------------ tous les volumes
@cache
def _planches():
    """Tous les volumes de tous les états, chacun avec le nom de son élément et le jeton de son état."""
    sortie = []

    def ajouter(nom, matiere, boite, mur=None, **d):
        p = dict(n=nom, m=matiere, b=[_r(v) for v in boite]) | {k: v for k, v in d.items() if v != ""}
        if mur:
            p["v"] = mur
        sortie.append(p)

    # la pièce
    sol = [(x, x, y, y, 0, 0) for x, y in piece.SOL]
    ajouter("Sol, carrelage", "sol", _union(sol)[:4] + (-2, 0), g=_prisme(piece.SOL, -2, 0))
    ajouter("Plafond", "plafond", _union(sol)[:4] + (M.H, M.H + 2), g=_prisme(piece.SOL, M.H, M.H + 2), l="plafond")
    for b in M.ENVELOPPE:
        if b.role != "baie":
            nom, matiere, mur = E.element(b)
            ajouter(nom, matiere, bornes(b), mur)
    for v in E.baie():
        ajouter("Baie", "verre", v, E.EST)
    for mur, b in E.plinthes():
        ajouter("Plinthe", "plinthe", b, mur)

    # l'enfilade et les étagères : les planches de leurs fiches
    rang = {m.nom: i for i, m in enumerate(E.mobiles())}
    for nom, m in E.meubles():
        for p in m.planches:
            d = {"s": [[_r(v) for v in E.boite(m, b)] for b in p.morceaux]} if p.morceaux and p.forme != "cyl_y" else {}
            if p.forme == "cyl_y":
                d["c"] = "y"
            if p.mobile:
                d["k"] = rang[f"{nom}, {p.mobile}"]
            ajouter(_element_fiche(nom, p), _DES_FICHES[m.matiere(p)], E.boite(m, p.bornes), **d)

    # les autres meubles et la décoration : les blocs du plan
    for b in M.MEUBLES:
        nom, matiere, mur = E.element(b)
        if E.des_fiches(b) or b.role == "chaise" or nom == "Projecteur":
            continue
        d = {"si": _jetons(b)}
        if isinstance(b, M.Cyl) or b.nom == "table_plateau_f":
            d["c"] = "z"
        if b.nom == "table_plateau_o":
            d["g"] = _ovale(M.TABLE["cx"], M.TABLE["cy"], M.CONFIGS["o"]["s"], M.TABLE["r"], b.z0, b.z1)
        ajouter(nom, matiere, bornes(b), mur, **d)
    h = M.CHAISE["l"] / 2
    for config, chaises in M.CHAISES.items():
        for i, (x, y, angle) in enumerate(chaises):
            ajouter(f"Chaise {i + 1}", "table", (x - h, x + h, y - h, y + h, 0, M.CHAISE["dos"]), a=_r(angle),
                    s=[[_r(v) for v in b] for b in _chaise(x, y)], si=options.JETON_TABLE[config])
    for k, *_ in projection.POSITIONS:
        _projecteur(k, ajouter)
    return tuple(sortie)


@cache
def _formes():
    """(formes, dessins) : ce qui remplace à l'écran les volumes simples de même nom et de même état."""
    liste, dessins, groupes = [], {"chaise": formes.chaise()}, {}

    def ajouter(nom, si, matiere, quoi, cle, **d):
        """quoi : une liste de formes, ou (modèle allégé, sa place)."""
        if isinstance(quoi, tuple):
            cle, place = quoi[0], quoi[1]
            dessins[cle] = {"u": f"modeles/{cle}.json"}
            d |= dict(p=[_r(v) for v in place["p"]], e=round(place["e"], 4))
        else:
            dessins.setdefault(cle, quoi)
        liste.append(dict(n=nom, o=cle) | ({"m": matiere} if matiere else {}) | ({"si": si} if si else {}) | d)

    for b in [b for b in M.ENVELOPPE if b.role != "baie"] + M.MEUBLES:
        if not E.des_fiches(b):
            groupes.setdefault((E.element(b)[0], _jetons(b)), {})[b.nom] = bornes(b)
    groupes["Baie", ""] = dict(enumerate(E.baie()))
    for (nom, si), blocs in groupes.items():
        for i, (matiere, quoi) in enumerate(formes.de(nom, blocs)):
            ajouter(nom, si, matiere, quoi, f"{nom} {si} {i}")
    for config, jeton in options.JETON_TABLE.items():
        for i, (x, y, a) in enumerate(M.CHAISES[config]):
            ajouter(f"Chaise {i + 1}", jeton, "table", dessins["chaise"], "chaise", p=[_r(x), _r(y), 0], a=_r(a))
    for k, *_ in projection.POSITIONS:
        nom, si = nom_projecteur(k), f"projecteur:{k}"
        boitier, *tige = [p for p in _planches() if p["n"] == nom]
        x0, x1, y0, y1, z0, z1 = boitier["b"]
        for matiere, quoi in formes.projecteur(x1 - x0, y1 - y0, z1 - z0):
            ajouter(nom, si, matiere, quoi, f"projecteur {'plan' if tige else 'choisi'} {matiere}", p=[_r((x0 + x1) / 2), _r((y0 + y1) / 2), _r((z0 + z1) / 2)],
                    **({"a": boitier["a"]} if "a" in boitier else {}))
        for t in tige:
            a0, a1, b0, b1, c0, c1 = t["b"]
            x, y = (a0 + a1) / 2, (b0 + b1) / 2
            ajouter(nom, si, "noir", [barre((x, y, c0), (x, y, c1), (a1 - a0) / 2)], f"{nom} tige")
    return liste, {k: _ronds(v) for k, v in dessins.items()}


def _ronds(v):
    """Les nombres d'une description, au centième."""
    if isinstance(v, dict):
        return {k: _ronds(x) for k, x in v.items()}
    return [_ronds(x) for x in v] if isinstance(v, (list, tuple)) else _r(v) if isinstance(v, float) else v


def _jetons(b):
    return " ".join(j for j in (options.JETON_TABLE.get(b.config), options.JETON_SIEGE.get(b.assise), options.AFFICHEE if b.deco else "") if j)


def _element_fiche(nom, p):
    if p.mobile:
        return f"{nom}, {p.mobile}"
    if nom == "Enfilade":
        return "Enfilade, butée du mur nord" if p.nom.startswith("butée") else "Enfilade, pieds" if p.piece == "Pied" else "Enfilade, caisson"
    return {"Montant": "Étagères, montants", "Cheville": "Étagères, chevilles"}.get(p.piece, f"Étagères, {p.nom}")


# ------------------------------------------------------------------ ce qu'on lit en touchant
def _fiches():
    """Ce qu'on lit en touchant un élément : ses mesures d'abord, puis ce qu'il faut savoir."""
    boites, etat = {}, {}
    for p in _planches():
        if etat.setdefault(p["n"], p.get("si")) == p.get("si"):    # un meuble déplacé d'un état à l'autre garde ses mesures
            boites.setdefault(p["n"], []).append(p["b"])
    fiches = {nom: [_cotes(_union(bs))] for nom, bs in boites.items()}
    for m in E.mobiles():                                          # une porte ou un tiroir : sa façade
        fiches[m.nom] = [_cotes(m.boites[0][1])]

    def dire(nom, *lignes):
        fiches[nom] += lignes

    pa, cn, d, t, tb, dy, ch, k = M.PASSAGE, M.CANAPE, M.DESSERTE, M.TABLE, M.TABLE_BASSE, M.DYVLINGE, M.CHILIENNE, M.CONSOLE
    fiches["Sol, carrelage"] = [f"{cote(piece.SURFACE)} m²", f"Carrelage {M.CARRELAGE['nom']}."]
    fiches["Plafond"] = [f"À {cote(M.H)} du sol, relevé."]
    fiches["Plinthe"] = [f"{cote(M.PLINTHES['h'])} de haut, {cote(M.PLINTHES['ep'])} d'épaisseur", M.PLINTHES["nom"] + "."]
    fiches["Cadre du passage"] = [f"Passage de {cote(pa['y1'] - pa['y0'])} de large, h {cote(pa['h'])}",
                                  f"Largeur supposée, à mesurer. Cadres de {cote(pa['cadre'])}, supposés aussi."]
    fiches["Papier peint"] = [M.PAPIER_PEINT["nom"], "Montré ici en couleur unie, sans son motif."]
    b = M.BAIE
    fiches["Baie"] = [f"{cote(b['y1'] - b['y0'])} de large, h {cote(b['h'])}, sans allège",
                      "Coulissante, deux vantaux. Leur épaisseur et leurs rails sont indicatifs."]
    dire("Climatisation", "Place et dimensions à relever.")
    dire("Poutre", "Saillie supposée, la même que le coffre.")
    for nom, m in E.meubles():
        etat = f"Meuble à fabriquer ; {m.etat}."
        for x in fiches:
            if x.startswith(nom + ", "):
                dire(x, etat)
    for m in enfilade.meuble(enfilade.RETENUE).mobiles:
        if hasattr(m, "course"):
            dire(f"Enfilade, {m.nom}", f"Sort de {cote(m.course)}.")
    for x in fiches:
        if x.startswith("Étagères"):
            dire(x, "Accroche à revoir : ne rien percer ni acheter avant le choix, sur la page Étagères.")
    fiches["Étagères, chevilles"].pop(0)
    fiches["Étagères, montants"][0] = (f"{M.MONTANTS['n']} montants de {cote(M.MONTANTS['l'])} × {cote(M.MONTANTS['p'])}, "
                                       f"de {cote(M.MONTANTS['z0'])} à {cote(M.MONTANTS['z1'])} du sol")
    fiches["Enfilade, pieds"][0] = f"{sum(p.piece == 'Pied' for p in E.meubles()[0][1].planches)} pieds, h {cote(enfilade.ENFILADE['pieds'])}"
    fiches["Canapé"] = [f"{cote(cn['l'])} × {cote(cn['p'])}, h {cote(cn['dos'])}, assise à {cote(cn['assise'])}", cn["nom"] + ".", "Forme redessinée d'après les cotes."]
    fiches["Desserte"] = [cotes_meuble(dict(x0=d["x0"], x1=d["x1"], y0=d["y0"], y1=d["y1"], z1=d["z1"])) + " cm", "Sur roulettes."]
    fiches["Vinyles"] = [f"Environ {round(M.VINYLES, -1):.0f} disques, sur deux niveaux"]
    fiches["Meuble bas"] = [f"{cote(k['l'])} × {cote(k['p'])}, h {cote(k['z1'])} cm", "Ses façades restent fermées ici. Poignées indicatives."]
    fiches["Écran du plan"] = [f"Image de {cote(M.ECRAN['l'])} × {cote(M.ECRAN['h'])}, bas à {cote(M.ECRAN['bas'])}", "Le mur sert d'écran."]
    fiches["Table fermée"] = [f"Ronde, Ø {cote(t['d'])}, h {cote(t['z1'])}", "Table à volets et allonges, à trouver. Pieds indicatifs."]
    fiches["Table ouverte"] = [f"{cote(t['ouvert'])} × {cote(t['d'])}, h {cote(t['z1'])}",
                               f"Avec {t['allonges']} allonges de {cote(t['allonge'])}. Pieds indicatifs."]
    for i in range(max(len(c) for c in M.CHAISES.values())):
        fiches[f"Chaise {i + 1}"] = [f"{cote(M.CHAISE['l'])} × {cote(M.CHAISE['l'])}, assise à {cote(M.CHAISE['assise'])}, dossier à {cote(M.CHAISE['dos'])}",
                                    "Forme indicative." + (" Pliante, rangée hors du salon le reste du temps." if i >= M.CONFIGS["f"]["chaises"] else "")]
    dire("Suspension", f"À {cote(M.SUSPENSION['z0'] - t['z1'])} au-dessus de la table. Elle ne suit pas la table ouverte.")
    fiches["Table basse"] = [f"{cote(tb['l'])} × {cote(tb['p'])}, h {cote(tb['z1'])} cm", tb["nom"] + ".", f"À {cote(tb['ecart'])} du canapé."]
    fiches["Table basse, rangée debout"] = [f"{cote(tb['l'])} × {cote(tb['z1'])}, h {cote(tb['p'])} cm", "Rangée devant l'enfilade quand la table est ouverte."]
    fiches["Siège DYVLINGE"] = [f"{cote(dy['l'])} × {cote(dy['p'])}, h {cote(dy['h'])}, assise à {cote(dy['assise'])}", "IKEA, pivotant. Forme redessinée d'après les cotes."]
    fiches["Chilienne"] = [f"{cote(ch['long'])} × {cote(ch['l'])}, dépliée", "Forme indicative."]
    dire("Chilienne pliée", "Contre le mur sud quand la table est ouverte.")
    fiches["Rideau"] = [f"Replié sur {cote(M.RIDEAU['y1'] - M.RIDEAU['y0'])}, rail à {cote(M.RIDEAU['rail'])}", M.RIDEAU["nom"][0].upper() + M.RIDEAU["nom"][1:] + "."]
    for nom in ("Livres des étagères", "Objets des étagères", "Objets de la table basse", "Cadres du canapé"):
        fiches[nom] = ["Décoration, indicative"]
    for cle, _, titre, *_ in projection.POSITIONS:
        c = projection.calcul(cle)
        fiches[nom_projecteur(cle)] = [f"Objectif à {cote(c['objectif'][2])} du sol, à {cote(c['distance'])} du mur", titre + ".",
                                       "Boîtier du plan." if cle == "plafond" else "Boîtier du " + projection.PROJECTEUR["nom"] + ", place indicative."]
    for nom in fiches:
        if nom.startswith("Support du projecteur"):
            fiches[nom] = [f"Dessus à {cote(_union(boites[nom])[5])} du sol", "Indicatif : ce support n'est pas dessiné sur le plan."]
    fiches["Faisceau"] = ["De l'objectif aux quatre coins de l'image", "Calculé par l'onglet Projection."]
    fiches["Image projetée"] = ["La plus grande image possible depuis cette place", f"Le plan garde une image de {cote(M.ECRAN['l'])} de large. Chiffres : onglet Projection."]
    for nom, (_, phrase) in formes.HORS_VOLUME.items():
        dire(nom, phrase)
    empeches = _empeches()
    for m in E.mobiles():
        for phrase in empeches.get(m.nom, {}).values():
            dire(m.nom, phrase)
    return fiches


def _cotes(b):
    return cotes_meuble(dict(zip(("x0", "x1", "y0", "y1", "z0", "z1"), b))) + " cm"


# ------------------------------------------------------------------ ce qui s'ouvre
@cache
def _empeches():
    """{ouverture: {jeton de la table: phrase}} : ce qui ne s'ouvre pas en entier dans cet état, quel que soit le siège."""
    res = {}
    for config, texte in E.TABLES.items():
        for siege in E.SIEGES:
            for nom, quoi in E.touches(config, siege).items():
                res.setdefault(nom, {})[options.JETON_TABLE[config]] = f"{texte[0].upper()}{texte[1:]} : ne s'ouvre pas en entier, bute sur : {', '.join(quoi).lower()}."
    return res


def _mobile(m):
    d = dict(n=m.nom)
    d |= dict(tour=m.axe, pivot=[_r(v) for v in m.pivot], angle=m.angle) if m.axe else dict(course=[_r(v) for v in m.course])
    return d | ({"sauf": sorted(_empeches()[m.nom])} if m.nom in _empeches() else {})


def _ouverts(mobiles, genes):
    """Ce que « Ouvrir » ouvre : tout ce qui s'ouvre ensemble, dans l'ordre des éléments."""
    gardes = []
    for i in range(len(mobiles)):
        if not any((i, j) in genes or (j, i) in genes for j in gardes):
            gardes.append(i)
    return [mobiles[i].nom for i in gardes]


def donnees() -> dict:
    mobiles, genes, planches = E.mobiles(), E.genes(), _planches()
    ts = [p["b"] for p in planches if p["n"].startswith("Étagères")]
    x0, x1, y0, y1, _, z1 = _union(ts)
    return dict(matieres={k: MATIERES[k] for k in sorted({p["m"] for p in planches} | {f["m"] for f in _formes()[0] if "m" in f})}, depart=DEPART, ouverts=_ouverts(mobiles, genes),
                couches=[dict(id="plafond", voile=False), dict(id="faisceau", voile=False)],
                modele=dict(formes=_formes()[0], dessins=_formes()[1], planches=planches, mobiles=[_mobile(m) for m in mobiles], genes=genes, fiches=_fiches(),
                            marques=[dict(n="Étagères, montants", t="accroche à revoir", p=[_r(x1), _r((y0 + y1) / 2), _r(z1 + 22)])]))


def vue() -> Vue:
    barre = ('<label>Murs <select data-3d="murs"><option value="auto">effacés devant</option>'
             '<option value="tous">tous</option><option value="aucun">aucun</option></select></label>'
             '<label><input type="checkbox" data-couche="plafond">Plafond</label>')
    places = "".join(f'<option value="{k}">{nom}</option>' for k, nom, *_ in projection.POSITIONS)
    actions = ('<div class="v3d-actions"><button type="button" class="btn" data-3d="viser" hidden>Zoomer dessus</button>'
               '<button type="button" class="btn" data-3d="masquer" hidden>Masquer</button>'
               '<button type="button" class="btn" data-3d="remontrer" hidden>Tout remontrer</button></div>'
               f'<label class="v3d-choix">Place du projecteur<select data-etat="projecteur" data-suit="projection">{places}</select></label>'
               '<p><label><input type="checkbox" data-couche="faisceau"> Montrer l\'image et le faisceau</label></p>')
    return onglet_3d("Le salon en 3D", donnees(), barre=barre, choix="Élément", actions=actions,
                     consigne="Touchez un élément pour voir son nom et ses mesures.",
                     note=" Table, siège, décoration (lampes, rideau, tapis, plantes) et bois : « Personnaliser ». Les autres couleurs ne sont "
                          'pas un choix de finition. L\'accroche des étagères est à revoir : <a href="../etageres/">page Étagères</a>.')
