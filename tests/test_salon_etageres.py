"""Salon, étagères (meubles/etageres.py) : cotes, caméras, rendus, changements, volumes, empreinte."""
from html import escape
import re
import types

import pytest

from commun.meuble_controles import chevauchements
from meubles import enfilade, etageres
from pieces.salon import meubles
from tests.outils import RACINE, verifier_empreinte


def test_cote_comme_cm():
    assert [meubles.cote(v) for v in (0, 1.25, 4.7, 79, 134.0)] == ["0", "1,2", "4,7", "79", "134"]


def test_cameras():
    assert [c.id for c in etageres.CAMERAS] == ["iso", "detail"]
    # le plafond est caché à toutes les vues (il masquerait le haut des étagères)
    assert all(c.reglages["coupes"] == r"^plafond__" for c in etageres.CAMERAS)


def test_rendus():
    assert [c.id for c in etageres.CAMERAS] == [k for k, _ in etageres.RENDUS]


def test_changements():
    assert etageres.CHANGEMENTS[0][0] == etageres.VERSION


@pytest.mark.parametrize("cle", [d["cle"] for d in etageres.DISPOSITIONS])
def test_volumes(cle):
    ps = etageres.pieces_3d(cle)
    assert ps and all(p.x0 < p.x1 and p.y0 < p.y1 and p.z0 < p.z1 for p in ps)
    assert [t["rep"] for t in etageres.tablettes(etageres.disposition(cle))][0] == "T1"


def test_disposition_est_une_copie():
    d = etageres.disposition("rangs")
    d["tablettes"].append((222, 0, 1))
    assert etageres.disposition("rangs") != d


def test_cache_declare():
    """Les quatre dispositions sont déclarées, seule Actuelle est rendue (voir le justfile)."""
    assert set(etageres.CACHE_RENDU.variantes) == {d["cle"] for d in etageres.DISPOSITIONS}
    assert etageres.CACHE_RENDU.cameras == "meubles.etageres"
    for chemin in etageres.CACHE_RENDU.code:
        assert (RACINE / chemin).is_file(), chemin


def test_empreinte_des_rendus():
    verifier_empreinte("pieces.salon.piece", "meubles.enfilade", "meubles.etageres")


# ------------------------------------------------------------------ la fiche : une cote changée se propage, une faute se dit
def fiche_avec(ancien, neuf):
    """La fiche, un passage changé dans son texte, sans toucher au fichier."""
    source = (RACINE / "meubles/etageres.py").read_text(encoding="utf-8")
    assert source.count(ancien) == 1, ancien
    module = types.ModuleType("etageres_essai")
    module.__file__ = etageres.__file__
    exec(compile(source.replace(ancien, neuf), "etageres_essai.py", "exec"), module.__dict__)
    return module


def page(m, cle, vue):
    v = m.vues(cle)[vue]
    return v.fiche + "".join(x.scene + x.fiche for x in v.elements)


def bloquants(m, cle="actuelle"):
    return [a.titre for a in m.alertes(m.etat(cle)) if a.niveau == "bloquant"]


def test_une_profondeur_changee_se_propage():
    e = fiche_avec('COTES("Profondeur des tablettes", 32,', 'COTES("Profondeur des tablettes", 30,')
    for cle in e.CLES:
        for vue in ("plans", "iso", "3d", "decoupe", "explication"):
            assert page(e, cle, vue) != page(etageres, cle, vue), (cle, vue)
        assert "× 30 × 2,7" in page(e, cle, "decoupe") and '× 30 × 2,7"' in page(e, cle, "3d")
    assert max(b.x1 for b in e.BLOCS) == 30 and max(p.x1 for p in e.pieces_3d()) == 30     # plan du salon, Blender
    assert not [t for t in bloquants(e) if t not in bloquants(etageres)]


@pytest.mark.parametrize("ancien,neuf,attendu", [
    ('COTES("Écart entre deux montants", 55,', 'COTES("Écart entre deux montants", 60,', "Tablette T1 (264 × 32) : ne tient pas"),
    ('COTES("Haut des montants", 229,', 'COTES("Haut des montants", 260,', "plafond"),
    ("TABLETTES = [(122, 0, 4),", "TABLETTES = [(123, 0, 4),", "à 123 : pas de trou"),
    ("TABLETTES = [(122, 0, 4), (157, 1, 4)", "TABLETTES = [(122, 0, 4), (142, 1, 4)", "20 d'un dessus à l'autre")])
def test_une_cote_impossible_alerte_sans_casser_la_page(ancien, neuf, attendu):
    e = fiche_avec(ancien, neuf)
    controles = re.sub(r"<[^>]+>", "", page(e, "actuelle", "controles")).replace("&#x27;", "'")
    assert attendu in controles and set(bloquants(e)) - set(bloquants(etageres)), bloquants(e)
    if "ne tient pas" in attendu:
        assert "Total incomplet" in page(e, "actuelle", "achats")


def test_la_place_suit_l_enfilade(monkeypatch):
    """Les cotes de l'enfilade sont lues dans sa fiche : la relever change le dessin, puis bloque."""
    monkeypatch.setitem(enfilade.ENFILADE, "z1", enfilade.ENFILADE["z1"] + 40)
    assert [t for t in bloquants(etageres) if "enfilade" in t]


@pytest.mark.parametrize("cle", etageres.CLES)
def test_controles(cle):
    e = etageres.etat(cle)
    assert chevauchements(e.m) == []
    titres = bloquants(etageres, cle)
    assert titres[0].startswith("Accroche à revoir") and any("niveau 172" in t for t in titres)
    # l'onglet lit les résultats de la Tenue : chaque taux au-dessus de 100 % y est, avec le même nombre
    assert [t for t in titres if t.endswith(" %")] == [f"{b.piece} : {round(b.taux * 100)} %" for b in etageres.bilan() if b.taux > 1]
    # l'avertissement est dans chaque vue où l'on fabrique ou achète
    for vue in ("plans", "3d", "decoupe", "montage", "achats", "controles"):
        assert etageres.A_REVOIR in page(etageres, cle, vue), vue


@pytest.mark.parametrize("cle", etageres.CLES)
def test_le_choix_de_l_accroche(cle):
    """Le chapitre ouvre l'Explication, avec huit schémas, et compte les pièces de la disposition ; il ne change pas le meuble."""
    texte = page(etageres, cle, "explication")
    choix = texte[:texte.index('class="chapo"')]
    assert 'href="#explication"' in etageres.A_REVOIR and choix.startswith("<h2>Accroche : le choix à faire</h2>")
    assert choix.count("<h3>Solution ") == 3 and choix.count("<svg") == 8 and "nan" not in choix
    appuis = sum(t["b"] - t["a"] + 1 for t in etageres.etat(cle).ts)
    assert f"pour {2 * appuis} morceaux de 28" in choix and f"{appuis} consoles de 27" in choix
    assert all(escape(url) in choix or url in choix for url, _ in etageres.SOURCES_CHOIX.values())


def test_la_vis_du_milieu_recoupe_un_trou():
    assert [(z, col, niv, round(p)) for z, col, niv, p, _ in etageres.vis_sur_trou()] == [(170, "avant", 172, 1), (210, "avant", 212, 1)]
