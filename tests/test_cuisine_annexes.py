"""Page annexe de la cuisine/aménagement : la version imprimable, à côté du document (cuisine/amenagement/imprimable.html) ;
celle de l'ancienne page, liens rebasés et points médians remplacés, rien d'autre."""
import posixpath
import re

from commun.construction import construire
from commun.modele import Piece, Site
from pieces.cuisine.amenagement import document, imprimable
from pieces.cuisine.modele import VERSION
from tests.cuisine_anciens import FIGEE, FIXTURES, sans_reprise
from tests.outils import RACINE

IMPRIMABLE = "cuisine/amenagement/imprimable.html"


def _sans_median(page):
    return page.replace(" · ", ", ")


def test_imprimable_identique_hors_liens():
    attendu = (FIXTURES / "imprimable.html").read_text(encoding="utf-8").replace(FIGEE, VERSION)
    attendu = _sans_median(attendu.replace('href="favicon.svg"', 'href="../../favicon.svg"')
                           .replace('href="apple-touch-icon.png"', 'href="../../apple-touch-icon.png"')
                           .replace('href="cuisine-v13.html"', 'href="./"'))
    page = imprimable.page()
    assert sans_reprise(page) == attendu
    assert "·" not in page
    assert imprimable.page(IMPRIMABLE) == page


def test_annexes_declarees():
    doc = document.construire_document()
    assert [a.nom for a in doc.annexes] == ["imprimable.html"]


def test_annexes_liens_locaux(tmp_path):
    """Chaque src/href local de l'annexe, résolu depuis son adresse sous site/, existe dans le site construit ou dans site/."""
    doc = document.construire_document()
    sortie = tmp_path / "site"
    construire(Site((Piece("cuisine", "Cuisine", (doc,)),)), (), RACINE, sortie)
    for depuis in (IMPRIMABLE,):
        page = (sortie / depuis).read_text(encoding="utf-8")
        liens = re.findall(r'(?:src|href)="([^"#?]+)', page)
        locaux = [l for l in liens if not re.match(r"[a-z]+:", l)]
        assert locaux, depuis
        for lien in locaux:
            chemin = posixpath.normpath(posixpath.join(posixpath.dirname(depuis), lien))
            chemin = chemin + "/index.html" if lien.endswith("/") else chemin
            assert (sortie / chemin).exists() or (RACINE / "site" / chemin).exists(), (depuis, lien)
