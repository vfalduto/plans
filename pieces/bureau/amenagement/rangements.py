# Chambre-bureau : page annexe rangements.html, l'étude des rangements menée comme une architecte d'intérieur (écrite
# par commun/construction.py à côté du document, `Annexe` de document.py).
#
# Demandes du 20/11/2026 : « propose différents plans afin de rajouter du rangement ; tu peux déplacer le bureau sur
# le mur nord », puis « recommence comme un professionnel de l'aménagement : penser aux usages, la priorité est le
# déplacement dans la pièce ». D'où : un diagnostic des déplacements de la variante B, des règles de dégagement
# sourcées (REGLES), trois propositions vérifiées contre ces règles (PROPOSITIONS), une recommandation. P1 choisie le
# 22/12/2026 : ses meubles sont posés dans p1.py et dessinés aussi par le plan du document. Les chiffres des textes et du
# tableau sont calculés (degagements.py), jamais recopiés.
#
# Le lit reste un 140 × 190 de chambre d'amis. Repère de pieces/bureau/piece.py : x vers l'est depuis le mur de la
# fenêtre, y vers le sud depuis le mur nord. Volumes bruts, en litres.

import math
from html import escape

from commun.dessin import degage, rect, rot, text
from commun.gabarit import relatif
from meubles import lit_bureau, tete_lit_bureau
from pieces.bureau import piece as M
from pieces.bureau.amenagement import degagements, dessin, p1
from pieces.bureau.amenagement import variantes as V
from pieces.bureau.amenagement.degagements import n

DEPUIS = "bureau/amenagement/rangements.html"
B = V.variante("B")
PORTE_W = M.PORTE["b"] - M.PORTE["a"]
PORTE_X = M.L - PORTE_W                  # bord ouest du débattement de la porte battante
JEU_PORTE = n(PORTE_X - B["bureau"]["x1"] - B["bureau"]["recul"])   # entre la chaise de B reculée et ce débattement
RETENUE = "P1"                           # choisie par le propriétaire le 22/12/2026
RECUL = p1.RECUL

# ------------------------------------------------------------------ meubles
# Bureau, lit, tablette et armoire de 35 : ceux de P1 (p1.py). Bureau au mur nord, contre le mur ouest : la fenêtre est à
# gauche quand on est assis. Lit coffre avancé vers l'ouest de l'épaisseur de la tablette.
BUREAU, LIT, TETE, ARMOIRE_35 = p1.BUREAU, p1.LIT, p1.TETE, p1.ARMOIRE
TABLETTE = tete_lit_bureau.P
COFFRE_H = lit_bureau.COFFRE
# Quand la porte coulisse, l'armoire peut faire 58 de profondeur (tringle classique).
ARMOIRE_58 = ARMOIRE_35 | dict(y1=58)
VANTAIL = 5                              # épaisseur prise au mur est par la porte coulissante
# Porte coulissante en applique : vantail de 78 (73 + 5 de recouvrement), ouvert vers le sud le long du mur est.
COULISSANTE = (M.PORTE["b"] - 0.5, M.PORTE["b"] - 0.5 + PORTE_W + 5)
# Lit escamotable vertical 140 × 190 sur le mur sud (maçonné) : caisson 156 × 34,5, h 207 ; ouvert, 211 depuis le mur
# (fiche vente-unique Banila). Calé contre le mur est ; le couchage est centré dans le caisson.
ESCAMOTABLE = dict(x0=M.L - 156, x1=M.L, y0=M.P - 34.5, y1=M.P, h=207, ouvert=211)
LIT_OUVERT = dict(x0=ESCAMOTABLE["x0"] + 8, x1=ESCAMOTABLE["x1"] - 8, y0=M.P - ESCAMOTABLE["ouvert"],
                  y1=ESCAMOTABLE["y0"])
# Place d'une valise ouverte posée au sol.
VALISE = (70, 45)
# Le coin au pied du lit, dans le décroché.
COIN = (LIT["x0"] - M.DECROCHE["x"], M.DECROCHE["y1"] - M.DECROCHE["y0"])

_M1 = degagements.MESURES
_M2 = degagements.mesurer(BUREAU, ARMOIRE_58, LIT["y0"], vantail=VANTAIL)
_M3 = degagements.mesurer(BUREAU, ARMOIRE_35, ESCAMOTABLE["y0"])


