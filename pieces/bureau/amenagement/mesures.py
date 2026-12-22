"""Chambre-bureau : feuille de relevé. Chaque mesure de la pièce porte une lettre sur le plan ; le tableau permet de
saisir la mesure prise sur place, vérifie la cohérence (côtés opposés, diagonales, surface contre le DPE) et produit un
texte à recopier pour reporter les corrections dans pieces/bureau/piece.py.

Les valeurs de départ viennent de piece.py ; rien n'est écrit en dur dans le HTML.
"""
import json
import math
from html import escape

from commun.dessin import f, rot
from commun.gabarit import relatif
from pieces.bureau import piece as M
from pieces.bureau.amenagement import dessin
from pieces.bureau.amenagement.variantes import SURFACE_DPE

DEPUIS = "bureau/amenagement/mesures.html"

_L, _P, _EP, _DE, _PO, _FE = M.L, M.P, M.EP, M.DECROCHE, M.PORTE, M.FENETRE
_XO = -_EP["o"] - 20                 # ligne des cotes du mur ouest

# lettre, libellé, valeur du plan (None : non relevée), tracé (a, b) dans le repère de la pièce ou None, place de la
# pastille (x, y)
MESURES = [
    ("A", "Mur nord (cuisine), d'un angle à l'autre", _L, ((0, -22), (_L, -22)), (_L / 2 + 24, -25)),
    ("B", "Mur est, angle nord → porte", _PO["a"], ((_L + 42, 0), (_L + 42, _PO["a"])), (_L + 54, _PO["a"] / 2)),
    ("C", "Porte, passage (tableau à tableau)", _PO["b"] - _PO["a"], ((_L + 42, _PO["a"]), (_L + 42, _PO["b"])),
     (_L + 54, (_PO["a"] + _PO["b"]) / 2)),
    ("D", "Mur est, porte → angle sud", _P - _PO["b"], ((_L + 42, _PO["b"]), (_L + 42, _P)),
     (_L + 54, (_PO["b"] + _P) / 2)),
    ("E", "Mur sud, d'un angle à l'autre", _L - _DE["x_sud"],
     ((_DE["x_sud"], _P + _EP["s"] + 12), (_L, _P + _EP["s"] + 12)), ((_DE["x_sud"] + _L) / 2 + 26, _P + _EP["s"] + 9.5)),
    ("F", "Décroché, retour sud (angle sud → ressaut)", _P - _DE["y1"],
     ((_DE["x_sud"] + 10, _DE["y1"]), (_DE["x_sud"] + 10, _P)), (_DE["x_sud"] + 26, (_DE["y1"] + _P) / 2)),
    ("G", "Décroché, ressaut (largeur de la marche)", _DE["x_sud"] - _DE["x"],
     ((_DE["x"], _DE["y1"] - 10), (_DE["x_sud"], _DE["y1"] - 10)), ((_DE["x"] + _DE["x_sud"]) / 2, _DE["y1"] - 22)),
    ("H", "Décroché, fond (mur de façade)", _DE["y1"] - _DE["y0"],
     ((_DE["x"] + 10, _DE["y0"]), (_DE["x"] + 10, _DE["y1"])), (_DE["x"] + 26, (_DE["y0"] + _DE["y1"]) / 2)),
    ("I", "Décroché, profondeur (retour nord)", -_DE["x"], ((_DE["x"], _DE["y0"] + 12), (0, _DE["y0"] + 12)),
     (_DE["x"] / 2, _DE["y0"] + 26)),
    ("J", "Mur ouest, fenêtre → décroché", _DE["y0"] - _FE["y1"], ((_XO, _FE["y1"]), (_XO, _DE["y0"])),
     (_XO + 10, (_FE["y1"] + _DE["y0"]) / 2)),
    ("K", "Fenêtre, largeur du tableau", _FE["y1"] - _FE["y0"], ((_XO, _FE["y0"]), (_XO, _FE["y1"])),
     (_XO + 10, (_FE["y0"] + _FE["y1"]) / 2 - 30)),
    ("L", "Mur ouest, angle nord → fenêtre", _FE["y0"], ((_XO, 0), (_XO, _FE["y0"])), (_XO - 18, _FE["y0"] / 2)),
    ("M", "Diagonale, angle nord-ouest → angle sud-est", math.hypot(_L, _P), None, None),
    ("N", "Diagonale, angle nord-est → angle sud-ouest", math.hypot(_L - _DE["x_sud"], _P), None, None),
    ("O", "Hauteur sous plafond", None, None, None),
    ("P", "Fenêtre, allège (sol → appui)", None, None, None),
    ("Q", "Fenêtre, hauteur du tableau", None, None, None),
    ("R", "Porte, hauteur de passage", None, None, None),
    ("S", "Mur ouest, épaisseur au tableau de la fenêtre", _EP["o"], None, None),
]

