#!/bin/bash
# Arrange the habitat downloader output into the tree WMNav expects (see readme + SETUP_NOTES correction 1/2).
# Usage: bash scripts/arrange_hm3d.sh [DL_DIR]      (default: <repo>/data/_hm3d_dl)
# Downloader:  python -m habitat_sim.utils.datasets_download --username U --password P \
#                 --uids hm3d_val_v0.1 hm3d_val_v0.2 --data-path data/_hm3d_dl
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"          # habitat_wmNav/
DL="${1:-$ROOT/data/_hm3d_dl}"
for v in 0.1 0.2; do
  src="$DL/versioned_data/hm3d-$v/hm3d/val"
  dst="$ROOT/data/hm3d_v$v/val"
  [ -d "$src" ] || { echo "missing $src (download not finished?)"; continue; }
  mkdir -p "$dst"
  n=0
  for scene in "$src"/*/; do
    name="$(basename "$scene")"
    # skip the smoke scene symlink already pointing into _hm3d_example
    [ -L "$dst/$name" ] && rm "$dst/$name"
    ln -sfn "$(realpath --relative-to="$dst" "$scene")" "$dst/$name"; n=$((n+1))
  done
  cfg="$DL/versioned_data/hm3d-$v/hm3d/hm3d_annotated_basis.scene_dataset_config.json"
  [ -f "$cfg" ] && [ ! -f "$ROOT/data/hm3d_v$v/hm3d_annotated_basis.scene_dataset_config.json" ] && cp "$cfg" "$ROOT/data/hm3d_v$v/"
  echo "hm3d_v$v: linked $n scenes into $dst"
done
echo "now run: conda activate wmnav && cd $ROOT/WMNavigation && python scripts/check_scenes.py hm3d_v0.1 hm3d_v0.2"
