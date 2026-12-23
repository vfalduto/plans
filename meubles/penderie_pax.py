"""La penderie de l'entrée : un caisson IKEA PAX 75 × 35 × 236, acheté puis modifié (plinthe dessous, bandeau au plafond).

La même penderie sert aux deux versions de l'entrée ; REGLAGES dit ce qui change : le mur, la hauteur des portes, le
rangement et la teinte. Tout ce qui lui est propre est ici : cotes et leur origine, pièces, achats IKEA, place dans le
couloir, volumes des dessins et des rendus. Guide : docs/meubles.md. Pas encore de plan pour la plinthe et le bandeau :
voir MANQUE.

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur depuis la porte de 50, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche, Porte
from pieces.entree.piece import H, PLINTHE_MUR
from pieces.entree.pose import Pose

NATURE, ETAT = "modifié", "à acheter ; plinthe et bandeau à concevoir"
RELEVE = "13/11/2026"
PAX = "https://www.ikea.com/fr/fr/p/pax-caisson-darmoire-blanc-60458227/"
FORSAND = "https://www.ikea.com/fr/fr/p/forsand-porte-blanc-60391091/"
NOTICE = "https://www.ikea.com/fr/fr/assembly_instructions/pax-caisson-darmoire-blanc__AA-2174072-9-101.pdf"
ENSEMBLE = "https://www.ikea.com/fr/fr/p/pax-forsand-combinaison-armoire-blanc-blanc-s69502612/"   # le même caisson de 75, avec ses portes
TRINGLE = "https://www.ikea.com/fr/fr/p/komplement-tringle-a-habits-blanc-80446455/"

# ================================================================== ce qui change d'une version à l'autre
# prof : du mur au nu des portes ; bandeau : son épaisseur (vide, toute la
# profondeur) ; socle_x0 : du mur à la plinthe du meuble, pour laisser passer celle des murs ; role : suffixe du rôle des volumes, « i » pour une penderie peinte en India.
REGLAGES = {
    # Contre la face nord de la salle de bain, à partir de la cloison (x 110) : la seule largeur qui tienne dans les 84 (un
    # caisson de 100 mangerait l'huisserie de la salle de bain à x 200) ; 9 libres à l'est.
    "principale": dict(pose=Pose("x", 110, 208, -1), prof=38, tringle=195, etageres=(200, 218),
                       chaussures=(10, 32), bandeau=None, socle_x0=round(PLINTHE_MUR["ep"] + 0.3, 1), role="", poignee=108),
    # Contre la cloison de la salle de bain, à partir de son coin (y 208), portes vers l'ouest : 73 de passage devant.
    # Peinte en India comme les murs ; bandeau en retrait des portes.
    "pax-couloir": dict(pose=Pose("y", 208, 110, -1), prof=37, tringle=180, etageres=(196, 216),
                        chaussures=(), bandeau=1.8, socle_x0=0, role="i", poignee=104),
}

# ================================================================== cotes communes
L, CAISSON, HAUT = 75, 35, 236           # caisson IKEA
SOCLE, RETRAIT = 8, 4                    # plinthe, comme celle du meuble à chaussures ; en retrait des portes et du bout libre
FACADE = 2                               # épaisseur dessinée d'une porte
PORTES = (50, 25)                        # règle IKEA pour un caisson de 75
H_PORTE_PAX = 229.4
JEU = 0.2
# Montage IKEA : le haut des portes au ras du haut du caisson ; ce qui reste, en bas, est la plinthe du caisson, sous son fond.
SOCLE_PAX = round(HAUT - H_PORTE_PAX, 1)
BAS_PORTE = round(SOCLE_PAX - JEU, 1)    # le jeu passe en haut, sous le bandeau
BARRES = (19, 56)                        # les deux barres de la tringle, le long du caisson : cintres de face
EP = 1.8                                 # panneaux du caisson
MANTEAUX = 10
Z1 = SOCLE + HAUT                        # haut du caisson : le meuble haut s'y aligne
PORTE_Z = (round(SOCLE + BAS_PORTE, 1), round(SOCLE + BAS_PORTE + H_PORTE_PAX, 1))


def cotes(version):
    r, c = REGLAGES[version], Cotes()
    c("Caisson PAX, largeur", L, "fiche", "74,8 en vrai", url=PAX)
    c("Caisson PAX, profondeur", CAISSON, "fiche", "35,5 en vrai, sans les portes", url=PAX)
    c("Caisson PAX, hauteur", HAUT, "fiche", "236,4 en vrai", url=PAX)
    c("Porte FORSAND, hauteur", H_PORTE_PAX, "fiche", "", url=FORSAND)
    c("Du mur au nu des portes", r["prof"], "choisie", "caisson, porte et jeu")
    c("Plinthe, hauteur", SOCLE, "choisie", "en retrait de 4")
    c("Plinthe du caisson PAX, sous son fond", SOCLE_PAX, "supposée",
      "hauteur du caisson moins celle des portes ; dessinée sur la notice, sans cote", url=NOTICE)
    c("Bas des portes au-dessus de la plinthe", BAS_PORTE, "supposée",
      "montage IKEA : haut des portes au ras du haut du caisson, lu sur la photo de l'ensemble", url=ENSEMBLE)
    c("Panneaux du caisson PAX", EP, "supposée", "pas sur la fiche ; pour la 3D seulement")
    c("Mur derrière la penderie", "nature inconnue", "supposée", "la fixation au mur en dépend : percer un trou d'essai",
      critique=True)
    return c


# ================================================================== achats
_CAISSON = ("PAX caisson d'armoire 75 × 35 × 236", "604.582.27", 1, 80)
_TRINGLE = ("KOMPLEMENT tringle à habits 75 × 35", "804.464.55", 1, 12)
IKEA = {   # IKEA France, blanc, relevé le 13/11/2026 : (nom, référence, quantité, prix)
    "principale": [
        _CAISSON,
        ("FORSAND porte avec charnières 50 × 229", "692.443.12", 1, 55),
        ("FORSAND porte avec charnières 25 × 229", "292.794.74", 1, 50),
        _TRINGLE,
        ("KOMPLEMENT tablette 75 × 35", "702.779.95", 2, 11),
        ("KOMPLEMENT étagère à chaussures 75 × 35", "802.572.61", 2, 15),
        ("KÖLVATTEN éclairage LED à détecteur, sur pile, 50 cm", "205.689.87", 1, 14.99),
    ],
    "pax-couloir": [
        _CAISSON,
        ("FORSAND porte 50 × 229", "603.910.91", 1, 39),
        ("FORSAND porte 25 × 229", "804.236.04", 1, 34),
        _TRINGLE,
    ],
}
# Portes possibles pour ce caisson, prix avec les charnières. Plum Living : deux portes de 37 × 236 en laque mate (232 € pièce)
# et 2 × 4 charnières KOMPLEMENT (16 € les 4).
PORTES_PAX = [
    ("FORSAND blanc 50 + 25 (retenu)", 105),
    ("FORSAND 50 + ÅHEIM miroir 25", 135),
    ("FARDAL brillant blanc 50 + 25", 180),
    ("Plum Living 2 × 37 laque mate (India possible)", 496),
]
MANQUE = ("la matière, les coupes et la pose de la plinthe et du bandeau : pas de plan de fabrication, donc ni débit ni prix",
          "ce qui porte le caisson sur la plinthe",
          "la fixation au mur (fournie par IKEA pour certains murs) : elle dépend de la nature de la cloison")


# ================================================================== les pièces
def fiche(version):
    r = REGLAGES[version]
    P, fr = r["prof"], r["prof"] - FACADE                      # nu des portes, nu du caisson
    zb = PORTE_Z
    zf = SOCLE + SOCLE_PAX                                     # dessous du fond du caisson
    y0, y1 = EP, L - EP
    ps = [
        Planche("Plinthe", "plinthe", "", (r["socle_x0"], P - RETRAIT), (0, L - RETRAIT), (0, SOCLE), matiere="melamine"),
        Planche("Côté", "côté de la porte de 50", "", (0, fr), (0, EP), (SOCLE, Z1), "z", matiere="melamine"),
        Planche("Côté", "côté de la porte de 25", "", (0, fr), (L - EP, L), (SOCLE, Z1), "z", matiere="melamine"),
        Planche("Bas", "bas du caisson", "", (0, fr), (y0, y1), (zf, zf + EP), matiere="melamine"),
        Planche("Traverse", "plinthe du caisson", "", (fr - EP, fr), (y0, y1), (SOCLE, zf), matiere="melamine"),
        Planche("Haut", "haut du caisson", "", (0, fr), (y0, y1), (Z1 - EP, Z1), matiere="melamine"),
        Planche("Fond", "fond du caisson", "", (0, 0.5), (y0, y1), (zf + EP, Z1 - EP), matiere="melamine"),
        Planche("Bandeau", "bandeau", "", (fr - r["bandeau"], fr) if r["bandeau"] else (0, P), (0, L), (Z1, H), matiere="melamine"),
    ]
    ps += [Planche("Tablette", f"tablette {i + 1}", "", (0.5, fr - 1), (y0, y1), (SOCLE + z, SOCLE + z + EP), matiere="melamine")
           for i, z in enumerate(r["etageres"])]
    ps += [Planche("Étagère à chaussures", f"étagère à chaussures {i + 1}", "", (0.5, fr - 1), (y0, y1), (SOCLE + z, SOCLE + z + EP),
                   matiere="melamine") for i, z in enumerate(r["chaussures"])]
    ps += [Planche("Tringle", f"tringle, barre {i + 1}", "", (1.5, fr - 1), (y - 1, y + 1), (SOCLE + r["tringle"], SOCLE + r["tringle"] + 3.5),
                   "x", matiere="melamine") for i, y in enumerate(BARRES)]
    mobiles, a = [], 0
    for i, l in enumerate(PORTES):
        nom = f"porte de {l}"
        ps.append(Planche("Porte", nom, "", (fr, P), (a + JEU, a + l - JEU), zb, "z", matiere="melamine", mobile=nom))
        mobiles.append(Porte(nom, P - FACADE / 2, a + JEU - FACADE / 2 if i == 0 else a + l - JEU + FACADE / 2, 1 if i == 0 else -1))
        a += l
    return Meuble("Penderie PAX", NATURE, ps, etat=ETAT, mobiles=mobiles, cotes=cotes(version))


# ================================================================== la place dans le couloir
def emprise(version):
    """Le dictionnaire que lisent le plan, les coupes et les textes, dans le repère du couloir."""
    r = REGLAGES[version]
    x0, x1, y0, y1, *_ = r["pose"].boite((0, r["prof"]), (0, L), (0, Z1))
    d = dict(x0=x0, x1=x1, y0=y0, y1=y1, h=HAUT, socle=SOCLE, retrait=RETRAIT, facade=FACADE, portes=PORTES, manteaux=MANTEAUX,
             caisson=CAISSON, z1=Z1, porte_z=PORTE_Z,
             tringle=SOCLE + r["tringle"], etageres=tuple(SOCLE + z for z in r["etageres"]))
    if version == "principale":
        d |= dict(barres=tuple(x0 + b for b in BARRES), chaussures=tuple(SOCLE + z for z in r["chaussures"]))
    return d


def blocs(version):
    """(corps, façades) : les volumes des dessins et des rendus ; le caisson y est plein."""
    r = REGLAGES[version]
    b, P, fr, role = r["pose"].bloc, r["prof"], r["prof"] - FACADE, ("_" if r["role"] else "") + r["role"]
    porte_z = emprise(version)["porte_z"]
    corps = [
        b("socle", "penderie_socle", (r["socle_x0"], P - RETRAIT), (0, L - RETRAIT), (0, SOCLE)),
        b("tall" + role, "penderie", (0, fr), (0, L), (SOCLE, Z1), "③ penderie PAX"),
        b("tall" + role, "bandeau", (fr - r["bandeau"], fr) if r["bandeau"] else (0, P), (0, L), (Z1, H)),
    ]
    joint = PORTES[0]
    facades = [b("facade_p" + r["role"], f"porte_penderie_{k}", (fr, P), (y0 + JEU, y1 - JEU), porte_z)
               for k, (y0, y1) in enumerate(((0, joint), (joint, L)))]
    return corps, facades


def poignees(version):
    """Barres verticales de part et d'autre du joint des portes."""
    r = REGLAGES[version]
    P, z = r["prof"], SOCLE + r["poignee"]
    return [r["pose"].poignee(f"penderie_{dy}", (P, P + 1.5), (PORTES[0] + dy, PORTES[0] + dy + 1), (z, z + 24)) for dy in (-6, 5)]
