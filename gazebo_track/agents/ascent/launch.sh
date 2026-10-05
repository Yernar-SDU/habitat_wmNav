#!/bin/bash
# ASCENT agent process (ascent_node.py) via ros2shim -> rosbridge :9090+SLOT. The planner$SLOT container only runs rosbridge
# (run_planner_container.sh with AGENT=ascent). Needs ASCENT's model servers (servers.sh) and the shared perception servers.
# Usage: launch.sh start <slot> <tag> <log>  |  launch.sh stop <tag>       (per-episode decision logs: <log dir>/ascent/*.jsonl)
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"; PY="${ASCENT_PYTHON:-$HOME/venvs/ascent/bin/python}"
case "${1:-}" in
start)
  SLOT="$2"; TAG="$3"; LOG="$4"; mkdir -p "$(dirname "$LOG")"; touch "$LOG"; N0=$(wc -l < "$LOG")
  bash "$ROOT/gazebo_track/agents/ascent/servers.sh" status | grep -q DOWN && { bash "$ROOT/gazebo_track/agents/ascent/servers.sh" start || exit 1; }
  unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
  export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
  export PYTHONPATH="$ROOT/gazebo_track/ros2shim/shadow:$ROOT/gazebo_track/ros2shim" ROS2SHIM_HOST=localhost ROS2SHIM_PORT=$((9090+SLOT))
  export TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1   # torch 2.6: ASCENT/VLFM checkpoints are pickled (habitat config, RedNet)
  export QWEN2_5_PORT=13181 RAM_PORT=13185 DFINE_PORT=13186 GROUNDING_DINO_PORT=12181 BLIP2ITM_PORT=12182 SAM_PORT=12183
  pkill -f "[a]scent_node.py --tag $TAG " 2>/dev/null || true
  nohup "$PY" "$ROOT/gazebo_track/agents/ascent/ascent_node.py" --tag "$TAG" --log-dir "$(cd "$(dirname "$LOG")" && pwd)/ascent" >> "$LOG" 2>&1 &
  for i in $(seq 1 90); do
    tail -n +$((N0+1)) "$LOG" | grep -q "ascent_agent ready" && { echo "ascent agent up ($TAG, rosbridge :$((9090+SLOT)))"; exit 0; }
    tail -n +$((N0+1)) "$LOG" | grep -q "Traceback" && break
    sleep 2
  done
  echo "ascent agent failed to start:"; tail -30 "$LOG"; exit 1 ;;
stop)
  pkill -f "[a]scent_node.py --tag $2 " 2>/dev/null || true ;;
*) echo "usage: $0 start <slot> <tag> <log> | stop <tag>"; exit 2 ;;
esac
