"""Le banc à chaussures de l'entrée, version PAX couloir : tout ce qui lui est propre est ici, une seule fois.

Contre la face nord de la salle de bain, d'un seul niveau d'abattants, aussi profond que la penderie PAX portes comprises : un
bout plein arrondi à l'ouest, deux abattants de 42, un plateau assez bas pour s'y asseoir, un coussin. Meuble à fabriquer, sans
plan de fabrication pour l'instant : MANQUE dit ce qui reste à décider, et il n'y a donc ni débit, ni achats, ni prix.
Guide : docs/meubles.md. Le meuble haut de cette version suit la même forme (meubles/meuble_haut_entree.py).

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur depuis le bout arrondi, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche
from meubles import penderie_pax
from pieces.entree.pose import Abattant, Pose

NATURE, ETAT = "fabriqué", "dessiné, pas encore de plan de fabrication"

# ================================================================== cotes
MUR = 208                                # nu nord de la salle de bain
X0 = penderie_pax.emprise("pax-couloir")["x0"]   # le bout arrondi rejoint le nu des portes de la penderie
COTES = Cotes()
P = COTES("Profondeur", penderie_pax.REGLAGES["pax-couloir"]["prof"], "choisie", "celle de la penderie, portes comprises")
MODULES = 2                              # abattants
MODULE = COTES("Largeur d'un abattant", 42, "choisie", "environ 4 paires chacun")
PLEIN = P                                # le bout plein va jusqu'au flanc de la penderie
L = COTES("Longueur", PLEIN + MODULES * MODULE, "choisie", "bout plein compris")
Z1 = COTES("Hauteur sous le plateau", 50, "choisie")
PLATEAU = COTES("Épaisseur du plateau", 3, "choisie", "assise à 53, 59 avec le coussin")
SOCLE = COTES("Plinthe, hauteur", 8, "choisie", "en retrait de 4 : le meuble semble flotter")
RETRAIT = 4
R = COTES("Arrondi du bout ouest", 12, "choisie", "comme le meuble à chaussures de la version principale")
FACADE = COTES("Épaisseur des abattants", 2, "choisie")
EP = COTES("Épaisseur des panneaux", 1.8, "supposée", "pour la 3D : le dessin montre un caisson plein", critique=True)
ANGLE_ABATTANT = COTES("Ouverture des abattants", 45, "supposée", "charnière en bas ; le mécanisme choisi décidera", critique=True)
COTES("Mur de la salle de bain", "nature inconnue", "supposée", "la fixation au mur en dépend : percer un trou d'essai", critique=True)
JEU = 0.2
POSE = Pose("x", X0, MUR, -1)
_modules = [(PLEIN + k * MODULE, PLEIN + (k + 1) * MODULE) for k in range(MODULES)]

# Coussin : une galette sur la partie à abattants, 2 en retrait de chaque bord ; teinte au choix (option « coussin »)
EP_COUSSIN, BORD_COUSSIN = 6, 2
COUSSIN_TEINTES = [   # tissus : (code, nom, valeur d'écran indicative, à choisir sur échantillon)
    ("terracotta", "Terracotta", "#B4623F"), ("rouille", "Rouille", "#9A4A2A"), ("moutarde", "Moutarde", "#C8962E"),
    ("lin", "Lin naturel", "#C9B9A0"), ("ecru", "Écru", "#E9E2D2"), ("rose-poudre", "Rose poudré", "#D8B2A6"),
    ("sauge", "Vert sauge", "#9AA58C"), ("olive", "Vert olive", "#6B6A3E"), ("canard", "Bleu canard", "#2E5E66"),
    ("jean", "Bleu jean", "#4A6380"), ("perle", "Gris perle", "#B9B7B2"), ("anthracite", "Anthracite", "#3D3E42"),
]
COUSSIN_DEFAUT = "terracotta"
PAIRES = 8

MANQUE = ("le plan de fabrication : liste des pièces, assemblages, sens du fil, panneaux et prix",
          "la façon du bout arrondi plein de 12 de rayon (bois massif, lamelles collées ou panneau cintré)",
          "le mécanisme des abattants, donc leur ouverture et la place des chaussures dedans",
          "ce qui porte l'assise au milieu : une joue entre les deux abattants est dessinée, supposée",
          "la fixation au mur")


# ================================================================== les pièces
def fiche():
    """Panneaux du caisson déduits du dessin ; aucun n'est au débit tant que le plan de fabrication n'existe pas."""
    fr, zp = P - FACADE, Z1 + PLATEAU
    milieu = _modules[0][1]
    ps = [
        Planche("Plinthe", "plinthe", "", (0, P - RETRAIT), (PLEIN, L - RETRAIT), (0, SOCLE), matiere="melamine"),
        Planche("Plinthe", "plinthe de l'arrondi", "", (0, P - RETRAIT), (RETRAIT, PLEIN), (0, SOCLE), matiere="melamine"),
        Planche("Bout arrondi", "bout arrondi", "", (0, P), (0, PLEIN), (SOCLE, Z1), "z", matiere="chene"),
        Planche("Côté", "côté ouest", "", (0, fr), (PLEIN, PLEIN + EP), (SOCLE, Z1), "z", matiere="chene"),
        Planche("Côté", "côté est", "", (0, fr), (L - EP, L), (SOCLE, Z1), "z", matiere="chene"),
        Planche("Côté", "joue du milieu", "", (0, fr), (milieu - EP / 2, milieu + EP / 2), (SOCLE + EP, Z1), "z", matiere="chene"),
        Planche("Fond", "bas du caisson", "", (0, fr), (PLEIN + EP, L - EP), (SOCLE, SOCLE + EP), matiere="chene"),
        Planche("Plateau", "plateau", "", (0, P), (0, L), (Z1, zp), matiere="chene"),
        Planche("Coussin", "coussin", "", (BORD_COUSSIN, P - BORD_COUSSIN), (PLEIN + BORD_COUSSIN, L - BORD_COUSSIN), (zp, zp + EP_COUSSIN),
                matiere="fibre"),
    ]
    mobiles = []
    for nom, (ya, yb) in zip(("abattant ouest", "abattant est"), _modules, strict=True):
        ps.append(Planche("Abattant", nom, "", (fr, P), (ya + JEU, yb - JEU), (SOCLE + JEU, Z1 - JEU), matiere="chene_v", mobile=nom))
        mobiles.append(Abattant(nom, P, SOCLE + JEU, ANGLE_ABATTANT))
    return Meuble("Banc à chaussures", NATURE, ps, etat=ETAT, mobiles=mobiles, cotes=COTES)


# ================================================================== la place dans le couloir
# Ce que lisent le plan, les coupes et les textes, dans le repère du couloir. x0 → xa : le bout plein ; xa → x1 : les abattants.
CHAUSSURES = dict(x0=X0, xa=X0 + PLEIN, x1=X0 + L, y0=MUR - P, y1=MUR, z1=Z1, plateau=PLATEAU, facade=FACADE, socle=SOCLE,
                  retrait=RETRAIT, r=R, modules=[(X0 + a, X0 + b) for a, b in _modules])
_b = POSE.bloc
_c = _b("coussin", "coussin", (BORD_COUSSIN, P - BORD_COUSSIN), (PLEIN + BORD_COUSSIN, L - BORD_COUSSIN),
        (Z1 + PLATEAU, Z1 + PLATEAU + EP_COUSSIN))
COUSSIN = dict(x0=_c.x0, x1=_c.x1, y0=_c.y0, y1=_c.y1, z0=_c.z0, ep=EP_COUSSIN, z1=_c.z1)
SOCLES = [
    _b("socle", "chaussures_socle", (0, P - RETRAIT), (PLEIN, L - RETRAIT), (0, SOCLE)),
    _b("socle", "chaussures_socle_angle", (0, P - RETRAIT), (RETRAIT, PLEIN), (0, SOCLE), arrondi=R - RETRAIT),
]
CORPS = [      # volumes des dessins et des rendus ; le caisson y est plein
    _b("angle", "angle", (0, P), (0, PLEIN), (SOCLE, Z1), arrondi=R),
    _b("caisson", "chaussures", (0, P - FACADE), (PLEIN, L), (SOCLE, Z1)),
    _b("plateau", "vide_poche", (0, P), (0, L), (Z1, Z1 + PLATEAU), arrondi=R),
    _c,
]
FACADES = [_b("facade", f"abattant_{k}", (P - FACADE, P), (a + JEU, b - JEU), (SOCLE + JEU, Z1 - JEU)) for k, (a, b) in enumerate(_modules)]
POIGNEES = [POSE.poignee(f"abattant_{k}", (P, P + 1.2), ((a + b) / 2 - 6, (a + b) / 2 + 6), (Z1 - 8, Z1 - 7)) for k, (a, b) in enumerate(_modules)]
