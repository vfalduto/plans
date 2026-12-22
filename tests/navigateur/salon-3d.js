/* @site reel : l'onglet 3D du salon suit l'état de la page.
   - 1440 et 390 px : la 3D s'affiche, rien ne déborde, sans erreur de console ;
   - la liste ne montre que les éléments de l'état : table, siège, décoration ; changer une option change l'image et la liste ;
   - le bois change la couleur, sans changer la liste ;
   - table ouverte : la porte du module nord, derrière la table basse rangée, ne s'ouvre pas ; ouverte avant, elle se referme ;
   - la place du projecteur suit l'onglet Projection ; le faisceau ne se touche pas. */
async page => {
  const BASE = new URL(page.url()).origin, DOC = BASE + "/salon/amenagement/", echecs = [], erreurs = [];
  page.on("console", m => { if (m.type() === "error") erreurs.push(m.text()); });
  page.on("pageerror", e => erreurs.push(e.message));
  page.setDefaultTimeout(5000);
  await page.emulateMedia({reducedMotion: "reduce"});
  const verifier = (vrai, quoi) => { if (!vrai) echecs.push(quoi); };
  const attendre = ms => new Promise(f => setTimeout(f, ms));
  const liste = () => page.evaluate(() => [...document.querySelectorAll('[data-3d="piece"] option')].map(o => o.textContent));
  const image = async () => { await attendre(150); return (await page.locator(".v3d canvas").screenshot()).toString("base64"); };
  const option = async (o, code) => {
    await page.click("#c-options");
    await page.click(`#panneau-options section[data-o="${o}"] [data-v="${code}"]`);
    await page.keyboard.press("Escape");
    await attendre(150);
  };
  const regler = (sel, valeur) => page.evaluate(([sel, valeur]) => {
    const e = document.querySelector(sel);
    if (e.type === "checkbox") e.checked = valeur;
    else e.value = [...e.options].find(o => o.value === valeur || o.textContent === valeur).value;
    e.dispatchEvent(new Event("change", {bubbles: true}));
  }, [sel, valeur]);
  const bouton = () => page.evaluate(() => { const b = document.querySelector('[data-3d="mobile"]'); return {texte: b.textContent, bloque: b.disabled, cache: b.hidden}; });

  for (const [largeur, hauteur] of [[1440, 900], [390, 844]]) {
    await page.setViewportSize({width: largeur, height: hauteur});
    await page.goto("about:blank");
    await page.goto(DOC);
    await page.evaluate(() => localStorage.clear());
    await page.goto("about:blank");
    await page.goto(DOC + "#3d");
    await page.waitForSelector(".v3d canvas");
    const large = await page.evaluate(() => document.documentElement.scrollWidth);
    verifier(large <= largeur, `${largeur} px : la page déborde (${large})`);
    if (largeur === 390) await page.click('section[data-vue="3d"] .fiche-tete, section[data-vue="3d"] .fiche-nom').catch(() => {});
    let noms = await liste();
    const a = (...n) => n.every(x => noms.includes(x)), sans = (...n) => n.every(x => !noms.includes(x));
    verifier(a("Table fermée", "Chaise 4", "Siège DYVLINGE", "Projecteur, plafond", "Enfilade, M1 porte 1", "Étagères, tablette T1")
      && sans("Table ouverte", "Chaise 5", "Chilienne", "Rideau", "Projecteur, tablette 122"), `${largeur} px, origine : ${noms}`);
    verifier(new Set(noms).size === noms.length, `${largeur} px : un élément est deux fois dans la liste`);

    // la porte s'ouvre, puis se referme et se bloque avec la table ouverte
    await regler('[data-3d="piece"]', "Enfilade, M1 porte 1");
    await page.evaluate(() => document.querySelector('[data-3d="mobile"]').click());
    verifier((await bouton()).texte === "Fermer Enfilade, M1 porte 1", `${largeur} px : ${JSON.stringify(await bouton())}`);
    const avant = await image();
    await option("table", "ouverte");
    const b = await bouton();
    verifier(b.texte === "Ouvrir Enfilade, M1 porte 1" && b.bloque && !b.cache, `${largeur} px, table ouverte : ${JSON.stringify(b)}`);
    verifier(await image() !== avant, `${largeur} px : la table ouverte ne change pas l'image`);
    noms = await liste();
    verifier(a("Table ouverte", "Chaise 12", "Table basse, rangée debout") && sans("Table fermée", "Table basse"), `${largeur} px, ouverte : ${noms}`);

    await option("siege", "chilienne");
    await option("deco", "affichee");
    noms = await liste();
    verifier(a("Chilienne pliée", "Rideau", "Lampadaire", "Tapis") && sans("Siège DYVLINGE", "Chilienne"), `${largeur} px, siège et déco : ${noms}`);
    const chene = await image(), n = noms.length;
    await option("bois", "noyer");
    verifier(await image() !== chene && (await liste()).length === n, `${largeur} px : le bois ne change pas l'image`);

    // l'onglet Projection, puis retour
    await page.evaluate(() => { location.hash = "#projection?k=t157"; });
    await attendre(250);
    await page.evaluate(() => { location.hash = "#3d"; });
    await attendre(250);
    verifier(await page.evaluate(() => document.querySelector("[data-etat]").value) === "t157", `${largeur} px : la 3D ne suit pas la place du projecteur`);
    noms = await liste();
    verifier(a("Projecteur, tablette 157", "Faisceau") && sans("Projecteur, plafond"), `${largeur} px, projecteur : ${noms}`);
    const sansFaisceau = await image();
    await regler('[data-couche="faisceau"]', true);
    verifier(await image() !== sansFaisceau, `${largeur} px : le faisceau ne se voit pas`);
  }
  await page.evaluate(() => localStorage.clear());
  return {ok: echecs.length === 0 && erreurs.length === 0, echecs, erreurs};
}
