"""Onglet 3D de l'entrée : les murs, les meubles (leurs fiches, dans meubles/), les objets et tout ce qui s'ouvre, pour la
visionneuse commune (commun/visionneuse.js). Une page par version ; teintes et essences suivent « Personnaliser ».

Les volumes simples sont la mesure ; à l'écran, formes.py les remplace par de vraies formes, les mêmes que dans les images.
Ajouté pour qu'on puisse ouvrir et regarder dedans, sans être dessiné ailleurs : le bac derrière chaque tiroir
(« indicatif »). Les panneaux des caissons viennent des fiches, où leur épaisseur est supposée.
"""
from functools import cache

from commun.blocs import cotes_meuble
from commun.meuble import cote
from commun.meuble_pages import onglet_3d
from commun.modele import Vue
from pieces.entree import piece
from pieces.entree.amenagement import document, formes
from pieces.entree.amenagement import elements as E

# matière : une couleur, ou la variable CSS d'un choix de « Personnaliser » (document.py, _options)
MATIERES = {
    "bois": "--bois", "bois_v": "--bois", "pax": "--pax", "india": "--india", "india_l": "--india", "plinthe": "--plinthe", "mur": "--mur", "coussin": "--coussin",
    "porte": "#EDEBE5", "sol": document.CARRELAGE["couleur"], "plafond": "#F6F4EF", "noir": "#26262A", "blanc": "#F4F4F2", "bac": "#ECEAE4",
    "miroir": "#C9D6DB", "image": "#D9D3C7", "globe": "#FFF1D6", "prise": "#7B4FBF",
    # images des cadres, indicatives : les couleurs des mêmes matières dans 3d/rendu.py
    "gris": "#9A9A96", "papier": "#F4F4F0", "lin": "#D8CCB6", "livre_a": "#8C3B2E", "livre_b": "#2F4F5A", "livre_c": "#C9B27C",
    "terre_cuite": "#B5653E", "feuillage": "#3E6B35",
}
DEPART = {"az": 2.39, "el": 0.62}                 # depuis le sud-ouest, comme la vue iso SO
OBJETS = {"miroir": "miroir", "interphone": "blanc", "applique": "globe", "patere": "bois", "cadre_mur": "noir",
          "tableau": "blanc", "plateau": "bois"}         # la matière de leur volume ; leurs noms sont dans formes.py
INDIA = {"india_plafond": "Plafond de l'entrée", "india_penderie": "Flanc de la penderie, peint"}
MURS = {"n": "Mur nord", "s": "Mur sud", "o": "Mur ouest", "e": "Mur est"}
DEDANS = {"Meuble à chaussures, tiroir": "Clés, gants, masques.", "Console, tiroir": "Clés, courrier.",
          "Meuble haut, porte technique": "Derrière : la colonne pour la box internet et la domotique. Ouverture par poussoir."}


def _r(v):
    return round(v, 2) + 0.0                      # + 0.0 : pas de « -0.0 »


def _union(boites):
    return tuple(f(b[i] for b in boites) for i, f in enumerate((min, max) * 3))


def _prisme(contour, z0, z1):
    """Maillage d'un prisme vertical : un contour vu de dessus, ses triangles, les faces regardant dehors."""
    aire = sum(xa * yb - xb * ya for (xa, ya), (xb, yb) in zip(contour, contour[1:] + contour[:1]))
    contour = list(contour) if aire < 0 else list(reversed(contour))
    n = len(contour)
    p = [_r(v) for z in (z0, z1) for x, y in contour for v in (x, y, z)]
    t = [i for a, b, c in _triangles(contour) for i in (a, c, b, n + a, n + b, n + c)]
    for i in range(n):
        j = (i + 1) % n
        t += [i, j, n + j, i, n + j, n + i]
    return dict(p=p, t=t)


def _triangles(pts):
    """Triangles d'un polygone simple, creux compris (oreilles)."""
    aire = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])  # noqa: E731
    reste, tris = list(range(len(pts))), []
    while len(reste) > 3:
        for n, j in enumerate(reste):
            i, k = reste[n - 1], reste[(n + 1) % len(reste)]
            tri = pts[i], pts[j], pts[k]
            if aire(*tri) < 0 and not any(all(aire(a, b, pts[q]) <= 0 for a, b in zip(tri, tri[1:] + tri[:1]))
                                          for q in reste if q not in (i, j, k)):
                break
        tris.append((i, j, k))
        reste.pop(n)
    return [*tris, tuple(reste)]


