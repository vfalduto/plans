# Chambre-bureau : page annexe rangements.html, l'étude des rangements menée comme une architecte d'intérieur (écrite
# par commun/construction.py à côté du document, `Annexe` de document.py).
#
# Demandes du 20/11/2026 : « propose différents plans afin de rajouter du rangement ; tu peux déplacer le bureau sur
# le mur nord », puis « recommence comme un professionnel de l'aménagement : penser aux usages, la priorité est le
# déplacement dans la pièce ». D'où : un diagnostic des déplacements de la variante B, des règles de dégagement
# sourcées (REGLES), trois propositions vérifiées contre ces règles (PROPOSITIONS), une recommandation.
#
# Le lit reste un 140 × 190 de chambre d'amis. Repère de pieces/bureau/piece.py : x vers l'est depuis le mur de la
# fenêtre, y vers le sud depuis le mur nord. Volumes bruts, en litres.

import math
from html import escape

from commun.dessin import degage, rect, rot, text
from commun.gabarit import relatif
from pieces.bureau import piece as M
from pieces.bureau.amenagement import dessin
from pieces.bureau.amenagement import variantes as V

DEPUIS = "bureau/amenagement/rangements.html"
B = V.variante("B")
PORTE_W = M.PORTE["b"] - M.PORTE["a"]
PORTE_X = M.L - PORTE_W                  # bord ouest du débattement de la porte battante
RECUL = 75                               # recul de la chaise de bureau (REGLES)

# ------------------------------------------------------------------ meubles
# Bureau au mur nord, contre le mur ouest : la fenêtre est à gauche quand on est assis, la chaise recule de 75 hors du
# débattement de la porte (x ≥ 136,1).
BUREAU = V._bureau(0, 0, "n", recul=RECUL)
# Lit de B décalé de 15 vers l'ouest pour une tête de lit-tablette de 15 au mur est (chevet, lampe, prise).
TABLETTE = 15
LIT = V._lit(M.L - TABLETTE - V.LIT[1], M.P - V.LIT[0], "e")              # x 4,1 → 194,1, y 235,4 → 375,4
TETE = dict(x0=M.L - TABLETTE, x1=M.L, y0=LIT["y0"], y1=LIT["y1"], h=75)
# Armoires du commerce dans l'angle nord-est (largeur 75, entre le bureau et le mur est ; h 201) : 35 de profondeur
# (tringle de face) quand la porte reste battante, 58 (tringle classique) quand elle coulisse. Portes de 50 et 25.
ARMOIRE_35 = dict(x0=M.L - 75, x1=M.L, y0=0, y1=35, h=201, portes=(50, 25))
ARMOIRE_58 = dict(x0=M.L - 75, x1=M.L, y0=0, y1=58, h=201, portes=(50, 25))
# Lit coffre : coffre de 25 sous le sommier relevable (vérins), on le soulève depuis le côté nord.
COFFRE_H = 25
# Porte coulissante en applique : vantail de 78 (73 + 5 de recouvrement), ouvert vers le sud le long du mur est.
COULISSANTE = (M.PORTE["b"] - 0.5, M.PORTE["b"] - 0.5 + PORTE_W + 5)
# Lit escamotable vertical 140 × 190 sur le mur sud (maçonné) : caisson 156 × 34,5, h 207 ; ouvert, 211 depuis le mur
# (fiche vente-unique Banila). Calé contre le mur est ; le couchage est centré dans le caisson.
ESCAMOTABLE = dict(x0=M.L - 156, x1=M.L, y0=M.P - 34.5, y1=M.P, h=207, ouvert=211)
LIT_OUVERT = dict(x0=ESCAMOTABLE["x0"] + 8, x1=ESCAMOTABLE["x1"] - 8, y0=M.P - ESCAMOTABLE["ouvert"],
                  y1=ESCAMOTABLE["y0"])
