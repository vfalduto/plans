"""Le plan du mur est de la chambre et sa joue : tout ce qui leur est propre est ici, une seule fois.

Un plan de bois court du décroché au mur sud, sous la fenêtre. Il est posé sur deux commodes (meubles/commode_chambre.py) et, au
nord, sur une joue. Sous lui, entre la joue et les commodes : la niche à pantalons (meubles/niche_chambre.py). Meuble à fabriquer,
sans plan de fabrication pour l'instant : MANQUE dit ce qui reste à décider, et il n'y a donc ni débit, ni achats, ni prix.
Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur est vers la pièce, y vers le sud depuis le décroché, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche
from meubles import commode_chambre as commode
from pieces.chambre import piece

NATURE, ETAT = "fabriqué", "dessiné, pas encore de plan de fabrication"

COTES = Cotes()
PLACE = COTES("Du décroché au mur sud", piece.P - piece.DECROCHE["y1"], "supposée",
              "Lue dans la pièce, d'après le relevé : à mesurer devant, au fond et à la hauteur du plan.", critique=True)
L = COTES("Plan, longueur", PLACE, "choisie", "toute la place, sans jeu : le jeu de pose reste à décider")
P = COTES("Plan, profondeur", 42, "choisie", "2 de plus que les commodes")
EP = COTES("Plan, épaisseur", 3, "choisie", "bois massif ou lamellé-collé")
EP_JOUE = COTES("Joue, épaisseur", 2, "choisie")
Z0 = commode.Z1                          # le plan est posé sur les commodes
Z1 = Z0 + EP
COMMODES = 2
Y_COMMODES = tuple(L - (COMMODES - k) * commode.L for k in range(COMMODES))    # du nord au sud, la dernière contre le mur
NICHE = (EP_JOUE, Y_COMMODES[0])         # ce qui reste entre la joue et la première commode

MANQUE = ("le plan de fabrication : essence, sens du fil, panneaux, finition et prix",
          "le jeu aux deux bouts : le plan fait exactement la place qu'il y a entre le décroché et le mur",
          "le tasseau du mur, dit dans le texte : ni section, ni longueur, ni place",
          "ce qui tient la joue debout et la lie au plan",
          "la fixation du plan sur les commodes, qui doit laisser le bois bouger en largeur")


def fiche():
    """Deux pièces, celles du dessin ; aucune n'est au débit tant que le plan de fabrication n'existe pas."""
    return Meuble("Plan du mur est", NATURE, [
        Planche("Plan", "plan", "", (0, P), (0, L), (Z0, Z1), "y", matiere="chene"),
        Planche("Joue", "joue", "", (0, commode.P), (0, EP_JOUE), (0, Z0), "z", matiere="chene_v"),
    ], etat=ETAT, cotes=COTES)
