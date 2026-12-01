#!/bin/bash
# Native habitat-lab evaluation of VLFM or ASCENT on the frozen subset (journal review, 29 Nov 2026). See native_common.py.
#   bash gazebo_track/native_eval/run_native.sh <vlfm|ascent> <run name> [dataset]    dataset: v2_subset200_uid (default) | v2_smoke3_uid
# Records: logs/native/<run>/<scene>/ep_*.json, log: logs/native/<run>.log. Resumable: episodes that already have a record are left
# out (a filtered copy of the dataset is written to logs/native/<run>/_dataset_hm3d/); up to ATTEMPTS passes until all have one.
# Launch long runs as transient systemd user units, e.g.
#   systemd-run --user --unit gz-native-vlfm-r1 --collect --working-directory=$PWD bash gazebo_track/native_eval/run_native.sh vlfm vlfm_r1
# GPU guard: refuses to start while less than MIN_FREE_MB (default: the agent's need + 3 GB reserve) is free; WAIT_GPU=1 waits instead.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; NE="$ROOT/gazebo_track/native_eval"
AGENT="$1"; RUN="$2"; DS="${3:-v2_subset200_uid}"
OUT="$ROOT/logs/native/$RUN"; LOG="$ROOT/logs/native/$RUN.log"; mkdir -p "$OUT"
ATTEMPTS="${ATTEMPTS:-3}"
log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }

# host shell sources ROS 2 Humble (python 3.10 site-packages on PYTHONPATH): strip it
unset PYTHONPATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY RMW_IMPLEMENTATION
export LD_LIBRARY_PATH="$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v '/opt/ros' | paste -sd: -)"
export NATIVE_OUT="$OUT" NATIVE_RUN="$RUN" NATIVE_SUBSET="$ROOT/data/gazebo/subset200.json"
export MAGNUM_LOG=quiet HABITAT_SIM_LOG=quiet GLOG_minloglevel=2
# CPU thread pools (GOMP, OpenBLAS, MKL, numba) default to all 32 threads: VLFM alone kept ~9 cores busy next to the wall-clock-paced
# Gazebo queues. Capped for every native run (same setting in all repeats); torch itself is single-threaded by the agents' configs.
T="${NATIVE_THREADS:-4}"; export OMP_NUM_THREADS=$T OPENBLAS_NUM_THREADS=$T MKL_NUM_THREADS=$T NUMBA_NUM_THREADS=$T

case "$AGENT" in
  vlfm)
    PY="${VLFM_NATIVE_PYTHON:-$HOME/miniconda3/envs/vlfm_native/bin/python}"; CWD="$ROOT/gazebo_track/third_party/vlfm"
    export PYTHONPATH="$CWD"
    NEED_MB="${NEED_MB:-2500}"
    # no HM3D semantic annotations here: habitat's goal-AABB drawing in VLFM's top-down-map measure (video/diagnostics only) off
    CMD=("$PY" -u "$NE/vlfm_native.py" "habitat.task.measurements.frontier_exploration_map.draw_goal_aabbs=False") ;;
  ascent)
    PY="${ASCENT_PYTHON:-$HOME/venvs/ascent/bin/python}"; CWD="$ROOT/gazebo_track/third_party/ascent"
    export TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1   # torch 2.6 vs ASCENT's pickled checkpoints (as agents/ascent/launch.sh)
    export QWEN2_5_PORT=13181 RAM_PORT=13185 DFINE_PORT=13186 GROUNDING_DINO_PORT=12181 BLIP2ITM_PORT=12182 SAM_PORT=12183
    NEED_MB="${NEED_MB:-3500}"
    CMD=("$PY" -u "$NE/ascent_native.py" --config-name=eval_ascent_hm3d.yaml "habitat.task.measurements.multi_floor_map.draw_goal_aabbs=False") ;;
  *) echo "agent must be vlfm or ascent"; exit 2 ;;
esac
MIN_FREE_MB="${MIN_FREE_MB:-$((NEED_MB + 3072))}"

gpu_free() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1 | tr -d ' '; }
while true; do
  f=$(gpu_free)
  [ "$f" -ge "$MIN_FREE_MB" ] && break
  if [ "${WAIT_GPU:-0}" = 1 ]; then log "GPU free ${f} MB < ${MIN_FREE_MB} MB, waiting"; sleep 300; continue; fi
  log "GPU free ${f} MB < ${MIN_FREE_MB} MB (need ${NEED_MB} + 3072 reserve): not starting"; exit 3
done

if [ "$AGENT" = ascent ] && [ "${NATIVE_EXTERNAL_SERVERS:-0}" != 1 ]; then   # ASCENT's model servers (Qwen2.5-7B 4-bit, RAM++, D-FINE), as for H-ROS
  bash "$ROOT/gazebo_track/agents/ascent/servers.sh" status | grep -q DOWN && { bash "$ROOT/gazebo_track/agents/ascent/servers.sh" start >> "$LOG" 2>&1 || { log "ascent servers failed"; exit 1; }; }
fi

N_ALL=$(python3 -c "import sys, gzip, json, glob; print(sum(len(json.load(gzip.open(f))['episodes']) for f in glob.glob(sys.argv[1] + '/val/content/*.json.gz')))" "$ROOT/data/objectnav_hm3d_$DS")
n_done() { find "$OUT" -mindepth 2 -maxdepth 2 -name 'ep_*.json' | wc -l; }
log "start $AGENT $RUN dataset=$DS episodes=$N_ALL done=$(n_done) gpu_free=$(gpu_free)MB"
for attempt in $(seq 1 "$ATTEMPTS"); do
  [ "$(n_done)" -ge "$N_ALL" ] && break
  if [ "$(n_done)" -eq 0 ]; then
    DATA="data/datasets/objectnav/hm3d/$DS/{split}/{split}.json.gz"
  else   # resume: only the episodes without a record (same episodes, ids and order otherwise)
    python3 "$NE/make_uid_dataset.py" --filter "$ROOT/data/objectnav_hm3d_$DS" --exclude-done "$OUT" --out "$OUT/_dataset_hm3d" >> "$LOG" 2>&1
    DATA="$OUT/_dataset_hm3d/val/val.json.gz"
  fi
  log "attempt $attempt: data_path=$DATA"
  ( cd "$CWD" && "${CMD[@]}" "habitat.dataset.data_path='$DATA'" \
      "habitat_baselines.tensorboard_dir=$OUT/tb" "habitat_baselines.video_dir=$OUT/video" \
      "habitat_baselines.checkpoint_folder=$OUT/ckpt" "hydra.run.dir=$OUT/hydra/attempt$attempt" ${EXTRA_OVERRIDES:-} ) >> "$LOG" 2>&1
  log "attempt $attempt exit $? records $(n_done)/$N_ALL"; sleep 20
done
log "finished $AGENT $RUN: $(n_done)/$N_ALL records"
[ "$(n_done)" -ge "$N_ALL" ]
