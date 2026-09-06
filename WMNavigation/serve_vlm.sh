#!/bin/bash
# Start the local Qwen2.5-VL vLLM server used by QwenVLM (see .env GEMINI_BASE_URL=http://localhost:8000/v1).
# Usage: bash serve_vlm.sh [MODEL] [GPU_MEM_UTIL]
#   3B default. 7B (~16 GB) only for single-instance quality checks; it leaves too little VRAM for parallel Habitat instances.
MODEL="${1:-Qwen/Qwen2.5-VL-3B-Instruct}"
GPU_MEM="${2:-0.5}"          # keep <=0.45 so ~10 habitat instances (~0.32 GB each) fit alongside
export HF_HOME=/home/yernar/Desktop/habitat_wmNav/hf_cache   # ~/.cache/huggingface has a root-owned .locks dir
source /home/yernar/miniconda3/etc/profile.d/conda.sh
conda activate vllm-server
exec vllm serve "$MODEL" --port 8000 --host 0.0.0.0 --dtype bfloat16 \
  --limit-mm-per-prompt image=1 --gpu-memory-utilization "$GPU_MEM" --max-num-seqs 16 \
  --max-model-len 8192
