"""Vues de la page d'un meuble (commun/meuble.py) : 3D, Contrôles, tableau de débit, plan de découpe, achats.

Les textes propres au meuble restent dans sa fiche ; ici, ce que toute fiche donne sans rien écrire."""
import json
from html import escape

from commun.blocs import Achat, SectionAchats, euros, note_source, vue_lecture
from commun.blocs_construction import Calepin, Colonne, calepinage, tableau_debit
from commun.meuble import MATIERES, Coulissante, Porte, cote, cote_juste, pieces
from commun.meuble_controles import NIVEAUX, conflits
from commun.meuble_dessins import decoupe_svg
from commun.modele import Element, Vue


def lien(url, texte):
    return f'<a href="{escape(url)}">{escape(texte)}</a>' if url else escape(texte)


def lettre(n):
    return ["zéro", "une", "deux", "trois", "quatre", "cinq", "six", "sept", "huit"][n] if n < 9 else str(n)


# ------------------------------------------------------------------ 3D
def _modele(m, prix):
    """Ce que la visionneuse lit : les planches et les ouvertures, en cm, dans le repère du meuble."""
    reps = {p["planche"]: p["rep"] for p in pieces(m)}
    rang = {x.nom: i for i, x in enumerate(m.mobiles)}
    planches = []
    for p in m.planches:
        d = dict(n=p.nom, b=[round(v, 2) for axe in p.bornes for v in axe], m=m.matiere(p), o=p.ou)
        if p.morceaux:
            d["s"] = [[round(v, 2) for axe in b for v in axe] for b in p.morceaux]
        if p.forme == "cyl_y":
            d["c"] = "y"
        if p.nom in reps:
            d["r"] = reps[p.nom]
            d["d"] = " × ".join(cote_juste(v) for v in p.dims)
            d["q"] = m.panneaux[m.cle_panneau(p)]["court"]
        if p.angle:
            d["a"] = p.angle
        if p.mobile:
            d["k"] = rang[p.mobile]
        planches.append(d)
    mobiles = [dict(n=x.nom, axe=[round(x.x, 2), round(x.y, 2)], sens=x.sens) if isinstance(x, Porte)
               else dict(n=x.nom, course=[0, x.course] if isinstance(x, Coulissante) else x.course) for x in m.mobiles]
    for d, x in zip(mobiles, m.mobiles):
        if getattr(x, "derriere", ""):
            d["apres"] = rang[x.derriere]                  # la porte à ouvrir d'abord
        if isinstance(x, Porte) and x.angle < 90:
            d["angle"] = x.sens * x.angle                  # une porte arrêtée avant 90° ne s'ouvre pas plus loin
    return dict(prix=prix, planches=planches, mobiles=mobiles, genes=[[rang[a], rang[b]] for a, b in conflits(m)])


def onglet_3d(titre, donnees, barre="", tete="", choix="Pièce", consigne="Touchez une planche pour voir son nom et ses mesures.",
              actions="", note=""):
    """L'onglet 3D, pour un meuble comme pour une pièce : `donnees` pour commun/visionneuse.js (sa tête en dit le format),
    `barre` et `actions` : les commandes en plus, en bas de la scène et dans la fiche ; `note` : une phrase en plus à la
    fin. commun/visionneuse.js et three.js ne se chargent qu'à l'ouverture de l'onglet."""
    # « </script> » dans un nom fermerait la balise : le chevron passe en échappement JSON
    texte = json.dumps(donnees, ensure_ascii=False, separators=(",", ":")).replace("<", chr(92) + "u003c")
    scene = (f'<div class="v3d"><script type="application/json">{texte}</script>'
             '<p class="v3d-etat" role="status">Chargement de la 3D…</p>'
             '<div class="v3d-barre" hidden><button type="button" class="btn" data-3d="ouvrir" aria-pressed="false">Ouvrir</button>'
             f'{barre}</div></div>')
    fiche = (f'{tete}<label class="v3d-choix">{choix}<select data-3d="piece"></select></label>'
             f'<div data-3d="info" role="status"><p>{consigne}</p></div>'
             f'<button type="button" class="btn" data-3d="mobile" hidden></button>{actions}'
             '<p class="remarque">Glisser pour tourner, pincer ou molette pour zoomer. Au clavier : flèches, + et -.'
             f' Cotes en centimètres.{note}</p>')
    return Vue("3d", [Element(k="", nom="3D", titre=titre, scene=scene, fiche=fiche)], outils=("zoom",))


def vue_3d(m, titre, prix="", ouverts=()):
    """`prix` : le texte affiché dans la fiche ; `ouverts` : ce que « Ouvrir » ouvre."""
    donnees = dict(matieres={k: v[0][0] for k, v in MATIERES.items()}, ouverts=list(ouverts),
                   modele=_modele(m, prix))
    return onglet_3d(titre, donnees, tete='<p class="cotes" data-3d="prix"></p>',
                     barre='<label>Éclater <input type="range" min="0" max="100" value="0" data-3d="eclater"></label>')


