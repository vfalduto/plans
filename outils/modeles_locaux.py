"""Aperçu local seulement : les vrais modèles IKEA à la place des formes redessinées, dans l'onglet 3D du salon.

Leurs fichiers (3d/modeles/ikea/, hors de git) ne sont pas redistribuables : ils n'entrent ni dans git ni dans site/. L'aperçu
(outils/apercu.py) les convertit dans cache/modeles_locaux/, change la page en la servant, et la page le dit. Une page demandée avec
`?publiee` est servie telle qu'elle sera en ligne.

  python3 outils/modeles_locaux.py        (just modeles-locaux) convertit ce qui manque
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SOURCES, CACHE = RACINE / "3d" / "modeles" / "ikea", RACINE / "cache" / "modeles_locaux"
PAGE, ADRESSE = "salon/amenagement/", "/__modeles/"
TEINTES = {"soderhamn-3": ("0.08", "0.6")}         # le modèle est beige : ramené au gris du canapé choisi, comme dans le rendu
# (élément de la page, fichier, angle, debout) ; debout : couché sur son grand côté, le plateau vers l'est
ELEMENTS = (("Canapé", "soderhamn-3", 0, False), ("Siège DYVLINGE", "dyvlinge", 90, False), ("Table basse", "ugglerum", 0, False),
            ("Table basse, rangée debout", "ugglerum", 0, True))
AVIS = "Aperçu local, vrais fichiers IKEA : {noms}. En ligne : formes redessinées. Les mesures restent celles du plan, que le fichier peut dépasser un peu."


def convertir():
    """Convertit les fichiers présents qui ne le sont pas encore, un Blender à la fois."""
    blender = os.environ.get("BLENDER", str(RACINE / "outils" / "blender_seul.py"))
    for nom in dict.fromkeys(e[1] for e in ELEMENTS):
        source, sortie = SOURCES / f"{nom}.glb", CACHE / f"{nom}.json"
        if not source.is_file() or sortie.is_file() and sortie.stat().st_mtime >= source.stat().st_mtime:
            continue
        CACHE.mkdir(parents=True, exist_ok=True)
        subprocess.run([blender, "-b", "--python-exit-code", "1", "--python", str(RACINE / "outils" / "modele_3d.py"), "--", str(source),
                        str(sortie), "99999", *TEINTES.get(nom, ())], check=True, stdout=subprocess.DEVNULL)


def lire(nom, dossier=CACHE):
    """Le modèle converti ; « nom-debout » : tourné, ses points (long, large, haut) deviennent (haut, long, large)."""
    modele = json.loads((dossier / f"{nom.removesuffix('-debout')}.json").read_text(encoding="utf-8"))
    if nom.endswith("-debout"):
        p, b = modele["p"], modele["b"]
        modele["p"] = [v for i in range(0, len(p), 3) for v in (p[i + 2], p[i], p[i + 1])]
        modele["b"] = [*b[4:], *b[:4]]
    return modele


def servir(chemin, dossier=CACHE):
    """Le JSON d'un modèle demandé sous ADRESSE, ou None."""
    m = re.fullmatch(ADRESSE + r"([\w-]+)\.json", chemin)
    if not m or m[1].removesuffix("-debout") not in {e[1] for e in ELEMENTS} or not (dossier / f"{m[1].removesuffix('-debout')}.json").is_file():
        return None
    return json.dumps(lire(m[1], dossier), separators=(",", ":")).encode()


def habiller(html, dossier=CACHE):
    """La page de l'aperçu : les modèles présents remplacent les formes de leurs éléments, centrés sur leur volume du plan."""
    presents = [e for e in ELEMENTS if (dossier / f"{e[1]}.json").is_file()]
    script = re.search(r'(<script type="application/json">)(.*?)(</script>)', html, re.S)
    if not presents or not script:
        return html
    donnees = json.loads(script[2])
    modele = donnees["modele"]
    for nom, fichier, angle, debout in presents:
        cle = fichier + ("-debout" if debout else "")
        b = lire(cle, dossier)["b"]
        etats = dict.fromkeys(f.get("si") for f in modele["formes"] if f["n"] == nom)
        modele["formes"] = [f for f in modele["formes"] if f["n"] != nom]
        modele["dessins"][cle] = {"u": f"{ADRESSE}{cle}.json"}
        cx, cy = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        if angle == 90:
            cx, cy = -cy, cx
        for si in etats:
            v = [p["b"] for p in modele["planches"] if p["n"] == nom and p.get("si") == si]
            x, y = ((min(c[i] for c in v) + max(c[i + 1] for c in v)) / 2 for i in (0, 2))
            modele["formes"].append(dict(n=nom, o=cle, p=[x - cx, y - cy, -b[4]], a=angle) | ({"si": si} if si else {}))
    donnees["avis"] = AVIS.format(noms=", ".join(dict.fromkeys(e[0].split(",")[0].lower().replace("dyvlinge", "DYVLINGE") for e in presents)))
    return html[:script.start(2)] + json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/") + html[script.end(2):]


if __name__ == "__main__":
    sys.exit(convertir())
