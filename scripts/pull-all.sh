#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPOS_DIR="$ROOT_DIR/repos"
mkdir -p "$REPOS_DIR"

REPOS=(
  "patch-gg/pixelfx:pixelfx"
  "Vincentwei1021/video-shotcraft:video-shotcraft"
  "ManimCommunity/manim:manim"
  "ahujasid/mcp-for-blender:mcp-for-blender"
  "librosa/librosa:librosa"
  "pmndrs/react-three-rapier:react-three-rapier"
  "lemomo-ai/lemo-opuscar:lemo-opuscar"
)

for entry in "${REPOS[@]}"; do
  repo="${entry%%:*}"
  name="${entry##*:}"
  target="$REPOS_DIR/$name"
  echo ">>> [$name] $repo"
  if [ -d "$target/.git" ]; then
    git -C "$target" pull --ff-only
  else
    if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
      gh repo clone "$repo" "$target" -- --depth=1
    else
      git clone --depth=1 "https://github.com/$repo.git" "$target"
    fi
  fi
done

mkdir -p "$ROOT_DIR/.agents/skills" "$ROOT_DIR/projects"
ln -sfn "../../repos/pixelfx/skills/pixelfx" "$ROOT_DIR/.agents/skills/pixelfx"
ln -sfn "../../repos/video-shotcraft" "$ROOT_DIR/.agents/skills/video-shotcraft"
ln -sfn "../../repos/lemo-opuscar/plugin/skills/lemo-opuscar" "$ROOT_DIR/.agents/skills/lemo-opuscar"

echo "All 7 Motion Graphics Studio repositories are ready in $REPOS_DIR"
