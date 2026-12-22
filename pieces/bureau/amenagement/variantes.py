# Chambre-bureau : page annexe variantes.html, trois propositions d'aménagement (chambre d'amis + bureau), écrite par
# commun/construction.py à côté du document (`Annexe` de document.py).
#
# Étape du 20/11/2026 : la variante B a été retenue, puis P1 (page Rangements) l'a remplacée le 22/12/2026.
#
# Meubles demandés le 20/11/2026 : un lit de 140 (chambre d'amis) et le bureau existant, 130 × 75 de mémoire. Le lit
# est dessiné à la taille du matelas, 140 × 190 ; un cadre ou une tête de lit ajoutent 5 à 10 cm.
#
# Repère de pieces/bureau/piece.py : x vers l'est depuis le mur de la fenêtre, y vers le sud depuis le mur nord.

import math
from html import escape

from commun.dessin import degage, rect, text
from commun.gabarit import relatif
from meubles import lit_bureau, table_bureau
from pieces.bureau import piece as M
from pieces.bureau.amenagement import dessin

DEPUIS = "bureau/amenagement/variantes.html"
LIT = (lit_bureau.L, lit_bureau.P)                              # matelas : largeur, longueur
BUREAU = (table_bureau.L, table_bureau.P)                       # plateau : largeur, profondeur
CHAISE = (table_bureau.CHAISE["l"], table_bureau.CHAISE["p"])   # assise vue de dessus : largeur, profondeur
RECUL = 70                       # place de la chaise reculée, depuis le bord du bureau
RECUL_B = 75                     # variante B : 75 (l'usage) tient hors du débattement de la porte, à 2 cm près
SURFACE_DPE = 9.20               # m², annoncée par le DPE
RETENUE = "B"                    # choisie le 20/11/2026, remplacée par P1 (rangements.py) le 22/12/2026

# Débattement de la porte : x ≥ PORTE_X, y de PORTE_Y0 à PORTE_Y1 (vantail ouvert à 90° le long de y PORTE_Y1).
PORTE_X = M.L - (M.PORTE["b"] - M.PORTE["a"])
PORTE_Y0, PORTE_Y1 = M.PORTE["a"], M.PORTE["b"]


def _lit(x0, y0, tete):
    """Lit posé par son coin nord-ouest ; `tete` : mur de la tête (n, s, e). Le lit est en long (nord-sud) sauf tête à l'est."""
    w, l = LIT
    x1, y1 = (x0 + l, y0 + w) if tete == "e" else (x0 + w, y0 + l)
    return dict(x0=x0, x1=x1, y0=y0, y1=y1, tete=tete)


def _bureau(x0, y0, face, recul=RECUL):
    """Bureau posé par son coin nord-ouest ; `face` : mur auquel on fait face assis (n, s, o). Contre un mur nord ou sud,
    il est en long est-ouest ; contre le mur ouest, en long nord-sud."""
    w, p = BUREAU
    x1, y1 = (x0 + p, y0 + w) if face == "o" else (x0 + w, y0 + p)
    return dict(x0=x0, x1=x1, y0=y0, y1=y1, face=face, recul=recul)


_COTE, _FOND = M.L - LIT[0], -M.DECROCHE["x"]                     # à côté d'un lit en long nord-sud ; profondeur du décroché
_NORD_B = M.P - LIT[0] - PORTE_Y1                                 # de la porte ouverte au lit de B
_BUTEE = (math.degrees(math.asin(_COTE / (PORTE_Y1 - PORTE_Y0))) if _COTE < PORTE_Y1 - PORTE_Y0 else None)
_PORTE_C = "s'ouvre à 90°" if _BUTEE is None else f"bute sur le lit vers {_BUTEE:.0f}°"


def _n(v):
    return dessin._n(v)


