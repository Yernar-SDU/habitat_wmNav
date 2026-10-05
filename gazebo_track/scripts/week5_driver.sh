#!/bin/bash
# Week-5 driver (20 Sep 2026): the render-swap condition "C2-hr" — Gazebo physics, contacts and executor (progress mode, GT pose)
# with Habitat-Sim rendering the RGB frames at the robot's pose (render_server.py per slot, RENDER_SWAP=1). Separates the
# renderer's appearance from viewpoint divergence: if the false-positive excess disappears, it is appearance; if it stays, it is
# where the agent looks (paths) or the residual collision effects. Waits for gz-week4, runs a 1-episode smoke with a brightness
# check (Habitat frames are ~1.65x brighter than Gazebo's), then c2h_subset200_r1..r2.
# Usage: systemd-run --user --unit=gz-week5 ... bash gazebo_track/scripts/week5_driver.sh
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
log() { echo "$(date '+%m-%d %H:%M:%S') [week5] $*"; }
PY=~/miniconda3/envs/apexnav/bin/python
complete() { python3 - "$1" <<'PY'
import json, os, sys
sys.path.insert(0, 'gazebo_track/analysis'); from aggregate import load
sub = json.load(open('data/gazebo/subset200.json')); n = sum(1 for r in load(f'logs/gz/{sys.argv[1]}') if r['_valid']) if os.path.isdir(f'logs/gz/{sys.argv[1]}') else 0
print('yes' if n >= sub['n'] else f'no ({n}/{sub["n"]})')
PY
}
arm_janitor() { for pid in $(pgrep -f "planner_janito[r].sh"); do kill "$pid" 2>/dev/null; done; sleep 1; nohup bash gazebo_track/scripts/planner_janitor.sh "$1" >> logs/gz/planner_janitor.log 2>&1 & log "janitor armed for $1"; }

log "waiting for gz-week4 to finish"
while systemctl --user is-active --quiet gz-week4; do sleep 120; done
log "gz-week4 inactive; starting"

if [ ! -f logs/gz/c2h_smoke/OK ]; then
  rm -rf logs/gz/c2h_smoke; arm_janitor c2h_smoke
  SCENE_LIMIT=1 EPS_LIMIT=1 RENDER_SWAP=1 bash gazebo_track/scripts/run_gz_subset_lockstep.sh c2h_smoke gt > logs/gz/c2h_smoke.driver.log 2>&1
  $PY - <<'PY' && touch logs/gz/c2h_smoke/OK
import glob, os, numpy as np
from PIL import Image
a = sorted(glob.glob("logs/gz/c2h_smoke/*/frames_*/step_001.png")); assert a, "smoke run produced no frame"
scene = a[0].split("/")[3]; key = a[0].split("/")[4]; b = f"logs/gz/c2p_subset200_r1/{scene}/{key}/step_001.png"; assert os.path.exists(b), f"no reference frame {b}"
ma = np.asarray(Image.open(a[0]).convert("RGB"), dtype=float).mean(); mb = np.asarray(Image.open(b).convert("RGB"), dtype=float).mean(); ratio = ma / mb
fails = sum(1 for f in glob.glob("logs/gz/c2h_smoke/*/sim_*.log") for l in open(f, errors="ignore") if "render swap failed" in l)
print(f"smoke frame mean {ma:.1f} vs Gazebo reference {mb:.1f}: ratio {ratio:.2f}; render-swap failures logged: {fails}")
assert 1.25 <= ratio <= 2.3, "brightness ratio outside the Habitat/Gazebo band -> render swap not active"
assert fails < 20, "too many render-swap failures"
PY
  [ -f logs/gz/c2h_smoke/OK ] || { log "SMOKE CHECK FAILED — not starting the full runs"; exit 1; }
  log "smoke check passed"
fi
for R in r1 r2; do
  RUN="c2h_subset200_$R"
  if [ "$(complete $RUN)" = yes ]; then log "$RUN complete, skipping"; continue; fi
  arm_janitor "$RUN"; log "start $RUN (RENDER_SWAP=1: Habitat renderer, Gazebo physics, progress executor, GT pose)"
  RENDER_SWAP=1 bash gazebo_track/scripts/run_gz_subset_lockstep.sh "$RUN" gt > "logs/gz/${RUN}.driver.log" 2>&1; log "$RUN -> $(complete $RUN)"
done
for pid in $(pgrep -f "planner_janito[r].sh"); do kill "$pid" 2>/dev/null; done
log "week-5 driver finished"
