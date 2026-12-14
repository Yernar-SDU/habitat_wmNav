#!/bin/bash
# ApexNav planner + rosbridge for the real Go2 (laptop). Same container and launch as the Gazebo runs
# (gazebo_track/scripts/run_planner_container.sh), but: ROS domain 0 and CycloneDDS on the Ethernet interface to the robot
# (the Go2 publishes on domain 0), and the D435i intrinsics instead of Habitat's (exploration.launch.py args cx, cy, fx, fy).
# Usage: source camera.env (from camera_params.py) && bash run_planner_real.sh <go2 interface, e.g. enp3s0> [image]
# Overrides for the dry run (dry_run.sh): NAME (planner_real), ROS_DOMAIN (0), BRIDGE_PORT (9090), CDDS_URI (CycloneDDS XML).
set -euo pipefail
IFACE="${1:?usage: run_planner_real.sh <interface> [image]}"; IMAGE="${2:-apexnav-real:latest}"
: "${CX:?source camera.env first}" "${CY:?}" "${FX:?}" "${FY:?}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"; A="$ROOT/gazebo_track/third_party/ApexNav"
CDDS_DEFAULT="<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"$IFACE\" priority=\"default\" multicast=\"default\"/></Interfaces></General><Internal><SocketReceiveBufferSize min=\"16MB\"/></Internal></Domain></CycloneDDS>"
CDDS="${CDDS_URI:-$CDDS_DEFAULT}"; NAME="${NAME:-planner_real}"; DOMAIN="${ROS_DOMAIN:-0}"; PORT="${BRIDGE_PORT:-9090}"
docker rm -f "$NAME" >/dev/null 2>&1 || true
docker run -d --name "$NAME" --network host --ipc host --shm-size 4g -e ROS_DOMAIN_ID="$DOMAIN" -e CYCLONEDDS_URI="$CDDS" \
  -v "$ROOT":/repo -v "$ROOT/gazebo_track":/ws/src/gazebo_track -v "$A/config":/ws/config:ro -w /ws "$IMAGE" bash -lc \
  "ros2 launch rosbridge_server rosbridge_websocket_launch.xml port:=$PORT & sleep 3; ros2 launch exploration_manager exploration.launch.py cx:=$CX cy:=$CY fx:=$FX fy:=$FY"
echo "$NAME started (domain $DOMAIN, rosbridge :$PORT, intrinsics cx=$CX cy=$CY fx=$FX fy=$FY). Logs: docker logs -f $NAME"
