"""La marque « à retravailler » de C1 : posée partout où C1 se voit, expliquée une fois, cotes lues dans le modèle."""
from html import escape

from pieces.cuisine import modele as M
from pieces.cuisine.amenagement import dessins, imprimable, reprise, zones


def test_marque_posee():
    assert dessins.plan_svg("x").count('class="reprise"') == 1
    assert dessins.coupe_c("x").count('href="#plan?k=c1"') == 1
    page = imprimable.page()
    assert page.count(f">{reprise.MARQUE}</text>") == 2          # la pièce meublée et le meuble à découper
    assert page.count(escape(reprise.texte())) == 2              # la pièce meublée et la pièce vide (petit mur)


def test_explication_dans_la_fiche_de_c1():
    portent = [z.id for z in zones.zones({}) if escape(reprise.texte()) in z.texte]
    assert portent == ["c1"]


def test_cotes_lues_dans_le_modele(monkeypatch):
    for cote in ("(59,8, place de 60 demandée)", "colonne IKEA de 60 (56,4 dedans", "environ 63,6", "de 48 à 44,4", "à 67."):
        assert cote in reprise.texte(), cote
    monkeypatch.setattr(M, "CLOISON_Y1", 50)
    assert "de 50 à 46,4" in reprise.texte()
