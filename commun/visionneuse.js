/* 3D d'un meuble ou d'une pièce, dans la page : les mêmes volumes que les plans, le débit et Blender.
   Chargé par site.js à la première ouverture de l'onglet 3D, avec three.js (commun/three/, copie figée).
   Le modèle est dans le <script type="application/json"> de .v3d, écrit par commun/meuble_pages.py (onglet_3d) : cotes en cm,
   x vers la pièce, y vers la droite du mur vu de dos, z vers le haut ; three.js reçoit (x, z, y).
   planches : n nom (plusieurs volumes du même nom se choisissent ensemble), b [x0, x1, y0, y1, z0, z1], m matière,
     c axe d'un cylindre (« x », « y », « z »), g {p, t} maillage (points en cm, triangles), k rang de son mobile,
     s [[x0, x1, y0, y1, z0, z1], …] morceaux d'une pièce entaillée (un seul objet, sans trait entre eux ; b : la pièce
     entière), a angle en degrés autour de la verticale, par le milieu de b (de x vers y), v dehors du mur qui le porte
     (effacé quand la caméra passe derrière), l sa couche (réseaux, plafond).
   mobiles : course (nombre selon x, ou [dx, dy]) ou axe [x, y] et sens (porte à 90°), ou tour (« x », « y », « z »), pivot
     [x, y, z] et angle en degrés ; dans : le rang du mobile qui le porte ; apres : le rang de celui à ouvrir d'abord (un bac
     derrière une porte) : l'ouvrir ouvre aussi cette porte, la refermer le rentre.
   Facultatif, pour une pièce : modele.fiches {nom: [lignes]}, modele.marques [{n, t, p}], donnees.couches [{id, voile}],
     donnees.depart {az, el}. Une matière est une couleur, ou [couleur, opacité] ; une couleur « --nom » est une variable CSS de
     la page : elle suit le choix fait dans « Personnaliser ».
   Un bouton data-3d="marques" dans la barre cache et remontre ces marques ; il ne paraît que s'il y en a.
   Facultatif, pour une page à options « choix » : l'état est l'ensemble des jetons « option:valeur » de html[data-options], plus
     « nom:valeur » de chaque <select data-etat="nom"> de l'onglet (data-suit="vue" : il suit l'élément affiché dans cette vue).
     planches : si, les jetons qu'il lui faut pour être là ; f, un volume qui ne se touche pas (faisceau), à choisir dans la liste.
     mobiles : sauf, les jetons des états où il ne s'ouvre pas. Une matière peut être {jeton: couleur}.
   Facultatif, de vraies formes à la place des volumes : modele.formes [{n, m, si, o, p, a, e, k}] ; o, le nom d'un dessin de
     modele.dessins {nom: [formes de commun/formes.js] ou {u: adresse d'un modèle allégé, vue depuis commun/}} ; p [x, y, z] sa place,
     a son angle en degrés, r [[axe, degrés], …] d'autres tours, faits avant (modèle debout, penché), e son échelle ; k le rang de son
     mobile, comme pour un volume : elle s'ouvre avec lui (place donnée fermée) ; sans m, les couleurs du modèle. Elles remplacent à l'écran les volumes de même nom et de
     même « si », qui restent la mesure et le cadrage. Si une seule échoue, les volumes de cet élément restent (.v3d[data-volumes]). */
import * as T from "./three/three.module.min.js";
import {charger as chargerModele, dessiner as dessinerFormes} from "./formes.js";

const $ = (s, r) => r.querySelector(s);
const cote = v => String(Math.round(v * 100) / 100).replace(".", ",");
const AXES = {x: [1, 0, 0], y: [0, 0, 1], z: [0, 1, 0]};   // axe du modèle -> celui de three.js
const COULEUR = nom => getComputedStyle(document.documentElement).getPropertyValue(nom).trim();

