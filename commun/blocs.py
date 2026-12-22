"""Blocs des vues d'un document : Plan, Coupes, Iso, Caméra, et le nommage des rendus ; ceux de l'Explication et des
achats viennent de `commun.blocs_lecture` et se lisent ici sous les mêmes noms.

Chaque bloc est une fonction pure qui rend du HTML (ou une `Vue`) à partir de ce que la page lui donne : rien ici
n'importe `pieces`, et les chemins (dossier des rendus) arrivent en argument. Titres, noms, libellés et cotes sont
échappés ; les textes longs (`texte` d'une zone, légende, SVG) sont insérés tels quels, à la charge de l'appelant.

Nommage des rendus : `rendu(dossier, variante, cle, valeur)` est la seule fonction qui sait nommer un rendu. Le fichier
est `<variante>-<cle>.jpg` (ou `<cle>.jpg` pour un document sans variante, d'id vide), suivi de `-<valeur>` pour une
valeur d'option « choix » autre que celle d'origine, son masque `<…>-masque.png`, et la page les lit sous `rendus/`.

Selon une option « choix » : un élément qui ne vaut que pour une valeur porte `data-si="<option>:<code>"` (`jeton`,
`si`) ; une zone le porte par son champ `si`, une scène de l'iso ou d'une caméra par `vue_iso(…, option=…)`,
`vue_camera(…, option=…)`.
"""
import functools
import hashlib
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Mapping, Sequence

from commun.blocs_lecture import (Achat, Carte, SectionAchats, a_verifier, achats, chiffres, euros,  # noqa: F401
                                  materiaux, note_source, principes, tableau_achats, tete, total_achats,
                                  vue_lecture)
from commun.dessin import f
from commun.modele import Camera, Element, Option, Vue
from commun.position import mini_plan

# Calques du plan : (id, nom). Le JS pose `sans-<id>` sur la section ; les éléments SVG qu'il masque portent ces classes.
CALQUES = (("cotes", "Cotes"), ("passages", "Passages libres"), ("coupes", "Traits de coupe"),
           ("voisines", "Pièces voisines"), ("annotations", "Annotations"))
COINS = ("no", "ne", "so", "se")   # ordre des éléments de l'iso, et des cônes (coins rendus) de sa fiche « Position »
MARGE_ISO = 26                     # cm entre l'enveloppe des murs et le point de vue d'un coin
INVITE = "Touchez un meuble pour afficher sa fiche."


def _e(texte):
    return escape(str(texte), quote=True)


def nombre(v: float) -> str:
    """`commun.dessin.f` avec une virgule : 2.5 -> « 2,5 »."""
    return f(v).replace(".", ",")


def cotes_meuble(m: Mapping[str, float], plateau: bool = False) -> str:
    """Cotes d'un meuble pour sa fiche : « longueur × profondeur, h hauteur », puis « dessous à z0 » s'il est suspendu.
    La longueur est le grand côté de l'emprise ; la profondeur, celle du caisson s'il est donné (`caisson`), sinon le
    petit côté ; la hauteur va du dessous au dessus, plateau compris si la zone le demande."""
    dx, dy = m["x1"] - m["x0"], m["y1"] - m["y0"]
    z0 = m.get("z0", 0)
    h = m["z1"] - z0 + (m["plateau"] if plateau else 0)
    texte = f"{nombre(max(dx, dy))} × {nombre(m.get('caisson', min(dx, dy)))}, h {nombre(h)}"
    return texte + (f", dessous à {nombre(z0)}" if z0 else "")


# ------------------------------------------------------------------ Plan
@dataclass(frozen=True)
class Zone:
    """Un meuble touchable du plan.

    `id` stable (`data-meuble`, `#plan?k=<id>`) ; `emprise` x0, y0, x1, y1 en cm ; `cotes` : `cotes_meuble(...)` ou
    texte de la page ; `texte` HTML ; `coupe` (lettre) et `iso` (coin) : boutons de la fiche, seulement si non vides ;
    `si` : jetons `<option>:<code>` séparés par une espace (`jeton`), la zone et sa fiche n'existant que dans cet
    état ; deux zones de même `id` et de `si` différents donnent deux emprises d'un même meuble."""
    id: str
    titre: str
    emprise: tuple[float, float, float, float]
    cotes: str
    texte: str
    coupe: str = ""
    iso: str = ""
    si: str = ""


