"""Enveloppe commune des pages de site/ : en-tête, menu, barre, onglets, une section par vue, fiche et outils.

Le balisage suit la maquette validée (plans/maquette/app.html : rail(), barre(), fiche(), outilsZoom, outilMesure,
ICONES). La maquette dessinait une seule vue à la fois ; ici la page est statique et contient toutes les vues, et
commun/site.js n'en montre qu'une. Sans JavaScript (classe `sans-js` sur <html>), les sections se suivent.

Différences de noms avec la maquette : son `main.scene` devient `main.contenu`, et son `.stage` (la zone de dessin)
devient `.scene`.
"""
import dataclasses
import json
import posixpath
from collections.abc import Sequence
from html import escape

from commun.modele import LECTURE, NOMS_VUES, VUES, Document, Option, Site, Variante, Vue, vues_du_document

POLICES = ("https://fonts.googleapis.com/css2?family=Fira+Sans:wght@400;500;600;700"
           "&family=Fira+Sans+Condensed:wght@500;600;700&display=swap")

GENRE = {"amenagement": "Aménagement", "construction": "Construction"}

MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre")

ICONES = {
    "explication": '<path d="M5 6h14M5 11h14M5 16h9"/>',
    "plan": '<path d="M4 4h16v16H4zM4 12h5M14 4v5"/><path d="M9 12a5 5 0 0 1 5 5"/>',
    "coupes": '<path d="M3 12h18M7 8v8M17 8v8"/><path d="M7 8l-3 2M17 8l3 2"/>',
    "iso": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
    "3d": '<path d="M12 7l5 3v5l-5 3-5-3v-5zM12 13l5-3M12 13v5M12 13l-5-3"/><path d="M3 9a10 5 0 0 1 16-3l1.5 1.5M20.5 4v3.5H17"/>',
    "controles": '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "camera": '<path d="M4 8h3l2-2h6l2 2h3v11H4z"/><circle cx="12" cy="13.5" r="3.5"/>',
    "plans": '<path d="M4 20V4l16 16zM8 16.5v-4l4 4z"/>',
    "decoupe": '<path d="M4 5h16v14H4zM4 11h10M14 5v14M14 15h6"/>',
    "montage": '<path d="M4 7l2 2 3-4M4 16l2 2 3-4M13 7h7M13 16h7"/>',
    "projection": '<path d="M3 9h7v6H3zM10 11l11-6v14l-11-6"/><circle cx="6.5" cy="12" r="1.3"/>',
    "achats": '<path d="M3 5h3l2 11h10l2-8H7"/><circle cx="9.5" cy="19.5" r="1.2"/>'
              '<circle cx="17" cy="19.5" r="1.2"/>',
    "historique": '<circle cx="12" cy="12" r="8"/><path d="M12 7.5V12l3 2"/>',
    "accueil": '<path d="M4 11.5 12 4l8 7.5V20H4z"/><path d="M10 20v-5h4v5"/>',
    "cuisine": '<path d="M5 10h14v6a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3z"/>'
               '<path d="M3 10h18M9.5 7c0-1.2 1-1.3 1-2.5M14 7c0-1.2 1-1.3 1-2.5"/>',
    "sdb": '<path d="M3 12h18v2a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5z"/>'
           '<path d="M6 12V6.2A2.2 2.2 0 0 1 8.2 4c1 0 1.9.7 2.1 1.7M7 19l-1 2M17 19l1 2"/>',
    "entree": '<path d="M6.5 21V3.5h11V21M4 21h16M14 11.5v2"/>',
    "salon": '<path d="M5.5 11V8a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v3"/>'
             '<path d="M3 13a2 2 0 0 1 4 0v2h10v-2a2 2 0 0 1 4 0v5H3zM6 18v2M18 18v2"/>',
    "chambre": '<path d="M3 19V6M3 15h18v4M21 15v-2a3 3 0 0 0-3-3h-8v5M5.5 11.5h2"/>',
    "amenagement": '<path d="M4 4h16v16H4zM4 12h5M14 4v5"/><path d="M9 12a5 5 0 0 1 5 5"/>',
    "construction": '<path d="M5 4h14v14H5zM12 4v14M9.5 10v2.5M14.5 10v2.5M7 18v2.5M17 18v2.5"/>',
    "variante": '<circle cx="6" cy="5.5" r="2"/><circle cx="18" cy="5.5" r="2"/><circle cx="12" cy="18.5" r="2"/>'
                '<path d="M6 7.5V9a3 3 0 0 0 3 3h6a3 3 0 0 0 3-3V7.5M12 12v4.5"/>',
    "options": '<path d="M4 7h8M16 7h4M4 17h4M12 17h8"/><circle cx="14" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
    "reduire": '<path d="M4 5h16v14H4zM9.5 5v14M16 9.5 13.5 12l2.5 2.5"/>',
    "ouvrir": '<path d="M4 5h16v14H4zM9.5 5v14M13.5 9.5 16 12l-2.5 2.5"/>',
    "plus": '<path d="M12 5.5v13M5.5 12h13"/>',
    "moins": '<path d="M5.5 12h13"/>',
    "cadrer": '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>',
    "mesurer": '<path d="M3.5 15.5 15.5 3.5l5 5-12 12zM7.5 14.5 9 16M10.5 11.5 12 13M13.5 8.5 15 10"/>',
    "comparer": '<path d="M12 3v18M8.5 8.5 5 12l3.5 3.5M15.5 8.5 19 12l-3.5 3.5"/>',
    "fermer": '<path d="M6 6l12 12M18 6 6 18"/>',
}


