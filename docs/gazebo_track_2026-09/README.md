# Gazebo track — research and planning archive (September 2026)

Everything produced while scoping and planning the Habitat → Gazebo transfer study, saved here so nothing depends on
`/tmp` or on a live Claude Code session. Created 2026-09-14 just before the host reboot.

## Where things are

| What | Where |
|---|---|
| Short scoping summary (8 gaps, 7 ranked scopes) | `../../RESEARCH_SCOPES_GAZEBO.md` |
| Detailed execution plan (decisions, architecture, topic contract, conditions C0–C6, 24-week timeline) | `../../GAZEBO_TRACK_PLAN.md` |
| Host setup / verify / HM3D download scripts | `../../gazebo_track/scripts/` |
| Six literature sweeps (verified arXiv IDs) + synthesis draft | `research_sweeps/00_…06_*.md` |
| Page sources of the two published reports (open locally in a browser) | `artifacts/objectnav_beyond_habitat.html`, `artifacts/gazebo_track_plan.html` |
| Readable conversation transcripts | `session/transcript_ec8765fb_research_and_plan.md` (this work), `session/transcript_e84f03ff_wmnav_sweep.md` (parallel WMNav sweep session) |
| Raw Claude Code session logs (JSONL) | `session/session_*_raw.jsonl` |
| Claude Code memory notes (copies) | `memory/` (live copies stay in `~/.claude/projects/-home-ailab-Desktop-habitat-wmNAV-habitat-wmNav/memory/`) |

## Published pages (private to the account; share from the page menu)

- ObjectNav Beyond Habitat (scoping report): https://claude.ai/code/artifact/0f2def84-a5f9-47c1-b144-e0957d974b8b
- Gazebo Track Plan (execution plan): https://claude.ai/code/artifact/898c8f03-d897-4c08-812d-346826382530

## Resuming after the reboot

1. `cd /home/ailab/Desktop/habitat_wmNAV/habitat_wmNav`
2. `claude --resume ec8765fb-e4b4-422c-8de1-e1335190e986` continues this conversation with its context
   (or `claude -c` for the most recent session). Memory notes in `~/.claude/.../memory/` are loaded automatically in any new session.
3. Run `bash gazebo_track/scripts/verify_setup.sh` — every line should print OK.
4. Provide the Matterport token and run `bash gazebo_track/scripts/download_hm3d_glb.sh` (step 4 of the plan).

## Decisions in force (2026-09-14)

Platform: Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic in Docker (host keeps Habitat, WMNav, vLLM).
Anchor: ApexNav `ros2-jazzy` first, WMNav second, VLFM optional. Robot: generic diff-drive matching the Habitat agent.
Models: local only. Deadline: IROS 2027 (assumed 1 March 2027).

## Host changes made 2026-09-14 (by `gazebo_track/scripts/host_setup.sh`)

- 17 NVIDIA 595 packages on `apt-mark hold`; `/etc/apt/apt.conf.d/51nvidia-blacklist` blocks `nvidia-*`/`libnvidia-*` in unattended-upgrades.
- `ailab` added to the `docker` group.
- NVIDIA Container Toolkit 1.20.0 installed; `nvidia` runtime registered in `/etc/docker/daemon.json`.
- `cpu-perf-cap.service` (systemd oneshot) sets `intel_pstate/max_perf_pct=80` at boot.
- Reboot still required to clear the 595.84 kernel module vs 595.91 userspace mismatch.

### Status 2026-09-15 (evening)
- C2 batch on scene 00861 stalled after episode 5: CycloneDDS large-image subscriptions in the bridge died silently (RGB first,
  at episode 3, then depth after episode 5). Episodes 3–5 of `logs/gz/c2_gt_00861` are quarantined in `invalid_stale_rgb/`.
  Fixes (bridge watchdog + rgb/depth skew guard, evaluator InfraFailure exit 3, orchestrator restart loop and SLOT parallelism,
  host sysctl + CYCLONEDDS_URI buffers, validity filters in aggregate.py/pair.py) are described in `SETUP_NOTES.md` (2026-09-15
  evening entries) and the risk table of `GAZEBO_TRACK_PLAN.md` §10.
- Running: slot 0 = C2 baseline (eps 3,4,5,7–27), slot 2 = collision-model variant `c2b_c20_fullcol_00861` (eps 3,4,5).
- Night of 14→15 Sep: two protocol changes recorded in `GAZEBO_TRACK_PLAN.md` §6 ("Protocol amendments"): (1) repeats are
  mandatory for every Gazebo condition (run-to-run divergence of the real-time planner); (2) the discrete executor uses
  progress-based blocking with attitude/height hold and return-to-start release (`block_mode=progress`); the original
  abort-on-contact executor is an ablation only. Tools: `gazebo_track/scripts/replay_jam.py`, `gazebo_track/analysis/repeats.py`.
  Runs: `logs/gz/c2_gt_00861` (contact mode, reference), `c2rep2_gt_00861` (contact repeat, eps 3–5), `c2b_c20_fullcol_00861`
  (contact, collision variant, eps 3–5), `c2p_gt_00861` (progress mode, all 28), `c2p_rep2_gt_00861` (progress repeat, queued).
  E-B at failure poses: `logs/eb/00861_falsestops`.
- 15 Sep 2026, 05:2x (end of the night shift): perception blackouts root-caused to ApexNav's non-thread-safe VLM Flask servers
  (GroundingDINO `self.poss`, SAM predictor state) under two concurrent slots + shared client lock files; fixed with
  `threaded=False` servers and per-slot lock dirs (`APEXNAV_LOCKDIR`), CycloneDDS pinned to loopback. Progress-mode C2 on
  scene 00861: `c2p_gt_00861` SR 92.6 % / SPL 45.5 (27 valid), repeat `c2p_rep2_gt_00861` ~91 % / 51 (in progress); Habitat
  C0 85.7 / 44.4; contact-mode executor 53.6 / 29.8. Final tables: `logs/gz/SUMMARY_00861.md` (written by the finisher).
  Full chronology in `SETUP_NOTES.md` (entries dated 2026-09-15, 22:xx → 05:xx).
- Final (15 Sep 2026 05:47): scene 00861, 28 episodes, all valid — contact-mode executor 53.6 / 29.8; progress-mode 92.9 / 45.6
  and repeat 92.9 / 51.0 (24/28 agreement); Habitat C0 85.7 / 44.4. Tables in `logs/gz/SUMMARY_00861.md`; next steps in
  `GAZEBO_TRACK_PLAN.md` §11b.
