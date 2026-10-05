#!/bin/bash
# Start the local Qwen2.5-VL vLLM server used by QwenVLM (see .env GEMINI_BASE_URL=http://localhost:8000/v1).
# Usage: bash serve_vlm.sh [MODEL] [GPU_MEM_UTIL]
#   3B default. 7B (~16 GB) only for single-instance quality checks; it leaves too little VRAM for parallel Habitat instances.
MODEL="${1:-Qwen/Qwen2.5-VL-3B-Instruct}"
GPU_MEM="${2:-0.5}"          # 0.5 with image=1/max-model-len 8192 uses ~11 GB, leaving room for ~10 habitat instances (~0.32 GB each)
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"      # habitat_wmNav/
export HF_HOME="$ROOT/hf_cache"          # weights live in the project, not ~/.cache
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate vllm-server
export PYTHONNOUSERSITE=1          # ~/.local/lib/python3.10 has unrelated packages that would shadow the env
# CPU-burst mitigations (FREEZE_TEST_PLAN.md §6.4): no 32-worker inductor compile pool, pin server to 8 cores.
export TORCHINDUCTOR_COMPILE_THREADS=1
export OMP_NUM_THREADS=4
exec taskset -c 0-7 vllm serve "$MODEL" --port 8000 --host 0.0.0.0 --dtype bfloat16 \
  --limit-mm-per-prompt image=1 --gpu-memory-utilization "$GPU_MEM" --max-num-seqs 16 \
  --max-model-len 8192