def _m(cm):
    """« 1,80 m »."""
    return f"{cm / 100:.2f} m".replace(".", ",")


def _taille(m):
    """« 75 × 35 »."""
    return f"{n(m['x1'] - m['x0'])} × {n(m['y1'] - m['y0'])}"


def _litres(m, h):
    return (m["x1"] - m["x0"]) * (m["y1"] - m["y0"]) * h / 1000


def _vol(v):
    """« ≈ 1 200 L » (arrondi à 50 L)."""
    return f"≈ {round(v / 50) * 50:,} L".replace(",", " ")


# ------------------------------------------------------------------ règles de dégagement
# (id, règle, seuil, sources : (url, titre))
REGLES = [
    ("lit", "Passage le long du lit", "60 cm au moins, 70 si l'on peut ; un seul côté suffit dans une petite chambre",
     (("https://www.lamaisonsaintgobain.fr/chambres/conseils/decoration-de-la-chambre/comment-amenager-sa-chambre",
       "La Maison Saint-Gobain, aménager sa chambre"),
      ("https://www.letribunaldunet.fr/decoration/erreur-agencement-chambre-lit-colle-mur-agrandir.html",
       "Le Tribunal du Net, lit collé au mur"))),
    ("chaise", "Recul de la chaise de bureau", "75 cm derrière le bord du bureau",
     (("https://www.coohom.com/article/furniture-size-standards-for-small-bedrooms-what-the-industry-recommends",
       "Coohom, standards des petites chambres"),)),
    ("armoire", "Devant une armoire à portes battantes", "60 à 70 cm pour ouvrir, environ 100 pour s'habiller",
     (("https://lebontri.fr/blog/rangement/meilleure-armoire", "LeBonTri, choisir son armoire"),)),
    ("passage", "Passage d'une personne", "60 cm au moins, 80 à 90 sur le trajet principal",
     (("https://www.coohom.com/article/how-to-choose-the-right-furniture-size-for-a-9x11-bedroom",
       "Coohom, mobilier d'une petite chambre"),)),
    ("amis", "Chambre d'amis", "un couchage, de quoi suspendre quelques vêtements, un chevet ; la pièce garde son "
     "usage quotidien",
     (("https://www.lamaisonsaintgobain.fr/chambres/conseils/amenagement-de-la-chambre-coucher/"
       "tout-savoir-pour-amenager-une-chambre-d-amis", "La Maison Saint-Gobain, chambre d'amis"),
      ("https://www.lamaisonconvertible.fr/en/blogs/armoire-lit/transformer-bureau-chambre-ami",
       "La Maison Convertible, bureau et chambre d'amis"))),
]

