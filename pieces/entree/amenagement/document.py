# Entrée, variante principale : l'aménagement (meubles, finitions, changements). La pièce est dans ../piece.py.
#
# Ce fichier ne contient que des données : il est lu par les générateurs de l'entrée. Les meubles sont décrits chacun dans son
# fichier (meubles/) ; ici, les murs peints, les petits objets (miroir, patères, cadres) et la porte d'entrée. Toute
# modification se fait là, jamais dans le HTML.
#
# Cotes en cm : x vers l'est depuis le mur ouest du couloir, y vers le sud depuis son mur nord, z depuis le sol fini.

from commun.modele import Changement, Document, Option, Valeur, Variante
from commun.rendu_cache import CacheRendu
from dataclasses import replace
import math
import sys

from meubles import banc_entree, meuble_chaussures, meuble_haut_entree, penderie_pax
from pieces.entree.piece import Bloc, EP, ENVELOPPE, H, H_PORTE, MURS, PORTES, PRISE_FIBRE, SOL, SURFACE  # noqa: F401

VERSION = "V4.31"

# Empreinte des rendus (just rendu entree/amenagement) : la pièce puis le module de la variante, le code de rendu de l'entrée puis
# celui de 3d/. Noms et ordre entrent dans l'empreinte : les changer refait tous les rendus.
CACHE_RENDU = CacheRendu(variantes={"principale": ("pieces.entree.piece", "document"),
                                    "pax-couloir": ("pieces.entree.piece", "victor")},   # module victor.py (ancien nom)
                         code=("pieces/entree/amenagement/rendu.py", "3d/rendu.py", "commun/formes.py", "3d/formes.py"),
                         script="pieces/entree/amenagement/rendu.py", sortie=("ENTREE_SORTIE", "3d/sortie"),
                         apercu="ENTREE_APERCU", variante_env="ENTREE_VARIANTE", png="entree-{variante}-{camera}.png",
                         masque=True)   # un masque par surface recolorable : -masque.png (India), -masque-pax.png…

# silhouette de chaque caméra
HUMAINS = {"iso_so": "couloir", "iso_no": "couloir", "iso_se": "entree"}

# versions figées : (version, chemin sous site/)
FIGEES_ANCIENNES = (("V3.3", "archives/entree-amenagement-v3.3.html"), ("V2", "archives/entree-amenagement-v2.html"),
                    ("V1", "archives/entree-amenagement-v1.html"))

# Tableau électrique encastré dans le trumeau nord, entre la cuisine et le WC : position et taille à relever
# (dessiné au milieu du banc, 60 × 80, bas à 95).
TABLEAU = dict(x0=110, x1=170, z0=95, z1=175)

# ------------------------------------------------------------------ les meubles : un fichier chacun, dans meubles/
# Ces noms sont ceux que lisent le plan, les coupes et les textes ; leurs valeurs viennent des fiches.
BANC = banc_entree.BANC                                          # ① banc sous le tableau électrique
CHAUSSURES, ANGLE = meuble_chaussures.CHAUSSURES, meuble_chaussures.ANGLE    # ② meuble à chaussures, branche d'entrée
MEUBLE_HAUT = meuble_haut_entree.emprise("principale")           # au-dessus du meuble à chaussures
PENDERIE = penderie_pax.emprise("principale")                    # ③ penderie IKEA PAX
NU_PENDERIE = PENDERIE["y0"]                                     # nu nord de ses portes : la peinture India commence là
IKEA, PORTES_PAX = penderie_pax.IKEA["principale"], penderie_pax.PORTES_PAX
# Paires de chaussures : le meuble, et deux étagères KOMPLEMENT en bas de la PAX, 3 paires chacune (fiche IKEA, 17/11/2026)
PAIRES_MEUBLE = meuble_chaussures.PAIRES
PAIRES_PAX = 2 * 3
PAIRES = PAIRES_MEUBLE + PAIRES_PAX
_haut, _haut_facades = meuble_haut_entree.blocs("principale")
_penderie, _penderie_facades = penderie_pax.blocs("principale")
POIGNEES = [*meuble_chaussures.POIGNEES, *penderie_pax.poignees("principale"), *meuble_haut_entree.poignees("principale")]

# ------------------------------------------------------------------ mur de la salle de bain, côté porte d'entrée
# V4.2 : quatre patères en bois au sud (chevilles de chêne), à 180
# V4.9 : comme la version Victor, sans la planche à chaussures : patères au-dessus du sol libre, applique au-dessus
PATERES = [316, 331, 346, 361]          # y
PATERE = dict(z=180, d=3.5, saillie=8)  # patères en bois (chevilles de chêne) : hauteur d'axe, diamètre, saillie
APPLIQUE = dict(y=338, z=220)

# interphone (téléphone de la sonnette, blanc) au mur ouest, à droite de la porte d'entrée vue de l'intérieur ;
# position et taille à relever (dessiné 10 × 22, haut à 162)
INTERPHONE = dict(y0=335, y1=345, z0=140, z1=162)

# ------------------------------------------------------------------ miroir (V4.9 : mur ouest, comme la version Victor)
# 50 × 100 à coins arrondis R 12, juste au nord de l'interphone (8 d'écart), de 110 à 210.
MIROIR = dict(y0=INTERPHONE["y0"] - 8 - 50, y1=INTERPHONE["y0"] - 8, z0=110, z1=210, r=12)