# Chaque variante : nom, lit, bureau, passages (a, b, libellé ou None), texte HTML, et l'angle d'ouverture de la porte
# s'il est limité par un meuble.
VARIANTES = [
    dict(k="A", nom="Lit contre le mur est, tête au sud ; bureau au mur nord",
         lit=_lit(M.L - LIT[0], M.P - LIT[1], "s"), bureau=_bureau(0, 0, "n"),
         passages=[((100, BUREAU[1]), (100, M.P - LIT[1]), None),
                   ((0, 200), (M.L - LIT[0], 200), None),
                   ((M.DECROCHE["x"], 275), (M.L - LIT[0], 275), None),
                   ((172, PORTE_Y1), (172, M.P - LIT[1]), None)],
         texte="En entrant, le lit est à gauche, pied vers la porte ; la porte s'ouvre en grand. Le lit se prend par son grand côté ouest "
               f"({_n(_COTE)} cm, {_n(_COTE + _FOND)} au droit du décroché). Le bureau fait face au mur nord, la fenêtre à gauche : la lumière "
               "vient du bon côté pour un droitier. Le décroché reste libre à côté du lit : valise, fauteuil, ou une "
               f"penderie d'au plus {_n(M.DECROCHE['y1'] - M.DECROCHE['y0'])} × {_n(_FOND)}."),
    dict(k="B", nom="Lit dans l'angle sud-est, tête à l'est ; bureau face à la fenêtre",
         lit=_lit(M.L - LIT[1], M.P - LIT[0], "e"), bureau=_bureau(0, (M.FENETRE["y0"] + M.FENETRE["y1"] - BUREAU[0]) / 2, "o", recul=RECUL_B),
         passages=[((40, (M.FENETRE["y0"] + M.FENETRE["y1"] + BUREAU[0]) / 2), (40, M.P - LIT[0]), None),
                   ((172, PORTE_Y1), (172, M.P - LIT[0]), None),
                   ((M.DECROCHE["x"], 290), (M.L - LIT[1], 290), None)],
         texte="Le lit, en long contre le mur sud, libère tout le milieu de la pièce : c'est la variante la plus "
               f"dégagée. Il ne se prend que par son grand côté nord ({_n(_NORD_B)} cm devant la porte) ; à deux, celui du fond "
               "passe par-dessus. Le bureau est sous la fenêtre, centré sur elle, lumière de face et vue dehors ; "
               f"la chaise recule de {RECUL_B}, juste avant le débattement de la porte. Le décroché fait un coin de {_n(M.L - LIT[1] + _FOND)} cm au pied "
               "du lit."),
    dict(k="C", nom="Lit tête au nord, sous la fenêtre ; bureau au mur sud",
         lit=_lit(0, 0, "n"), bureau=_bureau(M.L - BUREAU[0], M.P - BUREAU[1], "s"),
         passages=[((LIT[0], 170), (M.L, 170), None),
                   ((110, LIT[1]), (110, M.P - BUREAU[1]), None)],
         porte_max=_BUTEE,
         texte="Le coin nuit au nord, le coin bureau au sud. Le lit longe le mur de la fenêtre et ne se prend que par "
               f"son côté est ({_n(_COTE)} cm) ; la porte {_PORTE_C}. Le bureau, au fond, "
               "tourne le dos à la fenêtre : c'est le plus sombre. Le décroché reste libre à côté du bureau "
               "(bibliothèque, fauteuil)."),
]

# Comparaison, une ligne par critère : (critère, A, B, C).
COMPARAISON = [
    ("Accès au lit", f"un grand côté ({_n(_COTE)}) et le pied", f"un grand côté ({_n(_NORD_B)})", f"un grand côté ({_n(_COTE)})"),
    ("Porte", "s'ouvre à 90°", "s'ouvre à 90°", _PORTE_C),
    ("Bureau", "face au mur, fenêtre à gauche", "face à la fenêtre", "dos à la fenêtre, au fond"),
    ("Chaise", f"recule de {RECUL}", f"recule de {RECUL_B}", f"recule de {RECUL}"),
    ("Décroché", "à côté du lit", "au pied du lit", "à côté du bureau"),
    ("Milieu de la pièce", "passage", "libre", "passage"),
]


