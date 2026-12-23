# Technique : sources et pièges

À lire avant de chercher un prix ou un modèle 3D, ou de toucher aux rendus Blender. Relevé entre octobre et décembre 2026 : un site
peut avoir changé.

## IKEA sans navigateur

- **Prix et références** : `https://sik.search.blue.cdtapps.com/fr/fr/search-result-page?q=<recherche>&size=40&types=PRODUCT` rend du
  JSON (`itemNo`, `typeName`, `itemMeasureReferenceText`, `salesPrice.numeral`, `pipUrl`).
- **Fiche** : lisible par `curl` avec un User-Agent de navigateur.
- **Modèle 3D** : dans la page de la fiche, `grep -o 'https://web-api.ikea.com/dimma/assets/[^"]*\.glb[^"]*'`. À l'échelle réelle, face
  vers -Y dans Blender. À ranger dans `3d/modeles/ikea/` (hors git), jamais dans le site : aucune licence de redistribution trouvée.

## Magasins de bricolage

Leroy Merlin, Weldom, Castorama, Bricomarché, Mr.Bricolage et ManoMano bloquent `curl`. Passer par la recherche web pour les formats,
les références et souvent les prix. Le stock d'un magasin demande un navigateur visible : le demander avant, et ne pas contourner un
captcha.

## Blender

- Un vitrage bloque le soleil : mettre `visible_shadow = False` sur les vitres.
- Deux faces au même endroit font un liseré noir : toujours les décaler un peu.
- Modèles Poly Haven : ne pas supprimer les objets vides parents, ils portent la position.
- Vue de la pièce : quand on regarde vers l'ouest, le sud est à gauche.
- Le navigateur garde les anciennes images : changer le `?v=` de l'adresse quand un rendu est refait.
