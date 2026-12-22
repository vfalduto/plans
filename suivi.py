"""Suivi global du projet : où en est chaque pièce, les choix à faire, ce qu'il reste à vérifier sur place.

Écrit la page site/suivi.html (commun/suivi.py), avec un lien dans le menu. Ce fichier ne contient que des données : un choix
fait passe de CHOIX à DECIDES. Le dépôt est public : rien de personnel ici. Cotes en centimètres.
"""
from commun.suivi import Choix, Decide, Etat, Suivi

SALLE_DE_BAIN, SALON, ENTREE = "Salle de bain", "Salon", "Entrée"

SUIVI = Suivi(
    date="22/12/2026",
    choix=(
        Choix(SALON, "comment accrocher les tablettes des étagères ?", "salon/etageres/#explication",
              "L'accroche dessinée ferait fendre le chêne. Ne rien acheter avant ce choix.", (
                  ("Cornières noires sous les tablettes", "Presque le dessin actuel. 122,50 €, sans boulons ni montants. 22,5 de "
                   "profondeur pour les livres au lieu de 25 ; les tablettes de 244 et 189 dépassent la longueur conseillée. "
                   "À confirmer par un essai."),
                  ("Crémaillère et consoles noires", "Plus visibles, faciles à régler. 145,40 €, sans bois ni vis, prix lus en Belgique."),
                  ("Système du commerce", "Rien à fabriquer, mais un autre meuble. Aucun des trois modèles regardés ne convient "
                   "vraiment.")), conseil=0),
        Choix(SALON, "quelle épaisseur pour les tablettes des étagères ?", "salon/etageres/#explication",
              "Dessinées à 2,7, alors que le plan de chêne de la liste d'achats fait 2,6.", (
                  ("2,6", "On garde le plan de chêne prévu."),
                  ("2,7", "Il faut trouver un autre plan de chêne.")), conseil=0),
        Choix(ENTREE, "quel bois pour le meuble à chaussures et le meuble haut ?", "entree/amenagement/",
              "Prix des panneaux des deux meubles, sans le plan de chêne compté avec le banc ; quincaillerie, dos, colle, huile et fixations en plus.", (
                  ("Tout en chêne massif", "572,50 €. Le dessin actuel, dedans compris. Le plus lourd ; les portes peuvent se "
                   "déformer."),
                  ("Chêne massif visible, intérieur en mélaminé", "479,50 €. Même aspect portes fermées, intérieur facile à "
                   "nettoyer. Les portes peuvent aussi se déformer."),
                  ("Mélaminé décor chêne, bouts arrondis peints", "306,50 €, sans la peinture. L'aspect change nettement ; "
                   "plateau et banc restent en chêne.")), conseil=1),
        Choix(ENTREE, "que mettre à la place du tiroir du meuble à chaussures ?", "entree/amenagement/",
              "108,6 de large pour 20 de course : un tiroir pareil risque de se coincer.", (
                  ("Un abattant", "Même façade, rien ne coulisse. Ouvert, il avance d'environ 18 dans le passage."),
                  ("Deux tiroirs côte à côte", "L'aspect change : un joint au milieu et deux poignées. Chacun reste plus large que "
                   "profond."),
                  ("Un seul tiroir avec un stabilisateur", "Même aspect, mais aucun modèle trouvé pour cette profondeur.")), conseil=0),
        Choix(ENTREE, "que faire de la version PAX couloir ?", "entree/amenagement/pax-couloir.html",
              "La version principale est choisie.", (
                  ("L'archiver", "Elle reste consultable, et une seule version est à tenir à jour."),
                  ("La garder à côté de la principale", "Utile en cas d'hésitation.")), conseil=0),
        Choix("Chambre-bureau", "quels rangements ?", "bureau/amenagement/rangements.html", "Trois propositions dessinées.", (
            ("P1, sans travaux", "Bureau au nord, armoire de 75 × 35 à l'entrée, lit coffre."),
            ("P2, porte coulissante", "Elle libère l'entrée pour une armoire de 75 × 58. Mur où glisse la porte à vérifier."),
            ("P3, lit escamotable", "La pièce redevient un bureau dans la journée. C'est ce qui libère le plus de sol.")), conseil=1),
        Choix("Cuisine", "qui fabrique la colonne du lave-vaisselle ?", "cuisine/amenagement/",
              "Il reste en hauteur. Solidité à étudier. Ne rien commander pour cette colonne ni construire le petit mur du cellier avant.", (
                  ("Panneaux à fabriquer soi-même", "Les plans restent à faire."),
                  ("Menuisier", "Un devis reste à demander."))),
    ),
    etats=(
        Etat("Cuisine", "cuisine/amenagement/", "Plans, 3D et contrôles faits. Colonne du lave-vaisselle à retravailler."),
        Etat("Salle de bain, meuble bas", "sdb/meuble-bas/", "Prêt. Essais à faire avant d'acheter."),
        Etat("Salle de bain, meuble haut", "sdb/meuble-haut/", "Prêt. Plafond et mur à vérifier avant d'acheter."),
        Etat("Entrée", "entree/amenagement/", "Version principale choisie. Plan du banc fait, à valider. Les deux autres meubles attendent le bois et le tiroir."),
        Etat("Salon", "salon/amenagement/", "Deux vues refaites, à valider."),
        Etat("Salon, étagères", "salon/etageres/", "Bloquées par le choix de l'accroche."),
        Etat("Salon, enfilade", "salon/enfilade/", "Prête. Un tiroir d'essai avant de fabriquer les trois."),
        Etat("Chambre", "chambre/amenagement/", "3D et contrôles en cours."),
        Etat("Chambre-bureau", "bureau/amenagement/", "En attente du choix des rangements."),
    ),
    verifier=(
        (SALLE_DE_BAIN, "Hauteur du plafond, avant de couper le meuble haut : 250 dans les plans, 254,5 relevé au salon."),
        (SALLE_DE_BAIN, "Trou d'essai dans le mur du fond, après avoir cherché câbles et tuyaux au détecteur."),
        (SALLE_DE_BAIN, "Un pied réglable du meuble bas sur une chute, chargé de 120 kg ; un clip Blum sur une charnière."),
        (SALLE_DE_BAIN, "Profondeur de la pièce : 156 ou 160. Place de la prise du lave-linge, avec l'électricien."),
        (ENTREE, "Trou d'essai dans le mur du meuble à chaussures et du meuble haut, même précaution."),
        (ENTREE, "Scie sur table disponible ou non, pour l'arrondi des meubles."),
        (SALON, "Trou d'essai dans le mur ouest (étagères, enfilade) et dans le mur nord (butée de l'enfilade)."),
        ("Portes", "Largeur libre : salon 78 ou 82, chambre 71 ou 67, salle de bain 76 ou 73, bureau 77 ou 73, cuisine 79 ou 78."),
    ),
    decides=(
        Decide("22/12/2026", SALON, "Enfilade : 12 pieds noirs, coulisses Hettich, achats en ligne."),
        Decide("22/12/2026", SALLE_DE_BAIN, "Meuble bas : clips Blum cachés dans les charnières."),
        Decide("22/12/2026", SALLE_DE_BAIN, "Meuble haut : portes sans poignée pour l'instant."),
        Decide("22/12/2026", ENTREE, "Version principale ; plateau et banc en 2,6."),
        Decide("22/12/2026", "Cuisine", "Le lave-vaisselle reste en hauteur."),
    ),
)
