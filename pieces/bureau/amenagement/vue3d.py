"""Onglet 3D de la chambre-bureau : murs, meubles de P1 (leurs fiches, dans meubles/) et tout ce qui s'ouvre, pour la visionneuse
commune (commun/visionneuse.js).

Indicatif, pour qu'on puisse ouvrir et regarder dedans : l'intérieur de l'armoire et du coffre, les poignées, la couette, la chaise,
la valise. La porte rabattue contre le mur est un volume à part, dans sa couche : la visionneuse n'ouvre une porte qu'à un angle.
"""
from functools import cache

from commun.meuble import cote
from commun.meuble_pages import onglet_3d
from commun.modele import Vue
from meubles import armoire_bureau as armoire
from meubles import lit_bureau as lit
from pieces.bureau import piece as M
from pieces.bureau.amenagement import degagements as D
from pieces.bureau.amenagement import elements as E
from pieces.bureau.amenagement import p1, rangements

MATIERES = {   # une couleur, ou [couleur, opacité] ; aucune n'est un choix de finition
    "mur": "#ECE7DD", "sol": "#C9AE8A", "plafond": "#F6F4EF", "porte": "#F4F2EC", "essai": ["#C8412C", 0.4], "place": ["#2E8B57", 0.45],
    "verre": ["#BFD9E6", 0.35], "bois": "#B7834B", "noir": "#26262A", "meuble": "#E3DDD0", "dedans": "#D2CABB", "sommier": "#8FA3AE",
    "matelas": "#F7F5F0", "couette": "#A9C0CC", "acier": "#8E9399", "chaise": "#6F7F8A", "valise": "#7A5C46",
}
DEPART = {"az": 2.25, "el": 0.75}         # depuis le sud-ouest : le bureau, l'armoire et la porte
EP = 1.8                                  # indicatif : panneaux de l'armoire et du coffre
A_FOND, PLACE = "Porte ouverte à fond, essai", "Place de la chaise reculée"


def _r(v):
    return round(v, 2) + 0.0              # + 0.0 : pas de « -0.0 »


def _union(boites):
    return tuple(f(b[i] for b in boites) for i, f in enumerate((min, max) * 3))


def _creux(boite, ouvert):
    """Une boîte creuse, sans la face `ouvert` : « devant » (vers le sud) ou « dessus »."""
    x0, x1, y0, y1, z0, z1 = boite
    e = EP
    faces = [(x0, x0 + e, y0, y1, z0, z1), (x1 - e, x1, y0, y1, z0, z1), (x0 + e, x1 - e, y0, y0 + e, z0, z1),
             (x0 + e, x1 - e, y0 + e, y1, z0, z0 + e)]
    return faces + [(x0 + e, x1 - e, y0 + e, y1, z1 - e, z1) if ouvert == "devant" else (x0 + e, x1 - e, y1 - e, y1, z0 + e, z1)]


