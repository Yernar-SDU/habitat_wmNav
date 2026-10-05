#!/bin/bash
# Step 4 of GAZEBO_TRACK_PLAN.md §11: fetch the HM3D v0.2 val scenes with UNCOMPRESSED textures (needed for the
# Gazebo converter; the .basis.glb files already on disk cannot be imported) plus the credential-free example pack.
# Usage:  MP_TOKEN_ID=xxxx MP_TOKEN_SECRET=yyyy bash gazebo_track/scripts/download_hm3d_glb.sh [--semantics]
# Token: https://my.matterport.com/settings/account/devtools  (Token ID = username, Token Secret = password)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DL="$ROOT/data/_hm3d_dl"
source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate wmnav

if [ -z "${MP_TOKEN_ID:-}" ]; then read -rp "Matterport Token ID: " MP_TOKEN_ID; fi
if [ -z "${MP_TOKEN_SECRET:-}" ]; then read -rsp "Matterport Token Secret: " MP_TOKEN_SECRET; echo; fi

UIDS="hm3d_val_glb_v0.2 hm3d_example_glb"
[ "${1:-}" = "--semantics" ] && UIDS="$UIDS hm3d_val_semantic_annots_v0.2 hm3d_val_semantic_configs_v0.2"
echo "Downloading: $UIDS  ->  $DL   (val glb is ~4 GB; ~8 MB/s here means ~10 min)"
python -m habitat_sim.utils.datasets_download --username "$MP_TOKEN_ID" --password "$MP_TOKEN_SECRET" \
  --uids $UIDS --data-path "$DL"

echo; echo "Uncompressed GLBs now on disk:"
find "$DL/versioned_data" -name '*.glb' ! -name '*.basis.glb' ! -name '*.semantic.glb' | wc -l
find "$DL/versioned_data" -name '*.glb' ! -name '*.basis.glb' ! -name '*.semantic.glb' | head -3