# ------------------------------------------------------------------ meuble haut : retiré (V4.11)
# Le meuble suspendu au plafond en travers de la branche d'entrée (V4.1 → V4.10, en option avec / sans à la V4.10) est
# retiré définitivement à la demande du client ; la peinture India commence toujours au nu nord de la penderie.

# ------------------------------------------------------------------ peinture de l'entrée (V4.1)
# Au sud du meuble haut : murs, plafond et porte d'entrée en India Yellow (Farrow & Ball n° 66, teinte supposée).
# V4.2 : India de Plum Living (« Beige 11 - India », jaune soleil lumineux), valeur écran relevée sur plum-living.com
# V4.11 : sans meuble haut, l'India commence toujours au nu nord de la penderie (y 170).
INDIA = dict(nom="India de Plum Living (Beige 11)", couleur="#F5D58C", y0=NU_PENDERIE)

MEUBLES = [
    Bloc("tableau", "tableau", TABLEAU["x0"], TABLEAU["x1"], -1, 0.5, TABLEAU["z0"], TABLEAU["z1"], "tableau", mur="n"),
    *banc_entree.CORPS, *meuble_chaussures.CORPS, *_haut, *_penderie,
    Bloc("miroir", "miroir", 0, 0.6, MIROIR["y0"], MIROIR["y1"], MIROIR["z0"], MIROIR["z1"], mur="o"),
    Bloc("applique", "applique", 104, 110, APPLIQUE["y"] - 6, APPLIQUE["y"] + 6, APPLIQUE["z"] - 6, APPLIQUE["z"] + 6, mur="e"),
] + [Bloc("patere", f"patere_{k}", 110 - PATERE["saillie"], 110, y - PATERE["d"] / 2, y + PATERE["d"] / 2,
          PATERE["z"] - PATERE["d"] / 2, PATERE["z"] + PATERE["d"] / 2, mur="e") for k, y in enumerate(PATERES)]

MEUBLES.append(Bloc("interphone", "interphone", 0, 3, INTERPHONE["y0"], INTERPHONE["y1"], INTERPHONE["z0"], INTERPHONE["z1"], mur="o"))

# ------------------------------------------------------------------ cadres (V4.4)
# Mur ouest de l'entrée, fins cadres noirs, passe-partout blanc ; 6 d'écart (règle de galerie : cadres identiques,
# écarts égaux et serrés, 5 à 8).
# V4.9 : le miroir prend la place côté interphone ; 4 cadres 30 × 40 en grille 2 × 2 (66 de large) dans les 69 libres
# entre le meuble haut (y 208) et le miroir (y 277), centrés à la hauteur du centre du miroir (160), comme Victor.
# V4.11 : meuble haut retiré, la galerie garde sa place (y 208 : l'alignement du coin de la salle de bain).
CADRES_Y0 = PENDERIE["y1"]
CADRES = dict(l=30, h=40, ecart=6, colonnes=2, rangs=2, zc=(MIROIR["z0"] + MIROIR["z1"]) / 2, ep=2.5)
_lg = CADRES["colonnes"] * CADRES["l"] + (CADRES["colonnes"] - 1) * CADRES["ecart"]
_hg = CADRES["rangs"] * CADRES["h"] + (CADRES["rangs"] - 1) * CADRES["ecart"]
CADRES["yc"] = (CADRES_Y0 + MIROIR["y0"]) / 2
CADRES["y0"], CADRES["y1"] = CADRES["yc"] - _lg / 2, CADRES["yc"] + _lg / 2
CADRES["z0"], CADRES["z1"] = CADRES["zc"] - _hg / 2, CADRES["zc"] + _hg / 2
for i in range(CADRES["colonnes"]):
    for j in range(CADRES["rangs"]):
        _y = CADRES["y0"] + i * (CADRES["l"] + CADRES["ecart"])
        _z = CADRES["z0"] + j * (CADRES["h"] + CADRES["ecart"])
        MEUBLES.append(Bloc("cadre_mur", f"cadre_{i}{j}", 0, CADRES["ep"], _y, _y + CADRES["l"], _z, _z + CADRES["h"], mur="o"))

# peinture India : fines couches sur les faces côté couloir, au sud du meuble haut ; le plafond aussi
_y = INDIA["y0"]
# V4.20 : l'embrasure de la porte d'entrée (tableaux et dessous du linteau, de la face du mur au vantail) est peinte
# elle aussi : elle restait de la teinte des murs du couloir, une bande claire à côté de la porte dans les isos.
_porte = next(p for p in PORTES if p["nom"] == "entree")
_vantail = _porte["face"] + EP / 2 - 2          # face côté couloir du vantail fermé (4 d'épaisseur, au milieu du mur)
EMBRASURE_ENTREE = [
    Bloc("india", "india_tableau_o", _porte["a"], _porte["a"] + 0.3, _porte["face"], _vantail, 0, H_PORTE, mur="s"),
    Bloc("india", "india_tableau_e", _porte["b"] - 0.3, _porte["b"], _porte["face"], _vantail, 0, H_PORTE, mur="s"),
    Bloc("india", "india_sous_linteau", _porte["a"], _porte["b"], _porte["face"], _vantail, H_PORTE - 0.3, H_PORTE, mur="s"),
]
MEUBLES += [
    Bloc("india", "india_ouest", 0, 0.3, _y, 374, 0, H, mur="o"),
    Bloc("india", "india_sdb", 109.7, 110, max(_y, PENDERIE["y1"]), 374, 0, H, mur="e"),
    Bloc("india", "india_sud_o", 0, 2, 373.7, 374, 0, H, mur="s"),
    Bloc("india", "india_sud_e", 77, 110, 373.7, 374, 0, H, mur="s"),
    Bloc("india", "india_sud_linteau", 2, 77, 373.7, 374, H_PORTE, H, mur="s"),
    Bloc("india_plafond", "india_plafond", 0, 110, _y, 374, H - 0.3, H, mur="p"),
    # V4.2 : flanc ouest de la penderie, dans le prolongement de l'angle arrondi, en laque India
    Bloc("india_l", "india_penderie", PENDERIE["x0"] - 0.3, PENDERIE["x0"], PENDERIE["y0"] + PENDERIE["facade"], PENDERIE["y1"], PENDERIE["cale"], H),
] + EMBRASURE_ENTREE

