"""Les contrôles de la chambre-bureau (pieces/bureau/amenagement/controles.py) : ce qu'ils disent aujourd'hui, et ce qui les alerte."""
import html

import pytest

from pieces.bureau.amenagement import controles as C
from tests.test_bureau import essai


def titres(niveau):
    return [a.titre for a in C.alertes() if a.niveau == niveau]


def detail(debut):
    return next(a.detail for a in C.alertes() if a.titre.startswith(debut))


def test_aujourd_hui():
    assert titres("bloquant") == []
    verifier, ok = titres("verifier"), titres("ok")
    for t in ("Devant l'armoire : 50 quand la porte de la pièce passe", "Entre la chaise reculée et la porte ouverte : 52,4",
              "Porte à fond contre le mur est : 7 avant la tablette", "Fenêtre : un battant passe au-dessus du bureau, sur 62",
              "Écran à 65 de la fenêtre, au milieu du bureau", "Prises du bureau : aucune n'est relevée"):
        assert t in verifier
    for t in ("Porte, armoire, coffre du lit et fenêtre s'ouvrent sans rien toucher", "Tout peut être ouvert en même temps",
              "Rien n'en traverse un autre", "Coffre du lit : 70 à 80 devant le grand côté, porte de la pièce ouverte"):
        assert t in ok
    assert any(t.startswith("Armoire : à fixer au mur") for t in verifier)


@pytest.mark.parametrize("passage", ["Devant l'armoire", "Entre la chaise reculée"])
def test_les_trois_solutions_de_la_porte_sont_ecrites(passage):
    d = detail(passage)
    for solution in ("fermer la porte", "l'ouvrir à fond contre le mur est", "la faire coulisser, avec des travaux"):
        assert solution in d


def test_armoire_avec_ses_portes_et_lit_avec_un_cadre():
    d = detail("Avec les portes de l'armoire")
    assert d.startswith("Supposé : armoire de 37") and "cadre de 10" in d
    assert "Porte de 73 : 48 devant l'armoire, 52,4 à côté de la chaise ; porte de 77 : 44 devant l'armoire, 48,4" in d


def test_porte_a_77_dans_les_controles():
    texte = html.unescape(essai("pieces.bureau.piece", "B=85, C=73, D=220", "B=81, C=77, D=220")["controles"])
    assert "Porte à fond contre le mur est : 3 avant la tablette" in texte and "Porte de 77 : 44 devant l'armoire" in texte


@pytest.mark.parametrize("module, avant, apres, attendu", [
    ("meubles.table_bureau", 'hauteur", 75', 'hauteur", 110', "Fenêtre, battant nord : ne s'ouvre pas en entier"),
    ("meubles.table_bureau", 'hauteur", 75', 'hauteur", 110', "Le bureau monte devant la fenêtre"),
    ("meubles.armoire_bureau", 'profondeur", 35', 'profondeur", 90', "Porte du couloir : ne s'ouvre pas en entier"),
    ("meubles.armoire_bureau", 'largeur", 75', 'largeur", 100', "se traversent"),
])
def test_une_cote_impossible_alerte(module, avant, apres, attendu):
    texte = html.unescape(essai(module, avant, apres)["controles"])
    assert attendu in texte and "Chambre-bureau : 0 point" not in texte
