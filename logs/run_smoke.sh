#!/bin/bash
# usage: run_smoke.sh <config> <run-name>
cd /home/ailab/Desktop/habitat_wmNAV/habitat_wmNav/WMNavigation
source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate wmnav
export PYTHONNOUSERSITE=1
LOG=../logs/${2}_run.log
echo "START $(date +%T) config=$1 name=$2" > $LOG
DATASET_ROOT=/home/ailab/Desktop/habitat_wmNAV/habitat_wmNav/data_smoke/ python scripts/main.py --config "$1" --dataset hm3d_v0.2 -ne 1 --name "$2" >> $LOG 2>&1
echo "EXIT=$? $(date +%T)" >> $LOG
