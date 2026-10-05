#!/bin/bash
# VLFM agent process (vlfm_node.py) via ros2shim -> rosbridge :9090+SLOT. The planner$SLOT container only runs rosbridge
# (run_planner_container.sh with AGENT=vlfm). Env: ~/venvs/vlfm (venv over conda env apexnav, see agents/README.md).
# Usage: launch.sh start <slot> <tag> <log>  |  launch.sh stop <tag>       (per-episode decision logs: <log dir>/vlfm/*.jsonl)
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"; V="$ROOT/gazebo_track/third_party/vlfm"
PY="${VLFM_PYTHON:-$HOME/venvs/vlfm/bin/python}"
case "${1:-}" in
start)
  SLOT="$2"; TAG="$3"; LOG="$4"; mkdir -p "$(dirname "$LOG")"; touch "$LOG"; N0=$(wc -l < "$LOG")
  unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
  export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
  export PYTHONPATH="$ROOT/gazebo_track/ros2shim/shadow:$ROOT/gazebo_track/ros2shim:$V" ROS2SHIM_HOST=localhost ROS2SHIM_PORT=$((9090+SLOT))
  pkill -f "[v]lfm_node.py --tag $TAG " 2>/dev/null || true
  ( cd "$V" && nohup "$PY" "$ROOT/gazebo_track/agents/vlfm/vlfm_node.py" --tag "$TAG" --log-dir "$(dirname "$LOG")/vlfm" >> "$LOG" 2>&1 & )
  for i in $(seq 1 60); do
    tail -n +$((N0+1)) "$LOG" | grep -q "VLFM agent ready" && { echo "vlfm agent up ($TAG, rosbridge :$((9090+SLOT)))"; exit 0; }
    tail -n +$((N0+1)) "$LOG" | grep -q "Traceback" && break
    sleep 2
  done
  echo "vlfm agent failed to start:"; tail -20 "$LOG"; exit 1 ;;
stop)
  pkill -f "[v]lfm_node.py --tag $2 " 2>/dev/null || true ;;
*) echo "usage: $0 start <slot> <tag> <log> | stop <tag>"; exit 2 ;;
esac
