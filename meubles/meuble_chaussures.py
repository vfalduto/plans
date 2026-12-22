"""Le meuble à chaussures de l'entrée, version principale : tout ce qui lui est propre est ici, une seule fois.

Contre la cloison de la salle de bain, 25 de profondeur pour garder 85 de passage : un bout plein arrondi au nord, un module
à deux portes sous un tiroir, un plateau vide-poche. Meuble à fabriquer : le bois n'est pas choisi, il n'y a donc ni débit, ni
achats. BOIS donne les trois choix, CONCEPTION ce qui vaut pour tous, MANQUE ce qui reste à décider. Guide : docs/meubles.md.

Changer une cote ici met à jour le plan, les coupes, la 3D, les contrôles et les volumes des rendus ; le meuble haut suit
la même forme (meubles/meuble_haut_entree.py).

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur depuis le bout arrondi, z depuis le sol fini.
"""
import math

from commun.meuble import Cotes, Meuble, Planche, Porte, Tiroir, cote
from meubles import penderie_pax
from meubles.banc_entree import EP as EP_PLAN
from pieces.entree.piece import PLINTHE_MUR, PRISE_FIBRE
from pieces.entree.pose import Pose

NATURE, ETAT = "fabriqué", "conception faite, bois à choisir ; pas encore de plan de fabrication"

# ================================================================== cotes
MUR = 110                                # nu ouest de la cloison de la salle de bain
Y0 = penderie_pax.emprise("principale")["y0"]    # le bout arrondi rejoint le nu des portes de la penderie
COTES = Cotes()
P = COTES("Profondeur", 25, "choisie", "façades comprises ; laisse 85 de passage")
L = COTES("Longueur", 121, "choisie", "au-delà, la porte d'entrée ouverte le toucherait")
HAUT = COTES("Hauteur, plateau compris", 123, "choisie")
PLATEAU = COTES("Épaisseur du plateau", EP_PLAN, "choisie", "le même plan de chêne que le banc")
Z1 = round(HAUT - PLATEAU, 1)            # dessous du plateau
SOCLE = COTES("Plinthe, hauteur", 8, "choisie", "en retrait de 4 : le meuble semble flotter")
RETRAIT = 4
# Le socle s'arrête avant le mur : la plinthe des murs passe derrière lui, sans coupe, et sous le caisson.
SOCLE_X0 = COTES("Du mur au socle", round(PLINTHE_MUR["ep"] + 0.3, 1), "choisie", "la plinthe des murs y passe")
COTES("Plinthe des murs, hauteur", PLINTHE_MUR["h"], "supposée", f"si elle dépasse {SOCLE}, elle touche le caisson : relever le socle ou l'entailler",
      critique=True)
R = COTES("Arrondi du bout nord", 12, "choisie", "bout plein, de la plinthe au plateau")
FACADE = COTES("Épaisseur des façades", 2, "choisie")
EP = COTES("Épaisseur des panneaux", 1.8, "supposée", "choisie pour les tablettes, reprise pour le reste du caisson", critique=True)
TABLETTES = (34, 51, 68, 85)             # dessous des tablettes : quatre tablettes, cinq niveaux
TIROIR = (102, Z1)                       # le tiroir, sur toute la largeur du module : clés, gants, masques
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

MANQUE = ("le choix du bois : trois options, dans l'onglet Explication ; débit, panneaux et prix en dépendent",
          "le choix du tiroir : trois options, dans l'onglet Explication",
          "les charnières, choisies avec le bois des portes",
          "la fixation au mur : un trou d'essai d'abord")

