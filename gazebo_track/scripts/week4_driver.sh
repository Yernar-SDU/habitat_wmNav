#!/bin/bash
# Week-4 driver (19 Sep 2026): the causal test of the rendering explanation — C2 (final executor, GT pose) with the bridge's RGB
# exposure matched to Habitat (RGB_GAIN=1.65, the mean Habitat/Gazebo brightness ratio of the E-B study), repeats r1..r3.
# Waits for the week-3 unit to finish (never start containers while another slot is mid-episode), then a 1-episode smoke run
# whose first saved frame must be ~1.65x brighter than the same episode's first frame in c2p_subset200_r1, then the full runs.
# Usage: systemd-run --user --unit=gz-week4 ... bash gazebo_track/scripts/week4_driver.sh
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
log() { echo "$(date '+%m-%d %H:%M:%S') [week4] $*"; }
GAIN="${RGB_GAIN:-1.65}"; PY=~/miniconda3/envs/apexnav/bin/python
complete() { python3 - "$1" <<'PY'
import json, os, sys
sys.path.insert(0, 'gazebo_track/analysis'); from aggregate import load
sub = json.load(open('data/gazebo/subset200.json')); n = sum(1 for r in load(f'logs/gz/{sys.argv[1]}') if r['_valid']) if os.path.isdir(f'logs/gz/{sys.argv[1]}') else 0
print('yes' if n >= sub['n'] else f'no ({n}/{sub["n"]})')
PY
}
arm_janitor() { for pid in $(pgrep -f "planner_janito[r].sh"); do kill "$pid" 2>/dev/null; done; sleep 1; nohup bash gazebo_track/scripts/planner_janitor.sh "$1" >> logs/gz/planner_janitor.log 2>&1 & log "janitor armed for $1"; }

log "waiting for gz-week3 to finish"
while systemctl --user is-active --quiet gz-week3; do sleep 120; done
log "gz-week3 inactive; starting"

# smoke: one episode with the gain, brightness check against the ungained run
if [ ! -f logs/gz/c2g_smoke/OK ]; then
  rm -rf logs/gz/c2g_smoke; arm_janitor c2g_smoke
  SCENE_LIMIT=1 EPS_LIMIT=1 RGB_GAIN=$GAIN bash gazebo_track/scripts/run_gz_subset_lockstep.sh c2g_smoke gt > logs/gz/c2g_smoke.driver.log 2>&1
  $PY - "$GAIN" <<'PY' && touch logs/gz/c2g_smoke/OK
import glob, os, sys, numpy as np
from PIL import Image
g = float(sys.argv[1]); a = sorted(glob.glob("logs/gz/c2g_smoke/*/frames_*/step_001.png"))
assert a, "smoke run produced no frame"
scene = a[0].split("/")[3]; key = a[0].split("/")[4]
b = f"logs/gz/c2p_subset200_r1/{scene}/{key}/step_001.png"; assert os.path.exists(b), f"no reference frame {b}"
ma = np.asarray(Image.open(a[0]).convert("RGB"), dtype=float).mean(); mb = np.asarray(Image.open(b).convert("RGB"), dtype=float).mean()
ratio = ma / mb; print(f"smoke frame mean {ma:.1f} vs reference {mb:.1f}: ratio {ratio:.2f} (gain {g})")
assert 1.25 <= ratio <= 1.95, "brightness ratio outside the expected band -> gain not applied or clipped; aborting"
PY
  [ -f logs/gz/c2g_smoke/OK ] || { log "SMOKE CHECK FAILED — see above; not starting the full runs"; exit 1; }
  log "smoke check passed"
fi

for R in r1 r2 r3; do
  RUN="c2g_subset200_$R"
  if [ "$(complete $RUN)" = yes ]; then log "$RUN complete, skipping"; continue; fi
  arm_janitor "$RUN"; log "start $RUN (RGB_GAIN=$GAIN, progress executor, GT pose)"
  RGB_GAIN=$GAIN bash gazebo_track/scripts/run_gz_subset_lockstep.sh "$RUN" gt > "logs/gz/${RUN}.driver.log" 2>&1; log "$RUN -> $(complete $RUN)"
done
for pid in $(pgrep -f "planner_janito[r].sh"); do kill "$pid" 2>/dev/null; done
log "week-4 driver finished"
