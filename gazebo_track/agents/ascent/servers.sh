#!/bin/bash
# ASCENT's own model servers (the others are the benchmark's shared ones: GroundingDINO :12181, BLIP-2 :12182, MobileSAM :12183):
#   Qwen2.5-7B-Instruct, 4-bit NF4 (qwen_server.py)  :13181      RAM++ :13185 and D-FINE :13186 (ASCENT's classes, aux_server.py)
# Usage: servers.sh start | stop | status       (logs: logs/gz/ascent_servers/*.log). Run long jobs' servers as a systemd user unit:
#   systemd-run --user --unit gz-ascent-servers --collect --working-directory=$PWD bash gazebo_track/agents/ascent/servers.sh foreground
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"; AS="$ROOT/gazebo_track/third_party/ascent"; PY="${ASCENT_PYTHON:-$HOME/venvs/ascent/bin/python}"
L="$ROOT/logs/gz/ascent_servers"; mkdir -p "$L"
export TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1   # torch 2.6 defaults torch.load(weights_only=True); ASCENT (torch 2.1) loads pickled checkpoints
up() { curl -sf "http://localhost:$1/$2" >/dev/null 2>&1; }
start_all() {
  unset PYTHONPATH; cd "$AS"
  # only the server process itself goes to the background, with every stream redirected (a backgrounded `a || b &` list kept the
  # caller's stdout open, so `servers.sh start | tail` never returned)
  if ! up 13181 qwen2_5; then nohup "$PY" "$ROOT/gazebo_track/agents/ascent/qwen_server.py" --port 13181 >> "$L/qwen.log" 2>&1 < /dev/null & fi
  # ASCENT_AUX_DEVICE=cpu: RAM++ and D-FINE on the CPU (smoke tests while the GPU is busy with other runs; slower, same models)
  local AUX="$ROOT/gazebo_track/agents/ascent/aux_server.py" DEV="${ASCENT_AUX_DEVICE:-cuda}"
  if ! up 13185 ram; then nohup "$PY" "$AUX" ram --port 13185 --device "$DEV" >> "$L/ram.log" 2>&1 < /dev/null & fi
  if ! up 13186 dfine; then nohup "$PY" "$AUX" dfine --port 13186 --device "$DEV" >> "$L/dfine.log" 2>&1 < /dev/null & fi
  for i in $(seq 1 90); do up 13181 qwen2_5 && up 13185 ram && up 13186 dfine && { echo "ascent servers up"; return 0; }; sleep 2; done
  echo "ascent servers failed to start:"; tail -5 "$L"/*.log; return 1
}
case "${1:-}" in
start) start_all ;;
foreground) start_all && while up 13181 qwen2_5 && up 13185 ram && up 13186 dfine; do sleep 30; done; echo "a server died"; exit 1 ;;
stop) pkill -f "[q]wen_server.py --port 13181"; pkill -f "[a]ux_server.py ram --port 13185"; pkill -f "[a]ux_server.py dfine --port 13186"; true ;;
status) for s in "13181 qwen2_5" "13185 ram" "13186 dfine"; do set -- $s; up $1 $2 && echo "$2 :$1 up" || echo "$2 :$1 DOWN"; done ;;
*) echo "usage: $0 start|stop|status|foreground"; exit 2 ;;
esac