# façades, après les murs peints : portes et tiroirs des meubles
MEUBLES += [*meuble_chaussures.FACADES, *_haut_facades, *_penderie_facades]

# ------------------------------------------------------------------ déco (variante décorée de la vue du banc, V4.4)
# Emprises seulement ; rendu.py y place des modèles (plante, bol, vase, paniers, livres) ou des volumes simples.
# Tapis de couloir plat (la porte d'entrée passe dessus) de 60 × 140, à 10 du mur ouest et de l'angle.
DECO = [
    Bloc("tapis", "tapis", 10, 70, 222, 362, 0, 0.8),
    Bloc("plante", "plante_angle", 88, 108, 172, 194, 123, 175),                 # sur le plateau, au-dessus de l'angle
    Bloc("bol", "bol_cles", 89, 107, 226, 244, 123, 129),                        # vide-poche pour les clés
    Bloc("vase", "vase_plateau", 92, 106, 270, 284, 123, 153),
    Bloc("sac", "sac_patere", 104.5, 108, 318, 346, 140, 180),                   # tote en toile à la première patère
]

# ------------------------------------------------------------------ dégagements (cm)
# V4.9 : coin nord-est de la penderie (façade) → coin du mur qui sépare le salon du couloir et de la chambre (x 264,
# y 104, au bout du passage du salon) : la diagonale la plus courte du couloir à cet endroit.
PAX_MUR = dict(a=(185, NU_PENDERIE), b=(264, 104))
PAX_MUR["d"] = math.dist(PAX_MUR["a"], PAX_MUR["b"])
PASSAGES = [
    dict(a=(0, 270), b=(CHAUSSURES["x0"], 270), label=f"{CHAUSSURES['x0']}"),
    dict(a=(0, 345), b=(110, 345), label="110"),
    dict(a=PAX_MUR["a"], b=PAX_MUR["b"], label=f"{PAX_MUR['d']:.0f}"),
    dict(a=(150, BANC["y1"]), b=(150, PENDERIE["y0"]), label=f"{PENDERIE['y0'] - BANC['y1']}"),
    dict(a=(310, 104), b=(310, 208), label="104"),      # V4.9 : déplacé de x 230 à 310, hors de la diagonale
]

# ------------------------------------------------------------------ ouverture de la porte d'entrée (V4.10)
# Vantail de 75 sur paumelles côté salle de bain (x 77), ouvrant vers le couloir ; pivot au nu intérieur (77, 374),
# comme le plan. Ouvert, sa face intérieure regarde l'est : la béquille intérieure (axe à 6 du chant libre, levier de
# 12 tourné vers les paumelles, saillie 7 depuis la face, à 105 du sol) passe devant le bout du meuble à chaussures puis
# vient contre la cloison de la salle de bain. On tourne le vantail de degré en degré au-delà de 90° jusqu'au premier
# contact : vantail (0 → 204) contre tout, béquille contre ce qui monte à 105 (meuble, cloison).
VANTAIL = dict(pivot=(77, 374), l=75, ep=4, h=H_PORTE)
BEQUILLE = dict(axe=6, long=12, saillie=7, z=105)


def _vantail(phi, s0, s1, t0, t1):
    """Rectangle du vantail ouvert de phi degrés (0 fermé, 90 contre le mur ouest de l'ouverture) : s le long du vantail
    depuis le pivot, t perpendiculaire (positif côté intérieur, la face de la béquille). Renvoie ses 4 coins."""
    a = math.radians(phi)
    u, n = (-math.cos(a), -math.sin(a)), (math.sin(a), -math.cos(a))
    px, py = VANTAIL["pivot"]
    return [(px + s * u[0] + t * n[0], py + s * u[1] + t * n[1]) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]


def vantail(phi):
    return _vantail(phi, 0, VANTAIL["l"], -VANTAIL["ep"], 0)


def bequille(phi):
    """Encombrement de la béquille (rectangle de la rosette au bout du levier, tourné vers les paumelles)."""
    b, l = BEQUILLE, VANTAIL["l"]
    return _vantail(phi, l - b["axe"] - b["long"], l - b["axe"], 0, b["saillie"])


def bequille_trait(phi):
    """Béquille vue de dessus : rosette sur la face, tige, levier vers les paumelles (3 points)."""
    b, l = BEQUILLE, VANTAIL["l"]
    s0 = l - b["axe"]
    return [_vantail(phi, s, s, t, t)[0] for s, t in ((s0, 0), (s0, b["saillie"]), (s0 - b["long"], b["saillie"]))]


