#!/bin/bash
# Chase-camera clips of the TurtleBot 4 with camera mast (condition C4-ps settings: wheels, gravity, dartsim worlds, one observation
# per action) for the presentation / supplementary videos. Same recorders as physics_clips_driver*.sh, on its own slot so it can run
# next to the measurement queues. Clips: logs/gz/physics_clips/<name>/ (chase frames 5 Hz, pose 10 Hz) + logs/gz/clip_<name>/.
#   SLOT=8 bash gazebo_track/scripts/tb4_clips_driver.sh        then: python docs/paper/make_chase_video.py <name>
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"; mkdir -p logs/gz/physics_clips
SLOT="${SLOT:-8}"; GZ="gzsim$SLOT"
export CDDS_URI="${CDDS_URI:-<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"lo\"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address=\"127.0.0.1\"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min=\"32MB\"/></Internal></Domain></CycloneDDS>}"
start_recorders() {
  local name=$1
  for i in $(seq 1 120); do
    docker ps --format '{{.Names}}' | grep -qx "$GZ" && docker exec "$GZ" /entrypoint.sh bash -c "gz topic -l 2>/dev/null | grep -q '^/habitatbot/chase/image$'" && break
    sleep 2
  done
  docker exec -d "$GZ" /entrypoint.sh ros2 run ros_gz_bridge parameter_bridge "/habitatbot/chase/image@sensor_msgs/msg/Image[gz.msgs.Image"
  sleep 3
  docker exec -d "$GZ" /entrypoint.sh python3 /repo/gazebo_track/scripts/save_image_topic.py /habitatbot/chase/image "/repo/logs/gz/physics_clips/$name/chase" "${CHASE_HZ:-30}" jpg
  # the robot's raw camera at its own 10 Hz (the agent still receives one image per action: the video marks those moments)
  docker exec -d "$GZ" /entrypoint.sh python3 /repo/gazebo_track/scripts/save_image_topic.py /habitatbot/camera/image "/repo/logs/gz/physics_clips/$name/robotcam" 10 jpg
  # the images the agent actually receives (one per action, Habitat protocol): exact timestamps for the video's step counter
  docker exec -d "$GZ" /entrypoint.sh python3 /repo/gazebo_track/scripts/save_image_topic.py /habitat/camera_rgb "/repo/logs/gz/physics_clips/$name/agentobs" 0 jpg
  docker exec -d "$GZ" /entrypoint.sh python3 /repo/gazebo_track/scripts/log_pose_topic.py "/repo/logs/gz/physics_clips/$name/pose.csv" habitatbot 10
  echo "$(date +%T) recorders started for $name"
}
run_clip() {   # name scene key episode max_steps
  local name=$1 scene=$2 key=$3 ep=$4 maxs=$5
  echo "=== $(date +%T) clip $name: $scene ep $ep (TurtleBot, per-step) ==="
  docker run --rm -v "$ROOT/logs/gz/physics_clips":/x apexnav-jazzy:latest rm -rf "/x/$name"; mkdir -p "logs/gz/physics_clips/$name"
  docker run --rm -v "$ROOT/logs/gz":/x apexnav-jazzy:latest rm -rf "/x/clip_$name"
  start_recorders "$name" &
  SLOT=$SLOT ROBOT_MODEL=turtlebot4_mast_chase BLOCK_MODE=progress PUBLISH_MODE=per_step SYNC=true MAX_STEPS=$maxs FRAME_EVERY=2 \
    bash gazebo_track/scripts/run_gz_episodes.sh "$scene" "$key" "clip_$name" gt "$ep"
  echo "=== $(date +%T) clip $name done (rc $?), chase frames: $(ls logs/gz/physics_clips/$name/chase 2>/dev/null | grep -c "png\|jpg") ==="
  wait
  docker rm -f "$GZ" >/dev/null 2>&1 || true
}
bash gazebo_track/scripts/run_planner_container.sh planner$SLOT $SLOT $((9090+SLOT)) >/dev/null; sleep 20
run_clip tb4_bed     00802-wcojb4TFT35 wcojb4TFT35 6  200   # short success: turns, drives through a doorway, stops at the bed
run_clip tb4_toilet  00802-wcojb4TFT35 wcojb4TFT35 8  250   # passes the top of the staircase where the old cliff guard let it tip
run_clip tb4_chair   00861-GLAQ4DNUx5U GLAQ4DNUx5U 24 300   # longer exploration in the second scene
docker rm -f planner$SLOT >/dev/null 2>&1 || true
echo "=== $(date +%T) TurtleBot clips finished ==="
