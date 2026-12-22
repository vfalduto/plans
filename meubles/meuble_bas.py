"""Le meuble bas de la salle de bain : tout ce qui est propre au meuble est ici, une seule fois.

Trois joues, un fond et un bas en mélaminé blanc de 18, levés sur des vérins, portent directement un plateau en chêne de 60
au-dessus de la machine. À côté de la machine, un placard à une étagère, deux bacs à linge et une porte découpée en U à
chaque étage pour jeter le linge porte fermée. Rien de fixé au mur.

Dans l'ordre : ① les cotes, avec leur origine ; ② les planches ; ③ panneaux, quincaillerie et prix ; ④ la tenue ;
⑤ les contrôles ; ⑥ les dessins ; ⑦ la découpe et le montage ; ⑧ l'explication ; ⑨ les changements et le document du site.

Changer une cote ici met à jour les plans, l'iso, la 3D, le débit, les achats, les textes et les contrôles, et la pose du
meuble haut, qui lit ce fichier. Les relevés de la pièce sont dans pieces/sdb/piece.py. Guide : docs/meubles.md.

Cotes en cm, repère de la pièce : x vers l'est (le mur du fond), y vers le sud, z depuis le sol. planches() les retourne
dans le repère du moteur (x depuis le mur vers la pièce).
"""
import functools
import math
import re
from dataclasses import dataclass, replace
from html import escape, unescape

from commun.blocs import Achat, a_verifier, chiffres, nombre, note_source, tableau_achats, tete, vue_lecture
from commun.blocs_construction import Colonne, DessinMeuble, Etape, etapes, tableau_debit, vues_plans
from commun.meuble import Charge, Cotes, Meuble, Planche, Porte, Tiroir, chiffrage, debit, evider, pieces
from commun.meuble_controles import NIVEAUX, Alerte, Obstacle, angle_libre, controler
from commun.meuble_pages import vue_3d, vue_controles
from commun.modele import Vue
from meubles import meuble_haut as HAUT
from pieces.sdb import dessin_cotes as DC, iso, piece as P
from pieces.sdb.achats_communs import deux_meubles, note_article, ordre_conseille, prix
from pieces.sdb.archives import FIGEES_COMMUNES

VERSION = "V8.12"
NATURE = "fabriqué"
ETAT = "à construire"


def cm(v):
    return f"{round(v + 1e-9, 1):g}".replace(".", ",")


# ================================================================== ① les cotes
Z_HAUT = HAUT.Z_HAUT                     # dessous du meuble haut
Z_HAUT1 = HAUT.Z_HAUT1                   # dessus du meuble haut
VERSION_HAUT = HAUT.VERSION              # version de la page du meuble haut
LED_X = HAUT.LED.x0                      # profil LED sous le meuble haut

IKEA_BAC = "https://www.ikea.com/fr/fr/p/slibb-panier-a-linge-blanc-70612723/"
IKEA_CHARNIERE = "https://www.ikea.com/fr/fr/p/utrusta-charn-a-amort-integre-cuisine-80524882/"
BLUM_LIMITEUR = "https://ea.blum.com/en/opening-angle-stops-for-110-and-107-hinges/"
VENTE_LIMITEUR = "https://www.aucomptoirdelaquincaillerie.fr/limiteur-douverture-charniere-a14129.html"
AVIS_LIMITEUR = "https://www.amazon.com/gp/customer-reviews/R115KMXFW3SW50"
REPLI_BUTEE = "https://www.castorama.fr/butee-30-x-hauteur-38-mm-caoutchouc-blanc/3454974770761_CAFR.prd"
IKEA_POIGNEE = "https://www.ikea.com/fr/fr/p/billsbro-poignee-blanc-50334303/"

COTES = Cotes()   # COTES(nom, valeur, origine : mesurée, fiche, supposée ou choisie, détail) note la cote et rend sa valeur

# la pièce : valeurs de pieces/sdb/piece.py, notées ici pour les contrôles
COTES("Mur du fond, du nord au sud", P.Y1 - P.Y0, "mesurée", "relevé client ; à remesurer devant et au fond avant de couper le plateau", critique=True)
COTES("Mur de retour nord", P.ALCOVE["nord"], "mesurée", "relevé client")
COTES("Mur de retour sud", P.ALCOVE["sud"], "mesurée", "relevé client")
COTES("Gonds de la porte d'entrée, depuis le mur du fond", P.GONDS, "supposée",
      f"{P.GONDS} sur le relevé client, {P.X1 - P.PORTE_ACCUEIL['x1']} sur le plan de l'appartement : à mesurer, la cote décide de "
      "la place devant la porte du placard", critique=True)
COTES("Largeur de la porte d'entrée", P.PORTE["l"], "supposée",
      f"{P.PORTE['l']} d'après le client (porte standard), {P.PORTE_ACCUEIL['x1'] - P.PORTE_ACCUEIL['x0']} sur le plan de "
      "l'appartement : à mesurer", critique=True)
COTES("Profondeur de la salle de bain", P.SDB["p"], "supposée",
      f"{P.SDB['p']} sur le plan du meuble, {P.P_ACCUEIL} sur le plan de l'appartement : à mesurer", critique=True)
EP_VANTAIL = COTES("Épaisseur du vantail de la porte d'entrée", 4, "supposée", "il s'ouvre du côté opposé au meuble")
H_VANTAIL = COTES("Hauteur de la porte d'entrée", 204, "supposée", "dessinée, pas relevée")
COTES("Machine, largeur", P.MACHINE["l"], "mesurée", "relevé client", critique=True)
COTES("Machine, profondeur", P.MACHINE["p"], "mesurée", "relevé client", critique=True)
COTES("Machine, hauteur", P.MACHINE["h"], "mesurée", "relevé client", critique=True)
COTES("Porte de la machine, angle d'ouverture", "inconnu", "supposée",
      "elle s'ouvre vers le placard : la mesurer avant de percer pour la poignée", critique=True)
COTES("Siphon d'évacuation, hauteur", P.TUYAUX["evacuation_z"], "supposée", "position reprise de la V6.0, à relever", critique=True)
COTES("Arrivée d'eau, hauteur", P.TUYAUX["arrivee_z"], "supposée", "position reprise de la V6.0, à relever", critique=True)
COTES("Robinet d'arrêt, hauteur", P.ROBINET["z"], "supposée", "position de la V5.7, à recaler sur le plateau", critique=True)
COTES("Robinet et tuyaux, depuis le mur nord", P.ROBINET["y"], "mesurée", "41 du mur sud ; elle place l'encoche du plateau", critique=True)
COTES("Dessous du meuble haut", Z_HAUT, "choisie",
      "lu dans meubles/meuble_haut.py ; il dépend du plafond, donc recouper la colonne une fois les deux meubles posés")

# le meuble
EP = COTES("Épaisseur des panneaux", 1.8, "fiche", "tablettes de chêne et de mélaminé de 18")
PROFONDEUR = COTES("Profondeur du plateau", 60, "choisie", "du mur du fond à son bord avant (V5.10, client)")
JEU_ARRIERE = COTES("Jeu derrière le plateau", 0.5, "choisie", "le chêne bouge en largeur avec l'humidité ; joint souple par-dessus")
PLATEAU_P = PROFONDEUR - JEU_ARRIERE      # la planche
Z_DESSUS = COTES("Dessus du plateau", 92, "choisie", "plan de travail, demandé par le client (V8.7)")
JEU_MUR = COTES("Jeu entre le meuble et les murs", 0.3, "choisie", "plateau à recouper à la mesure réelle")
JEU_MACHINE = COTES("Jeu autour de la machine", 1, "choisie", "et sous le plateau : elle vibre sans rien toucher")
JEU_FOND = COTES("Place derrière la machine", 5, "supposée", "coudes des tuyaux, reprise de la V6.2 : à essayer machine en place", critique=True)
TRAIT = COTES("Trait de scie", 0.4, "supposée", "à lire sur la lame")
TAPIS = dict(ep=COTES("Épaisseur du tapis", 1, "fiche", "plaque Noma Rub, fiche Weldom"), l=60, p=54, brut=60, prix=13.50,
             ref="9161504", nom="Plaque anti-vibrations Noma Rub 60 × 60 × 1")
VERIN = dict(n=2, h=COTES("Hauteur des vérins", 2, "choisie", "ils se règlent de 0,9 à 2,5 (fiche)"), d=1.6, cmin=0.9, cmax=2.5,
             perce=0.8, prix=3.59, ref="3419935003173",   # d : embout dessiné, diamètre non indiqué par la fiche
             nom="Vérin 6 pans blanc M6 H. 30 × Ø 8 — Castorama Saint-Loup")
BAC = dict(l=COTES("Bac SLIBB, largeur", 40, "fiche", "fiche IKEA", url=IKEA_BAC), p=COTES("Bac SLIBB, profondeur", 54, "fiche", "fiche IKEA", url=IKEA_BAC),
           h=COTES("Bac SLIBB, hauteur", 25, "fiche", "fiche IKEA", url=IKEA_BAC), litres=38, prix=5.99, ref="706.127.23",
           nom="Panier à linge SLIBB blanc 38 L, 54 × 40 × 25 — IKEA")
CHARNIERE = dict(angle=COTES("Charnières UTRUSTA, ouverture", 110, "fiche", "en degrés, fiche IKEA", url=IKEA_CHARNIERE), prix=10.00,
                 ref="805.248.82", nom="Charnières UTRUSTA 110° amorties, lot de 2 — IKEA")
# clip Blum glissé dans chaque charnière : il arrête la porte avant le mur carrelé (V8.9)
LIMITEUR = dict(n=2, angle=COTES("Limiteur d'ouverture Blum 70T3553, angle", 86, "fiche", "en degrés, blog Blum ; un acheteur a mesuré "
                                 "environ 87", url=BLUM_LIMITEUR), prix=1.19, ref="BLU997",
                nom="Limiteur d'ouverture 86° Blum 70T3553 pour charnière 110° — Au Comptoir de la Quincaillerie, en ligne")
COTES("Limiteur Blum dans la charnière UTRUSTA", "compatible", "supposée", "d'après un acheteur et des vendeurs, ni IKEA ni Blum ne "
      "l'écrivent : l'essayer sur une charnière avant de percer la porte", critique=True, url=AVIS_LIMITEUR)
POIGNEE = dict(L=12, saillie=COTES("Poignée BILLSBRO, saillie", 3, "supposée", "non donnée par la fiche : à mesurer, elle limite l'ouverture",
                                  url=IKEA_POIGNEE), prix=6.00, ref="503.343.03", nom="Poignées BILLSBRO blanc 120 mm, lot de 2 — IKEA")
PRISE = dict(prix=5.59, ref="3414971087187", plaque=COTES("Plaque de prise", 8, "supposée", "de côté, de mémoire : à mesurer"),
             nom="Prise 2P+T affleurante Legrand Dooxie blanc — Castorama Saint-Loup")
BOITE = dict(prix=2.39, ref="3414972954365", d=COTES("Boîte d'encastrement, diamètre", 6.7, "fiche", "tenue dans 18 mm à essayer sur une chute"),
             prof=4, nom="Boîte d'encastrement Ø 67 × 40 Legrand Eco Batibox — Castorama Saint-Loup")

Z_MACH = TAPIS["ep"] + P.MACHINE["h"]     # dessus de la machine, posée sur le tapis
Z_DESSOUS = Z_DESSUS - EP                 # dessous du plateau
PX0, PX1 = P.X1 - PROFONDEUR, P.X1 - JEU_ARRIERE   # plateau
PY0, PY1 = P.Y0 + JEU_MUR, P.Y1 - JEU_MUR # plateau
MX1 = P.X1 - JEU_FOND
MX0 = MX1 - P.MACHINE["p"]                     # façade de la machine
JX0, JX1 = MX0, P.X1 - JEU_MUR            # joues : au nu de la façade, le plateau dépasse de 2 devant
JOUE_P = JX1 - JX0
JZ0 = VERIN["h"]                          # bas des panneaux, hors de l'eau : 2
JOUE_H = Z_DESSOUS - JZ0

# du nord au sud : joue nord, placard, joue du milieu, machine, joue sud
NY0, NY1 = PY0, PY0 + EP
SY1 = PY1
SY0 = SY1 - EP
MY1 = SY0 - JEU_MACHINE
MY0 = MY1 - P.MACHINE["l"]
CY1 = MY0 - JEU_MACHINE
CY0 = CY1 - EP
BAIE = CY0 - NY1                          # largeur intérieure
JEU_SUD = P.Y1 - MY1
JOUES = (("n", NY0, NY1), ("c", CY0, CY1), ("s", SY0, SY1))

# fond : entre les joues nord et milieu, au nu de leur arrière
DX0, DX1 = JX1 - EP, JX1
PROF_LIBRE = DX0 - JX0                    # du plan des joues au fond : 55,9

# bas du placard au ras du bas des joues ; deux étages égaux, du dessus du bas au dessous du plateau
BZ0, BZ1 = JZ0, JZ0 + EP                  # bas : 2 → 3,8
NIV_H = (Z_DESSOUS - BZ1 - EP) / 2        # hauteur de chaque étage : 42,3
EZ0, EZ1 = BZ1 + NIV_H, BZ1 + NIV_H + EP  # étagère : 44,5 → 46,3
ETAGES = (BZ1, EZ1)                       # bas de chaque étage
EX0 = JX0 + 1                             # bas et étagère en retrait de 1 sur le plan des joues
ETAGERE_P = DX0 - EX0                     # 54,9
BAC_MAX = 0.75 * NIV_H                    # 3/4 de l'étage : 31,7
BX0, BX1 = EX0, EX0 + BAC["p"]            # bacs : au nu de l'étagère, 0,9 d'air devant le fond
BAC_DECALE = COTES("Bacs, décalés vers la machine", 2, "choisie", "la porte, arrêtée à 86°, reste devant le bord nord de l'ouverture")
BY0, BY1 = (NY1 + CY0 - BAC["l"]) / 2 + BAC_DECALE, (NY1 + CY0 + BAC["l"]) / 2 + BAC_DECALE

# porte en applique sur les joues nord et milieu, comme un meuble IKEA ; poignée à droite vue de face (au sud), charnières au nord
JEU_PORTE = COTES("Jeu autour de la porte du placard", 0.2, "supposée", "et devant les joues ; charnière à régler, de mémoire")
PORTE_X0 = JX0 - JEU_PORTE - EP           # face avant : 174, au nu du plateau
PORTE_X1 = PORTE_X0 + EP
PORTE_Y0, PORTE_Y1 = NY0 + JEU_PORTE, CY1 - JEU_PORTE
PORTE_Z0, PORTE_Z1 = JZ0, Z_DESSOUS - JEU_PORTE
PORTE_L, PORTE_H = PORTE_Y1 - PORTE_Y0, PORTE_Z1 - PORTE_Z0   # 50,7 × 88
MONTANT = 6                               # bois gardé de chaque côté des découpes
FEN_H = PORTE_Z1 - (ETAGES[1] + BAC_MAX)  # hauteur des découpes, du point le plus bas au bord de la porte : 10
FEN_Y0, FEN_Y1 = PORTE_Y0 + MONTANT, PORTE_Y1 - MONTANT   # 38,7 de large
FEN_L = FEN_Y1 - FEN_Y0
FEN_R = 4                                 # rayon du fond du U : le chant suit, rien n'accroche
FEN_RH = 1.5                              # rayon des angles hauts de la découpe fermée
# (y0, y1, z0, z1) : la découpe du bas reste fermée, celle du haut s'ouvre sur le bord de la porte
FENETRES = ((FEN_Y0, FEN_Y1, ETAGES[0] + BAC_MAX, ETAGES[0] + BAC_MAX + FEN_H), (FEN_Y0, FEN_Y1, ETAGES[1] + BAC_MAX, PORTE_Z1))
CHARN_Z = (12, 70)                        # axes des charnières : la haute reste sous la découpe du haut
CUVETTE = COTES("Cuvette des charnières, diamètre", 3.5, "supposée", "de mémoire : reprendre toutes les cotes de perçage sur la notice "
                "IKEA avant de percer", critique=True)
