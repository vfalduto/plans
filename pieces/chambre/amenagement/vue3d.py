"""Onglet 3D de la chambre : murs, placard, meubles (leurs fiches, dans meubles/), objets et tout ce qui s'ouvre, pour la
visionneuse commune (commun/visionneuse.js). Les volumes simples donnent les mesures ; formes.py les habille.

Ajouté pour qu'on puisse ouvrir et regarder dedans, sans être coté sur la page (« indicatif ») : l'intérieur des commodes, le bac
de leurs tiroirs, la saillie des poignées, l'épaisseur de la couette, les pantalons et les vêtements portés.
"""
from functools import cache

from commun import literie
from commun.blocs import cotes_meuble
from commun.meuble import Tiroir, cote
from commun.meuble_pages import onglet_3d
from commun.modele import Vue
from meubles import commode_chambre as commode
from meubles import lit_chambre as lit
from meubles import niche_chambre as niche
from pieces.chambre.amenagement import document as M
from pieces.chambre.amenagement import elements as E
from pieces.chambre.amenagement import formes
from pieces.chambre.pose import net

MATIERES = {   # une couleur, ou [couleur, opacité] ; aucune n'est un choix de finition
    "mur": "#ECE7DD", "sol": "#C9AE8A", "plafond": "#F6F4EF", "porte": "#F4F2EC", "verre": ["#BFD9E6", 0.35], "blanc": "#F4F4F2",
    "lampe": "#E8B44A", "prise": "#7B4FBF", "noir": "#26262A", "bois": "#B7834B", "meuble": "#E3DDD0", "dedans": "#D2CABB", "joint": "#6E675B",
    "sommier": "#8FA3AE", "acier": "#8E9399", "vetement": "#9C89BE", "vetement_b": "#5F7288", "vetement_c": "#B9A07C", **literie.MATIERES,
}
MATIERE_MEUBLE = {"tete": "bois", "plan": "bois", "niche": "acier"}
DEPART = {"az": -2.25, "el": 0.68}                # depuis le nord-ouest : la tête du lit et le mur est, placard sur la droite
EP_DEDANS = 1.5                                   # indicatif : panneaux et bacs des commodes
SAILLIE = 2                                       # indicatif : poignées


def _r(v):
    return round(v, 2) + 0.0                      # + 0.0 : pas de « -0.0 »


def _union(boites):
    return tuple(f(b[i] for b in boites) for i, f in enumerate((min, max) * 3))


def _element(m, p):
    if m.cle == "plan":
        return {"Plan": m.nom, "Joue": "Joue du plan"}[p.piece]
    if m.cle == "niche":
        return f"Niche, {p.nom}"
    if m.cle.startswith("commode"):
        return f"{m.nom}, {p.mobile or 'corps'}"
    return m.nom


def _matiere(m, p):
    if m.cle == "lit":
        return {"Pied du lit": "noir", "Sommier": "sommier", "Matelas": "matelas"}[p.piece]
    return MATIERE_MEUBLE.get(m.cle, "meuble")


def _coque(p):
    """Le corps d'une commode, creux et ouvert devant : indicatif."""
    (x0, x1), (y0, y1), (z0, z1) = p.bornes
    e = EP_DEDANS
    return [((x0, x1), (y0, y0 + e), (z0, z1)), ((x0, x1), (y1 - e, y1), (z0, z1)), ((x0, x0 + e), (y0 + e, y1 - e), (z0, z1)),
            ((x0 + e, x1), (y0 + e, y1 - e), (z0, z0 + e)), ((x0 + e, x1), (y0 + e, y1 - e), (z1 - e, z1))]


def _bac(p, course):
    """Le bac d'un tiroir derrière sa façade, aussi profond que sa sortie : indicatif."""
    (x1, _), (y0, y1), (z0, z1) = p.bornes
    e, x0, y0, y1, z0, z1 = EP_DEDANS, x1 - course, y0 + 3, y1 - 3, z0 + 3, z1 - 4
    return [((x0, x1), (y0, y1), (z0, z0 + e)), ((x0, x0 + e), (y0, y1), (z0 + e, z1)),
            ((x0 + e, x1), (y0, y0 + e), (z0 + e, z1)), ((x0 + e, x1), (y1 - e, y1), (z0 + e, z1))]


def _poignee(rang):
    milieu, demi, z = commode.L / 2, commode.POIGNEE["l"] / 2, commode.POIGNEES[rang]
    return (commode.P, commode.P + SAILLIE), (milieu - demi, milieu + demi), (z, z + commode.POIGNEE["h"])