def icone(k: str, classe: str = "") -> str:
    classes = f"ico {classe}" if classe else "ico"
    return f'<svg class="{classes}" viewBox="0 0 24 24" aria-hidden="true">{ICONES[k]}</svg>'


OUTILS_ZOOM = (
    '<div class="groupe">'
    f'<button type="button" data-z="0.7" aria-label="Zoomer" title="Zoomer">{icone("plus")}</button>'
    f'<button type="button" data-z="1.43" aria-label="Dézoomer" title="Dézoomer">{icone("moins")}</button>'
    f'<button type="button" data-z="0" aria-label="Recadrer" title="Recadrer">{icone("cadrer")}'
    '<span class="long">Recadrer</span></button></div>'
)
OUTIL_MESURE = (
    '<div class="groupe"><button type="button" class="b-mesure" aria-pressed="false" aria-label="Mesurer"'
    f' title="Mesurer une distance">{icone("mesurer")}<span class="long">Mesurer</span></button></div>'
)


def _e(texte) -> str:
    return escape(str(texte), quote=True)


def _json(donnees) -> str:
    """JSON à poser dans un <script> : « < » échappé, pour qu'aucun « </script> » ne ferme la balise."""
    return json.dumps(donnees, ensure_ascii=False).replace("<", "\\u003c")


def _date_longue(jjmmaaaa: str) -> str:
    j, m, a = jjmmaaaa.split("/")
    return f"{int(j)} {MOIS[int(m) - 1]} {a}"


# ------------------------------------------------------------------ adresses

def relatif(cible: str, depuis: str) -> str:
    """Chemin de `cible` vu depuis la page `depuis`, les deux relatifs à site/.

    Un chemin qui finit par « / » désigne un dossier, servi par son index.html."""
    dossier = posixpath.dirname(depuis) or "."
    chemin = posixpath.relpath(cible or ".", dossier)
    if cible == "" or cible.endswith("/"):
        return "./" if chemin == "." else chemin + "/"
    return chemin


def adresse(doc: Document, variante_id: str = "") -> str:
    """Adresse sous site/ : `<piece>/<doc>/` pour la première variante, `<piece>/<doc>/<id>.html` pour les autres."""
    ids = [v.id for v in doc.variantes]
    if variante_id and variante_id not in ids:
        raise ValueError(f"{doc.piece}/{doc.id} : variante « {variante_id} » inconnue")
    if not variante_id or variante_id == ids[0]:
        return f"{doc.piece}/{doc.id}/"
    return f"{doc.piece}/{doc.id}/{variante_id}.html"


def _historique(doc: Document) -> str:
    return f"{doc.piece}/{doc.id}/historique.html"


# ------------------------------------------------------------------ menu de gauche

