#!/bin/bash
# ApexNav planner + rosbridge in the Jazzy container (Habitat mode: Habitat runs on the host and talks over rosbridge).
# Usage: bash gazebo_track/scripts/run_planner_container.sh [name] [domain] [rosbridge_port]   -> detached; logs: docker logs -f <name>
# AGENT=apexnav (default): rosbridge + ApexNav's exploration_manager; any other agent: rosbridge only (the agent process runs on
# the host, gazebo_track/agents/<agent>/launch.sh).
# CycloneDDS is pinned to loopback (all peers are on this host; NIC/tailscale changes then cannot disturb discovery/transport).
# Override with CDDS_URI=... — the sim container of the same slot must use the same setting (run_gz_episodes.sh).
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; NAME="${1:-planner0}"; DOMAIN="${2:-0}"; PORT="${3:-9090}"
docker rm -f "$NAME" >/dev/null 2>&1
docker run -d --name "$NAME" --network host --ipc host --shm-size 4g -e ROS_DOMAIN_ID="$DOMAIN" -e CYCLONEDDS_URI="${CDDS_URI:-<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"lo\"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address=\"127.0.0.1\"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min=\"32MB\"/></Internal></Domain></CycloneDDS>}" \
  -v "$ROOT":/repo -v "$ROOT/gazebo_track":/ws/src/gazebo_track -v "$ROOT/gazebo_track/third_party/ApexNav/config":/ws/config:ro \
  -w /ws apexnav-jazzy:latest bash -lc \
  "ros2 launch rosbridge_server rosbridge_websocket_launch.xml port:=$PORT $([ "${AGENT:-apexnav}" = apexnav ] && echo '& sleep 3; ros2 launch exploration_manager exploration.launch.py')"
echo "container $NAME started (ROS_DOMAIN_ID=$DOMAIN, rosbridge :$PORT$([ "${AGENT:-apexnav}" = apexnav ] && echo ' + exploration_manager')). Logs: docker logs -f $NAME"