CUV_RIVE = 4.0                            # de la rive de la porte au bord opposé de la cuvette
AXE_PORTE = COTES("Axe de la porte du placard", "coin avant", "supposée", "une charnière invisible écarte la porte en tournant ; les contrôles "
                  "la font tourner autour de son coin avant, côté mur. À essayer avant de percer : le mur est à "
                  f"{cm(PORTE_Y0 - P.Y0)}", critique=True, url=IKEA_CHARNIERE)
POI_Y = PORTE_Y1 - MONTANT / 2            # axe de la poignée, dans le montant droit
POI_Z0, POI_Z1 = 52, 52 + POIGNEE["L"]    # entre les deux découpes, à portée de main
OUVERTURE = min(CHARNIERE["angle"], LIMITEUR["angle"])   # la porte du placard, arrêtée par ses limiteurs

# colonne : un panneau en diagonale dans l'angle du fond et du mur nord, posé sur le plateau, sous le meuble haut. Chants biseautés à 45°.
COL_H = max(0.5, Z_HAUT - Z_DESSUS - JEU_PORTE)   # 2 mm de moins que l'écart, à recouper à la mesure réelle
COL_L = 18                                # largeur de la face avant, assez pour la boîte Ø 67 derrière
COL_JAMBE = COL_L / math.sqrt(2)          # emprise le long de chaque mur : 12,7
COL_XF, COL_YF = JX1, PY0                 # sommet de l'angle, à 0,3 des murs
COL_A = (COL_XF - COL_JAMBE, COL_YF)      # bout de la face avant côté mur nord
COL_B = (COL_XF, COL_YF + COL_JAMBE)      # bout de la face avant côté mur du fond
_ep_d = EP * math.sqrt(2)                 # épaisseur mesurée le long d'un mur
COL_XY = [COL_A, COL_B, (COL_XF, COL_YF + COL_JAMBE - _ep_d), (COL_XF - COL_JAMBE + _ep_d, COL_YF)]   # coupe du panneau
COL_U = (1 / math.sqrt(2), 1 / math.sqrt(2))     # le long de la face avant
COL_N = (1 / math.sqrt(2), -1 / math.sqrt(2))    # vers l'angle
COL_C = ((COL_A[0] + COL_B[0]) / 2, (COL_A[1] + COL_B[1]) / 2)    # milieu de la face avant
PRISES_Z = (103, 113, 123)                # axes des 3 prises libres (V8.7 : +3 avec le plateau, 7 sous la plaque la plus basse)
PRISE_LED_Z = 146                         # axe du 4e poste, pour le transformateur des LED
COL_TROU = dict(x=230, y=4, d=2)          # passage du câble dans le plateau, caché par la colonne, au-dessus du placard
GOUL = 2                                  # goulotte du câble, et entaille de l'étagère dans l'angle arrière côté nord
ARRIVEE = dict(x=200, z=COTES("Sortie du câble, hauteur", 8, "supposée",   # en bas du mur nord (relevé client)
                              "à relever, avec sa distance au mur du fond, avant de percer la joue nord", critique=True))


def col_pt(t, n=0):
    """Point à t de la largeur de la face avant, à n derrière elle."""
    return (COL_A[0] + t * COL_L * COL_U[0] + n * COL_N[0], COL_A[1] + t * COL_L * COL_U[1] + n * COL_N[1])


COL_VIS_T = (0.38, 0.53, 0.68)            # loin des côtés et des fonds des deux meubles : la place de l'embout de la visseuse
COL_VIS = tuple(col_pt(t, EP / 2) for t in COL_VIS_T)    # vis du bas et du haut, dans le chant du panneau

GONDS_X = P.X1 - P.GONDS
BOUT_NORD = P.X1 - P.ALCOVE["nord"]
BOUT_SUD = P.X1 - P.ALCOVE["sud"]
DEVANT = MX0 - GONDS_X                    # entre la façade de la machine et le vantail ouvert à 90°
DEVANT_PORTE = PORTE_X0 - GONDS_X         # entre la porte du placard fermée et le vantail ouvert à 90°
ANGLE_VANTAIL = math.degrees(math.asin((DEVANT_PORTE - POIGNEE["saillie"]) / (POI_Y - PORTE_Y0)))   # ouverture possible, vantail à 90°
RESTE_NIV = Z_HAUT - Z_DESSUS           # entre le dessus du plateau et le dessous du meuble haut
TX0, TX1 = MX1 + 0.5 - TAPIS["p"], MX1 + 0.5
TY0, TY1 = (MY0 + MY1 - TAPIS["l"]) / 2, (MY0 + MY1 + TAPIS["l"]) / 2
VIS_PANNEAU = 3                           # vis 4 × 40 à chaque bout du fond, du bas et de l'étagère, à travers les joues

# équerres : elles ne portent rien, le plateau pose à plat sur le chant : elles l'empêchent de glisser ou de se lever
EQUERRES = [("Joue nord sous le plateau, côté placard", 2), ("Joue du milieu sous le plateau, côté placard", 2),
            ("Joue sud sous le plateau, côté machine", 2)]
N_EQUERRES = sum(n for _, n in EQUERRES)
EQUERRES_X = (JX0 + 6, JX1 - 6)
VERINS_X = (JX0 + 3, JX1 - 6)             # devant, le plus près possible du bord : le meuble bascule autour d'eux
VIS_BAS_X = (JX0 + 10, (JX0 + JX1) / 2, JX1 - 10)     # vis du bas à travers les joues : à l'écart des vérins
VERNIS = dict(couches=3, rendement=12, pots=[   # Syntilor incolore satiné en phase aqueuse, 12 m²/L par couche (fiche Weldom, 26/10/2026)
    dict(l=0.25, prix=20.90, ref="5703473", nom="Vernis marin Syntilor incolore satiné 0,25 L"),
    dict(l=0.75, prix=37.50, ref="5603010", nom="Vernis marin Syntilor incolore satiné 0,75 L"),
    dict(l=2.5, prix=69.90, ref="1085572", nom="Vernis marin Syntilor Ultra Protect incolore satiné 2,5 L"),
])
COLLE = dict(prix=8.99, ref="5059340615233", nom="Colle MS polymère Volden blanche 290 ml — Castorama Saint-Loup")
CHANT = dict(rouleau=500, prix=9.50, ref="5566191", nom="Bande de chant thermocollante blanc Primo 500 × 2,3 cm")


# ================================================================== ② les planches
@dataclass
class Bloc:
    """Pièce rectangulaire (x0 → x1, y0 → y1, z0 → z1) ; encoche : (x0, x1, y0, y1) découpée dans le dessus ; entailles :
    rectangles (x0, x1, y0, y1) entaillés sur toute l'épaisseur ; fenetres : contours [(y, z)] des découpes de la face avant."""
    role: str
    nom: str
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float
    rep: str = ""
    groupe: str = ""
    encoche: tuple = ()
    entailles: tuple = ()
    fenetres: tuple = ()


@dataclass
class Prisme:
    """Pièce à contour quelconque dans le plan x-y, extrudée de z0 à z1 : pour le dessin."""
    role: str
    nom: str
    xy: list
    z0: float
    z1: float
    groupe: str = ""
    rep: str = ""
    decor: tuple = ()
    x0 = property(lambda p: min(x for x, _ in p.xy))
    x1 = property(lambda p: max(x for x, _ in p.xy))
    y0 = property(lambda p: min(y for _, y in p.xy))
    y1 = property(lambda p: max(y for _, y in p.xy))


def plaque_3d(z):
    d = PRISE["plaque"] / 2
    return [(COL_C[0] + a * d * COL_U[0], COL_C[1] + a * d * COL_U[1], z + b) for a, b in ((-1, -d), (1, -d), (1, d), (-1, d))]


def _arc(cy, cz, r, de, a):
    """Points d'un arc de centre (cy, cz) : de et a en degrés."""
    return [(cy + r * math.cos(math.radians(t)), cz + r * math.sin(math.radians(t))) for t in (de + (a - de) * k / 8 for k in range(9))]


def contour(f, ouverte=False):
    """Contour (y, z) d'une découpe en U : fond arrondi ; ouverte : le haut donne sur le bord de la porte."""
    y0, y1, z0, z1 = f
    bas_ = _arc(y0 + FEN_R, z0 + FEN_R, FEN_R, 180, 270) + _arc(y1 - FEN_R, z0 + FEN_R, FEN_R, 270, 360)
    if ouverte:
        return bas_ + [(y1, z1), (y0, z1)]
    return bas_ + _arc(y1 - FEN_RH, z1 - FEN_RH, FEN_RH, 0, 90) + _arc(y0 + FEN_RH, z1 - FEN_RH, FEN_RH, 90, 180)


def contour_porte():
    """Contour (y, z) de la porte, encoche du haut comprise."""
    y0, y1, _, z1 = FENETRES[1]
    fond = contour(FENETRES[1], True)[:-2]
    return [(PORTE_Y0, PORTE_Z0), (PORTE_Y1, PORTE_Z0), (PORTE_Y1, PORTE_Z1), (y1, z1)] + fond[::-1] + [(y0, z1), (PORTE_Y0, PORTE_Z1)]


def blocs():
    """Le meuble, ses bacs et la machine : chaque pièce une seule fois, dans le repère de la pièce. L'iso les dessine telles
    quelles ; planches() en tire le débit, les achats, la 3D et les contrôles."""
    enc = (P.X1 - P.PASSE["p"], PX1, P.ROBINET["y"] - P.PASSE["l"] / 2, P.ROBINET["y"] + P.PASSE["l"] / 2)
    o = [Bloc("melamine", f"joue_{k}", JX0, JX1, y0, y1, JZ0, Z_DESSOUS, groupe="meuble") for k, y0, y1 in JOUES]
    o += [Bloc("pied", f"verin_{k}{i}", x - VERIN["d"] / 2, x + VERIN["d"] / 2, (y0 + y1 - VERIN["d"]) / 2, (y0 + y1 + VERIN["d"]) / 2, 0, JZ0, groupe="meuble")
          for k, y0, y1 in JOUES for i, x in enumerate(VERINS_X)]
    o.append(Bloc("melamine", "fond", DX0, DX1, NY1, CY0, JZ0, Z_DESSOUS, groupe="meuble"))
    o.append(Bloc("melamine", "bas", EX0, DX0, NY1, CY0, BZ0, BZ1, groupe="meuble"))
    o.append(Bloc("melamine", "etagere", EX0, DX0, NY1, CY0, EZ0, EZ1, groupe="meuble", entailles=((DX0 - GOUL, DX0, NY1, NY1 + GOUL),)))
    for i, e in enumerate(ETAGES):
        o.append(Bloc("sac", f"bac_{i + 1}", BX0, BX1, BY0, BY1, e, e + BAC["h"], groupe="bacs"))
    o.append(Bloc("chene", "plateau", PX0, PX1, PY0, PY1, Z_DESSOUS, Z_DESSUS, groupe="plateau", encoche=enc))
    o.append(Bloc("melamine", "porte", PORTE_X0, PORTE_X1, PORTE_Y0, PORTE_Y1, PORTE_Z0, PORTE_Z1, groupe="porte", fenetres=(contour(FENETRES[0]), contour(FENETRES[1], True))))
    o.append(Bloc("pied", "poignee", PORTE_X0 - POIGNEE["saillie"], PORTE_X0, POI_Y - 0.6, POI_Y + 0.6, POI_Z0, POI_Z1, groupe="porte"))
    zc = Z_DESSUS + COL_H
    o.append(Prisme("melamine", "colonne", COL_XY, Z_DESSUS, zc, groupe="colonne", decor=tuple(("idec", plaque_3d(z)) for z in PRISES_Z + (PRISE_LED_Z,))))
    o.append(Bloc("machine", "lave_linge", MX0, MX1, MY0, MY1, TAPIS["ep"], Z_MACH, groupe="machine"))
    o.append(Bloc("pied", "tapis", TX0, TX1, TY0, TY1, 0, TAPIS["ep"], groupe="machine"))
    return o


# ce que chaque bloc est au débit : repère, pièce, nom, panneau, sens de sa longueur
PIECES = {
    "plateau": ("A", "Plateau, chêne", "plateau", "chene", "y"),
    "joue_n": ("B", "Joue", "joue nord", "T60", "z"),
    "joue_c": ("B", "Joue", "joue du milieu", "T60", "z"),
    "joue_s": ("B", "Joue", "joue sud", "T60", "z"),
    "fond": ("C", "Fond", "fond", "T50", "z"),
    "etagere": ("D", "Étagère", "étagère", "T60", "y"),
    "porte": ("E", "Porte", "porte", "T60", "z"),
    "bas": ("F", "Bas", "bas", "T60", "y"),
    "colonne": ("G", "Colonne, biseautée", "colonne de prises", "T50", "z"),
}
# ce qui ne se coupe pas : nom, matière dessinée
AUTRES = {"poignee": ("poignée", "acier"), "bac_1": ("bac du bas", "melamine"), "bac_2": ("bac du haut", "melamine"),
          "lave_linge": ("machine à laver", "acier"), "tapis": ("tapis", "noir")}
MOBILES = {"porte": "porte", "poignee": "porte", "bac_1": "bac du bas", "bac_2": "bac du haut"}   # ce qui s'ouvre
COL_TRANCHES = 3        # les chants biseautés de la colonne, en marches : elles restent dans le bois


moteur = P.moteur        # du repère de la pièce à celui du moteur


def _planche(b):
    commun = dict(mobile=MOBILES.get(b.nom, ""), groupe="meuble")
    boite = moteur(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1)
    if b.nom.startswith("verin_"):
        return Planche("Vérin", f"vérin {PIECES[f'joue_{b.nom[6]}'][2]} {'avant' if b.nom[7] == '0' else 'arrière'}", "", *boite,
                       matiere="acier", **commun)
    if b.nom in AUTRES:
        nom, matiere = AUTRES[b.nom]
        return Planche(nom.capitalize(), nom, "", *boite, matiere=matiere, **commun)
    rep, piece, nom, panneau, fil = PIECES[b.nom]
    commun |= dict(fil=fil, panneau=panneau, repere=rep)
    if b.nom == "colonne":                                 # décrite droite, puis tournée de 45° dans l'angle
        cx, cy = col_pt(0.5, EP / 2)
        (x0, x1), (y0, y1), z = moteur(cx - COL_L / 2, cx + COL_L / 2, cy - EP / 2, cy + EP / 2, b.z0, b.z1)
        e = EP / COL_TRANCHES
        tranches = tuple(((x0 + k * e, x1 - k * e), (y0 + (k - 1) * e, y0 + k * e), z) for k in range(1, COL_TRANCHES + 1))
        return Planche(piece, nom, "", (x0, x1), (y0, y1), z, angle=45, morceaux=tranches, **commun)
    trous = [moteur(*t, b.z0, b.z1) for t in ((b.encoche,) if b.encoche else ()) + b.entailles]
    if b.nom == "plateau":
        t = COL_TROU
        trous.append(moteur(t["x"] - t["d"] / 2, t["x"] + t["d"] / 2, t["y"] - t["d"] / 2, t["y"] + t["d"] / 2, b.z0, b.z1))
    if b.nom == "porte":                                   # les angles arrondis des découpes sont comptés droits
        trous += [moteur(b.x0, b.x1, *f) for f in FENETRES]
    return Planche(piece, nom, "", *boite, morceaux=evider(boite, trous) if trous else (), **commun)


