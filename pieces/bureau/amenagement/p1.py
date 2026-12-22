"""L'aménagement retenu, P1 : la place de chaque meuble dans la pièce. Chaque meuble est décrit une seule fois dans meubles/ ; ici, on
le pose contre son mur. Plan, élévations, textes, page Rangements et vérifications lisent les dicts ci-dessous.

Repère de pieces/bureau/piece.py : x vers l'est depuis le mur de la fenêtre, y vers le sud depuis le mur nord.
"""
from meubles import armoire_bureau as armoire
from meubles import lit_bureau as lit
from meubles import table_bureau as table
from meubles import tete_lit_bureau as tete
from pieces.bureau import piece
from pieces.chambre.pose import Pose

RECUL = 75                               # place de la chaise reculée, depuis le bord du bureau (rangements.REGLES)
LARGEUR_CHAISE = 70                      # largeur de cette place

POSES = {
    "bureau": Pose("x", 0, 0, 1),                                       # mur nord, contre le mur de la fenêtre
    "armoire": Pose("x", piece.L - armoire.L, 0, 1),                    # mur nord, contre le mur du couloir
    "tete": Pose("y", piece.P - tete.L, piece.L, -1),                   # mur est, contre le mur sud
    "lit": Pose("y", piece.P - lit.L, piece.L - tete.P, -1),            # tête contre la tablette, le long du mur sud
}
BUREAU = POSES["bureau"].emprise((0, table.P), (0, table.L), (0, table.Z1)) | dict(face="n", recul=RECUL)
ARMOIRE = POSES["armoire"].emprise((0, armoire.P), (0, armoire.L), (0, armoire.Z1)) | dict(h=armoire.Z1, portes=armoire.PORTES)
TETE = POSES["tete"].emprise((0, tete.P), (0, tete.L), (0, tete.Z1)) | dict(h=tete.Z1)
LIT = POSES["lit"].emprise((0, lit.P), (0, lit.L), (0, lit.Z1)) | dict(tete="e")

MEUBLES = {"Le bureau": BUREAU, "L'armoire": ARMOIRE, "Le lit": LIT, "La tête de lit-tablette": TETE}