def _lit_svg(b):
    w, l = b["x1"] - b["x0"], b["y1"] - b["y0"]
    o = [rect(b["x0"], b["y0"], b["x1"], b["y1"], "mat", 4)]
    t = b["tete"]
    if t in "ns":
        yo = b["y0"] + 6 if t == "n" else b["y1"] - 6 - 34
        for k in range(2):
            x = b["x0"] + 5 + k * (w - 10) / 2
            o.append(rect(x + 2, yo, x + (w - 10) / 2 - 2, yo + 34, "pil", 6))
        yc0, yc1 = (b["y0"] + 50, b["y1"] - 4) if t == "n" else (b["y0"] + 4, b["y1"] - 50)
        o.append(rect(b["x0"] + 3, yc0, b["x1"] - 3, yc1, "duvet", 4))
        o.append(rect(b["x0"], b["y0"] if t == "n" else b["y1"] - 3, b["x1"], b["y0"] + 3 if t == "n" else b["y1"],
                      "head"))
        cx, cy = (b["x0"] + b["x1"]) / 2, (yc0 + yc1) / 2
    else:   # tête à l'est
        xo = b["x1"] - 6 - 34
        for k in range(2):
            y = b["y0"] + 5 + k * (l - 10) / 2
            o.append(rect(xo, y + 2, xo + 34, y + (l - 10) / 2 - 2, "pil", 6))
        o.append(rect(b["x0"] + 4, b["y0"] + 3, b["x1"] - 50, b["y1"] - 3, "duvet", 4))
        o.append(rect(b["x1"] - 3, b["y0"], b["x1"], b["y1"], "head"))
        cx, cy = (b["x0"] + b["x1"] - 50) / 2, (b["y0"] + b["y1"]) / 2
    o.append(text(cx, cy, f"Lit {LIT[0]} × {LIT[1]}", "lbl"))
    return "".join(o)


def _bureau_svg(b):
    o = [rect(b["x0"], b["y0"], b["x1"], b["y1"], "cab", 2)]
    cw, cp = CHAISE
    xm, ym = (b["x0"] + b["x1"]) / 2, (b["y0"] + b["y1"]) / 2
    if b["face"] == "n":
        ch, zr = (xm - cw / 2, b["y1"] + 6, xm + cw / 2, b["y1"] + 6 + cp), (xm - 35, b["y1"], xm + 35, b["y1"] + b["recul"])
    elif b["face"] == "s":
        ch, zr = (xm - cw / 2, b["y0"] - 6 - cp, xm + cw / 2, b["y0"] - 6), (xm - 35, b["y0"] - b["recul"], xm + 35, b["y0"])
    else:   # face à l'ouest
        ch, zr = (b["x1"] + 6, ym - cw / 2, b["x1"] + 6 + cp, ym + cw / 2), (b["x1"], ym - 35, b["x1"] + b["recul"], ym + 35)
    o.append(rect(*zr, "ghost"))
    o.append(rect(*ch, "chaise", 8))
    long = b["face"] == "o"
    extra = f' transform="rotate(-90 {xm} {ym})"' if long else ""
    o.append(text(xm, ym + 2, f"Bureau {BUREAU[0]} × {BUREAU[1]}", "lbls", extra=extra))
    return "".join(o)


def _porte_bloquee(v):
    """Vantail à l'angle où il bute sur le lit (variante C), en rouge."""
    if v.get("porte_max") is None:
        return ""
    a = math.radians(v["porte_max"])
    w = PORTE_Y1 - PORTE_Y0
    x, y = M.L - w * math.sin(a), PORTE_Y1 - w * math.cos(a)
    return (f'<line class="butee" x1="{M.L}" y1="{PORTE_Y1}" x2="{x:.1f}" y2="{y:.1f}"/>'
            + text(x - 4, y - 4, f'butée {v["porte_max"]:.0f}°', "lblx coupe", "end"))


def meubles_svg(v):
    """Lit, bureau et chaise, vantail bloqué et passages de la variante `v`, sans les murs."""
    o = [_lit_svg(v["lit"]), _bureau_svg(v["bureau"]), _porte_bloquee(v)]
    o += [degage(a, b, lib or _n(math.dist(a, b))) for a, b, lib in v["passages"]]
    return "".join(o)


def variante(k):
    return next(v for v in VARIANTES if v["k"] == k)


def variante_svg(v):
    o = dessin.enveloppe()
    o.append(meubles_svg(v))
    return (f'<svg class="plan" viewBox="-110 -80 440 500" role="img" aria-label="{escape("Variante " + v["k"] + " : " + v["nom"])}">'
            f'{"".join(o)}</svg>')


