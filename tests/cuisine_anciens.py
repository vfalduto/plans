"""Outils des tests de la cuisine : les sorties de référence (fixtures/cuisine/) et ce qu'il faut en ignorer.

Les générateurs de 3d/v13/ sont tous partis ; le dernier, porte.py, avec la porte pliante (V13.39). Les références des dessins, des
textes et du modèle sont celles de la V13.39.
"""
import re

from tests.outils import RACINE

FIGEE = "V13.32"         # version affichée par les pages figées de fixtures/cuisine/
FIXTURES = RACINE / "tests" / "fixtures" / "cuisine"


def sans_reprise(page):
    """Sans les marques « à retravailler » de C1 (V13.35) et « à essayer » de la porte du cellier (V13.39), que les références n'ont pas : dessin, texte, CSS."""
    page = re.sub(r'<g class="reprise">.*?</g>| <b class="reprise">.*?</b>', "", page, flags=re.S)
    return re.sub(r"\.reprise-c\{.*\n\.reprise-e\{.*\n", "", page)
