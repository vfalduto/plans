"""Options « choix » de la cuisine/aménagement (Personnaliser) : les états que l'ancienne page changeait par des boutons
posés sur ses dessins. Défauts : 1,75 m, entrée fermée, cellier ouvert (V13.39), coupe C en transparence. Les dessins (dessins.py) marquent chaque état de son jeton ; aucune ne change les rendus.
"""
from commun.blocs import jeton, si
from commun.modele import Option, Valeur

TAILLE = Option("taille", "Taille de la personne qui cuisine", (), "choix", "175",
                (Valeur("175", "1,75 m"), Valeur("180", "1,80 m"), Valeur("masquee", "masquée")),
                "Visible sur les coupes A et C.")
# « rendue » : une image la montre. Les rendus montrent la porte d'entrée fermée. Ils datent d'avant les portes coulissantes du
# cellier : aucun de ses états n'est rendu
PORTE_ENTREE = Option("porte-entree", "Porte d'entrée", (), "choix", "fermee",
                      (Valeur("fermee", "fermée"), Valeur("ouverte", "ouverte", rendue=False)),
                      "Visible sur le plan. Rendus : fermée.")
PORTE_CELLIER = Option("porte-cellier", "Porte du cellier", (), "choix", "ouverte",
                       tuple(Valeur(c, n, rendue=False) for c, n in (("fermee", "fermée"), ("mi-ouverte", "à moitié"), ("ouverte", "ouverte"))),
                       "Visible sur le plan et la coupe C. Images : encore l'ancienne porte pliante.")
TRANSPARENCE = Option("transparence", "Porte du cellier sur la coupe C", (), "choix", "oui",
                      (Valeur("non", "opaque"), Valeur("oui", "en transparence")), "Visible sur la coupe C.")
OPTIONS = (TAILLE, PORTE_ENTREE, PORTE_CELLIER, TRANSPARENCE)


def marque(option: Option, code: str) -> str:
    """` data-si="<option>:<code>"`, à poser sur le `<g>` d'un état."""
    return si(jeton(option, code))