# diagonales : extrémités sur le plan, pastille au milieu décalée
_DIAG = {"M": ((0, 0), (_L, _P), (_L / 2 + 20, _P / 2 - 40)),
         "N": ((_L, 0), (_DE["x_sud"], _P), ((_L + _DE["x_sud"]) / 2 + 20, _P / 2 + 50))}

CSS = dessin.CSS + """
:root{--paper:#EEF0EC;--panel:#FFFFFF;--ink:#1D2A33;--muted:#5E6B73;--line:#CCD3CE;--tri:#C8412C;--flow:#2E8B57;
--mark:#2F5FB5}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 "Fira Sans",system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:16px}
a{color:var(--ink)}
h1{font-size:26px;margin:8px 0 4px}
h2{font-size:20px;margin:18px 0 6px}
.chapo{max-width:780px}
.alerte{border-left:4px solid var(--tri);background:var(--panel);padding:8px 12px;max-width:780px}
.deux{display:grid;grid-template-columns:minmax(320px,1.2fr) minmax(0,1fr);gap:16px;align-items:start}
@media (max-width:860px){.deux{grid-template-columns:minmax(0,1fr)}}
.carte{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px}
.carte svg{width:100%;height:auto;display:block}
.plan-carte{position:sticky;top:8px}
.pastille circle{fill:var(--mark)}
.pastille text{fill:#fff;font:700 9px "Fira Sans",sans-serif;text-anchor:middle;dominant-baseline:central}
.pastille{cursor:pointer}
.pastille.vue circle{fill:var(--tri)}
.mes{stroke:var(--mark);stroke-width:.8}
.diag{stroke:var(--mark);stroke-width:.7;stroke-dasharray:4 3}
.actif .mes,.actif.diag{stroke:var(--tri);stroke-width:1.6}
table{border-collapse:collapse;background:var(--panel);font-size:14.5px;width:100%}
th,td{border:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:middle}
th{background:var(--paper)}
td.l{font-weight:700;color:var(--mark);text-align:center;width:28px}
td.n{text-align:right;white-space:nowrap}
tr.change td{background:#FFF6E0}
tr.actif td{outline:2px solid var(--tri);outline-offset:-2px}
input{font:inherit;width:86px;padding:3px 6px;border:1px solid var(--line);border-radius:4px;text-align:right}
input.note{width:100%;min-width:80px;box-sizing:border-box;text-align:left}
.ok{color:var(--flow);font-weight:600}.ko{color:var(--tri);font-weight:600}
textarea{width:100%;min-height:150px;font:13px/1.4 ui-monospace,monospace;box-sizing:border-box}
button{font:inherit;padding:6px 14px;border-radius:6px;border:1px solid var(--ink);background:var(--ink);color:#fff;
cursor:pointer}
button.second{background:var(--panel);color:var(--ink)}
.tableau{overflow-x:auto}
"""

