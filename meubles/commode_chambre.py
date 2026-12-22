"""La commode de la chambre : ce que la page en dit, une seule fois. Deux exemplaires portent le plan du mur est.

Meuble à acheter, modèle pas choisi : la page donne une taille type, quatre tiroirs et leurs poignées. Rien d'autre n'est
connu, MANQUE le dit. Le plan (meubles/plan_chambre.py) et la niche lisent ces cotes. Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche, Tiroir

NATURE, ETAT = "acheté", "modèle pas choisi, cotes types"

COTES = Cotes()
L = COTES("Commode, largeur", 80, "supposée", "cote type : modèle pas choisi ; la niche prend ce qui reste", critique=True)
P = COTES("Commode, profondeur", 40, "supposée", "cote type : modèle pas choisi", critique=True)
Z1 = COTES("Commode, hauteur", 82, "supposée", "cote type : le dessus du plan en dépend", critique=True)
COURSE = COTES("Commode, sortie des tiroirs", 35, "supposée", "dessinée sur le plan : la fiche du modèle choisi décidera", critique=True)
SEPARATIONS = (20, 41, 62)               # z entre deux tiroirs, sur l'élévation
POIGNEES = (71, 50, 29, 9)               # z du bas de chaque poignée, du haut vers le bas
POIGNEE = dict(l=12, h=2)                # leur saillie n'est pas donnée
MARGE_TIROIR = 4                         # tiroir ouvert, sur le plan : en retrait des deux bouts
FACADE = 2                               # épaisseur des façades : pour la 3D, pas donnée par la page

MANQUE = ("le modèle, donc ses vraies cotes et la sortie de ses tiroirs",
          "ce que son dessus peut porter : c'est lui qui porte le plan",
          "la saillie des poignées, qui réduit le passage",
          "sa fixation au mur contre le basculement")


def fiche(nom="Commode"):
    niveaux = (0, *SEPARATIONS, Z1)
    n = len(niveaux) - 1
    ps, mobiles = [Planche("Corps", "corps", "", (0, P - FACADE), (0, L), (0, Z1), matiere="melamine")], []
    for i in range(n):                   # tiroir 1 : celui du haut
        tiroir = f"tiroir {i + 1}"
        ps.append(Planche("Façade de tiroir", tiroir, "", (P - FACADE, P), (0, L), (niveaux[n - 1 - i], niveaux[n - i]),
                          matiere="melamine", mobile=tiroir))
        mobiles.append(Tiroir(tiroir, COURSE))
    return Meuble(nom, NATURE, ps, etat=ETAT, mobiles=mobiles, cotes=COTES)
