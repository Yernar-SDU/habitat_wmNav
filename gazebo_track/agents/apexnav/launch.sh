#!/bin/bash
# ApexNav's host-side process: its ROS perception node (real_world_test_habitat.py, unmodified) via ros2shim -> rosbridge
# :9090+SLOT. The planner runs in the planner$SLOT container (run_planner_container.sh with AGENT=apexnav, the default).
# Usage: launch.sh start <slot> <tag> <log>  |  launch.sh stop <tag>
#   tag = unique per concurrent instance (Gazebo runners: slot$SLOT, Habitat server: hslot$SLOT); it names the hydra run dir and
#   the per-instance VLM-client lock dir (vlm/server_wrapper.py, APEXNAV_LOCKDIR).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"; A="$ROOT/gazebo_track/third_party/ApexNav"
case "${1:-}" in
start)
  SLOT="$2"; TAG="$3"; LOG="$4"; mkdir -p "$(dirname "$LOG")"; touch "$LOG"; N0=$(wc -l < "$LOG")
  unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
  export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
  set +u; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate apexnav; set -u
  export PYTHONPATH="$ROOT/gazebo_track/ros2shim/shadow:$ROOT/gazebo_track/ros2shim:$A" ROS2SHIM_HOST=localhost ROS2SHIM_PORT=$((9090+SLOT))
  export APEXNAV_LOCKDIR="$A/lockfiles_$TAG"
  pkill -f "[r]eal_world_test_habitat.py.*hydra_$TAG\$" 2>/dev/null || true
  ( cd "$A" && nohup python real_world_test_example/real_world_test_habitat.py llm.llm_answer_path=llm/answers/llm_answer_hm3d.txt hydra.run.dir=/tmp/hydra_$TAG \
      >> "$LOG" 2>&1 & )
  sleep 8
  if tail -n +$((N0+1)) "$LOG" | grep -qi "error\|traceback"; then echo "apexnav perception node failed:"; tail -20 "$LOG"; exit 1; fi
  echo "apexnav perception node up ($TAG, rosbridge :$((9090+SLOT)))" ;;
stop)
  pkill -f "[r]eal_world_test_habitat.py.*hydra_$2\$" 2>/dev/null || true ;;
*) echo "usage: $0 start <slot> <tag> <log> | stop <tag>"; exit 2 ;;
esac