def planches():
    """Les planches du moteur, dans le repère du mur du fond."""
    return [_planche(b) for b in blocs()]


def mobiles():
    """Ce qui s'ouvre : la porte sur ses charnières au nord (AXE_PORTE), puis les deux bacs, sortis devant le plateau."""
    return [Porte("porte", P.X1 - PORTE_X0, P.Y1 - PORTE_Y0, -1, OUVERTURE)] + [
        Tiroir(nom, round(BX1 - PX0, 1), derriere="porte") for nom in ("bac du bas", "bac du haut")]


# ================================================================== ③ panneaux, quincaillerie, prix
MAGASINS = {"weldom": dict(nom="Weldom", url=""), "casto": dict(nom="Castorama Saint-Loup", url=""), "ikea": dict(nom="IKEA", url=""),
            "comptoir": dict(nom="Au Comptoir de la Quincaillerie", url="")}
# prix en ligne (dates : pieces/sdb/achats_communs.py) ; le mélaminé est celui du meuble haut, stock lu au Weldom
FORMATS = {
    "chene": dict(L=200, l=60, ep=1.8, prix=66.90, stock=None, ref="82025610", mag="weldom", statut="relevé", url=None, matiere="chene",
                  bois=True, court="chêne 18", nom="Tablette chêne lamellé-collé brute FSC 200 × 60 × 18 — Weldom"),
    "T60": dict(L=250, l=60, ep=1.8, prix=16.50, stock=25, ref="9134941", mag="weldom", statut="relevé", url=None, matiere="melamine",
                court="mélaminé blanc, 250 × 60", nom="Tablette mélaminé 250 × 60 × 18 blanc"),
    "T50": dict(L=250, l=50, ep=1.8, prix=13.59, stock=50, ref="9134940", mag="weldom", statut="relevé", url=None, matiere="melamine",
                court="mélaminé blanc, 250 × 50", nom="Tablette mélaminé 250 × 50 × 18 blanc"),
}
PANNEAU_L, PANNEAU_P = FORMATS["chene"]["L"], FORMATS["chene"]["l"]
# le plan de découpe du mélaminé, tablette par tablette ; COUCHEES : les pièces posées en travers (le mélaminé n'a pas de fil)
DECOUPE = (("T60", "BBD"), ("T60", "BEF"), ("T50", "CG"))
COUCHEES = "DF"


def pieces_debit():
    """Une ligne par repère : (repère, pièce, quantité, longueur, largeur)."""
    m = meuble()
    return sorted((d["rep"], d["nom"], d["n"], d["L"], d["l"]) for d in debit(m, pieces(m)))


def decoupe():
    """Les panneaux dans les tablettes : pour chacune, (tablette, [(repère, longueur, largeur)])."""
    cotes = {rep: (lg, la) for rep, _, _, lg, la in pieces_debit()}
    return [(FORMATS[t], [(r, *(cotes[r][::-1] if r in COUCHEES else cotes[r])) for r in reps]) for t, reps in DECOUPE]


def chant_vu():
    """Longueur de chant à plaquer, en cm : avant des joues, tour de la porte, tour des deux découpes, avant du bas et de l'étagère.
    Les angles arrondis sont comptés droits : c'est un peu trop."""
    return 3 * JOUE_H + 2 * (PORTE_H + PORTE_L) + 2 * FEN_H + 2 * (FEN_L + FEN_H) + 2 * BAIE


def rouleaux_chant():
    return math.ceil(chant_vu() * 1.1 / CHANT["rouleau"])     # 10 % de chutes


def pot_vernis():
    """Le plus petit pot qui couvre le plateau ; sinon le plus grand."""
    litres = (2 * (PY1 - PY0) * PLATEAU_P + 2 * (PY1 - PY0 + PLATEAU_P) * EP) / 1e4 * VERNIS["couches"] / VERNIS["rendement"]
    pots = sorted(VERNIS["pots"], key=lambda x: x["l"])
    return next((x for x in pots if x["l"] >= litres), pots[-1])


def quincaillerie():
    """Ce qui s'achète en plus des panneaux, dans l'ordre de la liste."""
    v, prises = pot_vernis(), len(PRISES_Z) + 1
    lignes = [(CHANT, rouleaux_chant(), "weldom"), (CHARNIERE, 1, "ikea"), (LIMITEUR, LIMITEUR["n"], "comptoir"), (POIGNEE, 1, "ikea"), (BAC, 2, "ikea"),
              (PRISE, prises, "casto"), (BOITE, prises, "casto"), (VERIN, VERIN["n"] * len(JOUES), "casto"), (COLLE, 1, "casto"),
              (v, 1, "weldom"), (TAPIS, 1, "weldom"),
              (dict(nom="Lot de 6 équerres galvanisées 50 × 50 × 35", ref="5605252", prix=5.95), math.ceil(N_EQUERRES / 6), "weldom"),
              (dict(nom="Lot de 400 vis Standers 4 × 16", ref="5618694", prix=7.95), 1, "weldom"),
              (dict(nom="Silicone d'étanchéité GEB 593350 blanc 310 ml", ref="95216443", prix=9.00), 1, "weldom")]
    return [dict(poste=a["nom"], ref=a["ref"], mag=mag, q=dict(fixe=q), prix=a["prix"], statut="relevé", url=None, note="")
            for a, q, mag in lignes]


# ================================================================== ④ la tenue et la fiche
E_CHENE = 10e9          # module du chêne, valeur courante de la littérature, non mesurée sur ce panneau
RHO_CHENE = 700         # kg/m³, valeur courante
E_AGGLO = 2.5e9         # module de l'aggloméré, valeur courante, non mesurée
RHO_AGGLO = 650         # kg/m³, valeur courante, non mesurée sur ce panneau
LINGE = 15              # kg sur l'étagère ou le bas : un bac plein, ordre de grandeur


def tenue():
    """Flèches du plateau (100 kg au milieu) et de l'étagère (bac plein), contrainte, masse, marge au basculement vers
    l'avant (100 kg sur le bord du plateau, à vide) : le meuble pivote sur ses vérins avant."""
    b, h, L = PLATEAU_P / 100, EP / 100, (SY0 - CY1) / 100
    i = b * h ** 3 / 12
    p = 100 * 9.81
    fleche = p * L ** 3 / (48 * E_CHENE * i) * 1000
    contrainte = p * L / 4 / (b * h ** 2 / 6) / 1e6
    ie = ETAGERE_P / 100 * h ** 3 / 12
    fleche_e = 5 * LINGE * 9.81 * (BAIE / 100) ** 3 / (384 * E_AGGLO * ie) * 1000
    m = lambda a, c: a / 100 * c / 100 * h * RHO_AGGLO     # noqa: E731
    m_j, m_d, m_e = m(JOUE_H, JOUE_P), m(JOUE_H, BAIE), 2 * m(BAIE, ETAGERE_P)     # m_e : étagère et bas
    m_po = m(PORTE_H, PORTE_L) - 2 * m(FEN_L, FEN_H)
    m_p = (PY1 - PY0) / 100 * b * h * RHO_CHENE
    masse = 3 * m_j + m_d + m_e + m_po + m_p
    pied = VERINS_X[0]
    retenue = (3 * m_j * ((JX0 + JX1) / 2 - pied) + m_d * (DX0 + EP / 2 - pied) + m_e * (EX0 + ETAGERE_P / 2 - pied)
               + m_po * (PORTE_X0 + EP / 2 - pied) + m_p * ((PX0 + PX1) / 2 - pied)) * 9.81 / 100
    return dict(fleche=fleche, contrainte=contrainte, fleche_e=fleche_e, masse=masse, porte=m_po, marge=retenue / (p * (pied - PX0) / 100))


# le plateau est jugé dans propres() : ses deux travées sont inégales, ce que portee ne décrit pas
CHARGES = [Charge("Étagère", LINGE, "un bac plein de linge, ordre de grandeur"),
           Charge("Bas", LINGE, "un bac plein de linge, ordre de grandeur")]


@functools.cache
def meuble():
    return Meuble("Meuble bas", NATURE, planches(), etat=ETAT, mobiles=mobiles(), cotes=COTES, charges=CHARGES, panneaux=FORMATS,
                  quincaillerie=quincaillerie(), magasins=MAGASINS, groupes={"meuble": ("P", "Meuble bas")}, trait=TRAIT)


@functools.cache
def chiffre():
    return chiffrage(meuble())


def articles():
    """La liste d'achats : (nom, référence, quantité, prix unitaire, stock lu)."""
    stocks = {f["ref"]: f["stock"] for f in FORMATS.values()}
    return [(li["poste"], li["ref"], li["q"], li["pu"], stocks.get(li["ref"])) for li in chiffre()["lignes"]]


def total():
    return chiffre()["total"]


# ================================================================== ⑤ les contrôles
def obstacles():
    """Ce qui entoure le meuble, dans le repère du moteur : murs, meuble haut, tuyaux, lavabo, et la porte d'entrée dans ses deux positions."""
    def ici(nom, *b, quand=""):
        return Obstacle(nom, *moteur(*b), quand)
    r, t, z = P.ROBINET["y"], P.TUYAUX, H_VANTAIL
    lx0, ly0, lx1, ly1 = P.LAVABO
    return [
        ici("mur du fond", P.X1, P.X1 + 10, -10, P.Y1 + 10, 0, P.H),
        ici("mur nord", GONDS_X, P.X1, -10, P.Y0, 0, P.H),
        ici("mur sud", BOUT_SUD, P.X1, P.Y1, P.Y1 + 10, 0, P.H),
        ici("sol", 0, P.X1, 0, P.Y1, -10, 0),
        ici("lavabo", lx0, lx1, ly0, ly1, 0, P.H),
        ici("tuyaux de la machine", *t["zone"]),
        ici("arrivée du robinet", P.X1 - 2, P.X1, r - 1, r + 1, t["arrivee_z"], P.ROBINET["z"]),
        ici("meuble haut", P.X1 - 45, P.X1, P.Y0, P.Y1, Z_HAUT, Z_HAUT1),
        ici("porte d'entrée fermée", P.PORTE["x0"], GONDS_X, P.Y0 - EP_VANTAIL, P.Y0, 0, z, quand="porte d'entrée fermée"),
        ici("vantail de la porte d'entrée", GONDS_X - EP_VANTAIL, GONDS_X, P.Y0, P.PORTE["l"], 0, z, quand="porte d'entrée ouverte à 90°"),
    ]


def propres():
    """Les contrôles de ce meuble, en plus de ceux du moteur."""
    def juge(bon, titre, mauvais, detail, niveau="bloquant"):
        return Alerte("ok" if bon else niveau, titre if bon else mauvais, detail)
    air, marge = Z_DESSOUS - Z_MACH, tenue()["marge"]
    sortie = [
        juge(air >= JEU_MACHINE, f"Machine : {cm(air)} d'air sous le plateau", f"Machine : {cm(air)} d'air sous le plateau, il en faut {cm(JEU_MACHINE)}",
             f"Dessus de la machine à {cm(Z_MACH)}, tapis compris ; dessous du plateau à {cm(Z_DESSOUS)}. Elle vibre : rien ne doit la toucher."),
        juge(JEU_FOND >= P.TUYAUX["saillie_max"], "Tuyaux : ils passent derrière la machine", "Tuyaux : pas assez de place derrière la machine",
             f"{cm(JEU_FOND)} derrière elle, {cm(P.TUYAUX['saillie_max'])} comptés pour les coudes. À essayer machine en place."),
        juge(BAC["h"] <= BAC_MAX, "Bacs : plus bas que les découpes de la porte", "Bacs : plus hauts que les découpes de la porte",
             f"{cm(BAC['h'])} de haut pour {cm(BAC_MAX)} au plus : le linge tombe dans le bac, porte fermée."),
        juge(VERIN["cmin"] <= VERIN["h"] <= VERIN["cmax"], "Vérins : hauteur dans leur réglage", "Vérins : hauteur hors de leur réglage",
             f"{cm(VERIN['h'])} dessinés, réglage de {cm(VERIN['cmin'])} à {cm(VERIN['cmax'])}."),
        juge(marge >= 1.5, "Le meuble ne bascule pas vers l'avant", "Le meuble bascule vers l'avant" if marge < 1 else "Basculement vers l'avant : marge faible",
             f"Marge de × {cm(marge)} avec 100 kg posés sur le bord du plateau, meuble vide et sans fixation au mur, compté depuis les vérins avant.",
             "bloquant" if marge < 1 else "verifier"),
    ]
    ecart = min(abs(v - x) for v in VIS_BAS_X for x in VERINS_X)
    sortie.append(juge(ecart >= 1.5, "Vis du bas : à l'écart des vérins", "Vis du bas : une vis tombe dans le trou d'un vérin",
                       f"{cm(ecart)} au plus près, entre les axes ; le trou du vérin monte de 3 dans la joue."))
    # l'embout de la visseuse : du bord de la vis aux côtés et aux fonds des deux meubles
    libre = min(min(y - NY1, DX0 - x, y - (HAUT.CH["y0"] + HAUT.TH), HAUT.CH["x1"] - HAUT.TH - x) for x, y in COL_VIS)
    sortie.append(juge(libre >= 1.5, "Colonne : ses vis s'atteignent à la visseuse", "Colonne : une vis est trop près d'un côté",
                       f"{cm(libre)} au moins entre l'axe d'une vis et le panneau voisin."))
    a = math.radians(OUVERTURE)                      # le bout de la porte ouverte, face intérieure
    jeu = BY0 - (PORTE_Y0 + PORTE_L * math.cos(a) + EP * math.sin(a))
    sortie.append(juge(jeu >= 0.5, f"Bacs : {cm(jeu)} de jeu contre la porte ouverte", "Bacs : ils frottent contre la porte ouverte",
                       f"Porte arrêtée à {OUVERTURE}°, bacs à {cm(BY0 - NY1)} de la joue nord. La charnière réelle écarte un peu la porte.", "verifier"))
    # la porte sans ses limiteurs, contre ce qui ne bouge pas : ils doivent l'arrêter avant, avec de la marge
    seule = [replace(x, angle=CHARNIERE["angle"]) if isinstance(x, Porte) else x for x in mobiles()]
    mur = angle_libre(replace(meuble(), mobiles=seule), "porte", [o for o in obstacles() if not o.quand])
    sortie.append(juge(mur - OUVERTURE >= 3, f"Porte : ses limiteurs l'arrêtent à {OUVERTURE}°, avant le mur", "Porte : elle touche le mur, ou presque",
                       f"Sans eux, elle le toucherait vers {mur}°. Un limiteur dans chaque charnière, jamais dans une seule.", "verifier"))
    portee, fl = SY0 - CY1, tenue()["fleche"] / 10
    sortie.append(juge(fl <= portee / 300, f"Plateau : fléchit de {cm(fl * 10)} mm sous 100 kg", f"Plateau : trop souple, {cm(fl * 10)} mm sous 100 kg",
                       f"100 kg au milieu de la portée de {cm(portee)}, au-dessus de la machine, soit l/{portee / fl:.0f}. Charge passagère : "
                       "le fluage n'est pas compté."))
    d = PRISE["plaque"] / 2
    postes = sorted(PRISES_Z + (PRISE_LED_Z,))
    bon = postes[0] - d >= Z_DESSUS and postes[-1] + d <= Z_DESSUS + COL_H and all(b - a >= PRISE["plaque"] for a, b in zip(postes, postes[1:]))
    sortie.append(juge(bon, "Prises : les plaques tiennent sur la colonne", "Prises : une plaque sort de la colonne ou en touche une autre",
                       f"Plaques de {cm(PRISE['plaque'])}, colonne de {cm(Z_DESSUS)} à {cm(Z_DESSUS + COL_H)} du sol."))
    longs = [f"tablette {k + 1} : {cm(lg)} sur {f['L']}" for k, (f, ps) in enumerate(decoupe())
             if (lg := sum(x for _, x, _ in ps) + TRAIT * (len(ps) - 1)) > f["L"] or any(la > f["l"] for _, _, la in ps)]
    compte = {r: sum(reps.count(r) for _, reps in DECOUPE) for r, *_ in pieces_debit() if r != "A"}
    oublis = [r for r, _, n, _, _ in pieces_debit() if r != "A" and compte[r] != n]
    achetees = {li["ref"]: li["q"] for li in chiffre()["lignes"]}
    faux = [f["court"] for c, f in FORMATS.items() if c != "chene" and achetees.get(f["ref"], 0) != sum(t == c for t, _ in DECOUPE)]
    sortie.append(juge(not (longs or oublis or faux), "Plan de découpe : tout tient, trait de scie compris", "Plan de découpe à refaire",
                       "Trois tablettes de mélaminé, comme dans la liste d'achats." if not (longs or oublis or faux) else
                       "Ne tient plus ou ne correspond plus aux achats : " + ", ".join(longs + [f"repère {r}" for r in oublis] + faux) + "."))
    return sortie


