#!/bin/bash
# ApexNav perception servers on the host GPU (conda env apexnav). Logs in gazebo_track/logs/vlm_*.log.
# Usage: bash gazebo_track/scripts/start_vlm_servers.sh [start|stop|status]
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; A="$ROOT/gazebo_track/third_party/ApexNav"; L="$ROOT/gazebo_track/logs"
# The host shell sources ROS 2 Humble (Python 3.10); strip it so it cannot shadow the py3.9 env or the ros2shim
unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
set +u; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate apexnav; set -u 2>/dev/null || true
# torch>=2.6 defaults torch.load(weights_only=True); the yolov7 checkpoint is a pickled full model
export TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1
cd "$A"
case "${1:-start}" in
  start)
    for spec in "vlm.detector.grounding_dino 12181" "vlm.itm.blip2itm 12182" "vlm.segmentor.sam 12183" "vlm.detector.yolov7 12184"; do
      set -- $spec; mod=$1; port=$2
      if ss -ltn | grep -q ":$port "; then echo "port $port busy (already running?)"; continue; fi
      nohup python -m $mod --port $port > "$L/vlm_${mod##*.}.log" 2>&1 &
      echo "started $mod on :$port (pid $!)"
    done ;;
  stop) pkill -f "^python -m vlm\." && echo "stopped" || echo "nothing running" ;;
  status) for p in 12181 12182 12183 12184; do ss -ltn | grep -q ":$p " && echo ":$p up" || echo ":$p down"; done ;;
esac