# ------------------------------------------------------------------ propositions
# Chaque proposition : armoire, porte (None : battante ; sinon l'étendue du vantail coulissant ouvert), lit (fixe ou
# escamotable), passages (a, b), lignes de la vérification (id de règle → (valeur, tenue : True, False ou None pour
# « à vérifier »)), autres lignes, texte, volume.
CHAISE = degagements.place_chaise(BUREAU)
PROPOSITIONS = [
    dict(k="P1", nom="Sans travaux : bureau au nord, armoire peu profonde à l'entrée",
         armoire=ARMOIRE_35, coulissante=None, escamotable=False,
         passages=[((CHAISE[2] - 4, CHAISE[3]), (CHAISE[2] - 4, LIT["y0"])),
                   ((172, M.PORTE["b"]), (172, LIT["y0"])),
                   ((M.L - 8, ARMOIRE_35["y1"]), (M.L - 8, M.PORTE["a"])),
                   ((CHAISE[2], CHAISE[3] - 4), (PORTE_X, CHAISE[3] - 4)),
                   ((M.DECROCHE["x"], 308), (LIT["x0"], 308))],
         verif=degagements.verification(_M1, (_M1["porte_fond"], "côté nord, porte ouverte"), chaise=", hors de la porte"),
         penderie=f"{n(ARMOIRE_35['x1'] - ARMOIRE_35['x0'])} de tringle de face (35 de profondeur)", travaux="aucun : armoire fixée au mur",
         volume=_litres(ARMOIRE_35, ARMOIRE_35["h"]) + _litres(LIT, COFFRE_H),
         texte=f"Le bureau passe au mur nord : la fenêtre éclaire de la gauche et la chaise recule de {n(RECUL)} sans entrer "
               "dans le débattement de la porte. Dans l'angle qui "
               f"reste, une armoire de {_taille(ARMOIRE_35)} seulement : plus profonde, sa façade et celle de la porte de la pièce "
               f"se gêneraient. Il reste {n(_M1['bureau_armoire'])} de vide entre le bureau et elle. Le lit, en coffre, glisse de "
               f"{n(TABLETTE)} vers l'ouest pour une tête de lit-tablette qui sert "
               "de chevet. Le décroché reste vide : c'est la place de la valise, au pied du lit."),
    dict(k="P2", nom="Porte coulissante : on récupère l'entrée pour une vraie armoire",
         armoire=ARMOIRE_58, coulissante=COULISSANTE, escamotable=False,
         passages=[((172, ARMOIRE_58["y1"]), (172, LIT["y0"])),
                   ((100, BUREAU["y1"] + RECUL), (100, LIT["y0"])),
                   ((M.DECROCHE["x"], 300), (LIT["x0"], 300))],
         verif=degagements.verification(_M2, (_M2["chaise_fond"], "côté nord, chaise reculée"), coulissante=True),
         penderie=f"{n(ARMOIRE_35['x1'] - ARMOIRE_35['x0'])} de tringle classique (58 de profondeur)",
         travaux="porte sur rail en applique ; interrupteur et prises du mur est à vérifier",
         volume=_litres(ARMOIRE_58, ARMOIRE_58["h"]) + _litres(LIT, COFFRE_H),
         texte=f"Le vrai défaut de la pièce est la porte : elle balaie un carré de {n(PORTE_W)} cm juste à l'entrée, là où "
               "l'on circule et où l'on rangerait. Montée sur un rail en applique, côté pièce, elle glisse vers le "
               f"sud le long du mur est, jusqu'à {n(TETE['y0'] - COULISSANTE[1])} cm de la tête de lit. L'angle nord-est reçoit alors une armoire "
               f"de {n(ARMOIRE_58['y1'])} de profondeur, avec {_m(_M2['armoire_fond'])} libres devant elle. Pour le reste, comme P1 : bureau au nord, lit "
               "coffre et tête de lit-tablette, valise dans le décroché."),
    dict(k="P3", nom="Lit escamotable : la pièce redevient un bureau dans la journée",
         armoire=ARMOIRE_35, coulissante=None, escamotable=True,
         passages=[((0, 250), (LIT_OUVERT["x0"], 250)),
                   ((172, M.PORTE["b"]), (172, LIT_OUVERT["y0"]))],
         verif=degagements.verification(_M3, (LIT_OUVERT["x0"], "côté ouest, lit ouvert"), chaise=" (rangée la nuit)"),
         penderie=f"{n(ARMOIRE_35['x1'] - ARMOIRE_35['x0'])} de tringle de face (35 de profondeur)",
         travaux="lit fixé au mur sud (maçonné, à vérifier), hauteur sous plafond ≥ 210",
         volume=_litres(ARMOIRE_35, ARMOIRE_35["h"]),
         texte=f"Pour quelques nuits par an, un lit fixe prend {n(lit_bureau.L * lit_bureau.P / 1e4)} m² tous les jours. Un lit escamotable vertical "
               "de 140 × 190 se replie dans un caisson de 35 contre le mur sud, le plus solide : le jour, il reste "
               f"{_m(_M3['chaise_fond'])} libres entre la chaise et le caisson. Ouvert, il arrive à {n(LIT_OUVERT['y0'] - M.PORTE['b'])} cm du vantail "
               f"de la porte et se prend par le côté ouest ({n(LIT_OUVERT['x0'])}) ; la chaise est alors rangée sous le bureau. Il n'y a pas de coffre ; "
               "le chevet dépend du modèle."),
]

# Lignes communes de la vérification, hors règles chiffrées : (titre, clé de PROPOSITIONS).
AUTRES = [("Penderie", "penderie"), ("Travaux", "travaux"), ("Volume de rangement", "volume")]


# ------------------------------------------------------------------ dessin
def _armoire(a):
    o = [rect(a["x0"], a["y0"], a["x1"], a["y1"], "armoire", 1)]
    x = a["x0"]
    for k, w in enumerate(a["portes"]):
        g, bout = (x, x + w) if k == 0 else (x + w, x)          # paumelles vers les bords
        sens = 0 if k == 0 else 1
        o.append(f'<path class="swing" d="M{g:.1f} {a["y1"]} L{g:.1f} {a["y1"] + w:.1f} '
                 f'A{w} {w} 0 0 {sens} {bout:.1f} {a["y1"]} Z"/>')
        x += w
    xm = (a["x0"] + a["x1"]) / 2
    o.append(text(xm, a["y1"] / 2 + 1, f'Armoire {_taille(a)}', "lblx"))
    return "".join(o)


