---
name: wmnav-machine-constraints
description: "Hardware and OS constraints of the WMNav box (i9-14900K, 125 GB RAM, one RTX 4090) that shape how sweeps must be launched"
metadata: 
  node_type: memory
  type: project
  originSessionId: e84f03ff-6fe9-4e09-ab3c-3314aa42e1b5
  modified: 2026-09-11T11:39:14.991Z
---

Box: i9-14900K (8 P-cores cpus 0-15, 16 E-cores cpus 16-31), 125 GB RAM, 2 GB swap, one RTX 4090, Ubuntu 22.04.
vLLM (env `vllm-server`, `WMNavigation/serve_vlm.sh`) is pinned to cpus 0-7 at 0.5 GPU memory; habitat instances
(env `wmnav`) must be pinned off it (cpus 10-31, or E-cores 16-31 when package temp peaks > 95 C).
`intel_pstate/max_perf_pct` cap (80-90) is needed against thermal throttling and is lost on reboot.
Long runs must not live inside the GNOME Terminal scope where Claude Code runs: systemd-oomd killed that whole
scope (incl. the CLI) on 2026-09-11 under memory pressure. Unattended-upgrades once swapped the NVIDIA userspace
mid-run; hold `nvidia-*595*` packages before long sweeps.

**Why:** these limits, not the GPU, bound sweep throughput and caused the only sweep crash so far.

**How to apply:** launch sweeps in their own tmux server / systemd scope with per-instance memory caps, re-apply the
CPU cap after every reboot, and check `nvidia-smi` works before starting vLLM. See [[table2-sweep-resume-state]].
