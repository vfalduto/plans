"""Dessins d'un meuble (commun/meuble.py), tirés de ses planches : face, profil coupé, dessus, iso, panneaux de découpe.

La géométrie est automatique : `projeter` dessine les planches de la plus lointaine à la plus proche. Les annotations
(cotes choisies, noms, flèches) restent posées à la main par la fiche, avec les fonctions U et V qui placent un point.
`trois_vues` suffit à un meuble sans annotation : cotes hors tout seulement.
"""
import math
import re
from html import escape

from commun import dessin as _commun
from commun.dessin import f, rect, text
from commun.meuble import MATIERES, aretes, cote, hors_tout, ordre

# matière -> classe des rectangles (CSS ci-dessous)
CLASSES = {"chene": "shelfc", "chene_v": "shelfc", "contreplaque": "shelfc", "melamine_chene": "shelfc",
           "melamine": "mel", "fibre": "hdf", "noir": "mont", "noir_gris": "mont", "pin_noir": "mont", "acier": "acier"}

CSS = """svg.enf text{font-family:var(--texte);fill:var(--ink)}
svg.enf .dim{stroke:var(--muted);stroke-width:.6;fill:none}
svg.enf .dimt{fill:var(--muted);font-family:var(--ui);font-weight:600;font-variant-numeric:tabular-nums;font-size:10px}
svg.enf .t{font-size:11.5px}svg.enf .ts{font-size:10px}svg.enf .tx{font-size:8.5px}svg.enf .tb{font-size:12px;font-weight:700}
svg.enf .inv{fill:#F7F8F6}
svg.enf .muted{fill:var(--muted)}
svg.enf .floorl{stroke:var(--ink);stroke-width:2}
svg.enf .mur-h{fill:var(--line);fill-opacity:.6;stroke:var(--muted);stroke-width:.5}
svg.enf .mont{fill:#26262A;stroke:var(--ink);stroke-width:.4}
svg.enf .shelfc{fill:var(--wood);stroke:var(--ink);stroke-width:.6}
svg.enf .cab{fill:var(--cab);stroke:var(--ink);stroke-width:.7}
svg.enf .dark{fill:var(--ink)}
svg.enf .acier{fill:#8E9399;stroke:var(--ink);stroke-width:.4}
svg.enf .acierh{fill:none;stroke:#5E6369;stroke-width:.8;stroke-dasharray:2 1.5}
svg.enf .upper{fill:none;stroke:var(--ink);stroke-width:.8;stroke-dasharray:3 2}
svg.enf .sofa{fill:#C9BFAE;stroke:var(--ink);stroke-width:.8}
svg.enf .vinyl{fill:#2B2B2E;fill-opacity:.75;stroke:var(--ink);stroke-width:.4}
svg.enf .mel{fill:var(--panel);stroke:var(--ink);stroke-width:.7}
svg.enf .hdf{fill:#8A6E52;stroke:var(--ink);stroke-width:.3}
svg.enf .hdfl{fill:#8A6E52;fill-opacity:.18;stroke:none}
svg.enf .chute{fill:var(--line);fill-opacity:.3;stroke:var(--muted);stroke-width:.6}
svg.enf .ouv{fill:none;stroke:var(--muted);stroke-width:.7;stroke-dasharray:4 3}
svg.enf .arc{fill:none;stroke:var(--tri);stroke-width:.9;stroke-dasharray:4 2}
svg.enf .porteo{fill:var(--wood);fill-opacity:.25;stroke:var(--tri);stroke-width:.7;stroke-dasharray:3 2}
svg.enf .fl{stroke:var(--muted);stroke-width:.6}
svg.enf .fl2{stroke:var(--tri);stroke-width:.9;fill:none;marker-end:url(#fleche)}
svg.enf .flm{fill:var(--tri)}
.lg{display:inline-block;width:14px;height:10px;border:1px solid var(--ink);vertical-align:-1px;margin:0 4px 0 10px}
.lg.chene{background:var(--wood)}.lg.mel{background:var(--panel)}.lg.chute{background:var(--line)}
.schema{margin:14px 0;max-width:1120px}.schema svg{display:block;width:100%;height:auto}
svg.enf .loin{fill-opacity:.3;stroke-opacity:.35}
"""

