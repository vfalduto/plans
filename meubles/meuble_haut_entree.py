"""Le meuble haut de l'entrée : la même forme que le meuble dessous, un bout plein arrondi, un caisson à deux portes de placard,
un fileur jusqu'au plafond.

Il sert aux deux versions de l'entrée ; REGLAGES dit ce qui change : le meuble qu'il suit, sa hauteur, la colonne technique
et le nu du fileur. Meuble à fabriquer : le bois n'est pas choisi (BOIS, dans meubles/meuble_chaussures.py), il n'y a donc ni
débit, ni achats. CONCEPTION dit ce qui vaut pour tous les bois, MANQUE ce qui reste à décider. Guide : docs/meubles.md. (Le meuble haut de la salle de bain est un autre meuble.)

Cotes en cm. Repère du meuble : x du mur vers la pièce, y le long du mur depuis le bout arrondi, z depuis le sol fini.
"""
from commun.meuble import Cotes, Meuble, Planche, Porte, cote
from meubles import banc_chaussures, meuble_chaussures, penderie_pax
from pieces.entree.piece import H
from pieces.entree.pose import Pose  # noqa: F401  (type de REGLAGES[…]["pose"])

NATURE, ETAT = "fabriqué", "conception faite, bois à choisir ; pas encore de plan de fabrication"

# ================================================================== ce qui change d'une version à l'autre
# suit : le meuble dessous, dont il prend la profondeur, la longueur, l'arrondi et la place ; plein : le bout plein ;
# ya : début du caisson à deux portes ; entre les deux, la colonne technique ; fileur : son retrait par rapport aux portes.
REGLAGES = {
    # Colonne technique pour la box internet et la domotique, juste après l'arrondi : porte de 26 à poussoir.
    "principale": dict(suit=meuble_chaussures, plein=meuble_chaussures.R, ya=38, z0=180, fileur=0, etiq="meuble haut"),
    "pax-couloir": dict(suit=banc_chaussures, plein=banc_chaussures.PLEIN, ya=banc_chaussures.PLEIN, z0=195,
                        fileur=banc_chaussures.FACADE, etiq="④ meuble haut"),
}
for _r in REGLAGES.values():
    _r.update(pose=_r["suit"].POSE, prof=_r["suit"].P, long=_r["suit"].L, r=_r["suit"].R)

# ================================================================== cotes communes
Z1 = penderie_pax.Z1                     # le haut du caisson PAX : les deux fileurs partent de la même ligne
FACADE = 2
EP = 1.8
JEU = 0.2


def cotes(version):
    r, c = REGLAGES[version], Cotes()
    c("Profondeur", r["prof"], "choisie", "celle du meuble dessous")
    c("Longueur", r["long"], "choisie", "celle du meuble dessous")
    c("Bas du meuble", r["z0"], "choisie", "depuis le sol")
    c("Haut du caisson", Z1, "choisie", "celui du caisson PAX ; fileur au-dessus")
    c("Hauteur sous plafond", H, "supposée", "reprise de la salle de bain ; 254,5 mesurés dans le salon : mesurer avant de couper le fileur",
      critique=True)
    c("Épaisseur des panneaux", EP, "supposée", "pour la 3D et le poids : le dessin montre un caisson plein", critique=True)
    c("Cloison derrière le meuble", "nature inconnue", "supposée",
      "plaque de plâtre, carreau ou brique : percer un trou d'essai avant de choisir la fixation", critique=True)
    return c


MANQUE = ("le choix du bois : débit, panneaux et prix en dépendent",
          "les tablettes : aucune n'est dessinée",
          "les charnières et le poussoir, choisis avec le bois des portes",
          "la fixation au mur : un trou d'essai d'abord, puis la charge lue sur la fiche de la fixation")

# ce qui vaut pour tous les bois ; écrit pour la version principale
CONCEPTION = (
    ("Accroche : deux tasseaux biseautés, sur toute la longueur",
     "Un tasseau vissé au mur, chant du haut en biais vers le mur ; son jumeau, retourné, vissé et collé sous le dessus des deux caissons. Le meuble se pose dessus "
     "et son poids le serre contre le mur. Les côtés s'entaillent à l'arrière pour laisser passer les tasseaux : ils restent contre le mur, d'aplomb. Le tasseau du mur se perce où le mur est solide, pas où le "
     "meuble l'impose : autant de points qu'il en faut. Une vis, de l'intérieur du placard, empêche de le soulever."),
    ("Mur : à connaître avant tout",
     "Percer un trou d'essai à la hauteur du tasseau et regarder la poussière : rouge, de la brique ; blanche, du plâtre, plein ou en plaque creuse. "
     "Brique pleine ou béton : fixer directement. Carreau de plâtre : une fixation dont la fiche donne la charge dans le carreau de plâtre. Plaque creuse : "
     "viser les montants derrière, pas la plaque seule. Ensuite seulement, comparer la charge écrite sur la fiche au poids du meuble plein. "
     "Aucune charge n'est annoncée ici, aucune cheville n'est supposée."),
    ("Si le mur ne suffit pas",
     "Trois solutions. <br><b>Renforcer la cloison</b> : l'ouvrir et poser une planche entre les montants ; rien ne se voit ensuite, mais il faut refaire le mur. "
     "<br><b>Porter le meuble au sol</b> : prolonger ses côtés jusqu'au plateau du meuble à chaussures ; l'aspect change, l'espace entre les deux devient une niche. "
     "<br><b>Renoncer au meuble haut</b> ou le remplacer par une étagère légère."),
    ("Ordre de pose", "Le tasseau du mur, de niveau ; les caissons sans leurs portes, à deux personnes ; la vis de sécurité ; les deux caissons vissés ensemble ; le "
     "bout arrondi, vissé depuis la colonne technique ; les portes ; le fileur en dernier, coupé après avoir mesuré le plafond. Chaque vis se serre de l'intérieur."),
    ("Bout arrondi", "Les mêmes lames debout que le meuble à chaussures, coupées avec le même réglage de scie : l'arrondi se suit de l'un à l'autre."),
)


