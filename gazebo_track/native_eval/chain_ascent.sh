#!/bin/bash
# ASCENT native runs, chained behind the Gazebo queues (journal review, 29 Nov 2026). ASCENT needs ~11.3 GB of GPU (Qwen2.5-7B 4-bit
# 6.2 GB, RAM++ + D-FINE 3.5 GB, agent + habitat-sim 1.6 GB) next to the shared perception servers; that fits only once the Gazebo
# renderers are gone. This script only READS the state of the other units; it never starts, stops or changes them.
#   systemd-run --user --unit gz-native-ascent --collect --working-directory=$PWD bash gazebo_track/native_eval/chain_ascent.sh
# Steps: wait until gz-queue-ra, gz-queue-rb and gz-native-vlfm are inactive and >= ASCENT_MIN_FREE_MB (11.3 GB + 3 GB reserve) is
# free -> ASCENT's GPU servers (agents/ascent/servers.sh, as for the H-ROS run; they live in this unit and stop with it) -> GPU smoke
# (same 3 episodes as the CPU-light smoke) -> ascent_r1 -> ascent_r2 (one at a time: two agents would leave < 3 GB).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ROOT"
LOG="$ROOT/logs/native/chain_ascent.log"; mkdir -p "$(dirname "$LOG")"
log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }
WAIT_UNITS="${WAIT_UNITS:-gz-queue-ra gz-queue-rb gz-native-vlfm}"
MIN_FREE="${ASCENT_MIN_FREE_MB:-14300}"
gpu_free() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1 | tr -d ' '; }

log "chain start: waiting for [$WAIT_UNITS] to be inactive and >= ${MIN_FREE} MB GPU free"
i=0
while true; do
  busy=""; for u in $WAIT_UNITS; do systemctl --user is-active -q "$u" && busy="$busy $u"; done
  f=$(gpu_free)
  if [ -z "$busy" ] && [ "$f" -ge "$MIN_FREE" ]; then break; fi
  [ $((i % 6)) = 0 ] && log "waiting: busy=[${busy# }] gpu_free=${f}MB"; i=$((i + 1))
  sleep 300
done
# the CPU-light smoke servers (qwen_cpu_server.py on the same ports) must not serve the full runs
if systemctl --user is-active -q gz-native-ascent-smoke-servers || pgrep -f "[q]wen_cpu_server.py" >/dev/null; then
  log "CPU smoke servers still up: stopping gz-native-ascent-smoke-servers"; systemctl --user stop gz-native-ascent-smoke-servers; sleep 10
fi
if pgrep -f "[q]wen_cpu_server.py" >/dev/null; then log "qwen_cpu_server.py still running: not starting"; exit 1; fi
log "starting ASCENT servers (gpu_free $(gpu_free) MB)"
bash "$ROOT/gazebo_track/agents/ascent/servers.sh" start >> "$LOG" 2>&1 || { log "ascent servers failed to start"; exit 1; }
sleep 20; log "servers up, gpu_free $(gpu_free) MB"
export NATIVE_EXTERNAL_SERVERS=1 NEED_MB="${NEED_MB:-1800}" WAIT_GPU=1
bash gazebo_track/native_eval/run_native.sh ascent ascent_smoke_gpu v2_ascent_smoke3_uid
log "GPU smoke: $(find logs/native/ascent_smoke_gpu -mindepth 2 -maxdepth 2 -name 'ep_*.json' | wc -l)/3 records"
if [ "$(find logs/native/ascent_smoke_gpu -mindepth 2 -maxdepth 2 -name 'ep_*.json' | wc -l)" -lt 3 ]; then log "GPU smoke failed: not starting the full runs"; exit 1; fi
for k in 1 2; do
  bash gazebo_track/native_eval/run_native.sh ascent "ascent_r$k"
  log "ascent_r$k finished: $(find logs/native/ascent_r$k -mindepth 2 -maxdepth 2 -name 'ep_*.json' | wc -l)/200 records"
done
log "chain done"
