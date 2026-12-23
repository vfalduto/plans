/* @site reel : de vraies formes qui s'ouvrent (modele.formes, champ k de commun/visionneuse.js), sur un petit modèle écrit ici.
   - tiroir coulissant et porte à charnière, ouverts : la même image que les mêmes formes dessinées déjà ouvertes ;
   - une forme en échec : l'image des volumes simples, fermée comme ouverte ;
   - un élément ouvert se choisit en le touchant là où il est ;
   - un modèle allégé qui arrive quand le tiroir est déjà ouvert : la même image que s'il était arrivé avant ;
   - sans k, une forme reste sur place. */
async page => {
  const BASE = new URL(page.url()).origin, echecs = [], erreurs = [];
  page.on("pageerror", e => erreurs.push(e.message));
  await page.emulateMedia({reducedMotion: "reduce"});
  const verifier = (vrai, quoi) => { if (!vrai) echecs.push(quoi); };
  const attendre = ms => page.evaluate(ms => new Promise(f => setTimeout(f, ms)), ms);
  const monter = async modele => {
    await page.evaluate(async ([BASE, modele]) => {
      document.body.innerHTML = '<section><div class="v3d" style="position:relative;width:600px;height:400px"><div class="v3d-barre" hidden>'
        + '<button data-3d="ouvrir"></button></div></div><p class="bandeau"><span class="mes"></span></p><select data-3d="piece"></select>'
        + '<div data-3d="info"></div><button data-3d="mobile"></button></section>';
      const s = document.createElement("script"), section = document.querySelector("section");
      s.type = "application/json";
      s.textContent = JSON.stringify({matieres: {bois: "#C9A57A", rouge: "#FF0000"}, ouverts: modele.mobiles.map(m => m.n), depart: {az: 0.6, el: 0.5},
                                      modele: {genes: [], ...modele}});
      document.querySelector(".v3d").append(s);
      window.vue3d = (await import(BASE + "/commun/visionneuse.js")).ouvrir(section, section);
      window.images ||= {};
    }, [BASE, modele]);
    await attendre(200);
  };
  const basculer = async () => { await page.evaluate(() => document.querySelector('[data-3d="ouvrir"]').click()); await attendre(100); };
  const volumes = () => page.evaluate(() => document.querySelector(".v3d").dataset.volumes || "");
  // garde l'image du canevas sous ce nom, et dit combien de points ne sont pas du fond
  const garder = nom => page.evaluate(nom => new Promise(fin => {
    window.vue3d.zoomer(1);
    requestAnimationFrame(() => {
      const t = document.querySelector("canvas"), d = document.createElement("canvas");
      d.width = t.width; d.height = t.height;
      const x = d.getContext("2d", {willReadFrequently: true});
      x.drawImage(t, 0, 0);
      const p = window.images[nom] = x.getImageData(0, 0, d.width, d.height);
      let n = 0;
      for (let k = 3; k < p.data.length; k += 4) n += p.data[k] > 200;
      fin(n);
    });
  }), nom);
  // points nettement différents entre deux images gardées
  const ecart = (a, b) => page.evaluate(([a, b]) => {
    const [p, q] = [window.images[a].data, window.images[b].data];
    let n = 0;
    for (let k = 0; k < p.length; k += 4) n += [0, 1, 2, 3].some(i => Math.abs(p[k + i] - q[k + i]) > 24);
    return n;
  }, [a, b]);
  const pareil = async (a, b, quoi) => { const n = await ecart(a, b); verifier(n < 60, quoi + " : " + n + " points d'écart"); };
  const differe = async (a, b, quoi) => { const n = await ecart(a, b); verifier(n > 1000, quoi + " : " + n + " points d'écart seulement"); };

  const fond = {n: "Fond", b: [-10, 0, 0, 100, 0, 60], m: "bois"}, boite = (n, b, k) => ({n, b, m: n === "Fond" ? "bois" : "rouge", ...(k === undefined ? {} : {k})});
  const enFormes = ps => ({dessins: Object.fromEntries(ps.map((p, i) => ["d" + i, [{f: "boite", b: p.b}]])),
                           formes: ps.map((p, i) => ({n: p.n, m: p.m, o: "d" + i, ...(p.k === undefined ? {} : {k: p.k})}))});
  // fermé, puis ouvert à la main : le tiroir de 40 vers x ; la porte de 90° autour de (2, 0), selon la convention des volumes
  const CAS = {
    tiroir: [{n: "Tiroir", course: [40, 0]}, [0, 30, 10, 60, 10, 40], [40, 70, 10, 60, 10, 40]],
    porte: [{n: "Porte", tour: "z", pivot: [2, 0, 0], angle: 90}, [0, 2, 0, 60, 5, 55], null],
  };
  for (const [nom, [mobile, ferme, ouvert]] of Object.entries(CAS)) {
    const p = boite(mobile.n, ferme, 0), planches = [fond, p];
    await monter({planches, mobiles: [mobile]});
    await garder(nom + " volume fermé");
    await basculer();
    verifier(await garder(nom + " volume ouvert") > 5000, nom + " : rien n'est dessiné");
    await differe(nom + " volume fermé", nom + " volume ouvert", nom + ", volume : ne bouge pas");

    await monter({planches, mobiles: [mobile], ...enFormes(planches)});
    verifier(await volumes() === "", nom + " : resté en volume simple");
    await garder(nom + " forme fermée");
    await basculer();
    await garder(nom + " forme ouverte");
    await differe(nom + " forme fermée", nom + " forme ouverte", nom + ", forme : ne bouge pas");
    // les volumes ouverts ont des traits, les formes non : on compare avec les mêmes formes dessinées déjà ouvertes
    const angle = mobile.angle * Math.PI / 180, [px, py] = mobile.pivot || [];
    const tourner = (x, y) => [px + (x - px) * Math.cos(angle) + (y - py) * Math.sin(angle), py - (x - px) * Math.sin(angle) + (y - py) * Math.cos(angle)];
    const coins = ouvert || (() => { const [a, b] = [tourner(ferme[0], ferme[2]), tourner(ferme[1], ferme[3])];
                                     return [Math.min(a[0], b[0]), Math.max(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[1], b[1]), ferme[4], ferme[5]]; })();
    const fixes = [fond, boite(mobile.n, coins)];
    await monter({planches: fixes, mobiles: [], ...enFormes(fixes)});
    await garder(nom + " attendu");
    await pareil(nom + " forme ouverte", nom + " attendu", nom + " ouvert, pas à la place du volume");
    await basculer();

    // toucher l'élément là où il est, ouvert
    await monter({planches, mobiles: [mobile], ...enFormes(planches)});
    await basculer();
    await garder("choix");
    const info = await page.evaluate(() => {
      const {data, width} = window.images.choix, rouges = [];
      for (let k = 0; k < data.length; k += 4) if (data[k] > 120 && data[k + 1] < 60) rouges.push(k / 4);
      const i = rouges[rouges.length >> 1], c = document.querySelector("canvas"), r = c.getBoundingClientRect(), e = width / r.width;
      window.vue3d.clic({clientX: r.left + (i % width + 0.5) / e, clientY: r.top + (Math.floor(i / width) + 0.5) / e});
      return document.querySelector('[data-3d="info"]').textContent + " / " + document.querySelector('[data-3d="mobile"]').textContent;
    });
    verifier(info.startsWith(mobile.n) && info.endsWith("Fermer " + mobile.n), nom + " touché ouvert : " + info);

    // une forme en échec : exactement les volumes, fermés et ouverts
    const abimees = enFormes(planches);
    abimees.dessins = {d0: [{f: "inconnue"}], d1: [{f: "inconnue"}]};
    await monter({planches, mobiles: [mobile], ...abimees});
    verifier((await volumes()).includes(mobile.n), nom + " : l'échec n'est pas dit");
    await garder("repli fermé");
    await basculer();
    await garder("repli ouvert");
    await pareil("repli fermé", nom + " volume fermé", nom + ", repli fermé");
    await pareil("repli ouvert", nom + " volume ouvert", nom + ", repli ouvert");

    // un modèle chargé en différé, arrivé avant ou après l'ouverture
    const modele = {planches, mobiles: [mobile], dessins: {citron: {u: "modeles/lemon.json"}}, formes: [{n: mobile.n, o: "citron", p: [2, 30, 15], e: 3, k: 0}]};
    await monter(modele);
    await attendre(300);
    await garder("à l'heure fermé");
    await basculer();
    await garder("à l'heure ouvert");
    let lacher;
    const verrou = new Promise(f => { lacher = f; });
    await page.route("**/modeles/lemon.json", async r => { await verrou; await r.continue(); });
    await monter(modele);
    await basculer();
    await garder("avant l'arrivée");
    lacher();
    await attendre(500);
    await garder("en retard ouvert");
    await basculer();
    await garder("en retard fermé");
    await page.unroute("**/modeles/lemon.json");
    await differe("avant l'arrivée", "en retard ouvert", nom + ", modèle en retard : jamais posé");
    await pareil("en retard ouvert", "à l'heure ouvert", nom + ", modèle en retard, ouvert");
    await pareil("en retard fermé", "à l'heure fermé", nom + ", modèle en retard, fermé");
  }

  // sans k, comme avant : la forme reste sur place
  const [mobile, ferme] = CAS.tiroir, planches = [fond, boite("Tiroir", ferme, 0)], sans = enFormes(planches);
  for (const f of sans.formes) delete f.k;
  await monter({planches, mobiles: [mobile], ...sans});
  await basculer();
  await garder("sans k");
  await differe("sans k", "tiroir forme ouverte", "sans k, la forme a suivi le tiroir");
  return {ok: !echecs.length && !erreurs.length, echecs, erreurs};
}