def jeton(option: Option, code: str) -> str:
    """Le jeton d'état `<id>:<code>` d'une valeur d'une option « choix » ; `ValueError` pour une autre option ou un
    code absent de ses valeurs."""
    if option.type != "choix":
        raise ValueError(f"option « {option.id} » : un jeton ne vaut que pour une option « choix »")
    if code not in [v.code for v in option.valeurs]:
        raise ValueError(f"option « {option.id} » : valeur « {code} » inconnue")
    return f"{option.id}:{code}"


def si(*jetons: str) -> str:
    """L'attribut ` data-si="…"` (espace en tête) qui réunit des jetons, chacun requis ; les chaînes vides sont
    ignorées ; rien sans jeton."""
    jetons = [j for j in jetons if j]
    return f' data-si="{_e(" ".join(jetons))}"' if jetons else ""


def zones_svg(zones: Sequence[Zone]) -> str:
    """Rectangles touchables du plan, un par zone, à poser dans le SVG du plan ; `data-si` pour une zone qui a `si`."""
    rects = []
    for z in zones:
        x0, y0, x1, y1 = z.emprise
        marque = si(z.si) if z.si else ""
        rects.append(f'<rect class="zone" data-meuble="{_e(z.id)}"{marque} x="{f(x0)}" y="{f(y0)}" width="{f(x1 - x0)}"'
                     f' height="{f(y1 - y0)}" rx="2" tabindex="0" role="button" aria-label="{_e(z.titre)}"/>')
    return "".join(rects)


def _modeles(zones):
    """Un `<template data-meuble>` par zone : le JS le recopie dans la fiche quand on touche le meuble."""
    modeles = []
    for z in zones:
        cotes = z.cotes + (" cm" if z.cotes[:1].isdigit() and not re.search(r"[\d\s](mm|cm|m|m²)$", z.cotes) else "")
        liens = ""
        if z.coupe:
            liens += f'<a class="btn" href="#coupes?k={_e(z.coupe)}">Coupe {_e(z.coupe)}</a>'
        if z.iso:
            liens += f'<a class="btn" href="#iso?k={_e(z.iso)}">Iso</a>'
        marque = si(z.si) if z.si else ""
        modeles.append(f'<template data-meuble="{_e(z.id)}"{marque} data-titre="{_e(z.titre)}">'
                       f'<p class="cotes">{_e(cotes)}</p><p>{z.texte}</p><div class="actions">{liens}</div></template>')
    return "".join(modeles)


def vue_plan(svg: str, zones: Sequence[Zone], legende: str,
             calques: Sequence[tuple[str, str]] = CALQUES) -> Vue:
    """Vue Plan : le SVG (qui porte déjà `zones_svg(zones)`), une fiche par zone, calques et légende."""
    boutons = "".join(f'<button type="button" data-calque="{_e(k)}" aria-pressed="true">{_e(n)}</button>'
                      for k, n in calques)
    invite = f'<div class="fiche-meuble"><p>{INVITE}</p></div>' if zones else ""
    fiche = (f'{invite}<h3>Calques</h3><div class="calques">{boutons}</div>'
             f'<h3>Légende</h3>{legende}')
    element = Element(k="", nom="Plan", titre="Plan", scene=svg, fiche=_modeles(zones))
    return Vue("plan", [element], fiche=fiche, outils=("zoom", "mesure"))


# ------------------------------------------------------------------ Position, Coupes
@dataclass(frozen=True)
class Lieu:
    """Le mini-plan « Position » : contour du sol, portes au format de `piece.PORTES`, aria-label du SVG."""
    sol: Sequence[tuple[float, float]]
    portes: Sequence[Mapping]
    aria: str