# ================================================================== le bois, à choisir (ce meuble et le meuble haut)
# Panneaux : (quantité, quoi, prix). Le plan de chêne de 26 du banc donne aussi le plateau : il est compté avec le banc.
RELEVE = "22/12/2026"
_CHENE_18, _CHENE_20 = "tablettes de chêne 200 × 60 × 1,8, Castorama", "tablettes de chêne 250 × 60 × 2, Leroy Merlin"
BOIS = (
    dict(nom="Tout en chêne massif", panneaux=((5, _CHENE_18, 66.9), (2, _CHENE_20, 119)),
         aspect="Celui du dessin, dedans compris : chêne partout, bouts arrondis en chêne.",
         faible="Le plus lourd. Des portes de 54 de large en bois massif peuvent se voiler."),
    dict(nom="Chêne massif visible, intérieur en mélaminé", conseil=True,
         panneaux=((3, "tablettes mélaminées décor chêne 250 × 50 × 1,8, Leroy Merlin", 35.9), (2, _CHENE_18, 66.9), (2, _CHENE_20, 119)),
         aspect="Celui du dessin, portes fermées. Dedans, un décor chêne facile à nettoyer.",
         faible="Mêmes portes que la première option, même risque de voile. Portes ouvertes, le décor se distingue du vrai bois."),
    dict(nom="Mélaminé décor chêne, bouts arrondis peints",
         panneaux=((5, "tablettes mélaminées décor chêne 250 × 60 × 1,8, Leroy Merlin", 49.9), (1, "contreplaqué cintrable 5 mm, 250 × 122", 57)),
         aspect="Change nettement : bois imprimé, bouts arrondis d'une autre couleur, façades de 1,8 au lieu de 2. Plateau en chêne.",
         faible=f"Aucune fiche trouvée ne garantit un cintrage à {R} de rayon : un essai avant d'acheter. Peinture non comptée."),
)


def prix_bois(o):
    return round(sum(n * p for n, _, p in o["panneaux"]), 2)


# ================================================================== ce qui vaut pour les trois bois
LAMES = 6                                # douelles du quart de cercle


def douelles(r=R, n=LAMES):
    """(largeur d'une lame dehors, angle de coupe de chaque chant, bois à enlever sur l'arête), pour un quart de cercle."""
    a = math.radians(90 / n / 2)
    return 2 * r * math.tan(a), 90 / n / 2, r / math.cos(a) - r


def _conception():
    large, angle, saillie = douelles()
    y0, y1 = COFFRE
    dev_l, dev_h = y1 - y0 - 2 * EP, TABLETTES[0] - SOCLE - EP
    facade = L - R - 2 * JEU
    return (
        ("Tiroir : trop large pour sa profondeur, à choisir",
         f"La façade fait {cote(facade)} de large et le tiroir ne sort que de {cote(COURSE)} : tiré d'un côté, il se met de travers. Trois façons de faire. "
         "<br><b>Un abattant à la place du tiroir (conseillé).</b> Même façade, même poignée, rien ne change à l'œil. Elle bascule vers l'avant, retenue par "
         f"deux compas, et découvre une tablette de {P - FACADE} de profondeur pour les clés et les gants. Plus rien ne coulisse. En contrepartie, on se sert "
         f"par l'avant, et l'abattant ouvert avance d'environ {cote(HAUT - PLATEAU - TIROIR[0])} dans le passage. "
         f"<br><b>Deux tiroirs côte à côte.</b> L'aspect change : un joint au milieu, dans l'axe des deux portes, et deux poignées. Chaque tiroir fait encore "
         f"environ {cote(facade / 2, 0)} de large pour {cote(COURSE)} de course : mieux, mais toujours plus large que profond. "
         f"<br><b>Un seul tiroir avec un stabilisateur</b>, une barre qui fait avancer les deux côtés ensemble. Même aspect. Hettich en vend pour des caissons "
         f"de 80 à 120 de large (lu en résumé de recherche), mais je n'ai trouvé aucun modèle dont la compatibilité avec {P - FACADE} de profondeur soit écrite. "
         "<br>Le dessin garde le tiroir tant que rien n'est choisi."),
        ("Prise fibre : un devant de coffre qui s'enlève à la main",
         f"Le devant du coffre ({cote(dev_l)} × {cote(dev_h)}) se pose entre les deux côtés, contre un petit tasseau de chaque côté, et tient par deux "
         f"loqueteaux magnétiques. Un trou de doigt de 3 en haut suffit pour le tirer : ni vis ni outil. Dos du meuble découpé derrière tout le "
         f"coffre, et une encoche de 4 au fond de la tablette du dessus pour le câble. Il faut relever la place de la prise avant de percer quoi que ce soit."),
        ("Plinthes : rien à couper au mur",
         f"Le socle est un cadre posé à {cote(SOCLE_X0)} du mur : la plinthe des murs passe derrière lui, et sous le caisson, qui commence à {SOCLE}. "
         "Il porte tout le poids ; il se cale de niveau avant de poser le caisson. À vérifier : la hauteur de la plinthe en place."),
        ("Fixation au mur : seulement contre le basculement",
         "Le poids va au sol par le socle. Un tasseau horizontal, sur toute la longueur du module, se visse au mur juste sous le plateau ; la traverse du haut du "
         "caisson se visse dedans, tiroir ou abattant ouvert, plateau pas encore posé. Le mur est de nature inconnue : percer un trou d'essai, "
         "puis choisir la fixation sur sa fiche. Aucune cheville n'est proposée avant."),
        ("Bout arrondi : des lames debout, coupées à la scie sur table",
         f"{LAMES} lames, fil debout, de {cote(large, 2)} de large dehors, les deux chants coupés à {cote(angle)}°. Collées côte à côte sur trois gabarits, elles "
         f"dessinent le quart de cercle de {R} ; il reste {cote(saillie * 10)} mm à raboter sur chaque arête. Le bout est creux, donc plus léger que le bloc plein "
         "compté dans les Contrôles. Faire d'abord un essai de 20 de haut : l'angle se corrige sur la scie. Sans scie sur table, faire couper les lames par un "
         "menuisier avec cet angle. Vaut pour les deux options en chêne ; la troisième demande du contreplaqué cintré. Méthode : "
         '<a href="https://woodweb.com/knowledge_base/Laying_Up_RadiusCurve_Door_Panels.html">WoodWeb</a>, '
         '<a href="https://www.finewoodworking.com/2025/10/08/krenov-inspired-coopered-wall-cabinet">Fine Woodworking</a> (lues en résumé de recherche).'),
    )


