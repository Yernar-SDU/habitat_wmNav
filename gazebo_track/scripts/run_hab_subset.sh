#!/bin/bash
# Frozen subset in Habitat through the Habitat-side ROS server (habitat_iface_sim), one scene after the other on one slot.
# The planner container is restarted per scene (ApexNav's planner leaks ~0.2 GB per episode). Finished episodes are skipped.
# Usage: SLOT=1 AGENT=apexnav bash gazebo_track/scripts/run_hab_subset.sh <run_name> [subset json]
# Run long jobs as a systemd user unit: systemd-run --user --unit gz-habsrv --collect bash gazebo_track/scripts/run_hab_subset.sh <run>
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
RUN="${1:?run name}"; SUB="${2:-$ROOT/data/gazebo/subset200.json}"; SLOT="${SLOT:-1}"; AGENT="${AGENT:-apexnav}"
export CDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address="127.0.0.1"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min="32MB"/></Internal></Domain></CycloneDDS>'
LOG="$ROOT/logs/gz/$RUN"; mkdir -p "$LOG"; MAIN="$LOG/subset.log"
log() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a "$MAIN"; }
python3 -c "import json; [print(k, ','.join(map(str, v))) for k, v in sorted(json.load(open('$SUB'))['per_scene'].items())]" | while read -r SCENE IDS; do
  log "$SCENE eps $IDS"
  AGENT=$AGENT bash gazebo_track/scripts/run_planner_container.sh planner$SLOT $SLOT $((9090+SLOT)) >/dev/null; sleep 20
  SLOT=$SLOT AGENT=$AGENT bash gazebo_track/scripts/run_hab_episodes.sh "$SCENE" "$RUN" "$IDS" > "$LOG/$SCENE.log" 2>&1 || log "$SCENE failed (see $SCENE.log)"
  log "$SCENE: $(ls "$LOG/$SCENE"/ep_*.json 2>/dev/null | wc -l) records"
done
log "subset finished: $(ls "$LOG"/*/ep_*.json 2>/dev/null | wc -l) records"
