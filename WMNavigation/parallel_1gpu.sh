#!/bin/bash
# Single-GPU variant of parallel.sh for the RTX 4090 box (see ../wmnav_plan.md §5.3).
# Usage: bash parallel_1gpu.sh [NAME] [DATASET] [INSTANCES] [EPISODES_PER_INSTANCE]
# Requires: tmux, wandb login, vLLM server already running if using QwenVLM.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"      # this WMNavigation/ dir
CONDA_PATH="$HOME/miniconda3/etc/profile.d/conda.sh"
NAME="${1:-repro-hm3dv2}"
DATASET="${2:-hm3d_v0.2}"        # [hm3d_v0.1 (2000 eps), hm3d_v0.2 (1000 eps), mp3d (2195 eps)]
INSTANCES="${3:-10}"             # CPU-bound; start at 8-10 on 24C/32T, tune with htop
NUM_EPISODES_PER_INSTANCE="${4:-100}"   # 1000/10 for hm3d_v0.2; 200 for v0.1; 220 for mp3d
MAX_STEPS_PER_EPISODE=40
TASK="ObjectNav"
CFG="${CFG:-WMNav}"           # override: CFG=WMNav_guided bash parallel_1gpu.sh ...
PROJECT_NAME="WMNav"
VENV_NAME="wmnav"
GPU_LIST=(0)
SLEEP_INTERVAL=200
LOG_FREQ=1
PORT=2000
CMD="python scripts/main.py --config ${CFG} -ms ${MAX_STEPS_PER_EPISODE} -ne ${NUM_EPISODES_PER_INSTANCE} --name ${NAME} --instances ${INSTANCES} --parallel -lf ${LOG_FREQ} --port ${PORT} --dataset ${DATASET}"

SESSION_NAMES=()
AGGREGATOR_SESSION="aggregator_${NAME}"

tmux new-session -d -s "$AGGREGATOR_SESSION"
tmux send-keys -t "$AGGREGATOR_SESSION" "source ${CONDA_PATH} && conda activate ${VENV_NAME} && cd ${ROOT_DIR} && WANDB_MODE=${WANDB_MODE:-offline} python scripts/aggregator.py --name ${TASK}_${NAME} --project ${PROJECT_NAME} --sleep ${SLEEP_INTERVAL} --config ${CFG} --port ${PORT}" C-m
SESSION_NAMES+=("$AGGREGATOR_SESSION")

cleanup() {
  echo "Caught interrupt. Cleaning up tmux sessions..."
  for session in "${SESSION_NAMES[@]}"; do
    tmux has-session -t "$session" 2>/dev/null && tmux kill-session -t "$session" && echo "Killed $session"
  done
}
trap cleanup SIGINT

for instance_id in $(seq 0 $((INSTANCES - 1))); do
  GPU_ID=${GPU_LIST[$((instance_id % ${#GPU_LIST[@]}))]}
  SESSION_NAME="${TASK}_${NAME}_${instance_id}/${INSTANCES}"
  tmux new-session -d -s "$SESSION_NAME"
  tmux send-keys -t "$SESSION_NAME" "source ${CONDA_PATH} && conda activate ${VENV_NAME} && cd ${ROOT_DIR} && CUDA_VISIBLE_DEVICES=$GPU_ID $CMD --instance $instance_id" C-m
  SESSION_NAMES+=("$SESSION_NAME")
  sleep 2   # stagger simulator start-up
done

while true; do
  sleep $SLEEP_INTERVAL
  ALL_DONE=true
  for instance_id in $(seq 0 $((INSTANCES - 1))); do
    SESSION_NAME="${TASK}_${NAME}_${instance_id}/${INSTANCES}"
    if tmux has-session -t "$SESSION_NAME" 2>/dev/null; then ALL_DONE=false; fi
  done
  if $ALL_DONE; then
    echo "$(date): all instances done, terminating aggregator"
    curl -s -X POST "http://localhost:${PORT}/terminate"   # upstream script has a bug here: uses ${port}
    sleep 10
    tmux has-session -t "$AGGREGATOR_SESSION" 2>/dev/null && tmux kill-session -t "$AGGREGATOR_SESSION"
    break
  fi
done