JS = r"""
const M = JSON.parse(document.getElementById('donnees').textContent);
const CLE = 'bureau-mesures';
const lire = s => { if (s == null) return null; s = String(s).trim().replace(',', '.'); if (!s) return null;
  const v = Number(s); return isFinite(v) ? v : null; };
const ecrire = v => v == null ? '–' : (Math.round(v * 10) / 10).toString().replace('.', ',');
const m2 = v => v.toFixed(2).replace('.', ',');
let brouillon = {};
try { brouillon = JSON.parse(localStorage.getItem(CLE) || '{}'); } catch (e) {}
for (const [k, v] of Object.entries(brouillon)) {
  const i = document.querySelector(`[data-k="${k}"]`); if (i) i.value = v;
}
const val = k => { const i = document.querySelector(`input[data-k="${k}"]`); const s = lire(i && i.value);
  return s != null ? s : M[k]; };
function maj() {
  const etat = {};
  document.querySelectorAll('input[data-k]').forEach(i => { if (i.value.trim()) etat[i.dataset.k] = i.value; });
  try { localStorage.setItem(CLE, JSON.stringify(etat)); } catch (e) {}
  const lignes = [];
  document.querySelectorAll('tr[data-k]').forEach(tr => {
    const k = tr.dataset.k, i = tr.querySelector('input[data-k]'), n = tr.querySelector('input.note');
    const v = lire(i.value), note = n.value.trim();
    const change = v != null && (M[k] == null || Math.abs(v - M[k]) > 0.05);
    tr.classList.toggle('change', change || !!note);
    const t = document.getElementById('v-' + k); if (t) t.textContent = ecrire(val(k));
    if (change || note) lignes.push(`${k} (${tr.dataset.nom}) : ${ecrire(M[k])} → ${v != null ? ecrire(v) : ecrire(M[k])}`
      + (note ? `  [${note}]` : ''));
  });
  const est = val('B') + val('C') + val('D'), ouest = val('L') + val('K') + val('J') + val('H') + val('F');
  const sud = val('A') + val('I') - val('G');
  const dM = Math.hypot(val('A'), est), dN = Math.hypot(val('E'), est);
  const surf = (val('A') * est + val('I') * val('H') + (val('I') - val('G')) * val('F')) / 1e4;
  const ctrl = [
    ['Côté est (B + C + D) / côté ouest (L + K + J + H + F)', est, ouest],
    ['Mur sud E / A + I − G', val('E'), sud],
    ['Diagonale M / calculée (angles droits)', val('M'), dM],
    ['Diagonale N / calculée (angles droits)', val('N'), dN],
  ];
  document.getElementById('controles').innerHTML = ctrl.map(([nom, a, b]) => {
    const e = a - b, bon = Math.abs(e) <= 1;
    return `<tr><th>${nom}</th><td class="n">${ecrire(a)}</td><td class="n">${ecrire(b)}</td>`
      + `<td class="n ${bon ? 'ok' : 'ko'}">${e >= 0 ? '+' : ''}${ecrire(e)}</td></tr>`;
  }).join('') + `<tr><th>Surface (angles droits) / DPE, en m²</th><td class="n">${m2(surf)}</td>`
    + `<td class="n">${m2(M._dpe)}</td><td class="n ${Math.abs(surf - M._dpe) <= 0.1 ? 'ok' : 'ko'}">`
    + `${surf - M._dpe >= 0 ? '+' : ''}${m2(surf - M._dpe)}</td></tr>`;
  document.getElementById('sortie').value = lignes.length
    ? `Chambre-bureau, mesures corrigées (cm) :\n` + lignes.join('\n')
      + `\n\nContrôles : est ${ecrire(est)} / ouest ${ecrire(ouest)} ; sud ${ecrire(val('E'))} / A + I − G ${ecrire(sud)} ; `
      + `surface ${m2(surf)} m² (DPE ${m2(M._dpe)})`
    : '';
}
document.addEventListener('input', maj);
function montrer(k) {
  document.querySelectorAll('.actif').forEach(e => e.classList.remove('actif'));
  document.querySelectorAll(`[data-m="${k}"], tr[data-k="${k}"]`).forEach(e => e.classList.add('actif'));
}
document.querySelectorAll('.pastille').forEach(p => p.addEventListener('click', () => {
  montrer(p.dataset.m); const i = document.querySelector(`input[data-k="${p.dataset.m}"]`); i.focus(); i.select();
}));
document.querySelectorAll('input[data-k], input.note').forEach(i => i.addEventListener('focus', () =>
  montrer(i.closest('tr').dataset.k)));
document.getElementById('copier').addEventListener('click', async () => {
  const t = document.getElementById('sortie'); t.select();
  try { await navigator.clipboard.writeText(t.value); } catch (e) { document.execCommand('copy'); }
  const b = document.getElementById('copier'); b.textContent = 'Copié'; setTimeout(() => b.textContent = 'Copier', 1500);
});
document.getElementById('vider').addEventListener('click', () => {
  if (!confirm('Effacer toutes les mesures saisies ?')) return;
  document.querySelectorAll('input').forEach(i => i.value = ''); maj();
});
maj();
"""


def _pastille(k, x, y):
    return (f'<g class="pastille" data-m="{k}" role="button" aria-label="Mesure {k}">'
            f'<circle cx="{f(x)}" cy="{f(y)}" r="6.5"/><text x="{f(x)}" y="{f(y)}">{k}</text></g>')


