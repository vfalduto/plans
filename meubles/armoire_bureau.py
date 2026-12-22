"""L'armoire peu profonde de la chambre-bureau : ce que la page en dit, une seule fois.

Une armoire du commerce, modèle pas choisi ; la page cite la PAX d'IKEA en 35 de profondeur. Ni achats, ni prix. À fixer au mur.
Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur depuis la porte de 50, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche, Porte
from meubles import penderie_pax as pax

NATURE, ETAT = "acheté", "armoire du commerce, modèle pas choisi"

COTES = Cotes()
L = COTES("Armoire, largeur", 75, "choisie", "proposition P1")
P = COTES("Armoire, profondeur", 35, "choisie", "proposition P1, portes comprises", critique=True)
Z1 = COTES("Armoire, hauteur", 201, "choisie", "proposition P1 ; le plafond n'est pas mesuré")
PORTES = (50, 25)                        # la grande côté fenêtre, paumelles aux deux bouts
FACADE = COTES("Armoire, épaisseur des portes", 2, "supposée", "pour les dessins seulement")
P_PAX = pax.CAISSON + pax.FACADE         # la même armoire chez IKEA, portes comprises

MANQUE = ("le modèle, donc ses vraies cotes : une PAX de " + f"{pax.CAISSON} en fait {P_PAX} avec ses portes",
          "sa fixation au mur nord, de nature inconnue : peu profonde et haute, elle peut basculer",
          "le rangement intérieur ; la page prévoit une tringle de face")


def fiche():
    ps, mobiles, a = [Planche("Corps", "corps", "", (0, P - FACADE), (0, L), (0, Z1), matiere="melamine")], [], 0
    for i, l in enumerate(PORTES):       # noqa: E741
        nom = f"porte de {l}"
        ps.append(Planche("Porte", nom, "", (P - FACADE, P), (a, a + l), (0, Z1), "z", matiere="melamine", mobile=nom))
        mobiles.append(Porte(nom, P, a if i == 0 else a + l, 1 if i == 0 else -1))      # paumelles à l'angle de la façade
        a += l
    return Meuble("Armoire", NATURE, ps, etat=ETAT, mobiles=mobiles, cotes=COTES)