def menu(site: Site, courant: tuple[str, str] | None, depuis: str) -> str:
    """Le menu des pièces et des documents, réduit par défaut ; le document `courant` porte aria-current. Pas de
    numéro de version ici : il ferait changer toutes les pages à chaque version d'un document."""
    arbre = []
    for p in site.pieces:
        ici = courant is not None and courant[0] == p.id
        docs = []
        for d in p.documents:
            genre = GENRE[d.type]
            titre = d.nom if d.nom == genre else f"{d.nom} ({genre.lower()})"
            actuel = ' aria-current="page"' if ici and courant[1] == d.id else ""
            docs.append(f'<li><a href="{_e(relatif(adresse(d), depuis))}" title="{_e(titre)}"{actuel}>'
                        f'{icone(d.type)}<span class="txt">{_e(d.nom)}</span></a></li>')
        arbre.append(
            f'<li><a class="piece{" ici" if ici else ""}" href="{_e(relatif(adresse(p.documents[0]), depuis))}"'
            f' title="{_e(p.nom)}">{icone(p.id if p.id in ICONES else "plan")}<span class="txt">{_e(p.nom)}</span>'
            f'</a><ul>{"".join(docs)}</ul></li>')
    journal = ' aria-current="page"' if depuis == "journal.html" else ""
    ici = ' aria-current="page"' if depuis == "suivi.html" else ""
    suivi = (f'<a href="{_e(relatif("suivi.html", depuis))}" title="Suivi et choix à faire"{ici}>'
             f'{icone("montage")}<span class="txt">Suivi et choix à faire</span></a>') if site.suivi else ""
    return (
        '<nav class="rail tapis" id="rail" aria-label="Pièces et documents">'
        f'<div class="rail-tete"><a class="rail-accueil" href="{_e(relatif("index.html", depuis))}"'
        f' title="Accueil : plan de l\'appartement">{icone("accueil")}<span class="txt">Plans de l\'appartement</span></a>'
        '<button type="button" class="rail-btn rail-reduire" id="b-rail" aria-expanded="false"'
        ' aria-label="Déplier le menu" title="Déplier le menu">'
        f'{icone("ouvrir", "si-reduit")}{icone("reduire", "si-deplie")}</button>'
        '<button type="button" class="rail-fermer">Fermer</button></div>'
        f'<ul class="arbre">{"".join(arbre)}</ul>'
        f'<div class="rail-pied">{suivi}<a href="{_e(relatif("journal.html", depuis))}" title="Journal des changements"{journal}>'
        f'{icone("historique")}<span class="txt">Journal des changements</span></a></div>'
        '</nav>'
    )


# ------------------------------------------------------------------ barre du haut

B_MAISON = (f'<button type="button" class="b-menu" id="b-maison" aria-label="Pièces et documents"'
            f' title="Pièces et documents">{icone("accueil")}</button>')


def _barre_document(piece, doc: Document, variante: Variante, vues: dict[str, Vue], depuis: str) -> str:
    if len(piece.documents) > 1:
        choix = "".join(f'<option value="{_e(relatif(adresse(d), depuis))}"{" selected" if d.id == doc.id else ""}>'
                        f'{_e(d.nom)}</option>' for d in piece.documents)
        titre_doc = f'<select class="nu" id="c-doc" aria-label="Document de la pièce">{choix}</select>'
    else:
        titre_doc = f'<span class="doc">{_e(doc.nom)}</span>'

    cases = ""
    if len(doc.variantes) > 1:
        choix = "".join(f'<option value="{_e(v.id)}"{" selected" if v.id == variante.id else ""}>{_e(v.nom)}</option>'
                        for v in doc.variantes)
        cases += (f'<label class="b-case" title="Variante">{icone("variante")}'
                  f'<select class="nu" id="c-variante" aria-label="Variante">{choix}</select></label>')
        cases += ('<button type="button" class="b-case" id="c-comp" aria-pressed="false"'
                  f' title="Comparer avec une autre variante">{icone("comparer")}<span class="lib">Comparer</span></button>')
    if len(doc.variantes) > 2:
        choix = "".join(f'<option value="{_e(v.id)}">{_e(v.nom)}</option>'
                        for v in doc.variantes if v.id != variante.id)
        cases += ('<label class="b-case b-avec" title="Variante comparée" hidden><span class="lib">avec</span>'
                  f'<select class="nu" id="c-autre" aria-label="Variante comparée">{choix}</select></label>')
    titre = "Historique de ce document"
    date = next((c.date for c in variante.changements if c.version == variante.version), None)
    if date:
        titre += f", dernière version le {_date_longue(date)}"
    cases += (f'<a class="b-case version" href="{_e(relatif(_historique(doc), depuis))}" title="{_e(titre)}">'
              f'{icone("historique")}<span class="num">{_e(variante.version)}</span></a>')

    onglets = []
    for i, k in enumerate(vues_du_document(doc.type, vues)):
        vue = vues[k]
        attrs = ' aria-current="page"' if i == 0 else ""
        if vue.elements:
            attrs = f' title="{_e(NOMS_VUES[k])}"' + attrs
        else:
            attrs = f' title="{_e(vue.vide)}" aria-disabled="true"' + attrs
        onglets.append(f'<a href="#{k}" data-vue="{k}"{attrs}>{icone(k)}<span>{_e(NOMS_VUES[k])}</span></a>')
    perso = ""
    if doc.options:
        perso = ('<button type="button" class="b-case b-perso" id="c-options" title="Personnaliser">'
                 f'{icone("options")}<span class="lib">Personnaliser</span>'
                 '<span class="badge" id="n-options" hidden></span></button>')
    return (
        '<header class="barre" id="barre">'
        f'<div class="b-ligne b-haut">{B_MAISON}<div class="b-titre"><h1>{_e(piece.nom)}</h1>'
        f'<span class="sep" aria-hidden="true">›</span>{titre_doc}</div><div class="b-cases">{cases}</div></div>'
        f'<div class="b-ligne b-bas"><nav class="vues" aria-label="Vues du document">{"".join(onglets)}</nav>{perso}</div>'
        '</header>'
    )


