"""La porte coulissante du cellier : le petit mur, la poche, la découpe et les achats de l'Explication, tirés du modèle."""
import pytest

from pieces.cuisine import modele as M
from pieces.cuisine.amenagement import porte_cellier as P

BLOCS = {b.nom: b for b in (*M.ENVELOPPE, *M.MEUBLES)}


def test_une_seule_ligne():
    """Le mur, sa joue, le plan de B6 et les étagères du cellier finissent ensemble : pas de rebord."""
    plan = max((b for b in M.MEUBLES if b.role == "plan" and b.x1 == M.X_CLOISON), key=lambda b: b.x0)
    assert {BLOCS["cloison_cellier"].y1, BLOCS["joue_cellier"].y1, plan.y1, M.RAYON_NORD["y1"]} == {M.LIGNE_CELLIER}


def test_epaisseur():
    mur, joue = BLOCS["cloison_cellier"], BLOCS["joue_cellier"]
    assert joue.x1 - mur.x0 == pytest.approx(M.EP_MUR_CELLIER) == pytest.approx(2 * M.EP_PANNEAU + M.POCHE)
    # les portes tiennent dans la poche, sans se toucher
    s, p, ep = M.PORTE["x_second"], M.PORTE["x_premier"], M.PORTE["ep"]
    assert mur.x1 < s < s + ep < p < p + ep < joue.x0


@pytest.mark.parametrize("etat", M.PORTE_ETATS)
def test_portes_entre_le_mur_et_c1(etat):
    for y in M.PORTE_ETATS[etat]:
        assert 0 < y and y + M.PORTE["l"] < M.JOUE_C2


def test_ouverte_puis_fermee():
    assert all(y + M.PORTE["l"] <= M.LIGNE_CELLIER for y in M.PORTE_ETATS["ouverte"])            # rien ne dépasse
    assert M.passage_porte("ouverte") == M.PASSAGE_CELLIER == M.JOUE_C2 - M.LIGNE_CELLIER
    (second, premier) = M.PORTE_ETATS["fermee"]
    assert second < M.LIGNE_CELLIER and premier < second + M.PORTE["l"]                             # pas de jour
    assert M.PORTE_ETATS["mi-ouverte"][0] == second                                                 # la première a roulé seule


def test_ossature_hors_de_la_poche():
    """Aucun tasseau du mur dans la poche des portes, ni dans la vue côté cuisine (derrière les fileurs)."""
    for b in M.ENVELOPPE:
        if b.nom.startswith("tasseau_cellier_") and not b.nom.endswith("linteau"):
            assert b.x1 <= M.X_CLOISON and b.x0 >= M.X_CLOISON - M.FILEUR_EST, b.nom


@pytest.mark.parametrize("feuille", (1, 2))
def test_decoupe_dans_la_feuille(feuille):
    pieces = P.calepinage(feuille)
    attendu = sorted(n for n, nb, _, _, f in P.pieces_plates() if f == feuille for _ in range(nb))
    assert sorted(p[0] for p in pieces) == attendu
    for i, (nom, x, y, long, large) in enumerate(pieces):
        assert x + long <= P.FEUILLE[0] and y + large <= P.FEUILLE[1], nom
        for autre, x2, y2, l2, h2 in pieces[i + 1:]:            # un trait de scie entre deux pièces
            ecart = max(x2 - x - long, x - x2 - l2, y2 - y - large, y - y2 - h2)
            assert ecart >= P.TRAIT - 1e-6, (nom, autre)


def test_barres():
    longueurs = [v for _, v in P.tasseaux()]
    assert sorted(v for b in P.barres() for v in b) == sorted(longueurs)
    assert all(sum(b) + P.TRAIT * (len(b) - 1) <= P.BARRE for b in P.barres())


def test_achats_suivent_le_mur():
    par = {a[0].split(" ")[0]: a for a in P.achats()}
    assert par["Tasseau"][2] == len(P.barres()) and par["Contreplaqué"][2] == 2
    assert P.total() == round(sum(a[2] * a[3] for a in P.achats()), 2) == 356.39
    page = P.section()
    assert "356,39 €" in page and "autour de 440 €" in page and "à essayer avant de construire" in page.lower()


def test_etapes_sans_vis_cachee():
    """La joue ferme la poche en dernier : tout ce qui se visse depuis la poche est posé avant elle."""
    titres = [t for t, _ in P.montage()]
    assert titres.index("Mur") < titres.index("Linteau, chevron et rail") < titres.index("Portes et réglage") < titres.index("Joue, puis étagères")