def _tete():
    t = TETE
    xm, ym = (t["x0"] + t["x1"]) / 2, (t["y0"] + t["y1"]) / 2
    return rect(t["x0"], t["y0"], t["x1"], t["y1"], "shelf") + text(xm, ym, "tête de lit-tablette", "lblx",
                                                                       extra=rot(xm, ym))


def _escamotable():
    e, b = ESCAMOTABLE, LIT_OUVERT
    o = [rect(b["x0"], b["y0"], b["x1"], b["y1"], "ouvert", 4),
         text((b["x0"] + b["x1"]) / 2, (b["y0"] + b["y1"]) / 2, "lit ouvert, la nuit", "lbls muted"),
         rect(e["x0"], e["y0"], e["x1"], e["y1"], "armoire", 1),
         text((e["x0"] + e["x1"]) / 2, (e["y0"] + e["y1"]) / 2 + 2, "lit escamotable 140 × 190, replié", "lblx")]
    return "".join(o)


def _valise():
    w, p = VALISE
    x0, y0 = M.DECROCHE["x"] + 4, M.DECROCHE["y0"] + 22
    return (rect(x0, y0, x0 + p, y0 + w, "valise", 3)
            + text(x0 + p / 2, y0 + w / 2, "valise", "lblx muted", extra=rot(x0 + p / 2, y0 + w / 2)))


def _trajets(p):
    """Trajets depuis la porte (pointillés verts) : vers la chaise et vers le lit ; vers l'armoire."""
    entree = (M.L - 12, (M.PORTE["a"] + M.PORTE["b"]) / 2)
    chaise = (BUREAU["x0"] + BUREAU["x1"]) / 2, BUREAU["y1"] + 30
    if p["escamotable"]:
        lit = (LIT_OUVERT["x0"] - 25, 280)
        vers_lit = [entree, (30, entree[1] + 30), lit]
    else:
        lit = (128, LIT["y0"] - 25)
        vers_lit = [entree, (150, entree[1] + 60), lit]
    armoire = ((p["armoire"]["x0"] + p["armoire"]["x1"]) / 2, p["armoire"]["y1"] + 18)
    o = []
    for pts in ([entree, chaise], vers_lit, [entree, armoire]):
        o.append('<polyline class="pass trajet" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
                 + '" marker-end="url(#fl-r)"/>')
    return "".join(o)


def meubles_svg(p):
    """Meubles, trajets et passages d'une proposition, sans les murs ; le plan du document s'en sert pour P1."""
    o = ['<defs><marker id="fl-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" '
         'orient="auto"><path class="flm" d="M0 0 L10 5 L0 10 Z"/></marker></defs>']
    if p["escamotable"]:
        o.append(_escamotable())
    else:
        o.append(V._lit_svg(LIT))
        o.append(text((LIT["x0"] + LIT["x1"]) / 2 - 25, LIT["y0"] + 100, "coffre sous le sommier", "lblx muted"))
        o.append(_tete())
        o.append(_valise())
    o.append(V._bureau_svg(BUREAU))
    o.append(_armoire(p["armoire"]))
    o.append(_trajets(p))
    o += [degage(a, b, V._n(math.dist(a, b))) for a, b in p["passages"]]
    return "".join(o)


def proposition(k):
    return next(p for p in PROPOSITIONS if p["k"] == k)


def proposition_svg(p):
    return (f'<svg class="plan" viewBox="-110 -80 440 500" role="img" '
            f'aria-label="{escape(p["k"] + " : " + p["nom"])}">{"".join(dessin.enveloppe(p["coulissante"]))}{meubles_svg(p)}</svg>')


def _diagnostic_svg():
    """B tel qu'il est : la chaise sous la fenêtre recule jusqu'au bord du débattement de la porte."""
    o = dessin.enveloppe()
    o.append(V._lit_svg(B["lit"]))
    bu = B["bureau"]
    o.append(V._bureau_svg(bu))
    o.append(text(130, 175, f"chaise reculée de {bu['recul']} :", "lblx"))
    o.append(text(130, 183, f"il reste {JEU_PORTE} avant la porte ouverte", "lblx"))
    return (f'<svg class="plan" viewBox="-110 -80 440 500" role="img" aria-label="Diagnostic de la variante B">'
            f'{"".join(o)}</svg>')


