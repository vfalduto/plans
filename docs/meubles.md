# Décrire un meuble

Un meuble = un fichier `meubles/<meuble>.py`. On y écrit ses cotes et ses planches **une seule fois** ; le reste s'en déduit :
face, profil, dessus, iso, 3D de la page, débit, plan de découpe, achats, poids, contrôles, volumes pour Blender.
Modèle complet : `meubles/enfilade.py`. Calculs : `commun/meuble*.py`. Pour travailler : `just apercu`, puis enregistrer ; la
page se recharge seule.

**Repère**, en cm : x du mur vers la pièce, y le long du mur, z depuis le sol. Une planche est une boîte (x, y, z).

## Les quatre cas

| Nature | Ce qu'on écrit | Ce qu'on obtient |
|---|---|---|
| `possédé` | nom, boîtes, position | trois vues, iso, 3D, place dans la pièce |
| `acheté` | la même chose, cotes tirées de la fiche produit avec leur adresse ; portes et tiroirs | + contrôle des ouvertures |
| `modifié` | le meuble acheté, sans panneau ; les planches ajoutées, avec leur panneau | + débit et achats des seuls ajouts |
| `fabriqué` | toutes les planches, panneaux, quincaillerie, prix, charges, montage | tout |

```python
from commun.meuble import Charge, Cotes, Meuble, Planche, Porte

COTES = Cotes()                                # la valeur et son origine, au même endroit
L = COTES("Largeur", 80, "mesurée")            # mesurée, fiche, supposée ou choisie
P = COTES("Profondeur", 40, "fiche", "fiche du magasin", url="https://exemple.fr")
E = COTES("Épaisseur du chêne", 1.8, "supposée", "à lire au pied à coulisse", critique=True)

# possédé ou acheté : une boîte suffit, sans panneau
commode = Meuble("Commode", "possédé", [Planche("Commode", "commode", "", (0, P), (0, L), (0, 78), matiere="melamine")],
                 position=(0, 120), cotes=COTES)

# modifié : la même, plus un dessus en chêne à couper
CHENE = dict(nom="Tablette chêne 200 × 60", court="chêne 18", L=200, l=60, ep=1.8, prix=50, ref="", mag="magasin",
             statut="estimé", url=None, matiere="chene", bois=True)
modifiee = Meuble("Commode et dessus", "modifié", commode.planches + [
    Planche("Dessus", "dessus", "", (0, P), (0, L), (78, 78 + E), "y", "dessus", "C")],      # "y" : le sens du fil
    panneaux={"C": CHENE}, magasins={"magasin": dict(nom="Magasin", url="")}, groupes={"dessus": ("A", "Dessus")},
    cotes=COTES, charges=[Charge("Dessus", 20, "lampe et livres")])
```

Une porte : `Porte("porte", x, y, sens, angle)` dans `mobiles`, et `mobile="porte"` sur ses planches. Un tiroir :
`Tiroir("tiroir", course)`. Une butée posée au mur : une planche avec
`butee="porte"` ; elle compte dans le débit et les volumes, pas dans les cotes hors tout. Un nom en double, une nature inconnue ou une porte non déclarée arrêtent la construction.
Les cotes et flèches posées à la main dans un dessin lisent les planches, jamais un nombre recopié.

Une pièce entaillée ou rainurée : la planche garde sa boîte entière (débit, panneau, achats) et reçoit `morceaux=((x, y, z), …)`,
les boîtes du bois qui reste ; l'iso, Blender et les chevauchements les suivent. `trois_vues` et `projeter` dessinent la boîte
entière. Un rond : `forme="cyl_y"`. `repere="M"` impose le repère du débit.
Une planche posée sur plusieurs appuis : `Charge("Tablette", 14, "livres", portee=55)`, 14 kg par travée de 55 ; les bouts qui
dépassent sont calculés aussi. Sans `portee`, la planche ne tient que par ses deux bouts : plus prudent.

Des pieds : des planches nommées `Pied`, avec dans `ou` le caisson qu'elles portent (vide : tout le meuble). La ligne de
quincaillerie comptée en `pieds` reçoit `kg=100`, la charge admise par pied : le contrôle compare. Sans `kg`, il le dit.
Les vis : la fiche du meuble donne ses listes à `vis([Vis("dessus", 3, 1.8, 1.8, rondelle=0.15)])` (longueur, épaisseur traversée, bois
offert) et à `vis_cachees([(nom, x, z)], [(nom, (x0, x1), (z0, z1))])` ; exemple : `controles` de `meubles/enfilade.py`.

