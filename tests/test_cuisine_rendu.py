"""Cuisine, aménagement : volumes (pieces/cuisine/volumes.py) et chaîne de rendu Blender, sans Blender.

Les scripts importent bpy : ils sont lus comme du texte (et compilés), pas importés."""
import hashlib
import json
import os
import py_compile
import re
import subprocess
import sys

import pytest

from pieces.cuisine import piece
from tests.cuisine_anciens import FIXTURES
from tests.outils import RACINE

DOSSIER = RACINE / "pieces" / "cuisine" / "amenagement"
SCRIPTS = ("rendu.py", "video.py")
RENDUS = RACINE / "site" / "cuisine" / "amenagement" / "rendus"
# nouveau nom (id de caméra) -> ancien nom dans cuisine-v13-3d/
ANCIENS = {"iso_so": "iso", "iso_so_nuit": "iso_nuit"}


def _rendu_cache(*args, cwd):
    """`python3 -m commun.rendu_cache …` lancé depuis `cwd` (cache/empreintes/ se lit depuis le dossier courant)."""
    env = dict(os.environ, PYTHONPATH=str(RACINE), BLENDER_REEL="/opt/homebrew/bin/blender")
    return subprocess.run([sys.executable, "-m", "commun.rendu_cache", *args], cwd=cwd, env=env, capture_output=True,
                          text=True)


def test_cache_declare():
    from pieces.cuisine.amenagement import document
    c = document.CACHE_RENDU
    assert c.variantes == {"": ("pieces.cuisine.piece", "pieces.cuisine.modele")}
    assert c.code == ("pieces/cuisine/amenagement/rendu.py", "pieces/cuisine/volumes.py",
                      "pieces/cuisine/matieres.py", "3d/rendu.py")


def _volume_signe(morceaux):
    """Volume d'une surface fermée aux faces tournées vers l'extérieur (faces planes, éventail depuis leur 1er sommet)."""
    total = 0
    for pts, faces in morceaux:
        for f in faces:
            for i, j in zip(f[1:], f[2:]):
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = pts[f[0]], pts[i], pts[j]
                total += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
    return total / 6


def _aretes_ouvertes(morceaux):
    """Arêtes parcourues une seule fois : aucune si la surface est fermée et bien orientée."""
    cle = lambda p: tuple(round(v, 6) + 0.0 for v in p)  # noqa: E731
    sens = {(cle(pts[a]), cle(pts[b])) for pts, faces in morceaux for f in faces for a, b in zip(f, f[1:] + f[:1])}
    return [a for a in sens if a[::-1] not in sens]


def test_volumes():
    """Un volume fermé par objet du modèle, à son emprise ; le plan, l'évier et le caisson sont percés au droit du bac."""
    from pieces.cuisine import modele as M
    from pieces.cuisine.volumes import volumes
    liste = volumes()
    vs = dict(liste)
    assert len(vs) == len(liste)
    assert {f"{b.role}__{b.nom}" for b in [*M.ENVELOPPE, *M.MEUBLES, M.BALLON]} <= set(vs)
    for nom, morceaux in liste:
        assert not _aretes_ouvertes(morceaux), nom
        assert _volume_signe(morceaux) > 0, nom
    for b in [*M.ENVELOPPE, *M.MEUBLES]:
        pts = [p for sommets, _ in vs[f"{b.role}__{b.nom}"] for p in sommets]
        for k, bornes in enumerate(((b.x0, b.x1), (-b.y1, -b.y0), (b.z0, b.z1))):
            assert (min(p[k] for p in pts), max(p[k] for p in pts)) == pytest.approx(bornes, abs=0.03), b.nom
    trou = 41.2 * 41.2
    assert _volume_signe(vs["plan__plan_nord"]) == pytest.approx(270 * M.P_PLAN * 4 - trou * 4)
    assert _volume_signe(vs["caisson__caisson_b5"]) == pytest.approx(60 * 60 * 80 - trou * 16)
    assert _volume_signe(vs["cuve__evier_bac"]) == pytest.approx(40 * 40 * 20 - 39 * 39 * 19.5)


def test_volume_en_biais():
    from pieces.cuisine import modele as M
    from pieces.cuisine.volumes import _volume
    pan = _volume(M.Pan("porte", "essai", (10, 20), (40, 60), 2, 0, 100), [])
    assert not _aretes_ouvertes(pan) and _volume_signe(pan) == pytest.approx(50 * 2 * 100)


def test_cache_variantes():
    r = _rendu_cache("variantes", "cuisine/amenagement", cwd=RACINE)
    assert (r.returncode, r.stdout.strip()) == (0, "-"), r.stderr