# Styles des meubles de P1, pour cette page et pour le plan du document.
MEUBLES_CSS = """
.armoire{fill:var(--tall);stroke:var(--ink);stroke-width:.9}
.swing{fill:var(--tri);fill-opacity:.05;stroke:var(--muted);stroke-width:.6;stroke-dasharray:3 2}
.shelf{fill:var(--wood);fill-opacity:.35;stroke:var(--ink);stroke-width:.7}
.ouvert{fill:var(--water);fill-opacity:.08;stroke:var(--water);stroke-width:.9;stroke-dasharray:5 3}
.valise{fill:none;stroke:var(--muted);stroke-width:.8;stroke-dasharray:2 2}
.trajet{fill:none;stroke:var(--flow);stroke-width:1.4;stroke-dasharray:1 3;stroke-linecap:round;opacity:.8}
.flm{fill:var(--flow)}
"""

CSS = V.CSS + MEUBLES_CSS + """
.diag{display:grid;grid-template-columns:minmax(260px,380px) 1fr;gap:16px;align-items:start;margin:12px 0 20px}
.diag svg{width:100%;height:auto;background:var(--panel);border:1px solid var(--line);border-radius:8px}
.diag ol{margin:0;padding-left:20px}
.diag li{margin:0 0 8px}
.ok{color:var(--flow);font-weight:600}
.ko{color:var(--tri);font-weight:600}
.av{color:#9A6A00;font-weight:600}
.sources{font-size:13.5px;color:var(--muted)}
@media (max-width:700px){.diag{grid-template-columns:1fr}}
"""


def _marque(tenue):
    return {True: '<span class="ok">✓</span> ', False: '<span class="ko">✗</span> ',
            None: '<span class="av">≈</span> '}[tenue]


def _verification():
    tete = "".join(f"<th>{p['k']}</th>" for p in PROPOSITIONS)
    lignes = []
    for rid, regle, seuil, _ in REGLES:
        if rid not in PROPOSITIONS[0]["verif"]:
            continue
        cells = "".join(f'<td>{_marque(p["verif"][rid][1])}{escape(p["verif"][rid][0])}</td>' for p in PROPOSITIONS)
        lignes.append(f"<tr><th>{escape(regle)}<br><small>{escape(seuil)}</small></th>{cells}</tr>")
    for titre, cle in AUTRES:
        cells = "".join(f"<td>{escape(_vol(p[cle]) if cle == 'volume' else p[cle])}</td>" for p in PROPOSITIONS)
        lignes.append(f"<tr><th>{escape(titre)}</th>{cells}</tr>")
    return f'<div class="tableau"><table><tr><th></th>{tete}</tr>{"".join(lignes)}</table></div>'


def _sources():
    vus, items = set(), []
    for _, _, _, sources in REGLES:
        for url, titre in sources:
            if url not in vus:
                vus.add(url)
                items.append(f'<li><a href="{escape(url)}">{escape(titre)}</a></li>')
    items.append('<li><a href="https://www.vente-unique.com/p/lit-escamotable-vertical-banila-couleur-chene-clair-'
                 '140x190">vente-unique, lit escamotable Banila 140 × 190 (caisson 156 × 34,5 × 207, ouvert 211)</a></li>')
    items.append('<li><a href="https://www.ikea.com/ma/fr/p/pax-2-caissons-armoire-blanc-s49494745">IKEA, PAX en 35 de '
                 'profondeur</a> et sa tringle de face KOMPLEMENT</li>')
    return f'<ul class="sources">{"".join(items)}</ul>'


