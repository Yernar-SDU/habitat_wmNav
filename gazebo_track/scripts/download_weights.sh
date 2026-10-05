#!/bin/bash
# Model weights for ApexNav's perception servers (GroundingDINO, YOLOv7, MobileSAM). BLIP-2 downloads via lavis on first use.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
D="$ROOT/gazebo_track/third_party/ApexNav/data"; mkdir -p "$D"
dl(){ [ -s "$D/$1" ] && { echo "have $1"; return; }; wget -q --show-progress -O "$D/$1" "$2"; }
dl groundingdino_swint_ogc.pth https://github.com/IDEA-Research/GroundingDINO/releases/download/v0.1.0-alpha/groundingdino_swint_ogc.pth
dl yolov7-e6e.pt https://github.com/WongKinYiu/yolov7/releases/download/v0.1/yolov7-e6e.pt
dl mobile_sam.pt https://github.com/ChaoningZhang/MobileSAM/raw/master/weights/mobile_sam.pt
ls -la "$D"