CONCEPTION = _conception()


# ================================================================== les pièces
def fiche():
    """Panneaux du caisson déduits du dessin ; aucun n'est au débit tant que le plan de fabrication n'existe pas."""
    fr, y0, y1, zt = P - FACADE, R + EP, L - EP, TIROIR[0]       # nu du caisson, dedans, dessous du tiroir
    a, b = COFFRE
    ps = [
        Planche("Plinthe", "plinthe", "", (SOCLE_X0, P - RETRAIT), (R, L - RETRAIT), (0, SOCLE), matiere="melamine"),
        Planche("Plinthe", "plinthe de l'arrondi", "", (SOCLE_X0, P - RETRAIT), (RETRAIT, R), (0, SOCLE), matiere="melamine"),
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
CHAUSSURES = dict(x0=MUR - P, x1=MUR, y0=Y0, ya=Y0 + R, yb=Y0 + L, y1=Y0 + L, z1=Z1, haut=HAUT, facade=FACADE, plateau=PLATEAU, socle=SOCLE,
                  retrait=RETRAIT, tablettes=TABLETTES, tiroir=TIROIR, ep_tablette=EP,
                  coffre=dict(y0=Y0 + COFFRE[0], y1=Y0 + COFFRE[1], z0=SOCLE, z1=TABLETTES[0]),
                  modules=[(Y0 + R, Y0 + L)], portes=[(Y0 + R, Y0 + MILIEU), (Y0 + MILIEU, Y0 + L)])
ANGLE = dict(x0=MUR - P, x1=MUR, y0=Y0, y1=Y0 + R, r=R)

_b = POSE.bloc
CORPS = [      # volumes des dessins et des rendus ; le caisson y est plein
    _b("socle", "chaussures_socle", (SOCLE_X0, P - RETRAIT), (R, L - RETRAIT), (0, SOCLE)),
    _b("socle", "chaussures_socle_angle", (SOCLE_X0, P - RETRAIT), (RETRAIT, R), (0, SOCLE), arrondi=R - RETRAIT),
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