def page(depuis: str = DEPUIS) -> str:
    cartes = "".join(f'<section class="carte{" retenue" if p["k"] == RETENUE else ""}" id="{p["k"]}">'
                     f'<h2>{p["k"]}. {escape(p["nom"])}{" (choisie)" if p["k"] == RETENUE else ""}</h2>{proposition_svg(p)}<p>{p["texte"]}</p></section>'
                     for p in PROPOSITIONS)
    armoire = ARMOIRE_35["y1"] - ARMOIRE_35["y0"]
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Chambre-bureau, rangements</title>
<link rel="icon" href="{relatif("favicon.svg", depuis)}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fira+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<main>
<p><a href="{relatif("bureau/amenagement/", depuis)}">← Chambre-bureau</a> ·
<a href="{relatif("bureau/amenagement/variantes.html", depuis)}">Propositions d'aménagement</a></p>
<h1>Chambre-bureau : ranger sans gêner les déplacements</h1>
<p class="chapo">La pièce sert tous les jours de bureau et quelques nuits par an de chambre d'amis. Le trajet de
tous les jours, de la porte à la chaise, doit rester direct et libre ; ceux de l'invité (vers le lit, la penderie,
la valise) passent ensuite, mais respectent les dégagements d'usage. Les rangements se placent là où ils ne coupent
aucun de ces trajets.</p>
<p class="alerte"><b>P1 choisie le 22/12/2026</b>, dans l'esprit : les détails restent à valider. Elle est dessinée dans le
<a href="{relatif("bureau/amenagement/", depuis)}">plan de la chambre-bureau</a>. Dessins, textes et vérification sont calculés
depuis les mesures relevées le 20/11/2026 (pièce de {n(M.L)} × {n(M.P)}). La largeur de la porte, {n(PORTE_W)}, est supposée.</p>

<h2>Diagnostic de la variante B</h2>
<div class="diag">{_diagnostic_svg()}<ol>
<li><b>La porte occupe {n(PORTE_W ** 2 / 1e4)} m² à l'entrée.</b> Elle s'ouvre dans la pièce : le carré de {n(PORTE_W)} × {n(PORTE_W)} où elle tourne ne
peut rien recevoir, et c'est justement le coin libre de la pièce (l'angle nord-est).</li>
<li><b>La chaise du bureau sous la fenêtre recule jusqu'au bord de ce carré.</b> Avec les {n(RECUL)} cm de recul d'usage, il reste
{JEU_PORTE} cm avant la porte ouverte : ça passe, mais tout juste.
Au mur nord, le bureau garde la lumière (de la gauche) et la chaise recule librement.</li>
<li><b>Il manque un chevet.</b> Le lit touche deux murs : une tablette de {n(TABLETTE)} en tête de lit donne la surface pour
le téléphone et la lampe sans prendre de passage.</li>
<li><b>Le décroché est la place de la valise.</b> Au pied du lit, hors de tout trajet : {n(COIN[0])} × {n(COIN[1])} une fois le lit
avancé de {n(TABLETTE)}. Une armoire de {n(armoire)} n'y laisserait que {n(COIN[0] - armoire)} pour ouvrir ses portes ; des étagères y voleraient la place
pour se tenir debout.</li>
<li><b>Le dessous du lit est le rangement le moins cher en place</b> : un lit coffre relevable n'a besoin d'aucun
dégagement pour s'ouvrir, au contraire des tiroirs (55 de plus dans le passage).</li>
</ol></div>

<h2>Trois propositions</h2>
<p class="chapo">Trajets depuis la porte en pointillés verts, débattements des portes d'armoire en tireté, passages
libres en vert (cm).</p>
<div class="grille">{cartes}</div>

<h2>Vérification</h2>
<p class="chapo"><span class="ok">✓</span> tenu, <span class="av">≈</span> tenu porte de la pièce fermée seulement.</p>
{_verification()}

<h2>Recommandation</h2>
<p class="chapo"><b>Choix du propriétaire, le 22/12/2026 : P1</b>, sans travaux. Ses deux règles marquées ≈ ne tiennent que porte
de la pièce fermée ; les solutions sont dans l'explication du <a href="{relatif("bureau/amenagement/", depuis)}#explication">plan
de la chambre-bureau</a>.</p>
<p class="chapo">L'étude du 20/11/2026 conseillait <b>P2</b> : c'est la seule où rien ne balaie l'entrée. Elle donne une armoire de
{n(ARMOIRE_58["y1"])} de profondeur et {_m(_M2["armoire_fond"])} libres devant. Elle demande de remplacer la porte battante par une
porte sur rail en applique et de vérifier que l'interrupteur n'est pas sur le mur où glisse le vantail (au sud de la porte).
<b>P3</b> si la pièce doit d'abord être un bureau : elle libère le plus de sol, au prix d'un lit à déplier à chaque visite et
d'un mur sud à vérifier.</p>

<h2>Sources</h2>
{_sources()}
</main>
</body>
</html>
"""
