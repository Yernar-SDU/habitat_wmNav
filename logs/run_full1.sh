#!/bin/bash
cd /home/ailab/Desktop/habitat_wmNAV/habitat_wmNav/WMNavigation
source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate wmnav; export PYTHONNOUSERSITE=1
LOG=../logs/fullval_1ep_fix_run.log; echo "START $(date +%T)" > $LOG
DATASET_ROOT=/home/ailab/Desktop/habitat_wmNAV/habitat_wmNav/data/ python scripts/main.py --config WMNav_guided --dataset hm3d_v0.2 -ne 1 --name fullval_1ep_fix >> $LOG 2>&1
echo "EXIT=$? $(date +%T)" >> $LOG
