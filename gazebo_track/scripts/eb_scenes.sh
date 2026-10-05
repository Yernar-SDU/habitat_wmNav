#!/bin/bash
# E-B renderer comparison over several scenes: for each scene start a throw-away Gazebo container (domain 3), render N random
# navigable poses in Habitat and Gazebo, score with BLIP-2 / YOLO (+ brightness-matched Gazebo), stop the container.
# Run only when no evaluation slot is mid-episode (container starts + GPU load disturb perception).
# Usage: bash gazebo_track/scripts/eb_scenes.sh <out_root> <n_poses> <scene_id> [scene_id ...]
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; A="$ROOT/gazebo_track/third_party/ApexNav"
OUT="${1:?out root}"; N="${2:?n poses}"; shift 2
for SID in "$@"; do
  KEY="${SID#*-}"; W="$ROOT/data/gazebo/worlds/${SID}_unlit.sdf"; [ -f "$W" ] || { echo "no world for $SID"; continue; }
  read -r SX SY SZ SYAW <<< "$(python3 -c "
import json; e=json.load(open('$ROOT/data/gazebo/episodes/$KEY.json'))['episodes'][0]; p=e['start_position_ros']; print(p[0], p[1], p[2], e['start_yaw_ros'])")"
  docker rm -f gztest3 >/dev/null 2>&1
  docker run -d --name gztest3 --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all --network host --ipc host --shm-size 8g -e ROS_DOMAIN_ID=3 -e GZ_PARTITION=apexnav3 --memory 16g \
    -v "$ROOT":/repo -v "$ROOT/data":/data -v "$ROOT/gazebo_track":/ws/src/gazebo_track -v "$A/config":/ws/config:ro -w /ws apexnav-jazzy:latest \
    ros2 launch habitatbot_gz sim.launch.py world:="/data/gazebo/worlds/${SID}_unlit.sdf" x:=$SX y:=$SY z:=$SZ yaw:=$SYAW pose_source:=gt headless:=true robot_model:=habitatbot >/dev/null
  sleep 45; mkdir -p "$OUT/$SID"
  echo "===== $SID ====="
  env -i HOME="$HOME" PATH=/usr/bin:/bin DISPLAY= bash -c "source \$HOME/miniconda3/etc/profile.d/conda.sh; conda activate apexnav; cd $ROOT; export PYTHONPATH=$ROOT/gazebo_track/ros2shim/shadow:$ROOT/gazebo_track/ros2shim:$A APEXNAV_LOCKDIR=$A/lockfiles_eb; python gazebo_track/analysis/render_parity.py --scene-key $KEY --scene-id $SID --container gztest3 --out $OUT/$SID --n $N --seed 0 --match-brightness 2>&1 | grep -vE 'Warning|return torch|SemanticScene|Could not import' | tail -4"
  docker rm -f gztest3 >/dev/null 2>&1
done
echo "E-B done -> $OUT"
