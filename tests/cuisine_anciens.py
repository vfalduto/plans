"""Outils des tests de la cuisine : les anciens modules de 3d/v13/, chargés à la demande.

Chaque ancien module (modele, porte ; plan et imprimable sont partis) est importé seul, au premier besoin, comme le font les anciens
générateurs (3d/v13/ en tête de sys.path). Un ancien module absent fait sauter (skip) les seuls tests qui le lisent ; une erreur d'import échoue.
"""
import importlib
import re
import sys

import pytest

from tests.outils import RACINE

ANCIEN = RACINE / "3d" / "v13"
FIGEE = "V13.32"         # version affichée par les pages figées de fixtures/cuisine/
FIXTURES = RACINE / "tests" / "fixtures" / "cuisine"
_NOMS = ("modele", "porte")
_cache = {}


def ancien(nom):
    """Module `nom` de 3d/v13/ (et ses dépendances), importé une fois ; skip s'il n'existe plus (une erreur d'import fait échouer)."""
    if nom in _cache:
        return _cache[nom]
    if not (ANCIEN / f"{nom}.py").exists():
        pytest.skip(f"3d/v13/{nom}.py n'existe plus")
    gardes = {n: sys.modules.pop(n) for n in _NOMS if n in sys.modules}
    sys.modules.update(_cache)                       # dépendances déjà chargées : les mêmes objets
    sys.path.insert(0, str(ANCIEN))
    try:
        importlib.import_module(nom)
    finally:
        sys.path[:] = [p for p in sys.path if p != str(ANCIEN)]   # les anciens modules s'y remettent eux-mêmes
        for n in _NOMS:
            m = sys.modules.pop(n, None)
            if m is not None:
                _cache.setdefault(n, m)
        sys.modules.update(gardes)
    return _cache[nom]


def sans_reprise(page):
    """Sans la marque « à retravailler » de C1 (V13.35), que les références n'ont pas : son dessin, son texte, son CSS."""
    page = re.sub(r'<g class="reprise">.*?</g>| <b class="reprise">.*?</b>', "", page, flags=re.S)
    return re.sub(r"\.reprise-c\{.*\n\.reprise-e\{.*\n", "", page)
