#!/bin/bash
# ApexNav's ROS perception node (real_world_test_habitat.py, unmodified) for the real Go2, through ros2shim -> rosbridge :9090
# of planner_real, as in gazebo_track/agents/apexnav/launch.sh; camera height and HFoV of the mounted D435i as Hydra overrides.
# The VLM servers are reached on localhost:12181-12184 through scripts/vlm_tunnel.sh.
# Usage: source camera.env && bash run_perception_real.sh <log file>      (ApexNav's conda env available as "apexnav")
# Overrides for the dry run (dry_run.sh): BRIDGE_PORT (9090, rosbridge of the planner container), TAG (real: hydra and lock dirs).
set -euo pipefail
LOG="${1:?usage: run_perception_real.sh <log>}"; : "${HFOV:?source camera.env first}" "${CAM_H:?camera height missing in camera.env}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"; A="$ROOT/gazebo_track/third_party/ApexNav"
unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
set +u; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate apexnav; set -u
# GroundingDINO is an editable install on the workstation; a laptop env packed by pack_for_laptop.sh needs its source on the path
export PYTHONPATH="$ROOT/gazebo_track/ros2shim/shadow:$ROOT/gazebo_track/ros2shim:$A:$ROOT/gazebo_track/third_party/GroundingDINO" ROS2SHIM_HOST=localhost ROS2SHIM_PORT="${BRIDGE_PORT:-9090}"
TAG="${TAG:-real}"; export APEXNAV_LOCKDIR="$A/lockfiles_$TAG"
mkdir -p "$(dirname "$LOG")"
cd "$A" && exec python real_world_test_example/real_world_test_habitat.py llm.llm_answer_path=llm/answers/llm_answer_hm3d.txt \
  hydra.run.dir="/tmp/hydra_$TAG" habitat_sensor.camera_height="$CAM_H" habitat_sensor.hfov="$HFOV" \
  "habitat.simulator.agents.main_agent.sim_sensors.depth_sensor.position=[0.0,$CAM_H,0.0]" \
  habitat.simulator.agents.main_agent.sim_sensors.depth_sensor.hfov="$HFOV" >> "$LOG" 2>&1
