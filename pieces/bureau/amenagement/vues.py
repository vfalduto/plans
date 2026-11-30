"""Vues de l'aménagement de la chambre-bureau (une seule variante, d'id vide).

Plan (murs, cotes, meubles de la variante retenue de variantes.py, lit et bureau touchables) et Explication. Ni
élévations ni rendus : onglets grisés.
"""
from commun.blocs import Zone, a_verifier, chiffres, tete, vue_lecture, vue_plan, zones_svg
from commun.modele import Vue
from pieces.bureau import piece
from pieces.bureau.amenagement import dessin, variantes as V

CHAPO = ("La pièce ouest devient une chambre d'amis avec bureau. Le lit de 140 est en long contre le mur sud, tête "
         "à l'est, et laisse libre tout le milieu de la pièce ; le bureau de 130 × 75 est sous la fenêtre, face à "
         "elle. C'est la variante B des propositions. Les cotes des murs viennent du plan du logement du 27/10/2026 "
         "(la pièce y s'appelle « Cuisine »), corrigées par le relevé sur place du 20/11/2026 (page « Relevé des mesures »). "
         "L'historique est sur sa propre page (<a href=\"historique.html\">Changements</a>).")

# Page à part des propositions d'aménagement (annexe du document).
LIENS = (("variantes.html", "Propositions d’aménagement"), ("rangements.html", "Rangements"),
         ("mesures.html", "Relevé des mesures"))

POINTS = [
    "<b>Surface</b> : 9,31 m² d'après le relevé du 20/11/2026, pour 9,20 au DPE (le plan du logement en donnait 8,7).",
    "<b>Équerre</b> : le côté est (85 + 73 + 220 = 378) dépasse le côté ouest (25 + 124 + 53 + 112 + 61,6 = 375,6) "
    "de 2,4. Le plan garde le côté est : le retour sud du décroché y fait 64 au lieu de 61,6. Le mur sud relevé "
    "(244,5) dépasse de 1,1 celui du plan (243,4). Les diagonales n'ont pas été prises : elles trancheraient.",
    "<b>Épaisseur des murs</b> : lue au trait sur le plan du logement (façade 30, mur sud 25, cloisons 10). Elle ne "
    "change rien à l'intérieur de la pièce.",
    "<b>Décroché</b> : 60 de profondeur sur 112, puis 18 (60 − 42) jusqu'au mur sud. Le plan du logement n'y "
    "montre ni fenêtre ni porte : mur plein.",
    "<b>Fenêtre</b> : 124 de large à 25 du mur nord ; type d'ouverture, allège et linteau à relever.",
    "<b>Hauteur sous plafond</b>, <b>radiateur</b>, <b>prises et interrupteur</b> : non relevés.",
    "<b>Porte</b> : passage de 73, paumelles au sud, ouverture dans la pièce (plan du logement). Le vantail ouvert "
    "occupe 73 × 73 le long du mur est.",
]


def _zones(v):
    li, bu = v["lit"], v["bureau"]
    return [
        Zone(id="lit", titre=f"Lit {V.LIT[0]} × {V.LIT[1]}", emprise=(li["x0"], li["y0"], li["x1"], li["y1"]),
             cotes=f"{V.LIT[0]} × {V.LIT[1]}",
             texte="Lit d'amis, dessiné à la taille du matelas (un cadre ajoute 5 à 10 cm). En long contre le mur sud, "
                   "tête au mur est : on le prend par son grand côté nord, 80 cm devant la porte ; à deux, celui du "
                   "fond passe par-dessus. Au pied, le décroché fait un coin de 95 cm (valise, chaise)."),
        Zone(id="bureau", titre=f"Bureau {V.BUREAU[0]} × {V.BUREAU[1]}", emprise=(bu["x0"], bu["y0"], bu["x1"], bu["y1"]),
             cotes=f"{V.BUREAU[0]} × {V.BUREAU[1]}",
             texte="Le bureau existant (cotes de mémoire), sous la fenêtre et centré sur elle : lumière de face, vue "
                   "dehors. Allège à vérifier : le plateau est à 75 environ. La chaise recule de 75 et s'arrête 2 cm "
                   "avant le débattement de la porte ; 86 cm restent entre le bureau et le lit."),
    ]


def vues(variante: str) -> dict[str, Vue]:
    v = V.variante(V.RETENUE)
    zones = _zones(v)
    plan = dessin.plan_svg(dessin.ALT, meubles=V.meubles_svg(v), zones=zones_svg(zones))
    de = piece.DECROCHE
    stats = [(f'{piece.SURFACE:.1f} m²'.replace(".", ","), "surface au sol"),
             (f'{dessin._n(piece.L)} × {dessin._n(piece.P)}', "largeur × longueur (cm)"),
             (f'{dessin._n(-de["x"])} × {dessin._n(de["y1"] - de["y0"])}', "décroché au sud de la fenêtre (cm)"),
             (dessin._n(piece.FENETRE["y1"] - piece.FENETRE["y0"]), "largeur de la fenêtre (cm)")]
    return {
        "plan": vue_plan(plan, zones, dessin.legende(), calques=(("cotes", "Cotes"), ("passages", "Passages libres"))),
        "coupes": Vue("coupes", [], vide="Pas encore d'élévation"),
        "iso": Vue("iso", [], vide="Pas de modèle 3D"),
        "camera": Vue("camera", [], vide="Pas de modèle 3D"),
        "explication": vue_lecture("explication", tete(CHAPO, liens=LIENS) + chiffres(stats)
                                   + a_verifier(POINTS, titre="À relever sur place")),
    }
