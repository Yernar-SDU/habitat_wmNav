#!/bin/bash
# Recipe used on 2026-09-15 for scene 00861 (runs c2p_gt_00861 / c2p_rep2_gt_00861 hard-coded): restart VLM servers, then
# synchronized rerun passes over both slots until every episode record passes the validity filter, then summary tables.
# Generalise (run names / scene / slots as arguments) before reusing on other scenes.
# 1) restart the VLM servers (now threaded=False); 2) wait until both slots' evaluators are gone; 3) synchronized rerun passes:
#    quarantine invalid records of both progress runs, restart planners on loopback DDS, relaunch both slots together, wait;
#    repeat until no invalid records remain (max 3 passes); 4) write summary tables.
cd /home/ailab/Desktop/habitat_wmNAV/habitat_wmNav
S=/tmp/claude-1000/-home-ailab-Desktop-habitat-wmNAV-habitat-wmNav/ec8765fb-e4b4-422c-8de1-e1335190e986/scratchpad
E=run_epis
export CDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer address="127.0.0.1"/></Peers><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex></Discovery><Internal><SocketReceiveBufferSize min="32MB"/></Internal></Domain></CycloneDDS>'
log() { echo "$(date +%T) $*"; }

log "restarting VLM servers (threaded=False)"
bash gazebo_track/scripts/start_vlm_servers.sh stop; sleep 4
bash gazebo_track/scripts/start_vlm_servers.sh start
for i in $(seq 1 60); do up=$(for p in 12181 12182 12183 12184; do ss -ltn | grep -q ":$p " && echo 1; done | wc -l); [ "$up" = 4 ] && break; sleep 5; done
log "servers up: $up/4"

quarantine() {  # $1 = run name
  python3 - "$1" <<'PY'
import os, shutil, sys
sys.path.insert(0, 'gazebo_track/analysis'); from aggregate import load
run = sys.argv[1]; d = f'logs/gz/{run}/00861-GLAQ4DNUx5U'; q = os.path.join(d, 'invalid_perception_stall'); os.makedirs(q, exist_ok=True); n = 0
for r in load(f'logs/gz/{run}'):
    if not r['_valid']:
        src = r['_file']; k = 1
        while os.path.exists(os.path.join(q, os.path.basename(src).replace('.json', f'_run{k}.json'))): k += 1
        shutil.move(src, os.path.join(q, os.path.basename(src).replace('.json', f'_run{k}.json'))); n += 1; print('quarantine', os.path.basename(src))
print(f'{run}: {n} quarantined')
PY
}

for pass in 1 2 3; do
  while pgrep -f "${E}odes --ros-args" >/dev/null; do sleep 30; done
  log "pass $pass: both evaluators gone"
  for pid in $(pgrep -f "hydra_slot[02]"); do [ "$pid" != "$$" ] && kill "$pid" 2>/dev/null; done; sleep 2
  quarantine c2p_gt_00861; quarantine c2p_rep2_gt_00861
  n2=$(ls logs/gz/c2p_gt_00861/00861-GLAQ4DNUx5U/ep_*.json 2>/dev/null | wc -l); n0=$(ls logs/gz/c2p_rep2_gt_00861/00861-GLAQ4DNUx5U/ep_*.json 2>/dev/null | wc -l)
  log "valid records: slot2 run $n2/28, slot0 run $n0/28"
  if [ "$n2" = 28 ] && [ "$n0" = 28 ]; then log "nothing left to rerun"; break; fi
  log "restart planners on loopback DDS"
  bash gazebo_track/scripts/run_planner_container.sh planner0 0 9090 | tail -1
  bash gazebo_track/scripts/run_planner_container.sh planner2 2 9092 | tail -1; sleep 20
  [ "$n0" != 28 ] && { log "launch slot 0 rerun"; SLOT=0 BLOCK_MODE=progress MAX_STEPS=500 SYNC=true bash gazebo_track/scripts/run_gz_episodes.sh 00861-GLAQ4DNUx5U GLAQ4DNUx5U c2p_rep2_gt_00861 gt > logs/gz/c2p_rep2_gt_00861/launcher_pass$pass.log 2>&1 & }
  sleep 5
  [ "$n2" != 28 ] && { log "launch slot 2 rerun"; SLOT=2 BLOCK_MODE=progress MAX_STEPS=500 SYNC=true bash gazebo_track/scripts/run_gz_episodes.sh 00861-GLAQ4DNUx5U GLAQ4DNUx5U c2p_gt_00861 gt > logs/gz/c2p_gt_00861/launcher_pass$pass.log 2>&1 & }
  sleep 120
done
while pgrep -f "${E}odes --ros-args" >/dev/null; do sleep 30; done
for pid in $(pgrep -f "hydra_slot[02]"); do [ "$pid" != "$$" ] && kill "$pid" 2>/dev/null; done
log "writing summary"
{
  echo "# Scene 00861 (GLAQ4DNUx5U) — ApexNav, 28 episodes, generated $(date '+%Y-%m-%d %H:%M')"; echo
  for r in c2_gt_00861 c2p_gt_00861 c2p_rep2_gt_00861; do echo "## $r"; echo '```'; python3 gazebo_track/analysis/aggregate.py logs/gz/$r | head -3; echo '```'; done
  echo "## Paired vs Habitat C0 (sliding off)"; for r in c2_gt_00861 c2p_gt_00861 c2p_rep2_gt_00861; do echo "### $r"; echo '```'; python3 gazebo_track/analysis/pair.py gazebo_track/third_party/ApexNav/videos/c0_GLAQ4DNUx5U/record.txt logs/gz/$r --order data/gazebo/episodes/GLAQ4DNUx5U.habitat_order.json | head -3; echo '```'; done
  echo "## Progress-mode repeats (cross-run table)"; echo '```'; python3 gazebo_track/analysis/repeats.py logs/gz/c2p_gt_00861 logs/gz/c2p_rep2_gt_00861; echo '```'
} > logs/gz/SUMMARY_00861.md
log "done -> logs/gz/SUMMARY_00861.md"
