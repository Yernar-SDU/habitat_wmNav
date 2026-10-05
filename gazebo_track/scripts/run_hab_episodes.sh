#!/bin/bash
# Habitat side for any ROS agent (gazebo_track/habitat_iface_sim/habitat_ros_server.py): one scene, selected subset episodes.
# The agent sees exactly the topics and handshake of the Gazebo runs (one observation per action), so the same agent process
# runs in both worlds. AGENT=apexnav (default): ApexNav's ROS planner (container planner$SLOT) + its ROS perception node;
# AGENT=vlfm: gazebo_track/agents/vlfm (planner$SLOT then runs rosbridge only). Host process: gazebo_track/agents/$AGENT/launch.sh.
# Usage: SLOT=1 bash gazebo_track/scripts/run_hab_episodes.sh <scene_id> <run_name> [episode indices e.g. 7,8,23]
# Prereqs: perception servers (gz-vlm-servers); planner$SLOT container (run_planner_container.sh planner1 1 9091) for ApexNav.
set -euo pipefail
main() {
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; A="$ROOT/gazebo_track/third_party/ApexNav"
SLOT="${SLOT:-1}"; RB=$((9090+SLOT)); AGENT="${AGENT:-apexnav}"
SCENE="$1"; RUN="$2"; EPS="${3:-}"; OUT="$ROOT/logs/gz/$RUN/$SCENE"; mkdir -p "$OUT"
unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
set +u; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate apexnav; set -u
export PYTHONPATH="$ROOT/gazebo_track/ros2shim/shadow:$ROOT/gazebo_track/ros2shim:$A:${PYTHONPATH:-}" ROS2SHIM_HOST=localhost ROS2SHIM_PORT=$RB
export MAGNUM_LOG=quiet HABITAT_SIM_LOG=quiet GLOG_minloglevel=2
AL="$ROOT/gazebo_track/agents/$AGENT/launch.sh"; ALOG="$OUT/$([ "$AGENT" = apexnav ] && echo perception || echo agent).log"
bash "$AL" start "$SLOT" "hslot$SLOT" "$ALOG" || exit 1
cd "$ROOT"; rc=0
python gazebo_track/habitat_iface_sim/habitat_ros_server.py --scene "$SCENE" --out "$OUT" --agent "$AGENT" ${EPS:+--ids "$EPS"} 2>&1 | tee -a "$OUT/server.log" || rc=$?
bash "$AL" stop "hslot$SLOT"
echo "results: $OUT/ep_*.json (exit $rc)"
}
main "$@"
