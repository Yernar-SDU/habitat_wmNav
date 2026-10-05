#!/bin/bash
# TurtleBot physics spike (bullet-featherstone or dartsim + gravity). Own GZ partition, so it cannot disturb running evaluation
# slots. Results: logs/gz/tb4_spike/*.json
#   bash gazebo_track/scripts/tb4_spike.sh [world.sdf]                                  # flat test world (drive, turn, wall, steps)
#   bash gazebo_track/scripts/tb4_spike.sh --hm3d 00861-GLAQ4DNUx5U 4 dartsim           # HM3D scene, robot at an episode start
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [ "${1:-}" = "--hm3d" ]; then
  CMD="python3 /repo/gazebo_track/scripts/tb4_hm3d_spike.py '$2' '$3' '$4'"
else
  CMD="python3 /repo/gazebo_track/scripts/tb4_spike.py '${1:-/repo/gazebo_track/habitatbot_description/test_worlds/tb4_flat.sdf}'"
fi
docker rm -f tb4spike >/dev/null 2>&1 || true
docker run --rm --name tb4spike --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all -e GZ_PARTITION=tb4spike -e RESPAWN="${RESPAWN:-0}" -e LIFT="${LIFT:-0}" -e TURN_TEST="${TURN_TEST:-}" --network host \
  -v "$ROOT":/repo -w /repo apexnav-jazzy:latest bash -lc "source /opt/ros/jazzy/setup.bash; $CMD"