FLECHE = ('<defs><marker id="fleche" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
          'orient="auto-start-reverse"><path class="flm" d="M0,0 L10,5 L0,10 z"/></marker></defs>')


# ------------------------------------------------------------------ cotes et cadre
def cote_h(x0, x1, y, label=None, t=3):
    """Cote horizontale de commun/dessin.py ; sans libellé, la longueur à la virgule (« 204,5 »)."""
    return _commun.cote_h(x0, x1, y, label or cote(abs(x1 - x0)), t)


def cote_v(y0, y1, x, label=None, t=3):
    """Cote verticale de commun/dessin.py ; sans libellé, la longueur à la virgule (« 254,5 »)."""
    return _commun.cote_v(y0, y1, x, label or cote(abs(y1 - y0)), t)


def cote_v_mince(y0, y1, x, label, cote_a_droite=False):
    """Cote verticale d'une épaisseur trop mince pour son libellé (1,8) : le libellé est écrit à plat, à côté."""
    base = cote_v(y0, y1, x, label)
    traits = base[:base.index("<text")]
    cote_a = "start" if cote_a_droite else "end"
    return traits + text(x + (5 if cote_a_droite else -5), (y0 + y1) / 2 + 2, label, "dimt", cote_a)


def boite(x0, y0, x1, y1, cls):
    """Rectangle, coins donnés dans n'importe quel ordre."""
    return rect(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), cls)


def svg(vb, corps, label):
    return f'<svg class="enf" viewBox="{vb}" role="img" aria-label="{escape(label, quote=True)}">{corps}</svg>'


def en_cm(dessin, k):
    """Le dessin à l'échelle du centimètre, pour Mesurer : viewBox divisé par k, contenu réduit d'autant."""
    def vb(m):
        return 'viewBox="' + " ".join(f"{round(float(v) / k, 3):g}" for v in m.group(1).split()) + '"'
    tete = re.match(r"<svg[^>]*>", dessin).group(0)
    return re.sub(r'viewBox="([^"]*)"', vb, tete, count=1) + f'<g transform="scale({1 / k:.6g})">' + dessin[len(tete):-6] + "</g></svg>"


# ------------------------------------------------------------------ projection des planches
AXES = {"face": (0, 1, 2), "profil": (1, 0, 2), "dessus": (2, 1, 0)}   # vue : axes (profondeur, horizontal, vertical)


def projeter(m, planches, vue, U, V, coupe=None):
    """Les rectangles des planches vues de face (depuis la pièce), de profil (depuis le côté y grand) ou de dessus, de la
    plus lointaine à la plus proche ; U et V placent l'axe horizontal et l'axe vertical. `coupe` : le plan de coupe ; ce
    qui est devant n'est pas dessiné, ce qui est derrière est pâle. Une planche entièrement cachée est omise."""
    prof, h, v = AXES[vue]
    vues = []
    for p in planches:
        b = p.emprise
        if coupe is not None and b[prof][0] >= coupe:
            continue
        coupee = coupe is None or b[prof][1] > coupe
        vues.append((math.inf if coupe is not None and coupee else b[prof][1], coupee, p))
    vues.sort(key=lambda t: t[0])
    sortie = []
    for i, (_, coupee, p) in enumerate(vues):
        b = p.emprise
        cache = any(devant and not q.angle and all(q.bornes[a][0] <= b[a][0] + 1e-6 and q.bornes[a][1] >= b[a][1] - 1e-6 for a in (h, v))
                    for _, devant, q in vues[i + 1:])
        if not cache:
            cls = CLASSES[m.matiere(p)] + ("" if coupee or m.matiere(p) == "noir" else " loin")
            sortie.append(boite(U(b[h][0]), V(b[v][1]), U(b[h][1]), V(b[v][0]), cls))
    return sortie


