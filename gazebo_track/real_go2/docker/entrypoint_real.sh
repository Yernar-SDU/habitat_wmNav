#!/bin/bash
set -e
source /opt/ros/jazzy/setup.bash
[ -f /ws/install/setup.bash ] && source /ws/install/setup.bash
[ -f /ws/src/gazebo_track/.colcon/install/setup.bash ] && source /ws/src/gazebo_track/.colcon/install/setup.bash
[ -f /opt/unitree_ws/install/setup.bash ] && source /opt/unitree_ws/install/setup.bash
exec "$@"
