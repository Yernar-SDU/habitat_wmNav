#!/bin/bash
# Pack, on the GPU workstation, what the laptop needs and git does not carry:
#   apexnav-real.tar.gz        the robot-side Docker image (RealSense driver, Unitree messages, ApexNav planner, bridge, runner)
#   apexnav-env.tar.gz         ApexNav's conda env for the perception node (it only sends requests to the servers, but its
#                              client modules import torch, transformers, LAVIS, MobileSAM and GroundingDINO; CPU is enough)
#   third_party_laptop.tar.gz  ApexNav and GroundingDINO code without model weights (the servers hold those)
#   dry_run_frames.tar.gz      12 saved Gazebo frames for dry_run.sh (frames are not in git)
# Usage: bash pack_for_laptop.sh <out dir>       (needs conda-pack once:  ~/miniconda3/bin/pip install conda-pack)
# On the laptop (repo cloned anywhere, Docker and Miniconda installed):
#   docker load < apexnav-real.tar.gz
#   mkdir -p ~/miniconda3/envs/apexnav && tar -xzf apexnav-env.tar.gz -C ~/miniconda3/envs/apexnav \
#     && ~/miniconda3/envs/apexnav/bin/conda-unpack
#   tar -xzf third_party_laptop.tar.gz -C <repo>/gazebo_track/third_party
#   tar -xzf dry_run_frames.tar.gz -C <repo>
# GroundingDINO is an editable install here, so conda-pack leaves it out; run_perception_real.sh puts its source on PYTHONPATH.
set -euo pipefail
OUT="${1:?usage: pack_for_laptop.sh <out dir>}"; mkdir -p "$OUT"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"; T="$ROOT/gazebo_track/third_party"
CP="$(command -v conda-pack || echo "$HOME/miniconda3/bin/conda-pack")"
[ -x "$CP" ] || { echo "conda-pack not found: ~/miniconda3/bin/pip install conda-pack"; exit 1; }
echo "1/4 Docker image (about 5 GB unpacked)"
docker save apexnav-real:latest | gzip -1 > "$OUT/apexnav-real.tar.gz"
echo "2/4 conda env apexnav (about 12 GB unpacked)"
"$CP" -n apexnav --ignore-editable-packages --force -o "$OUT/apexnav-env.tar.gz"
echo "3/4 third-party code without weights"
tar -czf "$OUT/third_party_laptop.tar.gz" -C "$T" --exclude=.git --exclude='*.pth' --exclude='*.pt' --exclude='*.ckpt' \
  --exclude=ApexNav/data --exclude=ApexNav/videos --exclude=ApexNav/outputs --exclude='ApexNav/lockfiles*' ApexNav GroundingDINO
echo "4/4 dry-run frames"
tar -czf "$OUT/dry_run_frames.tar.gz" -C "$ROOT" logs/gz/c2s_subset200_r1/00800-TEEsavR23oF/frames_003_id4_bed
ls -lh "$OUT"