def fiche_position(lieu: Lieu, traits: Sequence = (), cones: Sequence = ()) -> str:
    """Fiche « Position » : le mini-plan avec ses traits de coupe ou ses cônes (voir `commun.position.mini_plan`)."""
    return f'<h3>Position</h3><div class="mini">{mini_plan(lieu.sol, lieu.portes, traits, cones, lieu.aria)}</div>'


@dataclass(frozen=True)
class Coupe:
    """`k` stable (« A », « nord ») ; `nom` du bouton ; `titre` de la fiche ; `scene` SVG ; `trait` sur le mini-plan,
    obligatoire (pour une élévation, le mur regardé)."""
    k: str
    nom: str
    titre: str
    scene: str
    trait: tuple[tuple[float, float], tuple[float, float]]


def vue_coupes(coupes: Sequence[Coupe], lieu: Lieu, vide: str = "Sans objet") -> Vue:
    if not coupes:
        return Vue("coupes", [], vide=vide)
    elements = [Element(k=c.k, nom=c.nom, titre=c.titre, scene=c.scene) for c in coupes]
    fiche = fiche_position(lieu, traits=[(c.k, c.trait) for c in coupes])
    return Vue("coupes", elements, fiche=fiche, outils=("zoom", "mesure"))


# ------------------------------------------------------------------ Rendus, Iso, Caméra
@dataclass(frozen=True)
class Rendu:
    """`image` et `masque` : adresses relatives à la page ; `fichier` : le jpg dans le dossier des rendus ; `existe`,
    `masque_existe` : le jpg, le png du masque sont dans ce dossier."""
    image: str
    masque: str
    fichier: Path
    existe: bool
    masque_existe: bool = False


def rendu(dossier: Path, variante: str, cle: str, valeur: str = "") -> Rendu:
    """Le rendu `cle` de `variante` (sans préfixe si la variante est d'id vide), pour le code `valeur` d'une option
    « choix » (suffixe `-<valeur>`) ; `valeur` vide : la valeur d'origine, sans suffixe."""
    nom = (f"{variante}-{cle}" if variante else cle) + (f"-{valeur}" if valeur else "")
    fichier = dossier / f"{nom}.jpg"
    return Rendu(image=f"rendus/{nom}.jpg", masque=f"rendus/{nom}-masque.png", fichier=fichier,
                 existe=fichier.exists(), masque_existe=(dossier / f"{nom}-masque.png").exists())


def _ver(r, chemin):
    """`chemin` (rendu ou masque de `r`) suivi de `?v=<empreinte du contenu>` : un rendu refait change d'adresse, le
    navigateur ne ressert pas l'ancienne image de son cache, et un clone neuf construit la même page ; tel quel si le
    fichier manque."""
    p = r.fichier.parent / Path(chemin).name
    return f"{chemin}?v={_empreinte_image(p, p.stat().st_mtime_ns)}" if p.exists() else chemin


@functools.lru_cache(maxsize=None)
def _empreinte_image(p, date):
    """Début du sha256 de l'image ; `date` ne sert qu'à relire un fichier refait pendant le même processus."""
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8]


