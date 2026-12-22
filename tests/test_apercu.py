"""Aperçu local (outils/apercu.py) : surveille les bons fichiers, recharge la page, dit les erreurs."""
import importlib.util
import json
import os
import threading
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer

from tests.outils import RACINE

spec = importlib.util.spec_from_file_location("apercu", RACINE / "outils" / "apercu.py")
apercu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apercu)


def test_dates_suit_les_sources(tmp_path):
    (tmp_path / "meubles").mkdir()
    fiche = tmp_path / "meubles/x.py"
    fiche.write_text("a = 1")
    (tmp_path / "site.py").write_text("")
    (tmp_path / "meubles/note.md").write_text("")
    avant = apercu.dates(tmp_path)
    assert {p.name for p in avant} == {"x.py", "site.py"}
    os.utime(fiche, ns=(1, 1))
    assert apercu.dates(tmp_path) != avant


def test_page_servie_et_rechargement(tmp_path):
    (tmp_path / "index.html").write_text("<html><body>Bonjour</body></html>")
    etat = apercu.Etat()
    etat.version, etat.erreur = 3, "ligne 12"
    serveur = ThreadingHTTPServer(("127.0.0.1", 0), partial(apercu.Pages, etat=etat, directory=str(tmp_path)))
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    lire = lambda chemin: urllib.request.urlopen(f"http://127.0.0.1:{serveur.server_port}{chemin}").read().decode()  # noqa: E731
    try:
        page = lire("/")
        assert "Bonjour" in page and "vu = 3" in page and "__apercu" not in (tmp_path / "index.html").read_text()
        assert json.loads(lire("/__apercu?vu=2")) == {"version": 3, "erreur": "ligne 12"}
    finally:
        serveur.shutdown()
