"""La fiche du meuble haut : il se pose sur le vrai meuble bas (chevalet de 66, jamais 70,7), une cote changée se propage, une cote
impossible déclenche une alerte."""
import re
import sys
import types
from contextlib import contextmanager

import pytest

import meubles
from commun.meuble import volumes
from meubles import meuble_bas, meuble_haut as H
from pieces.sdb import piece as P
from tests.outils import RACINE

BAS, HAUT = ((RACINE / f"meubles/{n}.py").read_text(encoding="utf-8") for n in ("meuble_bas", "meuble_haut"))


@contextmanager
def fiches_avec(bas=(), haut=()):
    """Les deux fiches, des lignes changées, comme si on les éditait : elles se lisent l'une l'autre pendant le test."""
    noms = {"meuble_haut": (HAUT, haut), "meuble_bas": (BAS, bas)}
    gardes = {n: (sys.modules[f"meubles.{n}"], getattr(meubles, n)) for n in noms}
    try:
        for n, (source, changements) in noms.items():
            for avant, apres in changements:
                assert source.count(avant) == 1, avant
                source = source.replace(avant, apres)
            m = types.ModuleType(f"meubles.{n}")
            sys.modules[f"meubles.{n}"] = m
            setattr(meubles, n, m)
            exec(compile(source, n, "exec"), m.__dict__)
        yield meubles.meuble_bas, meubles.meuble_haut
    finally:
        for n, (module, attribut) in gardes.items():
            sys.modules[f"meubles.{n}"] = module
            setattr(meubles, n, attribut)


def bloquants(m):
    return [a.titre for a in m.alertes() if a.niveau == "bloquant"]


def tout(m, k):
    v = m.vues("")[k]
    return v.fiche + "".join(e.scene + e.fiche for e in v.elements)


def test_les_planches_sont_a_la_place_des_blocs():
    ps, bs = H.planches(), H.blocs()
    assert len(ps) == len(bs) == 18
    for p, b in zip(ps, bs):
        assert p.bornes == P.moteur(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1), p.nom
    vs = [v for v in volumes(H.meuble())]
    assert max(v.z1 for v in vs) == P.H and min(v.z0 for v in vs) == H.Z_HAUT - 1      # le fileur au plafond, le profil LED dessous


def test_les_cales_viennent_du_meuble_bas():
    """L'erreur corrigée en V6.6 : des cales de 70,7, la hauteur d'un ancien meuble bas, au lieu de 66."""
    assert H.cale() == H.Z_HAUT - meuble_bas.Z_DESSUS == 66
    pages = " ".join(tout(H, k) for k in H.vues(""))
    assert set(re.findall(r"chevalet de (\d+(?:,\d+)?)", pages)) == {"66"}
    assert "70,7" not in pages and "70.7" not in HAUT.replace("elle a valu 70,7", "")
    # la fiche ne recopie pas la hauteur du plateau : aucune cote déclarée à 92 ou 66
    assert not [c.nom for c in H.COTES if c.valeur in (92, 66)]


@pytest.mark.parametrize("dessus, cale", [(95, "63"), (87.3, "70,7")])
def test_un_plateau_deplace_deplace_les_cales(dessus, cale):
    """Changer la hauteur du plateau dans la fiche du bas suffit : cales, dessins, montage, contrôle du haut suivent."""
    with fiches_avec(bas=[('"Dessus du plateau", 92,', f'"Dessus du plateau", {dessus},')]) as (B, h):
        assert B.Z_DESSUS == dessus and h.cm(h.cale()) == cale
        assert set(re.findall(r"chevalet de (\d+(?:,\d+)?)", tout(h, "montage"))) == {cale}
        assert f">chevalet {cale}<" in tout(h, "plans") and f"Chevalet de pose : {cale}, la hauteur" in tout(h, "controles")


def test_une_cote_changee_se_propage():
    """Caisson de 84 au lieu de 90 : débit, dessins, 3D, montage, achats, et la colonne du meuble bas suivent."""
    with fiches_avec(haut=[('"Hauteur du caisson", 90,', '"Hauteur du caisson", 84,')]) as (B, h):
        d = {p["rep"]: p["L"] for p in h.lignes_debit()}
        assert d["K1"] == 840 and h.Z_HAUT == 164 and h.cale() == 72
        assert "de 164 à 248 du sol" in tout(h, "plans") and "840" in tout(h, "decoupe") and "84 × " in tout(h, "3d")
        assert "chevalet de 72" in tout(h, "montage")
        assert B.COL_H == pytest.approx(meuble_bas.COL_H + 6)
    assert H.cale() == 66 and meubles.meuble_haut is H


def test_controles_du_meuble_actuel():
    assert bloquants(H) == []
    par = {a.titre: a for a in H.alertes()}
    (plafond,) = [a for t, a in par.items() if t.startswith("Plafond")]
    assert plafond.niveau == "verifier" and "AVANT de découper le meuble haut" in plafond.detail and "254,5" in plafond.detail
    assert any(t.startswith("Mur du fond, matière") for t in par) and any(t.startswith("Carrelage, épaisseur") for t in par)
    (masse,) = [a for t, a in par.items() if t.startswith("Masse")]
    assert masse.niveau == "verifier" and "≈ 62 kg caisson vide" in masse.titre and "≈ 20 kg par vis" in masse.titre and "25 daN au moins" in masse.detail
    m = tout(H, "montage")          # la notice dit les mêmes masses, calculées ; elle annonçait 25 kg jusqu'à la V6.7
    assert all(t in m for t in ("≈ 62 kg", "≈ 36 à soulever à deux", "≈ 20 kg par vis", "Fixation à choisir après le trou"))
    assert "25 kg" not in m and "suffisent largement" not in m
    assert "Molly" not in m and "17 daN" in m and "Refusé" in m          # V6.9 : aucune fixation conseillée sans connaître le mur
    assert 18 < H.effort() < H.FIXATION_MIN


@pytest.mark.parametrize("bas, haut, attendu", [
    ([('"Dessus du plateau", 92,', '"Dessus du plateau", 160,')], [], "Chevalet de pose"),
    ([], [('"Du dessus du caisson au plafond", 2,', '"Du dessus du caisson au plafond", 0.2,')], "Pose : le caisson touche"),
    ([], [('"Hauteur du caisson", 90,', '"Hauteur du caisson", 260,')], "Le meuble fermé occupe la place de"),
    ([], [("haut=1.2, bas=0.5", "haut=1.6, bas=0.5")], "Rainures : trop profondes"),
    ([], [("haut=1.2, bas=0.5", "haut=0.8, bas=0.5")], "Portes : 1 mm de prise en haut"),
    # les défauts de la relecture de faisabilité (V6.9), remis un par un
    ([], [("- PATIN - 2 * CHANT_EP", "")], "Portes : trop hautes pour entrer"),
    ([], [("VIS_COTE = (CH[\"x0\"] + 8,", "VIS_COTE = (CH[\"x0\"] + 4,")], "Vis : une au moins traverse une rainure"),
    ([], [("TAQUETS_X = (CH[\"x0\"] + 10,", "TAQUETS_X = (CH[\"x0\"] + 6,")], "Taquets : une étagère n'est pas portée"),
    ([], [('"Profondeur du caisson", 45,', '"Profondeur du caisson", 65,')], "Côté"),
])
def test_une_cote_impossible_declenche_une_alerte(bas, haut, attendu):
    with fiches_avec(bas, haut) as (_, h):
        assert any(t.startswith(attendu) for t in bloquants(h)), bloquants(h)
        assert h.vues("")["controles"].elements                  # la page se construit quand même
