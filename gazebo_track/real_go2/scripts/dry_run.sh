#!/bin/bash
# End-to-end dry run of the real-robot stack without the robot and the camera: the real ApexNav planner container, its
# perception node and the perception servers, with our bridge, episode runner and executor driving go2_driver.py's fake
# backend (integrated pose in a 6 m room) and fake_camera.py (saved frames, constant depth). Isolated from everything else:
# ROS domain 9, rosbridge :9099, CycloneDDS on loopback. On the GPU workstation the servers are local; on the laptop the
# tunnel must be up (vlm_tunnel.sh). The planner and the perception node use ApexNav's default camera (79 deg, 0.88 m),
# which matches the replayed Gazebo frames.
# Usage: bash dry_run.sh start <frames dir under the repo> | run <out dir under the repo> [max_steps] | stop
#   EXTRA="-p name:=value ..." adds runner parameters to run, e.g. EXTRA="-p conditions:=R1 -p perception_timeout:=2.0"
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../.." && pwd)"
DOMAIN=9; PORT=9099; UNIT=go2-perc-dry
CDDS='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address="127.0.0.1"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min="32MB"/></Internal></Domain></CycloneDDS>'
rel() { local p; p="$(realpath -m "$1")"; [[ "$p" == "$ROOT"/* ]] || { echo "$1 is not inside $ROOT" >&2; exit 2; }; echo "/repo/${p#"$ROOT"/}"; }

case "${1:-}" in
start)
  FR="$(rel "${2:?usage: dry_run.sh start <frames dir>}")"; LOG="$ROOT/logs/real_dry/perception.log"; mkdir -p "$(dirname "$LOG")"
  CX=320.0 CY=240.0 FX=388.1910413097385 FY=422.0475153598262 NAME=planner_dry ROS_DOMAIN=$DOMAIN BRIDGE_PORT=$PORT \
    CDDS_URI="$CDDS" bash "$HERE/run_planner_real.sh" lo
  NAME=go2_dry ROS_DOMAIN=$DOMAIN CDDS_URI="$CDDS" bash "$HERE/run_robot_real.sh" lo backend:=fake camera:=fake frames:="$FR"
  for i in $(seq 1 30); do ss -ltn | grep -q ":$PORT " && break; sleep 1; done
  ss -ltn | grep -q ":$PORT " || { echo "rosbridge :$PORT did not come up: docker logs planner_dry"; exit 1; }
  systemctl --user stop "$UNIT" 2>/dev/null || true
  systemd-run --user --unit="$UNIT" --collect --setenv=HFOV=79 --setenv=CAM_H=0.88 --setenv=BRIDGE_PORT=$PORT --setenv=TAG=dry \
    bash "$HERE/run_perception_real.sh" "$LOG"
  echo "perception node started (unit $UNIT, log $LOG)" ;;
run)
  OUT="$(rel "${2:?usage: dry_run.sh run <out dir> [max_steps]}")"; MAX="${3:-40}"; D="$ROOT/${OUT#/repo/}"; mkdir -p "$D"
  cat > "$D/episodes_dry.json" <<'EOF'
{"site": "dry_run", "note": "dry run: fake robot, replayed frames", "episodes": [
 {"index": 1, "episode_id": "d1", "category": "bed", "label": "bed", "start_mark": "none", "shortest_path_m": 3.0, "notes": "dry run"},
 {"index": 2, "episode_id": "d2", "category": "bed", "label": "bed", "start_mark": "none", "shortest_path_m": 3.0, "notes": "dry run"}]}
EOF
  NAME=go2_dry CAM_H=0.88 bash "$HERE/run_runner_real.sh" "$D/episodes_dry.json" "$D" \
    -p max_steps:=$MAX -p interactive:=false -p auto_result:=2.0,n ${EXTRA:-} ;;
stop)
  systemctl --user stop "$UNIT" 2>/dev/null || true
  docker rm -f go2_dry planner_dry >/dev/null 2>&1 || true
  echo "dry run stopped" ;;
*) echo "usage: dry_run.sh start <frames dir> | run <out dir> [max_steps] | stop"; exit 2 ;;
esac
