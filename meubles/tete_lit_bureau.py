"""La tête de lit-tablette de la chambre-bureau : ce que la page en dit, une seule fois.

Un volume de 15 entre le lit et le mur est, qui sert de chevet : téléphone, lampe, prise. Aucun plan de fabrication : MANQUE dit
ce qui reste à décider, et il n'y a ni débit, ni achats, ni prix. Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du lit depuis son côté libre, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche
from meubles import lit_bureau as lit

NATURE, ETAT = "fabriqué", "dessinée, pas de plan de fabrication ; la page ne dit pas si elle est achetée ou fabriquée"

COTES = Cotes()
P = COTES("Tête de lit-tablette, profondeur", 15, "choisie", "elle avance le lit d'autant")
L = lit.L
Z1 = COTES("Tête de lit-tablette, hauteur", 75, "choisie", "proposition P1 ; à revoir quand le matelas sera choisi")

MANQUE = ("le plan de fabrication : pièces, matière, panneaux, finition et prix ; le dessin ne montre que son volume",
          "ce qu'il y a dessous : plein, niche ou coffre",
          "la place de la prise et de la lampe, et la fixation au mur est, de nature inconnue")


def fiche():
    return Meuble("Tête de lit-tablette", NATURE, [Planche("Volume", "volume", "", (0, P), (0, L), (0, Z1), "y", matiere="chene")],
                  etat=ETAT, cotes=COTES)
