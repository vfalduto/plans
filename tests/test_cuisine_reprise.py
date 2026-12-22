"""Les marques « à retravailler » (C1) et « à essayer » (porte du cellier) : posées partout où elles se voient, expliquées une fois, cotes lues dans le modèle."""
from html import escape

from pieces.cuisine import modele as M
from pieces.cuisine.amenagement import dessins, imprimable, reprise, zones


def test_marques_posees():
    plan, coupe = dessins.plan_svg("x"), dessins.coupe_c("x")
    assert plan.count('class="reprise"') == coupe.count('class="reprise"') == 2
    for mot in (reprise.MARQUE, reprise.MARQUE_PORTE):
        assert plan.count(f">{mot}</text>") == coupe.count(f">{mot}</text>") == 1, mot
    assert coupe.count('href="#plan?k=c1"') == coupe.count('href="#plan?k=porte-cellier"') == 1
    page = imprimable.page()
    assert page.count(f">{reprise.MARQUE}</text>") == 2          # la pièce meublée et le meuble à découper
    for texte in (reprise.texte(), reprise.texte_porte()):
        assert page.count(escape(texte)) == 2                    # la pièce meublée et la pièce vide (petit mur)


def test_explications_dans_leur_fiche():
    zs = zones.zones({})
    assert [z.id for z in zs if escape(reprise.texte()) in z.texte] == ["c1"]
    assert "porte-cellier" in [z.id for z in zs if escape(reprise.texte_porte()) in z.texte]


def test_cotes_lues_dans_le_modele(monkeypatch):
    for cote in ("C1 passe à 64 (60,4 dedans)", "(59,8, place de 60 demandée)", "IKEA de 60 n'a que 56,4 dedans"):
        assert cote in reprise.texte(), cote
    assert "39,5 de large et 204 de haut" in reprise.texte_porte()
    monkeypatch.setitem(M.PORTE, "l", 41)
    assert "41 de large" in reprise.texte_porte()