def _barre_simple(titre: str) -> str:
    return (f'<header class="barre" id="barre"><div class="b-ligne b-haut">{B_MAISON}'
            f'<div class="b-titre"><h1>{_e(titre)}</h1></div></div></header>')


# ------------------------------------------------------------------ sections des vues

INACTIF = ' disabled title="Pas encore rendu"'


def _fiche(vue: Vue) -> str:
    segments = ""
    if len(vue.elements) > 1:
        boutons = "".join(
            f'<button type="button" data-k="{_e(e.k)}" aria-pressed="{"true" if i == 0 else "false"}"'
            f'{"" if e.actif else INACTIF}>{_e(e.nom)}</button>'
            for i, e in enumerate(vue.elements))
        segments = f'<div class="segments">{boutons}</div>'
    fiches = "".join(f'<div class="fiche-element" data-k="{_e(e.k)}" data-titre="{_e(e.titre)}">{e.fiche}</div>'
                     for e in vue.elements)
    # titre autour du bouton (accordéon accessible) ; le JS change le texte de .fiche-nom
    return (f'<aside class="fiche"><h2 class="fiche-titre"><button type="button" class="fiche-tete"'
            f' aria-expanded="false"><span class="fiche-nom">{_e(vue.elements[0].titre)}</span>'
            '<i class="chevron"></i></button></h2>'
            f'<div class="fiche-corps">{segments}{vue.fiche}{fiches}</div></aside>')


def _section(k: str, vue: Vue) -> str:
    def ouvrir(outils):
        return f'<section class="vue" data-vue="{k}" data-outils="{outils}" data-vide="{_e(vue.vide)}">'

    if not vue.elements:
        return f'{ouvrir("")}<p class="vide">{_e(vue.vide)}</p></section>'
    if k in LECTURE:
        return f'{ouvrir("")}<article class="lecture">{"".join(e.scene for e in vue.elements)}</article></section>'
    mesure = "mesure" in vue.outils
    elements = "".join(f'<div class="element" data-k="{_e(e.k)}">{e.scene}</div>' for e in vue.elements)
    return (
        f'{ouvrir("zoom mesure" if mesure else "zoom")}<div class="planche"><div class="scene">{elements}'
        f'<div class="outils">{OUTILS_ZOOM}{OUTIL_MESURE if mesure else ""}</div>'
        '<div class="bandeau"><span class="mes" hidden></span></div></div>'
        f'{_fiche(vue)}</div></section>'
    )


# ------------------------------------------------------------------ pages

# Script en ligne, en tête et avant toute feuille de style, pour que la page ne montre jamais toutes ses vues le temps
# que site.js (defer) arrive : il remplace sans-js par js et pose html[data-vue], la vue de l'adresse (#coupes?k=B)
# ou la première ; site.css ne montre que cette section. Sans JavaScript, sans-js reste et les vues se suivent.
TETE_JS = ('(function(vues){var h=document.documentElement,v=location.hash.slice(1).split("?")[0];'
           'h.classList.replace("sans-js","js");'
           'if(vues.length)h.setAttribute("data-vue",vues.indexOf(v)>=0?v:vues[0])})')