def trois_vues(m, k=3):
    """{"face", "profil", "dessus"} : les trois vues d'un meuble, avec ses cotes hors tout seulement."""
    planches = [p for p in m.planches if not p.butee]
    lx, ly, lz = hors_tout(planches)
    x0, y0, z0 = (min(p.emprise[i][0] for p in planches) for i in range(3))
    vues = {}
    for vue, larg, haut, U, V in (
            ("face", ly, lz, lambda y: (y0 + ly - y) * k, lambda z: (z0 + lz - z) * k),
            ("profil", lx, lz, lambda x: (x - x0) * k, lambda z: (z0 + lz - z) * k),
            ("dessus", ly, lx, lambda y: (y0 + ly - y) * k, lambda x: (x - x0) * k)):
        corps = projeter(m, planches, vue, U, V)
        corps += [cote_h(0, larg * k, haut * k + 18, cote(larg)), cote_v(0, haut * k, -10, cote(haut))]
        vues[vue] = svg(f"-30 -10 {f(larg * k + 40)} {f(haut * k + 40)}", "".join(corps),
                        f"{m.nom}, {vue} : {cote(larg)} × {cote(haut)}")
    return vues


# ------------------------------------------------------------------ iso
def _rond_y(p, P, corps, bout):
    """Rond d'axe y en vue iso : silhouette (enveloppe des deux cercles d'extrémité) puis bout sud visible."""
    cx, cz, r = (p.x0 + p.x1) / 2, (p.z0 + p.z1) / 2, min(p.x1 - p.x0, p.z1 - p.z0) / 2
    cercle = lambda y: [P(cx + r * math.cos(t), y, cz + r * math.sin(t))  # noqa: E731
                        for t in (2 * math.pi * k / 24 for k in range(24))]
    pts = sorted(set(cercle(p.y0) + cercle(p.y1)))

    def env(q):                                            # enveloppe convexe (chaîne monotone)
        h = []
        for pt in q:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (pt[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (pt[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(pt)
        return h
    contour = env(pts)[:-1] + env(pts[::-1])[:-1]
    d1 = " ".join(f"{f(u)},{f(v)}" for u, v in contour)
    d2 = " ".join(f"{f(u)},{f(v)}" for u, v in cercle(p.y1))
    return (f'<polygon points="{d1}" fill="{corps}" stroke="#1B2A33" stroke-opacity=".6" stroke-width=".3"/>'
            f'<polygon points="{d2}" fill="{bout}" stroke="#1B2A33" stroke-opacity=".6" stroke-width=".3"/>')


def _de_biais(p, P, av, cote, dessus):
    """Une pièce tournée autour de z : ses faces verticales qui regardent la caméra (+x, +y), puis son dessus."""
    q, sortie = p.coins, []
    for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
        nx, ny = by - ay, ax - bx                          # normale vers l'extérieur
        if nx + ny > 1e-6:
            sortie.append(([(ax, ay, p.z0), (bx, by, p.z0), (bx, by, p.z1), (ax, ay, p.z1)], av if nx >= ny else cote))
    sortie.append(([(x, y, p.z1) for x, y in q], dessus))
    return "".join(f'<polygon points="{" ".join(f"{f(u)},{f(v)}" for u, v in (P(*k) for k in pts))}" fill="{coul}" '
                   'stroke="#1B2A33" stroke-opacity=".6" stroke-width=".35" stroke-linejoin="round"/>' for pts, coul in sortie)


def iso_svg(pieces, titre, echelle=2.2, marge=14, legende=None, style=""):
    """Vue axonométrique (isométrique) depuis la pièce, côté sud et en hauteur : faces avant, côté sud et dessus."""
    c, s = math.cos(math.radians(30)), math.sin(math.radians(30))
    # repère du salon indirect (x est, y sud, z haut) : vu de la pièce vers le mur ouest, le sud est à gauche
    P0 = lambda x, y, z: ((x - y) * c * echelle, ((x + y) * s - z) * echelle)  # noqa: E731
    pts = [P0(x, y, z) for p in pieces for x, y in (p.coins if p.angle else [(x, y) for x in (p.x0, p.x1) for y in (p.y0, p.y1)])
           for z in (p.z0, p.z1)]
    u0, u1 = min(u for u, _ in pts) - marge, max(u for u, _ in pts) + marge
    v0, v1 = min(v for _, v in pts) - marge, max(v for _, v in pts) + marge
    o = []
    for p in ordre(pieces):
        P = P0
        av, cote, dessus = MATIERES[p.matiere][0]
        if p.forme == "cyl_y":
            o.append(_rond_y(p, P, av, dessus))
            continue
        if p.angle:
            o.append(_de_biais(p, P, av, cote, dessus))
            continue
        traits = []
        faces = [((p.x1, p.y0, p.z0), (p.x1, p.y1, p.z0), (p.x1, p.y1, p.z1), (p.x1, p.y0, p.z1), av),
                 ((p.x0, p.y1, p.z0), (p.x1, p.y1, p.z0), (p.x1, p.y1, p.z1), (p.x0, p.y1, p.z1), cote),
                 ((p.x0, p.y0, p.z1), (p.x1, p.y0, p.z1), (p.x1, p.y1, p.z1), (p.x0, p.y1, p.z1), dessus)]
        for (*q, coul), face in zip(faces, "xyz"):
            d = " ".join(f"{f(u)},{f(v)}" for u, v in (P(*k) for k in q))
            o.append(f'<polygon points="{d}" fill="{coul}" stroke="{coul}" stroke-width=".5" stroke-linejoin="round"/>')
            traits += aretes(p, face, pieces)
        if traits:      # arêtes réelles seulement : une tablette entaillée se lit d'une seule pièce
            d = "".join(f"M{f(P(*k0)[0])},{f(P(*k0)[1])}L{f(P(*k1)[0])},{f(P(*k1)[1])}" for k0, k1 in traits)
            o.append(f'<path d="{d}" fill="none" stroke="#1B2A33" stroke-opacity=".6" stroke-width=".35" '
                     f'stroke-linecap="round"/>')
    if legende:
        o.append(text(u0 + 4, v1 - 4, legende, "lbls muted", "start"))
    st = f' style="{style}"' if style else ""
    return (f'<svg viewBox="{f(u0)} {f(v0)} {f(u1 - u0)} {f(v1 - v0)}"{st} role="img" aria-label="{titre}">'
            f'{"".join(o)}</svg>')


# ------------------------------------------------------------------ plan de découpe
def decoupe_svg(m, cle, pa, n, k=3.4):
    """Un panneau : bandes refendues, pièces repérées, chutes en gris. Renvoie (titre, svg)."""
    F = m.panneaux[cle]
    cls = CLASSES[F["matiere"]]
    o = [rect(0, 0, F["L"] * k, F["l"] * k, "chute")]
    for b in pa["bandes"]:
        for rep, lg, lr, x in b["poses"]:
            x0, y0, x1, y1 = x * k, b["y"] * k, (x + lg) * k, (b["y"] + lr) * k
            o.append(rect(x0, y0, x1, y1, cls))
            dims = f"{cote(lg)} × {cote(lr)}"
            xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
            if lr * k >= 34:
                o += [text(xm, ym - 2, rep, "tb"), text(xm, ym + 14, dims, "ts")]
            elif lr * k >= 14:
                o.append(text(xm, ym + 4, f"{rep}  {dims}" if lg * k > 120 else rep, "ts"))
            else:
                o.append(text(xm, y1 + 12, f"{rep} ({dims})", "ts"))
    used = sum(lg * lr for b in pa["bandes"] for _, lg, lr, _ in b["poses"])
    titre = (f'{F["court"]} n° {n}, {cote(F["L"], 0)} × {cote(F["l"], 0)}, '
             f'chute {round(100 - 100 * used / (F["L"] * F["l"]))} %')
    return titre, svg(f"-2 -12 {f(F['L'] * k + 4)} {f(F['l'] * k + 24)}", "".join(o), titre)
