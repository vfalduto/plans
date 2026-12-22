"""La niche à pantalons de la chambre : tout ce qui lui est propre est ici, une seule fois.

Deux barres fixes sous le plan du mur est, entre sa joue et la commode nord (meubles/plan_chambre.py). À fabriquer, sans plan
de fabrication : MANQUE dit ce qui reste à décider, et il n'y a ni débit, ni achats, ni prix. Guide : docs/meubles.md.

Cotes en cm. Repère : celui du plan, x du mur est vers la pièce, y vers le sud depuis le décroché, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche
from meubles import plan_chambre as plan

NATURE, ETAT = "fabriqué", "dessinée, pas encore de plan de fabrication"

COTES = Cotes()
Y = plan.NICHE                           # la largeur : ce que le plan et les commodes laissent
BARRES = (                               # (distance au mur, hauteur) : devant, puis au fond
    (COTES("Barre de devant, distance au mur", 28, "choisie"), COTES("Barre de devant, hauteur", 70, "choisie")),
    (COTES("Barre du fond, distance au mur", 12, "choisie"), COTES("Barre du fond, hauteur", 76, "choisie")))
D = COTES("Barres, diamètre", 2.5, "supposée", "pour la 3D : la page ne le donne pas")
PANTALONS = 3                            # par barre

MANQUE = ("le diamètre, la matière et l'attache des barres",
          "ce qui les tient au sud : le flanc de la commode, un meuble acheté dont le panneau n'est pas connu")


def fiche():
    r = D / 2
    return Meuble("Niche à pantalons", NATURE, [
        Planche("Barre", nom, "", (x - r, x + r), Y, (z - r, z + r), "y", matiere="acier", forme="cyl_y")
        for nom, (x, z) in zip(("barre de devant", "barre du fond"), BARRES, strict=True)], etat=ETAT, cotes=COTES)