MEUBLES_CSS = """
.mat{fill:var(--panel);stroke:var(--ink);stroke-width:.6}
.pil{fill:var(--panel);stroke:var(--ink);stroke-width:.6}
.duvet{fill:var(--water);fill-opacity:.16;stroke:var(--water);stroke-width:.6}
.head{fill:var(--wood);fill-opacity:.6;stroke:none}
.cab{fill:var(--cab);stroke:var(--ink);stroke-width:.8}
.chaise{fill:var(--tall);stroke:var(--ink);stroke-width:.6}
.ghost{fill:none;stroke:var(--muted);stroke-width:.8;stroke-dasharray:4 3}
.butee{stroke:var(--tri);stroke-width:2.5}
.coupe{fill:var(--tri);font-weight:600}
.pass{fill:none;stroke:var(--flow);stroke-width:.9}
.passm{fill:var(--flow)}
.passt{fill:var(--flow);font-size:7px;font-weight:600}
"""

CSS = dessin.CSS + MEUBLES_CSS + """
:root{--paper:#EEF0EC;--panel:#FFFFFF;--ink:#1D2A33;--muted:#5E6B73;--line:#CCD3CE;--wood:#B07A45;--water:#2F7FB5;
--tri:#C8412C;--flow:#2E8B57;--cab:#ECE6DA;--tall:#D8CFBD;--glass:#CFE4F2}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 "Fira Sans",system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:16px}
a{color:var(--ink)}
h1{font-size:26px;margin:8px 0 4px}
h2{font-size:20px;margin:0 0 6px}
.chapo{max-width:780px}
.alerte{border-left:4px solid var(--tri);background:var(--panel);padding:8px 12px;max-width:780px}
.grille{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px;margin:16px 0}
.carte{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px}
.carte.retenue{border:2px solid var(--flow)}
.carte svg{width:100%;height:auto;display:block}
.carte p{font-size:14.5px;margin:6px 0 0}
table{border-collapse:collapse;background:var(--panel);font-size:14.5px;width:100%;max-width:980px}
th,td{border:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}
th{background:var(--paper)}
.tableau{overflow-x:auto}
"""


def page(depuis: str = DEPUIS) -> str:
    cartes = "".join(f'<section class="carte{" retenue" if v["k"] == RETENUE else ""}" id="{v["k"]}">'
                     f'<h2>{v["k"]}. {escape(v["nom"])}{" (retenue le 20/11/2026)" if v["k"] == RETENUE else ""}</h2>'
                     f'{variante_svg(v)}<p>{v["texte"]}</p></section>' for v in VARIANTES)
    tete = "".join(f"<th>{v['k']}</th>" for v in VARIANTES)
    lignes = "".join(f"<tr><th>{escape(c)}</th>" + "".join(f"<td>{escape(x)}</td>" for x in xs) + "</tr>"
                     for c, *xs in COMPARAISON)
    ecart = f"{M.SURFACE:.1f}".replace(".", ",")
    dpe = f"{SURFACE_DPE:.2f}".replace(".", ",")
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Chambre-bureau, propositions</title>
<link rel="icon" href="{relatif("favicon.svg", depuis)}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fira+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<main>
<p><a href="{relatif("bureau/amenagement/", depuis)}">← Chambre-bureau</a></p>
<h1>Chambre-bureau : trois aménagements</h1>
<p class="chapo">Chambre d'amis avec un lit de {LIT[0]} (matelas {LIT[0]} × {LIT[1]}, dessiné sans cadre) et le bureau
de {BUREAU[0]} × {BUREAU[1]}. La chaise est dessinée devant le bureau, sa place reculée en pointillés ; les
passages libres sont en vert, en cm.</p>
<p class="alerte"><b>Étape passée.</b> La variante {RETENUE}, retenue le 20/11/2026, a servi de départ à la page
<a href="{relatif("bureau/amenagement/rangements.html", depuis)}">Rangements</a> ; sa proposition P1, choisie le 22/12/2026, l'a
remplacée. Dessins et chiffres sont calculés depuis les mesures relevées le 20/11/2026 : {ecart} m² (DPE {dpe}).</p>
<div class="grille">{cartes}</div>
<h2>Comparaison</h2>
<div class="tableau"><table><tr><th></th>{tete}</tr>{lignes}</table></div>
<p class="chapo"><b>{RETENUE} retenue</b> le 20/11/2026, puis remplacée le 22/12/2026 par P1 : c'est le plan de la
<a href="{relatif("bureau/amenagement/", depuis)}">chambre-bureau</a>.</p>
</main>
</body>
</html>
"""
