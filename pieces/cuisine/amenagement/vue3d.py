"""Onglet 3D de la cuisine : les volumes du modèle (pieces/cuisine/volumes.py), leurs noms et leurs ouvertures
(elements.py), pour la visionneuse commune (commun/visionneuse.js).

Appareils, chaise, lampe, plante et objets posés ont leur vraie forme, la même que dans les images (formes.py).

Ajouté pour qu'on puisse ouvrir et regarder dedans, sans être dans le modèle : les caissons creux, et un bac derrière
chaque façade de tiroir (« indicatif »). L'intérieur des appareils n'est pas dessiné.
"""
import re
from functools import cache

from commun.blocs import cotes_meuble
from commun.formes import boite_modele, emprise
from commun.meuble import cote
from commun.meuble_pages import onglet_3d
from commun.modele import Vue
from pieces.cuisine import modele as M
from pieces.cuisine.amenagement import elements as E
from pieces.cuisine.amenagement import formes, reprise, zones
from pieces.cuisine.dessin import aire
from pieces.cuisine.matieres import COULEURS, matiere
from pieces.cuisine.volumes import complements, volumes

# matières que matieres.py laisse à Blender, et celles du dedans des meubles ; [couleur, opacité]
MATIERES = COULEURS | {
    "v11_pan": M.PAPIER_PEINT["couleur"],        # le papier peint, en couleur unie
    "sol_bois": "#B98A55", "epoxy_blanc": "#F2F0EC", "vitro": "#0B0B0C", "noir": "#18181A", "alu": "#B9BCBF",
    "verre": ["#BFD9E6", 0.35], "ardoise": "#2F3A33", "electro_blanc": "#F2F2F0", "bois_clair": "#C9A57A",
    "tissu_noir": "#26272A", "terre_cuite": "#B5653E", "feuillage": "#3E6B35", "globe": "#FFF4E0",
    "caisson": "#ECEAE4", "eau": "#2F7FB5", "evacuation": "#7A8288", "prise": "#7B4FBF", "interrupteur": "#D08A00",
}
COUCHES = (("eau", "Eau", True), ("electricite", "Électricité", True), ("plafond", "Plafond", False))
DEPART = {"az": 2.39, "el": 0.6}                  # depuis le sud-ouest, comme la vue iso SO


def _r(v):
    return round(v, 2) + 0.0                      # + 0.0 : pas de « -0.0 »


def _union(boites):
    return tuple(f(b[i] for b in boites) for i, f in enumerate((min, max) * 3))


def _oreilles(pts):
    """Triangles d'un polygone simple, creux compris (indices)."""
    aire = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])  # noqa: E731
    reste, tris = list(range(len(pts))), []
    sens = 1 if sum(aire((0, 0), a, b) for a, b in zip(pts, pts[1:] + pts[:1])) > 0 else -1
    while len(reste) > 3:
        for n, j in enumerate(reste):
            i, k = reste[n - 1], reste[(n + 1) % len(reste)]
            tri = pts[i], pts[j], pts[k]
            if sens * aire(*tri) > 0 and not any(
                    all(sens * aire(a, b, pts[q]) >= 0 for a, b in zip(tri, tri[1:] + tri[:1])) for q in reste if q not in (i, j, k)):
                break
        tris.append((i, j, k))
        reste.pop(n)
    return [*tris, tuple(reste)]


