#!/bin/bash
# Week-3 driver (GPU gap after the week-2 chain, 19 Sep 2026): (1) Habitat C0 *repeat* on the frozen subset (planner1, rosbridge
# 9091) for Habitat-side repeatability (T9), concurrently with (2) the contact-abort executor on the full subset in Gazebo
# (`c2c_subset200_r1`, BLOCK_MODE=contact = original executor, no hold, no floor following; two slots) for T5/F9 at scale.
# Resumable: rerun the driver; the Habitat run resumes via continue.txt, the Gazebo run skips valid records.
# Usage: systemd-run --user --unit=gz-week3 ... bash gazebo_track/scripts/week3_driver.sh   (see resume_week2_stack.sh svc())
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"; A="$ROOT/gazebo_track/third_party/ApexNav"
log() { echo "$(date '+%m-%d %H:%M:%S') [week3] $*"; }
RUN=c2c_subset200_r1; HREP="$A/videos/c0_subset200_rep1"
complete() { python3 - "$1" <<'PY'
import json, os, sys
sys.path.insert(0, 'gazebo_track/analysis'); from aggregate import load
sub = json.load(open('data/gazebo/subset200.json')); n = sum(1 for r in load(f'logs/gz/{sys.argv[1]}') if r['_valid']) if os.path.isdir(f'logs/gz/{sys.argv[1]}') else 0
print('yes' if n >= sub['n'] else f'no ({n}/{sub["n"]})')
PY
}
hab_done() { [ -f "$HREP/record.txt" ] && [ "$(grep -c 'task is finished' "$HREP/record.txt")" -ge 200 ]; }

# planner janitor for this run (the week-2 supervisor only follows the week-2 logs)
systemctl --user stop gz-janitor 2>/dev/null || true
for pid in $(pgrep -f "planner_janito[r].sh"); do kill "$pid" 2>/dev/null; done
nohup bash gazebo_track/scripts/planner_janitor.sh "$RUN" >> logs/gz/planner_janitor.log 2>&1 &
log "janitor armed for $RUN"

# (1) Habitat C0 repeat (background, up to 3 attempts, resumes via continue.txt)
HPID=""
if ! hab_done; then
  docker ps --format '{{.Names}}' | grep -qx planner1 || { bash gazebo_track/scripts/run_planner_container.sh planner1 1 9091; sleep 20; }
  (
    for attempt in 1 2 3; do
      hab_done && break
      echo "$(date '+%m-%d %H:%M:%S') [week3] habitat repeat attempt $attempt" >> logs/c0/habitat_subset200_rep1.log
      ROS2SHIM_PORT=9091 APEXNAV_LOCKDIR="$A/lockfiles_habitat" bash gazebo_track/scripts/run_habitat_eval.sh hm3dv2 \
        habitat.dataset.data_path=data/datasets/objectnav/hm3d/v2_subset200/val/val.json.gz video_output_path=videos/c0_subset200_rep1 \
        >> logs/c0/habitat_subset200_rep1.log 2>&1
      echo "$(date '+%m-%d %H:%M:%S') [week3] habitat exit $?" >> logs/c0/habitat_subset200_rep1.log; sleep 10
    done
  ) &
  HPID=$!; log "habitat C0 repeat started (planner1 :9091) -> logs/c0/habitat_subset200_rep1.log"
else log "habitat repeat already complete"; fi

# (2) contact-abort executor on the subset
if [ "$(complete $RUN)" != yes ]; then
  log "start $RUN (BLOCK_MODE=contact)"; BLOCK_MODE=contact bash gazebo_track/scripts/run_gz_subset_lockstep.sh "$RUN" gt > "logs/gz/${RUN}.driver.log" 2>&1; log "$RUN -> $(complete $RUN)"
else log "$RUN already complete"; fi

[ -n "$HPID" ] && { log "waiting for the habitat repeat"; wait "$HPID"; }
if hab_done; then
  ~/miniconda3/envs/apexnav/bin/python gazebo_track/analysis/parse_apexnav_record.py "$HREP/record.txt" --json logs/c0/c0_subset200_rep1.json | head -1
  log "habitat repeat complete"
else log "habitat repeat INCOMPLETE ($(grep -c 'task is finished' "$HREP/record.txt" 2>/dev/null || echo 0)/200) — rerun the driver"; fi
docker stop planner1 >/dev/null 2>&1 || true
for pid in $(pgrep -f "planner_janito[r].sh"); do kill "$pid" 2>/dev/null; done
log "week-3 driver finished"
