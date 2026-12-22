/* @site reel : les vraies formes de l'onglet 3D du salon, et le retour aux volumes simples quand elles échouent.
   - normal : aucun élément en volume simple ; les modèles ne sont demandés qu'à l'ouverture de l'onglet 3D ;
   - une forme abîmée : le canapé revient en volume simple, le reste garde ses formes, tout se touche encore ;
   - un modèle introuvable ou illisible : ses éléments reviennent en volume simple, sans erreur de page ;
   - toutes les formes abîmées : la même image que sans aucune forme. */
async page => {
  const BASE = new URL(page.url()).origin, DOC = BASE + "/salon/amenagement/", echecs = [], erreurs = [], demandes = [];
  page.on("pageerror", e => erreurs.push(e.message));
  page.on("request", r => { if (r.url().includes("/modeles/")) demandes.push(r.url()); });
  page.setDefaultTimeout(5000);
  await page.emulateMedia({reducedMotion: "reduce"});
  const verifier = (vrai, quoi) => { if (!vrai) echecs.push(quoi); }, attendre = ms => new Promise(f => setTimeout(f, ms));
  const ouvrir = async (abimer) => {
    await page.goto("about:blank");
    await page.goto(DOC);
    await page.evaluate(() => { localStorage.clear(); localStorage.setItem("plans:salon/amenagement:deco", JSON.stringify("affichee")); });
    await page.goto("about:blank");
    demandes.length = 0;
    await page.goto(DOC);
    await attendre(200);
    const tot = demandes.length;
    if (abimer) await page.evaluate(quoi => {
      const s = document.querySelector(".v3d script"), d = JSON.parse(s.textContent), m = d.modele;
      if (quoi === "aucune") m.formes = [];
      if (quoi === "canape") m.dessins[m.formes.find(f => f.n === "Canapé").o] = [{f: "coussin", b: [0, 1, null, 2, 0, 1], r: "x"}];
      if (quoi === "toutes") for (const k in m.dessins) m.dessins[k] = [{f: "inconnue"}];
      s.textContent = JSON.stringify(d);
    }, abimer);
    await page.evaluate(() => { location.hash = "#3d"; });
    await page.waitForSelector(".v3d canvas");
    await attendre(500);
    return {tot, volumes: await page.evaluate(() => document.querySelector(".v3d").dataset.volumes || ""), image: (await page.locator(".v3d canvas").screenshot()).toString("base64")};
  };
  await page.setViewportSize({width: 1440, height: 900});
  const normal = await ouvrir();
  verifier(normal.tot === 0 && demandes.length === 3, "modèles demandés : " + normal.tot + " avant, " + demandes.length + " après");
  verifier(normal.volumes === "", "en volume simple : " + normal.volumes);

  const canape = await ouvrir("canape");
  verifier(canape.volumes === "Canapé", "canapé abîmé : " + canape.volumes);
  verifier(canape.image !== normal.image, "canapé abîmé : l'image ne change pas");
  const fiche = await page.evaluate(() => {
    const s = document.querySelector('[data-3d="piece"]');
    s.value = [...s.options].find(o => o.textContent === "Canapé").value;
    s.dispatchEvent(new Event("change", {bubbles: true}));
    return document.querySelector('[data-3d="info"]').textContent;
  });
  verifier(fiche.includes("198 × 99"), "canapé abîmé, fiche : " + fiche);

  await page.route("**/modeles/potted_plant_04.json", r => r.abort());
  await page.route("**/modeles/wooden_bowl_01.json", r => r.fulfill({contentType: "application/json", body: '{"p":[1],"t":[9],"c":[]}'}));
  const modele = await ouvrir();
  verifier(modele.volumes.split(", ").sort().join() === "Objets de la table basse,Objets des étagères", "modèles perdus : " + modele.volumes);
  await page.unroute("**/modeles/potted_plant_04.json");
  await page.unroute("**/modeles/wooden_bowl_01.json");

  const toutes = await ouvrir("toutes"), aucune = await ouvrir("aucune");
  verifier(toutes.volumes.includes("Table fermée") && toutes.image === aucune.image, "tout abîmé : pas l'image des volumes simples");
  return {ok: !echecs.length && !erreurs.length, echecs, erreurs};
}
