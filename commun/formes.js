/* Formes arrondies pour la visionneuse (commun/visionneuse.js), depuis leur description (commun/formes.py) : cotes en cm, repère du
   modèle (x, y, z vers le haut). Chaque forme rend des points et des triangles ; three.js reçoit (x, z, y).
   coussin : b boîte, r arrondi des arêtes, g creux des bords par rapport au milieu (épaisseur la plus petite), i inclinaison
   tour    : p [[rayon, z], …] profil tourné autour de la verticale de c [x, y] ; un point écrit deux fois fait une arête vive
   barre   : d et a, les deux bouts [x, y, z] ; r [rayon en d, rayon en a]
   contour : p [[x, y], …] contour convexe, z [bas, haut], r arrondi des arêtes
   inclinaison i : [axe, degrés, x, y, z] autour d'un axe passant par ce point. */
import * as T from "./three/three.module.min.js";

const TOURS = r => r > 20 ? 72 : r > 4 ? 32 : 14;           // côtés d'un rond, selon son plus grand rayon

/* un maillage dont les points confondus n'en font qu'un, sauf quand `cle` les sépare */
function maillage() {
  const points = [], triangles = [], vus = new Map();
  return {points, triangles, point(p, cle = "") {
    const k = p.map(v => Math.round(v * 1000)).join() + "/" + cle;
    if (!vus.has(k)) { vus.set(k, points.length); points.push(p); }
    return vus.get(k);
  }, carre(a, b, c, d) { for (const t of [[a, b, c], [a, c, d]]) if (new Set(t).size === 3) triangles.push(t); }};
}

function coussin({b, r, g = 0}) {
  const m = maillage(), centre = [0, 1, 2].map(i => (b[2 * i] + b[2 * i + 1]) / 2), demi = [0, 1, 2].map(i => (b[2 * i + 1] - b[2 * i]) / 2);
  const mince = demi.indexOf(Math.min(...demi)), corps = demi.map((d, i) => i === mince ? d - g : d);
  const rayon = Math.min(r, ...corps), dedans = corps.map(d => d - rayon);
  const pas = demi.map((d, i) => {
    const bord = [0, 0.3, 0.65, 1].map(t => -corps[i] + rayon * t), n = i === mince ? 1 : 6;
    const milieu = Array.from({length: n - 1}, (_, k) => dedans[i] * (2 * (k + 1) / n - 1));
    return [...bord, ...milieu, ...bord.map(v => -v).reverse()].filter((v, k, l) => !k || v - l[k - 1] > 1e-4);
  });
  const poser = p => {
    const q = p.map((v, i) => Math.max(-dedans[i], Math.min(dedans[i], v))), e = p.map((v, i) => v - q[i]), l = Math.hypot(...e) || 1;
    const s = q.map((v, i) => v + e[i] * rayon / l);
    const [u, v] = [0, 1, 2].filter(i => i !== mince).map(i => 1 - (s[i] / corps[i]) ** 2);
    s[mince] += Math.sign(s[mince]) * g * Math.sqrt(Math.max(0, u * v)) * Math.min(1, Math.abs(s[mince]) / (corps[mince] || 1));
    return m.point(s.map((v, i) => v + centre[i]));
  };
  for (let i = 0; i < 3; i++) {
    const [u, v] = [(i + 1) % 3, (i + 2) % 3];
    for (const cote of [-1, 1]) for (let a = 0; a < pas[u].length - 1; a++) for (let c = 0; c < pas[v].length - 1; c++) {
      const coin = (x, y) => { const p = []; p[i] = cote * corps[i]; p[u] = pas[u][x]; p[v] = pas[v][y]; return poser(p); };
      const quatre = [coin(a, c), coin(a + 1, c), coin(a + 1, c + 1), coin(a, c + 1)];
      m.carre(...(cote > 0 ? quatre : quatre.reverse()));
    }
  }
  return m;
}

