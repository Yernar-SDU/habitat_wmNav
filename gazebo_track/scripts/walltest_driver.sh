#!/bin/bash
# Wall-test clips (Fig. 2(b) of the paper, re-enacted with the chase camera): the body ~0.9 m from a wall in scene 00861,
# 20 MOVE_FORWARD pushes, once without hold/return (rides up) and once with the final contract. Recordings in
# logs/gz/physics_clips/walltest_{nohold,hold}/. Run as a transient user unit after any episode run is finished (uses gzsim0).
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"; A="$ROOT/gazebo_track/third_party/ApexNav"
export CDDS_URI="${CDDS_URI:-<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"lo\"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address=\"127.0.0.1\"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>64</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min=\"32MB\"/></Internal></Domain></CycloneDDS>}"
SCENE=00861-GLAQ4DNUx5U; WORLD=/data/gazebo/worlds/${SCENE}_unlit.sdf; X=0.21; Y=1.11; Z=-1.59; YAW=1.5708   # wall 0.9 m ahead (+y)
start_sim() {
  docker rm -f gzsim0 >/dev/null 2>&1 || true
  docker run -d --name gzsim0 --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all --network host --ipc host --shm-size 8g \
    -e ROS_DOMAIN_ID=0 -e GZ_PARTITION=apexnav0 -e CYCLONEDDS_URI="$CDDS_URI" --memory 28g --memory-swap 28g \
    -v "$ROOT":/repo -v "$ROOT/data":/data -v "$ROOT/gazebo_track":/ws/src/gazebo_track -v "$A/config":/ws/config:ro -w /ws \
    apexnav-jazzy:latest ros2 launch habitatbot_gz sim.launch.py world:="$WORLD" x:=$X y:=$Y z:=$Z yaw:=$YAW pose_source:=gt headless:=true robot_model:=habitatbot_chase >/dev/null
  echo "$(date +%T) gzsim0 started for the wall test; waiting 30 s"; sleep 30
}
record() {   # name: bridge the chase camera, save frames at 5 Hz, log the pose at 10 Hz
  local name=$1; docker run --rm -v "$ROOT/logs/gz/physics_clips":/x apexnav-jazzy:latest rm -rf "/x/$name"; mkdir -p "logs/gz/physics_clips/$name"
  for i in $(seq 1 30); do docker exec gzsim0 /entrypoint.sh bash -c "gz topic -l 2>/dev/null | grep -q '^/habitatbot/chase/image$'" && break; sleep 2; done
  docker exec -d gzsim0 /entrypoint.sh ros2 run ros_gz_bridge parameter_bridge "/habitatbot/chase/image@sensor_msgs/msg/Image[gz.msgs.Image"; sleep 3
  docker exec -d gzsim0 /entrypoint.sh python3 /repo/gazebo_track/scripts/save_image_topic.py /habitatbot/chase/image "/repo/logs/gz/physics_clips/$name/chase" 5
  docker exec -d gzsim0 /entrypoint.sh python3 /repo/gazebo_track/scripts/log_pose_topic.py "/repo/logs/gz/physics_clips/$name/pose.csv" habitatbot 10
  sleep 4; echo "$(date +%T) recording $name"
}
for MODE in nohold hold; do
  echo "=== $(date +%T) wall test $MODE ==="
  start_sim; record "walltest_$MODE"
  docker exec gzsim0 /entrypoint.sh bash -c "cd /ws/src/gazebo_track/objectnav_evaluator && PYTHONPATH=.:/repo/gazebo_track/scripts:\$PYTHONPATH python3 /repo/gazebo_track/scripts/rideup_test.py $MODE /repo/logs/gz/physics_clips/walltest_$MODE 20" 2>&1 | tail -25
  sleep 3; echo "=== $(date +%T) wall test $MODE done, frames: $(ls logs/gz/physics_clips/walltest_$MODE/chase 2>/dev/null | grep -c png) ==="
  docker rm -f gzsim0 >/dev/null 2>&1 || true
done
echo "=== $(date +%T) wall test driver finished ==="
