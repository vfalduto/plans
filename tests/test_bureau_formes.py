"""Vraies formes de l'onglet 3D de la chambre-bureau (pieces/bureau/amenagement/formes.py) : elles tiennent dans les volumes, qui restent
la mesure, et suivent ce qui s'ouvre."""
import pytest

from commun.formes import emprise
from pieces.bureau.amenagement import elements as E
from pieces.bureau.amenagement import formes, vue3d
from pieces.cuisine.amenagement.elements import se_touchent, solide

MODELE = vue3d.donnees()["modele"]
NOMS = sorted({f["n"] for f in MODELE["formes"]})
POSES = ("Écran", "Lampe de bureau", "Rideaux")


def _volume(nom):
    return vue3d._union([p["b"] for p in MODELE["planches"] if p["n"] == nom])


def _emprise(nom):
    return emprise([d for f in MODELE["formes"] if f["n"] == nom for d in MODELE["dessins"][f["o"]]])


@pytest.mark.parametrize("nom", NOMS)
def test_une_forme_remplit_son_volume_sans_en_sortir(nom):
    """Seul ce que la fiche annonce dépasse, et du seul côté annoncé ; rien n'est rétréci."""
    cotes, phrase = formes.HORS_VOLUME.get(nom, ((), ""))
    assert not phrase or phrase in MODELE["fiches"][nom]
    for i, (v, w) in enumerate(zip(_volume(nom), _emprise(nom))):
        dehors = v - w if i % 2 == 0 else w - v
        assert dehors > 0.15 if i in cotes else -0.8 <= dehors <= 0.15, (i, v, w)


def test_ce_qui_garde_un_volume_simple():
    murs = {nom for nom, *_ in E.enveloppe()}
    assert {p["n"] for p in MODELE["planches"]} - set(NOMS) - murs == {"Sol", "Plafond", vue3d.PLACE, vue3d.A_FOND}


def test_une_forme_suit_ce_qui_s_ouvre():
    rang = {m["n"]: i for i, m in enumerate(MODELE["mobiles"])}
    for f in MODELE["formes"]:
        assert f.get("k") == rang.get(f["n"]), f["n"]


def test_objets_poses_hors_des_controles_et_du_passage_des_battants():
    fixes = {nom for nom, _ in E.fixes()}
    for nom in POSES:
        assert nom not in fixes and "indicati" in " ".join(MODELE["fiches"][nom]).lower() and "contrôles" in " ".join(MODELE["fiches"][nom])
        for p in (p for p in MODELE["planches"] if p["n"] == nom):
            for m in E.mobiles():
                assert not any(se_touchent(solide(p["b"]), s) for k in range(13) for s in m.solides(k / 12)), (nom, m.nom)
            for autre in (q for q in MODELE["planches"] if q["n"] != nom and "l" not in q):
                assert not se_touchent(solide(p["b"]), solide(autre["b"])), (nom, autre["n"])