def _calque(r, filtre, marque="", veinage=""):
    """Les copies de `r` recolorées, une par filtre de `filtre` (ids séparés par des espaces) : la première à travers
    `<rendu>-masque.png`, les suivantes à travers `<rendu>-masque-<id>.png` ; rien pour un masque absent.
    Pour un filtre aussi nommé dans `veinage`, par-dessus sa copie, un calque de veinage par essence rendue
    (`<rendu>-grain-<essence>.jpg`), sous le même masque : la page ne montre que celui de l'essence choisie
    (`data-g="<id>:<essence>"`, voir `_filtres` de gabarit.py). `marque` : attribut placé avant `src` (` data-si="…"`)."""
    calques = ""
    veines = veinage.split()
    grains = sorted(p.stem.rsplit("-grain-", 1)[1] for p in r.fichier.parent.glob(r.fichier.stem + "-grain-*.jpg")) if veines else []
    for k, f in enumerate(filtre.split()):
        chemin = r.masque if k == 0 else r.masque[:-len(".png")] + f"-{f}.png"
        if not (r.masque_existe if k == 0 else (r.fichier.parent / Path(chemin).name).exists()):
            continue
        masque = f"url({_ver(r, chemin)})"
        calques += (f'<img class="calque"{marque} src="{_ver(r, r.image)}" alt="" aria-hidden="true" draggable="false"'
                    f' style="filter:url(#filtre-{f});-webkit-mask-image:{masque};mask-image:{masque}">')
        if f in veines:
            for g in grains:
                grain = _ver(r, r.image[:-len(".jpg")] + f"-grain-{g}.jpg")
                calques += (f'<img class="calque grain" data-g="{f}:{g}"{marque} src="{grain}" alt="" aria-hidden="true"'
                            f' draggable="false" style="-webkit-mask-image:{masque};mask-image:{masque}">')
    return calques


def figure_rendu(r: Rendu, alt: str, filtre: str = "", veinage: str = "") -> str:
    """Le rendu et, si `filtre` et que son masque existe, par-dessus sa copie recolorée par `#filtre-<filtre>` à travers
    ce masque ; rien si le rendu n'existe pas."""
    if not r.existe:
        return ""
    return (f'<figure class="cadre rendu"><img src="{_ver(r, r.image)}" alt="{_e(alt)}" draggable="false">'
            f'{_calque(r, filtre, veinage=veinage)}</figure>')


def rendus_choix(dossier: Path, variante: str, cle: str, option: Option) -> dict[str, Rendu]:
    """Le rendu `cle` de `variante` pour chaque valeur de `option`, dans l'ordre des valeurs : {code: Rendu} ; la
    valeur d'origine garde le nom sans suffixe."""
    return {v.code: rendu(dossier, variante, cle, "" if v.code == option.defaut else v.code) for v in option.valeurs}


def _exiger_choix(option: Option) -> None:
    """`ValueError` qui nomme l'option si elle n'est pas « choix »."""
    if option.type != "choix":
        raise ValueError(f"option « {option.id} » : une image par valeur ne vaut que pour une option « choix »,"
                         f" pas « {option.type} »")


def figure_choix(rendus: Mapping[str, Rendu], option: Option, alt: str, filtre: str = "", veinage: str = "") -> str:
    """Un cadre qui porte une image par valeur de `option` (`data-si`), et son calque comme `figure_rendu` si `filtre`
    et que le masque de l'image montrée existe ; une valeur sans image reprend celle d'origine, suivie après le cadre
    d'une note « <valeur> : pas encore rendu, image en <origine> ». Rien si le rendu d'origine n'existe pas. `alt` et
    les noms des valeurs sont du texte, échappés. `ValueError` pour une option qui n'est pas « choix », ou un
    `rendus` sans la valeur d'origine."""
    _exiger_choix(option)
    if option.defaut not in rendus:
        raise ValueError(f"option « {option.id} » : rendus sans la valeur d'origine « {option.defaut} »")
    origine = rendus[option.defaut]
    if not origine.existe:
        return ""
    nom_origine = next(v.nom for v in option.valeurs if v.code == option.defaut)
    images, notes = [], []
    for v in option.valeurs:
        marque = si(jeton(option, v.code))
        r = rendus.get(v.code)
        if r is None or not r.existe:
            r = origine
            if v.code != option.defaut:
                notes.append(f'<p class="note-rendu"{marque}>{_e(v.nom)} : pas encore rendu,'
                             f' image en {_e(nom_origine)}</p>')
        a = alt if r is origine else f"{alt}, {v.nom}"
        images.append(f'<img{marque} src="{_ver(r, r.image)}" alt="{_e(a)}" draggable="false">{_calque(r, filtre, marque, veinage)}')
    return f'<figure class="cadre rendu">{"".join(images)}</figure>{"".join(notes)}'


