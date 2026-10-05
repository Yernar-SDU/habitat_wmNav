#!/bin/bash
cd /home/ailab/Desktop/habitat_wmNAV/habitat_wmNav
L=logs/hwtest_2026-09-10
echo "Test B start $(date +%T)" > $L/testB.log
stress-ng --cpu 24 --fork 8 --schedpolicy 8 --switch 8 --yield 8 --timeout 20m --metrics-brief --verify >> $L/testB.log 2>&1
rc=$?
echo "Test B exit $rc at $(date +%T)" >> $L/testB.log
echo "Test B exit $rc at $(date +%T)" >> $L/summary.txt
