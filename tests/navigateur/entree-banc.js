/* @site reel : la page du banc de l'entrée sur le vrai site/ (tests/navigateur/lancer.sh le sert).
   - Les huit vues et chaque dessin de Plans, à 1440 et 390 px : sans erreur de console, rien ne déborde, aucun texte hors du dessin.
   - Achats : le total ; 3D : la scène dessine ; lien vers le plan de l'entrée. */
async page => {
  const DOC = new URL(page.url()).origin + "/entree/banc-entree/";
  const VUES = ["plans", "iso", "3d", "decoupe", "montage", "achats", "controles", "explication"];
  const echecs = [], erreurs = [];
  const verifier = (vrai, message) => { if (!vrai) echecs.push(message); };
  page.on("console", m => { if (m.type() === "error") erreurs.push("console : " + m.text()); });
  page.on("pageerror", e => erreurs.push("page : " + e.message));
  page.on("response", r => { if (r.status() >= 400) erreurs.push(r.status() + " : " + r.url()); });
  await page.context().route(/^https:\/\/fonts\.(googleapis|gstatic)\.com\//, r => r.fulfill({status: 200, contentType: "text/css", body: ""}));
  for (const [l, h] of [[1440, 900], [390, 844]]) {
    await page.setViewportSize({width: l, height: h});
    for (const v of [...VUES, "plans?k=joue", "plans?k=dessous"]) {
      await page.goto("about:blank");
      await page.goto(DOC + "#" + v);
      const vue = v.split("?")[0];
      await page.waitForFunction(x => document.documentElement.dataset.vue === x, vue, {timeout: 3000}).catch(() => echecs.push(l + " " + v + " : vue pas ouverte"));
      if (vue === "3d") await page.waitForSelector('.v3d canvas', {timeout: 8000}).catch(() => echecs.push(l + " 3d : pas de scène"));
      const r = await page.evaluate(() => {
        const vu = e => e.checkVisibility({visibilityProperty: true}), dehors = [];
        for (const s of document.querySelectorAll("#contenu > section.vue svg.enf")) if (vu(s)) {
          const b = s.getBoundingClientRect();
          for (const t of s.querySelectorAll("text")) { const q = t.getBoundingClientRect(); if (q.left < b.left - 1 || q.right > b.right + 1 || q.top < b.top - 1 || q.bottom > b.bottom + 1) dehors.push(t.textContent); }
        }
        return {large: document.documentElement.scrollWidth, dehors};
      });
      verifier(r.large <= l, l + " " + v + " : page de " + r.large + " px");
      verifier(!r.dehors.length, l + " " + v + " : textes hors du dessin " + r.dehors.join(", "));
    }
  }
  await page.goto(DOC + "#achats");
  verifier((await page.textContent('section.vue[data-vue="achats"]')).includes("159,19"), "achats : total");
  verifier(await page.locator('section.vue[data-vue="explication"] a[href="../amenagement/"]').count() === 1, "lien vers le plan de l'entrée");
  return {ok: echecs.length === 0 && erreurs.length === 0, echecs, erreurs};
}
