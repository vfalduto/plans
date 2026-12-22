"""Le meuble à chaussures de l'entrée, version principale : tout ce qui lui est propre est ici, une seule fois.

Contre la cloison de la salle de bain, 25 de profondeur pour garder 85 de passage : un bout plein arrondi au nord, un module
à deux portes sous un tiroir, un plateau vide-poche. Meuble à fabriquer, sans plan de fabrication pour l'instant : MANQUE
dit ce qui reste à décider, et il n'y a donc ni débit, ni achats, ni prix. Guide : docs/meubles.md.

Changer une cote ici met à jour le plan, les coupes, la 3D, les contrôles et les volumes des rendus ; le meuble haut suit
la même forme (meubles/meuble_haut_entree.py).

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur depuis le bout arrondi, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche, Porte, Tiroir
from meubles import penderie_pax
from pieces.entree.piece import PRISE_FIBRE
from pieces.entree.pose import Pose

NATURE, ETAT = "fabriqué", "dessiné, pas encore de plan de fabrication"

# ================================================================== cotes
MUR = 110                                # nu ouest de la cloison de la salle de bain
Y0 = penderie_pax.emprise("principale")["y0"]    # le bout arrondi rejoint le nu des portes de la penderie
COTES = Cotes()
P = COTES("Profondeur", 25, "choisie", "façades comprises ; laisse 85 de passage")
L = COTES("Longueur", 121, "choisie", "au-delà, la porte d'entrée ouverte le toucherait")
Z1 = COTES("Hauteur sous le plateau", 120, "choisie")
PLATEAU = COTES("Épaisseur du plateau", 3, "choisie")
SOCLE = COTES("Plinthe, hauteur", 8, "choisie", "en retrait de 4 : le meuble semble flotter")
RETRAIT = 4
R = COTES("Arrondi du bout nord", 12, "choisie", "bout plein, de la plinthe au plateau")
FACADE = COTES("Épaisseur des façades", 2, "choisie")
EP = COTES("Épaisseur des panneaux", 1.8, "supposée", "choisie pour les tablettes, reprise pour le reste du caisson", critique=True)
TABLETTES = (34, 51, 68, 85)             # dessous des tablettes : quatre tablettes, cinq niveaux
TIROIR = (102, 120)                      # le tiroir, sur toute la largeur du module : clés, gants, masques
COURSE = COTES("Course du tiroir", 20, "supposée", "coulisses pas choisies ; 23 de profondeur dans le caisson", critique=True)
JEU = 0.2                                # autour de chaque façade
# Coffre fermé autour de la prise fibre, sous la première tablette, derrière la porte nord : toute la profondeur.
COFFRE = (34, 54)
COTES("Prise fibre, place le long du mur", f"{PRISE_FIBRE['y0'] - 208} au sud du coin", "supposée", "à relever : le coffre doit tomber dessus",
      critique=True)
COTES("Cloison de la salle de bain", "nature inconnue", "supposée", "la fixation au mur en dépend : percer un trou d'essai",
      critique=True)
MILIEU = (R + L) / 2                     # joint des deux portes
POSE = Pose("y", Y0, MUR, -1)

# 4 niveaux de 3 à 4 paires, et 2 paires de bottines à côté du coffre de la prise fibre
PAIRES = 16

MANQUE = ("le plan de fabrication : liste des pièces, assemblages, sens du fil, panneaux et prix",
          "la façon du bout arrondi plein de 12 de rayon (bois massif, lamelles collées ou panneau cintré)",
          "le dos : il doit s'ouvrir devant la prise fibre",
          "les charnières, et des coulisses pour un tiroir de 109 de large sur 23 de profondeur",
          "la fixation au mur")


# ================================================================== les pièces
def fiche():
    """Panneaux du caisson déduits du dessin ; aucun n'est au débit tant que le plan de fabrication n'existe pas."""
    fr, y0, y1, zt = P - FACADE, R + EP, L - EP, TIROIR[0]       # nu du caisson, dedans, dessous du tiroir
    a, b = COFFRE
    ps = [
        Planche("Plinthe", "plinthe", "", (0, P - RETRAIT), (R, L - RETRAIT), (0, SOCLE), matiere="melamine"),
        Planche("Plinthe", "plinthe de l'arrondi", "", (0, P - RETRAIT), (RETRAIT, R), (0, SOCLE), matiere="melamine"),
        Planche("Bout arrondi", "bout arrondi", "", (0, P), (0, R), (SOCLE, Z1), "z", matiere="chene"),
        Planche("Côté", "côté nord", "", (0, fr), (R, y0), (SOCLE, Z1), "z", matiere="chene"),
        Planche("Côté", "côté sud", "", (0, fr), (y1, L), (SOCLE, Z1), "z", matiere="chene"),
        Planche("Fond", "bas du caisson", "", (0, fr), (y0, y1), (SOCLE, SOCLE + EP), matiere="chene"),
        Planche("Traverse", "traverse sous le tiroir", "", (0, fr), (y0, y1), (zt - EP, zt), matiere="chene"),
        Planche("Plateau", "plateau", "", (0, P), (0, L), (Z1, Z1 + PLATEAU), matiere="chene"),
        *(Planche("Tablette", f"tablette {i + 1}", "", (0, fr), (y0, y1), (z, z + EP), matiere="chene") for i, z in enumerate(TABLETTES)),
        *(Planche("Coffre de la prise fibre", f"coffre de la prise fibre, {n}", "", x, y, (SOCLE + EP, TABLETTES[0]), "z", matiere="chene")
          for n, x, y in (("côté nord", (0, fr), (a, a + EP)), ("côté sud", (0, fr), (b - EP, b)), ("devant", (fr - EP, fr), (a + EP, b - EP)))),
    ]
    mobiles = []
    for nom, (ya, yb), sens in (("porte nord", (R, MILIEU), 1), ("porte sud", (MILIEU, L), -1)):
        ps.append(Planche("Porte", nom, "", (fr, P), (ya + JEU, yb - JEU), (SOCLE + JEU, zt - JEU), "z", matiere="chene_v", mobile=nom))
        mobiles.append(Porte(nom, P - FACADE / 2, ya + JEU - FACADE / 2 if sens > 0 else yb - JEU + FACADE / 2, sens))
    ps.append(Planche("Façade de tiroir", "tiroir", "", (fr, P), (R + JEU, L - JEU), (zt + JEU, Z1 - JEU), matiere="chene_v", mobile="tiroir"))
    mobiles.append(Tiroir("tiroir", COURSE))
    return Meuble("Meuble à chaussures", NATURE, ps, etat=ETAT, mobiles=mobiles, cotes=COTES)


# ================================================================== la place dans le couloir
# Ce que lisent le plan, les coupes et les textes, dans le repère du couloir. y0 → y1 : toute la longueur ; ya → yb : le module.
CHAUSSURES = dict(x0=MUR - P, x1=MUR, y0=Y0, ya=Y0 + R, yb=Y0 + L, y1=Y0 + L, z1=Z1, facade=FACADE, plateau=PLATEAU, socle=SOCLE,
                  retrait=RETRAIT, tablettes=TABLETTES, tiroir=TIROIR, ep_tablette=EP,
                  coffre=dict(y0=Y0 + COFFRE[0], y1=Y0 + COFFRE[1], z0=SOCLE, z1=TABLETTES[0]),
                  modules=[(Y0 + R, Y0 + L)], portes=[(Y0 + R, Y0 + MILIEU), (Y0 + MILIEU, Y0 + L)])
ANGLE = dict(x0=MUR - P, x1=MUR, y0=Y0, y1=Y0 + R, r=R)

_b = POSE.bloc
CORPS = [      # volumes des dessins et des rendus ; le caisson y est plein
    _b("socle", "chaussures_socle", (0, P - RETRAIT), (R, L - RETRAIT), (0, SOCLE)),
    _b("socle", "chaussures_socle_angle", (0, P - RETRAIT), (RETRAIT, R), (0, SOCLE), arrondi=R - RETRAIT),
    _b("angle", "angle", (0, P), (0, R), (SOCLE, Z1), arrondi=R),
    _b("caisson", "chaussures", (0, P - FACADE), (R, L), (SOCLE, Z1), "② chaussures"),
    _b("plateau", "vide_poche", (0, P), (0, L), (Z1, Z1 + PLATEAU), arrondi=R),
]
FACADES = [
    *(_b("facade", f"chaussures_porte_{k}", (P - FACADE, P), (ya + JEU, yb - JEU), (SOCLE + JEU, TIROIR[0] - JEU))
      for k, (ya, yb) in enumerate(((R, MILIEU), (MILIEU, L)))),
    _b("facade", "chaussures_tiroir", (P - FACADE, P), (R + JEU, L - JEU), (TIROIR[0] + JEU, Z1 - JEU)),
]
# barres verticales en haut des portes, de part et d'autre du joint ; barre horizontale au milieu du tiroir
_zt = sum(TIROIR) / 2
POIGNEES = [POSE.poignee(f"chaussures_{dy}", (P, P + 1.5), (MILIEU + dy, MILIEU + dy + 1), (TIROIR[0] - 15, TIROIR[0] - 3)) for dy in (-5, 4)]
POIGNEES.append(POSE.poignee("tiroir", (P, P + 1.5), (MILIEU - 8, MILIEU + 8), (_zt - 0.5, _zt + 0.5)))
