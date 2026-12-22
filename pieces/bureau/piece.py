# Chambre-bureau (l'ancienne « pièce ouest », « Cuisine » sur le plan du logement) : enveloppe, porte, fenêtre.
#
# Ce fichier ne contient que des données. Cotes intérieures relevées sur place le 20/11/2026 (feuille
# amenagement/mesures.html, lettres A à S) ; celles du plan du logement du 27/10/2026 donnaient 8,68 m² contre 9,20 au
# DPE. Les épaisseurs des murs restent lues au trait sur ce plan, donc approchées.
#
# Le côté est (B + C + D = 378) dépasse le côté ouest (L + K + J + H + F = 375,6) de 2,4 : la pièce n'est pas tout à
# fait d'équerre, ou une mesure est courte. Le plan garde le côté est et place fenêtre et décroché depuis le nord
# (L, K, J, H) : le retour sud F y fait 64. Le mur sud vaut A + I − G = 243,4 (relevé 244,5).
#
# Cotes en cm : x vers l'est depuis le nu du mur ouest (celui de la fenêtre), y vers le sud depuis le nu du mur nord,
# z depuis le sol fini. C'est le repère de la page ; POSITION le pose dans celui de l'appartement.

ID = "bureau"
NOM = "Chambre-bureau"
# Relevé du 20/11/2026, par lettre. C (la porte) y figure, mais elle est à mesurer à nouveau : 77 dans la page de l'entrée.
RELEVE = dict(A=225.4, B=85, C=73, D=220, E=244.5, F=61.6, G=42, H=112, I=60, J=53, K=124, L=25)
_r = RELEVE
L = _r["A"]                             # largeur (est-ouest), du mur de la fenêtre au mur du couloir
P = _r["B"] + _r["C"] + _r["D"]         # profondeur (nord-sud), côté couloir
P_OUEST = round(sum(_r[k] for k in "LKJHF"), 1)     # la même, côté fenêtre

# Hauteurs : aucune n'est relevée ici. Supposées, reprises de la chambre et de l'entrée (254,5 relevé au salon).
H = 250                     # sous plafond
H_PORTE = 204               # passage de la porte
# x, y (cm) et rotation (degrés) dans le repère de l'appartement : le mur est est la cloison du couloir (nu à x −10),
# le mur nord est dans l'alignement de celui du couloir (y 0)
POSITION = (-10 - L, 0, 0)

# Épaisseur des murs, au-delà du nu intérieur : ouest (façade), nord (cuisine), sud, est (cloison du couloir).
EP = dict(o=30, n=10, s=25, e=10)

# Décroché du mur ouest, au sud de la fenêtre : 60 de profondeur (I) sur 112 (H), puis 60 − 42 = 18 (I − G) sur les
# derniers cm jusqu'au mur sud (F, 64 sur le plan, 61,6 relevé). Il commence à L + K + J = 202 du mur nord.
_y0 = _r["L"] + _r["K"] + _r["J"]
DECROCHE = dict(y0=_y0, y1=_y0 + _r["H"], x=-_r["I"], x_sud=_r["G"] - _r["I"])

# Sol, du coin nord-ouest dans le sens des aiguilles d'une montre.
SOL = [(0, 0), (L, 0), (L, P), (DECROCHE["x_sud"], P), (DECROCHE["x_sud"], DECROCHE["y1"]),
       (DECROCHE["x"], DECROCHE["y1"]), (DECROCHE["x"], DECROCHE["y0"]), (0, DECROCHE["y0"])]
# m², calculée sur le contour
SURFACE = abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(SOL, SOL[1:] + SOL[:1]))) / 2 / 1e4

# Porte du couloir, sur le modèle de pieces/entree/piece.py : mur est, passage y 85 → 158 (73, supposé), paumelles au sud,
# s'ouvre vers l'intérieur de la pièce (plan du logement, et entrée V4.14).
PORTE = dict(nom="couloir", piece="Couloir", mur="e", face=L, a=_r["B"], b=_r["B"] + _r["C"], type="battante", gond="b",
             vers="piece")
PORTES = [PORTE]

# Fenêtre du mur ouest : 124 de large (K), à 25 du mur nord (L). Allège et linteau supposés, comme dans la chambre ; type
# d'ouverture inconnu.
FENETRE = dict(y0=_r["L"], y1=_r["L"] + _r["K"], allege=106, linteau=215)

CAMERAS = ()    # pas de modèle 3D