@cache
def _planches():
    """Tous les volumes, chacun avec le nom de son élément."""
    sortie = []

    def ajouter(nom, matiere, boite, mur=None, **d):
        p = dict(n=nom, m=matiere, b=[_r(v) for v in boite]) | d
        if mur:
            p["v"] = mur
        sortie.append(p)

    # la pièce
    dehors = (-M.EP["o"], M.L + M.EP["e"], -M.EP["n"], M.P + M.EP["s"])
    ajouter("Sol", "sol", (*dehors, -2, 0))
    ajouter("Plafond", "plafond", (*dehors, M.H, M.H + 2), l="plafond")
    for nom, matiere, mur, boite in (*E.enveloppe(), *E.objets()):
        ajouter(nom, matiere, boite, mur, **({"c": "x"} if nom.startswith("Patère") else {}))

    # ce qui s'ouvre dans les murs, puis les meubles
    ms = E.mobiles()
    rang = {m.nom: i for i, m in enumerate(ms)}
    murs = {"Fenêtre, vantail coulissant": E.EST}    # la porte du couloir reste : effacée avec son mur, on ne la verrait pas s'ouvrir
    for m in ms:
        if m.boites[0][0] != "façade":
            for quoi, boite in m.boites:
                ajouter(m.nom, quoi, boite, murs.get(m.nom), k=rang[m.nom])
    for m in E.meubles():
        courses = {x.nom: x.course for x in m.fiche.mobiles if isinstance(x, Tiroir)}
        for p in m.fiche.planches:
            nom, k = _element(m, p), {"k": rang[f"{m.nom}, {p.mobile}"]} if p.mobile else {}
            if p.piece == "Corps" and courses:
                for b in _coque(p):
                    ajouter(nom, "meuble", m.pose.boite(*b))
                continue
            ajouter(nom, _matiere(m, p), m.boite(p), **k, **({"c": m.pose.long} if p.forme == "cyl_y" else {}))
            if p.mobile:
                for b in _bac(p, courses[p.mobile]):
                    ajouter(nom, "dedans", m.pose.boite(*b), **k)
                ajouter(nom, "noir", m.pose.boite(*_poignee(list(courses).index(p.mobile))), **k)

    # ce qui est posé ou accroché dessus : indicatif
    pose, (x, y) = M.POSES["lit"], lit.couette()
    ajouter("Couette et oreillers", "couette", pose.boite(x, y, (lit.Z1, lit.Z1 + 4)))
    for b in lit.oreillers():
        ajouter("Couette et oreillers", "matelas", pose.boite(*b))
    for x, z in niche.BARRES:
        pas = (niche.Y[1] - niche.Y[0]) / niche.PANTALONS
        for i in range(niche.PANTALONS):
            milieu = niche.Y[0] + (i + 0.5) * pas
            ajouter("Pantalons", "vetement", M.POSES["niche"].boite((x - 2, x + 2), (milieu - 11, milieu + 11), (14, z + niche.D / 2 + 0.5)))
    pa = M.PATERES
    for y in pa["y"]:
        ajouter("Vêtements portés", "vetement", (M.L - 6, M.L - 1, y - 6, y + 6, pa["z"] - 52, pa["z"] - 2), E.EST)
    return tuple(sortie)


@cache
def _formes():
    """(formes, dessins) : ce qui remplace à l'écran les volumes simples de même nom, et s'ouvre avec eux."""
    liste, dessins, groupes = [], {}, {}
    for p in _planches():
        groupes.setdefault(p["n"], []).append(p)
    for nom, volumes in groupes.items():
        for i, (matiere, quoi) in enumerate(formes.de(nom, volumes)):
            dessins[f"{nom} {i}"] = _ronds(quoi)
            liste.append(dict(n=nom, m=matiere, o=f"{nom} {i}") | ({"k": volumes[0]["k"]} if "k" in volumes[0] else {}))
    return liste, dessins


def _ronds(v):
    """Les nombres d'une description, au centième."""
    if isinstance(v, dict):
        return {k: _ronds(x) for k, x in v.items()}
    return [_ronds(x) for x in v] if isinstance(v, (list, tuple)) else _r(v) if isinstance(v, float) else v


def _largeur(m):
    """« largeur × profondeur, h hauteur », comme la fiche du plan pour le lit et les chevets."""
    return f"{cote(m['x1'] - m['x0'])} × {cote(m['y1'] - m['y0'])}, h {cote(m['z1'])} cm"


