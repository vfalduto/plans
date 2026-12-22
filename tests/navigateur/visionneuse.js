/* @site reel : la visionneuse 3D (commun/visionneuse.js) sur un petit modèle écrit ici : ce que l'enfilade et la cuisine n'ont pas.
   - s : une pièce entaillée est un seul objet, visible de tous les côtés, sans trait entre ses morceaux ;
   - c « y » : un rond dans l'axe du mur ; a : une planche tournée autour de la verticale ;
   - course [0, dy] : une porte qui glisse le long du mur ;
   - apres : ouvrir le bac ouvre la porte devant lui, refermer la porte rentre le bac. */
async page => {
  const BASE = new URL(page.url()).origin, echecs = [], erreurs = [];
  page.on("console", m => { if (m.type() === "error") erreurs.push(m.text()); });
  page.on("pageerror", e => erreurs.push(e.message));
  await page.emulateMedia({reducedMotion: "reduce"});
  const essai = (planches, mobiles = [], tours = 0) => page.evaluate(async ([BASE, planches, mobiles, tours]) => {
    document.body.innerHTML = '<section><div class="v3d" style="position:relative;width:600px;height:400px"><div class="v3d-barre" hidden>'
      + '<button data-3d="ouvrir"></button></div></div><p class="bandeau"><span class="mes"></span></p><select data-3d="piece"></select>'
      + '<div data-3d="info"></div><button data-3d="mobile"></button></section>';
    const s = document.createElement("script"), section = document.querySelector("section");
    s.type = "application/json";
    s.textContent = JSON.stringify({matieres: {bois: "#C9A57A"}, ouverts: mobiles.map(m => m.n), modele: {planches, mobiles, genes: []}});
    document.querySelector(".v3d").append(s);
    const c = (await import(BASE + "/commun/visionneuse.js")).ouvrir(section, section);
    await new Promise(f => setTimeout(f, 150));
    const image = agir => new Promise(fin => {
      agir();
      requestAnimationFrame(() => {
        const t = document.querySelector("canvas"), d = document.createElement("canvas");
        d.width = t.width; d.height = t.height;
        const x = d.getContext("2d", {willReadFrequently: true});
        x.drawImage(t, 0, 0);
        const p = x.getImageData(0, 0, d.width, d.height).data, r = {peints: 0, sombres: 0, h: 0};
        let g = 1e9, dr = -1;
        for (let k = 0; k < p.length; k += 4) {
          if (p[k + 3] > 200) { r.peints++; g = Math.min(g, k / 4 % d.width); dr = Math.max(dr, k / 4 % d.width); if (p[k] < 110) r.sombres++; }
          r.h = (r.h * 31 + p[k] + p[k + 3]) | 0;
        }
        r.large = dr - g;
        fin(r);
      });
    });
    const sortie = {ferme: await image(() => c.glisser(tours, 0))};
    sortie.ouvert = await image(() => document.querySelector('[data-3d="ouvrir"]').click());
    sortie.choix = document.querySelector('[data-3d="piece"]').options.length - 1;
    return sortie;
  }, [BASE, planches, mobiles, tours]);
  const verifier = (vrai, quoi) => { if (!vrai) echecs.push(quoi); };

  const b = [0, 30, 0, 100, 0, 20], boite = {n: "Planche", b, m: "bois"};
  // la même planche, entière ou en trois morceaux jointifs : la même image, de face, de dos et de côté
  for (const tours of [0, 200, 400, 600]) {
    const [entiere, coupee] = [await essai([boite], [], tours),
                               await essai([{...boite, s: [[0, 30, 0, 40, 0, 20], [0, 30, 40, 70, 0, 20], [0, 30, 70, 100, 0, 20]]}], [], tours)];
    verifier(entiere.ferme.peints > 5000 && Math.abs(entiere.ferme.peints - coupee.ferme.peints) < 40
             && Math.abs(entiere.ferme.sombres - coupee.ferme.sombres) < 40,
             `morceaux jointifs, tour ${tours} : ${JSON.stringify([entiere.ferme, coupee.ferme])}`);
    verifier(coupee.choix === 1, "une pièce entaillée n'est pas un seul objet");
  }
  const entaille = await essai([{...boite, s: [[0, 30, 0, 40, 0, 20], [0, 30, 40, 70, 0, 8], [0, 30, 70, 100, 0, 20]]}]);
  const entiere = await essai([boite]);
  verifier(entaille.ferme.h !== entiere.ferme.h, "l'entaille ne se voit pas");
  const rond = await essai([{n: "Rond", b: [0, 20, 0, 100, 0, 20], m: "bois", c: "y"}]), carre = await essai([{n: "Rond", b: [0, 20, 0, 100, 0, 20], m: "bois"}]);
  verifier(rond.ferme.peints > 5000 && rond.ferme.h !== carre.ferme.h && rond.ferme.large > 200, `rond : ${JSON.stringify(rond.ferme)}`);
  // vue de trois quarts : tournée de 90°, la planche de 100 sur 30 est celle de 30 sur 100
  const tournee = await essai([{...boite, a: 90}]), croisee = await essai([{...boite, b: [-35, 65, 35, 65, 0, 20]}]);
  verifier(Math.abs(tournee.ferme.peints - croisee.ferme.peints) < 40 && tournee.ferme.h !== entiere.ferme.h, `angle : ${JSON.stringify([tournee.ferme, croisee.ferme])}`);
  const porte = await essai([{...boite, b: [0, 30, 0, 200, 0, 20]}, {n: "Porte", b: [31, 33, 0, 60, 0, 60], m: "bois", k: 0}], [{n: "Porte", course: [0, 140]}]);
  verifier(porte.ouvert.h !== porte.ferme.h, "la porte coulissante ne bouge pas");
  // la porte et le bac derrière elle, touchés par la liste puis le bouton de la fiche
  await essai([{n: "Porte", b: [31, 33, 0, 60, 0, 60], m: "bois", k: 0}, {n: "Bac", b: [0, 30, 5, 55, 5, 40], m: "bois", k: 1}],
              [{n: "Porte", axe: [33, 0], sens: 1}, {n: "Bac", course: 40, apres: 0}]);
  const toucher = nom => page.evaluate(nom => {
    const s = document.querySelector('[data-3d="piece"]'), b = document.querySelector('[data-3d="mobile"]');
    const choisir = n => { s.value = [...s.options].find(o => o.textContent === n).value; s.dispatchEvent(new Event("change", {bubbles: true})); };
    choisir(nom);
    b.click();
    return ["Porte", "Bac"].map(n => { choisir(n); return b.textContent; });
  }, nom);
  // tout est ouvert au départ : refermer la porte rentre le bac, ouvrir le bac ouvre la porte, puis la porte seule
  const etats = [await toucher("Porte"), await toucher("Bac"), await toucher("Porte"), await toucher("Porte")];
  const [ferme, ouvert] = [["Ouvrir Porte", "Ouvrir Bac"], ["Fermer Porte", "Fermer Bac"]];
  verifier(JSON.stringify(etats) === JSON.stringify([ferme, ouvert, ferme, [ouvert[0], ferme[1]]]), `bac derrière la porte : ${JSON.stringify(etats)}`);
  return {ok: echecs.length === 0 && erreurs.length === 0, echecs, erreurs};
}
