#!/bin/bash
# One-off (PUBLISH_MODE=continuous = condition C2): run two scene-00861 episodes with a static top-down camera in the world (worlds *_unlit_birdseye{14,8}.sdf).
# The camera's gz topic /birdseye/image is bridged into ROS inside the sim container and saved as PNG frames by
# save_image_topic.py (gz-sensors' own <save> element wrote nothing in Harmonic). Frames: logs/gz/birdseye/frames{ep}/.
# Launch as a transient user unit (never nohup from the Claude terminal):
#   systemd-run --user --collect --unit=gz-birdseye -p WorkingDirectory=$PWD -p StandardOutput=append:$PWD/logs/gz/birdseye/driver.log -p StandardError=inherit /usr/bin/bash $PWD/gazebo_track/scripts/birdseye_driver.sh
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
# the sim container must use the same CycloneDDS config as the planner container (loopback only, no multicast): same line as run_gz_subset_lockstep.sh
export CDDS_URI="${CDDS_URI:-<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"lo\"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address=\"127.0.0.1\"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min=\"32MB\"/></Internal></Domain></CycloneDDS>}"
start_saver() {   # wait for the sim container and its camera topic, then bridge + save (both die with the container)
  local ep=$1
  for i in $(seq 1 90); do
    docker ps --format '{{.Names}}' | grep -qx gzsim0 && docker exec gzsim0 /entrypoint.sh bash -c "gz topic -l 2>/dev/null | grep -q '^/birdseye/image$'" && break
    sleep 2
  done
  docker exec -d gzsim0 /entrypoint.sh ros2 run ros_gz_bridge parameter_bridge "/birdseye/image@sensor_msgs/msg/Image[gz.msgs.Image"
  sleep 3
  docker exec -d gzsim0 /entrypoint.sh python3 /repo/gazebo_track/scripts/save_image_topic.py /birdseye/image "/repo/logs/gz/birdseye/frames$ep" 5
  echo "$(date +%T) birdseye saver started for episode $ep"
}
for EP in 14 8; do
  echo "=== $(date +%T) episode $EP ==="
  docker run --rm -v "$ROOT/logs/gz/birdseye":/x apexnav-jazzy:latest rm -rf "/x/frames$EP"   # frames are root-owned (written inside the container)
  start_saver "$EP" &
  SLOT=0 BLOCK_MODE=progress PUBLISH_MODE=continuous MAX_STEPS=500 \
    bash gazebo_track/scripts/run_gz_episodes.sh 00861-GLAQ4DNUx5U GLAQ4DNUx5U birdseye_00861_ep$EP gt "$EP" "_unlit_birdseye$EP"
  echo "=== $(date +%T) episode $EP done (rc $?), frames: $(ls logs/gz/birdseye/frames$EP 2>/dev/null | grep -c png) ==="
  wait
  docker rm -f gzsim0 >/dev/null 2>&1 || true
done
echo "=== $(date +%T) birdseye driver finished ==="
