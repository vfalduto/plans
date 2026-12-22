"""La console de l'entrée, version PAX couloir : tout ce qui lui est propre est ici, une seule fois.

Sur le mur nord, sous le tableau électrique et centrée sur lui : un plateau de chêne sur quatre pieds fins, un tiroir dessous.
Posée, pas fixée : elle se déplace pour ouvrir le tableau. Meuble à fabriquer, sans plan de fabrication pour l'instant :
MANQUE dit ce qui reste à décider, et il n'y a donc ni débit, ni achats, ni prix. Guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x du mur nord vers la pièce, y vers l'est depuis le bout ouest, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche, Tiroir
from pieces.entree.pose import Pose

NATURE, ETAT = "fabriqué", "dessinée, pas encore de plan de fabrication"

# ================================================================== cotes
COTES = Cotes()
L = COTES("Longueur", 90, "choisie", "centrée sous le tableau électrique")
P = COTES("Profondeur", 30, "choisie")
Z1 = COTES("Hauteur", 80, "choisie", "sous le bas du tableau électrique, dessiné à 95")
EP = COTES("Épaisseur du plateau", 3, "choisie")
PIED = COTES("Côté d'un pied", 3, "choisie")
RETRAIT = 1                              # des pieds, sous le bord du plateau
TIROIR = COTES("Hauteur du tiroir", 12, "choisie")
PROF_TIROIR = COTES("Profondeur du tiroir", 24, "choisie")
COURSE = COTES("Course du tiroir", 20, "supposée", "coulisses pas choisies", critique=True)
FACADE, JEU = 2, 0.2
POSE = Pose("x", 95, 0, 1)

MANQUE = ("le plan de fabrication : liste des pièces, assemblages, sens du fil, panneaux et prix",
          "ce qui tient les quatre pieds entre eux et porte le tiroir : aucune traverse n'est dessinée",
          "des coulisses pour un tiroir de 82 de large sur 24 de profondeur")

_y = (RETRAIT + PIED, L - RETRAIT - PIED)                 # entre les pieds
_x = (P - RETRAIT - FACADE - PROF_TIROIR, P - RETRAIT - FACADE)   # le bac, derrière la façade
_z = (Z1 - EP - TIROIR, Z1 - EP)
_facade = ((P - RETRAIT - FACADE, P - RETRAIT), (_y[0] + JEU, _y[1] - JEU), (_z[0] + JEU, _z[1] - JEU))
_pieds = [((x, x + PIED), (y, y + PIED)) for y in (RETRAIT, L - RETRAIT - PIED) for x in (RETRAIT, P - RETRAIT - PIED)]


# ================================================================== les pièces
def fiche():
    """Pièces déduites du dessin ; aucune n'est au débit tant que le plan de fabrication n'existe pas."""
    noms = ("pied nord-ouest", "pied sud-ouest", "pied nord-est", "pied sud-est")
    ps = [Planche("Plateau", "plateau", "", (0, P), (0, L), (Z1 - EP, Z1), matiere="chene"),
          *(Planche("Pied", n, "", x, y, (0, Z1 - EP), "z", matiere="chene") for n, (x, y) in zip(noms, _pieds, strict=True)),
          Planche("Façade de tiroir", "tiroir", "", *_facade, matiere="chene_v", mobile="tiroir")]
    return Meuble("Console", NATURE, ps, etat=ETAT, mobiles=[Tiroir("tiroir", COURSE)], cotes=COTES)


# ================================================================== la place dans le couloir
_x0, _x1, _y0, _y1, *_ = POSE.boite((0, P), (0, L), (0, Z1))
CONSOLE = dict(x0=_x0, x1=_x1, y0=_y0, y1=_y1, z1=Z1, ep=EP, pied=PIED, tiroir=TIROIR, prof_tiroir=PROF_TIROIR)
_b = POSE.bloc
CORPS = [      # volumes des dessins et des rendus ; le tiroir y est plein
    _b("banc", "console", (0, P), (0, L), (Z1 - EP, Z1), "② console", mur="n"),
    *(_b("banc", f"console_pied_{k}", x, y, (0, Z1 - EP), mur="n") for k, (x, y) in enumerate(_pieds)),
    _b("caisson", "console_tiroir", _x, _y, _z, mur="n"),
    _b("facade", "console_tiroir_facade", *_facade, mur="n"),
]
_zt = sum(_z) / 2                        # poignée au milieu de la façade
POIGNEES = [POSE.poignee("console_tiroir", (P - RETRAIT, P + 0.2), (L / 2 - 6, L / 2 + 6), (_zt - 0.5, _zt + 0.5))]
