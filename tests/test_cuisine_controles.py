"""Contrôles de la cuisine (pieces/cuisine/amenagement/controles.py) : ils trouvent ce qui ne va pas, et rien d'autre."""
import dataclasses

from pieces.cuisine import modele as M
from pieces.cuisine.amenagement import controles as C
from pieces.cuisine.amenagement import reprise

ALERTES = C.alertes()


def titres(niveau, alertes=ALERTES):
    return [a.titre for a in alertes if a.niveau == niveau]


def test_un_seul_point_bloquant_le_lave_vaisselle():
    (a,) = [a for a in ALERTES if a.niveau == "bloquant"]
    assert a.titre == "Lave-vaisselle dans C1 : 56,4 de large, il en faut 60"
    assert a.detail == reprise.texte() and a.sources


def test_colonne_assez_large_plus_de_blocage(monkeypatch):
    large = [dataclasses.replace(b, y1=b.y1 + 3.6) if b.nom == "caisson_c1" else b for b in M.MEUBLES]
    monkeypatch.setattr(M, "MEUBLES", large)
    assert titres("bloquant", C.appareils()) == []


def test_ouvertures():
    assert C.butees() == {"C1, lave-vaisselle": ["C1, tiroir"]}
    conseils = {a.titre: a.detail for a in C.ouvertures() if a.niveau == "conseil"}
    assert "B6, porte, H5, porte basse, H5, porte haute" in conseils["Porte du cellier : à fermer avant d'ouvrir autre chose"]


def test_un_meuble_devant_une_porte_bloque(monkeypatch):
    monkeypatch.setattr(M, "MEUBLES", [*M.MEUBLES, M.Bloc("table", "plateau_vera", 100, 140, 70, 100, 0, 90)])
    C.butees.cache_clear()
    try:
        assert [v for k, v in C.butees().items() if k.startswith("B3, ")][0] == ["Table"]
        assert titres("bloquant", C.ouvertures())
    finally:
        C.butees.cache_clear()


def test_chevauchements():
    """Seul le ruban LED de H1 traverse la hotte ; les appareils encastrés ne comptent pas."""
    assert list(C.chevauchements()) == [("Éclairage sous les meubles hauts", "Hotte, dans H1")]


def test_reculs_du_plan():
    assert C.recul("est", 115, 175, M.COL_X) == M.COL_X - M.TABLE["x1"]
    assert C.recul("nord", 0, 270, M.P_PLAN) == M.TABLE["y0"] - M.P_PLAN


def test_prise_au_dessus_de_l_evier(monkeypatch):
    monkeypatch.setattr(M, "PRISES", [*M.PRISES, ("P99", 240, 0, 110, 1, "plan", "essai", "")])
    assert titres("bloquant", C.prises()) == ["Prises mal placées : P99"]


def test_la_page_dit_ce_qui_est_suppose():
    supposees = [c for c in C.cotes() if c.critique and c.origine == "supposée"]
    page = C.vue().elements[0].scene + C.vue().elements[0].fiche + C.vue().fiche
    assert supposees and all(f"{c.nom} : " in " ".join(titres("verifier")) for c in supposees)
    assert "Cuisine : 1 point bloquant" in page and "Hauteur sous plafond" in page
