set shell := ["bash", "-euo", "pipefail", "-c"]

repo := "vfalduto/plans"
site := "https://vfalduto.github.io/plans/"
# Blender passe par une file d'attente : un seul à la fois, tous worktrees confondus (BLENDER=<binaire> pour l'éviter)
blender := env_var_or_default("BLENDER", justfile_directory() / "outils/blender_seul.py")

# Liste les commandes
default:
    @just --list

# Construit site/ (toutes les pièces, ou seulement celles données : just site entree/amenagement)
site *args:
    python3 site.py {{args}}

# Construit site/ puis le sert et l'ouvre, sans prendre le focus (port 8800 ; un chantier a le sien, dans cache/port)
apercu:
    #!/usr/bin/env bash
    set -euo pipefail
    exec python3 outils/apercu.py "$(cat cache/port 2>/dev/null || echo 8800)" --ouvrir

# Met en ligne ce qui est validé sur main (refuse ailleurs, ou s'il reste des modifications) ; GitHub Actions construit les pages
sync:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ "$(git branch --show-current)" != main ]; then echo "just sync : seulement depuis main" >&2; exit 1; fi
    if [ -n "$(git status --porcelain)" ]; then
        echo "just sync : des modifications ne sont pas validées, rien n'est publié" >&2; git status --short >&2; exit 1
    fi
    git pull --ff-only --quiet      # pas de rebase : il rejouerait les fusions des chantiers une par une
    python3 site.py      # une construction qui échoue ne part pas en ligne
    git push --quiet
    just pages-wait

# worktree .claude/worktrees/<branche> (branche partie de main si nouvelle), modèles et textures liés, port d'aperçu à lui
# Ouvre un chantier dans son worktree, et un onglet Rex avec un Claude qui reçoit le brief
chantier branche brief="":
    #!/usr/bin/env bash
    set -euo pipefail
    cd "$(git worktree list --porcelain | sed -n '1s/^worktree //p')"
    dir=".claude/worktrees/{{branche}}"
    if [ -d "$dir" ]; then echo "worktree déjà présent : $dir"
    elif git show-ref --verify --quiet "refs/heads/{{branche}}"; then git worktree add "$dir" "{{branche}}"
    else git worktree add -b "{{branche}}" "$dir" main; fi
    for d in modeles textures; do
        if [ -d "3d/$d" ] && [ ! -e "$dir/3d/$d" ]; then ln -s "$PWD/3d/$d" "$dir/3d/$d"; fi
    done
    mkdir -p "$dir/cache"
    if [ ! -f "$dir/cache/port" ]; then
        port=8801
        while git worktree list --porcelain | sed -n 's/^worktree //p' | while read -r w; do cat "$w/cache/port" 2>/dev/null || true; done | grep -qx "$port"; do port=$((port + 1)); done
        echo "$port" > "$dir/cache/port"
    fi
    echo "chantier prêt : $dir, aperçu sur le port $(cat "$dir/cache/port") (just apercu)"
    cmd=(claude -n "{{branche}}")
    brief={{quote(brief)}}; if [ -n "$brief" ]; then cmd+=("$brief"); fi
    if [ -n "${REX_SESSION:-}" ] && command -v rex >/dev/null; then
        rex window new -s "$REX_SESSION" "{{branche}}" -c "$PWD/$dir" --focus=false -- "${cmd[@]}" >/dev/null
        echo "onglet Rex « {{branche}} » ouvert avec Claude"
    else
        echo "hors Rex : cd $(printf %q "$PWD/$dir") && $(printf '%q ' "${cmd[@]}")"
    fi

# Ferme un chantier fusionné dans main : retire le worktree et la branche (refuse s'il reste du travail non validé ou non fusionné)
chantier-fin branche:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "$(git worktree list --porcelain | sed -n '1s/^worktree //p')"
    dir=".claude/worktrees/{{branche}}"
    [ -d "$dir" ] || { echo "pas de chantier : $dir" >&2; exit 1; }
    if [ -n "$(git -C "$dir" status --porcelain)" ]; then
        echo "{{branche}} : modifications non validées, rien n'est retiré" >&2; git -C "$dir" status --short >&2; exit 1
    fi
    if ! git merge-base --is-ancestor "{{branche}}" main; then
        echo "{{branche}} : commits pas encore dans main, rien n'est retiré" >&2; git log --oneline "main..{{branche}}" >&2; exit 1
    fi
    git worktree remove "$dir"
    git branch -q -D "{{branche}}"      # déjà vérifiée dans main
    echo "chantier {{branche}} fermé"