# Place d'une valise ouverte posée au sol.
VALISE = (70, 45)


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
PROPOSITIONS = [
    dict(k="P1", nom="Sans travaux : bureau au nord, armoire peu profonde à l'entrée",
         armoire=ARMOIRE_35, coulissante=None, escamotable=False,
         passages=[((100, BUREAU["y1"] + RECUL), (100, LIT["y0"])),
                   ((172, M.PORTE["b"]), (172, LIT["y0"])),
                   ((172, ARMOIRE_35["y1"]), (172, M.PORTE["a"])),
                   ((M.DECROCHE["x"], 300), (LIT["x0"], 300))],
         verif={"lit": ("79 côté nord", True), "chaise": ("75, hors de la porte", True),
                "armoire": ("48 porte de la pièce ouverte, 200 fermée", None)},
         penderie="75 de tringle de face (35 de profondeur)", travaux="aucun : armoire fixée au mur",
         volume=_litres(ARMOIRE_35, ARMOIRE_35["h"]) + _litres(LIT, COFFRE_H),
         texte="Le bureau passe au mur nord : la fenêtre éclaire de la gauche et la chaise recule de 75 sans entrer "
               "dans le débattement de la porte, ce qui n'était pas le cas sous la fenêtre (60). Dans l'angle qui "
               "reste, une armoire de 75 × 35 seulement : plus profonde, sa façade et celle de la porte de la pièce "
               "se gêneraient. Le lit, en coffre, glisse de 15 vers l'ouest pour une tête de lit-tablette qui sert "
               "de chevet. Le décroché reste vide : c'est la place de la valise, au pied du lit."),
    dict(k="P2", nom="Porte coulissante : on récupère l'entrée pour une vraie armoire",
         armoire=ARMOIRE_58, coulissante=COULISSANTE, escamotable=False,
         passages=[((172, ARMOIRE_58["y1"]), (172, LIT["y0"])),
                   ((100, BUREAU["y1"] + RECUL), (100, LIT["y0"])),
                   ((M.DECROCHE["x"], 300), (LIT["x0"], 300))],
         verif={"lit": ("85 côté nord, sans porte qui balaie", True), "chaise": ("75", True),
                "armoire": ("177 jusqu'au lit", True)},
         penderie="75 de tringle classique (58 de profondeur)",
         travaux="porte sur rail en applique ; interrupteur et prises du mur est à vérifier",
         volume=_litres(ARMOIRE_58, ARMOIRE_58["h"]) + _litres(LIT, COFFRE_H),
         texte="Le vrai défaut de la pièce est la porte : elle balaie un carré de 73 cm juste à l'entrée, là où "
               "l'on circule et où l'on rangerait. Montée sur un rail en applique, côté pièce, elle glisse vers le "
               "sud le long du mur est, jusqu'à 2 cm de la tête de lit. L'angle nord-est reçoit alors une armoire "
               "de 58 de profondeur, avec 1,77 m libres devant elle. Pour le reste, comme P1 : bureau au nord, lit "
               "coffre et tête de lit-tablette, valise dans le décroché."),
    dict(k="P3", nom="Lit escamotable : la pièce redevient un bureau dans la journée",
         armoire=ARMOIRE_35, coulissante=None, escamotable=True,
         passages=[((0, 250), (LIT_OUVERT["x0"], 250)),
                   ((172, M.PORTE["b"]), (172, LIT_OUVERT["y0"]))],
         verif={"lit": ("61 côté ouest, lit ouvert", True), "chaise": ("75 (rangée la nuit)", True),
                "armoire": ("48 porte de la pièce ouverte, 200 fermée", None)},
         penderie="75 de tringle de face (35 de profondeur)",
         travaux="lit fixé au mur sud (maçonné, à vérifier), hauteur sous plafond ≥ 210",
         volume=_litres(ARMOIRE_35, ARMOIRE_35["h"]),
         texte="Pour quelques nuits par an, un lit fixe prend 2,7 m² tous les jours. Un lit escamotable vertical "
               "de 140 × 190 se replie dans un caisson de 35 contre le mur sud, le plus solide : le jour, il reste "
               "1,9 m libres entre la chaise et le caisson. Ouvert, il arrive à 8 cm du vantail de la porte et se "
               "prend par le côté ouest (61) ; la chaise est alors rangée sous le bureau. Il n'y a pas de coffre ; "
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
    o.append(text(xm, a["y1"] / 2 + 1, f'Armoire 75 × {a["y1"] - a["y0"]}', "lblx"))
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
    x0, y0 = M.DECROCHE["x"] + 4, M.DECROCHE["y0"] + 20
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
        lit = (110, LIT["y0"] - 25)
        vers_lit = [entree, (150, entree[1] + 60), lit]
    armoire = ((p["armoire"]["x0"] + p["armoire"]["x1"]) / 2, p["armoire"]["y1"] + 18)
    o = []
    for pts in ([entree, chaise], vers_lit, [entree, armoire]):
        o.append('<polyline class="trajet" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
                 + '" marker-end="url(#fl-r)"/>')
    return "".join(o)


def proposition_svg(p):
    o = ['<defs><marker id="fl-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" '
         'orient="auto"><path class="flm" d="M0 0 L10 5 L0 10 Z"/></marker></defs>']
    o += dessin.enveloppe(p["coulissante"])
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
    return (f'<svg class="plan" viewBox="-110 -80 440 500" role="img" '
            f'aria-label="{escape(p["k"] + " : " + p["nom"])}">{"".join(o)}</svg>')


def _diagnostic_svg():
    """B tel qu'il est : la chaise sous la fenêtre recule dans le débattement de la porte (zone en rouge)."""
    o = dessin.enveloppe()
    o.append(V._lit_svg(B["lit"]))
    bu = V._bureau(0, 21, "o", recul=RECUL)
    o.append(V._bureau_svg(bu))
    x0, y0 = PORTE_X, (bu["y0"] + bu["y1"]) / 2 - 35
    o.append(rect(x0, max(y0, M.PORTE["a"]), bu["x1"] + RECUL, (bu["y0"] + bu["y1"]) / 2 + 35, "conflit"))
    o.append(text(130, 175, "la chaise reculée de 75", "lblx coupe"))
    o.append(text(130, 183, "entre dans le débattement de la porte", "lblx coupe"))
    return (f'<svg class="plan" viewBox="-110 -80 440 500" role="img" aria-label="Diagnostic de la variante B">'
            f'{"".join(o)}</svg>')


CSS = V.CSS + """
.armoire{fill:var(--tall);stroke:var(--ink);stroke-width:.9}
.swing{fill:var(--tri);fill-opacity:.05;stroke:var(--muted);stroke-width:.6;stroke-dasharray:3 2}
.shelf{fill:var(--wood);fill-opacity:.35;stroke:var(--ink);stroke-width:.7}
.ouvert{fill:var(--water);fill-opacity:.08;stroke:var(--water);stroke-width:.9;stroke-dasharray:5 3}
.valise{fill:none;stroke:var(--muted);stroke-width:.8;stroke-dasharray:2 2}
.trajet{fill:none;stroke:var(--flow);stroke-width:1.4;stroke-dasharray:1 3;stroke-linecap:round;opacity:.8}
.flm{fill:var(--flow)}
.conflit{fill:var(--tri);fill-opacity:.25;stroke:var(--tri);stroke-width:.8}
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
    cartes = "".join(f'<section class="carte{" retenue" if p["k"] == "P2" else ""}" id="{p["k"]}">'
                     f'<h2>{p["k"]}. {escape(p["nom"])}</h2>{proposition_svg(p)}<p>{p["texte"]}</p></section>'
                     for p in PROPOSITIONS)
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
<p class="alerte"><b>Mesures relevées le 20/11/2026</b> (pièce de 225,4 × 378 au lieu de 209,1 × 375,4) : les
dessins et les passages en vert sont à jour ; les chiffres écrits dans les textes et la vérification datent du plan
du logement et sont à revoir.</p>

<h2>Diagnostic de la variante B</h2>
<div class="diag">{_diagnostic_svg()}<ol>
<li><b>La porte balaie 0,53 m² à l'entrée.</b> Elle s'ouvre dans la pièce : le carré de 73 × 73 qu'elle couvre ne
peut rien recevoir, et c'est justement le coin libre de la pièce (l'angle nord-est).</li>
<li><b>La chaise du bureau sous la fenêtre recule dans ce carré.</b> Avec les 75 cm de recul d'usage, elle bute sur
la porte ; B la limitait à 60. Au mur nord, le bureau garde la lumière (de la gauche) et la chaise recule librement.</li>
<li><b>Il manque un chevet.</b> Le lit touche deux murs : une tablette de 15 en tête de lit donne la surface pour
le téléphone et la lampe sans prendre de passage.</li>
<li><b>Le décroché est la place de la valise.</b> Au pied du lit, hors de tout trajet : 63 × 116 une fois le lit
avancé de 15. Une armoire n'y tiendrait pas (rien pour ouvrir ses portes) ; des étagères y voleraient la place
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
<p class="chapo"><b>P2.</b> C'est la seule où rien ne balaie l'entrée : on entre, on range, on s'assoit, sans
croiser une porte. Elle donne une vraie armoire de 58 de profondeur et 1,77 m libres devant. Elle demande de
remplacer la porte battante par une porte sur rail en applique et de vérifier que l'interrupteur n'est pas sur le
mur où glisse le vantail (au sud de la porte). Sans travaux, <b>P1</b> tient toutes les règles tant que la porte de
la pièce est fermée. <b>P3</b> si la pièce doit d'abord être un bureau : elle libère le plus de sol, au prix d'un
lit à déplier à chaque visite et d'un mur sud à vérifier.</p>

<h2>Sources</h2>
{_sources()}
</main>
</body>
</html>
"""
