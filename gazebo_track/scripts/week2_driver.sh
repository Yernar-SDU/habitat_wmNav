#!/bin/bash
# Week-2 driver: three progress-mode C2 repeats on the frozen subset (two slots, lockstep), the E-B renderer study between
# repeats (slots idle), then a C3 (slam pose) run. Everything resumable: rerun the driver and finished runs are skipped.
# Usage: nohup bash gazebo_track/scripts/week2_driver.sh > logs/gz/week2_driver.log 2>&1 &
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
log() { echo "$(date '+%m-%d %H:%M:%S') [driver] $*"; }
complete() { python3 - "$1" <<'PY'
import json, os, sys
sys.path.insert(0, 'gazebo_track/analysis'); from aggregate import load
sub = json.load(open('data/gazebo/subset200.json')); n_valid = sum(1 for r in load(f'logs/gz/{sys.argv[1]}') if r['_valid']) if os.path.isdir(f'logs/gz/{sys.argv[1]}') else 0
print('yes' if n_valid >= sub['n'] else f'no ({n_valid}/{sub["n"]})')
PY
}
EB_SCENES="$(python3 -c "import json; d=json.load(open('data/gazebo/subset200.json')); print(' '.join(sorted(d['per_scene'])[:20]))")"
for R in r1 r2 r3; do
  RUN="c2p_subset200_$R"
  if [ "$(complete $RUN)" = yes ]; then log "$RUN complete, skipping"; continue; fi
  log "start $RUN"; bash gazebo_track/scripts/run_gz_subset_lockstep.sh "$RUN" gt > "logs/gz/${RUN}.driver.log" 2>&1; log "$RUN -> $(complete $RUN)"
  if [ "$R" = r1 ] && [ ! -f logs/eb/subset20/DONE ]; then
    log "E-B renderer study (20 scenes x 12 poses) while slots are idle"
    bash gazebo_track/scripts/eb_scenes.sh logs/eb/subset20 12 $EB_SCENES > logs/eb/subset20.log 2>&1 && touch logs/eb/subset20/DONE
    log "E-B done"
  fi
done
RUN=c3p_subset200_r1
if [ "$(complete $RUN)" != yes ]; then log "start $RUN (slam pose)"; bash gazebo_track/scripts/run_gz_subset_lockstep.sh "$RUN" slam > "logs/gz/${RUN}.driver.log" 2>&1; log "$RUN -> $(complete $RUN)"; fi
log "week-2 driver finished"