def _points(poly, pas=0.25):
    """Points sur le contour d'un polygone, tous les `pas` cm."""
    r = []
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        n = max(1, int(math.dist((x0, y0), (x1, y1)) / pas))
        r += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n)]
    return r


def _obstacles(z0, z1, meubles):
    """Emprises au sol (nom, x0, x1, y0, y1) de ce qui occupe la tranche de hauteur z0 → z1 dans la branche d'entrée."""
    r = [("cloison de la salle de bain", 110, 200, 208, 374)]
    r += [(b.nom, b.x0, b.x1, b.y0, b.y1) for b in meubles
          if b.z0 < z1 and b.z1 > z0 and b.y1 > 208 and b.role not in ("india", "india_l", "india_plafond")]
    return r


def _contact(poly, obstacles):
    for x, y in _points(poly):
        for nom, x0, x1, y0, y1 in obstacles:
            if x0 < x < x1 and y0 < y < y1:
                return nom
    return None


def _distance(poly, x0, x1, y0, y1):
    return min(math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) for x, y in _points(poly))


def ouverture(meubles=MEUBLES, c=CHAUSSURES):
    """Angle d'ouverture maximal (au demi-degré) et ce qui l'arrête, avec les `meubles` d'une version ; jeu entre la
    béquille et le meuble `c` (le plus proche de la porte) à 90°."""
    obst_v = _obstacles(0, VANTAIL["h"], meubles)
    obst_b = _obstacles(BEQUILLE["z"] - 2, BEQUILLE["z"] + 2, meubles)
    phi = 0.0
    while phi < 180:
        nom = _contact(vantail(phi + 0.5), obst_v) or _contact(bequille(phi + 0.5), obst_b)
        if nom:
            break
        phi += 0.5
    return dict(max=phi, obstacle=nom, jeu_meuble=_distance(bequille(90), c["x0"], c["x1"], c["y0"], c["y1"]),
                jeu_vantail=_distance(vantail(90), c["x0"], c["x1"], c["y0"], c["y1"]),
                cause="le vantail touche la première patère" if nom.startswith("patere")
                else "la béquille touche la cloison" if nom.startswith("cloison") else f"contact : {nom}",
                butoir=5 * math.floor((phi - 3) / 5))                 # butoir de sol quelques degrés avant le contact


OUVERTURE = ouverture()

# V4.11 : texture tirée de la photo du carrelage en place (client, 17/11/2026) : un carreau entier, éclairage aplani
# (tache de soleil et ombre retirées), retourné en miroir d'un carreau à l'autre ; taille des carreaux non relevée.
# couleur : teinte multipliée à la photo, gamma : contraste (rendu seulement ; le plan garde son fond clair).
CARRELAGE = dict(taille=60, joint=0.3, couleur="#DDD6CB", gamma=1.3, nuance="#CFC7B9", couleur_joint="#7E766B",
                 texture="pieces/entree/textures/carrelage_travertin.jpg",
                 nom="existant, effet travertin beige (d'après photo), carreaux dessinés en 60 × 60")
MUR_COULEUR = "#EFE9DC"            # blanc chaud de la cuisine et du salon (texte, variante Victor)
PAX_TEINTE = "color_blanc_pur"     # teinte d'origine de la penderie (FORSAND blanc) dans le sélecteur Plum Living
PLINTHE_TEINTE = "color_galet"     # plinthes du meuble à chaussures et de la penderie, proches du blanc des murs
# V4.11 : murs du couloir hors de l'entrée India, au choix dans « Personnaliser » ; par défaut Galet, la peinture murale
# Plum Living la plus proche du blanc chaud de la cuisine et du salon
MUR_TEINTE = "color_galet"

# meubles touchables du plan : meuble = nom du dictionnaire dont la zone prend l'emprise et la fiche ses cotes
# (vues.py) ; porte = nom de la porte de la pièce ; un bord donné ici (x0…y1) remplace celui du meuble.
# principe = rang de l'explication, coupe = repère de la coupe, iso = coin
ZONES = (
    dict(meuble="BANC", principe=0, coupe="A", iso="so"),
    dict(meuble="CHAUSSURES", plateau=True, principe=1, coupe="B", iso="so"),
    dict(meuble="PENDERIE", principe=2, coupe="C", iso="no"),
)

RENDUS = [("iso_so", "Isométrique depuis le sud-ouest : banc sous le tableau, meuble à chaussures sur plinthe, patères"),
          ("iso_no", "Isométrique depuis le nord-ouest : penderie, meuble à chaussures sur plinthe, porte d'entrée"),
          ("iso_se", "Isométrique depuis le sud-est, sur l'entrée : mur ouest en India avec cadres, miroir et interphone"),
          ("banc", "Assis sur le banc, vers la porte d'entrée : penderie, entrée en India")]

