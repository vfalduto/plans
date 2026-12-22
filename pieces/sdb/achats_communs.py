"""Achats communs aux deux meubles de la salle de bain : le magasin, les dates de relevé, le budget, et la section
« Les deux meubles » de la vue Achats (total de chaque meuble et des deux).

MAGASIN, RELEVE_V6 et BUDGET sont copiés de 3d/sdb/modele.py (un test les garde égaux tant qu'il existe). Le total du
meuble bas vient de meubles/meuble_bas.py, celui du haut de meubles/meuble_haut.py : lus à l'appel, car ces fichiers
lisent celui-ci.
"""
import math
from html import escape
from typing import Mapping

from commun.blocs import euros, note_source

MAGASIN = dict(nom="Weldom Marseille Saint-Barnabé", adresse="90 rue François Scaramelli, 13012 Marseille",
               tel="04 91 49 27 27", url="https://www.weldom.fr/m/weldom-marseille-saint-barnabe", releve="13/10/2026")
RELEVE_V6 = "26/10/2026"
# V6.0 : budget TTC des deux meubles, consommables et achats faits ailleurs compris ; total accepté par le client
BUDGET = dict(cible=400.00, accepte=428.33, date="26/10/2026",
              decision="il garde tout sauf la fraise de défonceuse, avec le 2ᵉ rouleau de chant et les vis 6 × 90")


def prix(v: float) -> str:
    """Montant toujours au centime, comme l'ancienne page : 296,82 €, 9,00 € (pour les textes repris)."""
    return f"{v:.2f}".replace(".", ",") + " €"


def total_bas() -> float:
    from meubles import meuble_bas
    return meuble_bas.total()


def total_haut() -> float:
    from meubles import meuble_haut
    return meuble_haut.total()


def note_article(q: float, pu: float, stock) -> str:
    """Note d'une ligne d'achat : prix unitaire (quantité autre que 1) et stock lu au magasin."""
    return ", ".join(([f"{q:g} × {euros(pu)}"] if q != 1 else []) + ([f"stock : {stock}"] if stock is not None else []))


def ordre_conseille() -> str:
    """L'ordre des travaux des deux meubles, en tête de leurs deux Montages."""
    return ("<h2>Ordre conseillé, les deux meubles</h2><ol class=\"pistes\">"
            "<li><b>Mesurer et ouvrir.</b> Plafond, murs, sol aux six points des vérins ; trou d'essai dans le mur du fond ; passage de l'électricien.</li>"
            "<li><b>Dégonder la porte de la pièce</b> : ouverte, elle coupe le passage ; fermée, elle balaie presque tout l'espace.</li>"
            "<li><b>Percer le mur du fond</b> avec le fond du meuble haut, présenté seul.</li>"
            "<li><b>Meuble bas</b> : le U réglé, la joue sud, le plateau.</li>"
            "<li><b>Meuble haut</b> sur son chevalet, vissé au mur, avant de rentrer la machine.</li>"
            "<li><b>Colonne de prises</b>, puis étagères et portes du haut.</li>"
            "<li><b>Porte du placard, bacs, machine</b>, et la porte de la pièce sur ses gonds.</li></ol>")


def rouleaux_ensemble() -> tuple[int, int]:
    """Rouleaux de chant : achetés meuble par meuble, et pour les deux meubles ensemble (10 % de chutes sur le bas, comme sa fiche)."""
    from meubles import meuble_bas as B, meuble_haut as H
    longueur = H.metres_chant() * 100 + B.chant_vu() * 1.1
    return H.rouleaux_chant() + B.rouleaux_chant(), math.ceil(longueur / B.CHANT["rouleau"])


def deux_meubles(liens: Mapping[str, str]) -> str:
    """Section « Les deux meubles » ; `liens` : adresses (relatives à la page) des achats de chaque meuble, clés
    « bas » et « haut ». Adresse vide : le meuble de la page qui appelle, écrit sans lien (pas de lien vers soi)."""
    bas, haut = total_bas(), total_haut()
    seuls, ensemble = rouleaux_ensemble()
    chant = (note_source(f"Chant : {seuls} rouleaux comptés, meuble par meuble. {ensemble} suffisent en achetant pour les deux ensemble.")
             if ensemble < seuls else "")

    def ligne(nom, cle, v):
        lien = f'<a href="{escape(liens[cle], quote=True)}">{nom}</a>' if liens[cle] else nom
        return f'<tr><td>{lien}</td><td class="num d">{euros(v)}</td></tr>'

    mg = MAGASIN
    return ('<h2>Les deux meubles</h2>'
            # deux colonnes courtes : elles tiennent sur un téléphone, sans la largeur minimale des tableaux de lecture
            '<div class="defile"><table style="min-width:0"><thead><tr><th>Meuble</th><th class="d">Prix du meuble entier</th></tr></thead>'
            f'<tbody>{ligne("Meuble bas", "bas", bas)}{ligne("Meuble haut", "haut", haut)}'
            f'<tr class="total"><td>Total TTC</td><td class="num d">{euros(bas + haut)}</td></tr></tbody></table></div>'
            + note_source("Non compris : la fixation du meuble haut au mur, le port des limiteurs, le câble, la goulotte, l'électricien et la prise du "
                          "lave-linge.") + chant
            + note_source(f"Le budget accepté le {BUDGET['date']} était de {prix(BUDGET['accepte'])}, pour l'ancien "
                          "meuble en L et le même meuble haut.")
            + note_source(f"Sauf mention, articles chez {escape(mg['nom'])} ({escape(mg['adresse'])}, {mg['tel']}). "
                          "Stock : nombre affiché sur la fiche produit pour ce magasin, dans la note de l'article (sans "
                          f"note : non lu). Prix TTC relevés en ligne le {mg['releve']}, le {RELEVE_V6} et, pour les "
                          "articles Castorama et IKEA, le 04/11/2026 (stock non lu), sauf date dite à côté de l'article."))