@cache
def _planches():
    """Tous les volumes, chacun avec le nom de son élément."""
    sortie = []

    def ajouter(nom, matiere, boite, mur=None, **d):
        sortie.append(dict(n=nom, m=matiere, b=[_r(v) for v in boite]) | ({"v": mur} if mur else {}) | d)

    ep, de = M.EP, M.DECROCHE
    for x0, y0, x1, y1 in ((0, 0, M.L, M.P), (de["x"], de["y0"], 0, de["y1"]), (de["x_sud"], de["y1"], 0, M.P)):
        ajouter("Sol", "sol", (x0, x1, y0, y1, -2, 0))
    ajouter("Plafond", "plafond", (de["x"] - ep["o"], M.L + ep["e"], -ep["n"], M.P + ep["s"], M.H, M.H + 2), l="plafond")
    for nom, mur, boite in E.enveloppe():
        ajouter(nom, "mur", boite, mur)

    ms = E.mobiles()
    rang = {m.nom: i for i, m in enumerate(ms)}
    matieres = {"façade": "meuble"}
    for m in ms:
        for quoi, boite in m.boites:
            ajouter(m.nom, matieres.get(quoi, quoi), boite, E.OUEST if m.nom.startswith("Fenêtre") else None, k=rang[m.nom])
    # poignées de l'armoire, de part et d'autre du joint
    a = p1.ARMOIRE
    joint = a["x0"] + a["portes"][0]
    for nom, x in zip((f"Armoire, porte de {k}" for k in armoire.PORTES), (joint - 4, joint + 3), strict=True):
        ajouter(nom, "noir", (x, x + 1, a["y1"], a["y1"] + 2, 95, 119), k=rang[nom])

    for m in E.meubles():
        for p in m.fiche.planches:
            if p.mobile or p.nom in ("sommier", "matelas"):
                continue
            boite = m.boite(p)
            if m.cle == "armoire":
                for b in _creux(boite, "devant"):
                    ajouter("Armoire, intérieur", "meuble", b)
                x0, x1, y0, y1, *_ = boite
                ajouter("Armoire, intérieur", "dedans", (x0 + EP, x1 - EP, y0 + EP, y1 - 1, 180, 180 + EP))
                for x in ((x0 * 3 + x1) / 4, (x0 + x1 * 3) / 4):      # tringles de face : du fond vers la porte
                    ajouter("Armoire, intérieur", "acier", (x - 1, x + 1, y0 + EP, y1 - 1, 172, 174), c="y")
            elif m.cle == "lit":
                for b in _creux(boite, "dessus"):
                    ajouter("Lit, coffre", "meuble", b)
            else:
                ajouter(m.nom, "noir" if p.piece.startswith("Pied") else "bois", boite)

    # posé dessus ou au sol : indicatif
    pose, r, o, k = p1.POSES["lit"], lit.COUETTE, lit.OREILLER, rang[E.COFFRE]
    ajouter(E.COFFRE, "couette", pose.boite((r["bas"], lit.P - r["retrait"]), (r["retrait"], lit.L - r["retrait"]), (lit.Z1, lit.Z1 + 4)), k=k)
    demi = lit.L / 2
    for y in (o["bord"], demi + o["bord"] / 2):
        ajouter(E.COFFRE, "matelas", pose.boite((o["tete"], o["tete"] + o["p"]), (y, y + demi - 1.5 * o["bord"]), (lit.Z1, lit.Z1 + o["h"])), k=k)
    for b in E.chaise():
        ajouter("Chaise", "chaise", b)
    long_, prof = rangements.VALISE
    x0, y0 = M.DECROCHE["x"] + 4, M.DECROCHE["y0"] + 22
    ajouter("Valise", "valise", (x0, x0 + prof, y0, y0 + long_, 0, 25))

    x0, y0, x1, y1 = D.place_chaise(p1.BUREAU)
    ajouter(PLACE, "place", (x0, x1, y0, y1, 0, 0.6), l="chaise")
    ajouter(A_FOND, "essai", E.porte_a_fond(), l="porte")
    return tuple(sortie)


