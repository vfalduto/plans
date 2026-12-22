#!/usr/bin/env python3
"""Lance Blender quand son tour vient : un seul à la fois, tous worktrees confondus.

    outils/blender_seul.py <arguments de Blender>

Le verrou est un fichier du dossier git commun à tous les worktrees. Blender en hérite : il se libère tout seul quand
Blender finit, même tué. `--version` n'attend pas. BLENDER_REEL : le Blender lancé (défaut /opt/homebrew/bin/blender).
"""
import fcntl
import os
import subprocess
import sys
from pathlib import Path

REEL = os.environ.get("BLENDER_REEL") or "/opt/homebrew/bin/blender"
RACINE = Path(__file__).resolve().parent.parent


def main():
    if sys.argv[1:] != ["--version"]:
        git = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=RACINE, check=True,
                             capture_output=True, text=True).stdout.strip()
        verrou = os.open(Path(git) / "blender.lock", os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            occupant = os.pread(verrou, 1000, 0).decode(errors="replace").strip()
            print(f"Blender occupé par {occupant or 'un autre rendu'} : en attente…", file=sys.stderr, flush=True)
            fcntl.flock(verrou, fcntl.LOCK_EX)
            print("Blender libre : le rendu démarre.", file=sys.stderr, flush=True)
        os.ftruncate(verrou, 0)
        os.pwrite(verrou, str(RACINE).encode(), 0)
        os.set_inheritable(verrou, True)
    os.execv(REEL, [REEL, *sys.argv[1:]])


if __name__ == "__main__":
    main()
