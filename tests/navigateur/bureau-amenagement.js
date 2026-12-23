/* @site reel : la chambre-bureau sur le vrai site/, construit par python3 site.py (tests/navigateur/lancer.sh le sert).
   - Plan, quatre élévations, Explication, Contrôles, à 1440 et 390 px : sans erreur de console, rien ne déborde, dessins lisibles.
   - 3D : chaque ouverture s'ouvre et se referme, toucher un élément donne ses mesures.
   - Plan : toucher chaque meuble ouvre sa fiche, qui dit ce qui manque.
   - Pages Rangements, Premières propositions, Relevé des mesures : sans erreur, sans débordement. */
async page => {
  const BASE = new URL(page.url()).origin;
  const DOC = `${BASE}/bureau/amenagement/`;
  const ELEVATIONS = ["nord", "est", "sud", "ouest"];
  const LARGEURS = [[1440, 900], [390, 844]];
  const echecs = [], erreurs = [];
  const verifier = (vrai, message) => { if (!vrai) echecs.push(message); };
  const egal = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  const preparer = async p => {
    p.on("console", m => { if (m.type() === "error") erreurs.push(`console : ${m.text()}`); });
    p.on("pageerror", e => erreurs.push(`page : ${e.message}`));
    p.on("response", r => { if (r.status() >= 400) erreurs.push(`${r.status()} : ${r.url()}`); });
    p.on("requestfailed", r => {   // une requête interrompue par le changement de page n'est pas une erreur du site
      const raison = (r.failure() || {}).errorText || "";
      if (!raison.includes("ERR_ABORTED")) erreurs.push(`échec : ${r.url()} (${raison})`);
    });
    p.setDefaultTimeout(3000);
    await p.emulateMedia({reducedMotion: "reduce"});
  };
  // polices de Google : feuille vide, le test ne dépend pas du réseau
  const sansPolices = ctx => ctx.route(/^https:\/\/fonts\.(googleapis|gstatic)\.com\//,
                                       r => r.fulfill({status: 200, contentType: "text/css", body: ""}));
  const ouvrir = async (p, adresse) => { await p.goto("about:blank"); await p.goto(adresse); };
  const attendre = async (p, condition, arg, message) => {
    try { await p.waitForFunction(condition, arg, {timeout: 3000}); return true; } catch (e) { echecs.push(message); return false; }
  };

  // Ce qui dépasse : la page en largeur ; la barre, les onglets, la scène, la fiche hors de l'écran ; un contenu plus
  // large que sa boîte (barre, fiche, article de lecture). Les tableaux sont dans .defile, qui défile exprès.
  const debordements = p => p.evaluate(() => {
    const l = innerWidth, res = [];
    const vu = e => e && e.checkVisibility({visibilityProperty: true, opacityProperty: true});
    if (document.documentElement.scrollWidth > l) res.push(`page : ${document.documentElement.scrollWidth} px pour ${l}`);
    const section = [...document.querySelectorAll("#contenu > section.vue")].find(s => vu(s));
    const boites = [["barre", document.querySelector("#barre")], ["onglets", document.querySelector("nav.vues")]];
    if (section) for (const sel of [".scene", ".fiche", ".lecture"]) boites.push([sel, section.querySelector(sel)]);
    for (const [nom, e] of boites) {
      if (!vu(e)) continue;
      const r = e.getBoundingClientRect();
      if (r.left < -1 || r.right > l + 1) res.push(`${nom} : de ${Math.round(r.left)} à ${Math.round(r.right)} px pour ${l}`);
      if (nom !== ".scene" && e.scrollWidth > e.clientWidth + 1) res.push(`${nom} : contenu de ${e.scrollWidth} px dans ${e.clientWidth}`);
    }
    return res;
  });

  // Dessins de la scène visible : formes noires (l'encre du site est #1D2A33, un noir pur vient d'un style oublié),
  // et textes dont la boîte, ramenée dans le repère du SVG (rotations comprises), sort de son viewBox.
  const illisibles = (p, vue) => p.evaluate(v => {
    const res = [], noir = "rgb(0, 0, 0)";
    const section = document.querySelector(`section[data-vue="${v}"]`);
    const formes = [...section.querySelectorAll(".scene svg :is(rect, path, circle, line, text)")].filter(x => x.checkVisibility());
    // un fill ne peint rien sur une ligne ni sur un chemin de deux points (le tiret des cotes, path.tkm, « M2 8 L8 2 »)
    const sansSurface = x => x.tagName === "line" ||
      (x.tagName === "path" && (x.getAttribute("d").match(/-?\d*\.?\d+/g) || []).length <= 4);
    for (const x of formes) {
      const s = getComputedStyle(x);
      if ((s.fill === noir && !sansSurface(x)) || s.stroke === noir) res.push(`${x.tagName} ${x.getAttribute("class") || ""} : fill ${s.fill}, stroke ${s.stroke}`);
    }
    for (const t of formes.filter(x => x.tagName === "text")) {
      const svg = t.ownerSVGElement, vb = svg.viewBox.baseVal, b = t.getBBox();
      if (!vb || !vb.width) continue;
      const m = svg.getScreenCTM().inverse().multiply(t.getScreenCTM());
      const coins = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]]
        .map(([x, y]) => new DOMPoint(x, y).matrixTransform(m));
      const xs = coins.map(c => c.x), ys = coins.map(c => c.y);
      if (Math.min(...xs) < vb.x - 0.5 || Math.max(...xs) > vb.x + vb.width + 0.5 ||
          Math.min(...ys) < vb.y - 0.5 || Math.max(...ys) > vb.y + vb.height + 0.5)
        res.push(`« ${t.textContent} » hors du viewBox ${vb.x} ${vb.y} ${vb.width} ${vb.height}`);
    }
    return {n: formes.length, res};
  }, vue);

  // chaque partie est vérifiée même si une autre a levé une exception
  const partie = async (nom, f) => {
    try { await f(); } catch (e) { echecs.push(`${nom} : exception : ${e.message.split("\n")[0]}`); }
  };

  await sansPolices(page.context());
  await preparer(page);
  await ouvrir(page, DOC);
  await page.evaluate(() => localStorage.clear());

  await partie("vues", async () => {
    for (const [largeur, hauteur] of LARGEURS) {
      await page.setViewportSize({width: largeur, height: hauteur});
      for (const [vue, k] of [["plan", ""], ...ELEVATIONS.map(k => ["coupes", k]), ["explication", ""], ["controles", ""]]) {
        const t = `${largeur} px, ${vue} ${k}`;
        await ouvrir(page, `${DOC}#${vue}${k ? "?k=" + k : ""}`);
        await attendre(page, ([v, k]) => {
          const s = document.querySelector(`section[data-vue="${v}"]`);
          const e = s && (k ? s.querySelector(`.scene > .element[data-k="${k}"]`) : s);
          return e && e.checkVisibility();
        }, [vue, k], `${t} : ne s'affiche pas`);
        const d = await debordements(page);
        verifier(d.length === 0, `${t} : déborde (${d.join(" ; ")})`);
        if (!["explication", "controles"].includes(vue)) {
          const i = await illisibles(page, vue);
          verifier(i.n > 0 && i.res.length === 0, `${t} : dessin illisible (${i.res.slice(0, 8).join(" ; ")})`);
        }
      }
      for (const annexe of ["rangements.html", "variantes.html", "mesures.html"]) {
        await ouvrir(page, DOC + annexe);
        const l = await page.evaluate(() => document.documentElement.scrollWidth);
        verifier(l <= largeur, `${largeur} px, ${annexe} : ${l} px de large`);
      }
    }
  });

  await partie("3D", async () => {
    const S = n => `section[data-vue="3d"] [data-3d="${n}"]`, lire = n => page.evaluate(s => document.querySelector(s).textContent, S(n));
    for (const [largeur, hauteur] of LARGEURS) {
      const t = `${largeur} px, 3D`;
      await page.setViewportSize({width: largeur, height: hauteur});
      await ouvrir(page, DOC + "#3d");
      if (!await attendre(page, () => { const b = document.querySelector(".v3d-barre"); return b && !b.hidden; }, null, `${t} : pas de scène`)) continue;
      const d = await debordements(page);
      verifier(d.length === 0, `${t} : déborde (${d.join(" ; ")})`);
      // chaque ouverture s'ouvre et se referme
      const noms = await page.evaluate(s => JSON.parse(document.querySelector(".v3d script").textContent).modele.mobiles.map(m => m.n));
      verifier(noms.length === 6, `${t} : ${noms.length} ouvertures`);
      const simples = await page.evaluate(() => document.querySelector(".v3d").dataset.volumes || "");
      verifier(!simples, `${t} : en volume simple : ${simples}`);
      for (const nom of noms) {
        await page.evaluate(([s, nom]) => {
          const l = document.querySelector(s);
          l.value = [...l.options].find(o => o.textContent === nom).value;
          l.dispatchEvent(new Event("change"));
        }, [S("piece"), nom]);
        verifier((await lire("info")).includes(nom), `${t} : ${nom}, pas de mesures`);
        for (const mot of ["Fermer", "Ouvrir"]) {
          await page.evaluate(s => document.querySelector(s).click(), S("mobile"));
          verifier(await lire("mobile") === `${mot} ${nom}`, `${t} : ${nom} : ${await lire("mobile")}`);
        }
      }
      // toucher le milieu de la scène donne une mesure
      await page.evaluate(s => { const l = document.querySelector(s); l.value = ""; l.dispatchEvent(new Event("change")); }, S("piece"));
      const r = await page.evaluate(() => { const b = document.querySelector('section[data-vue="3d"] canvas').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; });
      await page.mouse.click(...r);
      const mes = await page.evaluate(() => { const m = document.querySelector('section[data-vue="3d"] .bandeau .mes'); return m && !m.hidden ? m.textContent : ""; });
      verifier(/\d/.test(mes), `${t} : toucher ne donne pas de mesure (« ${mes} »)`);
      for (const c of ["plafond", "chaise", "porte"]) await page.evaluate(c => document.querySelector(`[data-couche="${c}"]`).click(), c);
    }
  });

  await partie("fiches", async () => {
    await page.setViewportSize({width: 1440, height: 900});
    for (const [k, titre] of [["bureau", "Bureau"], ["armoire", "Armoire"], ["lit", "Lit coffre"], ["tete", "Tête de lit-tablette"]]) {
      await ouvrir(page, `${DOC}#plan?k=${k}`);
      await attendre(page, t => {
        const f = document.querySelector('section[data-vue="plan"] .fiche');
        return f.innerText.includes(t) && f.innerText.includes("Ce qui manque");
      }, titre, `fiche de ${k} : absente`);
    }
  });
  return {ok: echecs.length === 0 && erreurs.length === 0, echecs, erreurs};
}
