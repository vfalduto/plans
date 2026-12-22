"""Le bureau de la chambre-bureau, et sa chaise : ce que la page en dit, une seule fois.

Le propriétaire l'a déjà : 130 × 75, de mémoire. Tout le reste (hauteur, épaisseur, pieds) est supposé. Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche

NATURE, ETAT = "possédé", "déjà là, cotes de mémoire"

COTES = Cotes()
L = COTES("Bureau, largeur", 130, "supposée", "de mémoire : à mesurer", critique=True)
P = COTES("Bureau, profondeur", 75, "supposée", "de mémoire : à mesurer, elle décide de la place de la chaise", critique=True)
Z1 = COTES("Bureau, hauteur", 75, "supposée", "hauteur courante : à mesurer")
EP = COTES("Bureau, épaisseur du plateau", 3, "supposée", "pour les dessins seulement")
PIED = COTES("Bureau, côté des pieds", 5, "supposée", "pour les dessins seulement")
CHAISE = dict(l=50, p=46)                # assise vue de dessus, cotes types

MANQUE = ("ses vraies cotes, données de mémoire",
          "la place de ses pieds : les dessins en montrent quatre, aux coins",
          "la chaise : cotes types")


def fiche():
    coins = [(x, y) for x in (0, P - PIED) for y in (0, L - PIED)]
    return Meuble("Bureau", NATURE, [Planche("Plateau", "plateau", "", (0, P), (0, L), (Z1 - EP, Z1), "y", matiere="chene")] + [
        Planche("Pied du bureau", f"pied {i + 1}", "", (x, x + PIED), (y, y + PIED), (0, Z1 - EP), "z", matiere="noir")
        for i, (x, y) in enumerate(coins)], etat=ETAT, cotes=COTES)