def _forme(boite, arrondi=0):
    d = dict(b=[_r(v) for v in boite])
    if arrondi:
        x0, x1, y0, y1, z0, z1 = boite
        d["g"] = _prisme(piece.contour_arrondi(x0, x1, y0, y1, arrondi, n=10), z0, z1)
    return d


# ------------------------------------------------------------------ les meubles
def _matiere(version, m, p):
    if p.piece in ("Plinthe", "Cale", "Coussin"):
        return "plinthe" if p.piece == "Cale" else p.piece.lower()
    if m.fiche.nom == "Penderie PAX":
        return "pax" if version == "principale" else "india"
    return "bois"


@cache
def _planches(version):
    """Tous les volumes de la version, chacun avec le nom de son élément."""
    M, sortie = E.VERSIONS[version], []

    def ajouter(nom, matiere, boite, mur="", arrondi=0, **d):
        p = dict(n=nom, m=matiere) | _forme(boite, arrondi) | d
        if mur in E.DEHORS:
            p["v"] = E.DEHORS[mur]
        sortie.append(p)

    # la pièce
    sol = piece.SOL
    ajouter("Sol, carrelage", "sol", _union([(x, x, y, y, -2, 0) for x, y in sol]), g=_prisme(sol, -2, 0))
    ajouter("Plafond", "plafond", _union([(x, x, y, y, piece.H, piece.H + 2) for x, y in sol]),
            g=_prisme(sol, piece.H, piece.H + 2), l="plafond")
    for b in piece.ENVELOPPE:
        if b.role != "porte":
            ajouter(MURS[b.mur], "mur", E.bornes(b), b.mur)
    for _, mur, boite in piece.plinthes_murales():
        ajouter("Plinthe des murs", "plinthe", boite, mur)
    ajouter("Prise fibre", "prise", formes.prise_fibre(), "e")

    # les meubles et ce qui s'ouvre
    ms, k = E.mobiles(version), 0
    for m in E.meubles(version):
        rang = {x.nom: k + i for i, x in enumerate(m.fiche.mobiles)}
        for p in m.fiche.planches:
            ajouter(formes.nom_element(m, p), _matiere(version, m, p), m.boite(p), arrondi=m.arrondi(p),
                    **({"k": rang[p.mobile]} if p.mobile else {}))
        for x in m.fiche.mobiles:
            mob = ms[rang[x.nom]]
            for quoi, boite in mob.boites:
                if quoi == "poignée":
                    ajouter(mob.nom, "noir", boite, k=rang[x.nom])
            for boite in formes.bac(m, x) if hasattr(x, "course") else ():
                ajouter(mob.nom, "bac", boite, k=rang[x.nom])
        k += len(rang)
    murs = {E.VOISINES[p["nom"]]: p["mur"] for p in piece.PORTES if p["nom"] in E.VOISINES}
    for i, mob in enumerate(ms[k:], k):
        for quoi, boite in mob.boites:
            ajouter(mob.nom, "noir" if quoi == "poignée" else "india" if mob.nom == "Porte d'entrée" else "porte", boite,
                    murs[mob.nom], k=i)

    # les objets, et la peinture India
    for b in M.MEUBLES:
        if b.role in ("india", "india_plafond", "india_l"):
            ajouter(INDIA.get(b.nom, "Murs de l'entrée, peints"), "india", E.bornes(b), b.mur,
                    **({"l": "plafond"} if b.role == "india_plafond" else {}))
    for nom, b in formes.objets(version):
        ajouter(nom, OBJETS[b.role], E.bornes(b), b.mur, b.arrondi, **({"c": "x"} if b.role == "patere" else {}))
        if b.role == "cadre_mur":
            ajouter(nom, "image", (b.x1, b.x1 + 0.2, b.y0 + 2, b.y1 - 2, b.z0 + 2, b.z1 - 2), b.mur)
    return tuple(sortie)


def _ronds(v):
    """Les nombres d'une description, au centième."""
    if isinstance(v, dict):
        return {k: _ronds(x) for k, x in v.items()}
    return [_ronds(x) for x in v] if isinstance(v, (list, tuple)) else _r(v) if isinstance(v, float) else v


@cache
def _formes(version):
    """(formes, dessins) : ce qui remplace à l'écran les volumes simples du même élément. k : le rang de ce qui l'ouvre."""
    rangs = {m.nom: i for i, m in enumerate(E.mobiles(version))}
    liste, dessins = [], {}
    for i, p in enumerate(formes.parties(version)):
        dessins[str(i)] = _ronds(p.formes)
        liste.append(dict(n=p.element, m=p.matiere, o=str(i)) | ({"k": rangs[p.mobile]} if p.mobile else {})
                     | ({"r": _ronds(p.tours)} if p.tours else {}))
    return liste, dessins


