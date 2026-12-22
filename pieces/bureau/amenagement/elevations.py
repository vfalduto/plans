"""Élévations de la chambre-bureau : les quatre murs, vus depuis la pièce, avec les meubles de P1 (p1.py).

Abscisse u le long du mur regardé, ordonnée SVG = H - z. nord : u = x ; est : u = y ; sud : u = L - x ; ouest : u = P - y.
Aucune hauteur de la pièce n'est relevée : plafond, porte et fenêtre portent « supposé » sur les dessins.
"""
from html import escape

from commun.dessin import f, rect, rot
from meubles import armoire_bureau as armoire
from meubles import lit_bureau as lit
from meubles import table_bureau as table
from meubles import tete_lit_bureau as tete
from pieces.bureau import piece as M
from pieces.bureau.amenagement import p1
from pieces.bureau.amenagement.dessin import _n, _texte

_DEBORD = 12                 # sol et plafond dépassent les murs de chaque côté
_POIGNEE = (3, 95, 24)       # poignée d'armoire : écart au joint, z du bas, hauteur (indicative)
_POIGNEE_PORTE = (6, 105)    # poignée de la porte : retrait depuis le bord, z (indicative)


def _rz(u0, u1, z0, z1, cls, rx=0):
    return rect(min(u0, u1), M.H - z1, max(u0, u1), M.H - z0, cls, rx)


def _ligne(cls, u0, z0, u1, z1):
    return f'<line class="{cls}" x1="{f(u0)}" y1="{f(M.H - z0)}" x2="{f(u1)}" y2="{f(M.H - z1)}"/>'


def _cote(k, a, b, label, t):
    vertical = a[0] == b[0]
    return (f'<path class="dim" d="M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}" marker-start="url(#tk-{k})" '
            f'marker-end="url(#tk-{k})"/>' + _texte(t[0], t[1], label, "dimt", extra=rot(*t) if vertical else ""))


def _largeurs(k, bornes):
    """Une chaîne de cotes au-dessus du plafond ; un petit intervalle écrit la sienne plus haut."""
    o = []
    for a, b in zip(bornes, bornes[1:]):
        o.append(_cote(k, (a, -14), (b, -14), _n(b - a), ((a + b) / 2, -17 if b - a > 14 else -24)))
    return o


def _hauteur(k, u, z, cote_gauche=True):
    x = u - 3 if cote_gauche else u + 8
    return _cote(k, (u, M.H - z), (u, M.H), _n(z), (x, M.H - z / 2))


def _cadre(longueur, ep_gauche, ep_droite, gauche, droite):
    return [_ligne("floorl", -_DEBORD, 0, longueur + _DEBORD, 0), _ligne("el-ceil", -_DEBORD, M.H, longueur + _DEBORD, M.H),
            _texte(3, 9, f"plafond {_n(M.H)}, supposé", "lblx muted", "start"),
            rect(-ep_gauche, 0, 0, M.H, "w"), rect(longueur, 0, longueur + ep_droite, M.H, "w"),
            _texte(3, M.H + 11, gauche, "lblx muted", "start"), _texte(longueur - 3, M.H + 11, droite, "lblx muted", "end")]


def _svg(k, longueur, ep, o):
    return (f'<svg class="coupe" viewBox="{f(-ep[0] - 40)} -34 {f(longueur + sum(ep) + 80)} {f(M.H + 52)}" role="img" '
            f'aria-label="{escape(ALTS[k])}"><defs><marker id="tk-{k}" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" '
            f'markerHeight="7" orient="auto"><path class="tkm" d="M2 8 L8 2" stroke-width="1.4"/></marker></defs>{"".join(o)}</svg>')