def _ouvrants(version):
    """(nom, début, fin, charnières au début ou à la fin, nom du volume) : la porte de la colonne technique, puis celles du placard."""
    r = REGLAGES[version]
    m = (r["ya"] + r["long"]) / 2
    m = int(m) if m == int(m) else m
    bouts = ("nord", "sud") if r["pose"].long == "y" else ("ouest", "est")
    tech = [("porte technique", r["plein"], r["ya"], 1, "mh_porte_tech")] if r["ya"] > r["plein"] else []
    return tech + [(f"porte {bouts[0]}", r["ya"], m, 1, "mh_porte_0"), (f"porte {bouts[1]}", m, r["long"], -1, "mh_porte_1")]


# ================================================================== les pièces
def fiche(version):
    """Panneaux du caisson déduits du dessin ; aucun n'est au débit tant que le plan de fabrication n'existe pas."""
    r = REGLAGES[version]
    P, L, z0, fr = r["prof"], r["long"], r["z0"], r["prof"] - FACADE
    ps = [Planche("Bout arrondi", "bout arrondi", "", (0, P), (0, r["plein"]), (z0, Z1), "z", matiere="chene"),
          Planche("Fileur", "fileur", "", (0, P - r["fileur"]), (0, L), (Z1, H), matiere="chene")]
    caissons = [("placard", r["ya"], L)]
    if r["ya"] > r["plein"]:
        caissons.insert(0, ("colonne technique", r["plein"], r["ya"]))
    for nom, a, b in caissons:
        ps += [Planche("Côté", f"{nom}, côté {i + 1}", "", (0, fr), y, (z0, Z1), "z", matiere="chene") for i, y in enumerate(((a, a + EP), (b - EP, b)))]
        ps += [Planche(q, f"{nom}, {q.lower()}", "", (0, fr), (a + EP, b - EP), z, matiere="chene")
               for q, z in (("Bas", (z0, z0 + EP)), ("Haut", (Z1 - EP, Z1)))]
    mobiles = []
    for nom, a, b, sens, _ in _ouvrants(version):
        ps.append(Planche("Porte", nom, "", (fr, P), (a + JEU, b - JEU), (z0 + JEU, Z1 - JEU), "z", matiere="chene_v", mobile=nom))
        mobiles.append(Porte(nom, P - FACADE / 2, a + JEU - FACADE / 2 if sens > 0 else b - JEU + FACADE / 2, sens))
    return Meuble("Meuble haut", NATURE, ps, etat=ETAT, mobiles=mobiles, cotes=cotes(version))


# ================================================================== la place dans le couloir
def emprise(version):
    """Le dictionnaire que lisent le plan, les coupes et les textes, dans le repère du couloir."""
    r = REGLAGES[version]
    d = r["pose"].debut
    x0, x1, y0, y1, *_ = r["pose"].boite((0, r["prof"]), (0, r["long"]), (r["z0"], Z1))
    portes = [(d + a, d + b) for nom, a, b, *_ in _ouvrants(version) if nom != "porte technique"]
    e = dict(x0=x0, x1=x1, y0=y0, y1=y1, z0=r["z0"], z1=Z1, facade=FACADE, r=r["r"], fileur=(Z1, H), portes=portes)
    if r["pose"].long == "y":
        # dedans : l'intérieur de la colonne technique (largeur, profondeur, hauteur)
        return e | dict(ya=d + r["ya"], yb=y1, tech=(d + r["plein"], d + r["ya"]),
                        dedans=(r["ya"] - r["plein"] - 2 * EP, r["prof"] - FACADE, Z1 - r["z0"] - 2 * EP))
    return e | dict(xa=d + r["ya"])


def blocs(version):
    """(corps, façades) : les volumes des dessins et des rendus ; les caissons y sont pleins."""
    r = REGLAGES[version]
    b, P, L, z, fr = r["pose"].bloc, r["prof"], r["long"], (r["z0"], Z1), r["prof"] - FACADE
    corps = [b("caisson", "mh_technique", (0, fr), (r["plein"], r["ya"]), z)] if r["ya"] > r["plein"] else []
    corps += [
        b("angle", "mh_angle", (0, P), (0, r["plein"]), z, arrondi=r["r"]),
        b("caisson", "mh_caisson", (0, fr), (r["ya"], L), z, r["etiq"]),
        b("caisson", "mh_fileur", (0, P - r["fileur"]), (0, L), (Z1, H), arrondi=r["r"] - r["fileur"]),
    ]
    facades = [b("facade", nom, (fr, P), (y0 + JEU, y1 - JEU), (r["z0"] + JEU, Z1 - JEU)) for _, y0, y1, _, nom in _ouvrants(version)]
    return corps, facades


def poignees(version):
    """Barres verticales en bas des portes, à portée de main, de part et d'autre du joint."""
    r = REGLAGES[version]
    P, joint = r["prof"], (r["ya"] + r["long"]) / 2
    return [r["pose"].poignee(f"mh_{dy}", (P, P + 1.5), (joint + dy, joint + dy + 1), (r["z0"] + 3, r["z0"] + 15)) for dy in (-5, 4)]