CHANGEMENTS = [
    ("V4.31", "23/12/2026", "Le meuble haut descend au niveau du caisson de la PAX (237,6 au lieu de 244) : même ligne, même hauteur de 12,4 jusqu'au plafond. Il perd 6,4 de hauteur. "
     "La plinthe de la PAX et sa cale prennent la teinte des plinthes. Tringle dessinée comme chez IKEA : une seule barre au milieu d'un cadre, au lieu de deux ; "
     "IKEA annonce environ 4 vestes et 8 chemises, la page disait 10 manteaux. Images refaites, avec les vraies formes."),
    ("V4.30", "23/12/2026", "Penderie PAX posée plus bas, sur une cale de 1,6 au lieu d'un socle de 8 : la plinthe sous ses portes fait 8, comme celle du meuble à chaussures. "
     "Les portes gardent leur place IKEA sur le caisson (de 8 à 237,4). Le bandeau du plafond passe de 6 à 12,4 et recule derrière les portes, qui ne frottent plus. "
     "Le meuble haut ne change pas : il dépasse le caisson de la PAX de 6,4."),
    ("V4.29", "23/12/2026", "Penderie PAX : portes remontées à la hauteur du montage IKEA, leur haut au ras du haut du caisson ; il n'y a plus de fente au-dessus. "
     "Dessous, la plinthe du caisson se voit de nouveau (6,4), au-dessus de celle de 8. Le caisson est dessiné avec cette plinthe et son fond à la bonne hauteur."),
    ("V4.28", "23/12/2026", "Onglet 3D : vraies formes des meubles, des portes et des objets, à la place des boîtes ; portes, tiroirs et abattants s'ouvrent toujours. "
     "Penderie PAX redessinée d'après sa fiche, sans fichier d'IKEA. Les prochaines images montreront les mêmes formes ; celles de la page datent d'avant."),
    ("V4.27", "22/12/2026", "Banc : plan de fabrication complet, sur sa propre page. Plateau du meuble à chaussures et banc en chêne de 2,6 au lieu de 3, hauteurs "
     "totales inchangées. Explication : trois bois à choisir pour le meuble à chaussures et le meuble haut, avec leurs prix, et la conception qui vaut pour les trois "
     "(tiroir, prise fibre, plinthes, fixation au mur, bout arrondi). Les plinthes des murs passent derrière les socles. Les images datent d'avant."),
    ("V4.26", "22/12/2026", "Onglet Contrôles : porte d'entrée, ouvertures, passages, prise fibre, interphone, basculement, meuble haut "
     "et cotes à mesurer. Changer une teinte ne périme plus les images. Explication : la distance entre le banc et la penderie, qui manquait, est écrite. 3D : la porte d'entrée s'ouvre du bon côté."),
    ("V4.25", "22/12/2026", "Onglet 3D : la pièce à tourner, portes, tiroirs et abattants à ouvrir, murs effacés devant. Il suit "
     "les teintes et les bois de « Personnaliser »."),
    ("V4.24", "22/12/2026", "Un fichier par meuble : banc, meuble à chaussures, meuble haut et penderie PAX sont décrits une "
     "seule fois, avec l'origine de chaque cote. Aucun meuble ne change."),
    ("V4.23", "30/11/2026", "Colonne technique (box internet et domotique, porte de 26 à poussoir) déplacée dans l'angle "
     "du meuble haut. Meuble à chaussures : portes et tiroir partent dès la fin de l'arrondi (module de 109 au lieu "
     "de 83, portes de 54,5) ; la partie technique du bas se réduit à un coffre fermé autour de la prise fibre, sous la "
     "première tablette derrière la porte nord (20 × 23 × 26), pour la protéger des chaussures. ≈ 16 paires au lieu "
     "de 12. Emplacement de la box et passage du câble à décider (piste : à travers la PAX vers le meuble haut)."),
    ("V4.22", "30/11/2026", "Penderie PAX : portes descendues jusqu'à la plinthe (de 8 à 237,6) ; plus de bande de "
     "caisson sous les portes, 6,4 de caisson visibles en haut sous le bandeau. Fixation des charnières à vérifier "
     "(Points à vérifier)."),
    ("V4.21", "30/11/2026", "Coupes : les portes de la penderie PAX prennent la teinte choisie pour la PAX, comme le "
     "caisson ; avant, elles restaient blanches et le bas du caisson (4 sous les portes) et le haut (caisson et bandeau) "
     "ressortaient en bandes d'une autre couleur. La PAX se lit d'un seul bloc posé sur la plinthe."),
    ("V4.20", "30/11/2026", "Meuble à chaussures : un tiroir sur toute la largeur au-dessus des deux portes (18 de haut, "
     "≈ 14 utiles : clés, gants, masques), à la place de la tablette du haut ; 4 tablettes, ≈ 12 paires au lieu de 14. "
     "Embrasure de la porte d'entrée (tableaux et dessous du linteau) peinte comme l'entrée : elle restait de la "
     "teinte des murs du couloir, une bande claire à côté de la porte dans les vues iso."),
    ("V4.19", "30/11/2026", "Essence du bois au choix dans « Personnaliser » : chêne, chêne miel (d'origine) ou noyer, "
     "pour le meuble à chaussures, la colonne technique, le meuble haut, son fileur et les patères (banc et console "
     "dans la version Victor). La penderie PAX peut aussi être en bois : les trois essences s'ajoutent aux laques de son "
     "sélecteur. Plan, coupes et rendus suivent à la volée : bois rendu en gris neutre, recoloré dans la page, veinage "
     "du chêne ou du noyer posé par-dessus. Teintes d'écran indicatives, à choisir sur échantillon."),
    ("V4.18", "17/11/2026", "Meuble à chaussures : les trois abattants (une seule rangée à 25 de profondeur, ≈ 8 paires "
     "en réalité) sont remplacés par deux portes battantes et 5 tablettes, chaussures posées en long : ≈ 14 paires. "
     "L'angle arrondi devient une colonne technique fermée (porte de 26 à poussoir) pour la box fibre et les futures "
     "box domotique."),
    ("V4.17", "17/11/2026", "Zone « Porte de la pièce ouest » retirée du plan, avec sa carte Principe."),
    ("V4.16", "17/11/2026", "Meuble haut arrêté au haut du caisson de la PAX (244) au lieu du plafond, avec au-dessus un "
     "fileur de chêne de 6 jusqu'au plafond, d'aplomb avec les portes, comme le bandeau de la PAX."),
    ("V4.15", "17/11/2026", "Compte des paires corrigé : il prend aussi les deux étagères à chaussures du bas de la PAX "
     "(3 paires chacune, fiche IKEA), soit ≈ 24 paires au lieu de 18."),
    ("V4.14", "17/11/2026", "Plan corrigé : la porte de la pièce ouest s'ouvre vers l'intérieur de cette pièce, pas dans "
     "le couloir."),
    ("V4.13", "17/11/2026", "Plinthes murales de 8 le long de tous les murs du couloir, arrêtées aux ouvertures, dans "
     "les rendus ; même teinte que les plinthes des meubles (option « Teinte des plinthes »). Rendus refaits."),
    ("V4.12", "17/11/2026", "Meuble haut au-dessus du meuble à chaussures, de la même forme vu de dessus (angle plein "
     "au coin arrondi R 12, module de 83) : de 180 au plafond, fermé par deux portes de placard battantes au lieu "
     "d'abattants. Rendus refaits."),
    ("V4.11", "17/11/2026", "Plinthe continue de l'angle du meuble à chaussures à la penderie : la plinthe de la "
     "penderie n'est plus en retrait côté ouest et s'aligne sur celle de l'angle (4 en retrait des portes) ; le bout de "
     "flanc peint en India qui se voyait entre les deux a disparu. Meuble haut retiré définitivement (et l'option "
     "« Meuble haut ») ; l'India commence toujours au nu de la penderie, les cadres gardent leur place. Teinte des murs "
     "du reste du couloir au choix dans « Personnaliser » (sélecteur Plum Living, Galet par défaut) : rendus et murs "
     "vus de face sur les coupes. Sol des rendus refait d'après la photo du carrelage en place (effet travertin beige). "
     "Rendus refaits."),
    ("V4.10", "16/11/2026", "Meuble à chaussures : l'arrondi sud et ses étagères sont retirés, le meuble s'arrête net au "
     "bout du module (121 de long, angle arrondi au nord compris). L'angle devient un quart de cercle plein en chêne "
     "(R 12, de la plinthe au plateau), sans étagères ; la box fibre passe dans le compartiment du bas. Meuble haut "
     "peint en India comme les murs et le plafond qui l'entourent (plus de chêne) : tablette retirée côté couloir "
     "(une seule niche ouverte), placard côté entrée fermé par une seule porte coulissante qui glisse de gauche à "
     "droite, au lieu des portes battantes ; il se lit mieux sur les coupes (contour). Arrondi de l'angle réduit de "
     "R 25 à R 12. Penderie PAX sur une plinthe de 8 en retrait de 4, comme le meuble à chaussures (caisson "
     "de 8 à 244, bandeau de 6) ; teinte des plinthes au choix (sélecteur Plum Living, Galet par défaut). "
     "Option « Meuble haut » (avec ou sans) dans « Personnaliser » : plan, coupes et rendus. "
     "Sélecteurs de teinte compacts : une pastille, qui ouvre la fenêtre des teintes. "
     "Teinte de la penderie PAX au choix dans « Personnaliser » : second sélecteur Plum Living (laques de façade), "
     "comme celui des murs ; plan, coupes et rendus suivent (un masque de rendu par surface). "
     "Plinthe de 8 en retrait de 4 sous tout le meuble, "
     "peinte comme le mur, comme le banc de la version Victor : abattants de 37 au-dessus, hauteur toujours 120. "
     "Ouverture de la porte d'entrée vérifiée avec la béquille : à 90°, elle passe à 14 cm du bout du meuble ; la "
     "porte va jusqu'à 112° (le vantail touche alors la première patère), butoir de sol à 105°. Débattement, "
     "béquille et position maximale dessinés sur le plan."),
    ("V4.9", "16/11/2026", "Idées de la version Victor reprises. Meuble à chaussures : le module côté porte d'entrée est "
     "retiré ; il reste un module de 83 à trois abattants (≈ 18 paires), monté à 120 (plateau à 123), arrondi aux deux "
     "bouts : l'angle à étagères au nord, un quart de cercle ouvert de rayon 25 au sud. La prise fibre (cloison de la "
     "salle de bain, en bas côté nord, à 26 du sol) reste accessible derrière l'abattant du bas, sans dos, avec un "
     "passe-câble vers l'étagère basse de l'angle. Côté porte, sol libre (110 de passage) et les quatre patères de "
     "Victor, sans planche, applique au-dessus. Miroir 50 × 100 sur le mur ouest, à côté de l'interphone ; galerie "
     "réduite à 4 cadres (2 × 2) entre le meuble haut et le miroir. Nouvelle coupe D (mur ouest). Cote du coin de la "
     "penderie au coin du mur entre salon et chambre : 103 en diagonale (79 en x, 66 en y)."),
    ("V4.8", "13/11/2026", "Sélecteur « Teinte » dans la barre du haut : les 52 teintes Plum Living (40 laques de "
     "façade, 30 peintures murales, relevées sur plum-living.com), groupées selon la gamme. Il change ensemble toutes "
     "les surfaces India : plan, coupes et vues 3D, sans un rendu par couleur (rendu neutre + masque, recoloré par "
     "un filtre SVG : un mur bien éclairé prend la teinte affichée par Plum Living). Choix gardé d'une page de l'entrée à l'autre. Constat : India "
     "n'existe pas en peinture murale chez Plum Living."),
    ("V4.7", "13/11/2026", "Penderie remplacée par une IKEA PAX 75 × 35 × 236 (la seule largeur qui tienne dans les 84) : "
     "portes FORSAND blanc 50 + 25 avec charnières à fermeture silencieuse, tringle KOMPLEMENT 75 × 35 (cintres de "
     "face, ≈ 10 manteaux), deux tablettes, deux étagères à chaussures, lampe LED à détecteur ; bandeau de 14 "
     "jusqu'au plafond ; ≈ 264 €. Nu nord à y 170 (au lieu de 168) : l'angle arrondi, le meuble haut et la "
     "peinture India suivent. Section Achats IKEA et comparatif des portes."),
    ("V4.6", "13/11/2026", "Silhouette remplacée par un corps humain réaliste (Human Base Meshes de Blender Studio, CC0), mis à 1,75 m."),
    ("V4.5", "13/11/2026", "Silhouette de 1,75 m semi-transparente dans les trois vues isométriques, pour l'échelle."),
    ("V4.4", "13/11/2026", "Galerie de 6 cadres 30 × 40 (grille 3 × 2, centrée à 150) sur le mur ouest de l'entrée, "
     "entre le meuble haut et l'interphone. La vue décorée du banc, essayée, est retirée de la page."),
    ("V4.3", "13/11/2026", "Meuble haut aligné sur la penderie (y 168 → 208, 40 de profondeur) : la couleur India commence "
     "à son nu nord. Interphone blanc au mur ouest, à droite de la porte d'entrée. Deux vues de plus : isométrique "
     "depuis le sud-est sur l'entrée, et vue assis sur le banc."),
    ("V4.2", "13/11/2026", "Couleur India : celle de Plum Living (Beige 11 - India, jaune soleil, #F5D58C) au lieu de "
     "l'India Yellow de Farrow & Ball. Flanc ouest de la penderie, dans le prolongement de l'angle arrondi, en India. "
     "Miroir à coins arrondis (R 12). Les deux patères au nord du miroir sont retirées ; les quatre du sud sont des "
     "chevilles en chêne, montées à 180. Vues isométriques refaites."),
    ("V4.1", "13/11/2026", "Miroir réduit à 50 de large (raccourci au sud, applique recentrée) et quatre patères de "
     "plus à sa droite (six en tout). Nouveau meuble haut ④ suspendu au plafond en travers de la branche d'entrée "
     "(110 × 34, de 204 au plafond) : étagères ouvertes côté couloir, placard à deux portes côté porte d'entrée ; il "
     "délimite l'entrée. Au sud de ce meuble, murs, plafond et porte d'entrée peints en India Yellow (Farrow & Ball "
     "n° 66). Vues isométriques refaites."),
    ("V4.0", "13/11/2026", "Page refaite sur le modèle du salon et de la cuisine : une source de données "
     "(3d/entree/modele.py) dont sont tirés le plan, trois coupes et le rendu 3D ; deux vues isométriques "
     "(sud-ouest et nord-ouest) ; boutons Explications et Changements, sommaire. Aménagement inchangé (V3.3). "
     "La V3.3 est archivée (archive/entree-amenagement-v3.3.html)."),
    ("V3.3", "01/10/2026", "Penderie moins profonde : 84 × 40 au lieu de 84 × 60, deux tringles extractibles (cintres "
     "de face) au lieu d'une tringle en travers. Angle arrondi raccourci en conséquence (meuble à chaussures jusqu'à "
     "y 193, quart de cercle R 25 jusqu'au nu de la penderie, y 168). 130 cm entre le banc et la penderie ; la porte de "
     "la pièce ouest n'a plus besoin de s'ouvrir à 180°."),
    ("V3.2", "01/10/2026", "Angle arrondi aligné sur la façade de la penderie : le meuble à chaussures se prolonge "
     "jusqu'à y 173, puis un quart de cercle de rayon 25 arrive au nu de la penderie (y 148)."),
    ("V3.1", "01/10/2026", "Angle arrondi redessiné : quart de cercle de rayon 25 au bout du meuble à chaussures, contre "
     "le flanc de la penderie (au lieu d'un quart d'ellipse 25 × 60)."),
    ("V3", "01/10/2026", "Banc et penderie échangés (demande du client) : banc 95 × 38 posé sous le tableau électrique, "
     "entre la cuisine et le WC ; penderie 84 × 60 toute hauteur contre la face nord de la salle de bain ; angle arrondi "
     "agrandi à 25 × 60, ouvert, à 95 de haut ; patères du mur nord de la SDB supprimées (2 restent au-dessus du meuble "
     "à chaussures). Porte de la pièce ouest à ouvrir à 180°. La V2.1 est archivée (archive/entree-amenagement-v2.html)."),
    ("V2.1", "01/10/2026", "Porte du salon supprimée : l'ouverture du couloir vers le salon est un passage libre."),
    ("V2", "01/10/2026", "Penderie supprimée : le tableau électrique est encastré dans le trumeau entre la cuisine et le "
     "WC, et la NF C 15-100 interdit d'y ranger quoi que ce soit devant. Les manteaux passent sur 8 patères (6 au-dessus "
     "du banc, 2 au-dessus du meuble à chaussures). Angle arrondi en quart de rond 25 × 38 entre le meuble à chaussures "
     "(166 × 25) et le banc (84 × 38). La V1 est archivée (archive/entree-amenagement-v1.html)."),
    ("V1", "01/10/2026", "Première proposition à partir du relevé : penderie 95 × 60 entre la cuisine et le WC, meuble "
     "à chaussures 160 × 25 avec miroir le long de la salle de bain, banc 82 × 38 avec patères face au nord. Plan et "
     "trois élévations."),
]


