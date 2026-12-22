"""Dessin de la chambre-bureau : plan des murs vu de dessus, légende et styles. Les meubles arrivent en argument.

Repère de pieces/bureau/piece.py. Les cotes sont celles du relevé du 20/11/2026, écrites avec leur décimale.
"""
from html import escape

from commun.dessin import f, rect, rot
from pieces.bureau import piece as M


def _n(v):
    """Une cote, au millimètre : « 225,4 », « 85 »."""
    v = round(v, 1)
    return f"{v:g}".replace(".", ",")


def _texte(x, y, s, cls, anchor="middle", extra=""):
    return f'<text class="{cls}" x="{f(x)}" y="{f(y)}" text-anchor="{anchor}"{extra}>{escape(s)}</text>'


def _defs():
    return ('<defs><marker id="tk-plan" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto"><path class="tkm" d="M2 8 L8 2" stroke-width="1.4"/></marker></defs>')


def _cote(a, b, t=None):
    """Cote de a à b, sa longueur écrite au milieu (décalée de 2,5 côté gauche ou dessus), tournée si verticale."""
    vertical = a[0] == b[0]
    long = abs(b[1] - a[1]) if vertical else abs(b[0] - a[0])
    t = t or (((a[0] - 2.5), (a[1] + b[1]) / 2) if vertical else ((a[0] + b[0]) / 2, a[1] - 2.5))
    return (f'<path class="dim" d="M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}" marker-start="url(#tk-plan)" '
            f'marker-end="url(#tk-plan)"/>' + _texte(t[0], t[1], _n(long), "dimt", extra=rot(*t) if vertical else ""))


def _points(p):
    return " ".join(f"{f(x)},{f(y)}" for x, y in p)


def enveloppe(coulissante=None):
    """Pièces voisines, murs, sol, porte (ouverte à 90° et son débattement) et fenêtre, sans cote.

    `coulissante` (y0, y1) : la porte battante est remplacée par un vantail coulissant en applique côté pièce, dessiné
    ouvert entre y0 et y1 le long du mur est (sa place fermée en pointillés)."""
    L, P, EP, de, po, fe = M.L, M.P, M.EP, M.DECROCHE, M.PORTE, M.FENETRE
    o = []
    # pièces voisines
    o.append(rect(L + EP["e"], -EP["n"], L + 110, P + EP["s"], "room"))
    o.append(_texte(L + 86, 300, "Couloir", "roomt"))
    o.append(rect(-EP["o"], -70, L + EP["e"], -EP["n"], "room"))
    o.append(_texte(110, -40, "Cuisine", "roomt"))
    # murs : contour extérieur plein, sol par-dessus
    xo, xd, xs = -EP["o"], de["x"] - EP["o"], de["x_sud"] - EP["o"]
    dehors = [(xo, -EP["n"]), (L + EP["e"], -EP["n"]), (L + EP["e"], P + EP["s"]), (xs, P + EP["s"]),
              (xs, de["y1"] + EP["o"]), (xd, de["y1"] + EP["o"]), (xd, de["y0"] - EP["o"]), (xo, de["y0"] - EP["o"])]
    o.append(f'<polygon class="w" points="{_points(dehors)}"/>')
    o.append(f'<polygon class="appf" points="{_points(M.SOL)}"/>')
    # porte du couloir : baie, vantail ouvert à 90° vers l'ouest depuis les paumelles au sud, débattement
    w = po["b"] - po["a"]
    o.append(rect(L, po["a"], L + EP["e"], po["b"], "baie"))
    if coulissante:
        y0, y1 = coulissante
        d = y1 - y0
        ferme = ((po["a"] + po["b"]) / 2 - d / 2, (po["a"] + po["b"]) / 2 + d / 2)
        o.append(rect(L - 5, ferme[0], L - 2, ferme[1], "ghost"))
        o.append(f'<line class="doorleaf" x1="{f(L - 3.5)}" y1="{f(y0)}" x2="{f(L - 3.5)}" y2="{f(y1)}"/>')
    else:
        arc = f'A{f(w)} {f(w)} 0 0 1 {f(L)} {f(po["a"])}'
        o.append(f'<path class="doorzone" d="M{f(L)} {f(po["b"])} L{f(L - w)} {f(po["b"])} {arc} Z"/>')
        o.append(f'<path class="doorarc" d="M{f(L - w)} {f(po["b"])} {arc}"/>')
        o.append(f'<line class="doorleaf" x1="{f(L)}" y1="{f(po["b"])}" x2="{f(L - w)}" y2="{f(po["b"])}"/>')
    xp, yp = L + 22, (po["a"] + po["b"]) / 2
    o.append(_texte(xp, yp, f"porte {_n(w)}", "lblx muted", extra=rot(xp, yp)))
    # fenêtre du mur ouest
    o.append(rect(-EP["o"], fe["y0"], 0, fe["y1"], "win"))
    o.append(f'<line class="wleaf" x1="{f(-EP["o"] / 2)}" y1="{f(fe["y0"])}" x2="{f(-EP["o"] / 2)}" '
             f'y2="{f(fe["y1"])}"/>')
    xp, yp = -EP["o"] - 8, (fe["y0"] + fe["y1"]) / 2
    o.append(_texte(xp, yp, f'fenêtre {_n(fe["y1"] - fe["y0"])}', "lblx muted", extra=rot(xp, yp)))
    return o


