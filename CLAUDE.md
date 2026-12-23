# Plans de l'appartement

Plans, meubles et rendus de l'appartement, écrits en Python sans dépendance, publiés en pages HTML.
Le dépôt est **public** : rien de personnel dans un fichier suivi (nom, adresse, courriel, numéro). Réponses et textes en
français simple, accents compris. Toutes les cotes sont en centimètres.

## Où est quoi

- `pieces/<piece>/piece.py` : murs, ouvertures, caméras. `pieces/<piece>/<document>/` : un document (modèle, dessins, vues,
  `document.py` avec sa version et ses changements). `site.py` : la liste des documents.
- `meubles/<meuble>.py` : un meuble décrit une seule fois (cotes, planches, prix) ; plans, 3D, débit, achats et contrôles en
  découlent. Guide : `docs/meubles.md`. Faits : salon, salle de bain, entrée, chambre ;
  certains n'ont pas encore de plan de fabrication, leur fiche le dit (`MANQUE`).
- `commun/` : le socle de toutes les pages. Un changement ici touche toutes les pièces : le signaler au coordinateur.
- `site/` : seuls les archives, rendus, images et pages figées sont dans git. Les pages construites n'y sont pas ;
  GitHub Actions les construit à la publication. Ne jamais les ajouter de force.
- `3d/modeles` et `3d/textures` : hors git, liés depuis le checkout principal.

## Quoi lire quand

| Page | Lire quand… |
|---|---|
| `docs/connaissances/decisions.md` | on propose ou on change quelque chose dans une pièce : refus et choix du propriétaire |
| `docs/connaissances/amenagement-deco.md` | on propose une disposition, un meuble ou de la déco |
| `docs/connaissances/technique.md` | on cherche un prix ou un modèle 3D, ou on touche aux rendus Blender |
| `docs/meubles.md` | on décrit ou on change un meuble |
| `docs/3d.md` | on touche à l'onglet 3D |
| `suivi.py` | on veut savoir où en est une pièce et ce qui reste à choisir |

Un refus ou un choix durable du propriétaire s'ajoute à `decisions.md`, en une ligne, sur la branche du chantier. Ni journal de
version (il est dans `CHANGEMENTS`), ni cote (elle est dans le modèle), ni rien de personnel. La mémoire automatique de Claude est
désactivée (`.claude/settings.json`) : ce qui doit durer s'écrit ici.

## Commandes

`just --list` d'abord, avant d'inventer un mécanisme. Les plus utiles : `just site`, `just apercu`, `just tests`,
`just rendu-apercu <piece>/<document> [caméra]`, `just rendu <piece>/<document>`.
`just sync` met en ligne : seulement depuis `main`, seulement quand le propriétaire demande de publier.

## Règles de travail

- **Un chantier, une pièce.** Travailler dans son worktree, committer sur sa branche ; ne pas toucher aux autres.
- **Une demande, une version** : incrémenter la version du document et ajouter sa ligne en tête de `CHANGEMENTS`. Les notes
  de changement vont là, jamais en tête de page. Figer une version (`site.py --figer`) seulement sur demande.
- **Une seule source par cote** : lire la valeur dans le modèle, ne pas la recopier dans un texte ou un autre meuble.
- **Rendus Blender** : seulement quand on les demande ; sinon, dire que les images datent d'une version plus ancienne.
  Toujours passer par les recettes `just` : elles font la queue (un seul Blender à la fois).
- **Vidéo de la cuisine** : ne jamais la refaire sans demande expresse.
- **Variantes** : un choix de variante change toutes les vues, coupes et élévations comprises.
- **« Dessine le plan » d'une pièce** : les murs, les ouvertures et les cotes. Pas de meubles, pas de questions d'usage.
- **Proposer un aménagement** : partir des usages et des déplacements, dessiner les trajets et l'ouverture des portes, vérifier
  chaque proposition contre des dégagements sourcés, puis recommander.
- **Déco** : appliquer les proportions d'un designer d'intérieur et les justifier. Pas de tapis sous la table à manger.
- **Cuisine** : la première étagère ouverte est alignée sur le dessous des meubles hauts.
- **Un meuble doit être constructible** : chaque pièce a un appui, chaque vis est accessible à son étape, chaque pièce tient dans
  le panneau acheté. Dérouler le montage avant de montrer. Si une cote est refusée, demander la cote voulue.
- **Achats** : la liste suit chaque changement du meuble. Un prix annoncé dit ce qu'il couvre.
- **Matériaux** : d'abord la faisabilité par recherche web ; le stock en magasin ensuite, sur demande. Magasin de bricolage local, pas
  de vendeur tiers livré.
- **Outils** : avant de déconseiller une fonction native, chercher et citer une source.
- **Navigateur** : sans fenêtre visible. Si un site l'exige, demander avant.
- **Livrables** : pages du dépôt, pas d'artefact en ligne.

## Avant de dire « fini »

`just tests` est vert, les pages changées ont été regardées (captures sans fenêtre), l'écart entre ce qui est vérifié et ce qui ne
l'est pas est dit.
