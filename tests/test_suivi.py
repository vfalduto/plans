"""Page de suivi : chaque choix et ses options, liens vers des pages construites, lien dans le menu."""
import importlib.util
from html import unescape
from pathlib import Path

from commun.gabarit import menu
from commun.modele import Site
from commun.suivi import Suivi, corps
from suivi import SUIVI

RACINE = Path(__file__).resolve().parents[1]


def _site():
    spec = importlib.util.spec_from_file_location("site_appartement", RACINE / "site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SITE


def test_chaque_choix_montre_toutes_ses_options():
    page = unescape(corps(SUIVI))
    for c in SUIVI.choix:
        assert c.question in page and len(c.options) >= 2
        assert c.conseil is None or 0 <= c.conseil < len(c.options)
        for nom, texte in c.options:
            assert nom in page and texte in page


def test_les_liens_menent_a_un_document_du_site():
    site = _site()
    connus = set()
    for p in site.pieces:
        for d in p.documents:
            connus |= {f"{p.id}/{d.id}/"} | {f"{p.id}/{d.id}/{v.id}.html" for v in d.variantes[1:]}
            connus |= {f"{p.id}/{d.id}/{a.nom}" for a in d.annexes}
    for lien in [c.lien for c in SUIVI.choix] + [e.lien for e in SUIVI.etats]:
        assert lien.split("#")[0] in connus, lien
    documents = {f"{p.id}/{d.id}/" for p in site.pieces for d in p.documents}
    assert documents == {e.lien for e in SUIVI.etats}      # l'avancement cite chaque document


def test_le_menu_y_mene_seulement_si_le_site_a_un_suivi():
    site = _site()
    assert 'href="../../suivi.html"' in menu(site, None, "salon/enfilade/")
    assert 'aria-current="page"' in menu(site, None, "suivi.html")
    assert "suivi.html" not in menu(Site(site.pieces), None, "journal.html")


def test_sans_choix():
    assert "Aucun choix en attente" in corps(Suivi("01/01/2027"))
