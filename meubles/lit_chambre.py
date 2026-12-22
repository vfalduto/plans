"""Le lit de la chambre : ce que la page en dit, une seule fois. Sommier sur pieds sans cadre, matelas, couette, oreillers.

Meuble à acheter, modèle pas choisi. La tête de lit est à part (meubles/tete_lit_chambre.py). Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x de la tête vers le pied, y en largeur depuis le côté ouest, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche

NATURE, ETAT = "acheté", "modèle pas choisi"

COTES = Cotes()
L = COTES("Lit, largeur", 160, "choisie")
P = COTES("Lit, longueur", 200, "choisie", "sans cadre, donc sans débord")
PIEDS = COTES("Lit, pieds", 22, "choisie", "précision du propriétaire (V2.1)")
SOMMIER = COTES("Lit, sommier", 25, "choisie", "précision du propriétaire (V2.1)")
MATELAS = COTES("Lit, matelas", 35, "choisie", "précision du propriétaire (V2.1)")
Z1 = PIEDS + SOMMIER + MATELAS
PIED = 4                                 # pied du sommier : largeur, et retrait depuis le bout du lit
COUETTE = dict(retrait=2, bas=70)        # en retrait des trois bords du pied ; elle s'arrête à 70 de la tête
OREILLER = dict(l=68, p=34, h=18, tete=10, bord=8)   # tete : du bout du lit ; bord : du côté du lit

MANQUE = ("le modèle du sommier et des pieds ; la page ne dit ni leur nombre ni leur place, la 3D en dessine quatre",)


def fiche():
    zs = PIEDS + SOMMIER
    coins = [(x, y) for x in (PIED, P - 2 * PIED) for y in (PIED, L - 2 * PIED)]
    ps = [Planche("Pied du lit", f"pied {i + 1}", "", (x, x + PIED), (y, y + PIED), (0, PIEDS), "z", matiere="noir")
          for i, (x, y) in enumerate(coins)]
    return Meuble("Lit", NATURE, ps + [
        Planche("Sommier", "sommier", "", (0, P), (0, L), (PIEDS, zs), matiere="fibre"),
        Planche("Matelas", "matelas", "", (0, P), (0, L), (zs, Z1), matiere="melamine"),
    ], etat=ETAT, cotes=COTES)


def couette():
    """((x0, x1), (y0, y1)) sur le matelas."""
    r = COUETTE["retrait"]
    return (COUETTE["bas"], P - r), (r, L - r)


def oreillers():
    """[((x0, x1), (y0, y1), (z0, z1))], de l'ouest à l'est."""
    o = OREILLER
    return [((o["tete"], o["tete"] + o["p"]), (y, y + o["l"]), (Z1, Z1 + o["h"])) for y in (o["bord"], L - o["bord"] - o["l"])]
