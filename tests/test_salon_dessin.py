"""Salon, calculs et dessins partagés (pieces/salon/meubles.py, pieces/salon/dessin.py) : reprise de
3d/salon/commun.py et des aides SVG de plan.py, et dessins de référence (tests/fixtures/salon/)."""
import json

import pytest

from meubles import enfilade, etageres
from pieces.salon import dessin, meubles
from tests.outils import RACINE, meme_dessin


FIXTURES = RACINE / "tests" / "fixtures" / "salon"


def test_calculs_partages():
    for v in (0, 1.25, 8.8, 240, 60.84):
        assert (meubles.f(v), meubles.virg(v), meubles.virg(v, 2)) == (dessin.f(v), dessin.virg(v), dessin.virg(v, 2))
    neufs = etageres.pieces_3d() + enfilade.pieces_3d(ouvert=True)
    assert len(meubles.ordre(neufs)) == len(neufs)
    for p in neufs:
        for face in "xyz":
            assert meubles.aretes(p, face, neufs) is not None


def test_index_des_dessins():
    index = json.loads((FIXTURES / "index.json").read_text(encoding="utf-8"))
    assert sorted(index) == sorted(p.name for p in FIXTURES.glob("*.svg"))


@pytest.mark.parametrize("d", etageres.DISPOSITIONS, ids=lambda d: d["cle"])
def test_iso_des_etageres_comme_la_page(d):
    svg = dessin.iso_svg(etageres.pieces_3d(d["cle"]), f"Étagères, vue iso, disposition {d['nom']}")
    nom = f"etageres-etageres-vue-iso-disposition-{d['cle']}-{d['cle']}.svg"
    assert svg == (FIXTURES / nom).read_text(encoding="utf-8")


def test_iso_detail_comme_la_page():
    temoins = {
        "etageres-etageres-detail-d-une-entaille-en-vue-iso.svg": dessin.iso_svg(
            etageres.pieces_detail(), "Étagères, détail d'une entaille en vue iso", echelle=11,
            style="max-width:420px;display:block;margin:0 auto"),
    }
    for nom, svg in temoins.items():
        assert meme_dessin(svg, (FIXTURES / nom).read_text(encoding="utf-8")), nom
