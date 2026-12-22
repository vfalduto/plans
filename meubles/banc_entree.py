"""Le banc de l'entrée, version principale : tout ce qui lui est propre est ici, une seule fois.

Sur le mur nord, sous le tableau électrique : on s'y assoit pour se chausser, le dessous est ouvert. Posé, pas fixé dans la zone
du tableau. Meuble à fabriquer, sans plan de fabrication pour l'instant : MANQUE dit ce qui reste à décider, et il n'y a donc ni
débit, ni achats, ni prix. Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur nord vers la pièce, y vers l'est depuis le bout ouest, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche
from pieces.entree.pose import Pose

NATURE, ETAT = "fabriqué", "dessiné, pas encore de plan de fabrication"

COTES = Cotes()
L = COTES("Longueur", 95, "choisie", "entre les portes de la cuisine et du WC")
P = COTES("Profondeur", 38, "choisie")
Z1 = COTES("Hauteur de l'assise", 45, "choisie")
EP = COTES("Épaisseur", 3, "choisie", "plateau et joues")
TRAVERSE = dict(ep=2, z0=30)             # contre le mur, sous l'assise
POSE = Pose("x", 92, 0, 1)

MANQUE = ("le plan de fabrication : assemblages, sens du fil, panneaux et prix",)

_dessous = Z1 - EP
_PIECES = (      # (nom, nom du volume, x, y, z, fil)
    ("assise", "banc_plateau", (0, P), (0, L), (_dessous, Z1), "y"),
    ("joue ouest", "banc_joue_o", (0, P), (0, EP), (0, _dessous), "z"),
    ("joue est", "banc_joue_e", (0, P), (L - EP, L), (0, _dessous), "z"),
    ("traverse", "banc_traverse", (0, TRAVERSE["ep"]), (EP, L - EP), (TRAVERSE["z0"], _dessous), "y"),
)


def fiche():
    ps = [Planche(nom.split()[0].capitalize(), nom, "", x, y, z, fil, matiere="chene") for nom, _, x, y, z, fil in _PIECES]
    return Meuble("Banc", NATURE, ps, etat=ETAT, cotes=COTES)


# ================================================================== la place dans le couloir
_x0, _x1, _y0, _y1, *_ = POSE.boite((0, P), (0, L), (0, Z1))
BANC = dict(x0=_x0, x1=_x1, y0=_y0, y1=_y1, z1=Z1, ep=EP)
CORPS = [POSE.bloc("banc", vol, x, y, z, "① banc" if nom == "assise" else "") for nom, vol, x, y, z, _ in _PIECES]