# ------------------------------------------------------------------ ce qui périme les images
def rendu_de(module, *noms):
    """Les constantes que rendu.py lit dans `module`, sans les noms écrits sur les coupes."""
    return {n: [replace(b, etiq="") for b in v] if n in ("MEUBLES", "DECO") else v
            for n, v in ((n, getattr(module, n)) for n in noms)}


def formes_de(version):
    """Les vraies formes de la version (formes.py), que rendu.py dessine ; formes.py lit ce fichier, d'où l'import ici."""
    from pieces.entree.amenagement import formes
    return dict(FORMES=formes.parties(version))


def volumes_rendu():
    """Ce qui entre dans l'empreinte des images (commun/rendu_cache.py). Les teintes que la page recolore (murs, penderie,
    bois, plinthes, coussin) n'y sont pas : les images sont rendues en gris, changer une couleur n'en refait aucune."""
    return rendu_de(sys.modules[__name__], "MEUBLES", "APPLIQUE", "CARRELAGE", "HUMAINS", "DECO") | formes_de("principale")


# ------------------------------------------------------------------ le document déclaré (tâche 13)
# DOCUMENT dépend de victor.py, qui lit ce fichier : on le construit à la première lecture (`document.DOCUMENT`),
# pas à l'import, pour éviter l'import circulaire.


