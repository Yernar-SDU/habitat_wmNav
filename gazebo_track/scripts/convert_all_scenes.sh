#!/bin/bash
# Convert every HM3D v0.2 val scene that has ObjectNav episodes: Gazebo model/world, recomputed navmesh, episode metadata.
# Usage: bash gazebo_track/scripts/convert_all_scenes.sh [--only-missing]   (runs at low priority; ~1 min per scene)
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
GZ="$ROOT/miniconda3_placeholder"; PYG="$HOME/miniconda3/envs/gztools/bin/python"; PYA="$HOME/miniconda3/envs/apexnav/bin/python"
SRC="$ROOT/data/_hm3d_dl/versioned_data/hm3d-0.2/hm3d/val"
export MAGNUM_LOG=quiet HABITAT_SIM_LOG=quiet
n=0; fail=0
for content in "$ROOT"/data/objectnav_hm3d_v2/val/content/*.json.gz; do
  key="$(basename "$content" .json.gz)"
  scene_dir="$(ls -d "$SRC"/*-"$key" 2>/dev/null | head -1)"; [ -n "$scene_dir" ] || { echo "no scene dir for $key"; fail=$((fail+1)); continue; }
  sid="$(basename "$scene_dir")"; glb="$scene_dir/$key.glb"
  [ -f "$glb" ] || { echo "no plain glb for $sid"; fail=$((fail+1)); continue; }
  if [ "${1:-}" = "--only-missing" ] && [ -f "$ROOT/data/gazebo/worlds/${sid}_unlit.sdf" ] && [ -f "$ROOT/data/gazebo/navmesh/$sid.navmesh" ] && [ -f "$ROOT/data/gazebo/episodes/$key.json" ]; then
    echo "skip $sid (done)"; continue; fi
  echo "== $sid =="
  nice -n 10 "$PYG" "$ROOT/gazebo_track/hm3d2gz/convert_scene.py" --glb "$glb" --out "$ROOT/data/gazebo/models" --decimate 200000 --lit 2>&1 | grep -E "collision|bounds|done|Error|error" | tail -3
  nice -n 10 "$PYA" "$ROOT/gazebo_track/hm3d2gz/recompute_navmesh.py" --scene "$ROOT/data/hm3d_v0.2/val/$sid/$key.basis.glb" --out "$ROOT/data/gazebo/navmesh" 2>&1 | grep -v "^\[" | tail -1
  "$PYG" "$ROOT/gazebo_track/hm3d2gz/episode_meta.py" --episodes "$content" --out "$ROOT/data/gazebo/episodes" | tail -1
  n=$((n+1))
done
echo "converted $n scenes, $fail failures"; ls "$ROOT/data/gazebo/worlds" | grep -c "_unlit.sdf"