def nord():
    b, a, e = p1.BUREAU, p1.ARMOIRE, table.EP
    o = _cadre(M.L, 12, M.EP["e"], "fenêtre (ouest)", "couloir (est)")
    # bureau : plateau, deux pieds de face, chaise en pointillés
    for u in (b["x0"], b["x1"] - table.PIED):
        o.append(_rz(u, u + table.PIED, 0, table.Z1 - e, "cab"))
    o.append(_rz(b["x0"], b["x1"], table.Z1 - e, table.Z1, "cab"))
    xm = (b["x0"] + b["x1"]) / 2
    o.append(_rz(xm - table.CHAISE["l"] / 2, xm + table.CHAISE["l"] / 2, 0, 90, "ghost", 4))
    o.append(_texte(xm, M.H - 96, "Bureau", "lbl"))
    o.append(_texte(xm, M.H - 40, "chaise", "lblx muted"))
    # armoire : deux portes et leurs poignées
    o.append(_rz(a["x0"], a["x1"], 0, a["h"], "armoire", 1))
    joint = a["x0"] + a["portes"][0]
    o.append(_ligne("filet", joint, 0, joint, a["h"]))
    d, z, h = _POIGNEE
    for u in (joint - d - 1, joint + d):
        o.append(_rz(u, u + 1, z, z + h, "dark"))
    o.append(_texte(a["x0"] + a["portes"][0] / 2, M.H - 150, "Armoire", "lbl"))
    o.append(_texte(a["x0"] + a["portes"][0] / 2, M.H - 138, "à fixer au mur", "lblx muted"))
    xv = (b["x1"] + a["x0"]) / 2
    if a["x0"] - b["x1"] > 8:
        o.append(_texte(xv + 2, M.H - 40, "vide", "lblx muted", extra=rot(xv + 2, M.H - 40)))
    o += _largeurs("nord", (0, b["x1"], a["x0"], M.L))
    o.append(_hauteur("nord", -20, table.Z1))
    o.append(_hauteur("nord", M.L + M.EP["e"] + 8, a["h"], False))
    return _svg("nord", M.L, (12, M.EP["e"]), o)


def est():
    a, t, li, po = p1.ARMOIRE, p1.TETE, p1.LIT, M.PORTE
    o = _cadre(M.P, M.EP["n"], M.EP["s"], "nord", "sud")
    o.append(_rz(a["y0"], a["y1"], 0, a["h"], "armoire", 1))
    xm = (a["y0"] + a["y1"]) / 2
    o.append(_texte(xm + 2, M.H - 110, "Armoire, côté", "lbls", extra=rot(xm + 2, M.H - 110)))
    o.append(_rz(po["a"], po["b"], 0, M.H_PORTE, "appf"))
    o.append(f'<circle class="dark" cx="{f(po["a"] + _POIGNEE_PORTE[0])}" cy="{f(M.H - _POIGNEE_PORTE[1])}" r="2"/>')
    o.append(_texte((po["a"] + po["b"]) / 2, M.H - M.H_PORTE - 5, f"porte {_n(po['b'] - po['a'])} × {_n(M.H_PORTE)}, supposée", "lblx muted"))
    o.append(_rz(t["y0"], t["y1"], 0, t["h"], "shelf"))
    o.append(_rz(li["y0"], li["y1"], 0, lit.Z1, "ghost"))
    um = (t["y0"] + t["y1"]) / 2
    o.append(_texte(um, M.H - t["h"] - 6, "Tête de lit-tablette", "lbl"))
    o.append(_texte(um, M.H - lit.Z1 / 2, "lit au premier plan", "lblx muted"))
    o += _largeurs("est", (0, a["y1"], po["a"], po["b"], t["y0"], M.P))
    o.append(_hauteur("est", -M.EP["n"] - 10, a["h"]))
    o.append(_hauteur("est", M.P + M.EP["s"] + 8, t["h"], False))
    return _svg("est", M.P, (M.EP["n"], M.EP["s"]), o)


def sud():
    t, li, de = p1.TETE, p1.LIT, M.DECROCHE
    fin = M.L - de["x"]                                          # fond du décroché
    o = _cadre(fin, M.EP["e"], M.EP["o"], "couloir (est)", "façade (ouest)")
    o.append(_rz(M.L - de["x_sud"], fin, 0, M.H, "bgwall"))
    um = (M.L - de["x_sud"] + fin) / 2
    o.append(_texte(um, M.H - 130, "décroché", "lblx muted"))
    o.append(_rz(M.L - t["x1"], M.L - t["x0"], 0, t["h"], "shelf"))
    u0, u1 = M.L - li["x1"], M.L - li["x0"]
    zs = lit.COFFRE + lit.SOMMIER
    o.append(_rz(u0, u1, 0, lit.COFFRE, "cab"))
    o.append(_rz(u0, u1, lit.COFFRE, zs, "shelf"))
    o.append(_rz(u0, u1, zs, lit.Z1, "mat", 4))
    r = lit.OREILLER
    o.append(_rz(u0 + r["tete"], u0 + r["tete"] + r["p"], lit.Z1, lit.Z1 + r["h"], "pil", 5))
    xm = (u0 + u1) / 2
    o.append(_texte(xm, M.H - lit.Z1 - 20, f"Lit {_n(lit.L)} × {_n(lit.P)}, vu de côté", "lbl"))
    o.append(_texte(xm, M.H - zs - lit.MATELAS / 2 + 2, "matelas, épaisseur supposée", "lblx muted"))
    o.append(_texte(xm, M.H - lit.COFFRE / 2 + 2, f"coffre {_n(lit.COFFRE)}", "lblx"))
    o.append(_texte(M.L - t["x1"] + 2, M.H - t["h"] - 6, "tablette", "lblx", "start"))
    o += _largeurs("sud", (0, u0, u1, fin))
    o.append(_hauteur("sud", -M.EP["e"] - 10, t["h"]))
    o.append(_hauteur("sud", u1 + 10, lit.Z1, False))
    return _svg("sud", fin, (M.EP["e"], M.EP["o"]), o)


