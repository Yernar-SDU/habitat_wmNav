#!/bin/bash
L="$1"
( while true; do echo "$(date +%T) $(sensors 2>/dev/null | grep -E 'Package id 0' | head -1)"; sleep 10; done ) > "$L/sensorsB.log" 2>&1 & SP=$!
echo "TEST B2 $(date -Is)" >> "$L/summary.txt"
stress-ng --cpu 24 --fork 8 --schedpolicy 8 --switch 8 --yield 8 --timeout 20m --metrics-brief --verify > "$L/testB.log" 2>&1; echo "TEST B2 exit=$? $(date -Is)" >> "$L/summary.txt"
kill $SP 2>/dev/null
journalctl -k --since "-25min" --no-pager 2>/dev/null | grep -iE "mce|machine check|hardware error|lockup|oops|segfault|BUG:" > "$L/kernel_errorsB.log"
echo "kernel error lines B: $(wc -l < "$L/kernel_errorsB.log")" >> "$L/summary.txt"
echo "DONE2 $(date -Is)" >> "$L/summary.txt"
