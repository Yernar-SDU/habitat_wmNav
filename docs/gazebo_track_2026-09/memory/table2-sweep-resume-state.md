---
name: table2-sweep-resume-state
description: "State of the WMNav Table II HM3D v0.2 reproduction sweep (killed by OOM 2026-09-11, 649/1000 done) and the agreed resume plan to implement after the user's reboot"
metadata: 
  node_type: memory
  type: project
  originSessionId: e84f03ff-6fe9-4e09-ab3c-3314aa42e1b5
  modified: 2026-09-11T11:39:03.141Z
---

Sweep `repro-hm3dv2-qwen3b` (Table II row f, HM3D v0.2, 1000 eps, Qwen2.5-VL-3B guided JSON, 6 instances,
`CFG=WMNav_guided bash parallel_1gpu.sh repro-hm3dv2-qwen3b hm3d_v0.2 6 167`) ran 2026-09-10 19:50 to
2026-09-11 09:48 and was killed by systemd-oomd (habitat instances leaked ~1 GB/h each from per-episode
Simulator create/close). 649/1000 episodes done: SR 48.7, SPL 19.3 (paper 72.2 / 33.3). Results in
`logs/ObjectNav_repro-hm3dv2-qwen3b/<i>_of_6/<ep>/df_results.pkl`.

The user asked on 2026-09-11 to save the state, reboot the machine, and "continue where we stopped".
Full post-mortem, numbers and the 6-step resume plan are in `SETUP_NOTES.md`, section
"2026-09-11: sweep killed by OOM at 09:51". Nothing of the plan is implemented yet.

**Why:** the machine needs a reboot (NVIDIA userspace 595.91 vs kernel module 595.84) before vLLM can start,
so implementation was deferred to the next session.

**How to apply:** next session, first verify the reboot happened (`uptime -s`, `nvidia-smi` works), then implement
in order: (1) skip-if-done in `WMNavigation/src/WMNav_env.py` `run_experiment` (mandatory before any relaunch,
else it redoes all 649), (2) simulator reuse across same-scene episodes, (3) memory-capped restart-loop launcher in
its own scope, (4) `log_freq` high / no GIFs, then relaunch with the same NAME and `INSTANCES=6` so episode blocks
match. Hold nvidia packages with apt-mark. See [[wmnav-machine-constraints]].
