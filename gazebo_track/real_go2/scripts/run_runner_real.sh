#!/bin/bash
# Episode runner (objectnav_evaluator/run_real_episodes.py) inside the robot-side container, interactive when run from a terminal.
# It runs the R1/R2 pair of every episode in the list and starts the bridge itself for each run, with the measured camera height
# (CAM_H) and offset ahead of the body centre (CAM_DX, m, default 0). Completed runs are skipped, so it can be restarted.
# Usage: source camera.env && bash run_runner_real.sh <episodes.json> <out dir> [-p name:=value ...]     (paths inside the repo)
# Override for the dry run (dry_run.sh): NAME (go2_real).
set -euo pipefail
EPS="${1:?usage: run_runner_real.sh <episodes.json> <out dir> [-p name:=value ...]}"; OUT="${2:?out dir}"; shift 2
: "${CAM_H:?source camera.env first (CAM_H = camera height above the floor, m)}"
NAME="${NAME:-go2_real}"; DX="${CAM_DX:-0.0}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
rel() { local p; p="$(realpath -m "$1")"; [[ "$p" == "$ROOT"/* ]] || { echo "$1 is not inside $ROOT" >&2; exit 2; }; echo "/repo/${p#"$ROOT"/}"; }
E="$(rel "$EPS")"; O="$(rel "$OUT")"; mkdir -p "$ROOT/${O#/repo/}"
BR="'ros2 run habitat_iface_bridge bridge_node --ros-args -p robot_name:=go2 -p publish_mode:={mode} -p camera_height:=$CAM_H -p camera_offset_x:=$DX -r /go2/camera/image:=/go2/camera/color/image_raw'"
TT=(-i); [ -t 0 ] && TT=(-it)
exec docker exec "${TT[@]}" --user "$(id -u):$(id -g)" -e HOME=/tmp "$NAME" /entrypoint_real.sh bash -c \
  "cd /repo && python3 -m objectnav_evaluator.run_real_episodes --ros-args -p episodes:=$E -p out_dir:=$O -p \"bridge_cmd:=$BR\" $*"