# Pages à option « choix » seulement : un second script en ligne pose html[data-options], l'état mémorisé de chaque
# option (localStorage, clé plans:<pièce>/<document>:<id>) ou sa valeur d'origine, avant toute feuille ; le <style>
# de tête cache tout élément data-si dont un jeton n'est pas dans cet état.
TETE_OPTIONS = ('(function(o,p){var h=document.documentElement,t=[];for(var i in o){var v=o[i][0];'
                'try{var m=JSON.parse(localStorage.getItem("plans:"+p+":"+i));if(o[i].indexOf(m)>0)v=m}catch(e){}'
                't.push(i+":"+v)}h.setAttribute("data-options",t.join(" "))})')


def _options_choix(options: list[dict]) -> list[dict]:
    return [o for o in options if o["type"] == "choix"]


def _etat_choix(options: list[dict]) -> str:
    """L'état d'origine : un jeton <id>:<défaut> par option « choix », séparés par une espace."""
    return " ".join(f'{o["id"]}:{o["defaut"]}' for o in _options_choix(options))


def _regles_choix(options: list[dict]) -> str:
    """Une règle par valeur de chaque option « choix » : cacher ce qui porte un jeton absent de l'état."""
    return "\n".join(f'html:not([data-options~="{o["id"]}:{v["code"]}"]) [data-si~="{o["id"]}:{v["code"]}"]'
                     '{display:none!important}' for o in _options_choix(options) for v in o["valeurs"])


def _script_choix(options: list[dict], cle: str) -> str:
    choix = _options_choix(options)
    if not choix:
        return ""
    codes = {o["id"]: [o["defaut"], *(v["code"] for v in o["valeurs"])] for o in choix}
    return f"{TETE_OPTIONS}({_json(codes)},{_json(cle)})"


def _tete(titre: str, depuis: str, vues: list[str], dessins: bool = False, options=(), cle: str = "") -> str:
    options = list(options)
    etat = _etat_choix(options)
    return (
        '<!doctype html>\n<html lang="fr" class="sans-js"'
        + (f' data-options="{_e(etat)}"' if etat else '')
        + (f' data-grains="{_e(_etat_grains(options))}"' if _etat_grains(options) else '')
        + '>\n<head>\n<meta charset="utf-8">\n'
        f'<script>{TETE_JS}({_json(vues)})</script>\n'
        + (f'<script>{_script_choix(options, cle)}</script>\n' if etat else '')
        + '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
        f'<title>{_e(titre)}</title>\n'
        f'<link rel="icon" href="{relatif("favicon.svg", depuis)}" type="image/svg+xml">\n'
        f'<link rel="apple-touch-icon" href="{relatif("apple-touch-icon.png", depuis)}">\n'
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        f'<link href="{POLICES}" rel="stylesheet">\n'
        + ('<link rel="stylesheet" href="dessins.css">\n' if dessins else '')
        + f'<link rel="stylesheet" href="{relatif("commun/site.css", depuis)}">\n'
        + (f'<style>{_regles_choix(options)}</style>\n' if etat else '')
        + (f'<style>{_regles_grains(options)}</style>\n' if _regles_grains(options) else '')
        + f'<script src="{relatif("commun/site.js", depuis)}" defer></script>\n'
        '</head>\n'
    )


def _pentes(couleur: str, ref: float) -> list[float]:
    """Pente de chaque canal du filtre : la couleur visée sur la clarté de référence des murs du rendu neutre."""
    return [int(couleur[i:i + 2], 16) / 255 / ref for i in (1, 3, 5)]


def _filtres(options: list[dict]) -> str:
    """Un filtre SVG `filtre-<id>` par option recolorant les rendus (`filtre`), à la valeur d'origine ; site.js
    en change les pentes (`appliquer`)."""
    filtres = ""
    for o in options:
        if not o["filtre"]:
            continue
        defaut = next(v for v in o["valeurs"] if v["code"] == o["defaut"])
        pentes = "".join(f'<feFunc{c} type="linear" slope="{p:.4f}"/>'
                         for c, p in zip("RGB", _pentes(defaut["couleur"], o["ref"])))
        filtres += (f'<filter id="filtre-{_e(o["id"])}" color-interpolation-filters="sRGB">'
                    f'<feComponentTransfer>{pentes}</feComponentTransfer></filter>')
    return f'<svg width="0" height="0" style="position:absolute" aria-hidden="true">{filtres}</svg>\n' if filtres else ""


