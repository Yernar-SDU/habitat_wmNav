#!/bin/bash
# Run the frozen subset (data/gazebo/subset200.json) in Gazebo on TWO slots in lockstep: scenes are processed in pairs, slot 0
# takes one scene and slot 2 the other, both containers start together (so neither slot is mid-episode when the other's
# Gazebo/planner start — container starts stall perception for ~2 min), then we wait for both. Afterwards, finisher passes:
# records failing the validity filter (stale RGB / perception stalls) are quarantined and the missing episodes rerun, again in
# lockstep pairs, until every subset episode has a valid record (max 3 passes). Ends with aggregate tables.
# Usage: bash gazebo_track/scripts/run_gz_subset_lockstep.sh <run_name> [pose_source gt|slam|gt_drift] [subset json] [world_variant _unlit]
# Env: MAX_STEPS (500), SYNC (true), BLOCK_MODE (progress), ROBOT_MODEL, WORLD_SUFFIX, SCENE_LIMIT (debug: only first N scenes),
#      EPS_LIMIT (debug: only first N episodes per scene), MAX_PASSES (3), AGENT (apexnav | vlfm), SLOT_A / SLOT_B (0 / 2: the two
#      slots of this driver; a second driver can use another pair, e.g. 4 / 6)
# Prereqs: planner$SLOT_A and planner$SLOT_B (domain = slot, rosbridge 9090+slot; run_planner_container.sh with the same AGENT) running
#          with the same CycloneDDS config as CDDS_URI below;
#          VLM servers up (start_vlm_servers.sh); geodesic server :8765.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
RUN="${1:?run name}"; POSE="${2:-gt}"; SUB="${3:-$ROOT/data/gazebo/subset200.json}"; VARIANT="${4:-_unlit}"
export BLOCK_MODE="${BLOCK_MODE:-progress}" MAX_STEPS="${MAX_STEPS:-500}" SYNC="${SYNC:-true}"
export CDDS_URI="${CDDS_URI:-<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"lo\"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address=\"127.0.0.1\"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min=\"32MB\"/></Internal></Domain></CycloneDDS>}"
LOG="$ROOT/logs/gz/$RUN"; mkdir -p "$LOG"; MAIN="$LOG/lockstep.log"
log() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a "$MAIN"; }
E=run_epis   # split so pgrep patterns never match this script's own command line
SA="${SLOT_A:-0}"; SB="${SLOT_B:-2}"; AG="${AGENT:-apexnav}"

# remaining() -> lines "sid key idx,idx,..." of subset episodes without a valid record (quarantining invalid ones first)
remaining() {
  python3 - "$SUB" "$LOG" "${SCENE_LIMIT:-0}" "${EPS_LIMIT:-0}" <<'PY'
import json, os, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])) if False else 'gazebo_track/analysis')); from aggregate import load
sub = json.load(open(sys.argv[1])); logdir = sys.argv[2]; sl = int(sys.argv[3]); el = int(sys.argv[4])
scenes = sorted(sub["per_scene"].items())
if sl: scenes = scenes[:sl]
# quarantine invalid records
valid = {}
if os.path.isdir(logdir):
    for r in load(logdir):
        if r["_valid"]:
            valid.setdefault(r["_scene"], set()).add(int(r["index"]))
        else:
            # invalid/ may have been created by the container's evaluator (physics faults) and be owned by root: fall back to
            # invalid_host/ (also skipped by aggregate.load). An uncaught PermissionError here once ended a run early (C4-ps r2).
            d = os.path.dirname(r["_file"]); base = os.path.basename(r["_file"])
            for sub_dir in ("invalid", "invalid_host"):
                q = os.path.join(d, sub_dir); k = 1
                try:
                    os.makedirs(q, exist_ok=True)
                    while os.path.exists(os.path.join(q, base.replace(".json", f"_run{k}.json"))): k += 1
                    shutil.move(r["_file"], os.path.join(q, base.replace(".json", f"_run{k}.json"))); break
                except PermissionError:
                    continue
            else:
                raise SystemExit(f"cannot quarantine {r['_file']}")
            print("QUARANTINE", r["_scene"], base, "->", sub_dir, file=sys.stderr)
for sid, idxs in scenes:
    if el: idxs = idxs[:el]
    need = [i for i in idxs if i not in valid.get(sid, set())]
    if need: print(sid, sub["scene_keys"][sid], ",".join(map(str, need)))
PY
}

run_pair() {  # $1 = "sid key idxs" for slot A, $2 = same for slot B (may be empty)
  local a="$1" b="${2:-}"
  set -- $a; local s0=$1 k0=$2 i0=$3
  log "slot$SA -> $s0 eps $i0"
  ( cd "$ROOT" && SLOT=$SA bash gazebo_track/scripts/run_gz_episodes.sh "$s0" "$k0" "$RUN" "$POSE" "$i0" "$VARIANT" > "$LOG/$s0.slot$SA.log" 2>&1 ) &
  local p0=$!
  local p2=""
  if [ -n "$b" ]; then
    set -- $b; local s2=$1 k2=$2 i2=$3
    sleep 5; log "slot$SB -> $s2 eps $i2"
    ( cd "$ROOT" && SLOT=$SB bash gazebo_track/scripts/run_gz_episodes.sh "$s2" "$k2" "$RUN" "$POSE" "$i2" "$VARIANT" > "$LOG/$s2.slot$SB.log" 2>&1 ) &
    p2=$!
  fi
  wait $p0; [ -n "$p2" ] && wait $p2
  # the launchers' agent subshells may linger: stop them
  for s in $SA $SB; do bash "$ROOT/gazebo_track/agents/$AG/launch.sh" stop "slot$s"; done
  log "pair done"
}

for pass in $(seq 1 "${MAX_PASSES:-3}"); do
  remaining > "$LOG/.todo" 2>>"$MAIN" || { log "remaining() FAILED (see above): stopping instead of marking the run done"; exit 1; }
  mapfile -t TODO < "$LOG/.todo"
  n=${#TODO[@]}; log "pass $pass: $n scene(s) with missing/invalid episodes"
  [ "$n" -eq 0 ] && break
  i=0
  while [ $i -lt $n ]; do
    run_pair "${TODO[$i]}" "${TODO[$((i+1))]:-}"; i=$((i+2))
    python3 "$ROOT/gazebo_track/analysis/aggregate.py" "$LOG" 2>/dev/null | sed -n 2p | cut -c1-160 | tee -a "$MAIN"
  done
done
docker stop gzsim$SA gzsim$SB >/dev/null 2>&1
log "===== $RUN finished ====="
python3 "$ROOT/gazebo_track/analysis/aggregate.py" "$LOG" | tee -a "$MAIN" | head -12