def _fiches():
    """Ce qu'on lit en touchant un élément : ses mesures d'abord, puis ce qu'il faut savoir."""
    boites = {}
    for p in _planches():
        boites.setdefault(p["n"], []).append(p["b"])
    facades = {m.nom: m.boites[0][1] for m in E.mobiles()}
    fiches = {nom: [cotes_meuble(dict(zip(("x0", "x1", "y0", "y1", "z0", "z1"), facades.get(nom) or _union(bs)))) + " cm"]
              for nom, bs in boites.items()}
    fiches["Sol"] = [f"{cote(M.SURFACE)} m², placard déduit", "Revêtement non relevé."]
    fiches["Plafond"] = [f"À {cote(M.H)} du sol, supposé."]
    fiches["Lit"][0] = _largeur(M.LIT)
    fiches["Chevet ouest"][0], fiches["Chevet est"][0] = _largeur(M.CHEVET_OUEST), _largeur(M.CHEVET_EST)
    fiches["Lit"].append(f"Pieds {cote(lit.PIEDS)}, sommier {cote(lit.SOMMIER)}, matelas {cote(lit.MATELAS)}. Nombre et place des pieds indicatifs.")
    for m in E.meubles():
        etat = {"fabriqué": "Meuble à fabriquer", "acheté": "Meuble à acheter"}[m.fiche.nature]
        if m.cle.startswith("chevet"):
            etat = "Meuble"
        for nom in dict.fromkeys(_element(m, p) for p in m.fiche.planches):
            fiches[nom].append(f"{etat} ; {m.fiche.etat}.")
        for x in m.fiche.mobiles:
            fiches[f"{m.nom}, {x.nom}"] += [f"Sort de {cote(x.course)}, supposé. Le bac et la saillie de la poignée sont indicatifs."]
    for nom, (_, z) in zip(("Niche, barre de devant", "Niche, barre du fond"), niche.BARRES, strict=True):
        fiches[nom][0] = f"Longueur {cote(niche.Y[1] - niche.Y[0])}, à {cote(z)} du sol"
        fiches[nom].append(f"{niche.PANTALONS} pantalons. Diamètre indicatif.")
    fiches["Joue du plan"].insert(1, "Elle porte le bout nord du plan.")
    po, pl, fe = M.PORTE, M.PLACARD, M.FENETRE
    fiches["Porte du couloir"].insert(1, f"Largeur supposée : {cote(po['b'] - po['a'])} ici, une autre valeur dans la page de l'entrée. À mesurer.")
    for nom in ("Placard, vantail nord", "Placard, vantail sud"):
        fiches[nom].append(f"Porte du placard : {cote(pl['porte'][1] - pl['porte'][0])}. Ouvert, il laisse {cote(_libre_placard())}. "
                           "L'intérieur n'est pas relevé.")
    fiches["Fenêtre, vantail coulissant"].append(f"Fenêtre de {cote(fe['y1'] - fe['y0'])}, allège {cote(fe['allege'])}. Il glisse vers le nord.")
    fiches["Climatisation"].append("Cotes types : modèle à relever.")
    for nom in fiches:
        if nom.startswith(("Applique", "Prises", "Patère")):
            fiches[nom] = [f"À {cote({'A': M.APPLIQUES['h'], 'P': M.PRISES['h']}[nom[0]] if not nom.startswith('Patère') else M.PATERES['z'])} du sol"]
    for nom, (_, _, phrase) in formes.HORS_VOLUME.items():
        fiches[nom].append(phrase)
    fiches["Couette et oreillers"] = ["Indicatif"]
    fiches["Pantalons"] = [f"{len(niche.BARRES) * niche.PANTALONS} pantalons, indicatif"]
    fiches["Vêtements portés"] = ["Indicatif"]
    return fiches


def _libre_placard():
    m = next(m for m in E.mobiles() if m.nom == "Placard, vantail nord")
    return net(m.course[1])


def _mobile(m):
    d = dict(n=m.nom)
    return d | (dict(tour=m.axe, pivot=[_r(v) for v in m.pivot], angle=m.angle) if m.axe else dict(course=[_r(v) for v in m.course]))


def _ouverts(mobiles, genes):
    """Ce que « Ouvrir » ouvre : tout ce qui s'ouvre ensemble, dans l'ordre des éléments."""
    gardes = []
    for i in range(len(mobiles)):
        if not any((i, j) in genes or (j, i) in genes for j in gardes):
            gardes.append(i)
    return [mobiles[i].nom for i in gardes]


def donnees() -> dict:
    mobiles, genes, planches, (vraies, dessins) = E.mobiles(), E.conflits(), _planches(), _formes()
    return dict(matieres={k: MATIERES[k] for k in sorted({x["m"] for x in (*planches, *vraies)})}, depart=DEPART, ouverts=_ouverts(mobiles, genes),
                couches=[dict(id="plafond", voile=False)],
                modele=dict(formes=vraies, dessins=dessins, planches=planches, mobiles=[_mobile(m) for m in mobiles], genes=genes, fiches=_fiches()))


def vue() -> Vue:
    barre = ('<label>Murs <select data-3d="murs"><option value="auto">effacés devant</option>'
             '<option value="tous">tous</option><option value="aucun">aucun</option></select></label>'
             '<label><input type="checkbox" data-couche="plafond">Plafond</label>')
    actions = ('<div class="v3d-actions"><button type="button" class="btn" data-3d="viser" hidden>Zoomer dessus</button>'
               '<button type="button" class="btn" data-3d="masquer" hidden>Masquer</button>'
               '<button type="button" class="btn" data-3d="remontrer" hidden>Tout remontrer</button></div>')
    return onglet_3d("La chambre en 3D", donnees(), barre=barre, choix="Élément", actions=actions,
                     consigne="Touchez un élément pour voir son nom et ses mesures.",
                     note=" Les couleurs ne sont pas un choix de finition. Un seul vantail du placard s'ouvre à la fois.")
