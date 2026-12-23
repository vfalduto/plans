# Chambre-bureau, aménagement : bureau et chambre d'amis, proposition P1 de rangements.py (V3). La pièce est dans ../piece.py, la
# place des meubles dans p1.py, les meubles dans meubles/*_bureau.py.
#
# Ce fichier ne contient que des données. Toute modification se fait ici, jamais dans le HTML.

from commun.modele import Annexe, Changement, Document, Variante
from pieces.bureau.amenagement import dessin, mesures, rangements, variantes

VERSION = "V3.3"

CHANGEMENTS = [
    ("V3.3", "23/12/2026", "Onglet 3D : de vraies formes à la place des volumes simples, aux mêmes cotes : bureau, chaise à roulettes, armoire "
     "et ses poignées, lit coffre et sa literie, tablette, porte du couloir, fenêtre, valise. Un écran, une lampe et des rideaux courts sont ajoutés pour "
     "l'image : indicatifs, ni sur le plan, ni dans les contrôles. Aucune cote ne change."),
    ("V3.2", "22/12/2026", "Onglet Contrôles : ouvertures et chevauchements essayés, passages, porte de 73 ou de 77, armoire avec ses portes "
     "et lit avec un cadre, porte à fond contre le mur, coffre du lit, fixation de l'armoire, fenêtre, lumière et prises du bureau, cotes "
     "supposées. Les dégagements y passent, avec toutes les solutions ; ils quittent l'onglet Explication."),
    ("V3.1", "22/12/2026", "Onglet 3D : la pièce, les meubles de P1 et tout ce qui s'ouvre (porte du couloir, portes de l'armoire, "
     "sommier du lit coffre, fenêtre). Les murs devant s'effacent ; toucher un élément donne ses mesures. Deux cases montrent la place "
     "de la chaise reculée et la porte rabattue contre le mur est. Fenêtre à deux battants et sommier levé de 45° : supposés."),
    ("V3", "22/12/2026", "Le plan passe à la proposition P1, sans travaux : bureau au mur nord, armoire de 75 × 35 près de l'entrée, lit "
     "coffre au mur sud avancé de 15 pour une tête de lit-tablette, valise dans le décroché. Quatre élévations, avec des hauteurs "
     "supposées. L'explication donne les dégagements calculés et leurs solutions : 50 devant l'armoire quand la porte passe, 52,4 "
     "entre la chaise reculée et la porte ouverte. Une fiche par meuble, qui dit ce qui manque. Pages Rangements et Propositions : "
     "tous les chiffres sont recalculés depuis le relevé du 20/11/2026, et P1 est marquée choisie. Page Mesures : ne déborde plus "
     "sur téléphone."),
    ("V2.5", "22/12/2026", "Recul de la chaise : 75 partout pour la variante B. Les textes des pages Propositions et "
     "Rangements disaient encore 60, un reste du plan du logement ; avec les mesures relevées sur place, la chaise "
     "reculée de 75 s'arrête 2 cm avant la porte ouverte."),
    ("V2.4", "20/11/2026", "Mesures relevées sur place reportées : pièce de 225,4 × 378 (au lieu de 209,1 × 375,4), "
     "9,31 m² pour 9,20 au DPE ; porte à 85 du mur nord, fenêtre à 25, décroché de 60 × 112 commençant à 202, puis 18 "
     "jusqu'au mur sud. Côté est plus long de 2,4 que le côté ouest : le plan garde l'est. Variante B : bureau centré "
     "sur la fenêtre, 86 entre bureau et lit, 80 devant la porte, 95 au pied du lit ; la chaise recule de 75 hors du "
     "débattement de la porte. Textes des pages Propositions et Rangements à revoir."),
    ("V2.3", "20/11/2026", "Page à part « Mesures » (mesures.html) : chaque mesure de la pièce porte une lettre "
     "(A à S, dont les diagonales et les hauteurs non relevées), le tableau prend la mesure prise sur place, contrôle "
     "côtés opposés, diagonales et surface contre le DPE, et donne un texte à recopier."),
    ("V2.2", "20/11/2026", "Page « Rangements » refaite en priorité aux déplacements : diagnostic de B (la porte balaie "
     "0,53 m² à l'entrée, la chaise sous la fenêtre recule dans ce débattement, pas de chevet), règles de dégagement "
     "sourcées, trois propositions vérifiées. P1 sans travaux (bureau au nord, armoire de 75 × 35, lit coffre, tête "
     "de lit-tablette, valise dans le décroché) ; P2 porte coulissante en applique et armoire de 75 × 58 "
     "(recommandée) ; P3 lit escamotable sur le mur sud."),
    ("V2.1", "20/11/2026", "Page à part « Rangements » (rangements.html) : trois façons d'ajouter du rangement à la "
     "variante B. R1, armoire de 75 × 58 dans l'angle nord-est et tiroirs sous le lit ; R2, bureau au mur nord, "
     "armoire, étagère basse sous la fenêtre et bibliothèque dans le décroché ; R3, rien au sol (lit coffre, étagères "
     "hautes, patères)."),
    ("V2", "20/11/2026", "Variante B retenue : lit de 140 × 190 en long contre le mur sud, tête à l'est, et bureau de "
     "130 × 75 sous la fenêtre, chaise face à la fenêtre. Le plan les montre avec les passages (84 entre le bureau et "
     "le lit, 79 devant la porte, 78 au pied du lit dans le décroché). Cotes des murs sorties de la pièce."),
    ("V1.1", "20/11/2026", "Plan à reprendre : le DPE annonce 9,20 m² pour la pièce, le plan en donne 8,7 ; mesures à "
     "refaire. Page à part « Propositions » (variantes.html) : trois aménagements en chambre d'amis, lit de 140 et "
     "bureau de 130 × 75, avec leurs passages et une comparaison."),
    ("V1", "20/11/2026", "Plan des murs de la pièce ouest, future chambre-bureau, d'après le plan du logement du "
     "27/10/2026 (« Cuisine » sur ce plan) : 209,1 × 375,4, décroché de 59,4 × 116 au sud de la fenêtre, fenêtre de "
     "124, porte de 73 ouverte dans la pièce. Pas encore de meubles."),
]


def _document():
    # import ici : vues importe ce module
    from pieces.bureau.amenagement import vues
    changements = tuple(Changement(*c) for c in CHANGEMENTS)
    return Document(piece="bureau", id="amenagement", nom="Aménagement", type="amenagement",
                    variantes=(Variante("", "Principale", VERSION, changements),),
                    generer=vues.vues, css=dessin.CSS + variantes.MEUBLES_CSS + rangements.MEUBLES_CSS,
                    annexes=(Annexe("variantes.html", variantes.page), Annexe("rangements.html", rangements.page),
                             Annexe("mesures.html", mesures.page)))


def __getattr__(nom):
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = _document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
