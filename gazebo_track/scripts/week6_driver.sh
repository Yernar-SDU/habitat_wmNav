#!/bin/bash
# Week-6 driver (21 Sep 2026): perception-cadence condition "C2-ps" — identical to C2 (Gazebo renderer, progress executor, GT pose)
# except that the bridge releases exactly ONE observation per evaluator handshake (PUBLISH_MODE=per_step), i.e. Habitat's cadence,
# instead of 4 Hz during motion (~5 processed frames per step). Smoke: one episode; its record must show rgb_frames/steps in
# [0.7, 1.6] (the evaluator counts frames received on /habitat/camera_rgb) — then c2s_subset200_r1 (and r2).
# Usage: systemd-run --user --unit=gz-week6 ... bash gazebo_track/scripts/week6_driver.sh
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
log() { echo "$(date '+%m-%d %H:%M:%S') [week6] $*"; }
complete() { python3 - "$1" <<'PY'
import json, os, sys
sys.path.insert(0, 'gazebo_track/analysis'); from aggregate import load
sub = json.load(open('data/gazebo/subset200.json')); n = sum(1 for r in load(f'logs/gz/{sys.argv[1]}') if r['_valid']) if os.path.isdir(f'logs/gz/{sys.argv[1]}') else 0
print('yes' if n >= sub['n'] else f'no ({n}/{sub["n"]})')
PY
}
arm_janitor() { for pid in $(pgrep -f "planner_janito[r].sh"); do kill "$pid" 2>/dev/null; done; sleep 1; nohup bash gazebo_track/scripts/planner_janitor.sh "$1" >> logs/gz/planner_janitor.log 2>&1 & log "janitor armed for $1"; }
while systemctl --user is-active --quiet gz-week5 || systemctl --user is-active --quiet gz-week4; do sleep 120; done
for p in planner0 planner2; do docker ps --format '{{.Names}}' | grep -qx $p || bash gazebo_track/scripts/run_planner_container.sh $p ${p#planner} $((9090+${p#planner})); done; sleep 5

if [ ! -f logs/gz/c2s_smoke/OK ]; then
  rm -rf logs/gz/c2s_smoke 2>/dev/null; [ -d logs/gz/c2s_smoke ] && mv logs/gz/c2s_smoke "logs/gz/_old_c2s_smoke_$(date +%H%M%S)"; arm_janitor c2s_smoke
  SCENE_LIMIT=1 EPS_LIMIT=1 PUBLISH_MODE=per_step bash gazebo_track/scripts/run_gz_subset_lockstep.sh c2s_smoke gt > logs/gz/c2s_smoke.driver.log 2>&1
  python3 - <<'PY' && touch logs/gz/c2s_smoke/OK
import glob, json
recs = [json.load(open(f)) for f in glob.glob("logs/gz/c2s_smoke/*/ep_*.json")]; assert recs, "smoke run produced no record"
r = recs[0]; ratio = r["rgb_frames"] / max(1, r["steps"]); print(f"smoke: steps {r['steps']}, rgb frames received {r['rgb_frames']} -> {ratio:.2f} per step; success {r['success']}, perc_timeouts {r.get('perc_timeouts')}")
assert 0.7 <= ratio <= 1.6, "frames per step outside [0.7, 1.6] -> per_step mode not active"
assert r.get("perc_timeouts", 0) <= 3, "too many perception timeouts: the single observation is not reaching the perception node"
PY
  [ -f logs/gz/c2s_smoke/OK ] || { log "SMOKE CHECK FAILED — not starting the full runs"; exit 1; }
  log "smoke check passed"
fi
for R in r1 r2; do
  RUN="c2s_subset200_$R"
  if [ "$(complete $RUN)" = yes ]; then log "$RUN complete, skipping"; continue; fi
  arm_janitor "$RUN"; log "start $RUN (PUBLISH_MODE=per_step: one observation per action, Gazebo renderer, progress executor, GT pose)"
  PUBLISH_MODE=per_step bash gazebo_track/scripts/run_gz_subset_lockstep.sh "$RUN" gt > "logs/gz/${RUN}.driver.log" 2>&1; log "$RUN -> $(complete $RUN)"
done
for pid in $(pgrep -f "planner_janito[r].sh"); do kill "$pid" 2>/dev/null; done
log "week-6 driver finished"
