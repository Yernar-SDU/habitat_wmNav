#!/bin/bash
# Physics-evidence clips with the chase-camera robot (habitatbot_chase: identical physics + third-person camera + visible
# collision volume). Per clip: one episode, chase frames at 5 Hz (logs/gz/physics_clips/<name>/chase/), robot pose at 10 Hz
# (pose.csv), the evaluator's own records (logs/gz/clip_<name>/). Launch as a transient user unit:
#   systemd-run --user --collect --unit=gz-physics-clips -p WorkingDirectory=$PWD -p StandardOutput=append:$PWD/logs/gz/physics_clips/driver.log -p StandardError=inherit /usr/bin/bash $PWD/gazebo_track/scripts/physics_clips_driver.sh
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"; mkdir -p logs/gz/physics_clips
export CDDS_URI="${CDDS_URI:-<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"lo\"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address=\"127.0.0.1\"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>64</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min=\"32MB\"/></Internal></Domain></CycloneDDS>}"
start_recorders() {   # wait for the sim container and the chase topic, then bridge + save frames + log the pose (all die with the container)
  local name=$1
  for i in $(seq 1 90); do
    docker ps --format '{{.Names}}' | grep -qx gzsim0 && docker exec gzsim0 /entrypoint.sh bash -c "gz topic -l 2>/dev/null | grep -q '^/habitatbot/chase/image$'" && break
    sleep 2
  done
  docker exec -d gzsim0 /entrypoint.sh ros2 run ros_gz_bridge parameter_bridge "/habitatbot/chase/image@sensor_msgs/msg/Image[gz.msgs.Image"
  sleep 3
  docker exec -d gzsim0 /entrypoint.sh python3 /repo/gazebo_track/scripts/save_image_topic.py /habitatbot/chase/image "/repo/logs/gz/physics_clips/$name/chase" 5
  docker exec -d gzsim0 /entrypoint.sh python3 /repo/gazebo_track/scripts/log_pose_topic.py "/repo/logs/gz/physics_clips/$name/pose.csv" habitatbot 10
  echo "$(date +%T) recorders started for $name"
}
run_clip() {   # name scene key episode block_mode attitude_hold max_steps
  local name=$1 scene=$2 key=$3 ep=$4 block=$5 att=$6 maxs=$7
  echo "=== $(date +%T) clip $name: $scene ep $ep block_mode=$block attitude_hold=$att ==="
  docker run --rm -v "$ROOT/logs/gz/physics_clips":/x apexnav-jazzy:latest rm -rf "/x/$name"; mkdir -p "logs/gz/physics_clips/$name"
  rm -rf "logs/gz/clip_$name" 2>/dev/null || docker run --rm -v "$ROOT/logs/gz":/x apexnav-jazzy:latest rm -rf "/x/clip_$name"
  start_recorders "$name" &
  SLOT=0 ROBOT_MODEL=habitatbot_chase BLOCK_MODE=$block ATTITUDE_HOLD=$att PUBLISH_MODE=continuous MAX_STEPS=$maxs FRAME_EVERY=2 \
    bash gazebo_track/scripts/run_gz_episodes.sh "$scene" "$key" "clip_$name" gt "$ep"
  echo "=== $(date +%T) clip $name done (rc $?), chase frames: $(ls logs/gz/physics_clips/$name/chase 2>/dev/null | grep -c png) ==="
  wait
  docker rm -f gzsim0 >/dev/null 2>&1 || true
}



# pass 2 (28 Sep 16:05): pass 1 was invalid (the chase variant's translucent body was visible to the robot camera -> early
# stops with 0 contacts); model fixed, all clips re-run. Same-episode pairs where the contact-abort executor wedged worst in the
# 200-episode run and the final executor solved the episode.
run_clip final       00800-TEEsavR23oF TEEsavR23oF 21 progress true  400   # C2 r1: success, 24 contacts / 17 blocked, raised bathroom floor
run_clip wedge2      00813-svBbv1Pavdk svBbv1Pavdk 11 contact  true  200   # contact-abort r1: 183 blocked / 183 contacts, first contact step 43
run_clip wedge2pair  00813-svBbv1Pavdk svBbv1Pavdk 11 progress true  300   # same episode, final executor: r1 success, 6 contacts
run_clip wedge3      00853-5cdEh9F2hJL 5cdEh9F2hJL 7  contact  true  220   # contact-abort r1: 232 blocked, first contact step 89
run_clip rideup      00873-bxsVRursffK bxsVRursffK 7  progress false 300   # progress blocking without the attitude/height hold
echo "=== $(date +%T) physics clips driver (pass 2) finished ==="