def _fiches():
    """Ce qu'on lit en touchant un élément : ses mesures d'abord, puis ce qu'il faut savoir."""
    n, boites = D.n, {}
    for p in _planches():
        boites.setdefault(p["n"], []).append(p["b"])
    facades = {m.nom: _union([b for _, b in m.boites]) for m in E.mobiles()}

    def dims(nom):
        x0, x1, y0, y1, z0, z1 = facades.get(nom) or _union(boites[nom])
        return f"{n(x1 - x0)} (est-ouest) × {n(y1 - y0)} (nord-sud), h {n(z1 - z0)} cm"
    fiches = {nom: [dims(nom)] for nom in boites}
    m, w, fe = D.MESURES, D.largeur_porte(), M.FENETRE
    fiches["Sol"] = [f"{f'{M.SURFACE:.2f}'.replace('.', ',')} m²", "Revêtement non relevé."]
    fiches["Plafond"] = [f"À {n(M.H)} du sol, supposé."]
    fiches[E.PORTE] = [f"Largeur {n(w)}, hauteur {n(M.H_PORTE)} cm", f"Supposées : la page de l'entrée dit {n(D.largeur_porte_entree())} de large. "
                       f"Ouverte à 90°, elle laisse {n(m['porte_fond'])} jusqu'au lit."]
    fiches[A_FOND] = [f"Largeur {n(w)} cm, contre le mur est", f"Essai : il resterait {n(p1.TETE['y0'] - M.PORTE['b'] - w)} avant la tablette. "
                      "Charnières, poignée et interrupteur à regarder sur place."]
    fiches[PLACE] = [f"{n(p1.LARGEUR_CHAISE)} × {n(p1.RECUL)} cm", f"Il reste {n(m['chaise_porte'])} jusqu'à la porte ouverte et {n(m['chaise_fond'])} jusqu'au lit."]
    for k in ("nord", "sud"):
        fiches[f"Fenêtre, battant {k}"] = [f"{n((fe['y1'] - fe['y0']) / 2)} de large, de {n(fe['allege'])} à {n(fe['linteau'])} du sol",
                                           "Type d'ouverture et hauteurs non relevés : deux battants vers l'intérieur supposés, le cas le plus gênant."]
    etats = {x.cle: f"{x.fiche.etat[0].upper()}{x.fiche.etat[1:]}." for x in E.meubles()}
    fiches["Bureau"].append(etats["bureau"])
    fiches["Tête de lit-tablette"].append(etats["tete"])
    fiches["Armoire, intérieur"] += [etats["armoire"], "L'aménagement intérieur est indicatif."]
    for l in armoire.PORTES:              # noqa: E741
        fiches[f"Armoire, porte de {l}"].append("Poignée indicative.")
    fiches["Lit, coffre"] = [f"{n(lit.P)} × {n(lit.L)}, h {n(lit.COFFRE)} cm", etats["lit"], "Dessiné sans le cadre ; panneaux indicatifs."]
    fiches[E.COFFRE] = [f"{n(lit.P)} × {n(lit.L)} cm, dessus du matelas à {n(lit.Z1)}",
                        f"Se lève depuis le grand côté libre, de {cote(lit.ANGLE)}° : côté et angle supposés. Couette et oreillers indicatifs."]
    fiches["Chaise"].append("Cotes types, hauteurs indicatives.")
    fiches["Valise"].append("Indicatif : la place d'une valise ouverte au pied du lit.")
    return fiches


def donnees() -> dict:
    ms, planches = E.mobiles(), _planches()
    genes = E.conflits()
    ouverts = []
    for i in range(len(ms)):
        if not any((j, i) in genes for j in ouverts):
            ouverts.append(i)
    return dict(matieres={k: MATIERES[k] for k in sorted({p["m"] for p in planches})}, depart=DEPART, ouverts=[ms[i].nom for i in ouverts],
                couches=[dict(id=k, voile=False) for k in ("plafond", "chaise", "porte")],
                modele=dict(planches=planches, genes=genes, fiches=_fiches(),
                            mobiles=[dict(n=m.nom, tour=m.axe, pivot=[_r(v) for v in m.pivot], angle=m.angle) for m in ms]))


def vue() -> Vue:
    barre = ('<label>Murs <select data-3d="murs"><option value="auto">effacés devant</option>'
             '<option value="tous">tous</option><option value="aucun">aucun</option></select></label>'
             + "".join(f'<label><input type="checkbox" data-couche="{k}">{nom}</label>' for k, nom in
                       (("plafond", "Plafond"), ("chaise", "Chaise reculée"), ("porte", "Porte à fond"))))
    actions = ('<div class="v3d-actions"><button type="button" class="btn" data-3d="viser" hidden>Zoomer dessus</button>'
               '<button type="button" class="btn" data-3d="masquer" hidden>Masquer</button>'
               '<button type="button" class="btn" data-3d="remontrer" hidden>Tout remontrer</button></div>')
    return onglet_3d("La chambre-bureau en 3D", donnees(), barre=barre, choix="Élément", actions=actions,
                     consigne="Touchez un élément pour voir son nom et ses mesures.",
                     note=" Les couleurs ne sont pas un choix de finition. « Porte à fond » montre en rouge la porte rabattue contre le mur est.")
