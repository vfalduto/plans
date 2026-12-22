"""Suivi global du projet : où en est chaque pièce, les choix à faire, ce qu'il reste à vérifier sur place.

Écrit la page site/suivi.html (commun/suivi.py), avec un lien dans le menu. Ce fichier ne contient que des données : un choix
fait passe de CHOIX à DECIDES. Le dépôt est public : rien de personnel ici. Cotes en centimètres.
"""
from commun.suivi import Choix, Decide, Etat, Suivi

SALLE_DE_BAIN, SALON, ENTREE, CHAMBRE = "Salle de bain", "Salon", "Entrée", "Chambre"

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
        Choix(CHAMBRE, "quel passage au pied du lit ?", "chambre/amenagement/#plan", "47 aujourd'hui, pour 60 conseillés.", (
            ("Garder 47", "Rien ne change, le passage reste étroit."),
            ("Literie de 190 au lieu de 200", "Passage de 57."),
            ("Pas de tête de lit", "Passage de 51."),
            ("Literie de 190 et pas de tête de lit", "Passage de 61."))),
        Choix(CHAMBRE, "quel modèle de commodes ?", "chambre/amenagement/",
              "À choisir avant les plans du mur est : il fixe la hauteur du plan, la niche et la sortie des tiroirs.", (
                  ("Des commodes de 80 × 40, dessus à 85", "Les cotes du dessin ; modèle à trouver. Un tiroir ouvert laisse 42 jusqu'au lit, "
                   "sans compter la poignée."),
                  ("Un autre format", "Le plan, la niche et les passages sont à redessiner.")), conseil=0),
        Choix(CHAMBRE, "comment poser le grand plan sous la fenêtre ?", "chambre/amenagement/#coupes",
              "Il fait 241, exactement la place entre les murs : il n'entrerait pas tel quel.", (
                  ("Le couper plus court et cacher le jeu", "Le plus simple à poser."),
                  ("L'ajuster au mur sur place", "Pas de jeu visible, mais une découpe délicate."),
                  ("Le faire en deux longueurs", "Plus facile à porter ; un joint visible au-dessus d'une commode.")), conseil=0),
        Choix(CHAMBRE, "comment tenir ce plan au mur ?", "chambre/amenagement/#coupes",
              "Le tasseau prévu ne passe pas derrière des commodes collées au mur.", (
                  ("Un tasseau dans la niche seulement", "Les commodes portent le reste."),
                  ("Avancer les commodes de l'épaisseur du tasseau", "Moins de passage devant le lit."),
                  ("Entailler les commodes", "On abîme un meuble acheté."),
                  ("Pas de tasseau", "Plan vissé aux commodes par des équerres.")), conseil=0),
        Choix(CHAMBRE, "comment tenir les barres de la niche à pantalons ?", "chambre/amenagement/#coupes",
              "D'un côté, elles sont prévues dans le flanc d'une commode achetée, dont la solidité est inconnue.", (
                  ("Une deuxième joue contre la commode", "Niche de 77 au lieu de 79."),
                  ("Une fixation à travers le flanc", "Seulement après avoir vérifié le flanc."),
                  ("Des supports sous le plan", "Rien dans la commode ; le plan porte les pantalons.")), conseil=0),
        Choix(CHAMBRE, "les chevets sont-ils achetés ou fabriqués ?", "chambre/amenagement/", "La page ne le dit pas.", (
            ("Achetés", "Comptés ainsi aujourd'hui ; modèle à choisir."),
            ("Fabriqués", "Plans, découpe et achats à faire."))),
        Choix("Cuisine", "qui fabrique la colonne du lave-vaisselle ?", "cuisine/amenagement/",
              "Il reste en hauteur. Solidité à étudier. Ne rien commander pour cette colonne ni construire le petit mur du cellier avant.", (
                  ("Panneaux à fabriquer soi-même", "Les plans restent à faire."),
                  ("Menuisier", "Un devis reste à demander."))),
    ),
    etats=(
        Etat("Cuisine", "cuisine/amenagement/", "Plans, 3D et contrôles faits. Entrée du cellier : deux portes coulissantes dessinées, à adapter en les fabriquant. Colonne du lave-vaisselle à retravailler."),
        Etat("Salle de bain, meuble bas", "sdb/meuble-bas/", "Prêt. Essais à faire avant d'acheter."),
        Etat("Salle de bain, meuble haut", "sdb/meuble-haut/", "Prêt. Plafond et mur à vérifier avant d'acheter."),
        Etat("Entrée", "entree/amenagement/", "Version principale choisie, 3D et contrôles faits. Meuble à chaussures et meuble haut : en attente du bois et du tiroir."),
        Etat("Entrée, banc", "entree/banc-entree/", "Plan complet, construction vérifiée. Plinthe à mesurer, avis de l'électricien à demander."),
        Etat("Salon", "salon/amenagement/", "Plans, 3D et contrôles prêts. Table ouverte et projecteur : solutions à choisir dans les contrôles."),
        Etat("Salon, étagères", "salon/etageres/", "Bloquées par le choix de l'accroche."),
        Etat("Salon, enfilade", "salon/enfilade/", "Prête. Un tiroir d'essai avant de fabriquer les trois."),
        Etat("Chambre", "chambre/amenagement/", "3D et contrôles faits. Aucun plan de fabrication : les choix passent d'abord."),
        Etat("Chambre-bureau", "bureau/amenagement/", "Plan P1, 3D et contrôles prêts. Restent des mesures à prendre : porte, plafond, fenêtre, bureau, prises."),
    ),
    verifier=(
        (SALLE_DE_BAIN, "Hauteur du plafond, avant de couper le meuble haut : 250 dans les plans, 254,5 relevé au salon."),
        (SALLE_DE_BAIN, "Trou d'essai dans le mur du fond, après avoir cherché câbles et tuyaux au détecteur."),
        (SALLE_DE_BAIN, "Un pied réglable du meuble bas sur une chute, chargé de 120 kg ; un clip Blum sur une charnière."),
        (SALLE_DE_BAIN, "Profondeur de la pièce : 156 ou 160. Place de la prise du lave-linge, avec l'électricien."),
        (ENTREE, "Trou d'essai dans le mur du meuble à chaussures et du meuble haut, même précaution."),
        (ENTREE, "Scie sur table disponible ou non, pour l'arrondi des meubles."),
        (SALON, "Trou d'essai dans le mur ouest (étagères, enfilade) et dans le mur nord (butée de l'enfilade)."),
        (CHAMBRE, "Côté des charnières de la porte : nord dans la page de la chambre, sud dans celle de l'entrée."),
        ("Portes", "Largeur libre : salon 78 ou 82, chambre 71 ou 67, salle de bain 76 ou 73, bureau 77 ou 73, cuisine 79 ou 78."),
    ),
    decides=(
        Decide("22/12/2026", SALON, "Enfilade : 12 pieds noirs, coulisses Hettich, achats en ligne."),
        Decide("22/12/2026", SALLE_DE_BAIN, "Meuble bas : clips Blum cachés dans les charnières."),
        Decide("22/12/2026", SALLE_DE_BAIN, "Meuble haut : portes sans poignée pour l'instant."),
        Decide("22/12/2026", ENTREE, "Version principale ; plateau et banc en 2,6."),
        Decide("22/12/2026", "Chambre-bureau", "Rangements P1, sans travaux : bureau au nord, armoire de 75 × 35, lit coffre."),
        Decide("22/12/2026", "Cuisine", "Le lave-vaisselle reste en hauteur."),
        Decide("22/12/2026", "Cuisine", "Cellier gardé, fermé par deux portes coulissantes faites maison, petit mur aligné sur le plan de travail."),
    ),
)
