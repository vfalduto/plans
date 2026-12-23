"""La penderie de l'entrée : un caisson IKEA PAX 75 × 35 × 236, acheté puis modifié (cale dessous, bandeau au plafond).

La même penderie sert aux deux versions de l'entrée ; REGLAGES dit ce qui change : le mur, la hauteur des portes, le
rangement et la teinte. Tout ce qui lui est propre est ici : cotes et leur origine, pièces, achats IKEA, place dans le
couloir, volumes des dessins et des rendus. Guide : docs/meubles.md. Pas encore de plan pour la cale et le bandeau :
voir MANQUE.

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur depuis la porte de 50, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche, Porte, cote
from pieces.entree.piece import H, PLINTHE_MUR
from pieces.entree.pose import Pose

NATURE, ETAT = "modifié", "à acheter ; cale et bandeau à concevoir"
RELEVE = "13/11/2026"
PAX = "https://www.ikea.com/fr/fr/p/pax-caisson-darmoire-blanc-60458227/"
FORSAND = "https://www.ikea.com/fr/fr/p/forsand-porte-blanc-60391091/"
NOTICE = "https://www.ikea.com/fr/fr/assembly_instructions/pax-caisson-darmoire-blanc__AA-2174072-9-101.pdf"
ENSEMBLE = "https://www.ikea.com/fr/fr/p/pax-forsand-combinaison-armoire-blanc-blanc-s69502612/"   # le même caisson de 75, avec ses portes
TRINGLE = "https://www.ikea.com/fr/fr/p/komplement-tringle-a-habits-blanc-80446455/"

# ================================================================== ce qui change d'une version à l'autre
# prof : du mur au nu des portes ; bandeau : son épaisseur (vide, toute la profondeur du caisson), toujours en retrait des portes ; retour : le même panneau, du bandeau au mur, au bout de la porte de 25 ; role : suffixe du rôle des volumes, « i » pour une penderie peinte en India.
REGLAGES = {
    # Contre la face nord de la salle de bain, à partir de la cloison (x 110) : la seule largeur qui tienne dans les 84 (un
    # caisson de 100 mangerait l'huisserie de la salle de bain à x 200) ; 9 libres à l'est.
    "principale": dict(pose=Pose("x", 110, 208, -1), prof=38, tringle=195, etageres=(200, 218),
                       chaussures=(10, 32), bandeau=None, retour=False, role="", poignee=108),
    # Contre la cloison de la salle de bain, à partir de son coin (y 208), portes vers l'ouest : 73 de passage devant.
    # Peinte en India comme les murs.
    "pax-couloir": dict(pose=Pose("y", 208, 110, -1), prof=37, tringle=180, etageres=(196, 216),
                        chaussures=(), bandeau=1.8, retour=True, role="i", poignee=104),
}

# ================================================================== cotes communes
L, CAISSON, HAUT = 75, 35, 236           # caisson IKEA
SOCLE = 8                                # ce qui se voit sous les portes : la hauteur de la plinthe du meuble en bois voisin
FACADE = 2                               # épaisseur dessinée d'une porte
PORTES = (50, 25)                        # règle IKEA pour un caisson de 75
H_PORTE_PAX = 229.4
JEU = 0.2
# Montage IKEA : le haut des portes au ras du haut du caisson ; ce qui reste, en bas, est la plinthe du caisson, sous son fond.
SOCLE_PAX = round(HAUT - H_PORTE_PAX, 1)
BAS_PORTE = round(SOCLE_PAX - JEU, 1)    # le jeu passe en haut, sous le bandeau
BARRE = L / 2                            # l'unique barre de la tringle, au milieu de son cadre, d'avant en arrière : cintres de face
EP = 1.8                                 # panneaux du caisson
VETEMENTS = "environ 4 vestes et 8 chemises, 12 kg au plus"    # fiche de la tringle, relevée le 23/12/2026
CADRE = dict(l=71.1, p=33.3, h=3.5, ep=1.5)                    # tringle KOMPLEMENT : son cadre ; ep, lue sur la photo
TASSEAU = 2                              # carré : porte le bandeau et son retour, vissé par l'intérieur du caisson
CALE = round(SOCLE - BAS_PORTE, 1)       # une plaque sous tout le caisson : ses côtés et ses quatre pieds réglables y portent
Z1 = round(CALE + HAUT, 1)               # haut du caisson
PORTE_Z = (SOCLE, round(SOCLE + H_PORTE_PAX, 1))
RETRAIT = FACADE                         # la plinthe du caisson est au nu du caisson, derrière les portes


def cotes(version):
    r, c = REGLAGES[version], Cotes()
    c("Caisson PAX, largeur", L, "fiche", "74,8 en vrai", url=PAX)
    c("Caisson PAX, profondeur", CAISSON, "fiche", "35,5 en vrai, sans les portes", url=PAX)
    c("Caisson PAX, hauteur", HAUT, "fiche", "236,4 en vrai", url=PAX)
    c("Porte FORSAND, hauteur", H_PORTE_PAX, "fiche", "", url=FORSAND)
    c("Du mur au nu des portes", r["prof"], "choisie", "caisson, porte et jeu")
    c("Plinthe visible sous les portes", SOCLE, "choisie", "celle du meuble en bois voisin")
    c("Cale sous le caisson", CALE, "choisie",
      "une plaque ; ses quatre pieds rattrapent le sol. Mesurer le caisson monté avant de la choisir : avec les cotes exactes de la fiche, 1 suffirait",
      critique=True, url=NOTICE)
    c("Plinthe des murs, derrière le caisson", f"{cote(PLINTHE_MUR['h'])} × {cote(PLINTHE_MUR['ep'])}", "supposée",
      "le caisson descend devant elle : la couper sur sa largeur", critique=True)
    c("Plinthe du caisson PAX, sous son fond", SOCLE_PAX, "supposée",
      "hauteur du caisson moins celle des portes ; dessinée sur la notice, sans cote", url=NOTICE)
    c("Bas des portes au-dessus du bas du caisson", BAS_PORTE, "supposée",
      "montage IKEA : haut des portes au ras du haut du caisson, lu sur la photo de l'ensemble", url=ENSEMBLE)
    c("Cadre de la tringle", f"{cote(CADRE['l'])} × {cote(CADRE['p'])} × {cote(CADRE['h'])}", "fiche", "une seule barre, au milieu ; épaisseur du cadre lue sur la photo", url=TRINGLE)
    if r["retour"]:
        c("Bandeau et son retour", f"{cote(r['bandeau'])} d'épaisseur, {cote(round(H - Z1, 1))} de haut", "choisie",
          "à couper après avoir mesuré le plafond, la penderie en place", critique=True)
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
MANQUE = ("la matière et les coupes du bandeau : pas de plan de fabrication, donc ni débit ni prix",
          "la cale : son panneau et son prix, à fixer une fois le caisson monté et mesuré",
          "la fixation au mur (fournie par IKEA pour certains murs) : elle dépend de la nature de la cloison")


# ================================================================== les pièces
def _cadre(version):
    """(x, y) du cadre de la tringle, entre les côtés du caisson, 1 en retrait de son nu."""
    avant, y = REGLAGES[version]["prof"] - FACADE - 1, (L - CADRE["l"]) / 2
    return (round(avant - CADRE["p"], 2), avant), (round(y, 2), round(L - y, 2))


def fiche(version):
    r = REGLAGES[version]
    P, fr = r["prof"], r["prof"] - FACADE                      # nu des portes, nu du caisson
    zb = PORTE_Z
    zf = CALE + SOCLE_PAX                                      # dessous du fond du caisson
    zt = round(CALE + r["tringle"], 1)
    zt = (zt, round(zt + CADRE["h"], 1))
    (xt, yt), e = _cadre(version), CADRE["ep"]
    y0, y1 = EP, L - EP
    ps = [
        Planche("Cale", "cale", "", (0, fr), (0, L), (0, CALE), matiere="melamine"),
        Planche("Côté", "côté de la porte de 50", "", (0, fr), (0, EP), (CALE, Z1), "z", matiere="melamine"),
        Planche("Côté", "côté de la porte de 25", "", (0, fr), (L - EP, L), (CALE, Z1), "z", matiere="melamine"),
        Planche("Bas", "bas du caisson", "", (0, fr), (y0, y1), (zf, zf + EP), matiere="melamine"),
        Planche("Plinthe", "plinthe du caisson", "", (fr - EP, fr), (y0, y1), (CALE, zf), matiere="melamine"),
        Planche("Haut", "haut du caisson", "", (0, fr), (y0, y1), (Z1 - EP, Z1), matiere="melamine"),
        Planche("Fond", "fond du caisson", "", (0, 0.5), (y0, y1), (zf + EP, Z1 - EP), matiere="melamine"),
        Planche("Bandeau", "bandeau", "", (fr - r["bandeau"], fr) if r["bandeau"] else (0, fr), (0, L), (Z1, H), matiere="melamine"),
    ]
    ps += [Planche("Tablette", f"tablette {i + 1}", "", (0.5, fr - 1), (y0, y1), (CALE + z, CALE + z + EP), matiere="melamine")
           for i, z in enumerate(r["etageres"])]
    ps += [Planche("Étagère à chaussures", f"étagère à chaussures {i + 1}", "", (0.5, fr - 1), (y0, y1), (CALE + z, CALE + z + EP),
                   matiere="melamine") for i, z in enumerate(r["chaussures"])]
    ps += [Planche("Cadre", f"tringle, cadre {i + 1}", "", x, y, zt, matiere="melamine") for i, (x, y) in enumerate((
        ((xt[0], xt[0] + e), yt), ((xt[1] - e, xt[1]), yt),
        ((xt[0] + e, xt[1] - e), (yt[0], yt[0] + e)), ((xt[0] + e, xt[1] - e), (yt[1] - e, yt[1]))))]
    ps.append(Planche("Tringle", "tringle, barre", "", (xt[0] + e, xt[1] - e), (BARRE - 1, BARRE + 1), (zt[0] + 0.75, zt[0] + 2.75), "x", matiere="melamine"))
    if r["retour"]:
        # deux tasseaux à plat sur le haut du caisson, derrière le bandeau et son retour ; vis par-dessous, portes ouvertes
        xb, t = fr - r["bandeau"], TASSEAU
        ps += [Planche("Retour", "bandeau, retour", "", (0, xb), (L - r["bandeau"], L), (Z1, H), matiere="melamine"),
               Planche("Tasseau", "tasseau du bandeau", "", (xb - t, xb), (y0, y1), (Z1, Z1 + t), matiere="melamine"),
               Planche("Tasseau", "tasseau du retour", "", (1, xb - t), (y1 - t, y1), (Z1, Z1 + t), matiere="melamine")]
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
    d = dict(x0=x0, x1=x1, y0=y0, y1=y1, h=HAUT, socle=SOCLE, cale=CALE, retrait=RETRAIT, facade=FACADE, portes=PORTES, vetements=VETEMENTS,
             caisson=CAISSON, z1=Z1, porte_z=PORTE_Z,
             tringle=round(CALE + r["tringle"], 1), etageres=tuple(round(CALE + z, 1) for z in r["etageres"]))
    cx0, cx1, cy0, cy1, *_ = r["pose"].boite(*_cadre(version), (0, 1))
    d["cadre"] = dict(x0=cx0, x1=cx1, y0=cy0, y1=cy1, h=CADRE["h"])
    if version == "principale":
        d |= dict(chaussures=tuple(round(CALE + z, 1) for z in r["chaussures"]))
    return d


def blocs(version):
    """(corps, façades) : les volumes des dessins et des rendus ; le caisson y est plein."""
    r = REGLAGES[version]
    b, P, fr, role = r["pose"].bloc, r["prof"], r["prof"] - FACADE, ("_" if r["role"] else "") + r["role"]
    porte_z = emprise(version)["porte_z"]
    corps = [
        b("socle", "penderie_cale", (0, fr), (0, L), (0, CALE)),
        b("tall" + role, "penderie", (0, fr), (0, L), (CALE, Z1), "③ penderie PAX"),
        b("socle", "penderie_plinthe", (fr - EP, fr), (0, L), (CALE, SOCLE)),
        b("tall" + role, "bandeau", (fr - r["bandeau"], fr) if r["bandeau"] else (0, fr), (0, L), (Z1, H)),
    ]
    if r["retour"]:
        corps.append(b("tall" + role, "bandeau_retour", (0, fr - r["bandeau"]), (L - r["bandeau"], L), (Z1, H)))
    joint = PORTES[0]
    facades = [b("facade_p" + r["role"], f"porte_penderie_{k}", (fr, P), (y0 + JEU, y1 - JEU), porte_z)
               for k, (y0, y1) in enumerate(((0, joint), (joint, L)))]
    return corps, facades


def poignees(version):
    """Barres verticales de part et d'autre du joint des portes."""
    r = REGLAGES[version]
    P, z = r["prof"], CALE + r["poignee"]
    return [r["pose"].poignee(f"penderie_{dy}", (P, P + 1.5), (PORTES[0] + dy, PORTES[0] + dy + 1), (z, z + 24)) for dy in (-6, 5)]