# ------------------------------------------------------------------ Contrôles
def vue_controles(m, alertes, depuis="les mêmes planches que les plans"):
    """`m` : un meuble, ou tout objet qui a un `nom` et des `cotes` (une pièce) ; `depuis` : d'où vient le calcul."""
    n = {k: sum(a.niveau == k for a in alertes) for k in NIVEAUX}
    corps = [f'<p class="chapo">{escape(m.nom)} : {n["bloquant"]} point{"s" if n["bloquant"] > 1 else ""} '
             f'bloquant{"s" if n["bloquant"] > 1 else ""}, {n["verifier"]} à vérifier sur place, '
             f'{n["conseil"]} conseil{"s" if n["conseil"] > 1 else ""}. '
             f"Calculé à chaque construction de la page, depuis {escape(depuis)}.</p>"]
    for k, nom in NIVEAUX.items():
        lignes = []
        for a in (a for a in alertes if a.niveau == k):
            sources = ", ".join(lien(u, t) for t, u in dict.fromkeys(a.sources))
            lignes.append(f"<li><b>{escape(a.titre)}</b><br>{escape(a.detail)}"
                          + (f"<small>Sources : {sources}</small>" if sources else "") + "</li>")
        if lignes:
            corps.append(f'<h2>{nom}</h2><ul class="liste alertes {k}">{"".join(lignes)}</ul>')
    if m.cotes:
        lignes = "".join(f"<tr><td>{escape(c.nom)}{' (critique)' if c.critique else ''}</td>"
                         f'<td class="num">{escape(cote_juste(c.valeur))}</td>'
                         f"<td>{c.origine}</td><td>{lien(c.url, c.detail)}</td></tr>" for c in m.cotes)
        corps.append('<h2>D\'où viennent les cotes</h2><div class="defile"><table><thead><tr><th>Cote</th><th>Valeur</th>'
                     f"<th>Origine</th><th>Détail</th></tr></thead><tbody>{lignes}</tbody></table></div>")
    corps.append(note_source("Ces contrôles aident à éviter les erreurs ; ils ne remplacent ni un mètre sur place, ni la "
                             "notice des charnières et des coulisses achetées."))
    return vue_lecture("controles", "".join(corps))


# ------------------------------------------------------------------ Découpe
COLONNES = (Colonne("Rep.", "repere"), Colonne("Pièce"), Colonne("L × l", "cote"), Colonne("Ép.", "cote"),
            Colonne("Qté", "nombre"), Colonne("Matière", "detail"), Colonne("Où", "detail"), Colonne("Note", "note"))


def tableau(m, ch, lignes_debit):
    lignes = [(d["rep"], d["nom"], f"{cote(d['L'])} × {cote(d['l'])}", cote(d["ep"]), d["n"],
               m.panneaux[d["panneau"]]["court"], ", ".join(d["ous"]), d["note"]) for d in lignes_debit]
    legende = " ".join(f"{lettre} : {nom[0].lower() + nom[1:]}." for lettre, nom in m.groupes.values())
    return tableau_debit(COLONNES, lignes, titre="Débit et découpe", sous_titre=(
        "Cotes finies en cm, longueur dans le sens du fil (ou de la longueur de la tablette) × largeur. "
        f"{len(ch['ps'])} pièces, {len(lignes)} repères. {legende}"))


def plans_de_decoupe(m, ch):
    sortie = []
    for cle, pans in ch["cal"].items():
        panneaux = [decoupe_svg(m, cle, pa, n + 1) for n, pa in enumerate(pans)]
        sortie.append(calepinage([Calepin(t, s) for t, s in panneaux], titre=f"{m.panneaux[cle]['nom']} × {len(pans)}"))
    return "".join(sortie)


# ------------------------------------------------------------------ Achats
def _note_achat(li):
    if li["unite"] == "m²":
        calcul = f"{cote(li['q'], 1)} m² × {euros(li['pu'])} le m²"
    else:
        calcul = f"{li['q']} × {euros(li['pu'])}"
    source = ""
    if li["url"]:
        source = f', <a href="{escape(li["url"])}">{"fiche" if li["statut"] == "relevé" else "repère"}</a>'
    return f"{escape(li['note'])}<br>{li['statut']}, {calcul}{source}"


def sections_achats(m, ch):
    """Un tableau par magasin, dans l'ordre des magasins ; les panneaux d'abord."""
    mags = list(m.magasins)
    lignes = sorted(ch["lignes"], key=lambda li: (mags.index(li["mag"]), not li["panneau"]))
    return [SectionAchats(m.magasins[k]["nom"], [Achat(li["poste"], li["ref"], li["q"], li["pu"], note=_note_achat(li))
                                                 for li in lignes if li["mag"] == k])
            for k in mags if any(li["mag"] == k for li in lignes)]
