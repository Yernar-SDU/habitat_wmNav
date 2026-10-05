#!/bin/bash
# Bring the Gazebo-track evaluation stack back up (e.g. after a reboot) and resume the week-2 chain + the queued ablation.
# Each long-lived group runs as a transient systemd *user* unit with its own cgroup, so systemd-oomd can never take the
# interactive terminal, the model servers and the evaluation chain down together (lesson of 2026-09-11), and
# `journalctl --user -u 'gz-*'` / `systemctl --user list-units 'gz-*'` show what is alive. Idempotent: parts already up are left alone.
# Usage: bash gazebo_track/scripts/resume_week2_stack.sh [--no-driver]
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
log() { echo "$(date '+%m-%d %H:%M:%S') [resume] $*"; }
unit_active() { systemctl --user is-active --quiet "$1"; }
# svc <unit> <log file (appended)> <RemainAfterExit yes|no> <cmd...>
svc() {
  local u="$1" lg="$2" rae="$3"; shift 3
  if unit_active "$u"; then log "$u already active"; return 0; fi
  systemctl --user reset-failed "$u" 2>/dev/null; systemctl --user stop "$u" 2>/dev/null
  systemd-run --user --quiet --collect --unit="$u" --working-directory="$ROOT" -p RemainAfterExit="$rae" \
    -p StandardOutput=append:"$ROOT/$lg" -p StandardError=append:"$ROOT/$lg" "$@" && log "started $u -> $lg"
}
mkdir -p logs/gz gazebo_track/logs

# 1. host services: ApexNav perception servers (4 Flask servers on the GPU) and the geodesic (navmesh) HTTP service
svc gz-vlm-servers gazebo_track/logs/vlm_servers_launcher.log yes bash gazebo_track/scripts/start_vlm_servers.sh start
svc gz-geodesic gazebo_track/logs/geodesic_server.log no bash -c '
  unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
  source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate apexnav
  exec python gazebo_track/objectnav_evaluator/host/geodesic_server.py --port 8765'

# 2. planner containers for the two Gazebo slots (loopback CycloneDDS, ROS domains 0 and 2, rosbridge 9090 / 9092)
for spec in "planner0 0 9090" "planner2 2 9092"; do set -- $spec
  if docker ps --format '{{.Names}}' | grep -qx "$1"; then log "$1 already running"; else bash gazebo_track/scripts/run_planner_container.sh "$1" "$2" "$3"; fi
done

# 3. readiness: the servers load BLIP-2 / GroundingDINO / SAM / YOLOv7 (minutes)
log "waiting for ports 12181-12184 (VLM) and 8765 (geodesic) ..."
up=0
for i in $(seq 1 120); do up=$(ss -ltn | grep -cE ":(1218[1-4]|8765) "); [ "$up" -ge 5 ] && break; sleep 5; done
[ "$up" -ge 5 ] || { log "ERROR: only $up/5 service ports up after 10 min - driver not started"; ss -ltn | grep -E ":(1218[1-4]|8765) "; exit 1; }
log "all 5 service ports up"
for p in planner0 planner2; do docker ps --format '{{.Names}}' | grep -qx "$p" || { log "ERROR: $p not running"; exit 1; }; done
[ "${1:-}" = "--no-driver" ] && { log "services up; driver not started (--no-driver)"; exit 0; }

# 4. janitor supervisor first (it follows the driver logs), then the week-2 driver, then the queued collision ablation
svc gz-janitor logs/gz/janitor_supervisor.log no bash gazebo_track/scripts/janitor_supervisor.sh
sleep 2
svc gz-week2 logs/gz/week2_driver.log no bash gazebo_track/scripts/week2_driver.sh
svc gz-week2b logs/gz/week2b_ablation.log no bash gazebo_track/scripts/week2b_collision_ablation.sh
log "stack up. Follow: tail -f logs/gz/week2_driver.log logs/gz/c2p_subset200_r*.driver.log ; units: systemctl --user list-units 'gz-*'"
