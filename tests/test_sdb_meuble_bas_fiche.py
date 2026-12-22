"""La fiche du meuble bas (meubles/meuble_bas.py) : une cote changée se propage partout, une cote impossible déclenche une alerte."""
import re
import types

import pytest

from commun import meuble_controles as controles
from commun.meuble import volumes
from meubles import meuble_bas as B
from tests.outils import RACINE

SOURCE = (RACINE / "meubles/meuble_bas.py").read_text(encoding="utf-8")


def fiche_avec(avant, apres):
    """La fiche, une ligne changée, comme si on l'éditait."""
    assert SOURCE.count(avant) == 1, avant
    m = types.ModuleType("fiche_essai")
    m.__dict__["__name__"] = "fiche_essai"
    import sys
    sys.modules["fiche_essai"] = m                           # les dataclass y cherchent leur module
    try:
        exec(compile(SOURCE.replace(avant, apres), "fiche_essai", "exec"), m.__dict__)
    finally:
        del sys.modules["fiche_essai"]
    return m


def bloquants(m):
    return [a.titre for a in m.alertes() if a.niveau == "bloquant"]


def test_les_planches_sont_a_la_place_des_blocs():
    """Le repère du moteur part du mur du fond et du mur sud : même place, même taille que les dessins."""
    blocs = {b.nom: b for b in B.blocs()}
    ps = {p.nom: p for p in B.planches()}
    assert len(ps) == len(blocs)
    for cle, (_, _, nom, _, _) in B.PIECES.items():
        b, p = blocs[cle], ps[nom]
        attendu = B.moteur(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1)
        if cle == "colonne":                                 # la boîte tournée dépasse de ses biseaux
            assert all(e[0] - 1.3 <= a[0] and a[1] <= e[1] + 1.3 for a, e in zip(p.emprise, attendu)) and p.angle == 45
        else:
            assert p.bornes == attendu
    pris = [B.moteur(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1) for b in blocs.values()]
    assert min(b[0][0] for b in pris) == 0 and max(b[2][1] for b in pris) == round(B.Z_DESSUS + B.COL_H, 4)


def test_la_porte_garde_ses_deux_decoupes():
    porte = next(p for p in B.planches() if p.nom == "porte")
    plein = lambda y, z: any(b[1][0] < y < b[1][1] and b[2][0] < z < b[2][1] for b in porte.morceaux)  # noqa: E731
    for y0, y1, z0, z1 in B.FENETRES:
        assert not plein(B.P.Y1 - (y0 + y1) / 2, (z0 + z1) / 2) and plein(B.P.Y1 - (y0 + y1) / 2, z0 - 1)
    assert sum((b[1][1] - b[1][0]) * (b[2][1] - b[2][0]) for b in porte.morceaux) == pytest.approx(
        B.PORTE_L * B.PORTE_H - 2 * B.FEN_L * B.FEN_H)


def test_controles_du_meuble_actuel():
    assert bloquants(B) == []
    titres = [a.titre for a in B.alertes()]
    for cote in ("Gonds de la porte d'entrée", "Largeur de la porte d'entrée", "Profondeur de la salle de bain", "Porte de la machine"):
        assert any(t.startswith(cote) and t.endswith("supposé") for t in titres), cote
    # la porte d'entrée ouverte à 90° arrête celle du placard au même angle que le texte de la page
    a = next(a for a in B.alertes() if "vantail de la porte d'entrée" in a.titre)
    assert f"porte à {int(B.ANGLE_VANTAIL)}°" in a.detail
    # les bacs sortent, porte du placard ouverte, quand la porte d'entrée est fermée
    assert not any("bac" in a.titre + a.detail for a in B.alertes() if "fermée" in a.titre)


def test_la_butee_arrete_la_porte_avant_la_poignee():
    (a,) = [a for a in B.alertes() if a.titre.startswith("porte : sa butée")]
    assert a.niveau == "ok" and f"à {B.OUVERTURE:.0f}°" in a.titre and "porte d'entrée fermée" in a.titre
    assert "0,8 cm entre le reste de la porte" in a.detail and "94 %" in a.detail
    assert not any("carrelage" in x.titre or "mur nord" in x.titre for x in B.alertes() if x.titre.startswith("porte :"))
    # sur la planche pleine : sous la poignée, au-dessus de la découpe du bas
    r = B.BUTEE["d"] / 2
    assert max(f[3] for f in B.FENETRES if f[3] < B.POI_Z0) < B.BUTEE["z"] - r and B.BUTEE["z"] + r < B.POI_Z0
    # une butée moins haute que la poignée ne sert à rien : le contrôle le dit
    m = fiche_avec('"Butée de la porte, hauteur", 3.8,', '"Butée de la porte, hauteur", 2.5,')
    assert any("ne dépasse pas assez" in a.titre for a in m.alertes())


def test_une_cote_changee_se_propage():
    """Plateau à 95 : joues, porte, colonne, dessins, débit, 3D et étapes suivent, sans autre retouche."""
    m = fiche_avec('"Dessus du plateau", 92,', '"Dessus du plateau", 95,')
    d = {r: lg for r, _, _, lg, _ in m.pieces_debit()}
    assert (d["B"], d["E"], d["G"]) == (91.2, 91, 62.8)
    vues = m.vues("")
    tout = lambda k: vues[k].fiche + "".join(e.scene + e.fiche for e in vues[k].elements)  # noqa: E731
    assert "dessus à 95" in tout("plans") and "91,2" in tout("decoupe") and "91,2 × 57,7 × 1,8" in tout("3d")
    assert "91,2 × 47,5" in tout("explication") and re.search(r"cales de 43,8", tout("montage"))
    assert tout("iso") != "".join(e.scene for e in B.vues("")["iso"].elements)
    assert max(v.z1 for v in volumes(m.meuble()) if v.nom.startswith("plateau")) == 95


@pytest.mark.parametrize("avant, apres, attendu", [
    ('"Dessus du plateau", 92,', '"Dessus du plateau", 87,', "Machine : -0,8 d'air"),
    ('"Bac SLIBB, hauteur", 25,', '"Bac SLIBB, hauteur", 40,', "Bacs : plus hauts"),
    ('"Bac SLIBB, largeur", 40,', '"Bac SLIBB, largeur", 47.4,', "bac du bas : s'arrête"),
    ('"Hauteur des vérins", 2,', '"Hauteur des vérins", 4,', "Vérins : hauteur hors"),
    ('"Dessus du plateau", 92,', '"Dessus du plateau", 118,', "Plan de découpe à refaire"),
    ('"Profondeur du plateau", 60,', '"Profondeur du plateau", 65,', "Plateau, chêne (A) : ne tient pas"),
    ('"Jeu entre le meuble et les murs", 0.3,', '"Jeu entre le meuble et les murs", -0.5,', "Le meuble fermé occupe la place de : mur sud"),
])
def test_une_cote_impossible_declenche_une_alerte(avant, apres, attendu):
    m = fiche_avec(avant, apres)
    assert any(t.startswith(attendu) for t in bloquants(m)), bloquants(m)
    assert m.vues("")["controles"].elements                  # la page se construit quand même


def test_la_colonne_tient_dans_l_angle():
    """À 45°, chants biseautés : rien ne touche les murs ; droite, elle les traverserait."""
    m = B.meuble()
    colonne = next(p for p in m.planches if p.nom == "colonne de prises")
    seule = type(m)("colonne", "fabriqué", [colonne], panneaux=B.FORMATS)
    assert not [a for a in controles.volumes(seule, B.obstacles()) if a.niveau == "bloquant"]
