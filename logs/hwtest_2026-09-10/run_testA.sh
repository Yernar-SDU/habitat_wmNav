#!/bin/bash
cd /home/ailab/Desktop/habitat_wmNAV/habitat_wmNav
L=logs/hwtest_2026-09-10
echo "Test A start $(date +%T)" > $L/testA.log
stress-ng --cpu 32 --matrix 32 --vm 4 --vm-bytes 8G --timeout 30m --metrics-brief --verify >> $L/testA.log 2>&1
echo "Test A exit $? at $(date +%T)" >> $L/testA.log
