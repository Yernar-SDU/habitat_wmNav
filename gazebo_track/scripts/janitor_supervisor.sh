#!/bin/bash
# Follow the week-2 / ablation driver logs and keep exactly one planner_janitor running for the currently active run.
# Usage: nohup bash gazebo_track/scripts/janitor_supervisor.sh > logs/gz/janitor_supervisor.log 2>&1 &
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
touch logs/gz/week2_driver.log logs/gz/week2b_ablation.log
tail -n 0 -F logs/gz/week2_driver.log logs/gz/week2b_ablation.log 2>/dev/null | grep --line-buffered -oE "start (c2p|c3p)_[A-Za-z0-9_]+" | while read -r _ RUN; do
  echo "$(date +%T) active run -> $RUN"
  for pid in $(pgrep -f "planner_janitor.sh"); do kill "$pid" 2>/dev/null; done; sleep 1
  nohup bash gazebo_track/scripts/planner_janitor.sh "$RUN" >> "logs/gz/planner_janitor.log" 2>&1 &
done
