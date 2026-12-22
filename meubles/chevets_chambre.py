"""Les chevets de la chambre : ce que la page en dit, une seule fois. Même modèle, plus étroit côté est.

La page ne dit pas s'ils sont achetés ou fabriqués : ils sont décrits comme un achat, sans rien ajouter, et le choix revient au
propriétaire. Ni débit, ni achats, ni prix. Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur sud vers la pièce, y en largeur depuis le bout ouest, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche

NATURE, ETAT = "acheté", "la page ne dit pas s'ils sont achetés ou fabriqués"

COTES = Cotes()
P = COTES("Chevets, profondeur", 35, "choisie")
Z1 = COTES("Chevets, hauteur", 70, "choisie", "un peu sous le dessus du matelas")
Z_TIROIR = COTES("Chevets, bas du tiroir", 55, "choisie", "le trait de l'élévation du mur sud")
# largeur, et écart avec le lit ; l'est est réduit pour laisser sortir les tiroirs de la commode sud
CHEVETS = {"ouest": dict(l=COTES("Chevet ouest, largeur", 40, "choisie"), ecart=7),
           "est": dict(l=COTES("Chevet est, largeur", 30, "choisie", "réduite pour les tiroirs de la commode sud"), ecart=5)}

MANQUE = ("acheté ou fabriqué : la page ne le dit pas",
          "la sortie du tiroir et ce qu'il y a dessous : la 3D montre le tiroir sans l'ouvrir")


def fiche(cote):
    l = CHEVETS[cote]["l"]               # noqa: E741
    return Meuble(f"Chevet {cote}", NATURE, [
        Planche("Corps", "corps", "", (0, P), (0, l), (0, Z_TIROIR), matiere="melamine"),
        Planche("Tiroir", "tiroir", "", (0, P), (0, l), (Z_TIROIR, Z1), matiere="melamine"),
    ], etat=ETAT, cotes=COTES)
