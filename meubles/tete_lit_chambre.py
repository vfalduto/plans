"""La tête de lit murale de la chambre : tout ce qui lui est propre est ici, une seule fois.

Un panneau fixé au mur sud, un peu plus large que le lit (meubles/lit_chambre.py). À fabriquer, sans plan de fabrication :
MANQUE dit ce qui reste à décider, et il n'y a ni débit, ni achats, ni prix. Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur vers la pièce, y vers l'est depuis son bout ouest, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche
from meubles import lit_chambre as lit

NATURE, ETAT = "fabriqué", "dessinée, pas encore de plan de fabrication"

COTES = Cotes()
DEBORD = COTES("Tête de lit, débord de chaque côté du lit", 4, "choisie")
L = lit.L + 2 * DEBORD
H = COTES("Tête de lit, hauteur du panneau", 90, "choisie")
Z0 = COTES("Tête de lit, bas du panneau", 50, "choisie")
EP = COTES("Tête de lit, épaisseur", 4, "choisie", "elle recule le lit d'autant")
Z1 = Z0 + H

MANQUE = ("le plan de fabrication : matière, sens du fil, panneaux, finition et prix",
          "la fixation au mur sud, de nature inconnue ; le poids dépend de la matière")


def fiche():
    return Meuble("Tête de lit", NATURE, [Planche("Panneau", "panneau", "", (0, EP), (0, L), (Z0, Z1), "y", matiere="chene")],
                  etat=ETAT, cotes=COTES)
