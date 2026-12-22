"""Le lit coffre de la chambre-bureau : ce que la page en dit, une seule fois.

La page ne dit pas s'il est acheté ou fabriqué : il est décrit comme un achat, sans rien ajouter, et le choix revient au
propriétaire. La tête de lit-tablette est à part (meubles/tete_lit_bureau.py). Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x de la tête vers le pied, y en largeur depuis le côté libre, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche

NATURE, ETAT = "acheté", "modèle pas choisi ; la page ne dit pas s'il est acheté ou fabriqué"

COTES = Cotes()
L = COTES("Lit, largeur", 140, "choisie", "taille du matelas, cadre non compté", critique=True)
P = COTES("Lit, longueur", 190, "choisie", "taille du matelas, cadre non compté", critique=True)
COFFRE = COTES("Lit, hauteur du coffre", 25, "choisie", "proposition P1")
SOMMIER = COTES("Lit, épaisseur du sommier", 5, "supposée", "relevable, sur vérins")
MATELAS = COTES("Lit, épaisseur du matelas", 20, "supposée", "aucun modèle choisi")
Z1 = COFFRE + SOMMIER + MATELAS
ANGLE = COTES("Lit, angle du sommier levé", 45, "supposée", "ouverture par le grand côté libre, celle prévue par P1 : la notice du modèle décidera")
CADRE = (5, 10)                          # ce qu'un cadre ajoute, d'après la page
COUETTE = dict(retrait=3, bas=50)        # en retrait des bords ; elle s'arrête à 50 de la tête
OREILLER = dict(p=34, h=12, tete=6, bord=7)

MANQUE = (f"le modèle, donc sa taille hors tout : le dessin est à la taille du matelas, un cadre ajoute {CADRE[0]} à {CADRE[1]}",
          "le côté par où le coffre s'ouvre : dessiné par le grand côté libre, à choisir avec le modèle",
          "l'angle, le poids et la place du sommier levé",
          "les hauteurs du sommier et du matelas, supposées")


def fiche():
    zs = COFFRE + SOMMIER
    return Meuble("Lit coffre", NATURE, [
        Planche("Coffre", "coffre", "", (0, P), (0, L), (0, COFFRE), matiere="melamine"),
        Planche("Sommier relevable", "sommier", "", (0, P), (0, L), (COFFRE, zs), matiere="fibre"),
        Planche("Matelas", "matelas", "", (0, P), (0, L), (zs, Z1), matiere="melamine"),
    ], etat=ETAT, cotes=COTES)
