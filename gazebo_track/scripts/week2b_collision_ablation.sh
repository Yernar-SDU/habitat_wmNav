#!/bin/bash
# Collision-model ablation on the 3-scene subset (data/gazebo/subset_col3.json), progress executor, 3 repeats each:
#   variant A: habitatbot_c20 + full-resolution collision mesh (_fullcol worlds)
#   variant B: habitatbot_r23 (navmesh-equivalent radius 0.23) + _fullcol
# The baseline (habitatbot + decimated mesh) on these scenes is taken from c2p_subset200_r1..r3.
# Waits for the week-2 driver to finish first (never start containers while another slot is mid-episode).
# Usage: nohup bash gazebo_track/scripts/week2b_collision_ablation.sh > logs/gz/week2b_ablation.log 2>&1 &
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
log() { echo "$(date '+%m-%d %H:%M:%S') [ablation] $*"; }
W=week2_driv
while pgrep -f "${W}er.sh" >/dev/null; do sleep 120; done
until grep -q CONVERSIONS_DONE logs/gz/fullcol_conversions.log 2>/dev/null; do sleep 60; done
for s in 00861-GLAQ4DNUx5U 00815-h1zeeAwLh9Z 00821-eF36g7L6Z9M; do
  [ -f "data/gazebo/worlds/${s}_fullcol_unlit.sdf" ] || { log "missing _fullcol world for $s — abort"; exit 1; }
done
complete() { python3 - "$1" <<'PY'
import json, os, sys
sys.path.insert(0, 'gazebo_track/analysis'); from aggregate import load
sub = json.load(open('data/gazebo/subset_col3.json')); n = sum(1 for r in load(f'logs/gz/{sys.argv[1]}') if r['_valid']) if os.path.isdir(f'logs/gz/{sys.argv[1]}') else 0
print('yes' if n >= sub['n'] else f'no ({n}/{sub["n"]})')
PY
}
for R in r1 r2 r3; do
  for V in c20fc r23fc; do
    RUN="c2p_col3_${V}_$R"
    if [ "$(complete $RUN)" = yes ]; then log "$RUN complete"; continue; fi
    case $V in c20fc) RM=habitatbot_c20;; r23fc) RM=habitatbot_r23;; esac
    log "start $RUN ($RM + _fullcol)"
    ROBOT_MODEL=$RM WORLD_SUFFIX=_fullcol bash gazebo_track/scripts/run_gz_subset_lockstep.sh "$RUN" gt data/gazebo/subset_col3.json > "logs/gz/${RUN}.driver.log" 2>&1
    log "$RUN -> $(complete $RUN)"
  done
done
log "collision ablation finished"