def points_iso(enveloppe: tuple[float, float, float, float], marge: float = MARGE_ISO) -> dict[str, tuple]:
    """Point de vue de chaque coin, à `marge` de l'enveloppe (x0, y0, x1, y1), visant son centre : {coin: (loc, centre)}."""
    x0, y0, x1, y1 = enveloppe
    centre = ((x0 + x1) / 2, (y0 + y1) / 2)
    ou = {"no": (x0 - marge, y0 - marge), "ne": (x1 + marge, y0 - marge),
          "so": (x0 - marge, y1 + marge), "se": (x1 + marge, y1 + marge)}
    return {k: (ou[k], centre) for k in COINS}


def vue_iso(dossier: Path, variante: str, lieu: Lieu, points: Mapping[str, tuple],
            alts: Mapping[str, str] | None = None, filtre: str = "", vide: str = "Pas encore rendu",
            option: Option | None = None, veinage: str = "") -> Vue:
    """Un élément par coin de `COINS`, inactif s'il n'est pas rendu ; aucun coin rendu : vue vide (onglet grisé).
    Avec `option` (« choix »), la scène d'un coin porte une image par valeur (`figure_choix`) ; le coin est actif si
    son rendu d'origine existe."""
    if option is not None:
        _exiger_choix(option)
    alts = alts or {}
    elements = []
    for k in COINS:
        cle = f"iso_{k}"
        r = rendu(dossier, variante, cle)
        alt = alts.get(cle, f"Vue isométrique, coin {k.upper()}")
        if option is None:
            scene = figure_rendu(r, alt, filtre, veinage)
        else:
            scene = figure_choix(rendus_choix(dossier, variante, cle, option), option, alt, filtre, veinage)
        elements.append(Element(k=k, nom=k.upper(), titre=f"Vue iso {k.upper()}", scene=scene, actif=r.existe))
    if not any(e.actif for e in elements):
        return Vue("iso", [], vide=vide)
    # un cône par coin rendu ; le JS pose `ici` sur celui de l'élément affiché (g.pdv[data-k])
    cones = [(e.k, *points[e.k], False) for e in elements if e.actif]
    return Vue("iso", elements, fiche=fiche_position(lieu, cones=cones))


def _optique(c):
    morceaux = []
    if c.yeux is not None:
        morceaux.append(f"yeux à {nombre(c.yeux)} cm")
    if c.focale is not None:
        morceaux.append(f"objectif {nombre(c.focale)} mm")
    return f'<p class="cotes">{", ".join(morceaux)}</p>' if morceaux else ""


def vue_camera(dossier: Path, variante: str, lieu: Lieu, cameras: Sequence[Camera],
               alts: Mapping[str, str] | None = None, filtre: str = "", vide: str = "Pas encore rendu",
               option: Option | None = None, veinage: str = "") -> Vue:
    """Un élément par caméra, dans l'ordre donné ; aucune caméra, ou aucune rendue : vue vide (onglet grisé).
    Avec `option` (« choix »), la scène d'une caméra porte une image par valeur (`figure_choix`) ; la caméra est
    active si son rendu d'origine existe."""
    if option is not None:
        _exiger_choix(option)
    alts = alts or {}
    elements = []
    for c in cameras:
        r = rendu(dossier, variante, c.id)
        alt = alts.get(c.id, c.nom)
        if option is None:
            scene = figure_rendu(r, alt, filtre, veinage)
        else:
            scene = figure_choix(rendus_choix(dossier, variante, c.id, option), option, alt, filtre, veinage)
        elements.append(Element(k=c.id, nom=c.nom, titre=c.nom, scene=scene, fiche=_optique(c), actif=r.existe))
    if not any(e.actif for e in elements):
        return Vue("camera", [], vide=vide)
    cones = [(c.id, c.loc[:2], c.cible[:2], False) for c in cameras]
    return Vue("camera", elements, fiche=fiche_position(lieu, cones=cones))
