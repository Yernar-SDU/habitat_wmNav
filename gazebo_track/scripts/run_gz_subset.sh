#!/bin/bash
# Run the frozen subset (data/gazebo/subset200.json) in Gazebo, scene by scene. Resumable: episodes with an existing ep_*.json are skipped.
# Usage: bash gazebo_track/scripts/run_gz_subset.sh <run_name> [pose_source gt|slam|gt_drift] [subset json] [world_variant _unlit]
# Env: MAX_STEPS (500), SYNC (true)
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RUN="${1:?run name}"; POSE="${2:-gt}"; SUB="${3:-$ROOT/data/gazebo/subset200.json}"; VARIANT="${4:-_unlit}"
python3 - "$SUB" <<'PY' > /tmp/gz_subset_scenes.txt
import json, sys
d = json.load(open(sys.argv[1]))
for sid, idxs in sorted(d["per_scene"].items()):
    print(sid, d["scene_keys"][sid], ",".join(map(str, idxs)))
PY
total=$(wc -l < /tmp/gz_subset_scenes.txt); i=0
while read -r sid key idxs; do
  i=$((i+1)); echo "===== [$i/$total] $sid ($key) episodes $idxs ====="
  done_n=$(ls "$ROOT/logs/gz/$RUN/$sid"/ep_*.json 2>/dev/null | wc -l); want_n=$(echo "$idxs" | tr ',' '\n' | wc -l)
  if [ "$done_n" -ge "$want_n" ]; then echo "already complete ($done_n/$want_n)"; continue; fi
  bash "$ROOT/gazebo_track/scripts/run_gz_episodes.sh" "$sid" "$key" "$RUN" "$POSE" "$idxs" "$VARIANT" 2>&1 | grep -E "\] ep |WARN|Traceback|Error|results:" | cut -c1-200
done < /tmp/gz_subset_scenes.txt
echo "===== subset run $RUN finished ====="; python3 "$ROOT/gazebo_track/analysis/aggregate.py" "$ROOT/logs/gz/$RUN" | head -3
