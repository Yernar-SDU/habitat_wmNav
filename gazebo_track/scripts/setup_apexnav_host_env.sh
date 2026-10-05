#!/bin/bash
# Host-side Python 3.9 environment for ApexNav's Python (habitat_evaluation.py, VLM servers, perception node).
# Follows the ros2-jazzy README recipe minus the ROS parts (ROS 2 is reached through rosbridge, see ros2shim).
# Usage: bash gazebo_track/scripts/setup_apexnav_host_env.sh   (10-20 min; torch + lavis + habitat-lab)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
APEX="$ROOT/gazebo_track/third_party/ApexNav"
source "$HOME/miniconda3/etc/profile.d/conda.sh"
if ! conda env list | grep -q "^apexnav "; then
  # headless_bullet instead of display_bullet so the env also works without an X server (sweeps in tmux)
  sed -e 's/habitat-sim-mutex=1.0=display_bullet/habitat-sim-mutex=1.0=headless_bullet/' \
      -e 's/py3.9_bullet_linux_/py3.9_headless_bullet_linux_/' "$APEX/apexnav_environment.yaml" > /tmp/apexnav_env_headless.yaml
  conda env create -f /tmp/apexnav_env_headless.yaml -y
fi
conda activate apexnav
pip install --upgrade pip >/dev/null
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
mkdir -p "$ROOT/gazebo_track/third_party"
if [ ! -d "$ROOT/gazebo_track/third_party/habitat-lab" ]; then
  git clone --depth 1 --branch v0.3.1 https://github.com/facebookresearch/habitat-lab.git "$ROOT/gazebo_track/third_party/habitat-lab"
fi
pip install -e "$ROOT/gazebo_track/third_party/habitat-lab/habitat-lab"
pip install -e "$ROOT/gazebo_track/third_party/habitat-lab/habitat-baselines"
# lavis pulls an unpinned spacy; spacy>=3.8 needs Python>=3.10 -> pin first (cp39 wheels exist for 3.7.x)
pip install "spacy<3.8" "thinc<8.3"
pip install tf-transformations roslibpy salesforce-lavis==1.0.2
cd "$APEX" && pip install -e .
python - <<'PY'
import habitat_sim, habitat, torch, lavis, roslibpy
print("apexnav env ok: habitat_sim", habitat_sim.__version__, "torch", torch.__version__, "cuda", torch.cuda.is_available())
PY
