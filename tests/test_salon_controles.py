"""Onglet Contrôles du salon (pieces/salon/amenagement/controles.py) : ce qu'il trouve aujourd'hui, et ce qu'il dit d'une cote impossible."""
import re

import pytest

from commun.meuble_controles import NIVEAUX
from pieces.salon.amenagement import controles as C
from pieces.salon.amenagement import document as M
from pieces.salon.amenagement import elements as E
from pieces.salon.amenagement import projection
from tests.test_salon_3d import essai

ALERTES = C.alertes()


def _une(debut):
    (a,) = [a for a in ALERTES if a.titre.startswith(debut)]
    return a


def test_un_seul_bloquant_l_accroche_des_etageres():
    assert [a.titre for a in ALERTES if a.niveau == "bloquant"] == ["Étagères : accroche à revoir"]
    a = _une("Étagères")
    assert ("page Étagères", "../etageres/") in a.sources
    # aucune charge annoncée, ni ici ni ailleurs dans l'onglet
    assert not any(re.search(r"\bkg\b", a.titre + a.detail) for a in ALERTES)


def test_ordre_et_solutions():
    rangs = [list(NIVEAUX).index(a.niveau) for a in ALERTES]
    assert rangs == sorted(rangs)
    for a in ALERTES:
        assert a.titre and a.detail.endswith((".", "!")), a.titre
        if a.niveau in ("verifier", "conseil") and "passage de" in a.titre:
            assert "Solutions : " in a.detail


def test_ouvertures_selon_la_table():
    assert _une("Table fermée : les portes").niveau == "ok"
    a = _une("Table ouverte : 5 ouvertures")
    assert "table basse, rangée debout" in a.detail
    assert "M3" not in a.detail
    assert _une("Enfilade, M1 porte 1").niveau == "ok"      # sa butée, lue dans la fiche


def test_passage_de_l_entree_pas_mesure():
    a = _une("Passage vers le couloir")
    assert a.niveau == "verifier" and "82 ici, 78" in a.titre
    (c,) = [c for c in C.cotes() if c.nom == "Passage, largeur"]
    assert (c.valeur, c.origine) == (M.PASSAGE["y1"] - M.PASSAGE["y0"], "supposée")


def test_trajet_entre_deux_meubles_connus():
    """Une pièce vide barrée par deux murs : le trajet trouve la porte entre eux et sa largeur exacte."""
    large, long = C.piece.L, C.piece.P
    porte = 70
    obstacles = [("Nord", (300, 75, 10, 75, 0)), ("Sud", (300, (150 + porte + long) / 2, 10, (long - 150 - porte) / 2, 0)),
                 ("Mur nord", (large / 2, -5, large / 2, 5, 0)), ("Mur sud", (large / 2, long + 5, large / 2, 5, 0))]
    w, a, b = C.trajets(obstacles)["la baie"]
    assert w == pytest.approx(porte) and {a, b} == {"Nord", "Sud"}
    ferme = [*obstacles, ("Bouchon", (300, 185, 10, 40, 0))]
    assert C.trajets(ferme)["la baie"][0] == 0


def test_reculs_contre_les_degagements_du_plan():
    """Les chaises du grand côté nord ont derrière elles la place cotée sur le plan."""
    droites = [C.reculs("o")[i] for i, (_, _, a) in enumerate(M.CHAISES["o"]) if a == -90]
    # le recul avance par pas de 1 et s'arrête juste avant de toucher ; la dernière chaise a le siège derrière elle
    assert {r for r, n in droites if n == "Canapé"} == {M.DEGAGEMENTS["derriere_chaises"] - 1}
    assert {n for _, n in droites} == {"Canapé", "Siège DYVLINGE"}


def test_faisceau():
    assert C._coupe((0, 0, 0), (10, 0, 0), (4, 6, -1, 1, -1, 1)) and not C._coupe((0, 0, 0), (10, 0, 0), (4, 6, 1, 2, -1, 1))
    # du plafond, rien ne coupe l'image du plan en dehors de la chilienne pliée
    assert set(C.faisceau("plafond", M.ECRAN["l"])) == {"Chilienne pliée"}
    assert "Tablette 157" in C.faisceau("t157") and "Lampadaire" in C.faisceau("appoint")
    titres = " ".join(a.titre for a in ALERTES)
    for k, nom, *_ in projection.POSITIONS:
        assert nom.lower() in titres, k


def test_rien_n_en_traverse_un_autre():
    assert C.chevauchements() == {}


@pytest.mark.parametrize("module,avant,apres,attendu", [
    # canapé collé à l'enfilade : les portes et les tiroirs butent
    ("pieces.salon.amenagement.document", "ALLEE_ENFILADE = 60", "ALLEE_ENFILADE = 20", r"Table fermée : \d ouvertures de l&#x27;enfilade sont bloquées"),
    # desserte trop profonde : devant la baie, et le rideau bute
    ("pieces.salon.amenagement.document", 'y1=DECROCHE["y"] + 46', 'y1=DECROCHE["y"] + 90', "La desserte passe devant la baie"),
    ("pieces.salon.amenagement.document", 'y1=DECROCHE["y"] + 46', 'y1=DECROCHE["y"] + 90', "Rideau : il bute en se tirant"),
    # table fermée dans le mur sud
    ("pieces.salon.amenagement.document", "ronde=(L - 104, P - 96)", "ronde=(L - 104, P - 60)", "se traversent"),
])
def test_une_cote_impossible_est_signalee(module, avant, apres, attendu):
    page = essai(module, avant, apres)["controles"]
    assert re.search(attendu, page), attendu
    assert not re.search(attendu, C.vue().elements[0].scene)


def test_une_cote_changee_suit():
    page = essai("pieces.salon.amenagement.document", "z1=43, ecart=40", "z1=43, ecart=46")["controles"]
    assert "Entre le canapé et la table basse : 46" in page
    assert "Entre le canapé et la table basse : 40" not in page


def test_deux_sieges_et_deux_tables():
    assert {t for t, _ in C.ETATS} == set(E.TABLES) and {s for _, s in C.ETATS} == set(E.SIEGES)