/* des anneaux de points reliés deux à deux, bouts fermés ; deux anneaux au même endroit : arête vive */
function anneaux(liste) {
  const m = maillage(), n = liste[0].length;
  let rang = 0;
  const ids = liste.map((a, k) => { if (k && a.every((p, i) => p.every((v, j) => Math.abs(v - liste[k - 1][i][j]) < 1e-6))) rang++; return a.map(p => m.point(p, rang)); });
  for (let k = 0; k < ids.length - 1; k++) for (let i = 0; i < n; i++) m.carre(ids[k][i], ids[k][(i + 1) % n], ids[k + 1][(i + 1) % n], ids[k + 1][i]);
  const fermer = (a, cle, envers) => {
    const c = m.point([0, 1, 2].map(j => a.reduce((s, p) => s + p[j], 0) / n), cle), bord = a.map(p => m.point(p, cle));
    for (let i = 0; i < n; i++) { const t = [c, bord[i], bord[(i + 1) % n]]; if (new Set(t).size === 3) m.triangles.push(envers ? t.reverse() : t); }
  };
  fermer(liste[0], "bas", true);
  fermer(liste.at(-1), "haut", false);
  return m;
}

const cercle = (n, f) => Array.from({length: n}, (_, i) => f(Math.cos(2 * Math.PI * i / n), Math.sin(2 * Math.PI * i / n)));
const tour = ({c, p}) => anneaux(p.map(([r, z]) => cercle(TOURS(Math.max(...p.map(q => q[0]))), (x, y) => [c[0] + r * x, c[1] + r * y, z])));

function barre({d, a, r}) {
  const axe = new T.Vector3(...a).sub(new T.Vector3(...d)).normalize(), u = new T.Vector3(Math.abs(axe.x) > 0.9 ? 0 : 1, Math.abs(axe.x) > 0.9 ? 1 : 0, 0).cross(axe).normalize();
  const v = axe.clone().cross(u);
  return anneaux([d, a].map((q, k) => cercle(TOURS(Math.max(...r)), (x, y) => q.map((w, i) => w + r[k] * (x * u.getComponent(i) + y * v.getComponent(i))))));
}

function contour({p, z, r}) {
  const n = p.length, vers = p.map((_, i) => {            // normale du contour en chaque point
    const [a, b] = [p[(i + n - 1) % n], p[(i + 1) % n]], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [(b[1] - a[1]) / l, (a[0] - b[0]) / l];
  });
  const sens = p.reduce((s, q, i) => s + q[0] * p[(i + 1) % n][1] - q[1] * p[(i + 1) % n][0], 0) > 0 ? 1 : -1;
  const anneau = (retrait, h) => p.map((q, i) => [q[0] - sens * retrait * vers[i][0], q[1] - sens * retrait * vers[i][1], h]);
  const quart = [0, 30, 60, 90].map(d => [r * (1 - Math.sin(d * Math.PI / 180)), r * (1 - Math.cos(d * Math.PI / 180))]);
  return anneaux([...quart.map(([e, h]) => anneau(e, z[0] + h)), ...quart.reverse().map(([e, h]) => anneau(e, z[1] - h))]);
}

const FORMES = {coussin, tour, barre, contour}, AXES = {x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1]};

/* une géométrie three.js pour une liste de formes ; une forme inconnue ou vide lève une erreur (la visionneuse garde le volume simple) */
export function dessiner(liste) {
  const points = [], triangles = [];
  for (const f of liste) {
    const m = FORMES[f.f](f), base = points.length / 3;
    let ps = m.points.map(p => new T.Vector3(...p));
    if (f.i) {
      const [axe, degres, ...pivot] = f.i, o = new T.Vector3(...pivot);
      ps = ps.map(p => p.sub(o).applyAxisAngle(new T.Vector3(...AXES[axe]), degres * Math.PI / 180).add(o));
    }
    for (const p of ps) points.push(p.x, p.z, p.y);
    // les faces regardent dehors : le volume signé dit si l'ordre est à retourner (le repère de three.js est le miroir du modèle)
    const v = t => { const [a, b, c] = t.map(i => new T.Vector3(ps[i].x, ps[i].z, ps[i].y)); return a.dot(b.cross(c)); };
    const envers = m.triangles.reduce((s, t) => s + v(t), 0) < 0;
    for (const [a, b, c] of m.triangles) triangles.push(base + a, base + (envers ? c : b), base + (envers ? b : c));
  }
  if (!triangles.length || points.some(v => !Number.isFinite(v))) throw new Error("forme vide");
  const forme = new T.BufferGeometry();
  forme.setAttribute("position", new T.Float32BufferAttribute(points, 3));
  forme.setIndex(triangles);
  forme.computeVertexNormals();
  return forme;
}
