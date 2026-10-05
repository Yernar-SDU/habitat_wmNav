#!/bin/bash
set -e
source /opt/ros/jazzy/setup.bash
[ -f /ws/install/setup.bash ] && source /ws/install/setup.bash
[ -f /ws/src/gazebo_track/.colcon/install/setup.bash ] && source /ws/src/gazebo_track/.colcon/install/setup.bash
# Gazebo resource paths for converted HM3D worlds (bind-mounted from the host repo)
export GZ_SIM_RESOURCE_PATH="/data/gazebo/models:/data/gazebo/worlds:${GZ_SIM_RESOURCE_PATH:-}"
exec "$@"