export function ouvrir(element, section) {
  const hote = $(".v3d", element), donnees = JSON.parse($("script", hote).textContent);
  const ui = Object.fromEntries([...section.querySelectorAll("[data-3d]")].map(x => [x.getAttribute("data-3d"), x]));
  const DEPART = donnees.depart || {az: 0.62, el: 0.42};     // trois quarts depuis la pièce, comme la vue iso
  const cases = [...section.querySelectorAll("[data-couche]")], couches = donnees.couches || [];
  const reglages = [...section.querySelectorAll("select[data-etat]")];
  const etat = () => new Set([...(document.documentElement.dataset.options || "").split(" "), ...reglages.map(s => s.dataset.etat + ":" + s.value)]);
  let jetons = etat();
  const presente = p => !p.si || p.si.split(" ").every(j => jetons.has(j));
  const empeche = m => (m.sauf || []).some(j => jetons.has(j));
  const teinte = m => {
    let couleur = [m].flat()[0];
    if (typeof couleur === "object") couleur = couleur[Object.keys(couleur).find(j => jetons.has(j))] || Object.values(couleur)[0];
    return couleur.startsWith("--") ? COULEUR(couleur) || "#cccccc" : couleur;
  };
  const mes = $(".bandeau .mes", section), doux = !matchMedia("(prefers-reduced-motion:reduce)").matches;

  const rendu = new T.WebGLRenderer({antialias: true, alpha: true});
  rendu.setPixelRatio(Math.min(devicePixelRatio, 2));
  rendu.domElement.setAttribute("role", "img");
  hote.prepend(rendu.domElement);
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(28, 1, 5, 5000);
  scene.add(new T.HemisphereLight(0xffffff, 0xb9b2a6, 2.3));
  const soleil = new T.DirectionalLight(0xffffff, 1.7);
  scene.add(soleil, soleil.target);

  let modele, racine, formes = [], planches = [], mobiles = [], marques = [], choisie = null, eclat = 0, vise = 0;
  let cadre = null, caches = new Set();                       // l'élément sur lequel on zoome, ceux qu'on a masqués
  let centre = new T.Vector3(), vue = {...DEPART, zoom: 1};
  let regard = new T.Vector3(), distance = 0, but = null;     // ce que la caméra vise, et où elle va (cadrer)

  /* ---------------------------------------------------------------- le meuble */
  function charger() {
    modele = donnees.modele;
    jetons = etat();
    racine = new T.Group();
    scene.add(racine);
    const min = [Infinity, Infinity, Infinity], max = min.map(() => -Infinity);
    for (const {b} of modele.planches) for (let i = 0; i < 3; i++) { min[i] = Math.min(min[i], b[2 * i]); max[i] = Math.max(max[i], b[2 * i + 1]); }
    centre = new T.Vector3((min[0] + max[0]) / 2, (min[2] + max[2]) / 2, (min[1] + max[1]) / 2);
    mobiles = modele.mobiles.map(m => {
      const groupe = new T.Group();
      const pivot = m.pivot || (m.axe ? [m.axe[0], m.axe[1], 0] : [0, 0, 0]);
      groupe.position.set(pivot[0], pivot[2], pivot[1]);
      const absolu = groupe.position.clone();
      return {...m, groupe, absolu, base: absolu.clone(), etat: 0, vise: 0,
              tour: m.tour || (m.axe ? "z" : ""), angle: m.angle ?? 90 * m.sens, glisse: [m.course || 0].flat()};
    });
    for (const m of mobiles) {
      const chef = mobiles[m.dans];
      if (chef) m.groupe.position.copy(m.base.sub(chef.absolu));
      (chef ? chef.groupe : racine).add(m.groupe);
    }
    planches = modele.planches.map((p, i) => {
      const [x0, x1, y0, y1, z0, z1] = p.b, milieu = new T.Vector3((x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2);
      const forme = volume(p, milieu), opacite = [donnees.matieres[p.m]].flat()[1];
      const maille = new T.Mesh(forme, new T.MeshLambertMaterial({color: teinte(donnees.matieres[p.m])}));
      const aretes = new T.LineSegments(new T.EdgesGeometry(forme, 30), new T.LineBasicMaterial({color: 0x2a2520, transparent: true, opacity: 0.55}));
      maille.add(aretes);
      const m = mobiles[p.k], demi = [(x1 - x0) / 2, (z1 - z0) / 2, (y1 - y0) / 2];
      maille.userData = {i, milieu, demi, aretes, opacite: opacite ?? 1, base: m ? milieu.clone().sub(m.absolu) : milieu.clone()};
      if (p.a) maille.rotation.y = -p.a * Math.PI / 180;     // de l'axe x vers l'axe y du modèle
      (m ? m.groupe : racine).add(maille);
      return {...p, maille};
    });
    habiller();
    marques = (modele.marques || []).map(({n, t, p}) => {
      const image = etiquette(t), s = new T.Sprite(new T.SpriteMaterial({map: new T.CanvasTexture(image), depthTest: false}));
      s.material.map.colorSpace = T.SRGBColorSpace;
      s.position.set(p[0], p[2], p[1]);
      s.scale.set(17 * image.width / image.height, 17, 1);
      s.renderOrder = 9;
      s.userData.i = planches.findIndex(x => x.n === n);
      racine.add(s);
      return s;
    });
    if (ui.marques) ui.marques.hidden = !marques.length;
    lister();
    if (ui.prix) ui.prix.textContent = modele.prix;
    choisir(-1);
  }

  /* les vraies formes, élément par élément : toutes celles d'un élément, ou ses volumes simples */
  function habiller() {
    const dessins = {}, groupes = new Map(), rates = [], cle = x => x.n + "/" + (x.si || "");
    const dessin = o => dessins[o] ||= modele.dessins[o].u ? chargerModele(modele.dessins[o].u) : dessinerFormes(modele.dessins[o]);
    for (const f of modele.formes || []) groupes.set(cle(f), [...(groupes.get(cle(f)) || []), f]);
    const rate = (f, e) => {
      console.warn("3D, " + f.n + " en volume simple : " + e.message);
      rates.push(f.n);
      hote.dataset.volumes = rates.join(", ");
    };
    for (const [k, groupe] of groupes) {
      const siennes = planches.filter(p => cle(p) === k);
      if (!siennes.length) continue;
      const poserFormes = geometries => {
        for (const p of siennes) p.habille = true;
        groupe.forEach((f, i) => formes.push(forme(f, geometries[i], siennes[0])));
      };
      try {
        const geometries = groupe.map(f => dessin(f.o));
        for (const g of geometries) if (g instanceof Promise) g.catch(() => {});      // dit une seule fois, ci-dessous
        if (geometries.some(g => g instanceof Promise)) Promise.all(geometries).then(g => { poserFormes(g); peindre(); demander(); }).catch(e => rate(groupe[0], e));
        else poserFormes(geometries);
      } catch (e) { rate(groupe[0], e); }
    }
  }
  function forme(f, geometrie, planche) {
    const [x, y, z] = f.p || [0, 0, 0], matiere = f.m && donnees.matieres[f.m], mobile = mobiles[f.k];
    const maille = new T.Mesh(geometrie, new T.MeshLambertMaterial({side: T.DoubleSide, vertexColors: !matiere}));
    maille.position.set(x, z, y);
    if (mobile) maille.position.sub(mobile.absolu);
    for (const [axe, d] of [...(f.r || []), ["z", f.a || 0]])          // le repère de three.js est le miroir du modèle : tours inversés
      maille.quaternion.premultiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(+(axe === "x"), +(axe === "z"), +(axe === "y")), -d * Math.PI / 180));
    maille.scale.setScalar(f.e || 1);
    maille.userData = {i: planche.maille.userData.i, opacite: (matiere && [matiere].flat()[1]) ?? 1};
    (mobile ? mobile.groupe : racine).add(maille);
    return {...f, planche, maille};
  }

  /* la liste des éléments de l'état actuel, chacun une fois */
  const premier = nom => planches.findIndex(x => x.n === nom && presente(x));
  function lister() {
    const premiers = planches.map((p, i) => [p, i]).filter(([p, i]) => premier(p.n) === i);
    ui.piece.replaceChildren(new Option(modele.fiches ? "aucun" : "toutes", ""),
                             ...premiers.map(([p, i]) => new Option(p.n + (p.r ? " (" + p.r + ")" : ""), i)));
  }

  /* la forme d'un volume, autour de son milieu */
  function volume(p, milieu) {
    const [x0, x1, y0, y1, z0, z1] = p.b, cotes = {x: x1 - x0, y: y1 - y0, z: z1 - z0};
    if (p.g) {
      const points = p.g.t.flatMap(i => [p.g.p[3 * i] - milieu.x, p.g.p[3 * i + 2] - milieu.y, p.g.p[3 * i + 1] - milieu.z]);
      const forme = new T.BufferGeometry();
      forme.setAttribute("position", new T.Float32BufferAttribute(points, 3));
      forme.computeVertexNormals();
      return forme;
    }
    if (p.s) return assemblage(p.s, milieu);
    if (!p.c) return new T.BoxGeometry(cotes.x, cotes.z, cotes.y);
    const r = cotes[p.c === "x" ? "y" : "x"] / 2, forme = new T.CylinderGeometry(r, r, cotes[p.c], 28);
    if (p.c === "x") forme.rotateZ(Math.PI / 2);
    if (p.c === "y") forme.rotateX(Math.PI / 2);
    return forme;
  }

  /* des boîtes jointives en un seul volume : la grille de leurs bords, dont on ne garde que les faces du dehors ; deux
     carreaux dans le même plan n'ont pas de trait entre eux */
  function assemblage(boites, milieu) {
    const bords = [0, 1, 2].map(i => [...new Set(boites.flatMap(b => [b[2 * i], b[2 * i + 1]]))].sort((a, b) => a - b));
    const plein = c => c.every((n, i) => n >= 0 && n < bords[i].length - 1)
      && boites.some(b => c.every((n, i) => b[2 * i] <= bords[i][n] && b[2 * i + 1] >= bords[i][n + 1]));
    const points = [], sommet = c => points.push(bords[0][c[0]] - milieu.x, bords[2][c[2]] - milieu.y, bords[1][c[1]] - milieu.z);
    for (let x = 0; x < bords[0].length - 1; x++) for (let y = 0; y < bords[1].length - 1; y++) for (let z = 0; z < bords[2].length - 1; z++) {
      const c = [x, y, z];
      if (plein(c)) for (let i = 0; i < 3; i++) for (const cote of [0, 1]) {
        const voisin = [...c];
        voisin[i] += cote ? 1 : -1;
        if (plein(voisin)) continue;
        const [u, v] = [(i + 1) % 3, (i + 2) % 3];
        const coin = (a, b) => { const p = [...c]; p[i] += cote; p[u] += a; p[v] += b; return p; };
        const carre = [coin(0, 0), coin(1, 0), coin(1, 1), coin(0, 1)];
        if (cote) carre.reverse();                       // le repère de three.js est le miroir de celui du modèle
        for (const k of [0, 1, 2, 0, 2, 3]) sommet(carre[k]);
      }
    }
    const forme = new T.BufferGeometry();
    forme.setAttribute("position", new T.Float32BufferAttribute(points, 3));
    forme.computeVertexNormals();
    return forme;
  }

  /* une marque posée sur la pièce (« à retravailler ») */
  function etiquette(texte) {
    const image = document.createElement("canvas"), x = image.getContext("2d"), police = "700 44px sans-serif";
    x.font = police;
    image.width = x.measureText(texte).width + 48;
    image.height = 72;
    x.fillStyle = "#C8412C";
    x.beginPath();
    x.roundRect(0, 0, image.width, 72, 14);
    x.fill();
    x.font = police;
    x.fillStyle = "#fff";
    x.textBaseline = "middle";
    x.fillText(texte, 24, 38);
    return image;
  }

  /* ce qui se voit : les couches cochées, sans les éléments masqués ni les murs entre la caméra et la pièce ; une couche
     « voile » cochée rend le reste translucide */
  const active = id => !id || cases.some(c => c.dataset.couche === id && c.checked);
  const voile = () => couches.some(c => c.voile && active(c.id));
  const montree = p => presente(p) && active(p.l) && !caches.has(p.n);
  function voir() {
    const murs = ui.murs ? ui.murs.value : "tous", trouble = voile();
    for (const p of planches) {
      const {material: matiere, userData: u} = p.maille;
      const derriere = p.v && (murs === "aucun" || (murs === "auto" && p.v[0] * Math.cos(vue.az) + p.v[1] * Math.sin(vue.az) > 0.12));
      p.vue = montree(p) && !derriere;
      p.maille.visible = p.vue && !p.habille;
      const opacite = trouble && !p.l && p.n !== choisie ? 0.12 * u.opacite : u.opacite;
      if (matiere.opacity === opacite) continue;
      matiere.opacity = opacite;
      matiere.transparent = opacite < 1;
      matiere.depthWrite = opacite === 1;
      matiere.needsUpdate = true;
      u.aretes.material.opacity = 0.55 * Math.max(opacite, 0.35);
    }
    for (const {maille, planche} of formes) {
      const opacite = maille.userData.opacite * planche.maille.material.opacity / planche.maille.userData.opacite;
      maille.visible = planche.vue;
      if (maille.material.opacity === opacite) continue;
      Object.assign(maille.material, {opacity: opacite, transparent: opacite < 1, depthWrite: opacite === 1, needsUpdate: true});
    }
  }

  /* place de chaque planche : fermée, plus l'ouverture, plus l'éclatement (elle s'écarte du centre du meuble) */
  function poser() {
    for (const m of mobiles) {
      if (m.tour) m.groupe.setRotationFromAxisAngle(new T.Vector3(...AXES[m.tour]), m.etat * m.angle * Math.PI / 180);
      else m.groupe.position.set(m.base.x + m.etat * m.glisse[0], m.base.y, m.base.z + m.etat * (m.glisse[1] || 0));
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
    const vues = planches.filter(p => montree(p) && (!cadre || p.n === cadre));
    const points = (vues.length ? vues : planches).flatMap(({maille}) => {
      const [x, y, z] = maille.userData.demi;
      return [-1, 1].flatMap(a => [-1, 1].flatMap(b => [-1, 1].map(c =>
        new T.Vector3(a * x, b * y, c * z).applyMatrix4(maille.matrixWorld))));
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
    if (cadre) d = Math.max(d, 160);                          // un petit élément garde un peu de ce qui l'entoure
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
    voir();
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
  function peindre() {
    for (const x of [...planches, ...formes]) {
      const {material: matiere} = x.maille, choisi = x.n === choisie, propres = !x.m && !choisi;     // les couleurs du modèle
      matiere.color.set(choisi ? COULEUR("--repere") : propres ? "#ffffff" : teinte(donnees.matieres[x.m]));
      if (matiere.vertexColors !== propres) Object.assign(matiere, {vertexColors: propres, needsUpdate: true});
    }
  }
  if (Object.values(donnees.matieres).some(m => String([m].flat()[0]).startsWith("--")))
    new MutationObserver(() => { peindre(); demander(); }).observe(document.documentElement, {attributes: true, attributeFilter: ["style"]});
  /* l'état de la page a changé : ce qui n'y est plus n'est plus choisi, ce qui n'y ouvre plus se referme */
  function changerEtat() {
    jetons = etat();
    mobiles.forEach((m, i) => { if (m.vise && empeche(m)) fermer(i); });
    if (cadre && premier(cadre) < 0) cadre = null;
    lister();
    choisir(choisie === null ? -1 : premier(choisie));
    cadrer();
  }
  if (donnees.modele.planches.some(p => p.si) || Object.values(donnees.matieres).some(m => typeof [m].flat()[0] === "object"))
    new MutationObserver(changerEtat).observe(document.documentElement, {attributes: true, attributeFilter: ["data-options"]});
  for (const s of reglages) {
    s.addEventListener("change", changerEtat);
    const scene = s.dataset.suit && $(`section.vue[data-vue="${s.dataset.suit}"] .scene`, document);
    if (!scene) continue;
    const suivre = () => {
      const e = $(":scope > .element:not([hidden])", scene);
      if (!e || e.dataset.k === s.value || ![...s.options].some(o => o.value === e.dataset.k)) return;
      s.value = e.dataset.k;
      if (modele) changerEtat();
    };
    suivre();
    new MutationObserver(suivre).observe(scene, {subtree: true, attributes: true, attributeFilter: ["hidden"]});
  }
  function choisir(i) {
    const p = planches[i];
    choisie = p ? p.n : null;
    peindre();
    ui.piece.value = p ? premier(p.n) : "";
    ui.info.replaceChildren();
    const ligne = texte => { const e = document.createElement("p"); e.textContent = texte; ui.info.append(e); };
    const fiche = p && modele.fiches && modele.fiches[p.n];
    if (!p) ligne(modele.fiches ? "Touchez un élément pour voir son nom, ses mesures et son contenu."
                                : "Touchez une planche pour voir son nom et ses mesures.");
    else if (fiche) {
      ligne(p.n);
      fiche.forEach(ligne);
      mes.textContent = p.n + " : " + fiche[0];
    } else {
      const [x0, x1, y0, y1, z0, z1] = p.b, dims = p.d || [y1 - y0, x1 - x0, z1 - z0].map(cote).join(" × ");
      ligne(p.n + (p.r ? ", repère " + p.r : ""));
      ligne(dims + (p.d ? " (longueur dans le sens du fil, largeur, épaisseur)" : " (largeur, profondeur, hauteur)"));
      if (p.q) ligne(p.q);
      mes.textContent = p.n + " : " + dims;
    }
    mes.hidden = !p;
    ui.mobile.hidden = !(p && mobileDe(p));
    for (const b of [ui.viser, ui.masquer]) if (b) b.hidden = !p;
    if (ui.remontrer) ui.remontrer.hidden = !caches.size;
    majOuvrir();
    demander();
  }

  /* ---------------------------------------------------------------- portes et tiroirs */
  const mobileDe = p => { const x = planches.find(x => x.n === p.n && x.k !== undefined); return x && mobiles[x.k]; };
  function fermer(i) {
    mobiles[i].vise = 0;
    mobiles.forEach((m, j) => { if (m.apres === i && m.vise) fermer(j); });
  }
  const derriere = (i, j) => { for (let k = mobiles[i].apres; k !== undefined; k = mobiles[k].apres) if (k === j) return true; return false; };
  function basculer(i, ouvert) {
    i = mobiles[i].dans ?? i;                         // le second vantail suit le premier
    if (ouvert && empeche(mobiles[i])) return;
    if (!ouvert) fermer(i);
    else {
      if (mobiles[i].apres !== undefined) basculer(mobiles[i].apres, true);
      mobiles[i].vise = 1;
    }
    if (ouvert) for (const [a, b] of modele.genes) {   // celui qui gênerait se referme
      if (derriere(a, b) || derriere(b, a)) continue;
      if (a === i) fermer(b);
      if (b === i) fermer(a);
    }
    for (const m of mobiles) if (m.dans !== undefined) m.vise = mobiles[m.dans].vise;
    majOuvrir();
    cadrer();
  }
  function majOuvrir() {
    const un = mobiles.some(m => m.vise);
    ui.ouvrir.hidden = !mobiles.length;
    ui.ouvrir.setAttribute("aria-pressed", String(un));
    ui.ouvrir.textContent = un ? "Fermer" : "Ouvrir";
    const p = planches.find(x => x.n === choisie), m = p && mobileDe(p);
    if (m) ui.mobile.disabled = empeche(m);
    if (m) ui.mobile.textContent = (m.vise ? "Fermer " : "Ouvrir ") + m.n;
  }

  ui.ouvrir.addEventListener("click", () => {
    if (mobiles.some(m => m.vise)) mobiles.forEach(m => { m.vise = 0; });
    else mobiles.forEach((m, i) => { if (donnees.ouverts.includes(m.n)) basculer(i, true); });
    majOuvrir();
    cadrer();
  });
  ui.mobile.addEventListener("click", () => { const p = planches.find(x => x.n === choisie); const m = p && mobileDe(p); if (m) basculer(mobiles.indexOf(m), !m.vise); });
  if (ui.eclater) ui.eclater.addEventListener("input", () => { vise = ui.eclater.value / 100; cadrer(); });
  ui.piece.addEventListener("change", () => choisir(ui.piece.value === "" ? -1 : +ui.piece.value));

  if (ui.marques) ui.marques.addEventListener("click", () => {
    const montrees = ui.marques.getAttribute("aria-pressed") !== "true";
    ui.marques.setAttribute("aria-pressed", String(montrees));
    for (const s of marques) s.visible = montrees;
    demander();
  });
  if (ui.murs) ui.murs.addEventListener("change", demander);
  for (const c of cases) c.addEventListener("change", cadrerTout);
  if (ui.viser) ui.viser.addEventListener("click", () => { cadre = choisie; vue.zoom = 1; cadrer(); });
  if (ui.masquer) ui.masquer.addEventListener("click", () => { caches.add(choisie); if (cadre === choisie) cadre = null; choisir(-1); });
  if (ui.remontrer) ui.remontrer.addEventListener("click", () => { caches.clear(); choisir(choisie === null ? -1 : premier(choisie)); });
  function cadrerTout() { cadre = null; cadrer(); }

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
    recadrer() { vue = {...DEPART, zoom: 1}; cadrerTout(); },
    clic(e) {
      const r = rendu.domElement.getBoundingClientRect();
      point.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2);
      viseur.setFromCamera(point, camera);
      // une marque d'abord, puis un réseau si le reste est translucide, puis ce qui se voit
      const visibles = [...planches, ...formes].filter(p => p.maille.visible && !p.f), trouble = voile();
      const touche = [marques.filter(s => s.visible), trouble ? visibles.filter(p => p.l).map(p => p.maille) : [], visibles.map(p => p.maille)]
        .map(liste => viseur.intersectObjects(liste, false)[0]).find(Boolean), i = touche ? touche.object.userData.i : -1;
      choisir(i >= 0 && planches[i].n === choisie ? -1 : i);
    },
  };
}
