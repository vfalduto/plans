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
  let centre = new T.Vector3(), rayon = 100, vue = {...DEPART, zoom: 1};

  /* ---------------------------------------------------------------- le meuble */
  function charger(cle) {
    const ouverts = mobiles.filter(m => m.vise).map(m => m.n), garde = choisie;
    if (racine) {
      scene.remove(racine);
      racine.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); });
    }
    modele = donnees.modeles[cle];
    racine = new T.Group();
    scene.add(racine);
    const min = [Infinity, Infinity, Infinity], max = min.map(() => -Infinity);
    for (const {b} of modele.planches) for (let i = 0; i < 3; i++) { min[i] = Math.min(min[i], b[2 * i]); max[i] = Math.max(max[i], b[2 * i + 1]); }
    centre = new T.Vector3((min[0] + max[0]) / 2, (min[2] + max[2]) / 2, (min[1] + max[1]) / 2);
    rayon = Math.hypot(...max.map((v, i) => v - min[i])) / 2;
    mobiles = modele.mobiles.map(m => {
      const groupe = new T.Group();
      if (m.axe) groupe.position.set(m.axe[0], 0, m.axe[1]);
      racine.add(groupe);
      return {...m, groupe, base: groupe.position.clone(), etat: 0, vise: ouverts.includes(m.n) ? 1 : 0};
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
    choisir(planches.findIndex(p => p.n === garde));
    majOuvrir();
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
    const angle = Math.min(camera.fov, camera.fov * camera.aspect) * Math.PI / 360;
    const d = rayon * (1 + eclat * 0.9) * vue.zoom / Math.sin(angle) * (camera.aspect < 1 ? 1.02 : 0.86), h = Math.cos(vue.el) * d;
    camera.position.set(centre.x + h * Math.cos(vue.az), centre.y + Math.sin(vue.el) * d, centre.z + h * Math.sin(vue.az));
    camera.near = d / 50;
    camera.far = d * 5;
    camera.updateProjectionMatrix();
    camera.lookAt(centre);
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
    demander();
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
    demander();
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
    demander();
  });
  ui.mobile.addEventListener("click", () => { const p = planches.find(x => x.n === choisie); if (p) basculer(p.k, !mobiles[p.k].vise); });
  ui.eclater.addEventListener("input", () => { vise = ui.eclater.value / 100; demander(); });
  ui.piece.addEventListener("change", () => choisir(ui.piece.value === "" ? -1 : +ui.piece.value));
  if (ui.modele) ui.modele.addEventListener("change", () => charger(ui.modele.value));

  const viseur = new T.Raycaster(), point = new T.Vector2();
  charger(ui.modele ? ui.modele.value : Object.keys(donnees.modeles)[0]);
  $(".v3d-barre", hote).hidden = false;

  return {
    zoomer(f) { vue.zoom = Math.min(2.5, Math.max(0.12, vue.zoom * f)); demander(); },
    glisser(dx, dy) {
      vue.az += dx * 0.008;
      vue.el = Math.min(1.5, Math.max(-0.35, vue.el + dy * 0.008));
      demander();
    },
    recadrer() { vue = {...DEPART, zoom: 1}; demander(); },
    clic(e) {
      const r = rendu.domElement.getBoundingClientRect();
      point.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2);
      viseur.setFromCamera(point, camera);
      const [touche] = viseur.intersectObjects(planches.map(p => p.maille), false), i = touche ? touche.object.userData.i : -1;
      choisir(i >= 0 && planches[i].n === choisie ? -1 : i);
    },
  };
}
