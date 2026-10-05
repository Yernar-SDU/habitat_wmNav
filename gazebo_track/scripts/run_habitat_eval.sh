#!/bin/bash
# ApexNav's own Habitat evaluation, unmodified, with ROS 2 reached through rosbridge via ros2shim.
# Prereqs: run_planner_container.sh (rosbridge + planner) and start_vlm_servers.sh.
# Usage: bash gazebo_track/scripts/run_habitat_eval.sh [hm3dv2|hm3dv1|mp3d] [extra hydra overrides, e.g. test_epi_num=10]
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; A="$ROOT/gazebo_track/third_party/ApexNav"
# The host shell sources ROS 2 Humble (Python 3.10); strip it so it cannot shadow the py3.9 env or the ros2shim
unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
set +u; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate apexnav; set -u 2>/dev/null || true
export PYTHONPATH="$ROOT/gazebo_track/ros2shim/shadow:$ROOT/gazebo_track/ros2shim:$A:${PYTHONPATH:-}"
export ROS2SHIM_HOST="${ROS2SHIM_HOST:-localhost}" ROS2SHIM_PORT="${ROS2SHIM_PORT:-9090}"
export MAGNUM_LOG=quiet HABITAT_SIM_LOG=quiet
cd "$A" && python habitat_evaluation.py --dataset "${1:-hm3dv2}" "${@:2}"