def _forme(nom, morceaux):
    """b, et c (cylindre) ou g (maillage) quand ce n'est pas une boîte."""
    points = [(x, -y, z) for sommets, _ in morceaux for x, y, z in sommets]        # retour au repère du modèle
    boite = _union([(x, x, y, y, z, z) for x, y, z in points])
    d = dict(b=[_r(v) for v in boite])
    if len({tuple(map(_r, p)) for p in points}) == 8:
        return d
    bloc = next((b for b in (*M.ENVELOPPE, *M.MEUBLES, M.BALLON) if b.nom == nom), None)
    if isinstance(bloc, M.Cyl):
        return d | dict(c="z")
    if bloc is None and nom.startswith(("alim", "evac")):
        cotes = [boite[2 * i + 1] - boite[2 * i] for i in range(3)]
        # diamètre : le côté vertical ; l'axe, l'autre côté que lui
        return d | dict(c="x" if abs(cotes[1] - cotes[2]) < 0.05 else "y")
    p, t = [], []
    for sommets, faces in morceaux:
        base = len(p) // 3
        p += [_r(v) for x, y, z in sommets for v in (x, -y, z)]
        for f in faces:
            plat = len({_r(sommets[i][2]) for i in f}) == 1
            for tri in _oreilles([sommets[i][:2] for i in f]) if plat and len(f) > 4 else [(0, i, i + 1) for i in range(1, len(f) - 1)]:
                t += [base + f[i] for i in tri]              # le dehors reste dehors : three.js retourne y une seconde fois
    return d | dict(g=dict(p=p, t=t))


def _coque(b, vers, etages, dessus):
    """Un caisson creux, ouvert du côté `vers` (« sud » ou « ouest »), avec ses séparations aux hauteurs `etages`."""
    e, (x0, x1, y0, y1, z0, z1) = M.EP_METOD, E.bornes(b)
    if vers == "sud":
        cotes = [(x0, x0 + e, y0, y1, z0, z1), (x1 - e, x1, y0, y1, z0, z1), (x0 + e, x1 - e, y0, y0 + 0.5, z0, z1)]
        dedans = (x0 + e, x1 - e, y0 + 0.5, y1)
    else:
        cotes = [(x0, x1, y0, y0 + e, z0, z1), (x0, x1, y1 - e, y1, z0, z1), (x1 - 0.5, x1, y0 + e, y1 - e, z0, z1)]
        dedans = (x0, x1 - 0.5, y0 + e, y1 - e)
    plats = [(z0, z0 + e), *((z - e / 2, z + e / 2) for z in etages), *([(z1 - e, z1)] if dessus else [])]
    return cotes + [(*dedans, a, h) for a, h in plats]


def _bac(b):
    """Le bac d'un tiroir, derrière sa façade : indicatif, sa hauteur et sa profondeur ne viennent pas du modèle."""
    ep, jeu, x0, x1, y0, y1 = 1.2, 3, b.x0, b.x1, b.y0, b.y1
    if b.role == "facade_col":
        fond = (x1, x1 + M.P_CAISSON - 10, y0 + jeu, y1 - jeu)
    elif b.nom.startswith("tiroir_banquette"):
        fond = (x0 + jeu, x1 - jeu, y1, y1 + 30)
    else:
        fond = (x0 + jeu, x1 - jeu, y0 - M.P_CAISSON + 10, y0)
    x0, x1, y0, y1 = fond
    z0 = b.z0 + jeu
    z1 = z0 + min(15, b.z1 - b.z0 - 2 * jeu)
    return [(*fond, z0, z0 + ep), (x0, x0 + ep, y0, y1, z0, z1), (x1 - ep, x1, y0, y1, z0, z1),
            (x0, x1, y0, y0 + ep, z0, z1), (x0, x1, y1 - ep, y1, z0, z1)]


def _etages(code):
    return {"b2": [next(b.z1 for b in M.MEUBLES if b.nom == "facade_b2_2")], "c1": [M.LV_Z0, M.MO_Z0, M.MO_Z1], "c2": [M.FRIGO_Z1]}.get(
        code, [M.HAUT_JOINT] if code.startswith("h") else [])