# Lance la session coordinateur (agent .claude/agents/coordinateur.md) dans le checkout principal
coordinateur:
    cd "$(git worktree list --porcelain | sed -n '1s/^worktree //p')" && claude --agent coordinateur -n coordinateur-appart

# Attend la fin de l'exécution de pages.yml pour le dernier commit
pages-wait:
    #!/usr/bin/env bash
    set -euo pipefail
    sha=$(git rev-parse HEAD)
    echo "Publication GitHub Actions de ${sha:0:7}…"
    id=""
    for _ in $(seq 1 30); do
      id=$(gh run list --repo {{repo}} --workflow pages.yml --commit "$sha" --json databaseId --jq '.[0].databaseId // empty')
      [ -n "$id" ] && break
      sleep 2
    done
    if [ -z "$id" ]; then
      echo "Aucune exécution de pages.yml pour ${sha:0:7} : https://github.com/{{repo}}/actions" >&2
      exit 1
    fi
    gh run watch "$id" --repo {{repo}} --exit-status
    echo "En ligne : {{site}}"

# Porte du cellier : régénère site/cuisine-v13-porte-cellier.html (page figée hors du menu) depuis pieces/cuisine/modele.py
v13-porte:
    python3 3d/v13/porte.py

# Ce qui distingue un document (script, variables, bois du salon) est dans sa CACHE_RENDU (document.py).
# Rendus 3D (Blender) d'un document → site/<piece>/<document>/rendus/, puis sa page ; ne rend que les caméras dont l'empreinte a changé, ou celles nommées
rendu page echantillons="64" *vues:
    python3 -m commun.rendu_cache rendre {{page}} {{echantillons}} {{vues}}

# Aperçu rapide d'un document (16 échantillons, 800 × 600) → cache/apercu/, sans cache ni copie dans site/ ; sans caméra nommée, toutes celles du document
rendu-apercu page *vues:
    python3 -m commun.rendu_cache apercu {{page}} {{vues}}

# Cuisine, aménagement : vidéo du tour à 360° en vue iso, mannequin au centre, aperçu EEVEE 960 × 540 → cache/cuisine/cuisine-video-apercu-360.mp4
cuisine-amenagement-video-apercu:
    "{{blender}}" -b --python-exit-code 1 --python pieces/cuisine/amenagement/video.py -- apercu

# Cuisine, aménagement : la même vidéo en définitif (Cycles, 1920 × 1080) → cache/cuisine/cuisine-video-360.mp4
cuisine-amenagement-video echantillons="64":
    "{{blender}}" -b --python-exit-code 1 --python pieces/cuisine/amenagement/video.py -- {{echantillons}}

# 3D des pages : allège les modèles libres (CC0) de 3d/modeles → commun/modeles/ (dans git, avec SOURCES.md)
modeles-3d:
    #!/usr/bin/env bash
    set -euo pipefail
    for m in "potted_plant_04 2600" "ceramic_vase_04 900" "wooden_bowl_01 1400"; do
      set -- $m
      "{{blender}}" -b --python-exit-code 1 --python outils/modele_3d.py -- "3d/modeles/$1/$1.gltf" "commun/modeles/$1.json" "$2"
    done

# 3D des pages : convertit les modèles IKEA pour l'aperçu local → cache/modeles_locaux/ (jamais dans git ni en ligne) ; just apercu le fait aussi
modeles-locaux:
    BLENDER="{{blender}}" python3 outils/modeles_locaux.py

# Recherches Leboncoin : serveur local des pages achats/ (boutons ★ / ✕), voir .claude/skills/lbc/SKILL.md
achats port="8765":
    uv run .claude/skills/lbc/achats.py servir --port {{port}}

# Recherches Leboncoin : tests (sans réseau)
achats-tests:
    cd .claude/skills/lbc && uv run -q --no-project --with pytest --with lbc==1.1.7 pytest -q tests

# Tests du site (commun/, site.py) ; construit d'abord site/, que des tests lisent
tests: site
    uv run -q --no-project --with pytest pytest -q tests