Une porte coulissante : `Coulissante("porte nord", 40)` dans `mobiles`, sa course le long du mur (négative : vers -y). Un tiroir ou
un bac derrière une porte : `Tiroir("bac", 60, derriere="porte")` ; le contrôle ouvre d'abord la porte, autant que les murs le
permettent, puis regarde si le bac passe devant elle. Une planche de biais : `angle=45`, en degrés de x vers y ; on la décrit
droite, elle tourne autour de son milieu.

Limites connues : un meuble se pose dans la pièce par `position`, sans le tourner. Une fiche écrite pour un mur est (la salle de
bain) donne ses obstacles dans son propre repère, et ne va pas encore telle quelle dans la 3D d'une pièce entière. Une pièce de porte
ou de tiroir ne peut pas être de biais.

Plusieurs compositions d'un même meuble : une `Variante` du document par composition, et `vues(variante)` qui rend toutes les
vues de celle-ci. Le choix est dans la barre, le même pour tous les onglets.

## Les contrôles

- **Bloquant** : pièce plus grande que son panneau, pièces qui se traversent, meuble plus grand que sa place, porte arrêtée
  avant 90°, tiroir qui ne sort pas, étagère qui fléchit de plus de l/150, pied trop chargé, vis qui ressort ou cachée.
- **À vérifier sur place** : cote critique seulement supposée, porte arrêtée entre 90° et l'angle de sa charnière. Avec une
  butée, réglé seulement si elle arrête la porte après 90°, à 1 cm au moins de l'obstacle et au-delà de la moitié de la porte.
- **Conseil** : gêne passagère (table ouverte), ouvertures à faire l'une après l'autre, étagère souple.

Limites : une porte tourne autour d'un axe fixe, une vraie charnière se décale un peu. Les vis ne sont regardées que si la fiche les donne ; les
assemblages et le basculement, tiroirs sortis, ne sont pas calculés : dérouler le montage reste à faire.

## Les règles à suivre

1. Ne jamais inventer une cote. Inconnue : `supposée`, et `critique=True` si une erreur empêche de poser le meuble [a, b].
2. La place disponible n'est pas la cote de la pièce : écrire le jeu à part [a].
3. Portes et façades : 2 à 3 mm de jeu. Deux charnières jusqu'à 90 cm de haut, trois jusqu'à 160 [a].
4. Coulisses à billes : environ 13 mm de chaque côté ; la fiche de la coulisse achetée décide [a].
5. Trait de scie : 3 à 4 mm, à lire sur la lame. Diagonales d'un caisson égales à 2 mm près [a].
6. Bois massif : il bouge en largeur ; trous oblongs, jamais de dessus collé en plein [a].
7. Un prix a une date, un magasin et un statut (relevé ou estimé).

## Sources

- **[a]** [bacarndiaye/woodworking-skill](https://github.com/bacarndiaye/woodworking-skill), licence MIT, © 2026 bacarndiaye :
  règles reformulées, aucun code repris. Ce sont des usages d'atelier, pas des normes.
- **[b]** [ShaoXiangChien/roomfile](https://github.com/ShaoXiangChien/roomfile), Apache-2.0 : l'idée de l'origine de chaque cote.
- [firedell66/WoodWorkSkill](https://github.com/firedell66/WoodWorkSkill) : sans licence, lu pour les idées, rien de repris.
  [cesartevisual/threejs-skills](https://github.com/cesartevisual/threejs-skills), MIT : lu, aucun code repris.
- Flèche : 5 q L⁴ / (384 E I), puis fluage et limites l/150 à l/300 de l'Eurocode 5
  ([formules](https://www.universityofgalway.ie/media/timberengineeringresearchgroup/Design-of-timber-structures_Volume2_Rules-and-formulas-according-to-Eurocode-5.pdf)) ;
  chêne D30 de l'EN 338 ([table](https://roymech.org/Related/Construction/Timber.html)). Repère d'atelier : l/600, celui du
  [Sagulator](https://woodbin.com/calcs/sagulator/).
- 3D : [three.js](https://threejs.org) 0.185.0, licence MIT, copie figée dans `commun/three/`.