def alertes():
    return sorted(controler(meuble(), obstacles(), chiffre()) + propres(), key=lambda a: list(NIVEAUX).index(a.niveau))


# ================================================================== ⑥ les dessins
# texte alternatif d'origine de chaque dessin (aria-label de l'ancienne page)
ARIA = {
    "elevation": "Élévation de l'alcôve vue depuis la salle de bain",
    "iso": "Meuble bas dans l'alcôve, porte fermée",
    "iso-ouvert": "Meuble bas sans la porte",
    "eclate": "Vue éclatée",
    "plan": "Plan de l'alcôve avec le meuble, les portes et la machine",
    "coupe": "Coupe par la machine, le mur du fond à droite",
    "placard": "Coupe par le placard, le mur du fond à droite",
    "porte": "Porte du placard vue de face",
    "joue": "Joue vue de côté",
    "colonne": "Colonne de prises vue de face",
    "colonne-dessus": "Colonne vue de dessus, dans l'angle",
}


def rect(x0, y0, x1, y1, cls):
    return f'<rect class="{cls}" x="{DC.f(x0)}" y="{DC.f(y0)}" width="{DC.f(x1 - x0)}" height="{DC.f(y1 - y0)}"/>'


def trait(x0, y0, x1, y1, cls):
    return f'<line class="{cls}" x1="{DC.f(x0)}" y1="{DC.f(y0)}" x2="{DC.f(x1)}" y2="{DC.f(y1)}"/>'


def fil(pts):
    """Tracé ouvert, sans fermer le contour."""
    return '<polyline class="ofil" points="' + " ".join(f"{DC.f(a)},{DC.f(b)}" for a, b in pts) + '"/>'


def poly_yz(pts, cls):
    return DC.poly([(y, -z) for y, z in pts], cls)


# ------------------------------------------------------------------ plan
def vue_plan(label=ARIA["plan"]):
    x_g, ep = 78, 4
    y_sud = P.SDB["p"]
    px0, px1 = P.PORTE["x0"], P.PORTE["x1"]
    lx0, ly0, lx1, ly1 = P.LAVABO
    px_, py_ = PORTE_X1, PORTE_Y0 + 0.5                # pivot approché de la porte du placard
    a = math.radians(OUVERTURE)
    ox, oy = px_ - PORTE_L * math.sin(a), py_ + PORTE_L * math.cos(a)
    o = [rect(x_g, -ep, px0, P.Y0, "omur"), rect(px1, -ep, P.X1 + ep, P.Y0, "omur"),
         rect(P.X1, -ep, P.X1 + ep, y_sud + ep, "omur"),
         rect(BOUT_SUD, P.Y1, P.X1, y_sud, "omasse"),
         rect(x_g, y_sud, P.X1 + ep, y_sud + ep, "omur"),
         rect(lx0, ly0, lx1, ly1, "oequip"), DC.text((lx0 + lx1) / 2, (ly0 + ly1) / 2 + 1, "Lavabo", "lt", "middle"),
         rect(JX0, NY1, DX0, CY0, "olibre"),
         rect(BX0, BY0, BX1, BY1, "omet"),
         DC.text((BX0 + BX1) / 2, (BY0 + BY1) / 2 - 1, "Bacs", "lt", "middle"),
         DC.text((BX0 + BX1) / 2, (BY0 + BY1) / 2 + 2.4, f'{BAC["p"]} × {BAC["l"]}', "ct", "middle"),
         rect(TX0, TY0, TX1, TY1, "omet"),
         rect(MX0, MY0, MX1, MY1, "omach"),
         DC.text((MX0 + MX1) / 2, (MY0 + MY1) / 2 - 1, "Machine", "lt", "middle"),
         DC.text((MX0 + MX1) / 2, (MY0 + MY1) / 2 + 2.4, f'{cm(P.MACHINE["l"])} × {cm(P.MACHINE["p"])}', "ct", "middle"),
         trait(GONDS_X, P.Y0, GONDS_X, P.PORTE["l"], "ovant"),
         f'<path class="oswing" d="M {px0} {P.Y0} A {P.PORTE["l"]} {P.PORTE["l"]} 0 0 0 {GONDS_X} {P.PORTE["l"]}"/>',
         DC.text(GONDS_X - 3, 66, "Porte d'entrée à 90°", "lt", "end"),
         trait(px_, py_, ox, oy, "ovant"),
         f'<path class="oswing" d="M {DC.f(PORTE_X0)} {DC.f(PORTE_Y1)} A {DC.f(PORTE_L)} {DC.f(PORTE_L)} 0 0 1 {DC.f(ox)} {DC.f(oy)}"/>',
         DC.text(ox + 1, oy + 4, "Porte du placard ouverte", "lt", "start")]
    for _, y0, y1 in JOUES:
        o.append(rect(JX0, y0, JX1, y1, "omel cut"))
    o.append(rect(DX0, NY1, DX1, CY0, "omel cut"))
    o.append(rect(PORTE_X0, PORTE_Y0, PORTE_X1, PORTE_Y1, "omel cut"))
    o.append(rect(PORTE_X0 - POIGNEE["saillie"], POI_Y - 0.6, PORTE_X0, POI_Y + 0.6, "opoi"))
    o.append(rect(PX0, PY0, PX1, PY1, "oplanl"))
    o += [DC.poly(COL_XY, "omel cut"), DC.etiquette(COL_C[0], COL_C[1], COL_C[0] - 10, COL_C[1] + 7, "Colonne", "end")]
    o += [DC.text(PX0 - 1.5, 112, "Plateau", "lt", "end"),
          DC.cote_h(px0, px1, -9, f'{P.PORTE["l"]} porte'), DC.cote_h(px1, P.X1, -9, f"{P.GONDS} gonds"),
          DC.cote_h(BOUT_NORD, P.X1, -15, f'{P.ALCOVE["nord"]} mur nord', ext=-4),
          DC.cote_v(NY1, CY0, P.X1 + 10, ext=P.X1 + ep), DC.cote_v(MY0, MY1, P.X1 + 10, ext=P.X1 + ep),
          DC.cote_v(PY0, PY1, P.X1 + 18, f"{cm(PY1 - PY0)} plateau", ext=P.X1 + ep),
          DC.cote_v(P.Y0, P.Y1, P.X1 + 26, f"{cm(P.Y1 - P.Y0)} fond", ext=P.X1 + ep),
          DC.cote_h(MX0, MX1, P.Y1 + 8, ext=MY1), DC.cote_h(MX1, P.X1, P.Y1 + 8, ext=MY1, place="droite"),
          DC.cote_h(PX0, PX1, P.Y1 + 18, f"{cm(PLATEAU_P)} plateau"),
          DC.cote_h(BOUT_SUD, P.X1, P.Y1 + 28, f'{P.ALCOVE["sud"]} mur sud'),
          DC.cote_h(GONDS_X, MX0, 80, ext=None)]
    return DC.svg(x_g - 2, -20, P.X1 + 32, y_sud + ep + 2, o, label)


# ------------------------------------------------------------------ élévation vue depuis la salle de bain
def vue_face(label=ARIA["elevation"]):
    ep, r = 4, P.ROBINET
    t = P.TUYAUX
    o = [rect(P.Y0 - ep, -P.H - ep, P.Y0, ep, "omur"), rect(P.Y1, -P.H - ep, P.Y1 + ep, ep, "omur"),
         rect(P.Y0, -P.H - ep, P.Y1, -P.H, "omur"), rect(P.Y0, 0, P.Y1, ep, "omur"),
         trait(P.Y0, -P.CARRELAGE, P.Y1, -P.CARRELAGE, "ocarr"),
         rect(P.Y0 + 0.5, -Z_HAUT1, P.Y1 - 0.5, -Z_HAUT, "oequip"),
         DC.text((P.Y0 + P.Y1) / 2, -(Z_HAUT + Z_HAUT1) / 2, "Meuble haut", "lt", "middle"),
         rect(MY0, -Z_MACH, MY1, -TAPIS["ep"], "omach"), rect(TY0, -TAPIS["ep"], TY1, 0, "omet"),
         DC.text((MY0 + MY1) / 2, -Z_MACH / 2 - 8, "Machine", "lt", "middle"),
         f'<circle class="ocache" cx="{r["y"]}" cy="{-t["evacuation_z"]}" r="3"/>',
         f'<line class="ocache" x1="{r["y"]}" y1="{-t["arrivee_z"]}" x2="{r["y"]}" y2="{-r["z"]}"/>',
         f'<circle class="ovanne" cx="{r["y"]}" cy="{-r["z"]}" r="1.2"/>',
         DC.etiquette(r["y"], -r["z"], r["y"] + 8, -r["z"] - 4, f'Robinet à {r["z"]}')]
    for _, y0, y1 in JOUES:
        o.append(rect(y0, -Z_DESSOUS, y1, -JZ0, "omel cut"))
        o.append(rect((y0 + y1 - VERIN["d"]) / 2, -JZ0, (y0 + y1 + VERIN["d"]) / 2, 0, "omet"))
    o += [poly_yz(contour(FENETRES[1], True), "otrou"), poly_yz(contour_porte(), "omel"), poly_yz(contour(FENETRES[0]), "otrou")]
    o += [rect(NY1, -EZ1, CY0, -EZ0, "ocache"), rect(NY1, -BZ1, CY0, -BZ0, "ocache")]
    o += [rect(BY0, -(e + BAC["h"]), BY1, -e, "ocache") for e in ETAGES]
    o.append(rect(POI_Y - 0.6, -POI_Z1, POI_Y + 0.6, -POI_Z0, "opoi"))
    o.append(rect(PY0, -Z_DESSUS, PY1, -Z_DESSOUS, "oplan cut"))
    o += [rect(COL_YF, -(Z_DESSUS + COL_H), COL_B[1], -Z_DESSUS, "omel"), DC.etiquette(COL_B[1], -125, COL_B[1] + 10, -130, "Colonne")]
    o += [DC.cote_h(PORTE_Y0, PORTE_Y1, 11, ext=ep), DC.cote_h(MY0, MY1, 11, ext=ep),
          DC.cote_h(P.Y0, P.Y1, 18, f"{cm(P.Y1 - P.Y0)} fond", ext=ep),
          DC.niveaux([(Z_MACH, f"{cm(Z_MACH)} machine", P.Y0), (Z_DESSUS, f"{cm(Z_DESSUS)} plateau", P.Y0), (Z_HAUT, None, P.Y0),
                      (P.CARRELAGE, f"{P.CARRELAGE} carrelage", P.Y0), (P.H, f"{P.H} plafond", P.Y0)], P.Y0 - ep - 3),
          DC.cote_v(-Z_HAUT, -Z_DESSUS, P.Y1 - 0.6)]
    return DC.svg(-34, -P.H - ep - 2, P.Y1 + ep + 2, 22, o, label)


# ------------------------------------------------------------------ porte vue de face
def vue_porte(label=ARIA["porte"]):
    y0, y1 = PORTE_Y0, PORTE_Y1
    o = [trait(y0 - 6, 0, y1 + 6, 0, "ocarr"), poly_yz(contour_porte(), "omel"), poly_yz(contour(FENETRES[0]), "otrou")]
    for z in CHARN_Z:
        o.append(f'<circle class="ocache" cx="{DC.f(y0 + CUV_RIVE - CUVETTE / 2)}" cy="{DC.f(-z)}" r="{CUVETTE / 2}"/>')
    o += [rect(POI_Y - 0.6, -POI_Z1, POI_Y + 0.6, -POI_Z0, "opoi"),
                    DC.etiquette(y0 + CUV_RIVE - CUVETTE / 2, -CHARN_Z[0], y0 + 12, -CHARN_Z[0] - 5, "Charnière"),
          DC.etiquette(POI_Y, -(POI_Z0 + POI_Z1) / 2, y1 - 16, -(POI_Z0 + POI_Z1) / 2 - 5, "Poignée", "end"),
          DC.cote_h(y0, FEN_Y0, 6, ext=0, place="gauche"), DC.cote_h(FEN_Y0, FEN_Y1, 6, ext=0), DC.cote_h(FEN_Y1, y1, 6, ext=0, place="droite"),
          DC.cote_h(y0, y1, 13, ext=0),
          DC.cote_v(-PORTE_Z1, -PORTE_Z0, y0 - 12),
          DC.niveaux([(FENETRES[0][2], cm(FENETRES[0][2]), y1), (FENETRES[0][3], cm(FENETRES[0][3]), y1), (FENETRES[1][2], cm(FENETRES[1][2]), y1), (PORTE_Z1, cm(PORTE_Z1), y1)], y1 + 3, droite=True)]
    return DC.svg(y0 - 20, -PORTE_Z1 - 4, y1 + 22, 19, o, label)


