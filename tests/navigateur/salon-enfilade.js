/* @site reel : l'Enfilade du salon sur le vrai site/, construit par python3 site.py (tests/navigateur/lancer.sh le sert).
   - Vues : les huit vues, les quatre repères de Plans (élévation, profil, dessus, éclaté) et les deux d'Iso (iso,
     ouverte), à 1440, 1100 et 390 px : sans erreur de console ni réponse en erreur, images chargées, rien ne déborde.
   - Entrée sans fragment : Plans, élévation ; le choix de composition commence par C, avec Comparer.
   - Compositions : chacune des sept, dans chaque onglet et chaque repère, à 1440 et 390 px ; le choix garde l'onglet.
   - Mesurer : les deux bouts de la plus longue cote de l'élévation donnent « Mesuré : 240 cm » ; pas de Mesurer
     dans Iso ; l'ancienne adresse #plans?k=iso ouvre l'onglet Iso (#iso?k=iso).
   - Fiche de Plans : les liens Découpe et Montage ; fiche d'Iso : le lien Plans.
   - Dessins : aucun aplat noir, aucun texte hors du viewBox.
   - Achats (total) et Explication (deux schémas, deux rendus).
   - Anciennes adresses (#iso → #iso?k=iso), historique (la version de la page en tête), et la page sans JavaScript (sans l'onglet 3D, masqué).
   - 3D : three.js chargé à l'ouverture de l'onglet seulement, la scène dessine, le meuble ouvert tient en entier dans le cadre. */