@pytest.mark.skipif(not os.path.exists("/opt/homebrew/bin/blender"), reason="la version de Blender entre dans l'empreinte")
def test_toutes_les_vues_a_rendre(tmp_path):
    """Sans empreinte notée (dossier courant vide), les huit caméras de la pièce sont à rendre, dans leur ordre."""
    r = _rendu_cache("liste", "cuisine/amenagement", "-", "64", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == [c.id for c in piece.CAMERAS]
    assert len(piece.CAMERAS) == 8
    assert not (tmp_path / "cache").exists()        # `liste` ne note rien


@pytest.mark.parametrize("nom", SCRIPTS)
def test_chemins_de_la_chaine(nom, tmp_path):
    texte = (DOSSIER / nom).read_text(encoding="utf-8")
    for interdit in ("/Applications/Blender.app", "3d/sortie", "dirname(dirname(HERE))",
                     "sys.path.insert(0, os.path.dirname(HERE))", "R.OUT"):
        assert interdit not in texte, interdit
    py_compile.compile(str(DOSSIER / nom), cfile=str(tmp_path / "x.pyc"), doraise=True)
    if nom == "rendu.py":
        assert "piece.CAMERAS" in texte and "loc=(" not in texte
        assert 'spec_from_file_location("rendu_3d"' in texte
        assert "from pieces.cuisine import modele" in texte and "from pieces.cuisine import piece" in texte
        assert 'os.path.join(RACINE, M.PAPIER_PEINT["image"])' in texte
        assert "CUISINE_SORTIE" in texte and "CUISINE_APERCU" in texte
    if nom == "video.py":             # rendu.py chargé depuis son propre dossier
        assert re.search(r'os\.path\.join\(HERE, (fichier|"rendu\.py")\)', texte)


def test_anciens_scripts_deplaces():
    for nom in SCRIPTS:
        assert not (RACINE / "3d" / "v13" / nom).exists(), nom
    assert (DOSSIER / "__init__.py").exists()


def _recettes():
    """Nom -> texte (en-tête et corps) de chaque recette du justfile."""
    res, nom = {}, None
    for ligne in (RACINE / "justfile").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([a-z_][\w-]*)( [^:]*)?:(?!=)", ligne)
        if m and not ligne.startswith((" ", "\t")):
            nom = m.group(1)
            res[nom] = ligne + "\n"
        elif nom and ligne.startswith((" ", "\t")):
            res[nom] += ligne + "\n"
        elif not ligne.strip() or ligne.startswith("#"):
            nom = None
    return res


def test_recettes():
    recettes = _recettes()
    cuisine = {n: t for n, t in recettes.items() if n.startswith("cuisine-amenagement-")}
    # les rendus passent par `just rendu cuisine/amenagement` (déclaration CACHE_RENDU) ; restent les vidéos
    assert sorted(cuisine) == sorted(["cuisine-amenagement-video-apercu",
                                      "cuisine-amenagement-video"])
    for nom, texte in cuisine.items():
        assert "/Applications/" not in texte, nom
    for nom in ("cuisine-amenagement-video-apercu", "cuisine-amenagement-video"):
        assert '"{{blender}}" -b --python-exit-code 1 --python pieces/cuisine/amenagement/' \
            in cuisine[nom], nom
    # les anciennes recettes de rendu ne lancent plus les scripts de 3d/v13/
    for nom, texte in recettes.items():
        for script in SCRIPTS:
            assert f"3d/v13/{script}" not in texte, (nom, script)


def test_declaration_du_rendu():
    from pieces.cuisine.amenagement import document
    c = document.CACHE_RENDU
    assert c.script == "pieces/cuisine/amenagement/rendu.py" and (RACINE / c.script).is_file()
    assert c.png == "cuisine-{camera}.png" and c.sortie == ("CUISINE_SORTIE", "cache/cuisine")
    assert not (c.avant or c.avant_apercu or c.copie_apercu)     # rien à préparer : Blender lit le modèle


def test_essai_realiste_en_apercu_seulement(monkeypatch):
    """CUISINE_REALISTE=1 : l'aperçu lance realiste.py. Sans elle, rien ne change ; le script refuse un rendu définitif."""
    import importlib
    from pieces.cuisine.amenagement import document
    normal = document.CACHE_RENDU
    monkeypatch.setenv("CUISINE_REALISTE", "1")
    essai = importlib.reload(document).CACHE_RENDU
    monkeypatch.delenv("CUISINE_REALISTE")
    assert importlib.reload(document).CACHE_RENDU == normal
    assert essai.script == "pieces/cuisine/amenagement/realiste.py" and essai.code == normal.code
    assert "if not V.APERCU:\n        raise SystemExit" in (RACINE / essai.script).read_text(encoding="utf-8")


def test_apercu_lance_blender_a_sec(monkeypatch, tmp_path):
    """`just rendu-apercu cuisine/amenagement iso_so` : 16 échantillons, CUISINE_APERCU=1, sortie dans cache/apercu/."""
    from commun import rendu_cache
    appels = []
    monkeypatch.setattr(rendu_cache.subprocess, "run", lambda cmd, **kw: appels.append((cmd, kw)))
    monkeypatch.setattr(rendu_cache.shutil, "copy", lambda *a, **k: None)
    monkeypatch.delenv("CUISINE_SORTIE", raising=False)
    rendu_cache.apercu("cuisine/amenagement", ["iso_so"])
    (blender, kw), = appels
    assert blender[-3:] == ["--", "16", "iso_so"]
    assert "pieces/cuisine/amenagement/rendu.py" in blender
    assert kw["env"]["CUISINE_APERCU"] == "1" and kw["env"]["CUISINE_SORTIE"].endswith("cache/apercu")


def test_rendus_rendus():
    """Les huit rendus, un par caméra, en JPEG : refaits par `just rendu cuisine/amenagement` (23/12/2026, V13.40)."""
    ids = [c.id for c in piece.CAMERAS]
    assert len(ids) == 8
    assert sorted(p.name for p in RENDUS.iterdir()) == sorted(f"{i}.jpg" for i in ids)
    for i in ids:
        octets = (RENDUS / f"{i}.jpg").read_bytes()
        assert octets[:3] == b"\xff\xd8\xff" and len(octets) > 50_000, i