def _options():
    """Sélecteurs Plum Living : la teinte de l'entrée (India), celle de la penderie PAX (laques ou bois, V4.19), des
    plinthes et des murs du reste du couloir (V4.11) ; essence du bois des meubles (V4.19)."""
    from pieces.entree.amenagement import plum
    return (plum.selecteur("teinte", "Teinte de l'entrée", ("murs", "plafond", "porte"), css="--india"),
            plum.selecteur("pax", "Teinte de la penderie PAX", ("caisson", "portes"), defaut=PAX_TEINTE, css="--pax",
                           laques=True, bois=True, portee="Penderie de la variante principale, laque ou bois : plan, "
                           "coupes et rendus."),
            plum.selecteur_bois("bois", "Bois des meubles", ("meuble à chaussures", "meuble haut et sa colonne technique",
                                                              "patères", "banc et console de la version PAX couloir"),
                                css="--bois", portee="Plan, coupes et rendus."),
            plum.selecteur("plinthe", "Teinte des plinthes", ("meuble à chaussures", "penderie", "murs"), defaut=PLINTHE_TEINTE,
                           css="--plinthe", portee="Coupes et rendus."),
            plum.selecteur("murs", "Teinte des murs du couloir", ("murs hors de l'entrée",), defaut=MUR_TEINTE,
                           css="--mur", portee="Coupes et rendus."),
            option_coussin())


