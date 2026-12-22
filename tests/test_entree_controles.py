"""Les contrôles de l'entrée (pieces/entree/amenagement/controles.py) : ce qu'ils disent aujourd'hui, et ce qui les alerte."""
from dataclasses import replace

import pytest

from pieces.entree import piece
from pieces.entree.amenagement import controles as C
from pieces.entree.amenagement import document, victor
from pieces.entree.amenagement import elements as E

V = ("principale", "pax-couloir")


@pytest.fixture(autouse=True)
def frais():
    """Les calculs gardés en mémoire repartent de zéro, avant et après un modèle modifié."""
    caches = (C._fixes, C.butees, E.meubles, E.ouverture, E.mobiles, E.conflits)
    for f in caches:
        f.cache_clear()
    yield
    for f in caches:
        f.cache_clear()


def titres(version, niveau):
    return [a.titre for a in C.alertes(version) if a.niveau == niveau]


@pytest.mark.parametrize("v", V)
def test_aujourd_hui(v):
    assert titres(v, "bloquant") == []
    ok = titres(v, "ok")
    assert "Porte d'entrée : s'ouvre à 112,5°" in ok and "Interphone accessible" in ok
    assert any(t.startswith("Portes, tiroirs et abattants") for t in ok)
    verifier = titres(v, "verifier")
    assert "Meuble haut : mur de nature inconnue" in verifier
    assert any(t.startswith("Prise fibre : cachée") for t in verifier)
    assert "Penderie PAX : à fixer au mur, sans exception" in verifier


def test_deux_largeurs_de_porte():
    """Une porte qui n'a pas la même largeur dans les deux pièces est supposée, critique, et dit les deux valeurs."""
    cotes = {c.nom: c for c in C.cotes("principale")}
    for nom, porte in (("Passage du salon", "salon"), ("Porte de la chambre, largeur", "chambre"),
                       ("Porte de la salle de bain, largeur", "sdb"), ("Porte de la pièce ouest", "ouest"),
                       ("Porte de la cuisine, largeur", "cuisine")):
        p = next(p for p in piece.PORTES if p["nom"] == porte)
        c = cotes[nom]
        assert (c.valeur, c.origine, c.critique) == (p["b"] - p["a"], "supposée", True)
        assert C.largeur_ailleurs(porte) != c.valeur and f"{C.largeur_ailleurs(porte):g} dans" in c.detail


def _avec(monkeypatch, module, *blocs):
    monkeypatch.setattr(module, "MEUBLES", [*module.MEUBLES, *blocs])


def test_porte_d_entree_bloquee(monkeypatch):
    patere = next(b for b in document.MEUBLES if b.nom == "patere_0")
    _avec(monkeypatch, document, replace(patere, nom="patere_9", x0=60, y0=300, y1=310, z0=100, z1=180))
    assert any(t.startswith("Porte d'entrée : s'ouvre à") for t in titres("principale", "bloquant"))


def test_porte_de_meuble_contre_un_objet_et_objet_dans_un_meuble(monkeypatch):
    patere = next(b for b in document.MEUBLES if b.nom == "patere_0")
    _avec(monkeypatch, document, replace(patere, nom="patere_8", x0=30, x1=60, y0=240, y1=244, z0=60, z1=64))
    assert any("Meuble à chaussures, porte" in t for t in titres("principale", "bloquant"))
    _avec(monkeypatch, document, replace(patere, nom="patere_7", x0=90, x1=100, y0=240, y1=244, z0=121, z1=122))
    C._fixes.cache_clear()
    assert "Meuble à chaussures et patères se traversent" in titres("principale", "bloquant")


def test_interphone_gene(monkeypatch):
    miroir = next(b for b in victor.MEUBLES if b.role == "miroir")
    _avec(monkeypatch, victor, replace(miroir, nom="miroir_2", x0=20, x1=30, y0=330, y1=350))
    assert "Interphone gêné" in titres("pax-couloir", "bloquant")


def test_basculement_et_poids():
    """Le poids vient des planches de la fiche ; plus le meuble est ouvert, moins il faut tirer."""
    m = next(m for m in E.meubles("principale") if m.fiche.nom == "Meuble à chaussures")
    kg, force = C._pousse(m)
    assert kg == pytest.approx(C.masse(m.fiche.planches)[0])
    ferme = replace(m, fiche=replace(m.fiche, mobiles=[], planches=[replace(p, mobile="") for p in m.fiche.planches]))
    assert C._pousse(ferme)[1] > force > 0


def test_aucune_cheville_conseillee():
    for v in V:
        textes = " ".join(a.titre + a.detail for a in C.alertes(v))
        # « charge admise inconnue » (pieds de la console) n'annonce aucune charge
        assert "Aucune cheville n'est proposée" in textes and "charge admise" not in textes.replace("charge admise inconnue", "")