# ------------------------------------------------------------------ coupe par le placard
def vue_placard(label=ARIA["placard"]):
    ep = 4
    z_f = [PORTE_Z0, FENETRES[0][2], FENETRES[0][3], FENETRES[1][2]]        # bois de la porte : sous chaque découpe
    o = [rect(P.X1, -Z_DESSUS - 6, P.X1 + ep, ep, "omur"), rect(PX0 - 14, 0, P.X1, ep, "omur"),
         rect(JX0, -Z_DESSOUS, JX1, -JZ0, "omel"),
         rect(EX0, -EZ1, DX0, -EZ0, "omel cut"), rect(EX0, -BZ1, DX0, -BZ0, "omel cut"), rect(DX0, -Z_DESSOUS, DX1, -JZ0, "omel cut"),
         rect(PX0, -Z_DESSUS, PX1, -Z_DESSOUS, "oplan cut")]
    for a, b in zip(z_f[::2], z_f[1::2]):
        o.append(rect(PORTE_X0, -b, PORTE_X1, -a, "omel cut"))
    o.append(rect(PORTE_X0 - POIGNEE["saillie"], -POI_Z1, PORTE_X0, -POI_Z0, "opoi"))
    for i, e in enumerate(ETAGES):
        o += [rect(BX0, -(e + BAC["h"]), BX1, -e, "olibre"),
              DC.text((BX0 + BX1) / 2, -e - BAC["h"] / 2 + 1, f'Bac {i + 1}', "lt", "middle"),
              trait(PORTE_X0, -(e + BAC_MAX), JX1, -(e + BAC_MAX), "otq"),
              DC.cote_v(-(e + BAC["h"]), -e, BX1 - 4, cm(BAC["h"]))]
    xg = DX0 - GOUL / 2
    o += [fil([(ARRIVEE["x"], -ARRIVEE["z"]), (xg, -ARRIVEE["z"]), (xg, -Z_DESSUS)]),
          DC.etiquette(ARRIVEE["x"], -ARRIVEE["z"], ARRIVEE["x"] - 3, -ARRIVEE["z"], "Sortie du câble", "end")]
    o += [DC.cote_h(JX0, DX0, 11, cm(PROF_LIBRE), ext=ep), DC.cote_h(PX0, PX1, 18, f"{cm(PLATEAU_P)} plateau", ext=ep),
          DC.niveaux([(BZ1, f"{cm(BZ1)} bas", P.X1), (ETAGES[0] + BAC_MAX, f"{cm(ETAGES[0] + BAC_MAX)} 3/4", P.X1), (EZ0, f"{cm(EZ0)} étagère", P.X1), (EZ1, f"{cm(EZ1)}", P.X1),
                      (EZ1 + BAC_MAX, f"{cm(EZ1 + BAC_MAX)} 3/4", P.X1), (Z_DESSOUS, f"{cm(Z_DESSOUS)} plateau", P.X1)], P.X1 + ep + 3, droite=True)]
    return DC.svg(PX0 - 16, -Z_DESSUS - 8, P.X1 + ep + 28, 22, o, label)


# ------------------------------------------------------------------ colonne vue de face
def vue_colonne(label=ARIA["colonne"]):
    d = PRISE["plaque"] / 2
    zc = Z_DESSUS + COL_H
    u0, u1 = 0, COL_L
    uc = COL_L / 2
    o = [rect(u0 - 10, -Z_HAUT - 6, u1 + 10, -Z_HAUT, "oequip"), DC.text(uc, -Z_HAUT - 2, "Meuble haut", "lt", "middle"),
         rect(u0 - 10, -Z_DESSUS, u1 + 10, -Z_DESSOUS, "oplan cut"),
         rect(u0, -zc, u1, -Z_DESSUS, "omel")]
    for z in PRISES_Z + (PRISE_LED_Z,):
        o += [rect(uc - d, -z - d, uc + d, -z + d, "omel"), f'<circle class="ocache" cx="{DC.f(uc)}" cy="{DC.f(-z)}" r="2"/>']
    o += [fil([(uc, -PRISE_LED_Z), (uc, -PRISE_LED_Z - d - 1), (u0 + 1, -PRISE_LED_Z - d - 1), (u0 + 1, -Z_HAUT + 0.6), (u0 - 10, -Z_HAUT + 0.6)]),
          DC.etiquette(u0 + 1, -PRISE_LED_Z - 7, u0 - 8, -PRISE_LED_Z - 3, "Fil des LED", "end"),
          fil([(uc + 3, -Z_DESSOUS + 8), (uc + 3, -PRISES_Z[0])]),
          DC.etiquette(uc + 3, -Z_DESSOUS + 5, u0 - 8, -Z_DESSOUS + 5, "Alimentation", "end"),
          DC.cote_h(u0, u1, -Z_DESSOUS + 14, cm(COL_L), ext=-Z_DESSUS),
          DC.cote_v(-zc, -Z_DESSUS, u0 - 14, cm(COL_H)),
          DC.niveaux([(z, cm(z), u1) for z in (Z_DESSUS,) + PRISES_Z + (PRISE_LED_Z, Z_HAUT)], u1 + 13, droite=True)]
    return DC.svg(u0 - 34, -Z_HAUT - 8, u1 + 28, -Z_DESSOUS + 20, o, label)


def vue_colonne_dessus(label=ARIA["colonne-dessus"]):
    x_m, y_m = P.X1 + 3, COL_B[1] + 5
    b0, b1 = col_pt(0.5 - BOITE["d"] / 2 / COL_L), col_pt(0.5 + BOITE["d"] / 2 / COL_L)
    n = BOITE["prof"]
    boite = [b0, b1, (b1[0] + n * COL_N[0], b1[1] + n * COL_N[1]), (b0[0] + n * COL_N[0], b0[1] + n * COL_N[1])]
    p = PRISE["plaque"] / 2 / COL_L
    o = [rect(COL_A[0] - 5, -3, x_m, P.Y0, "omur"), rect(P.X1, P.Y0, x_m, y_m, "omur"),
         DC.poly(COL_XY, "omel cut"), DC.poly(boite, "ocache"),
         trait(*col_pt(0.5 - p), *col_pt(0.5 + p), "ovant"),
         f'<circle class="pt" cx="{DC.f(COL_TROU["x"])}" cy="{DC.f(COL_TROU["y"])}" r="{COL_TROU["d"] / 2}"/>',
         DC.text(COL_C[0] - 5, COL_C[1] + 3, "Prises", "lt", "end"),
         DC.cote_h(COL_A[0], P.X1 - JEU_MUR, y_m + 2, cm(COL_JAMBE), ext=None),
         DC.cote_v(P.Y0 + JEU_MUR, COL_B[1], COL_A[0] - 14, cm(COL_JAMBE), ext=None)]
    return DC.svg(COL_A[0] - 28, -6, x_m + 28, y_m + 8, o, label)


# ------------------------------------------------------------------ joue vue de côté
def vue_joue(label=ARIA["joue"]):
    ep = 4
    o = [rect(P.X1, -Z_DESSUS - 6, P.X1 + ep, ep, "omur"), rect(PX0 - 6, 0, P.X1, ep, "omur"),
         rect(JX0, -Z_DESSOUS, JX1, -JZ0, "omel"),
         rect(PX0, -Z_DESSUS, PX1, -Z_DESSOUS, "oplan cut"),
         rect(VERINS_X[0] - VERIN["d"] / 2, -JZ0, VERINS_X[0] + VERIN["d"] / 2, 0, "omet"),
         rect(VERINS_X[1] - VERIN["d"] / 2, -JZ0, VERINS_X[1] + VERIN["d"] / 2, 0, "omet"),
         DC.text((JX0 + JX1) / 2, -Z_DESSOUS / 2, f"Joue {cm(JOUE_H)} × {cm(JOUE_P)}", "lt", "middle"),
         DC.etiquette(VERINS_X[0], -1, VERINS_X[0] + 7, -12, "Vérin"),
         DC.cote_h(PX0, JX0, 11, ext=ep, place="gauche"), DC.cote_h(JX0, JX1, 11, ext=ep),
         DC.cote_h(PX0, PX1, 18, f"{cm(PLATEAU_P)} plateau", ext=ep),
         DC.cote_v(-Z_DESSOUS, -JZ0, JX0 - 3, cm(JOUE_H)),
         DC.niveaux([(Z_DESSOUS, f"{cm(Z_DESSOUS)} dessous", P.X1), (Z_DESSUS, f"{cm(Z_DESSUS)} dessus", P.X1)],
                    P.X1 + ep + 3, droite=True)]
    for x in EQUERRES_X:      # équerres sous le plateau
        o.append(rect(x - 1.75, -Z_DESSOUS, x + 1.75, -Z_DESSOUS + 5, "omet"))
    return DC.svg(PX0 - 16, -Z_DESSUS - 8, P.X1 + ep + 28, 22, o, label)


# ------------------------------------------------------------------ coupe par la machine
def vue_coupe(label=ARIA["coupe"]):
    ep, r, t = 4, P.ROBINET, P.TUYAUX
    hx0 = P.X1 - 45
    x_g = GONDS_X - 12
    o = [rect(P.X1, -P.H - ep, P.X1 + ep, ep, "omur"), rect(x_g, -P.H - ep, P.X1, -P.H, "omur"),
         rect(x_g, 0, P.X1, ep, "omur"),
         trait(P.X1, -P.CARRELAGE, P.X1 + ep, -P.CARRELAGE, "ocarr"),
         trait(GONDS_X, 0, GONDS_X, -H_VANTAIL, "ovant"), DC.text(GONDS_X - 1.5, -196, "Vantail", "lt", "end"),
         rect(hx0, -Z_HAUT1, P.X1, -Z_HAUT, "oequip"),
         DC.text((hx0 + P.X1) / 2, -(Z_HAUT + Z_HAUT1) / 2, "Meuble haut", "lt", "middle"),
         rect(TX0, -TAPIS["ep"], TX1, 0, "omet"),
         rect(MX0, -Z_MACH, MX1, -TAPIS["ep"], "omach cut"),
         DC.text((MX0 + MX1) / 2, -Z_MACH / 2, "Machine", "lt", "middle"),
         rect(PX0, -Z_DESSUS, PX1, -Z_DESSOUS, "oplan cut"),
         rect(P.X1 - 4, -t["evacuation_z"] - 3, P.X1, -t["evacuation_z"] + 3, "otuy"),
         trait(P.X1 - 1, -t["arrivee_z"], P.X1 - 1, -r["z"], "ocache"),
         f'<circle class="ovanne" cx="{P.X1 - 1}" cy="{-r["z"]}" r="1.2"/>',
         DC.cote_h(GONDS_X, MX0, 11, ext=ep), DC.cote_h(MX0, MX1, 11, ext=ep), DC.cote_h(MX1, P.X1, 11, ext=ep),
         DC.cote_h(GONDS_X, P.X1, 18, f"{P.GONDS} gonds", ext=ep),
         DC.niveaux([(t["evacuation_z"], f'{t["evacuation_z"]} siphon', P.X1), (t["arrivee_z"], f'{t["arrivee_z"]} arrivée', P.X1),
                     (Z_DESSUS, f"{cm(Z_DESSUS)} plateau", P.X1), (r["z"], f'{r["z"]} robinet', P.X1), (Z_HAUT, None, P.X1),
                     (P.CARRELAGE, f"{P.CARRELAGE} carrelage", P.X1), (P.H, f"{P.H} plafond", P.X1)],
                    P.X1 + ep + 3, droite=True)]
    return DC.svg(x_g - 8, -P.H - ep - 2, P.X1 + ep + 26, 22, o, label)


# ------------------------------------------------------------------ vues iso
def iso_ferme(label=ARIA["iso"]):
    return iso.dessin(blocs(), murs=True, reperes=False, carrelage=P.CARRELAGE, titre=label)


def iso_ouvert(label=ARIA["iso-ouvert"]):
    return iso.dessin([b for b in blocs() if b.groupe != "porte"], murs=True, reperes=False, carrelage=P.CARRELAGE,
                      titre=label)


def eclate(label=ARIA["eclate"]):
    return iso.dessin([b for b in blocs() if b.groupe != "colonne"], reperes=False,
                      decale={"plateau": (0, 0, 35), "machine": (-80, 75, 0), "porte": (-40, 0, 0)}, titre=label)


# ------------------------------------------------------------------ les onze, dans l'ordre des boutons de Plans
NOMS = {"elevation": "Élévation, vue depuis la salle de bain", "iso": "Vue iso", "iso-ouvert": "Sans la porte",
        "eclate": "Vue éclatée", "plan": "Plan", "coupe": "Coupe par la machine", "placard": "Coupe par le placard",
        "porte": "Porte vue de face", "joue": "Joue vue de côté", "colonne": "Colonne vue de face",
        "colonne-dessus": "Colonne vue de dessus"}
DESSINS = {"elevation": vue_face, "iso": iso_ferme, "iso-ouvert": iso_ouvert, "eclate": eclate, "plan": vue_plan,
           "coupe": vue_coupe, "placard": vue_placard, "porte": vue_porte, "joue": vue_joue, "colonne": vue_colonne,
           "colonne-dessus": vue_colonne_dessus}
ISO = ("iso", "iso-ouvert", "eclate")


def legendes():
    """Les textes qui étaient sous les dessins de l'ancienne page (HTML), par repère ; vues.py en fait les textes
    alternatifs."""
    return {
        "placard": "Le mur du fond à droite. En pointillé, les 3/4 de chaque étage : les bacs restent dessous, les découpes "
                   "de la porte partent de là. En tirets rouges, le câble de la colonne, le long de la joue nord ; sa "
                   "sortie est dessinée à titre d'exemple, à relever.",
        "porte": "Le nord à gauche. Les charnières côté mur, la poignée côté machine.",
        "joue": f"Le mur du fond à droite. Deux équerres sous le plateau. Le bas de la joue est à {cm(JZ0)} du sol.",
        "colonne": "Vue perpendiculairement au panneau. Le fil des LED et l'alimentation, en tirets rouges, passent "
                   "derrière.",
        "colonne-dessus": f"Dans l'angle. En tirets, la boîte de {cm(BOITE['d'] * 10)} × {cm(BOITE['prof'] * 10)} mm, "
                          "qui tient derrière le panneau. Le point marque le trou du plateau.",
        "plan": f"Le nord en haut. La machine est à {cm(JEU_FOND)} du mur du fond et à {cm(JEU_SUD)} du mur sud. "
                f"Panneaux en coupe, contour du plateau en tirets. La porte d'entrée, ouverte à 90°, passe à "
                f"{cm(DEVANT_PORTE)} de la porte du placard fermée.",
        "elevation": "Le nord à gauche, le sud à droite. En tirets, le bas, l'étagère, les bacs et les réseaux derrière la "
                     "machine. Sous chaque joue, ses vérins.",
        "coupe": "Le mur du fond à droite, vu vers le nord.",
        "iso-ouvert": "Sans la porte : le bas, l'étagère, les deux bacs et le fond.",
        "eclate": "Vue éclatée : le plateau levé, la porte sortie vers l'avant, la machine et son tapis aussi. La colonne "
                  "n'est pas dessinée ici.",
    }


# règles du meuble bas, après celles des aides : .omel et .otrou l'emportent
CSS = """
.olibre{fill:var(--water);fill-opacity:.12;stroke:var(--water);stroke-width:.25;stroke-dasharray:1.4 .8}
.omasse{fill:#E9EEF0;stroke:var(--ink);stroke-width:.25}
.oequip{fill:var(--panel);stroke:var(--muted);stroke-width:.25}
.ovant{stroke:var(--tri);stroke-width:.6}
.ocarr{stroke:var(--water);stroke-width:.25;stroke-dasharray:1.4 .8}
.omel{fill:#fbfaf5;stroke:var(--ink);stroke-width:.25}.omel.cut{fill:#dedbd0;stroke-width:.35}
.otrou{fill:var(--ink);fill-opacity:.62;stroke:var(--ink);stroke-width:.25}
.opoi{fill:var(--muted);stroke:var(--ink);stroke-width:.2}
.ofil{fill:none;stroke:var(--tri);stroke-width:.35;stroke-dasharray:1.2 .8}
.otq{stroke:var(--tri);stroke-width:.3;stroke-dasharray:1.6 .9}
"""
CSS_DOCUMENT = "\n".join((DC.CSS, iso.CSS, CSS))