def _regles_grains(options: list[dict]) -> str:
    """Veinage : montrer le calque de l'essence de la valeur choisie (html[data-grains] porte <id>:<code>, site.js le suit)."""
    return "".join(f'html[data-grains~="{_e(o["id"])}:{_e(v["code"])}"] .rendu .grain[data-g="{_e(o["id"])}:{_e(v["grain"])}"]'
                   '{display:block}' for o in options if o["filtre"] for v in o["valeurs"] if v.get("grain"))


def _etat_grains(options: list[dict]) -> str:
    """Valeurs d'origine des options à veinage, en jetons <id>:<code> (html[data-grains]) ; site.js les suit."""
    return " ".join(f'{o["id"]}:{o["defaut"]}' for o in options
                    if o["filtre"] and any(v.get("grain") for v in o["valeurs"]))


def _panneau(options: list[dict]) -> str:
    """Le voile et le panneau « Personnaliser », vides : site.js les remplit depuis #options."""
    if not options:
        return ""
    return ('<div class="voile" id="voile-options" hidden></div>\n'
            '<div class="feuille" id="panneau-options" role="dialog" aria-modal="true" aria-label="Personnaliser" hidden></div>\n')


def _page(titre, depuis, corps_attrs, classes, rail, barre, contenu, variantes, options, noms, dessins="",
          cle="") -> str:
    return (
        f'{_tete(titre, depuis, list(noms), bool(dessins), options, cle)}<body{corps_attrs}>\n{_filtres(options)}'
        f'<div class="{classes}" id="app">\n{rail}\n{barre}\n<main class="contenu{dessins and " d-" + dessins}" id="contenu">{contenu}</main>\n</div>\n{_panneau(options)}'
        f'<script type="application/json" id="variantes">{_json(variantes)}</script>\n'
        f'<script type="application/json" id="options">{_json(options)}</script>\n'
        f'<script type="application/json" id="noms-vues">{_json(noms)}</script>\n'
        '</body>\n</html>\n'
    )


def _options_json(options: Sequence[Option]) -> list[dict]:
    """Les options pour #options ; la clé `rendue` n'est écrite que là où elle vaut False, pour qu'une page sans
    valeur non rendue reste celle d'avant."""
    donnees = [dataclasses.asdict(o) for o in options]
    for o in donnees:
        for v in o["valeurs"]:
            if v["rendue"]:
                del v["rendue"]
            if not v["grain"]:
                del v["grain"]
    return donnees


def page_document(site: Site, doc: Document, variante: Variante, vues: dict[str, Vue]) -> str:
    """La page d'une variante d'un document : toutes ses vues, une section chacune, dans l'ordre de VUES."""
    piece = next((p for p in site.pieces if p.id == doc.piece), None)
    if piece is None:
        raise ValueError(f"{doc.piece}/{doc.id} : pièce absente du site")
    depuis = adresse(doc, variante.id)
    titre = f"{piece.nom} › {doc.nom}" + (f", {variante.nom}" if len(doc.variantes) > 1 else "")
    corps_attrs = (f' data-type="{_e(doc.type)}" data-piece="{_e(doc.piece)}" data-document="{_e(doc.id)}"'
                   f' data-variante="{_e(variante.id)}"')
    return _page(
        titre, depuis, corps_attrs, "app rail-reduit",
        menu(site, (doc.piece, doc.id), depuis),
        _barre_document(piece, doc, variante, vues, depuis),
        "".join(_section(k, vues[k]) for k in vues_du_document(doc.type, vues)),
        [[v.id, v.nom, relatif(adresse(doc, v.id), depuis)] for v in doc.variantes],
        _options_json(doc.options),
        {k: NOMS_VUES[k] for k in vues_du_document(doc.type, vues)},
        doc.piece if doc.css else "",
        f"{doc.piece}/{doc.id}",
    )


def page_simple(site: Site, titre: str, corps: str, depuis: str, courant=None) -> str:
    """Accueil, journal ou historique : le menu, une barre sans onglets et `corps` dans un article de lecture."""
    return _page(
        titre, depuis, ' data-type="simple"', "app rail-reduit sans-onglets",
        menu(site, courant, depuis), _barre_simple(titre),
        f'<article class="lecture">{corps}</article>',
        [], [], {},
    )
