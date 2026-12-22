"""Contrôles de la cuisine (pieces/cuisine/amenagement/controles.py) : ils trouvent ce qui ne va pas, et rien d'autre."""
import dataclasses

from pieces.cuisine import modele as M
from pieces.cuisine.amenagement import controles as C

ALERTES = C.alertes()


def titres(niveau, alertes=ALERTES):
    return [a.titre for a in alertes if a.niveau == niveau]


def test_aucun_point_bloquant():
    """C1 à 64 loge le lave-vaisselle (60 demandés)."""
    assert titres("bloquant") == [] and "Lave-vaisselle dans C1 : 60,4 de large, il en faut 60" in titres("ok")


def test_colonne_trop_etroite_bloque(monkeypatch):
    """Revenue à 60, C1 bloque de nouveau."""
    etroite = [dataclasses.replace(b, y0=b.y1 - 60) if b.nom == "caisson_c1" else b for b in M.MEUBLES]
    monkeypatch.setattr(M, "MEUBLES", etroite)
    assert titres("bloquant", C.appareils()) == ["Lave-vaisselle dans C1 : 56,4 de large, il en faut 60"]


def test_ouvertures():
    assert C.butees() == {"C1, lave-vaisselle": ["C1, tiroir"]}


def test_porte_du_cellier(monkeypatch):
    ok = {a.titre: a.detail for a in C.porte_cellier() if a.niveau == "ok"}
    essayees = ok["Rien ne gêne la porte du cellier"]
    assert all(n in essayees for n in ("C1, lave-vaisselle", "C2, réfrigérateur", "B6, porte", "H5, porte basse", "H5, porte haute"))
    assert f"Porte du cellier ouverte : {M.PASSAGE_CELLIER} libres" in ok
    assert "Porte du cellier : à essayer avant de construire" in titres("verifier")
    # un tuyau plus loin du mur ne tient plus dans l'encoche
    monkeypatch.setattr(M, "ENCOCHE_PORTE", 3)
    assert any(t.startswith("Tuyaux dans la poche") for t in titres("bloquant", C.porte_cellier()))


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
    assert C.recul("est", M.JOUE_C2, M.COL_Y0, M.COL_X) == M.COL_X - M.TABLE["x1"]
    assert C.recul("nord", 0, 270, M.P_PLAN) == M.TABLE["y0"] - M.P_PLAN


def test_prise_au_dessus_de_l_evier(monkeypatch):
    monkeypatch.setattr(M, "PRISES", [*M.PRISES, ("P99", 240, 0, 110, 1, "plan", "essai", "")])
    assert titres("bloquant", C.prises()) == ["Prises mal placées : P99"]


def test_la_page_dit_ce_qui_est_suppose():
    supposees = [c for c in C.cotes() if c.critique and c.origine == "supposée"]
    page = C.vue().elements[0].scene + C.vue().elements[0].fiche + C.vue().fiche
    assert supposees and all(f"{c.nom} : " in " ".join(titres("verifier")) for c in supposees)
    assert "point bloquant" in page and "Hauteur sous plafond" in page