def _plan():
    o = dessin.enveloppe()
    o.append(dessin._texte(_L / 2 + 5, 186, M.NOM, "lbl"))
    for k, _, v, trace, pos in MESURES:
        if trace:
            a, b = trace
            vertical = a[0] == b[0]
            t = (a[0] - 2.5, (a[1] + b[1]) / 2) if vertical else ((a[0] + b[0]) / 2, a[1] - 2.5)
            o.append(f'<g data-m="{k}"><path class="dim mes" d="M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}" '
                     f'marker-start="url(#tk-plan)" marker-end="url(#tk-plan)"/>'
                     f'<text id="v-{k}" class="dimt" x="{f(t[0])}" y="{f(t[1])}" text-anchor="middle"'
                     f'{rot(*t) if vertical else ""}>{dessin._n(v)}</text></g>')
    for k, (a, b, p) in _DIAG.items():
        o.append(f'<line class="diag" data-m="{k}" x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}"/>')
        o.append(f'<text id="v-{k}" class="dimt" x="{f(p[0])}" y="{f(p[1] + 14)}" text-anchor="middle">'
                 f'{dessin._n(dict((m[0], m[2]) for m in MESURES)[k])}</text>')
        o.append(_pastille(k, *p))
    for k, _, _, trace, pos in MESURES:
        if pos:
            o.append(_pastille(k, *pos))
    return (f'<svg class="plan" viewBox="-130 -80 460 520" role="group" aria-label="Plan des mesures lettrées">'
            f'{dessin._defs()}{"".join(o)}</svg>')


def _lignes():
    sur_plan = {"A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N"}
    out = []
    for k, nom, v, _, _ in MESURES:
        lieu = "" if k in sur_plan else ' <span class="muted">(hors plan)</span>'
        out.append(f'<tr data-k="{k}" data-nom="{escape(nom)}"><td class="l">{k}</td><td>{escape(nom)}{lieu}</td>'
                   f'<td class="n">{dessin._n(v) if v is not None else "<span class=muted>non relevée</span>"}</td>'
                   f'<td><input data-k="{k}" inputmode="decimal" aria-label="Mesure {k} relevée" '
                   f'placeholder="cm"></td>'
                   f'<td><input class="note" aria-label="Note {k}"></td></tr>')
    return "".join(out)


def page(depuis: str = DEPUIS) -> str:
    donnees = {k: (round(v, 1) if v is not None else None) for k, _, v, _, _ in MESURES}
    donnees["_dpe"] = SURFACE_DPE
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Chambre-bureau, mesures</title>
<link rel="icon" href="{relatif("favicon.svg", depuis)}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fira+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<main>
<p><a href="{relatif("bureau/amenagement/", depuis)}">← Chambre-bureau, plan</a></p>
<h1>Chambre-bureau : relevé des mesures</h1>
<p class="chapo">Chaque mesure porte une lettre sur le plan. La colonne « Plan » donne la valeur lue sur le plan du
logement ; saisissez à côté la mesure prise sur place (en cm, virgule acceptée), ou laissez vide si elle est juste.
Cliquez une pastille pour aller à sa ligne. Le texte en bas se remplit tout seul : copiez-le et collez-le dans la
conversation pour que les cotes soient reportées.</p>
<p class="alerte"><b>Pourquoi re-mesurer :</b> le DPE annonce {f"{SURFACE_DPE:.2f}".replace(".", ",")} m², le plan en
donne {f"{M.SURFACE:.2f}".replace(".", ",")}. Mesurez au ras du sol, plinthe comprise, et les diagonales M et N d'angle
à angle : elles disent si la pièce est d'équerre.</p>
<div class="deux">
<div class="carte plan-carte">{_plan()}</div>
<div>
<div class="tableau"><table>
<tr><th></th><th>Mesure</th><th>Plan</th><th>Relevée (cm)</th><th>Note (texte)</th></tr>
{_lignes()}
</table></div>
<h2>Contrôles</h2>
<div class="tableau"><table>
<tr><th></th><th>Mesuré</th><th>Attendu</th><th>Écart</th></tr>
<tbody id="controles"></tbody>
</table></div>
<p class="muted">Écart en vert jusqu'à 1 cm (0,1 m² pour la surface). Les valeurs non saisies reprennent celles du
plan.</p>
</div>
</div>
<h2>À recopier</h2>
<textarea id="sortie" readonly placeholder="Rien n'a changé pour l'instant."></textarea>
<p><button id="copier">Copier</button> <button id="vider" class="second">Tout effacer</button>
<span class="muted">Les saisies restent dans ce navigateur si vous fermez la page.</span></p>
</main>
<script type="application/json" id="donnees">{json.dumps(donnees)}</script>
<script>{JS}</script>
</body>
</html>
"""
