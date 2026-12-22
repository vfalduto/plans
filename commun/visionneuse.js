/* 3D d'un meuble : les boîtes de commun/meuble.py (les mêmes que les plans, le débit et Blender), dans la page.
   Chargé par site.js à la première ouverture de l'onglet 3D, avec three.js (commun/three/, copie figée).
   Le modèle est dans le <script type="application/json"> de .v3d, écrit par commun/meuble_pages.py : cotes en cm, x vers la
   pièce, y vers la droite du mur vu de dos, z vers le haut ; three.js reçoit (x, z, y). */
import * as T from "./three/three.module.min.js";

const $ = (s, r) => r.querySelector(s);
const cote = v => String(Math.round(v * 100) / 100).replace(".", ",");
const DEPART = {az: 0.62, el: 0.42};            // trois quarts depuis la pièce, comme la vue iso
const COULEUR = nom => getComputedStyle(document.documentElement).getPropertyValue(nom).trim();

export function ouvrir(element, section) {
  const hote = $(".v3d", element), donnees = JSON.parse($("script", hote).textContent);
  const ui = Object.fromEntries([...section.querySelectorAll("[data-3d]")].map(x => [x.getAttribute("data-3d"), x]));
  const mes = $(".bandeau .mes", section), doux = !matchMedia("(prefers-reduced-motion:reduce)").matches;

  const rendu = new T.WebGLRenderer({antialias: true, alpha: true});
  rendu.setPixelRatio(Math.min(devicePixelRatio, 2));
  rendu.domElement.setAttribute("role", "img");
  hote.prepend(rendu.domElement);
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(28, 1, 5, 5000);
  scene.add(new T.HemisphereLight(0xffffff, 0xb9b2a6, 2.3));
  const soleil = new T.DirectionalLight(0xffffff, 1.7);
  scene.add(soleil, soleil.target);

  let modele, racine, planches = [], mobiles = [], choisie = null, eclat = 0, vise = 0;
  let centre = new T.Vector3(), vue = {...DEPART, zoom: 1};
  let regard = new T.Vector3(), distance = 0, but = null;     // ce que la caméra vise, et où elle va (cadrer)

  /* ---------------------------------------------------------------- le meuble */
  function charger() {
    modele = donnees.modele;
    racine = new T.Group();
    scene.add(racine);
    const min = [Infinity, Infinity, Infinity], max = min.map(() => -Infinity);
    for (const {b} of modele.planches) for (let i = 0; i < 3; i++) { min[i] = Math.min(min[i], b[2 * i]); max[i] = Math.max(max[i], b[2 * i + 1]); }
    centre = new T.Vector3((min[0] + max[0]) / 2, (min[2] + max[2]) / 2, (min[1] + max[1]) / 2);
    mobiles = modele.mobiles.map(m => {
      const groupe = new T.Group();
      if (m.axe) groupe.position.set(m.axe[0], 0, m.axe[1]);
      racine.add(groupe);
      return {...m, groupe, base: groupe.position.clone(), etat: 0, vise: 0};
    });
    planches = modele.planches.map((p, i) => {
      const [x0, x1, y0, y1, z0, z1] = p.b, forme = new T.BoxGeometry(x1 - x0, z1 - z0, y1 - y0);
      const maille = new T.Mesh(forme, new T.MeshLambertMaterial({color: donnees.matieres[p.m]}));
      maille.add(new T.LineSegments(new T.EdgesGeometry(forme), new T.LineBasicMaterial({color: 0x2a2520, transparent: true, opacity: 0.55})));
      const milieu = new T.Vector3((x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2), m = mobiles[p.k];
      maille.userData = {i, milieu, base: m ? milieu.clone().sub(m.base) : milieu.clone()};
      (m ? m.groupe : racine).add(maille);
      return {...p, maille};
    });
    ui.piece.replaceChildren(new Option("toutes", ""), ...planches.map((p, i) => new Option(p.n + (p.r ? " (" + p.r + ")" : ""), i)));
    ui.prix.textContent = modele.prix;
    choisir(-1);
  }

  /* place de chaque planche : fermée, plus l'ouverture, plus l'éclatement (elle s'écarte du centre du meuble) */
  function poser() {
    for (const m of mobiles) {
      if (m.axe) m.groupe.rotation.y = m.sens * m.etat * Math.PI / 2;
      else m.groupe.position.x = m.base.x + m.etat * m.course;
    }
    for (const {maille} of planches) {
      const {base, milieu} = maille.userData;
      maille.position.copy(milieu).sub(centre).multiplyScalar(eclat * 0.9).add(base);
    }
  }

  /* Cadre le meuble tel qu'il sera une fois ouvert ou éclaté, sous l'angle actuel : le plus près où tout tient entre les
     boutons du haut et ceux du bas. `tourne` : pendant une rotation, la caméra recule s'il le faut, sans se rapprocher. */
  function cadrer(tourne) {
    const garde = [mobiles.map(m => m.etat), eclat];
    for (const m of mobiles) m.etat = m.vise;
    eclat = vise;
    poser();
    racine.updateMatrixWorld(true);
    const points = planches.flatMap(({maille}) => {
      const {width: x, height: y, depth: z} = maille.geometry.parameters;
      return [-1, 1].flatMap(a => [-1, 1].flatMap(b => [-1, 1].map(c =>
        new T.Vector3(a * x / 2, b * y / 2, c * z / 2).applyMatrix4(maille.matrixWorld))));
    });
    mobiles.forEach((m, i) => { m.etat = garde[0][i]; });
    eclat = garde[1];
    const h = Math.cos(vue.el), arriere = new T.Vector3(h * Math.cos(vue.az), Math.sin(vue.el), h * Math.sin(vue.az));
    const droite = new T.Vector3(0, 1, 0).cross(arriere).normalize(), haut = arriere.clone().cross(droite);
    const ty = Math.tan(camera.fov * Math.PI / 360), tx = ty * camera.aspect * 0.92, tv = ty * 0.76;
    const cible = tourne && but ? but.regard.clone() : new T.Box3().setFromPoints(points).getCenter(new T.Vector3());
    let d = 0;
    for (let tour = 0; tour < (tourne ? 1 : 5); tour++) {
      const vus = points.map(p => { const q = p.clone().sub(cible); return [q.dot(droite), q.dot(haut), q.dot(arriere)]; });
      d = Math.max(...vus.map(([x, y, z]) => Math.max(Math.abs(x) / tx, Math.abs(y) / tv) + z));
      if (tourne) break;
      const milieu = i => { const v = vus.map(q => q[i] / (d - q[2])); return (Math.max(...v) + Math.min(...v)) / 2 * d; };
      cible.addScaledVector(droite, milieu(0)).addScaledVector(haut, milieu(1));
    }
    but = {regard: cible, distance: tourne && but ? Math.max(but.distance, d) : d};
    if (!distance || tourne) { regard.copy(but.regard); distance = but.distance; }
    demander();
  }

  /* ---------------------------------------------------------------- dessin, à la demande seulement */
  let attente = 0, avant = 0;
  const demander = () => { if (!attente) attente = requestAnimationFrame(dessiner); };
  function dessiner(t) {
    attente = 0;
    const pas = doux ? Math.min((t - avant) / 350, 0.12) : 1;
    avant = t;
    let bouge = false;
    const vers = (de, a) => { const d = a - de; if (Math.abs(d) <= pas) return a; bouge = true; return de + Math.sign(d) * pas; };
    for (const m of mobiles) m.etat = vers(m.etat, m.vise);
    eclat = vers(eclat, vise);
    poser();
    if (but) {
      const part = doux ? Math.min(1, pas * 2) : 1;
      regard.lerp(but.regard, part);
      distance += (but.distance - distance) * part;
      if (Math.abs(but.distance - distance) > 0.5 || regard.distanceTo(but.regard) > 0.5) bouge = true;
      else { regard.copy(but.regard); distance = but.distance; }
    }
    const d = distance * vue.zoom, h = Math.cos(vue.el) * d;
    camera.position.set(regard.x + h * Math.cos(vue.az), regard.y + Math.sin(vue.el) * d, regard.z + h * Math.sin(vue.az));
    camera.near = d / 50;
    camera.far = d * 5;
    camera.updateProjectionMatrix();
    camera.lookAt(regard);
    soleil.target.position.copy(centre);
    soleil.position.set(centre.x + 300, centre.y + 420, centre.z + 180);
    rendu.render(scene, camera);
    if (bouge) demander();
  }
  new ResizeObserver(() => {
    const r = hote.getBoundingClientRect();
    if (!r.width || !r.height) return;
    camera.aspect = r.width / r.height;
    rendu.setSize(r.width, r.height, false);
    distance = 0;
    cadrer();
  }).observe(hote);

  /* ---------------------------------------------------------------- choisir une planche */
  function choisir(i) {
    const p = planches[i];
    for (const x of planches) x.maille.material.color.set(x === p ? COULEUR("--repere") : donnees.matieres[x.m]);
    choisie = p ? p.n : null;
    ui.piece.value = p ? i : "";
    ui.info.replaceChildren();
    const ligne = texte => { const e = document.createElement("p"); e.textContent = texte; ui.info.append(e); };
    if (!p) ligne("Touchez une planche pour voir son nom et ses mesures.");
    else {
      const [x0, x1, y0, y1, z0, z1] = p.b, dims = p.d || [y1 - y0, x1 - x0, z1 - z0].map(cote).join(" × ");
      ligne(p.n + (p.r ? ", repère " + p.r : ""));
      ligne(dims + (p.d ? " (longueur dans le sens du fil, largeur, épaisseur)" : " (largeur, profondeur, hauteur)"));
      if (p.q) ligne(p.q);
      mes.textContent = p.n + " : " + dims;
    }
    mes.hidden = !p;
    ui.mobile.hidden = !(p && mobiles[p.k]);
    majOuvrir();
    demander();
  }

  /* ---------------------------------------------------------------- portes et tiroirs */
  function basculer(i, ouvert) {
    mobiles[i].vise = ouvert ? 1 : 0;
    if (ouvert) for (const [a, b] of modele.genes) {   // celui qui gênerait se referme
      if (a === i) mobiles[b].vise = 0;
      if (b === i) mobiles[a].vise = 0;
    }
    majOuvrir();
    cadrer();
  }
  function majOuvrir() {
    const un = mobiles.some(m => m.vise);
    ui.ouvrir.hidden = !mobiles.length;
    ui.ouvrir.setAttribute("aria-pressed", String(un));
    ui.ouvrir.textContent = un ? "Fermer" : "Ouvrir";
    const p = planches.find(x => x.n === choisie), m = p && mobiles[p.k];
    if (m) ui.mobile.textContent = (m.vise ? "Fermer " : "Ouvrir ") + m.n;
  }

  ui.ouvrir.addEventListener("click", () => {
    if (mobiles.some(m => m.vise)) mobiles.forEach(m => { m.vise = 0; });
    else mobiles.forEach((m, i) => { if (donnees.ouverts.includes(m.n)) basculer(i, true); });
    majOuvrir();
    cadrer();
  });
  ui.mobile.addEventListener("click", () => { const p = planches.find(x => x.n === choisie); if (p) basculer(p.k, !mobiles[p.k].vise); });
  ui.eclater.addEventListener("input", () => { vise = ui.eclater.value / 100; cadrer(); });
  ui.piece.addEventListener("change", () => choisir(ui.piece.value === "" ? -1 : +ui.piece.value));

  const viseur = new T.Raycaster(), point = new T.Vector2();
  charger();
  $(".v3d-barre", hote).hidden = false;

  return {
    zoomer(f) { vue.zoom = Math.min(2.5, Math.max(0.12, vue.zoom * f)); demander(); },
    glisser(dx, dy) {
      vue.az += dx * 0.008;
      vue.el = Math.min(1.5, Math.max(-0.35, vue.el + dy * 0.008));
      cadrer(true);
    },
    recadrer() { vue = {...DEPART, zoom: 1}; cadrer(); },
    clic(e) {
      const r = rendu.domElement.getBoundingClientRect();
      point.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2);
      viseur.setFromCamera(point, camera);
      const [touche] = viseur.intersectObjects(planches.map(p => p.maille), false), i = touche ? touche.object.userData.i : -1;
      choisir(i >= 0 && planches[i].n === choisie ? -1 : i);
    },
  };
}