def option_coussin():
    """Teinte du coussin du banc de la version Victor (V1.6) : tissus, pas des peintures."""
    from pieces.entree.amenagement import victor
    return Option(id="coussin", nom="Teinte du coussin", surfaces=("coussin du banc",), type="nuancier",
                  defaut=victor.COUSSIN_DEFAUT, css="--coussin", filtre=True,
                  valeurs=tuple(Valeur(code=c, nom=n, couleur=h, groupe="Tissus",
                                       note="valeur d'écran indicative, à choisir sur échantillon")
                                for c, n, h in victor.COUSSIN_TEINTES),
                  portee="Version PAX couloir : coupes et rendus.")


def _changements(liste):
    return tuple(Changement(*c) for c in liste)


def _document():
    from pieces.entree.amenagement import victor, vues
    principale = Variante("principale", "Principale", VERSION, _changements(CHANGEMENTS), FIGEES_ANCIENNES)
    var_victor = Variante("pax-couloir", "PAX couloir", victor.VERSION, _changements(victor.CHANGEMENTS))
    # dessins.css sert toutes les variantes : il réunit le CSS du module de dessin de chacune (celui de Victor ajoute
    # .talli et .tallic) ; css_dessins n'en garde qu'une fois les règles communes
    css = "\n".join(dessin.CSS for _, dessin in vues.VARIANTES.values())
    return Document(piece="entree", id="amenagement", nom="Aménagement", type="amenagement",
                    variantes=(principale, var_victor), generer=vues.vues, options=_options(), css=css)


def __getattr__(nom):
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = _document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