def plan_svg(aria, meubles="", zones=""):
    """Murs, cotes hors de la pièce (sauf celles du décroché), nom et surface ; `meubles` et `zones` posés dessus."""
    L, P, EP, de, po, fe = M.L, M.P, M.EP, M.DECROCHE, M.PORTE, M.FENETRE
    o = enveloppe()
    o.append(meubles)
    # nom et surface, à gauche des trajets
    o.append(_texte(48, 188, M.NOM, "lbl"))
    o.append(_texte(48, 199, f'{M.SURFACE:.1f} m²'.replace(".", ","), "lbls muted"))
    # cotes : nord, couloir (est), façade (ouest), décroché, sud
    o.append(_cote((0, -22), (L, -22)))
    for y0, y1 in ((0, po["a"]), (po["a"], po["b"]), (po["b"], P)):
        o.append(_cote((L + 42, y0), (L + 42, y1)))
    o.append(_cote((L + 58, 0), (L + 58, P)))
    x = -EP["o"] - 20
    o.append(_cote((x, 0), (x, fe["y0"]), (x - 2.5, fe["y0"] / 2 + 1)))
    o.append(_cote((x, fe["y0"]), (x, fe["y1"])))
    o.append(_cote((de["x"] - EP["o"] - 12, 0), (de["x"] - EP["o"] - 12, de["y0"])))
    o.append(_cote((de["x"], de["y0"] + 12), (0, de["y0"] + 12)))
    o.append(_cote((de["x"] + 10, de["y0"]), (de["x"] + 10, de["y1"]), (de["x"] + 17, (de["y0"] + de["y1"]) / 2)))
    o.append(_cote((de["x_sud"] + 10, de["y1"]), (de["x_sud"] + 10, P), (de["x_sud"] + 17, (de["y1"] + P) / 2)))
    o.append(_cote((de["x_sud"], P + EP["s"] + 12), (L, P + EP["s"] + 12)))
    o.append(_texte(de["x"] / 2, de["y0"] + 19.5, "décroché", "lblx muted"))
    role = "group" if zones else "img"
    return (f'<svg class="plan" viewBox="-130 -80 460 520" role="{role}" aria-label="{escape(aria)}">'
            f'{_defs()}{"".join(o)}{zones}</svg>')


def legende():
    items = [('<rect x="0" y="0" width="26" height="14" class="w"/>', "Murs (épaisseurs approchées)"),
             ('<rect x="0" y="0" width="26" height="14" class="win"/>', "Fenêtre"),
             ('<rect x="0" y="0" width="26" height="14" class="doorzone"/>', "Débattement de porte"),
             ('<rect x="0" y="0" width="26" height="14" class="mat"/>', "Lit"),
             ('<rect x="0" y="0" width="26" height="14" class="cab"/>', "Bureau"),
             ('<rect x="0" y="0" width="26" height="14" class="armoire"/>', "Armoire"),
             ('<rect x="0" y="0" width="26" height="14" class="shelf"/>', "Tête de lit-tablette"),
             ('<rect x="0" y="0" width="26" height="14" class="ghost"/>', "Chaise reculée"),
             ('<path d="M2 7 L24 7" class="pass"/>', "Passage (cm)"),
             ('<path d="M2 7 L24 7" class="pass trajet"/>', "Trajets depuis la porte"),
             ('<path d="M2 7 L24 7" class="dim"/>', "Cotes relevées le 20/11/2026, porte supposée (cm)")]
    return ('<div class="legend">' + "".join(f'<span><svg viewBox="0 0 26 14">{s}</svg>{t}</span>' for s, t in items)
            + "</div>")


# Styles du dessin (repris de la chambre ; le reste de la page vient de commun/site.css).
CSS = """
.legend{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13.5px;margin:6px 0}
.legend span{display:inline-flex;align-items:center;gap:6px}
.legend svg{width:26px;height:14px;flex:none}
.tkm{stroke:var(--muted)}
.room{fill:var(--line);fill-opacity:.18}
.roomt{fill:var(--muted);font-size:9px;font-weight:600}
.w{fill:var(--ink)}
.appf{fill:var(--panel);stroke:var(--ink);stroke-width:.8}
.baie{fill:var(--panel)}
.win{fill:var(--glass);stroke:var(--ink);stroke-width:.7}
.wleaf{stroke:var(--ink);stroke-width:1.2}
.doorzone{fill:var(--tri);fill-opacity:.06;stroke:none}
.doorarc{fill:none;stroke:var(--ink);stroke-width:.8}
.doorleaf{stroke:var(--ink);stroke-width:3}
.dim{stroke:var(--muted);stroke-width:.6;fill:none}
.dimt{fill:var(--muted);font-size:8px}
.lbl{font-size:9px;font-weight:600}
.lbls{font-size:7px}
.lblx{font-size:6px}
.muted{fill:var(--muted)}
.floorl{stroke:var(--ink);stroke-width:2}
.el-ceil{stroke:var(--muted);stroke-width:.8;stroke-dasharray:6 4}
.bgwall{fill:var(--line);fill-opacity:.35;stroke:none}
.filet{fill:none;stroke:var(--ink);stroke-width:.8}
.dark{fill:var(--ink)}
.sec{stroke:var(--tri);stroke-opacity:.35;stroke-width:.9;stroke-dasharray:10 3 2 3;fill:none}
"""