async page => {
  const BASE = new URL(page.url()).origin;
  const DOC = `${BASE}/salon/enfilade/`;
  const VUES = ["plans", "iso", "3d", "decoupe", "montage", "achats", "controles", "explication"];
  const REPERES = {plans: ["elevation", "profil", "dessus", "eclate"], iso: ["iso", "ouverte"]};   // repères par vue
  const LARGEURS = [[1440, 900], [1100, 800], [390, 844]];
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
  const partie = async (nom, f) => {
    try { await f(); } catch (e) { echecs.push(`${nom} : exception : ${e.message.split("\n")[0]}`); }
  };

  // Ce qui dépasse : la page en largeur ; la barre, les onglets, la scène, la fiche et le panneau hors de l'écran ;
  // un contenu plus large que sa boîte (barre, fiche, article de lecture), donc coupé ou à faire défiler en largeur.
  const debordements = p => p.evaluate(() => {
    const l = innerWidth, res = [];
    const vu = e => e && e.checkVisibility({visibilityProperty: true, opacityProperty: true});
    if (document.documentElement.scrollWidth > l) res.push(`page : ${document.documentElement.scrollWidth} px pour ${l}`);
    const section = [...document.querySelectorAll("#contenu > section.vue")].find(s => vu(s));
    const boites = [["barre", document.querySelector("#barre")], ["onglets", document.querySelector("nav.vues")],
                    ["panneau", document.querySelector("#panneau-options")]];
    if (section) for (const sel of [".scene", ".fiche", ".lecture"]) boites.push([sel, section.querySelector(sel)]);
    for (const [nom, e] of boites) {
      if (!vu(e)) continue;
      const r = e.getBoundingClientRect();
      if (r.left < -1 || r.right > l + 1) res.push(`${nom} : de ${Math.round(r.left)} à ${Math.round(r.right)} px pour ${l}`);
      if (nom !== ".scene" && e.scrollWidth > e.clientWidth + 1) res.push(`${nom} : contenu de ${e.scrollWidth} px dans ${e.clientWidth}`);
    }
    return res;
  });
  // images visibles de la vue : chargées (complete et une largeur naturelle)
  const imagesChargees = (p, vue, t) => attendre(p, v => [...document.querySelectorAll(`section[data-vue="${v}"] img`)]
    .filter(i => i.checkVisibility()).every(i => i.complete && i.naturalWidth > 0), vue, `${t} : image non chargée`);
  // le repère k de la vue (plans ou iso) est affiché
  const repereAffiche = (p, vue, k, t) => attendre(p, ([v, k]) => {
    const e = document.querySelector(`section[data-vue="${v}"] .scene > .element[data-k="${k}"]`);
    return e && e.checkVisibility();
  }, [vue, k], `${t} : le repère ne s'affiche pas`);
  const vueAffichee = (p, vue, t) => attendre(p, v => {
    const s = document.querySelector(`section[data-vue="${v}"]`);
    return s && s.checkVisibility();
  }, vue, `${t} : la vue ne s'affiche pas`);

  await sansPolices(page.context());
  await preparer(page);

  // ------------------------------------------------------------------ 1. toutes les vues, tous les repères, toutes les largeurs
  await partie("vues", async () => {
    for (const [largeur, hauteur] of LARGEURS) {
      await page.setViewportSize({width: largeur, height: hauteur});
      for (const vue of VUES) {
        const ks = REPERES[vue] || [""];
        for (const k of ks) {
          const t = `${largeur} px, ${vue}${k ? " " + k : ""}`;
          await ouvrir(page, `${DOC}#${vue}${k ? "?k=" + k : ""}`);
          await vueAffichee(page, vue, t);
          if (k) await repereAffiche(page, vue, k, t);
          const e = await page.evaluate(() => ({
            vues: [...document.querySelectorAll("#contenu > section.vue")].filter(s => s.checkVisibility()).map(s => s.dataset.vue),
            hash: location.hash}));
          verifier(egal(e.vues, [vue]), `${t} : vues visibles ${JSON.stringify(e)}`);
          await imagesChargees(page, vue, t);
          const d = await debordements(page);
          verifier(d.length === 0, `${t} : déborde (${d.join(" ; ")})`);
        }
      }
    }
  });

  // ------------------------------------------------------------------ 2. sans fragment : Plans, élévation
  await partie("sans fragment", async () => {
    await page.setViewportSize({width: 1440, height: 900});
    await ouvrir(page, DOC);
    await repereAffiche(page, "plans", "elevation", "sans fragment");
    const e = await page.evaluate(() => ({
      vues: [...document.querySelectorAll("#contenu > section.vue")].filter(s => s.checkVisibility()).map(s => s.dataset.vue),
      elements: [...document.querySelectorAll('section[data-vue="plans"] .scene > .element')].filter(x => x.checkVisibility()).map(x => x.dataset.k),
      comp: !!document.querySelector("#c-comp"), variante: !!document.querySelector("#c-variante")}));
    verifier(egal(e.vues, ["plans"]) && egal(e.elements, ["elevation"]), `sans fragment : ${JSON.stringify(e)}`);
    verifier(e.comp && e.variante, `sans fragment : #c-comp ou #c-variante absent ${JSON.stringify(e)}`);
  });

  // ------------------------------------------------------------------ 2 bis. les sept compositions, partout
  const compositions = await page.evaluate(() => [...document.querySelectorAll("#c-variante option")].map(o => o.value));
  verifier(compositions.length === 7 && compositions[0] === "c", `compositions : ${JSON.stringify(compositions)}`);
  const adresse = v => v === "c" ? DOC : `${DOC}${v}.html`;
  await partie("compositions", async () => {
    for (const [largeur, hauteur] of [LARGEURS[0], LARGEURS[2]]) {
      await page.setViewportSize({width: largeur, height: hauteur});
      for (const v of compositions.slice(1)) for (const vue of VUES) for (const k of REPERES[vue] || [""]) {
        const t = `${v}, ${largeur} px, ${vue}${k ? " " + k : ""}`;
        await ouvrir(page, `${adresse(v)}#${vue}${k ? "?k=" + k : ""}`);
        await vueAffichee(page, vue, t);
        if (k) await repereAffiche(page, vue, k, t);
        if (vue === "3d") await attendre(page, () => document.querySelector('section[data-vue="3d"] canvas'), null, `${t} : pas de scène`);
        const d = await debordements(page);
        verifier(d.length === 0, `${t} : déborde (${d.join(" ; ")})`);
      }
    }
    await page.setViewportSize({width: 1440, height: 900});
    for (const vue of ["achats", "3d", "plans"]) {
      await ouvrir(page, `${DOC}#${vue}`);
      await vueAffichee(page, vue, "choix");
      await page.selectOption("#c-variante", "e");
      await attendre(page, () => location.pathname.endsWith("/e.html"), null, `choix, ${vue} : ne mène pas à E`);
      await vueAffichee(page, vue, `choix, ${vue} : l'onglet n'est pas gardé`);
    }
  });

  // ------------------------------------------------------------------ 3. Mesurer
  await partie("Mesurer", async () => {
    await page.setViewportSize({width: 1440, height: 900});
    await ouvrir(page, DOC + "#plans?k=elevation");
    await repereAffiche(page, "plans", "elevation", "Mesurer");
    await page.click('section[data-vue="plans"] .b-mesure');
    const bouts = await page.evaluate(() => {
      const svg = document.querySelector('section[data-vue="plans"] .scene > .element[data-k="elevation"] > svg');
      const lignes = [...svg.querySelectorAll("line.dim")];
      const long = lignes.reduce((a, b) => Math.hypot(b.x2.baseVal.value - b.x1.baseVal.value, b.y2.baseVal.value - b.y1.baseVal.value)
        > Math.hypot(a.x2.baseVal.value - a.x1.baseVal.value, a.y2.baseVal.value - a.y1.baseVal.value) ? b : a);
      const m = long.getScreenCTM();
      const pt = (x, y) => { const p = svg.createSVGPoint(); p.x = x; p.y = y; const q = p.matrixTransform(m); return [q.x, q.y]; };
      return {a: pt(long.x1.baseVal.value, long.y1.baseVal.value), b: pt(long.x2.baseVal.value, long.y2.baseVal.value),
              l: innerWidth, h: innerHeight};
    });
    for (const [x, y] of [bouts.a, bouts.b]) await page.mouse.click(x, y);
    const texte = await page.evaluate(() => {
      const m = document.querySelector('section[data-vue="plans"] .bandeau .mes');
      return m && !m.hidden ? m.textContent.trim() : "";
    });
    verifier(texte === "Mesuré : 240 cm", `Mesurer : bandeau « ${texte} » (bouts ${JSON.stringify(bouts)})`);
    for (const k of REPERES.iso) {
      await ouvrir(page, `${DOC}#iso?k=${k}`);
      await repereAffiche(page, "iso", k, `Mesurer, ${k}`);
      const m = await page.evaluate(() => ({
        dansIso: document.querySelectorAll('section[data-vue="iso"] .b-mesure').length,
        visibles: [...document.querySelectorAll(".b-mesure")].filter(b => b.checkVisibility()).length}));
      verifier(m.dansIso === 0 && m.visibles === 0, `Mesurer : présent sur ${k} (Iso) ${JSON.stringify(m)}`);
    }
    // ancienne adresse : l'iso était un repère de Plans
    await ouvrir(page, DOC + "#plans?k=iso");
    await repereAffiche(page, "iso", "iso", "#plans?k=iso");
    await attendre(page, () => location.hash === "#iso?k=iso", null, "#plans?k=iso : l'adresse ne devient pas #iso?k=iso");
    const o = await page.evaluate(() => ({
      vues: [...document.querySelectorAll("#contenu > section.vue")].filter(s => s.checkVisibility()).map(s => s.dataset.vue),
      courant: [...document.querySelectorAll("nav.vues a[aria-current='page']")].map(a => a.dataset.vue)}));
    verifier(egal(o, {vues: ["iso"], courant: ["iso"]}), `#plans?k=iso : ${JSON.stringify(o)}`);
  });

  // ------------------------------------------------------------------ 4. fiche de Plans : liens Découpe et Montage
  await partie("fiche", async () => {
    await page.setViewportSize({width: 1440, height: 900});
    for (const [nom, hash] of [["Découpe", "#decoupe"], ["Montage", "#montage"]]) {
      await ouvrir(page, DOC + "#plans?k=elevation");
      await repereAffiche(page, "plans", "elevation", `fiche ${nom}`);
      const lien = page.locator(`section[data-vue="plans"] .fiche a:has-text("${nom}")`).first();
      await lien.click();
      await attendre(page, h => location.hash === h, hash, `fiche : le lien « ${nom} » ne mène pas à ${hash}`);
    }
    await ouvrir(page, DOC + "#iso?k=iso");
    await repereAffiche(page, "iso", "iso", "fiche d'Iso");
    await page.locator('section[data-vue="iso"] .fiche a:has-text("Plans")').first().click();
    await attendre(page, () => location.hash === "#plans", null, "fiche d'Iso : le lien « Plans » ne mène pas à #plans");
  });

  // ------------------------------------------------------------------ 5. dessins : pas de noir, texte dans le viewBox
  // Tous les dessins de la page : svg.enf (plans, découpe, schémas) et le svg de tête de chaque élément de scène
  // (iso et ouverte, à fills en ligne). site.js agrandit le viewBox des dessins de scène : le texte se compare au
  // viewBox d'origine, lu dans le HTML servi (même rang parmi les dessins de la même section).
  await partie("dessins", async () => {
    await page.setViewportSize({width: 1440, height: 900});
    await ouvrir(page, DOC);
    const html = await page.evaluate(async u => (await fetch(u)).text(), DOC);
    const etats = [...REPERES.plans.map(k => ["plans", k]), ...REPERES.iso.map(k => ["iso", k]),
                   ...VUES.slice(2).map(v => [v, ""])];
    for (const [vue, k] of etats) {
      const t = `dessins, ${vue}${k ? " " + k : ""}`;
      await ouvrir(page, `${DOC}#${vue}${k ? "?k=" + k : ""}`);
      await vueAffichee(page, vue, t);
      if (k) await repereAffiche(page, vue, k, t);
      const r = await page.evaluate(([v, source]) => {
        const SEL = "svg.enf, .scene > .element > svg";
        const section = document.querySelector(`section[data-vue="${v}"]`);
        const d0 = new DOMParser().parseFromString(source, "text/html").querySelector(`section[data-vue="${v}"]`);
        const tous = [...section.querySelectorAll(SEL)], origine = [...d0.querySelectorAll(SEL)];
        const noirs = [], dehors = [], svgs = tous.filter(s => s.checkVisibility());
        for (const svg of svgs) {
          const o = origine[tous.indexOf(svg)].getAttribute("viewBox").trim().split(/[\s,]+/).map(Number);
          const [x0, y0, w, h] = o;
          for (const e of svg.querySelectorAll("path,rect,circle,ellipse,polygon,polyline,text,tspan")) {
            if (e.closest("defs,clipPath,marker,mask,symbol")) continue;
            if (getComputedStyle(e).fill === "rgb(0, 0, 0)") noirs.push(`${e.tagName}${e.getAttribute("class") ? "." + e.getAttribute("class") : ""}`);
          }
          const versSvg = svg.getScreenCTM().inverse();
          for (const tx of svg.querySelectorAll("text")) {
            if (!tx.checkVisibility() || !tx.textContent.trim() || tx.closest(".trace-mesure")) continue;
            const b = tx.getBBox(), m = versSvg.multiply(tx.getScreenCTM());
            const pts = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]].map(([x, y]) => {
              const p = svg.createSVGPoint(); p.x = x; p.y = y; return p.matrixTransform(m);
            });
            const g = 0.5;
            if (Math.min(...pts.map(p => p.x)) < x0 - g || Math.max(...pts.map(p => p.x)) > x0 + w + g
                || Math.min(...pts.map(p => p.y)) < y0 - g || Math.max(...pts.map(p => p.y)) > y0 + h + g)
              dehors.push(tx.textContent.trim().slice(0, 30));
          }
        }
        return {n: svgs.length, noirs, dehors};
      }, [vue, html]);
      verifier(r.n > 0 || ["3d", "montage", "achats", "controles"].includes(vue), `${t} : aucun dessin visible`);
      verifier(r.noirs.length === 0, `${t} : aplat noir ${JSON.stringify(r.noirs.slice(0, 8))}`);
      verifier(r.dehors.length === 0, `${t} : texte hors du viewBox ${JSON.stringify(r.dehors.slice(0, 8))}`);
    }
  });

  // ------------------------------------------------------------------ 6. Achats, Explication
  await partie("achats et explication", async () => {
    await page.setViewportSize({width: 1440, height: 900});
    await ouvrir(page, DOC + "#achats");
    await vueAffichee(page, "achats", "achats");
    const total = await page.evaluate(() => document.querySelector('section[data-vue="achats"]').textContent.replace(/\s+/g, " "));
    verifier(total.includes("1030,04 €"), "achats : le total « 1030,04 € » est absent");
    await ouvrir(page, DOC + "#explication");
    await vueAffichee(page, "explication", "explication");
    const e = await page.evaluate(() => {
      const s = document.querySelector('section[data-vue="explication"]');
      return {schemas: s.querySelectorAll("figure.schema").length,
              rendus: [...s.querySelectorAll("img")].map(i => i.getAttribute("src"))};
    });
    verifier(e.schemas === 2, `explication : ${e.schemas} figure.schema au lieu de 2`);
    for (const r of ["rendus/c-iso.jpg", "rendus/c-ouverte.jpg"])
      verifier(e.rendus.some(s => s.endsWith(r)), `explication : l'image ${r} manque ${JSON.stringify(e.rendus)}`);
  });

  // ------------------------------------------------------------------ 7. anciennes adresses
  await partie("anciennes adresses", async () => {
    const suivre = async (entree, chemin) => {
      await page.goto("about:blank");
      await page.goto(BASE + entree);
      await attendre(page, c => location.pathname === c && document.readyState === "complete", chemin, `${entree} : n'arrive pas à ${chemin}`);
      return page.evaluate(() => ({chemin: location.pathname, hash: location.hash}));
    };
    const cas = [
      ["/salon-enfilade.html#debit", "/salon/enfilade/", "#decoupe"],
      ["/salon-enfilade.html#meuble", "/salon/enfilade/", "#plans?k=elevation"],
      ["/salon-enfilade.html#iso", "/salon/enfilade/", "#iso?k=iso"],
      ["/salon-enfilade.html#valider", "/salon/enfilade/", "#explication"],
      ["/salon-enfilade.html#changements", "/salon/enfilade/historique.html", ""],
      ["/salon-enfilade.html#inconnue", "/salon/enfilade/", ""],
      ["/salon-enfilade.html", "/salon/enfilade/", ""],
    ];
    for (const [entree, chemin, hash] of cas) {
      const r = await suivre(entree, chemin);
      verifier(r.chemin === chemin && r.hash === hash, `${entree} : ${JSON.stringify(r)} au lieu de ${chemin}${hash}`);
    }
  });

  // ------------------------------------------------------------------ 8. historique
  await partie("historique", async () => {
    await ouvrir(page, DOC + "historique.html");
    const h = await page.evaluate(() => {
      const li = [...document.querySelectorAll("ol.fil li")];
      return {n: li.length, premiere: li.length ? li[0].textContent : ""};
    });
    await ouvrir(page, DOC);
    const version = await page.evaluate(() => (document.querySelector("#barre").textContent.match(/V\d+\.\d+/) || [""])[0]);
    verifier(h.n > 0 && version && h.premiere.includes(version), `historique : ${version} n'est pas en tête : « ${h.premiere.slice(0, 60)} »`);
  });

  // ------------------------------------------------------------------ 9. 3D
  await partie("3D", async () => {
    await page.setViewportSize({width: 1440, height: 900});
    const demandes = [];
    const noter = r => { if (r.url().includes("three")) demandes.push(r.url()); };
    page.on("request", noter);
    await ouvrir(page, DOC + "#plans");
    await vueAffichee(page, "plans", "3D");
    verifier(demandes.length === 0, "3D : three.js chargé avant l'ouverture de l'onglet");
    await page.click('nav.vues a[data-vue="3d"]');
    await attendre(page, () => document.querySelector('section[data-vue="3d"] canvas'), null, "3D : pas de scène");
    verifier(demandes.length > 0 && demandes.every(u => u.startsWith(BASE)), `3D : ${JSON.stringify(demandes)}`);
    page.off("request", noter);
    // le meuble ouvert, dessiné entier : aucun point peint au bord du cadre (lu dans l'image même où il se dessine)
    for (const [largeur, hauteur] of LARGEURS) for (const v of compositions) {
      const t = `3D, ${v}, ${largeur} px`;
      await page.setViewportSize({width: largeur, height: hauteur});
      await ouvrir(page, adresse(v) + "#3d");
      await attendre(page, () => document.querySelector('section[data-vue="3d"] canvas'), null, `${t} : pas de scène`);
      verifier(await page.locator('[data-3d="piece"] option').count() > 10, `${t} : trop peu de pièces`);
      const r = await page.evaluate(() => new Promise(fin => {
        const b = document.querySelector('[data-3d="ouvrir"]');
        b.click();
        requestAnimationFrame(() => {
          const c = document.querySelector('section[data-vue="3d"] canvas'), d = document.createElement("canvas");
          d.width = c.width; d.height = c.height;
          const x = d.getContext("2d", {willReadFrequently: true});
          x.drawImage(c, 0, 0);
          const p = x.getImageData(0, 0, d.width, d.height).data;
          let peints = 0, bord = 0;
          for (let j = 0; j < d.height; j++) for (let i = 0; i < d.width; i++) if (p[4 * (j * d.width + i) + 3]) {
            peints++;
            if (i < 2 || j < 2 || i > d.width - 3 || j > d.height - 3) bord++;
          }
          fin({ouvert: b.getAttribute("aria-pressed"), peints: peints / (d.width * d.height), bord});
        });
      }));
      verifier(r.ouvert === "true" && r.peints > 0.02 && r.bord === 0, `${t} : meuble ouvert mal cadré ${JSON.stringify(r)}`);
    }
  });

  // ------------------------------------------------------------------ 10. sans JavaScript
  await partie("sans JavaScript", async () => {
    const sansJs = await page.context().browser().newContext({javaScriptEnabled: false});
    try {
      await sansPolices(sansJs);
      const p = await sansJs.newPage();
      await preparer(p);
      for (const [largeur, hauteur] of [[1440, 900], [390, 844]]) {
        await p.setViewportSize({width: largeur, height: hauteur});
        await p.goto(DOC);
        const s = await p.evaluate(() => {
          const vues = [...document.querySelectorAll("#contenu > section.vue")].filter(x => x.checkVisibility())
            .map(x => { const r = x.getBoundingClientRect(); return [x.dataset.vue, Math.round(r.top + scrollY), Math.round(r.bottom + scrollY)]; });
          const texte = document.querySelector("#contenu").innerText;
          return {classe: document.documentElement.className, vues,
                  titres: ["Débit et découpe", "Outils et montage", "Achats et prix", "Points à valider"].filter(x => texte.includes(x))};
        });
        const suite = s.vues.every((v, i) => i === 0 || v[1] >= s.vues[i - 1][2] - 1);
        verifier(s.classe.includes("sans-js") && egal(s.vues.map(v => v[0]), VUES.filter(v => v !== "3d")) && suite && s.titres.length === 4,
                 `sans JavaScript, ${largeur} px : ${JSON.stringify(s)}`);
        const d = await debordements(p);
        verifier(!d.some(x => x.startsWith("page")), `sans JavaScript, ${largeur} px : déborde (${d.join(" ; ")})`);
      }
    } finally {
      await sansJs.close();
    }
  });

  return {ok: echecs.length === 0 && erreurs.length === 0, echecs, erreurs};
}