def ouest():
    b, li, de, fe = p1.BUREAU, p1.LIT, M.DECROCHE, M.FENETRE
    P = M.P
    o = _cadre(P, M.EP["s"], M.EP["n"], "sud", "nord")
    o.append(_rz(P - de["y1"], P - de["y0"], 0, M.H, "bgwall"))
    um = P - (de["y0"] + de["y1"]) / 2
    o.append(_texte(um, M.H - 130, "décroché", "lblx muted"))
    o.append(_texte(um, M.H - 121, f"{_n(-de['x'])} de profondeur", "lblx muted"))
    o.append(_rz(P - fe["y1"], P - fe["y0"], fe["allege"], fe["linteau"], "win"))
    uf = P - (fe["y0"] + fe["y1"]) / 2
    o.append(_texte(uf, M.H - (fe["allege"] + fe["linteau"]) / 2, "Fenêtre", "lbl"))
    o.append(_texte(uf, M.H - (fe["allege"] + fe["linteau"]) / 2 + 11, f"de {_n(fe['allege'])} à {_n(fe['linteau'])}, supposé", "lblx muted"))
    # bureau vu par le bout, contre le mur nord ; pied du lit
    for y in (b["y0"], b["y1"] - table.PIED):
        o.append(_rz(P - y, P - y - table.PIED, 0, table.Z1 - table.EP, "cab"))
    o.append(_rz(P - b["y0"], P - b["y1"], table.Z1 - table.EP, table.Z1, "cab"))
    o.append(_texte(P - (b["y0"] + b["y1"]) / 2, M.H - 35, "Bureau, bout", "lbls"))
    o.append(_rz(P - li["y1"], P - li["y0"], 0, lit.Z1, "ghost"))
    o.append(_texte(P - (li["y0"] + li["y1"]) / 2, M.H - lit.Z1 / 2, "pied du lit au premier plan", "lblx muted"))
    o += _largeurs("ouest", (0, P - de["y1"], P - de["y0"], P - fe["y1"], P - fe["y0"], P))
    o.append(_hauteur("ouest", -M.EP["s"] - 8, lit.Z1))
    o.append(_hauteur("ouest", P + M.EP["n"] + 8, table.Z1, False))
    return _svg("ouest", P, (M.EP["s"], M.EP["n"]), o)


ELEVATIONS = {"nord": ("Mur nord", nord), "est": ("Mur est", est), "sud": ("Mur sud", sud), "ouest": ("Mur ouest", ouest)}
TRAITS = {"nord": ((0, 0), (M.L, 0)), "est": ((M.L, 0), (M.L, M.P)), "sud": ((M.DECROCHE["x_sud"], M.P), (M.L, M.P)),
          "ouest": ((0, 0), (0, M.DECROCHE["y0"]))}
ALTS = {
    "nord": (f"Mur nord, vu depuis le lit : le bureau de {_n(table.L)} contre le mur de la fenêtre, puis {_n(p1.ARMOIRE['x0'] - p1.BUREAU['x1'])} "
             f"de vide, puis l'armoire de {_n(armoire.L)}, haute de {_n(armoire.Z1)}."),
    "est": (f"Mur est, vu depuis la fenêtre : l'armoire par le côté, la porte du couloir, la tête de lit-tablette haute de {_n(tete.Z1)}. "
            "Le lit, au premier plan, est en pointillés."),
    "sud": (f"Mur sud, vu depuis le bureau : la tablette à gauche, le lit coffre vu de côté, dessus du matelas vers {_n(lit.Z1)}, puis le "
            "décroché."),
    "ouest": ("Mur ouest, vu depuis la porte : le décroché derrière le pied du lit, la fenêtre, et le bout du bureau contre le mur nord."),
}
