#!/bin/bash
# Run a queue of Gazebo subset runs on one slot pair, one after the other. Queue file: one run per line,
#   <run_name> VAR=value ...        e.g.   c4s_subset200_r1 AGENT=apexnav ROBOT_MODEL=turtlebot4_mast
# (blank lines and # comments ignored). Defaults: one observation per action (PUBLISH_MODE=per_step), SYNC, progress
# blocking, 500 steps; VAR=value on the queue line overrides them (e.g. BLOCK_MODE=contact). Finished episodes are skipped,
# so restarting the queue resumes it.
# Usage (systemd user unit; never nohup from a terminal — oomd killed such runs on 2026-09-11):
#   systemd-run --user --unit gz-queue-a --collect --working-directory=$PWD env SLOT_A=0 SLOT_B=2 \
#     bash gazebo_track/scripts/gz_queue.sh gazebo_track/scripts/queues/main.txt
# Prereqs: perception servers (unit gz-vlm-servers), geodesic service :8765 (unit gz-geodesic); for ROBOT_MODEL=turtlebot4_mast the
# wheeled worlds (hm3d2gz/make_wheeled_worlds.py).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
Q="${1:?queue file}"; SA="${SLOT_A:-0}"; SB="${SLOT_B:-2}"
export CDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address="127.0.0.1"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min="32MB"/></Internal></Domain></CycloneDDS>'
DLOG="$ROOT/logs/gz/gz_queue_slots${SA}${SB}.log"; log() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a "$DLOG"; }

run() {   # run <run_name> <VAR=value ...>
  local RUN="$1"; shift
  local AG; AG=$(printf '%s\n' "$@" | sed -n 's/^AGENT=//p' | tail -1); AG="${AG:-apexnav}"
  log "start $RUN (slots $SA/$SB, $*)"
  AGENT=$AG bash gazebo_track/scripts/run_planner_container.sh planner$SA $SA $((9090+SA)) >/dev/null
  AGENT=$AG bash gazebo_track/scripts/run_planner_container.sh planner$SB $SB $((9090+SB)) >/dev/null
  sleep 20
  SLOT_A=$SA SLOT_B=$SB AGENT=$AG setsid bash gazebo_track/scripts/planner_janitor.sh "$RUN" > "$ROOT/logs/gz/$RUN.janitor.log" 2>&1 & local JP=$!
  env AGENT=$AG SLOT_A=$SA SLOT_B=$SB MAX_STEPS=500 SYNC=true BLOCK_MODE=progress PUBLISH_MODE=per_step "$@" \
    bash gazebo_track/scripts/run_gz_subset_lockstep.sh "$RUN" gt > "$ROOT/logs/gz/$RUN.driver.log" 2>&1
  log "done $RUN (exit $?)"
  kill -- -"$JP" 2>/dev/null || kill "$JP" 2>/dev/null || true
}

while read -r line; do
  line="${line%%#*}"; [ -z "${line// }" ] && continue
  # shellcheck disable=SC2086
  run $line
done < <(cat "$Q")
log "queue $Q finished"