def _fiches(version):
    """Ce qu'on lit en touchant un élément : ses mesures d'abord, puis ce qu'il faut savoir."""
    boites = {}
    for p in _planches(version):
        boites.setdefault(p["n"], []).append(p["b"])
    facades = {m.nom: m.boites[0][1] for m in E.mobiles(version)}
    fiches = {nom: [cotes_meuble(dict(zip(("x0", "x1", "y0", "y1", "z0", "z1"), facades.get(nom) or _union(bs)))) + " cm"]
              for nom, bs in boites.items()}
    fiches["Sol, carrelage"] = [f"{cote(piece.SURFACE)} m²", f"Carrelage {document.CARRELAGE['nom']}."]
    fiches["Plafond"] = [f"À {cote(piece.H)} du sol, repris de la salle de bain."]
    fiches["Prise fibre"].append("Position à relever.")
    for m in E.meubles(version):
        etat = {"fabriqué": "Meuble à fabriquer", "modifié": "Meuble acheté puis modifié"}[m.fiche.nature] + f" ; {m.fiche.etat}."
        for nom, lignes in fiches.items():
            if nom.startswith(m.fiche.nom + ", "):
                lignes.append(etat)
        for x in m.fiche.mobiles:
            if hasattr(x, "course"):
                fiches[E.nom_mobile(m, x.nom)].append(f"Course de {cote(x.course)} supposée ; le bac derrière la façade est indicatif.")
    for nom, texte in DEDANS.items():
        if nom in fiches:
            fiches[nom].insert(1, texte)
    for p in piece.PORTES:
        if p["nom"] in E.VOISINES:
            fiches[E.VOISINES[p["nom"]]].insert(1, f"Passage de {cote(p['b'] - p['a'])}.")
    for nom, (_, phrase) in formes.HORS_VOLUME.items():
        fiches[nom].append(phrase)
    for nom in fiches:
        if nom.startswith("Cadre "):
            fiches[nom].append("Image indicative.")
    o = E.ouverture(version)
    fiches["Porte d'entrée"].append(f"Ouverte ici à {o['butoir']}°, au butoir de sol proposé ; à {cote(o['max'])}°, {o['cause']}.")
    return fiches


def _mobile(m):
    d = dict(n=m.nom)
    return d | (dict(tour=m.axe, pivot=[_r(v) for v in m.pivot], angle=m.angle) if m.axe else dict(course=[_r(v) for v in m.course]))


def _ouverts(mobiles, genes):
    """Ce que « Ouvrir » ouvre : tout ce qui s'ouvre ensemble, dans l'ordre des meubles."""
    gardes = []
    for i in range(len(mobiles)):
        if not any((i, j) in genes or (j, i) in genes for j in gardes):
            gardes.append(i)
    return [mobiles[i].nom for i in gardes]


def donnees(version) -> dict:
    mobiles, genes, planches = E.mobiles(version), E.conflits(version), _planches(version)
    liste, dessins = _formes(version)
    return dict(matieres={k: MATIERES[k] for k in sorted({p["m"] for p in (*planches, *liste)})}, depart=DEPART, ouverts=_ouverts(mobiles, genes),
                couches=[dict(id="plafond", voile=False)],
                modele=dict(formes=liste, dessins=dessins, planches=planches, mobiles=[_mobile(m) for m in mobiles], genes=genes, fiches=_fiches(version)))


def vue(version) -> Vue:
    barre = ('<label>Murs <select data-3d="murs"><option value="auto">effacés devant</option>'
             '<option value="tous">tous</option><option value="aucun">aucun</option></select></label>'
             '<label><input type="checkbox" data-couche="plafond">Plafond</label>')
    actions = ('<div class="v3d-actions"><button type="button" class="btn" data-3d="viser" hidden>Zoomer dessus</button>'
               '<button type="button" class="btn" data-3d="masquer" hidden>Masquer</button>'
               '<button type="button" class="btn" data-3d="remontrer" hidden>Tout remontrer</button></div>')
    return onglet_3d("L'entrée en 3D", donnees(version), barre=barre, choix="Élément", actions=actions,
                     consigne="Touchez un élément pour voir son nom et ses mesures.",
                     note=" Teintes et bois : « Personnaliser ». Deux ouvertures qui se gênent ne restent pas ouvertes ensemble.")