def _brut(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", "", html)).split())


def alts() -> dict[str, str]:
    """Texte alternatif de chaque dessin : son aria-label d'origine, puis le texte qui était sous lui ; ce texte seul
    s'il commence par le nom du bouton (« Sans la porte : … »)."""
    res = {}
    for k in DESSINS:
        t = _brut(legendes().get(k, ""))
        if not t:
            res[k] = ARIA[k]
        elif t.startswith(NOMS[k] + " :"):
            res[k] = t
        else:
            res[k] = f"{ARIA[k]}. {t}"
    return res


def _plans() -> dict[str, Vue]:
    a = alts()
    return vues_plans([DessinMeuble(k, NOMS[k], DESSINS[k](a[k]), mesure=k not in ISO, iso=k in ISO) for k in DESSINS],
                      "Meuble bas",
                     formule=f"{cm(PY1 - PY0)} × {cm(PLATEAU_P)}, dessus à {cm(Z_DESSUS)}")


# ================================================================== ⑦ la découpe, le montage et les achats
# Étape (numéro de 1 à 13 dans etapes_montage(), vues.py) où chaque pièce de blocs() est posée. Les joues nord et du milieu
# entrent avec le U (7), la joue sud ensuite (8) ; les vérins se posent avant (4), sur les joues encore à plat.
POSE = {"joue_n": 7, "joue_c": 7, "joue_s": 8, "fond": 7, "bas": 7, "etagere": 7, "plateau": 9, "porte": 12,
        "poignee": 12, "bac_1": 12, "bac_2": 12, "lave_linge": 13, "tapis": 13,
        **{f"verin_{k}{i}": 4 for k, _, _ in JOUES for i in range(len(VERINS_X))}}
# Étape de la pose de la colonne (pose_colonne(), 1 à 5) où la colonne est glissée dans l'angle.
POSE_COLONNE = {"colonne": 3}
# Pièces mises en évidence à une étape où rien n'est posé, ou en avance sur leur pose : l'étape travaille dessus.
ACCENT = {1: ("plateau",), 3: ("porte", "poignee"), 5: ("joue_n", "joue_c", "joue_s"), 6: ("joue_n", "etagere"),
          10: ("plateau",), 11: ("verin_s0", "verin_s1")}
# Pièces dessinées en gris à une étape, sans y être posées ni mises en évidence : celles qu'on travaille.
CONTEXTE = {4: ("joue_n", "joue_c", "joue_s"), 6: ("joue_c", "joue_s")}
# Étape de pose de la colonne : pièces mises en évidence quand la colonne ne vient pas d'être posée.
ACCENT_COLONNE = {2: ("colonne",), 4: ("colonne",)}


# ------------------------------------------------------------------ Découpe
def _decoupe() -> str:
    cols = (Colonne("Rep.", "repere"), Colonne("Pièce"), Colonne("Qté", "nombre"), Colonne("Longueur", "cote"),
            Colonne("Largeur", "cote"), Colonne("Ép.", "cote"))
    debit = tableau_debit(cols, [(r, n, q, cm(lg), cm(la), cm(EP)) for r, n, q, lg, la in pieces_debit()],
                          titre="Pièces")
    lettres = sorted({r for _, d in decoupe() for r, _, _ in d})        # les panneaux taillés dans les tablettes
    ta = "".join(f'<li>Tablette {k + 1}, {tb["L"]} × {tb["l"]} : {" + ".join(f"{r} ({cm(lg)})" for r, lg, _ in d)}</li>'
                 for k, (tb, d) in enumerate(decoupe()))
    return (debit
            + f"<p><b>A, le plateau</b> : une tablette de chêne de {cm(PANNEAU_L)} × {cm(PANNEAU_P)}. "
              f"<b>{lettres[0]} à {lettres[-1]}</b> : trois tablettes de mélaminé blanc, les mêmes que le meuble haut :</p>"
            + f"<ul>{ta}</ul>"
            + f'<p><b>Pieds</b> : {VERIN["n"] * len(JOUES)} vérins.</p>'
            + "<h2>Finition</h2>"
            + f"""<p>Le mélaminé ne se peint pas. Chant blanc thermocollant sur tout ce qui se voit : l'avant des 3 joues, le tour de la porte, le tour des 2 découpes et l'avant du bas et de l'étagère, soit {cm(chant_vu() / 100)} m. Le plateau, lui, reçoit {VERNIS["couches"]} couches de vernis sur toutes ses faces.</p>""")


# ------------------------------------------------------------------ Montage
def etapes_montage() -> list[str]:
    """Les 13 étapes de montage de l'ancienne page (HTML de chaque <li>, son titre en gras en tête)."""
    return [
        f"""<b>Mesurer l'alcôve</b> devant et au fond, et relever le sol aux {VERIN["n"] * len(JOUES)} points des vérins. Dégonder la porte de la pièce. Recouper le plateau à la plus petite mesure, moins {cm(2 * JEU_MUR)} : les murs ne sont jamais parfaitement droits. Le recouper aussi à {cm(PLATEAU_P)} de profondeur, par l'arrière. Faire l'encoche et le trou de la colonne, vernir.""",
        """<b>Couper les panneaux</b> à la scie circulaire avec rail, la face visible dessous, puis plaquer les chants visibles.""",
        f"""<b>Percer et découper la porte</b> : les 2 découpes, leur chant, les 2 cuvettes, les trous de la poignée. Visser la poignée et les charnières sur la porte. Charnières fermées, glisser un limiteur d'ouverture dans chacune des {LIMITEUR["n"]}, jamais dans une seule.""",
        f"""<b>Poser les vérins.</b> Faire un essai sur une chute, chargée de 120 kg : un pied avant peut en prendre plus de 100. Percer Ø {cm(VERIN["perce"] * 10)} bien droit dans le chant du bas de chaque joue, garnir le trou de colle MS, enfoncer le vérin. Enduire de colle les chants du bas des joues, du fond et de la porte. Enduire aussi ce qui sera caché : le dessus et l'arrière des joues, les découpes de la colonne et le passage du câble. Laisser prendre selon la cartouche, puis régler chaque vérin à la hauteur relevée sur le sol.""",
        f"""<b>À plat, sur les joues</b> : visser les équerres sous le plateau, en 4 × 16, à {cm(EQUERRES_X[0] - JX0)} de chaque bord, ras du haut, et les plaques de charnière sur la joue nord, en face des cuvettes.""",
        f"""<b>Pour le câble de la colonne</b> : percer la joue nord en face de la sortie relevée sur le mur, et entailler l'étagère de {GOUL} × {GOUL} dans son angle arrière côté nord.""",
        f"""<b>Assembler le U hors de l'alcôve</b> : le fond entre les joues nord et milieu, au nu du haut et de l'arrière, puis le bas au ras du bas des joues, puis l'étagère, posée sur deux cales de {cm(NIV_H)} sur le bas. {VIS_PANNEAU} vis 4 × 40 à chaque bout, à travers les joues, avant perçage ; celles du bas à {cm(VIS_BAS_X[0] - JX0)} des bords de la joue, jamais au-dessus d'un vérin. Puis {VIS_PANNEAU} vis à travers le fond dans le bas et dans l'étagère. Le U tient debout seul.""",
        """<b>Vérifier le niveau du U devant l'alcôve</b> : une fois poussé, le vérin arrière de la joue nord ne s'atteint plus. <b>Pousser le U dans l'alcôve</b>, puis dresser la joue sud à sa place et la tenir debout.""",
        f"""<b>Glisser le plateau par l'avant</b> sur les joues et le fond, jusqu'à {cm(JEU_ARRIERE * 10)} mm du mur du fond : l'encoche vient autour du tuyau. Vérifier le niveau ; seuls les vérins avant et ceux du côté de la machine se règlent encore.""",
        """<b>Visser les équerres dans le plateau</b> par en dessous, en 4 × 16. Ovaliser d'abord les trous des équerres arrière dans le sens de la profondeur, et n'y serrer les vis qu'à moitié, au milieu du trou : le chêne peut bouger sans fendre. La machine n'est pas encore là : tout est accessible. Les vis ne traversent pas le plateau.""",
        """<b>Bloquer les pieds</b> : un point de colle MS autour de chaque embout de la joue sud, pour qu'elle ne glisse pas vers la machine. <b>Silicone</b> souple entre le plateau et les murs, sur les 5 mm de l'arrière aussi.""",
        f"""<b>Clipser la porte</b>, essayée avec ses limiteurs avant tout perçage, sur ses plaques, en la tenant par les côtés et pas par les cornes du haut, régler les charnières pour un jeu égal partout, et rentrer les bacs, serrés vers la machine. Ouvrir doucement en grand : la porte doit s'arrêter vers {OUVERTURE}°, avant le mur, et chaque bac sortir sans frotter.""",
        """<b>Poser le tapis</b> et rentrer la machine par l'avant, puis raccorder. Ouvrir sa porte à fond pour vérifier qu'elle ne bute pas sur la poignée.""",
    ]


def pose_colonne() -> list[str]:
    """Les 5 étapes de la pose de la colonne de prises."""
    return [
        f"""<b>Avant de vernir le plateau</b> : percer son trou à {cm(P.X1 - COL_TROU["x"])} du mur du fond et {cm(COL_TROU["y"])} du mur nord. Avant le montage du placard : percer la joue nord en face de la sortie du câble, entailler l'étagère.""",
        f"""<b>À l'atelier</b> : recouper le panneau à la mesure réelle entre plateau et meuble haut, moins 2 mm, couper les biseaux, percer les 4 trous Ø {cm(BOITE["d"] * 10)}, le trou du fil et l'encoche du haut.""",
        f"""<b>Une fois les deux meubles posés</b> : tirer le câble, glisser le panneau dans l'angle, visser {len(COL_VIS)} vis 4 × 40 à travers le plateau dans son chant depuis le placard, bacs sortis, et {len(COL_VIS)} vis à travers le dessous du meuble haut, depuis l'intérieur, étagère retirée. Avant perçage Ø 2,5 au milieu du chant, à {" ; ".join(cm(COL_L * t) for t in COL_VIS_T)} du bord du panneau côté mur nord : plus près des bords, l'embout touche le placard ou le caisson.""",
        """<b>Électricien</b> : poser les boîtes et les prises, courant coupé.""",
        """<b>Fil des LED</b> : passer le fil, le fixer sous le meuble haut avec des clips adhésifs, brancher le transformateur.""",
    ]


VERIN_GROSSI = 3        # les vérins (1,6 de large, 2 de haut) sont trop petits pour se voir : dessinés trois fois plus gros


def _grossir_verins(blocs):
    """Les vérins agrandis autour de leur axe, vers le bas (le haut reste sous la joue)."""
    res = []
    for b in blocs:
        if b.nom.startswith("verin_"):
            cx, cy, d = (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, (b.x1 - b.x0) * VERIN_GROSSI / 2
            b = replace(b, x0=cx - d, x1=cx + d, y0=cy - d, y1=cy + d, z0=b.z1 - (b.z1 - b.z0) * VERIN_GROSSI)
        res.append(b)
    return res


@functools.cache
def _largeur_ref() -> float:
    """Largeur (unités du dessin) du meuble monté, sans la machine : le schéma de référence, qui remplit la colonne.
    Les autres sont dessinés à la même échelle : un schéma de pièce seule reste petit au lieu d'être agrandi jusqu'à
    remplir la page (celui de la machine, plus large, est ramené à la colonne)."""
    return _largeur(iso.dessin([b for b in _grossir_verins(blocs()) if b.role != "machine"], (), reperes=False))


def _largeur(svg: str) -> float:
    return float(re.search(r'viewBox="\S+ \S+ (\S+) ', svg).group(1))


def _a_l_echelle(svg: str) -> str:
    """Largeur du schéma proportionnelle à celle du dessin : même échelle de projection pour tous les schémas."""
    if not svg:
        return svg
    pct = min(100.0, 100 * _largeur(svg) / _largeur_ref())
    return svg.replace("<svg ", f'<svg style="width:{pct:.1f}%" ', 1)


def figure_montage(n: int) -> str:
    """Schéma de l'étape n (1 à 13) : ce qui est déjà monté en gris, les pièces posées à l'étape ou sur lesquelles elle
    travaille en couleur. Chaîne vide quand l'étape n'a rien à montrer (couper, silicone) : le modèle n'a pas la pièce."""
    neuves = {k for k, v in POSE.items() if v == n} | set(ACCENT.get(n, ()))
    vus = {k for k, v in POSE.items() if v <= n} | neuves | set(CONTEXTE.get(n, ()))
    if not neuves:
        return ""
    montes = [b for b in _grossir_verins(blocs()) if b.nom in vus and not (b.nom.startswith("verin_") and f"joue_{b.nom[6]}" not in vus)]
    return _a_l_echelle(iso.dessin(montes, neuves, reperes=False, titre=f"Montage, étape {n}"))


def figure_colonne(n: int) -> str:
    """Schéma de l'étape n (1 à 5) de la pose de la colonne : la colonne seule à l'atelier, puis dans l'angle, sur le
    meuble monté. Chaîne vide pour les étapes sans pièce (percer le plateau, fil des LED)."""
    neuves = {k for k, v in POSE_COLONNE.items() if v == n} | set(ACCENT_COLONNE.get(n, ()))
    if not neuves:
        return ""
    tous = _grossir_verins(blocs())
    montes = [b for b in tous if b.nom in neuves] if n == 2 else tous
    return _a_l_echelle(iso.dessin(montes, neuves, reperes=False, titre=f"Pose de la colonne, étape {n}"))


def _montage() -> str:
    eq = "".join(f"<li>{escape(o)} : {n}</li>" for o, n in EQUERRES)
    return (ordre_conseille() + etapes([Etape("", f"<p>{t}</p>", figure_montage(i)) for i, t in enumerate(etapes_montage(), 1)], titre="Montage")
            + f"<p>Les {N_EQUERRES} équerres :</p><ul>{eq}</ul>"
            + etapes([Etape("", f"<p>{t}</p>", figure_colonne(i)) for i, t in enumerate(pose_colonne(), 1)],
                      titre="Pose de la colonne"))


# ------------------------------------------------------------------ Achats
def _achats() -> str:
    somme = total()
    return ("<h2>Meuble bas</h2>"
            f"<p>Le meuble bas entier coûte <b>{prix(somme)}</b> : plateau, tablettes, chant, charnières et leurs limiteurs, poignées, "
            "2 bacs, 4 prises et leurs boîtes, vérins, colle, vernis, tapis, équerres, vis et silicone. Les vis 4 × 40 "
            "sont prises dans les achats du meuble haut, le kit LED aussi. Le câble, la goulotte et l'électricien ne "
            "sont pas comptés. Le détail est dans la liste d'achats.</p>"
            f"<p>Tout ce qu'il faut pour le meuble bas {VERSION}. Joues, fond, bas, étagère et porte en mélaminé blanc, "
            "levés sur des vérins, avec les 2 bacs.</p>"
            + tableau_achats([Achat(nom, ref, q, pu, note_article(q, pu, st)) for nom, ref, q, pu, st in articles()],
                             "Total du meuble bas", arrondi=False)
            + note_source(f"Les vis 4 × 40 viennent de la liste du meuble haut, qui en a assez. Pour acheter le meuble "
                          f"bas seul, ajouter la boîte de vis ({prix(9.00)}), soit {prix(somme + 9.00)}. Chant : "
                          f"{cm(chant_vu() / 100)} m à plaquer, 10 % de chutes compris. Vérins comptés à l'unité, "
                          "comme l'indique la fiche Castorama. À vérifier en magasin : le même code-barres est vendu en blister de 4 "
                          "chez Bricomarché, et un avis client parle d'un paquet de 5 ; deux paquets suffiraient alors. Le "
                          "lot de poignées en contient 2, une seule sert. Non comptés : le câble, la goulotte et "
                          "l'électricien, la scie sauteuse, le rail de coupe, le foret à cuvette Ø 35, la scie cloche "
                          "Ø 67 et les clips adhésifs du fil des LED.")
            + note_source(f"Limiteurs : {prix(LIMITEUR['prix'])} pièce, prix lu en ligne le 22/12/2026, 929 en stock ce jour-là. Ils "
                          "s'achètent en ligne, aucun magasin n'a été trouvé à Marseille ; les frais de port ne sont pas comptés.")
            + deux_meubles({"bas": "", "haut": "../meuble-haut/#achats"}))


# ================================================================== ⑧ l'explication
def _structure() -> str:
    t = tenue()
    return ("<h2>Structure</h2>\n"
            + f"""<p><b>Trois joues pleines</b> de {cm(EP)} debout autour de la machine, un <b>fond</b>, un <b>bas</b> et une <b>étagère</b> entre les joues nord et milieu, le <b>plateau</b> posé directement sur le tout. Rien n'est vissé au mur. Joues, fond, bas, étagère et porte en mélaminé blanc, plateau en chêne.</p>
<ul>
<li><b>Devant-derrière.</b> Une joue est un panneau plein : elle ne peut pas se déformer dans son plan. Le mur du fond arrête le recul.</li>
<li><b>Nord-sud.</b> Le fond empêche le placard de se déformer : vissé aux joues nord et milieu, il fait un U qui tient debout seul. Le plateau y relie la joue sud, et il est pris entre les murs, à {cm(JEU_MUR)} de chaque côté.</li>
<li><b>Devant la machine.</b> Les joues s'arrêtent au nu de sa façade : sa porte passe devant elles. Le plateau dépasse de {cm(JX0 - PX0)}.</li>
<li><b>Derrière la machine.</b> Rien ne passe : les {JEU_FOND} restent libres pour les tuyaux, et une encoche de {P.PASSE["l"]} × {cm(P.PASSE["p"] - JEU_ARRIERE)} à {cm(P.ROBINET["y"])} du mur nord laisse monter l'arrivée d'eau au robinet.</li>
<li><b>Tapis anti-vibration.</b> {escape(TAPIS["nom"])} recoupée à {TAPIS["p"]} de profondeur. Elle monte la machine de {cm(TAPIS["ep"])}, et ses {TAPIS["l"]} de large entrent entre les joues.</li>
</ul>"""
            + "\n<h3>Placard</h3>\n"
            + f"""<ul>
<li><b>Étages.</b> L'étagère coupe la hauteur en deux étages égaux de {cm(NIV_H)} : du bas à l'étagère, puis de l'étagère au plateau.</li>
<li><b>Bas.</b> {cm(BAIE)} × {cm(ETAGERE_P)}, à {cm(BZ0)} du sol comme les joues. Le bac du bas pose dessus, rien ne touche le sol sauf les vérins.</li>
<li><b>Limite des bacs.</b> 3/4 de {cm(NIV_H)}, soit {cm(BAC_MAX)} de haut au maximum.</li>
<li><b>Bacs.</b> Deux <a href="https://www.ikea.com/fr/fr/p/slibb-panier-a-linge-blanc-70612723/">paniers IKEA SLIBB</a> de {BAC["litres"]} L, {BAC["p"]} × {BAC["l"]} × {BAC["h"]}, en plastique souple avec 4 poignées. Ils laissent {cm(BY0 - NY1)} côté charnières, {cm(CY0 - BY1)} côté machine et {cm(DX0 - BX1)} devant le fond, et ils montent à {cm(BAC["h"] / NIV_H * 100)} % de l'étage.</li>
<li><b>Étagère.</b> Mêmes dimensions que le bas. Les deux sont en retrait de {cm(EX0 - JX0)} sur le plan des joues, pour que la porte ferme sans y toucher.</li>
<li><b>Fond.</b> {cm(JOUE_H)} × {cm(BAIE)}, levé à {cm(JZ0)} du sol comme les joues, entre elles et au nu de leur arrière.</li>
<li><b>Assemblage.</b> {VIS_PANNEAU} vis 4 × 40 à chaque bout du fond, du bas et de l'étagère, à travers les joues, avant perçage Ø 2,5 et tête fraisée : ces têtes restent cachées, contre le mur côté nord et contre la machine côté milieu. {VIS_PANNEAU} vis de plus à travers le fond dans l'arrière du bas et de l'étagère.</li>
</ul>"""
            + "\n<h3>Porte</h3>\n"
            + f"""<ul>
<li><b>Dimensions.</b> {cm(PORTE_H)} × {cm(PORTE_L)}, en applique devant les joues nord et milieu, comme un meuble IKEA, avec {cm(JEU_PORTE)} de jeu autour. Sa face avant arrive au nu du plateau.</li>
<li><b>Découpes en U.</b> Une par étage, de {cm(FEN_L)} de large et {cm(FEN_H)} de haut, à fond arrondi. Le point le plus bas est à 3/4 de l'étage : à {cm(FENETRES[0][2])} et à {cm(FENETRES[1][2])} du sol. On jette le linge porte fermée, il tombe dans le bac placé dessous.</li>
<li><b>En haut.</b> La découpe est une encoche ouverte sur le bord de la porte : plus de bois au-dessus, et il reste 2 cornes de {MONTANT} × {cm(FEN_H)}. C'est le point fragile de la porte, à ne pas prendre pour attraper.</li>
<li><b>En bas.</b> La découpe reste fermée : l'ouvrir vers le haut couperait la porte en deux. Il reste {cm(EZ0 - FENETRES[0][3])} entre son haut et le dessous de l'étagère.</li>
<li><b>Bois gardé.</b> {MONTANT} de chaque côté des découpes, et {cm(FENETRES[1][2] - FENETRES[0][3])} entre les deux.</li>
<li><b>Découpe.</b> Fond arrondi à {cm(FEN_R)}, angles hauts de la découpe fermée à {cm(FEN_RH)} : percer un trou dans chaque angle fermé, couper à la scie sauteuse, adhésif de masquage sur le tracé. Plaquer le chant sur tout le tour pour que rien n'accroche.</li>
<li><b>Charnières.</b> 2 <a href="https://www.ikea.com/fr/fr/p/utrusta-charn-a-amort-integre-cuisine-80524882/">IKEA UTRUSTA {CHARNIERE["angle"]}°</a> amorties, côté mur nord, à {CHARN_Z[0]} et {CHARN_Z[1]} du sol. La haute reste sous la découpe. Cuvette Ø {cm(CUVETTE * 10)} mm à percer dans la porte, plaque vissée sur la joue nord. Cotes de perçage à reprendre sur la notice IKEA avant de percer : les caissons METOD sont percés d'usine, pas nos joues.</li>
<li><b>Poignée.</b> <a href="https://www.ikea.com/fr/fr/p/billsbro-poignee-blanc-50334303/">IKEA BILLSBRO blanc</a> de {POIGNEE["L"]}, à droite, dans le montant côté machine, entre les deux découpes, de {POI_Z0} à {POI_Z1} du sol. Elle convient aux portes de 16 à 19 mm. Le lot en contient 2, une seule sert.</li>
<li><b>Limiteurs d'ouverture (choix fait le 22/12/2026).</b> Un <a href="{VENTE_LIMITEUR}">clip Blum 70T3553</a> dans chacune des {LIMITEUR["n"]} charnières : la porte s'arrête à {LIMITEUR["angle"]}° au lieu de toucher le mur carrelé vers 93°. Il ne se voit pas, ne se colle pas, et agit que la porte d'entrée soit ouverte ou fermée. L'arrêt est tout près de l'axe : pousser de 5 kg sur la poignée porte ouverte fait un effort d'environ {5 * 9.81 * (POI_Y - PORTE_Y0) / 100:.0f} N m, partagé entre les 2 charnières et leurs vis dans l'aggloméré. Ne pas s'appuyer sur la porte ouverte. Ni IKEA ni Blum n'écrivent que le clip va dans la charnière UTRUSTA : l'essayer sur une charnière avant de percer la porte.</li>
<li><b>Repli, si l'essai échoue.</b> D'abord des charnières et des clips Blum, faits l'un pour l'autre. Sinon, une <a href="{REPLI_BUTEE}">butée en caoutchouc</a> de Ø 30 mm et 3,8 de haut (Castorama, 3,69 € le 22/12/2026, non comptée), collée sous la poignée. Plus haute qu'elle, elle s'appuie sur la porte d'entrée fermée, vers 86°. Elle ménage les charnières, mais elle se voit et n'agit que porte d'entrée fermée.</li>
<li><b>Ouverture.</b> Porte d'entrée fermée, la porte du placard s'ouvre à {OUVERTURE}°, arrêtée par ses limiteurs, à vérifier sur place : la poignée passe alors tout près de la porte d'entrée. Les bacs sortent tout droit. <b>Porte d'entrée ouverte à 90°, elle ne s'ouvre que d'environ {ANGLE_VANTAIL:.0f}°</b> : le vantail n'est qu'à {cm(DEVANT_PORTE)} devant elle. Il faut donc fermer la porte d'entrée pour sortir un bac, pas pour jeter du linge.</li>
<li><b>Porte de la machine.</b> Elle s'ouvre vers le placard, et la poignée dépasse maintenant de {cm(JX0 - PORTE_X0 + POIGNEE["saillie"])} devant les joues. Son angle maximal n'a pas été relevé : à vérifier avant de percer pour la poignée.</li>
</ul>"""
            + "\n<h3>Pieds</h3>\n"
            + f"""<p>Le mélaminé ne touche jamais le sol. Sous chaque joue, <b>{VERIN["n"]} vérins réglables</b> encastrés dans le chant du bas, à {cm(VERINS_X[0] - JX0)} du bord avant et {cm(JX1 - VERINS_X[1])} du bord arrière. Le fond, le bas et la porte restent suspendus, sans pied.</p>
<ul>
<li><b>Hauteur.</b> Le bas des joues est à {cm(JZ0)} du sol. Le vérin se règle de {cm(VERIN["cmin"])} à {cm(VERIN["cmax"])}, ce qui rattrape aussi un sol qui n'est pas droit.</li>
<li><b>Étanchéité.</b> Le trou de chaque vérin est garni de colle MS. Le chant du bas des joues, du fond et de la porte en est enduit : le mélaminé n'est pas hydrofuge, et son aggloméré gonfle à l'eau.</li>
<li><b>Écoulement.</b> Seuls les embouts plastique touchent le sol : l'eau et la serpillère passent dessous. On ne pose pas de joint au pied, il retiendrait l'eau.</li>
<li><b>Point à tester.</b> Le trou de {cm(VERIN["perce"] * 10)} mm laisse {cm((EP - VERIN["perce"]) / 2 * 10)} mm d'aggloméré de chaque côté : faire un essai sur une chute de tablette, chargée de 120 kg, avant de percer les joues. La fiche ne donne pas de charge, et un pied avant peut prendre plus de 100 kg. Si la chute éclate : des pieds à platine vissée, prix à relever.</li>
</ul>"""
            + "\n<h3>Tenue</h3>\n"
            + f"""<div class="defile"><table><thead><tr><th>Contrôle</th><th class="num">Valeur</th></tr></thead><tbody>
<tr><td>Flèche du plateau sur la machine, 100 kg au milieu</td><td class="num">{cm(t["fleche"])} mm</td></tr>
<tr><td>Contrainte dans le plateau, même charge</td><td class="num">{cm(t["contrainte"])} MPa</td></tr>
<tr><td>Flèche de l'étagère, {LINGE} kg de linge répartis</td><td class="num">{cm(t["fleche_e"])} mm</td></tr>
<tr><td>Marge au basculement, 100 kg sur le bord avant</td><td class="num">× {cm(t["marge"])}</td></tr>
</tbody></table></div>"""
            + note_source(f"""{N_EQUERRES} équerres suffisent parce qu'elles ne portent pas : le plateau pose à plat sur les joues. Celles de l'arrière ont leurs trous ovalisés : le chêne bouge de 3 à 6 mm sur leur écart, ordre de grandeur. Ordres de grandeur : chêne à {E_CHENE / 1e9:.0f} GPa et {RHO_CHENE} kg/m³, aggloméré à {nombre(E_AGGLO / 1e9)} GPa et {RHO_AGGLO} kg/m³, valeurs courantes non mesurées. Les vis dans le chant de l'aggloméré ne sont pas calculées : à éprouver à la main avant de rentrer la machine. Masse du meuble ≈ {t["masse"]:.0f} kg, dont ≈ {cm(t["porte"])} kg pour la porte."""))


def _colonne() -> str:
    z = [cm(x) for x in PRISES_Z]
    return ("<h2>Colonne de prises</h2>\n"
            + """<p>Un seul panneau de mélaminé qui coupe l'angle du mur du fond et du mur nord à 45°, posé sur le plateau et vissé au meuble haut. Rien n'est percé dans le carrelage.</p>"""
            + "\n"
            + f"""<ul>
<li><b>Panneau.</b> {cm(COL_L)} de large et {cm(COL_H)} de haut, chants longs biseautés à 45° à la scie circulaire. Il prend {cm(COL_JAMBE)} sur chaque mur, et les murs ferment le triangle. Il sort de la chute de la tablette du fond.</li>
<li><b>Prises.</b> 3 prises libres sur la face en diagonale, à {z[0]}, {z[1]} et {z[2]} du sol. Elles regardent vers la pièce et restent à {cm(P.ROBINET["y"] - COL_B[1])} du robinet.</li>
<li><b>LED.</b> Le kit se branche sur un transformateur. Il a son propre poste, à {PRISE_LED_Z} du sol, pour que les 3 autres restent libres. Son fil entre par un trou de Ø 1 juste au-dessus, monte derrière le panneau, sort par une encoche en haut côté mur nord, et file sous le meuble haut jusqu'au profil LED : ≈ {COL_C[0] - LED_X + Z_HAUT - PRISE_LED_Z:.0f} cm. Longueur du fil du kit et présence de l'interrupteur à vérifier sur la boîte : la fiche lue est celle d'une référence voisine.</li>
<li><b>Alimentation.</b> Le courant arrive en bas du mur nord, derrière la joue nord. Le câble traverse la joue, longe sa face intérieure en goulotte jusqu'à l'angle arrière, passe par une entaille de {GOUL} × {GOUL} dans l'étagère et par un trou Ø {cm(COL_TROU["d"] * 10)} mm dans le plateau, caché par la colonne. Le circuit, protégé en 30 mA, et le raccordement sont pour l'électricien. La machine garde sa prise à part, sur son circuit de 20 A : cette prise n'est placée nulle part ici, elle reste à placer avec l'électricien.</li>
<li><b>À relever.</b> La hauteur de la sortie et sa distance au mur du fond. Dessin fait avec {ARRIVEE["z"]} du sol et {cm(P.X1 - ARRIVEE["x"])} du fond, à titre d'exemple. Le trajet reste valable si la sortie est au-dessus du bas du placard, à plus de {cm(BZ1)} du sol. Si une boîte dépasse du mur de plus de {cm(JEU_MUR)}, il faut aussi la dégager dans la joue.</li>
<li><b>Point à tester.</b> Les griffes de la boîte Batibox sont prévues pour les cloisons : faire un essai sur une chute de 18 avant de percer le panneau à Ø {cm(BOITE["d"] * 10)} mm.</li>
<li><b>Tenue.</b> Le panneau n'est tenu qu'à ses deux bouts, par {len(COL_VIS)} vis à chacun. Un cordon qu'on tire ne le sollicite pas beaucoup, mais à éprouver à la main avant de brancher.</li>
</ul>"""
            + "\n<h3>Électricité</h3>\n"
            + """<p>Rien n'est déclaré conforme ici. L'emplacement de la douche est dessiné, pas relevé : c'est lui qui décide des volumes où une prise est permise.</p>
<ul>
<li><b>Pour l'électricien.</b> Les quatre postes de la colonne, le câble dans le meuble, leur protection différentielle 30 mA, la terre et la liaison équipotentielle.</li>
<li><b>Lave-linge.</b> Un circuit pour lui seul, 20 A en 2,5 mm², avec un différentiel de type A. Sa prise reste à placer : elle n'est pas dans ce modèle.</li>
<li><b>Pour vous.</b> Couper et percer le panneau, passer les gaines vides, ne rien raccorder.</li>
</ul>""")


def _mesures() -> str:
    relevees = [
        ("Plafond", f"{P.H}", "Donné par le client, à mesurer : 254,5 relevé au salon"),
        ("Mur du fond, de nord à sud", cm(P.Y1 - P.Y0), "Relevé client"),
        ("Mur de retour nord", f'{P.ALCOVE["nord"]}', "Relevé client"),
        ("Mur de retour sud", f'{P.ALCOVE["sud"]}', "Relevé client"),
        ("Gonds de la porte d'entrée, depuis le mur du fond", f"{P.GONDS}", "Relevé client"),
        ("Largeur de la porte d'entrée", f'{P.PORTE["l"]}', "Porte standard, d'après le client"),
        ("Chambranle, saillie sur le mur nord", cm(P.CHAMBRANLE), "Relevé client"),
        ("Carrelage, hauteur", f"{P.CARRELAGE}", "Relevé client"),
        ("Machine, largeur × profondeur × hauteur", f'{cm(P.MACHINE["l"])} × {cm(P.MACHINE["p"])} × {cm(P.MACHINE["h"])}', "Relevé client"),
    ]
    reprises = [
        ("Machine, côté", "à droite, au sud", "Choix du client depuis la V3.8"),
        ("Porte de la machine", "s'ouvre à gauche", "Validé par le client ; débattement non relevé"),
        ("Machine, jeu derrière", cm(JEU_FOND), "Reprise de la V6.2, pour les coudes des tuyaux"),
        ("Machine, distance au mur sud", cm(JEU_SUD), f"Joue de {cm(EP)} + {JEU_MACHINE} de jeu + {cm(JEU_MUR)} au mur"),
        ("Tapis sous la machine, épaisseur", cm(TAPIS["ep"]), "Plaque Noma Rub, épaisseur de la fiche Weldom"),
        ("Plateau, du mur à son bord avant", f"{PROFONDEUR}", "Demande du client"),
        ("Siphon d'évacuation, à " + cm(P.ROBINET["y"]) + " du mur nord", f'{P.TUYAUX["evacuation_z"]} de haut', "Position de la V6.0, à vérifier sur place"),
        ("Arrivée d'eau, même axe", f'{P.TUYAUX["arrivee_z"]} de haut', "Position de la V6.0, à vérifier sur place"),
        ("Robinet d'arrêt, même axe", f'{P.ROBINET["z"]} de haut', "Position de la V5.7, à recaler sur le nouveau plateau"),
        ("Dessous du meuble haut", f"{Z_HAUT}", f"Page du meuble haut {VERSION_HAUT}"),
    ]

    def table(lignes):
        corps = "".join(f'<tr><td>{escape(n)}</td><td class="num">{escape(v)}</td><td>{escape(s)}</td></tr>' for n, v, s in lignes)
        return (f'<div class="defile"><table><thead><tr><th>Mesure</th><th class="num">Valeur</th><th>Origine</th></tr></thead>'
                f'<tbody>{corps}</tbody></table></div>')
    deduites = [
        ("Placard, largeur entre les joues nord et milieu", cm(BAIE)),
        ("Placard, profondeur des joues au fond", cm(PROF_LIBRE)),
        ("Bas des joues au-dessus du sol", cm(JZ0)),
        ("Chaque étage, hauteur", cm(NIV_H)),
        ("Entre la porte du placard et le vantail ouvert", cm(DEVANT_PORTE)),
        ("Entre le dessus du plateau et le dessous du meuble haut", cm(RESTE_NIV)),
    ]
    li = "".join(f"<li>{escape(n)} : <b>{v}</b></li>" for n, v in deduites)
    return ("<h2>Mesures</h2>\n<p>Toutes les cotes sont en cm.</p>\n<h3>Relevées</h3>\n" + table(relevees)
            + "\n<h3>Reprises des versions précédentes</h3>\n" + table(reprises)
            + f"\n<h3>Ce qu'il reste</h3>\n<ul>{li}</ul>")


def _a_verifier() -> str:
    ecart = P.GONDS - P.ALCOVE["nord"]
    return a_verifier([
        f"Le mur de retour nord s'arrête à {P.ALCOVE['nord']} du fond et les gonds sont à {P.GONDS}. Ces {ecart} cm "
        "d'écart ne sont pas relevés ; le plan les dessine en mur continu.",
        f"Profondeur de la salle de bain : {cm(P.SDB['p'])} sur le plan du meuble, {cm(max(y for _, y in P.SOL))} sur le "
        "plan de l'appartement.",
        f"Gonds de la porte d'entrée : à {P.GONDS} du mur du fond sur le plan du meuble (relevé client), à "
        f"{cm(P.X1 - P.PORTE_ACCUEIL['x1'])} sur le plan de l'appartement.",
    ])


def vue_explication() -> Vue:
    stats = [(f"{cm(P.Y1 - P.Y0)} × {P.ALCOVE['nord']} à {P.ALCOVE['sud']}", "Alcôve (cm)"),
             (prix(total()), "Meuble bas entier"),
             (str(sum(q for _, _, q, _, _ in pieces_debit())), "Panneaux à découper"),
             (str(len(etapes_montage())), "Étapes de montage")]
    return vue_lecture("explication", tete(f"""Trois joues et un fond en mélaminé blanc de {cm(EP)}, levés sur des vérins, portent directement un plateau en chêne de {cm(PLATEAU_P)} de profondeur sur toute la longueur, sans aucune fixation au mur. À côté de la machine, un placard à deux étages reçoit deux bacs à linge, derrière une porte découpée en U pour jeter le linge sans l'ouvrir. Une colonne de prises en diagonale monte dans l'angle jusqu'au meuble haut. <a href="../../archives/sdb-meuble-v4-bas.html">L'ancien meuble bas</a> reste dans les archives.""") + chiffres(stats) + _structure() + _colonne() + _mesures()
                       + _a_verifier()
                       + note_source("Repère : origine à l'angle nord-ouest intérieur, x vers l'est, y vers le sud, z "
                                     "depuis le sol, cotes en cm. Cotes et données : pieces/sdb/piece.py pour la pièce, "
                                     "meubles/meuble_bas.py pour le meuble."))


# ================================================================== ⑨ les changements et le document
CHANGEMENTS = [
    ("V8.12", "22/12/2026", "Achats : sur téléphone, les prix des deux meubles se voient sans faire glisser le tableau. Meuble, cotes et prix inchangés."),
    ("V8.11", "22/12/2026", "Corrections de la relecture de faisabilité, aspect inchangé. Vérins avant à 3 du bord au lieu de 6 : le basculement se compte depuis eux. Vis du bas à l'écart des vérins, réglage avant de pousser le U. Plateau à 5 mm du mur du fond et équerres arrière ovalisées, pour laisser bouger le chêne. Bacs décalés de 2 vers la machine, vis de la colonne éloignées des côtés. Ordre des travaux et part de l'électricien écrits. Quantité de vérins à vérifier en magasin."),
    ("V8.10", "22/12/2026", "Arrêt de la porte du placard : les clips Blum cachés sont choisis par le client. La butée en caoutchouc reste le repli. Rien d'autre ne change."),
    ("V8.9", "22/12/2026", "Ouverture de la porte du placard limitée à 86°, à la demande du client, pour qu'elle ne touche plus le mur carrelé : un clip Blum dans chacune des 2 charnières. Rien à percer ni à coller, rien de visible, les bacs sortent toujours en entier. Débit inchangé : le meuble bas passe à 299,20 €, frais de port des clips en plus."),
    ("V8.8", "22/12/2026", "Deux onglets de plus : 3D (tourner le meuble, l'ouvrir, choisir une pièce) et Contrôles (ce qui est vérifié, ce qui reste à mesurer sur place). Dessin, cotes, débit, achats et prix inchangés."),
    ("V8.7", "17/11/2026", "Plan de travail remonté à 92 (dessus du plateau), à la demande du client : 4,2 d'air au-dessus de la machine au lieu de 1. Joues, fond et porte rallongés de 3,2 (joues de 88,2, porte de 88), étages de 42,3, découpes de la porte recalées sur les 3/4 de chaque étage, colonne raccourcie à 65,8. Tout tient encore dans les mêmes tablettes : prix inchangé."),
    ("V8.6", "17/11/2026", "Plans séparés en deux onglets : Plans (dessins cotés, avec Mesurer) et Iso (vues axonométriques : iso, sans la porte, éclatée)."),
    ("V8.5", "05/11/2026", "Panneau perforé et ses deux montants retirés, à la demande du client. Le meuble bas revient à 296,82 €."),
    ("V8.4", "05/11/2026", "Colonne en diagonale : un seul panneau biseauté de 18 de large coupe l'angle à 45°, les prises regardent la pièce. Panneau perforé SKÅDIS de 36 × 56 sur le mur nord, au-dessus du plateau, porté par deux montants vissés au plateau et au meuble haut : rien n'est percé dans le carrelage. Le meuble bas passe à 306,82 €."),
    ("V8.3", "05/11/2026", "Arrivée du courant relevée par le client : en bas du mur nord. Le câble traverse la joue nord, longe sa face intérieure jusqu'à l'angle arrière et monte à la colonne. Le bas du placard n'a plus d'entaille. Position exacte de la sortie à relever. Prix inchangé."),
    ("V8.2", "05/11/2026", "Colonne en mélaminé dans l'angle du fond et du mur nord, entre le plateau et le meuble haut : 3 prises libres et un 4e poste en haut pour le transformateur des LED, dont le fil monte dans la colonne. Rien n'est percé dans le carrelage. Étagère et bas entaillés dans l'angle arrière pour le câble d'alimentation, qui passe par un trou dans le plateau. Le meuble bas passe à 296,82 €."),
    ("V8.1", "05/11/2026", "Placard fermé en bas : un panneau de mélaminé à 2 du sol porte le bac du bas, qui ne pose plus au sol. Étages ramenés à 40,7. Les fenêtres deviennent des U à fond arrondi de 10 de haut : celle du haut est une encoche ouverte sur le bord de la porte, celle du bas reste fermée. Prix inchangé : le bas sort d'une chute de tablette."),
    ("V8.0", "04/11/2026", "Placard : le cadre en tasseau est retiré, le fond est un panneau dans la même matière que les joues. Joues, fond, étagère et porte en mélaminé blanc. Étagère à mi-hauteur, deux bacs SLIBB, porte à poignée à droite sur charnières IKEA UTRUSTA, percée d'une fenêtre à 3/4 de la hauteur de chaque étage. Plus de peinture."),
    ("V7.9", "04/11/2026", "Le dos devient un vrai cadre : 2 montants, 2 traverses et 1 diagonale en tasseau, vissé contre les joues nord et milieu. Les 4 équerres de l'arrière disparaissent : 6 équerres en tout."),
    ("V7.8", "04/11/2026", "Dos remplacé par 2 traverses et 1 diagonale en tasseau de 38 × 38, à la demande du client. Le mur reste visible et la place libre passe à 53,9 de profondeur. Prix inchangé : les tasseaux et les vis de la diagonale sont pris dans les achats du meuble haut."),
    ("V7.7", "04/11/2026", "Pieds : les tubes d'aluminium et les cales sont remplacés par 2 vérins réglables encastrés sous chaque joue, à 2 du sol. Joues et dos de 85 de haut."),
    ("V7.6", "04/11/2026", "Dos en panneau rétabli : le client refusait une structure en tasseaux, pas ce panneau. Aucun tasseau au sol, sous le plateau ou à l'arrière. 10 équerres. Le dos est peint côté place libre et levé comme les joues."),
    ("V7.5", "04/11/2026", "Joues levées à 2,3 du sol sur un tube d'aluminium collé. Dos retiré : plus rien entre les joues et le plateau. 6 équerres au lieu de 17. Finition limitée aux chants avant et aux faces de la place libre. Deux dalles hydrofuges au lieu de la plaque."),
    ("V7.4", "04/11/2026", "Joues et dos en aggloméré hydrofuge peint, plateau en chêne : choix provisoire tant que la matière n'est pas tranchée. Le tableau d'achats passe dans la liste d'achats."),
    ("V7.3", "04/11/2026", "Structure refaite sur un autre principe : trois joues pleines et un dos en chêne de 18, sans ossature ni diagonale. Découpe et ordre de montage vérifiés. Place libre portée à 47,5 de large."),
    ("V7.2", "04/11/2026", "Lambourdes 45 × 70 avec écharpes, tapis anti-vibration sous la machine. Structure abandonnée : trop épaisse, et les écharpes ne s'assemblaient pas."),
    ("V7.1", "04/11/2026", "Bastaings 63 × 175 en trois portiques. Structure abandonnée : trop épaisse."),
    ("V7.0", "04/11/2026", "Conception reprise de zéro : alcôve, mesures et machine en place. L'ancien meuble bas (V6.2) reste dans les archives."),
]

# versions figées du meuble bas (archives/), puis celles des deux meubles ; libellé : texte du lien de l'historique
FIGEES = (
    ("V6.2", "archives/sdb-meuble-v4-bas.html"),
    ("Variantes V1.0", "archives/sdb-meuble-variantes.html"),
    ("Niveaux de finition V1.0", "archives/sdb-meuble-niveaux.html"),
    ("Revue V1.0", "archives/sdb-meuble-bas-revue.html"),
) + FIGEES_COMMUNES


def vues(variante: str) -> dict[str, Vue]:
    if variante != "":
        raise ValueError(f"meuble bas : variante « {variante} » inconnue (une seule, d'id vide)")
    return {**_plans(), "3d": vue_3d(meuble(), "Meuble bas", prix(total()), ("porte",)),
            "decoupe": vue_lecture("decoupe", _decoupe()), "montage": vue_lecture("montage", _montage()),
            "achats": vue_lecture("achats", _achats()), "controles": vue_controles(meuble(), alertes()), "explication": vue_explication()}


def _document():
    from commun.modele import Changement, Document, Variante
    variante = Variante("", "Meuble bas", VERSION, tuple(Changement(*c) for c in CHANGEMENTS), FIGEES)
    return Document("sdb", "meuble-bas", "Meuble bas", "construction", (variante,), vues, css=CSS_DOCUMENT)


def __getattr__(nom):
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = _document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
