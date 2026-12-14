#!/bin/bash
# Robot-side stack on the laptop, detached in container go2_real: RealSense D435i (+ depth_to_m.py), proximity.py (L1 lidar) and
# go2_driver.py (sport mode), on ROS domain 0 with CycloneDDS on the Ethernet interface to the Go2 (real.launch.py).
# Usage: bash run_robot_real.sh <go2 interface, e.g. enp3s0> [launch args, e.g. stop_distance:=0.30]     logs: docker logs -f go2_real
# Overrides for the dry run (dry_run.sh): NAME (go2_real), ROS_DOMAIN (0), CDDS_URI (CycloneDDS XML); launch args
# backend:=fake camera:=fake frames:=<png dir under /repo> replace the robot and the camera.
set -euo pipefail
IFACE="${1:?usage: run_robot_real.sh <interface> [launch args]}"; shift
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
CDDS_DEFAULT="<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"$IFACE\" priority=\"default\" multicast=\"default\"/></Interfaces></General><Internal><SocketReceiveBufferSize min=\"16MB\"/></Internal></Domain></CycloneDDS>"
CDDS="${CDDS_URI:-$CDDS_DEFAULT}"; NAME="${NAME:-go2_real}"; DOMAIN="${ROS_DOMAIN:-0}"
case " $* " in *" camera:=fake "*) DEV=() ;; *) DEV=(--privileged -v /dev:/dev) ;; esac   # USB access for the RealSense
docker rm -f "$NAME" >/dev/null 2>&1 || true
docker run -d --name "$NAME" --network host --ipc host "${DEV[@]}" -e ROS_DOMAIN_ID="$DOMAIN" -e CYCLONEDDS_URI="$CDDS" \
  -v "$ROOT":/repo -v "$ROOT/gazebo_track":/ws/src/gazebo_track apexnav-real:latest \
  ros2 launch /ws/src/gazebo_track/real_go2/launch/real.launch.py "$@" >/dev/null
echo "$NAME started (domain $DOMAIN${*:+, $*}). Logs: docker logs -f $NAME"
