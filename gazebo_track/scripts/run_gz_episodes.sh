#!/bin/bash
# Run ApexNav ObjectNav episodes in Gazebo for one scene (discrete-action protocol, Habitat handshake).
# Usage: bash gazebo_track/scripts/run_gz_episodes.sh <scene_id e.g. 00861-GLAQ4DNUx5U> <scene_key e.g. GLAQ4DNUx5U> [run_name] [pose_source gt|slam|gt_drift] [episode indices e.g. 0,1,2] [world_variant _unlit]
# Env: MAX_STEPS (500), SYNC (true), SUCCESS_DIST (0.2), ROBOT_MODEL (habitatbot | habitatbot_c20 | turtlebot4_mast: wheeled robot, condition C4), WORLD_SUFFIX (e.g. _fullcol), RGB_GAIN (1.0; exposure-matched condition 1.65), RENDER_SWAP (0|1: Habitat renderer via render_server.py), PUBLISH_MODE (continuous|per_step: one observation per action, Habitat's cadence),
#      BLOCK_MODE (contact | progress: executor MOVE_FORWARD blocking semantics, see executor.py), ATTITUDE_HOLD (true | false: ablation without the attitude/height hold)
#      SLOT (0..n: sim container gzsim$SLOT on ROS_DOMAIN_ID $SLOT, planner container planner$SLOT with rosbridge on 9090+$SLOT)
# Requires on the host: perception servers (start_vlm_servers.sh), geodesic server (:8765), planner container planner0 (domain 0, rosbridge :9090).
set -euo pipefail
# The whole body is a function so bash parses the file completely before executing: the script can then be edited
# while instances are running (2026-09-15: an edit shifted a running instance's read offset -> "syntax error near done").
main() {
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; A="$ROOT/gazebo_track/third_party/ApexNav"
CDDS="${CDDS_URI:-<CycloneDDS><Domain><Internal><SocketReceiveBufferSize min=\"32MB\"/></Internal></Domain></CycloneDDS>}"  # large images; CDDS_URI overrides (must match the planner container of the slot)
SLOT="${SLOT:-0}"; GZ="gzsim$SLOT"; PL="planner$SLOT"; RB=$((9090+SLOT))
SCENE="$1"; KEY="$2"; RUN="${3:-gz_$(date +%Y%m%d_%H%M)}"; POSE="${4:-gt}"; EPS="${5:-}"; VARIANT="${6:-_unlit}"
WHEELED_ARGS=()
if [ "${ROBOT_MODEL:-habitatbot}" = "turtlebot4_mast" ]; then   # condition C4: wheeled robot, gravity + dartsim worlds (hm3d2gz/make_wheeled_worlds.py)
  WORLD_SUFFIX="${WORLD_SUFFIX:-_wheeled}"
  WHEELED_ARGS=(-p kinematics:=diffdrive -p model_sdf:=/ws/src/gazebo_track/habitatbot_description/models/turtlebot4_mast/model.sdf
                -p navmesh_scene:="$SCENE" -p spawn_z_offset:=0.01 -p cliff_guard:="${CLIFF_GUARD:-0.05}")
fi
WSUF="${WORLD_SUFFIX:-}"; WORLD="/data/gazebo/worlds/${SCENE}${WSUF}${VARIANT}.sdf"; EPFILE="/data/gazebo/episodes/${KEY}.json"; OUT="/repo/logs/gz/$RUN/$SCENE"
mkdir -p "$ROOT/logs/gz/$RUN/$SCENE"
[ -f "$ROOT/data/gazebo/worlds/${SCENE}${WSUF}${VARIANT}.sdf" ] || { echo "world missing: convert the scene first"; exit 1; }
[ -f "$ROOT/data/gazebo/episodes/${KEY}.json" ] || { echo "episode meta missing: run hm3d2gz/episode_meta.py"; exit 1; }
ss -ltn | grep -q ":8765 " || { echo "geodesic server not running (objectnav_evaluator/host/geodesic_server.py)"; exit 1; }
docker ps --format '{{.Names}}' | grep -q "^$PL\$" || { echo "$PL container not running (run_planner_container.sh $PL $SLOT $RB)"; exit 1; }

# 1. Gazebo sim container (domain 0). Start pose: first episode's start; the evaluator re-poses per episode.
read -r SX SY SZ SYAW <<< "$(python3 -c "
import json; e=json.load(open('$ROOT/data/gazebo/episodes/$KEY.json'))['episodes'][0]; p=e['start_position_ros']; print(p[0], p[1], p[2], e['start_yaw_ros'])")"
# render swap (RENDER_SWAP=1): Habitat-Sim renders the scene at the robot pose on the host; the bridge publishes those frames
RENDER_URL=""
if [ "${RENDER_SWAP:-0}" = "1" ]; then
  RPORT=$((8770+SLOT)); RENDER_URL="http://localhost:$RPORT"
  for pid in $(pgrep -f "render_server.py --scene-id .* --port $RPORT\$"); do kill "$pid" 2>/dev/null; done; sleep 1
  ( set +eu; unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
    export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
    source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate apexnav; export MAGNUM_LOG=quiet HABITAT_SIM_LOG=quiet
    cd "$ROOT" && nohup python gazebo_track/objectnav_evaluator/host/render_server.py --scene-id "$SCENE" --port $RPORT > "$ROOT/logs/gz/$RUN/$SCENE/render_server.log" 2>&1 & )
  for i in $(seq 1 60); do curl -sf "$RENDER_URL/health" >/dev/null 2>&1 && break; sleep 2; done
  curl -sf "$RENDER_URL/health" >/dev/null 2>&1 && echo "render server ready on :$RPORT ($SCENE)" || { echo "render server failed to start"; tail -5 "$ROOT/logs/gz/$RUN/$SCENE/render_server.log"; exit 1; }
fi
start_sim() {
  docker rm -f "$GZ" >/dev/null 2>&1 || true
  docker run -d --name "$GZ" --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all --network host --ipc host --shm-size 8g \
    -e ROS_DOMAIN_ID=$SLOT -e GZ_PARTITION=apexnav$SLOT -e CYCLONEDDS_URI="$CDDS" --memory 28g --memory-swap 28g \
    -v "$ROOT":/repo -v "$ROOT/data":/data -v "$ROOT/gazebo_track":/ws/src/gazebo_track -v "$A/config":/ws/config:ro -w /ws \
    apexnav-jazzy:latest ros2 launch habitatbot_gz sim.launch.py world:="$WORLD" x:=$SX y:=$SY z:=$SZ yaw:=$SYAW pose_source:="$POSE" headless:=true robot_model:="${ROBOT_MODEL:-habitatbot}" rgb_gain:="${RGB_GAIN:-1.0}" publish_mode:="${PUBLISH_MODE:-continuous}" ${RENDER_URL:+render_url:="$RENDER_URL"} >/dev/null
}
start_sim
echo "$GZ started ($WORLD, pose_source=$POSE, domain $SLOT); waiting 30 s for sensors"; sleep 30

# 2. Perception node on the host (ApexNav's real-world node, unmodified, via ros2shim -> rosbridge :9090)
# The host shell sources ROS 2 Humble (Python 3.10); strip it so it cannot shadow the py3.9 env or the ros2shim
unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
set +u; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate apexnav; set -u 2>/dev/null || true
export PYTHONPATH="$ROOT/gazebo_track/ros2shim/shadow:$ROOT/gazebo_track/ros2shim:$A:${PYTHONPATH:-}" ROS2SHIM_HOST=localhost ROS2SHIM_PORT=$RB
export APEXNAV_LOCKDIR="$A/lockfiles_slot$SLOT"   # per-slot VLM-client lock files (see vlm/server_wrapper.py)
pkill -f "real_world_test_habitat.py.*slot$SLOT" 2>/dev/null || true
( cd "$A" && nohup python real_world_test_example/real_world_test_habitat.py llm.llm_answer_path=llm/answers/llm_answer_hm3d.txt hydra.run.dir=/tmp/hydra_slot$SLOT \
    > "$ROOT/logs/gz/$RUN/$SCENE/perception.log" 2>&1 & )
sleep 8; grep -qi "error\|traceback" "$ROOT/logs/gz/$RUN/$SCENE/perception.log" && { echo "perception node failed:"; tail -20 "$ROOT/logs/gz/$RUN/$SCENE/perception.log"; exit 1; } || echo "perception node up"

# 2b. Reset the planner FSM in case a previous run was interrupted mid-episode (it would otherwise wait for ACTION_FINISH)
docker exec "$GZ" /entrypoint.sh bash -c "timeout 5 ros2 topic pub --once /habitat/state std_msgs/msg/Int32 '{data: 3}' >/dev/null 2>&1" || true
sleep 2

# 3. Evaluator inside the sim container (plays Habitat's role for the planner). Exit code 3 = infrastructure failure
#    (bridge/planner dead): restart the simulator + perception and resume (done episodes are skipped), at most MAX_RESTARTS times.
run_evaluator() {
  docker exec "$GZ" /entrypoint.sh ros2 run objectnav_evaluator run_episodes --ros-args -p episodes:="$EPFILE" -p world:="${SCENE}${WSUF}" \
    -p out_dir:="$OUT" -p max_steps:=${MAX_STEPS:-500} -p success_distance:=${SUCCESS_DIST:-0.2} -p geodesic_url:=http://localhost:8765 -p sync_perception:=${SYNC:-true} \
    ${EPS:+-p episode_ids:="$EPS"} -p host_repo:="$ROOT" -p block_mode:="${BLOCK_MODE:-contact}" -p attitude_hold:="${ATTITUDE_HOLD:-true}" -p frame_every:="${FRAME_EVERY:-10}" "${WHEELED_ARGS[@]}" 2>&1 | tee -a "$ROOT/logs/gz/$RUN/$SCENE/evaluator.log"
  return "${PIPESTATUS[0]}"
}
restarts=0
while true; do
  rc=0; run_evaluator || rc=$?   # with set -e a bare call exits the script on rc 3 and the restart loop never runs
  docker logs "$GZ" > "$ROOT/logs/gz/$RUN/$SCENE/sim_$(date +%H%M%S).log" 2>&1 || true
  [ "$rc" -ne 3 ] && break
  restarts=$((restarts+1))
  if [ "$restarts" -gt "${MAX_RESTARTS:-3}" ]; then echo "infra failure #$restarts: giving up"; break; fi
  echo "infra failure #$restarts: restarting $GZ + perception and resuming"
  pkill -f "real_world_test_habitat.py.*slot$SLOT" 2>/dev/null || true
  start_sim
  sleep 30
  ( cd "$A" && nohup python real_world_test_example/real_world_test_habitat.py llm.llm_answer_path=llm/answers/llm_answer_hm3d.txt hydra.run.dir=/tmp/hydra_slot$SLOT \
      >> "$ROOT/logs/gz/$RUN/$SCENE/perception.log" 2>&1 & )
  sleep 8
  docker exec "$GZ" /entrypoint.sh bash -c "timeout 5 ros2 topic pub --once /habitat/state std_msgs/msg/Int32 '{data: 3}' >/dev/null 2>&1" || true
  sleep 2
done
pkill -f "real_world_test_habitat.py.*slot$SLOT" 2>/dev/null || true
[ -n "$RENDER_URL" ] && for pid in $(pgrep -f "render_server.py --scene-id .* --port $((8770+SLOT))\$"); do kill "$pid" 2>/dev/null; done
echo "results: $ROOT/logs/gz/$RUN/$SCENE/ep_*.json"

}
main "$@"