"""Les contrôles de la chambre (pieces/chambre/amenagement/controles.py) : ce qu'ils disent aujourd'hui, et ce qui les alerte."""
import html

import pytest

from pieces.chambre.amenagement import controles as C
from pieces.chambre.amenagement import document as M
from tests.test_chambre_meubles import essai


def titres(niveau):
    return [a.titre for a in C.alertes() if a.niveau == niveau]


def test_aujourd_hui():
    assert titres("bloquant") == []
    verifier, ok = titres("verifier"), titres("ok")
    for t in ("Passage au pied du lit : 47", "Porte de la chambre : 67 ici, 71 dans la page de l'entrée", "Tiroir ouvert : 42 jusqu'au lit, 7 jusqu'au chevet",
              "Climatisation : dessinée trop serrée", "Plan de 241 : 0 de jeu pour 241 de place", "Commodes : à fixer au mur contre le basculement"):
        assert t in verifier
    for t in ("Porte, placard, fenêtre et tiroirs s'ouvrent sans rien toucher", "Rien n'en traverse un autre", "De chaque côté du lit : 117 à l'ouest, 75 à l'est"):
        assert t in ok


def test_toutes_les_solutions_sont_ecrites():
    pied = next(a for a in C.alertes() if a.titre.startswith("Passage au pied"))
    for solution in ("garder 47", "donne 57", "tête de lit, 51", "les deux, 61"):
        assert solution in pied.detail
    assert pied.sources == (C.SAINT_GOBAIN,)


def test_fleche_du_plan():
    """Poids propre du chêne, formules des manuels : 5 q L⁴ / 384 E I, puis F L³ / 48 E I pour 10 kg au milieu."""
    jour, apres = C.fleche(241)
    assert jour == pytest.approx(4.0, abs=0.05) and apres == pytest.approx(1.6 * jour)
    assert C.fleche(79, 10)[0] == pytest.approx(0.107, abs=0.002)
    assert C.fleche(158)[0] == pytest.approx(16 * C.fleche(79)[0])


def test_aucune_charge_admissible_et_chaque_fiche_dit_ce_qui_manque():
    tout = " ".join(a.titre + a.detail for a in C.alertes())
    assert "supporte" not in tout and "Aucune charge n'est annoncée" in tout
    assert len([t for t in titres("verifier") if t.endswith("ce qui manque dans la fiche")]) == 6


def test_porte_supposee_avec_les_deux_valeurs():
    c = next(c for c in C.cotes() if c.nom == "Porte de la chambre, largeur")
    assert (c.valeur, c.origine, c.critique) == (M.PORTE["b"] - M.PORTE["a"], "supposée", True) and "71 dans la page de l'entrée" in c.detail


@pytest.mark.parametrize("nom, avant, apres, attendu", [
    ("commode_chambre", 'COTES("Commode, largeur", 80', 'COTES("Commode, largeur", 125', "Les commodes et la joue ne tiennent pas sous le plan"),
    ("commode_chambre", 'COTES("Commode, hauteur", 82', 'COTES("Commode, hauteur", 110', "Le plan monte devant la fenêtre"),
    ("commode_chambre", 'COTES("Commode, sortie des tiroirs", 35', 'COTES("Commode, sortie des tiroirs", 45', "Commode sud, tiroir 2 : ne s'ouvre pas en entier"),
    ("chevets_chambre", 'COTES("Chevet ouest, largeur", 40', 'COTES("Chevet ouest, largeur", 115', "se traversent"),
    ("plan_chambre", 'COTES("Plan, longueur", PLACE', 'COTES("Plan, longueur", PLACE + 5', "-5 de jeu pour 241 de place"),
])
def test_une_cote_impossible_alerte(nom, avant, apres, attendu):
    """La page se construit quand même, et l'onglet Contrôles a au moins un point bloquant."""
    texte = html.unescape(essai(nom, avant, apres)["controles"])
    assert attendu in texte and "Chambre : 0 point" not in texte