@cache
def _planches():
    """Tous les volumes, chacun avec le nom de son élément."""
    sortie, faits = [], set()

    def ajouter(objet, m=None, **d):
        nom, mur = E.element(objet)
        p = dict(n=nom, m=m or matiere(objet)) | d
        role = objet.partition("__")[0]
        if mur:
            p["v"] = mur
        if role in ("alim", "evac"):
            p |= dict(l="eau", m="eau" if role == "alim" else "evacuation")
        if role == "plafond":
            p["l"] = "plafond"
        sortie.append(p)

    par_nom = {b.nom: b for b in M.MEUBLES}
    for k, mobile in enumerate(E.mobiles()):
        for objet, boite in mobile.boites:
            faits.add(objet)
            ajouter(objet, b=[_r(v) for v in boite], k=k)
        bloc = par_nom.get(mobile.boites[0][0].partition("__")[2])
        if bloc and getattr(bloc, "poignee", "") == "tiroir" and not mobile.axe:
            for boite in _bac(bloc):
                ajouter(mobile.boites[0][0], "caisson", b=[_r(v) for v in boite], k=k)
        if bloc and bloc.role == "four":              # le bandeau des commandes, au-dessus de la porte
            haut = mobile.boites[0][1][5]
            ajouter(mobile.boites[0][0], b=[*map(_r, E.bornes(bloc)[:4]), _r(haut), _r(bloc.z1)])
    for objet, morceaux in volumes():
        nom = objet.partition("__")[2]
        if objet in faits:
            continue
        if m := re.fullmatch(r"caisson_(\w\d)", nom):
            code, bloc = m[1], par_nom[nom]
            for boite in _coque(bloc, "ouest" if code[0] == "c" else "sud", _etages(code), dessus=code[0] != "b"):
                ajouter(objet, "caisson" if code[0] == "b" else None, b=[_r(v) for v in boite])
        else:
            ajouter(objet, **_forme(nom, morceaux))
    for objet, *boite in complements():
        if objet not in faits and not objet.startswith("ext_"):
            ajouter(objet, b=[_r(v) for v in boite])
    for nom, d in formes.DECOR.items():               # le volume simple d'un objet posé : son emprise, une boîte par partie
        for m, quoi in d.formes():
            boite = _place(quoi) if isinstance(quoi, tuple) else emprise(quoi)
            sortie.append(dict(n=nom, m=m or "bois_clair", b=[_r(v) for v in boite]))
    # électricité : un cube au point du modèle
    for rep, x, y, z, *_ in M.PRISES:
        sortie.append(dict(n=f"Prise {rep}", m="prise", l="electricite", b=[x - 4, x + 4, y - 4, y + 4, z - 4, z + 4]))
    for rep, _, x, y, z, *_ in M.INTERRUPTEURS:
        sortie.append(dict(n=f"Interrupteur {rep}", m="interrupteur", l="electricite", b=[x - 4, x + 4, y - 4, y + 4, z - 4, z + 4]))
    return tuple(sortie)


