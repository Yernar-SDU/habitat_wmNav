#!/bin/bash
# Start an interactive ApexNav/Gazebo container. Usage: docker/run.sh [name] [ros_domain_id] [-- cmd...]
# GPU + EGL rendering, host networking (DDS + rosbridge on :9090), repo bind-mounted at /repo, data at /data.
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
NAME="${1:-apexnav0}"; DOMAIN="${2:-0}"; shift 2 2>/dev/null || true
[ "${1:-}" = "--" ] && shift
XAUTH_ARGS=(); [ -n "${DISPLAY:-}" ] && XAUTH_ARGS=(-e DISPLAY="$DISPLAY" -v /tmp/.X11-unix:/tmp/.X11-unix:ro)
exec docker run --rm -it --name "$NAME" --user "$(id -u):$(id -g)" -e HOME=/tmp -e USER=ailab \
  --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all \
  --network host --ipc host --shm-size 8g \
  --memory 28g --memory-swap 28g \
  -e ROS_DOMAIN_ID="$DOMAIN" -e GZ_PARTITION="apexnav$DOMAIN" \
  "${XAUTH_ARGS[@]}" \
  -v "$ROOT":/repo -v "$ROOT/data":/data -v "$ROOT/gazebo_track":/ws/src/gazebo_track \
  -v "$ROOT/gazebo_track/third_party/ApexNav/config":/ws/config:ro \
  -w /ws apexnav-jazzy:latest "${@:-bash}"
