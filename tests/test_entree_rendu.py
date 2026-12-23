"""Ce qui périme les images de l'entrée : ce que rendu.py lit, sans les teintes que la page recolore."""
import json
import re

import pytest

from commun import rendu_cache
from pieces.entree import piece
from pieces.entree.amenagement import document, victor
from tests.outils import RACINE

RENDU = (RACINE / "pieces/entree/amenagement/rendu.py").read_text()
# lus seulement pour un rendu en vraies couleurs (l'aperçu) : la page recolore ces surfaces
TEINTES = {"INDIA", "MUR_TEINTE"}


@pytest.mark.parametrize("module", [document, victor])
def test_tout_ce_que_le_rendu_lit_est_dans_l_empreinte(module):
    code = "\n".join(ligne.split("#")[0] for ligne in RENDU.splitlines())
    lus = set(re.findall(r"\bM\.([A-Z_]+)", code)) | set(re.findall(r'getattr\(M, "([A-Z_]+)"', code))
    donnes = set(module.volumes_rendu())
    assert "MEUBLES" in lus
    assert {n for n in lus if hasattr(module, n)} - TEINTES == donnes - {"FORMES"}
    assert "formes.parties(VARIANTE)" in code and "FORMES" in donnes


@pytest.mark.parametrize("module", [document, victor])
def test_une_teinte_ne_perime_pas_les_images(module, monkeypatch):
    def empreinte():
        return json.dumps(rendu_cache.donnees_variante(piece, module), sort_keys=True, default=rendu_cache._json)
    avant = empreinte()
    monkeypatch.setattr(module, "MUR_TEINTE", "color_moka")
    monkeypatch.setattr(module, "INDIA", dict(module.INDIA, couleur="#000000"))
    monkeypatch.setattr(document, "PAX_TEINTE", "color_moka")
    monkeypatch.setattr(document, "PLINTHE_TEINTE", "color_moka")
    monkeypatch.setattr(victor, "COUSSIN_DEFAUT", victor.COUSSIN_TEINTES[-1][0])
    assert empreinte() == avant
    monkeypatch.setattr(module, "APPLIQUE", dict(module.APPLIQUE, z=100))
    assert empreinte() != avant
