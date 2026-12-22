"""Aperçu local du site : construit, sert site/, puis reconstruit et recharge la page à chaque enregistrement.

  python3 outils/apercu.py [port]        (just apercu)

Surveille pieces/, meubles/, commun/ et site.py. Chaque construction part dans un processus neuf (python3 site.py) : aucun
module gardé en mémoire. Le script de rechargement est ajouté aux pages en les servant : les fichiers de site/ ne changent
pas. L'onglet 3D du salon y montre les vrais meubles IKEA s'ils sont dans 3d/modeles/ikea (outils/modeles_locaux.py), et le dit ;
`?publiee` au bout de l'adresse montre la page en ligne. Une construction en erreur garde la page précédente et y affiche l'erreur.
"""
import json
import os
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.append(str(RACINE / "outils"))
import modeles_locaux  # noqa: E402
SURVEILLES = ("pieces", "meubles", "commun", "site.py")
SUFFIXES = (".py", ".js", ".css")
PAS = 0.2                     # s entre deux regards sur les fichiers
ATTENTE = 25                  # s : une question sans changement est répondue quand même, et la page la repose

SCRIPT = """<script>
(async () => {
  let vu = %d, boite;
  for (;;) {
    let r;
    try { r = await (await fetch("/__apercu?vu=" + vu)).json(); } catch (e) { await new Promise(f => setTimeout(f, 1000)); continue; }
    if (r.version === vu) continue;
    vu = r.version;
    if (!r.erreur) { location.reload(); return; }
    if (!boite) {
      boite = document.createElement("pre");
      boite.style.cssText = "position:fixed;inset:auto 0 0 0;z-index:99;margin:0;max-height:50vh;overflow:auto;padding:14px 18px;background:#7A1C16;color:#fff;font:13px/1.45 ui-monospace,monospace;white-space:pre-wrap";
      document.body.append(boite);
    }
    boite.textContent = "La construction a échoué, la page montre la version d'avant.\\n\\n" + r.erreur;
  }
})();
</script>"""


class Etat:
    """La version servie (elle monte à chaque construction) et l'erreur de la dernière construction."""
    def __init__(self):
        self.version, self.erreur, self.change = 0, "", threading.Condition()

    def construire(self):
        t = time.time()
        r = subprocess.run([sys.executable, "site.py"], cwd=RACINE, capture_output=True, text=True)
        with self.change:
            self.version += 1
            self.erreur = "" if r.returncode == 0 else (r.stderr or r.stdout)[-4000:]
            self.change.notify_all()
        print(f"construit en {time.time() - t:.1f} s" if not self.erreur else self.erreur, flush=True)


def dates(racine=RACINE):
    """{fichier surveillé: date de modification}."""
    sortie = {}
    for nom in SURVEILLES:
        base = racine / nom
        for p in ([base] if base.is_file() else base.rglob("*")):
            if p.suffix in SUFFIXES:
                try:
                    sortie[p] = p.stat().st_mtime_ns
                except FileNotFoundError:            # remplacé pendant l'enregistrement
                    pass
    return sortie


def surveiller(etat, vues):
    while True:
        time.sleep(PAS)
        maintenant = dates()
        if maintenant != vues:
            vues = maintenant                        # relevé avant de construire : un enregistrement pendant reconstruit
            etat.construire()


class Pages(SimpleHTTPRequestHandler):
    def __init__(self, *args, etat, **kw):
        self.etat = etat
        super().__init__(*args, **kw)

    def do_GET(self):
        if self.path.startswith("/__apercu"):
            return self._attendre()
        modele = modeles_locaux.servir(self.path)
        if modele:
            return self._repondre(modele, "application/json")
        chemin = Path(self.translate_path(self.path))
        if chemin.is_dir() and self.path.split("?")[0].endswith("/"):
            chemin /= "index.html"
        if chemin.suffix != ".html" or not chemin.is_file():
            return super().do_GET()
        page = chemin.read_text(encoding="utf-8")
        if self.path.startswith("/" + modeles_locaux.PAGE) and not self.path.endswith("?publiee"):
            page = modeles_locaux.habiller(page)
        page = page.replace("</body>", SCRIPT % self.etat.version + "</body>", 1)
        return self._repondre(page.encode(), "text/html; charset=utf-8")

    def _attendre(self):
        vu = self.path.partition("vu=")[2]
        with self.etat.change:
            self.etat.change.wait_for(lambda: str(self.etat.version) != vu, ATTENTE)
            corps = json.dumps(dict(version=self.etat.version, erreur=self.etat.erreur))
        self._repondre(corps.encode(), "application/json")

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):   # page quittée pendant une question en attente
            pass

    def _repondre(self, corps, type_):
        self.send_response(200)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8800
    os.chdir(RACINE)
    etat, vues = Etat(), dates()
    ThreadingHTTPServer.request_queue_size = 128   # 5 par défaut : une page pleine d'images y perdait des connexions
    serveur = ThreadingHTTPServer(("127.0.0.1", port), partial(Pages, etat=etat, directory=str(RACINE / "site")))
    etat.construire()
    threading.Thread(target=surveiller, args=(etat, vues), daemon=True).start()
    print(f"http://127.0.0.1:{port}/", flush=True)
    try:
        modeles_locaux.convertir()               # les vrais meubles IKEA, s'ils sont là ; sans Blender, l'aperçu s'en passe
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"modèles IKEA non convertis : {e}", flush=True)
    if "--ouvrir" in sys.argv:
        subprocess.run(["open", "-g", f"http://127.0.0.1:{port}/"], check=False)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