def _place(quoi):
    """L'emprise d'un modèle libre posé."""
    modele, place = quoi
    b, p, e = boite_modele(modele, tuple(map(tuple, place.get("r", ())))), place["p"], place["e"]
    return [p[i // 2] + e * v for i, v in enumerate(b)]


def _ronds(v):
    """Les nombres d'une description, au centième."""
    if isinstance(v, dict):
        return {k: _ronds(x) for k, x in v.items()}
    return [_ronds(x) for x in v] if isinstance(v, (list, tuple)) else _r(v) if isinstance(v, float) else v


@cache
def _formes():
    """(formes, dessins) : ce qui remplace à l'écran les volumes simples de même nom."""
    liste, dessins = [], {}
    for nom, f in [*formes.ELEMENTS.items(), *((n, d.formes) for n, d in formes.DECOR.items())]:
        for i, (matiere, quoi) in enumerate(f()):
            if isinstance(quoi, tuple):
                modele, place = quoi
                dessins[modele] = {"u": f"modeles/{modele}.json"}
                liste.append(dict(n=nom, o=modele) | _ronds(place) | dict(e=round(place["e"], 4)))
            else:
                dessins[f"{nom} {i}"] = _ronds(quoi)
                liste.append(dict(n=nom, o=f"{nom} {i}", m=matiere))
    return liste, dessins


def _contenus():
    """Élément -> ce qu'il range : le texte de son bloc ; sinon, celui du meuble dans modele.CONTENU."""
    sortie = {}
    for b in (*M.MEUBLES, *M.ENVELOPPE):
        nom = E.element(f"{b.role}__{b.nom}")[0]
        lignes = sortie.setdefault(nom, [])
        if getattr(b, "contenu", ""):
            lignes.append(f"Contenu : {b.contenu}.")
        else:
            # ni une plinthe, ni une tablette vide : le contenu du meuble est sur son caisson
            zone = b.role not in ("socle", "etagere") and next(((i, t) for i, t, motif, *_ in zones.MEUBLES_PLAN if re.fullmatch(motif, b.nom)), None)
            # une façade sans contenu écrit (four, frigo) ne reprend pas celui de tout le meuble
            if zone and nom not in E._facades().values():
                lignes += [f"{m} : {c}." for m, c in zones._lignes_contenu(*zone)]
    return {n: list(dict.fromkeys(ls)) for n, ls in sortie.items()}


def _fiches():
    """Ce qu'on lit en touchant un élément : ses mesures d'abord, puis son contenu et ce qu'il faut savoir."""
    boites, contenus = {}, _contenus()
    facades = {m.nom: m.boites[0][1] for m in E.mobiles()}
    for p in _planches():
        boites.setdefault(p["n"], []).append(p["b"])
    fiches = {}
    for nom, bs in boites.items():
        e = dict(zip(("x0", "x1", "y0", "y1", "z0", "z1"), facades.get(nom) or _union(bs)))
        fiches[nom] = [cotes_meuble(e) + " cm", *contenus.get(nom, [])]
    p = M.PORTE
    fiches["Porte du cellier"] = [f"Deux portes de {cote(p['l'])} × {cote(p['h'])}, épaisseur {cote(p['ep'])} cm",
                                  f"Ouverte, elle laisse {cote(M.PASSAGE_CELLIER)}. La première roule d'abord seule, puis entraîne la "
                                  "seconde ; ici, elles partent ensemble.", reprise.texte_porte()]
    fiches["Petit mur du cellier"].append(f"Avec la poche et la joue : {cote(M.EP_MUR_CELLIER)} d'épaisseur. "
                                          f"Il finit au ras du plan de B6 et des étagères, à {cote(M.LIGNE_CELLIER)} du mur du fond.")
    for m in E.mobiles():
        bloc = next((b for b in M.MEUBLES if m.boites[0][0] == f"{b.role}__{b.nom}"), None)
        if bloc and getattr(bloc, "poignee", "") == "tiroir" and not m.axe:
            if not bloc.nom.startswith("tiroir_banquette"):
                fiches[m.nom].append(f"Course de {E.COURSE_TIROIR} supposée ; le bac derrière la façade est indicatif.")
    tuyaux = {}
    for role, nom, points, z, r in M.RESEAUX:
        tuyaux.setdefault(E.element(f"{role}__{nom}_1")[0], []).append((z, r))
    for nom, troncons in tuyaux.items():
        z, r = min(troncons)
        fiches[nom][0] = f"Ø {cote(2 * r)}, au plus bas à {z} du sol"
    for nom, sol in (("Sol, parquet", M.SOL_PARQUET), ("Sol, ciment", M.SOL_CIMENT), ("Sol du WC", M.WC)):
        fiches[nom][0] = f"{cote(aire(sol) / 1e4)} m²"
    for rep, x, y, z, n, circuit, usage, ou in M.PRISES:
        fiches[f"Prise {rep}"] = [f"{n} prise{'s' if n > 1 else ''}, à {z} du sol", f"{usage[0].upper()}{usage[1:]} : {ou}.",
                                  f"Circuit : {circuit}."]
    lumieres = {r: nom for r, nom, *_ in M.LUMIERES}
    for rep, nom, x, y, z, ou, touches in M.INTERRUPTEURS:
        fiches[f"Interrupteur {rep}"] = [f"{nom}, à {z} du sol", f"{ou}.",
                                         *(f"{t + ' : ' if t else ''}{lumieres[li]} ({li}), {q}." for t, li, q in touches)]
    lv = M.LV
    fiches["C1, lave-vaisselle"].append(f"{lv['ref']} : {cote(lv['l'])} × {cote(lv['p'])}, h {cote(lv['h'])}.")
    for nom in ("C1, lave-vaisselle", "C1, micro-ondes", "C2, réfrigérateur", "B2, four"):
        fiches[nom].append("Mesures de la façade. L'intérieur de l'appareil n'est pas dessiné.")
    for nom, (_, phrase) in formes.HORS_VOLUME.items():
        fiches[nom].append(phrase)
    for nom in formes.DECOR:
        fiches[nom].append("Décoration, indicative.")
    for nom, lignes in fiches.items():
        if nom.startswith("C1, "):
            lignes.append(reprise.texte())
    return fiches


def _mobile(m, rang):
    d = dict(n=m.nom)
    if m.axe:
        d |= dict(tour=m.axe, pivot=[_r(v) for v in m.pivot], angle=m.angle)
    else:
        d["course"] = [_r(v) for v in m.course]
    if m.dans:
        d["dans"] = rang[id(m.dans)]
    return d


def _ouverts(mobiles, genes):
    """Ce que « Ouvrir » ouvre : tout ce qui s'ouvre ensemble, dans l'ordre du modèle."""
    gardes = []
    for i, m in enumerate(mobiles):
        if not m.dans and not any((i, j) in genes or (j, i) in genes for j in gardes):
            gardes.append(i)
    return list(dict.fromkeys(mobiles[i].nom for i in gardes))


def donnees() -> dict:
    mobiles, c1 = E.mobiles(), next(b for b in M.MEUBLES if b.nom == "caisson_c1")
    rang = {id(m): i for i, m in enumerate(mobiles)}
    chef = [rang[id(m.dans)] if m.dans else i for i, m in enumerate(mobiles)]
    genes = sorted({(chef[a], chef[b]) for a, b in E.conflits()})
    marque = dict(n="C1, caisson", t=reprise.MARQUE, p=[M.COL_X - 2, (c1.y0 + c1.y1) / 2, M.COL_Z1 - 14])
    essai = dict(n="Porte du cellier", t=reprise.MARQUE_PORTE, p=[M.X_CLOISON - 2, (M.BAIE_Y0 + M.BAIE_Y1) / 2, M.H_LINTEAU + 12])
    planches = _planches()
    return dict(matieres={k: MATIERES[k] for k in sorted({x["m"] for x in (*planches, *_formes()[0]) if "m" in x})}, depart=DEPART, ouverts=_ouverts(mobiles, genes),
                couches=[dict(id=i, voile=v) for i, _, v in COUCHES],
                modele=dict(formes=_formes()[0], dessins=_formes()[1], planches=planches, mobiles=[_mobile(m, rang) for m in mobiles], genes=genes, fiches=_fiches(),
                            marques=[marque, essai]))


def vue() -> Vue:
    barre = ('<label>Murs <select data-3d="murs"><option value="auto">effacés devant</option>'
             '<option value="tous">tous</option><option value="aucun">aucun</option></select></label>'
             + "".join(f'<label><input type="checkbox" data-couche="{i}">{nom}</label>' for i, nom, _ in COUCHES)
             + '<button type="button" class="btn" data-3d="marques" aria-pressed="true" hidden>Étiquettes</button>')
    actions = ('<div class="v3d-actions"><button type="button" class="btn" data-3d="viser" hidden>Zoomer dessus</button>'
               '<button type="button" class="btn" data-3d="masquer" hidden>Masquer</button>'
               '<button type="button" class="btn" data-3d="remontrer" hidden>Tout remontrer</button></div>')
    return onglet_3d("La cuisine en 3D", donnees(), barre=barre, choix="Élément", actions=actions,
                     consigne="Touchez un élément pour voir son nom, ses mesures et son contenu.",
                     note=" Deux ouvertures qui se gênent ne restent pas ouvertes ensemble.")
