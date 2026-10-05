#!/bin/bash
# ApexNav's exploration_node leaks ~0.2 GB per episode (maps/clouds are not freed on EPISODE_FINISH). Watch the lockstep log of a
# run and, whenever a new scene pair starts (both slots are then in their 30 s Gazebo sensor warm-up and no evaluator needs the
# planner yet), restart planner0 and planner2 in parallel (~12 s) with the loopback DDS config.
# Usage: nohup bash gazebo_track/scripts/planner_janitor.sh <run_name> > logs/gz/planner_janitor.log 2>&1 &
# Env: SLOT_A / SLOT_B (0 / 2) as for run_gz_subset_lockstep.sh; AGENT (other agents: rosbridge-only containers, restarted the same way)
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
RUN="${1:?run name}"; LOG="logs/gz/$RUN/lockstep.log"
export CDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address="127.0.0.1"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min="32MB"/></Internal></Domain></CycloneDDS>'
until [ -f "$LOG" ]; do sleep 10; done
SA="${SLOT_A:-0}"; SB="${SLOT_B:-2}"
tail -n 0 -F "$LOG" | grep --line-buffered "slot$SA -> " | while read -r line; do
  m0=$(docker stats --no-stream --format '{{.MemUsage}}' planner$SA 2>/dev/null | cut -d/ -f1); m2=$(docker stats --no-stream --format '{{.MemUsage}}' planner$SB 2>/dev/null | cut -d/ -f1)
  echo "$(date +%T) pair start detected (planner$SA $m0, planner$SB $m2) -> restarting planners"
  bash gazebo_track/scripts/run_planner_container.sh planner$SA $SA $((9090+SA)) >/dev/null 2>&1 &
  bash gazebo_track/scripts/run_planner_container.sh planner$SB $SB $((9090+SB)) >/dev/null 2>&1 &
  wait; echo "$(date +%T) planners restarted"
done
