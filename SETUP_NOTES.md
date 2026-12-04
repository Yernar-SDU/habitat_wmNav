# WMNav setup notes (this machine)

Companion to `wmnav_plan.md`. Records what was actually done, what differs from the plan, and how to run things.
Last updated: 2026-09-08 (moved to the Ubuntu 22.04 partition, user `ailab`).

## 2026-09-08: moved to Ubuntu 22.04 (same machine)

After the two freezes on 2026-09-06 (see `FREEZE_TEST_PLAN.md`) the project now runs from the 22.04 partition
(`/dev/nvme0n1p2`, kernel 6.8.0-101, driver 595.84, microcode 0x133) as user `ailab`:
`/home/ailab/Desktop/habitat_wmNAV/habitat_wmNav`. Everything below that mentions `/home/yernar/...` is historical.
What changed on the move:

- `.env` `DATASET_ROOT`/`LOG_DIR` re-pointed; `serve_vlm.sh` and `parallel_1gpu.sh` now derive their paths from
  their own location (`ROOT_DIR`, `HF_HOME`, `CONDA_PATH`) so no user-specific paths remain in scripts.
- `serve_vlm.sh` applies the CPU-burst mitigations from `FREEZE_TEST_PLAN.md` §6.4
  (`TORCHINDUCTOR_COMPILE_THREADS=1`, `OMP_NUM_THREADS=4`, `taskset -c 0-7`).
- The smoke-scene symlinks (`data/hm3d_v0.2/val/00861-...`, `data_smoke/hm3d_v0.2/val/00861-...`,
  `data/_hm3d_example/scene_datasets/hm3d`) are relative now; they used to be absolute `/home/yernar` links.
- `hf_cache/` (7.1 GB Qwen weights) is not in git; copy it from the old partition
  (`sudo mount -o ro /dev/nvme0n1p3 /mnt/u20; cp -r /mnt/u20/home/yernar/Desktop/habitat_wmNav/hf_cache .`)
  or re-download with `HF_HOME=$PWD/hf_cache huggingface-cli download Qwen/Qwen2.5-VL-3B-Instruct`.
- New `scripts/check_scenes.py`: verifies every scene referenced by the episode files exists under `DATASET_ROOT`
  (mirrors `WMNav_env.py:_initialize_episode`). Run it after each dataset download.
- Two opt-in fixes for the Qwen2.5-VL-3B format failures recorded under "Phase 1 gate" below, both **off by default**
  so the Gemini reproduction uses the paper's prompts unchanged:
  - `agent_cfg.prompt_fixes: true` sends `{'action': ...}` with single braces (upstream sends a literal `{{...}}`
    because the line is not an f-string) and drops the bedroom-specific answer example from the PredictVLM prompt
    (the 3B model copied it verbatim, zeroing the curiosity map).
  - `vlm_cfg.model_kwargs.guided_json: true` (QwenVLM only) asks vLLM for schema-constrained decoding per role via
    `extra_body={"guided_json": ...}`; schemas live in `WMNavAgent._response_schema`. `_eval_response` now tries
    strict `json.loads` before the legacy parser.
- `details.txt` is now written on `_ERROR` steps too, so failed raw VLM responses are kept.
- `openai` added to `requirements.txt`.
- Local changes are tracked in this repo's git history from here on; `WMNavigation_local_changes.patch` reflects the
  2026-09-06 state relative to upstream and is kept for reference only.

## Layout

```
habitat_wmNav/
├── wmnav_plan.md            # research plan
├── SETUP_NOTES.md           # this file
├── WMNavigation/            # upstream repo (github.com/B0B8K1ng/WMNavigation), .env edited for this machine
│   └── parallel_1gpu.sh     # 1-GPU rewrite of parallel.sh
├── data/                    # DATASET_ROOT (see .env)
│   ├── objectnav_hm3d_v1/val   2000 eps, 20 scenes, 6 cats   (downloaded)
│   ├── objectnav_hm3d_v2/val   1000 eps, 36 scenes, 6 cats   (downloaded)
│   ├── objectnav_mp3d/val      2195 eps, 11 scenes, 21 cats  (downloaded)
│   ├── hm3d_v0.2/  annotated scene config in place; val/ has only 00861-GLAQ4DNUx5U (credential-free example)
│   ├── hm3d_v0.1/  empty, awaiting Matterport credentials
│   ├── mp3d/       empty, awaiting MP3D EULA
│   ├── _zips/      episode dataset zips
│   └── _hm3d_example/  habitat downloader output (hm3d_example pack)
├── data_smoke/              # 1-scene DATASET_ROOT for end-to-end tests (28 real v0.2 val episodes)
└── logs/                    # LOG_DIR
```

## Environments

| env | python | purpose | key packages |
|---|---|---|---|
| `wmnav` | 3.9.23 | simulator + agent | habitat-sim 0.3.1 (headless, bullet), torch 2.2.2+cu121, openai, tmux 3.7 (conda, no sudo needed) |
| `vllm-server` | 3.10 | local Qwen VLM server | vllm 0.8.5, accelerate, qwen-vl-utils |

Machine: Ubuntu 20.04.6, glibc 2.31, driver 535.230 (CUDA 12.2 runtime OK for both envs), RTX 4090 24 GB, 32 threads, 125 GB RAM, ~610 GB free on `/`.
The plan asked for driver 550; 535 works for everything installed here, so it was left alone.

## Corrections to the plan / README discovered from the code

1. Episode dataset directories are `objectnav_hm3d_v1`, `objectnav_hm3d_v2`, `objectnav_mp3d` (code in `src/WMNav_env.py:_initialize_experiment`), NOT `objectnav_hm3d_v0.1/v0.2` as the README tree shows.
2. HM3D **v1** episodes also reference `*.basis.glb` scene files (e.g. `hm3d/val/00877-4ok3usBNeis/4ok3usBNeis.basis.glb`). So download the *habitat* (basis-compressed) variant for both v0.1 and v0.2, not the raw `glb` variant. Plan §4.5 saying v0.1 uses plain `*.glb` is wrong.
3. `d_thres` ambiguity resolved: `env_cfg.success_threshold: 1.0` in `config/WMNav.yaml`, applied as `distance_to_goal < 1.0`. Separately, the agent has an internal `_stopping_module(threshold_dist=0.8)` that fires when the agent is within 0.8 m of the *VLM-estimated* goal position; that is the real "StopFlag".
4. Camera pitch is `-0.25` rad = -14.3 degrees. Confirmed.
5. The code instantiates **four** VLM objects, not three: `ActionVLM` (ReasonVLM in the paper, gets the system prompt), `PlanVLM`, `PredictVLM`, `GoalVLM` (goal-approaching locator). All four come from the single `vlm_cfg.model_cls/model_kwargs` in `WMNavAgent._initialize_vlms`. Heterogeneous role assignment (plan §6.2) is a change in that one method plus per-role config keys.
6. TAP commit point for plan §6.1: `WMNavAgent._choose_action`. When `obs['goal_flag']` is true, `GoalVLM` is asked for an arrow number; any non-zero answer immediately replaces the action set with the dense goal proposals (`a_final = a_goal`) and appends the estimated goal position. There is no confirmation across steps. That is where k-of-n / log-odds gating goes.
7. `openai` is imported by `src/api.py` but is missing from `requirements.txt`; installed manually.
8. Upstream `parallel.sh` has a bug: it curls `http://localhost:${port}/terminate` with lowercase `port` (undefined). Fixed in `parallel_1gpu.sh`.
9. Both `GeminiVLM` and `QwenVLM` already use `temperature=0, top_p=1, max_tokens=500` and read the same two env vars `GEMINI_BASE_URL` / `GEMINI_API_KEY`.
10. `scripts/main.py` seeds with `set_seed(48)`; the only randomness inside the agent is the fallback `np.random.randint(0, 12)` direction when the PredictVLM response fails to parse.

## Running

```bash
# 1. VLM server (terminal A). Wrapper sets HF_HOME and the flags from plan §4.4.
bash WMNavigation/serve_vlm.sh                 # Qwen2.5-VL-3B, gpu-memory-utilization 0.45

# 2. One episode on the smoke scene (terminal B)
conda activate wmnav && cd ~/Desktop/habitat_wmNav/WMNavigation
DATASET_ROOT=~/Desktop/habitat_wmNav/data_smoke/ python scripts/main.py --dataset hm3d_v0.2 -ne 1 --name smoke
# output: logs/ObjectNav_smoke/0_of_1/<episode>/  (per-step PNGs, df_results.pkl, gif)

# 3. Full parallel sweep once val scenes are in data/
bash parallel_1gpu.sh repro-hm3dv2 hm3d_v0.2 10 100
```

`load_dotenv()` does not override variables already in the environment, so `DATASET_ROOT=... python ...` on the command line wins over `.env`.

## Phase 1 gate: PASSED (2026-09-06)

One real HM3D v0.2 val episode (scene 00861, goal `toilet`, geodesic 14.8 m) ran end to end with `QwenVLM` / Qwen2.5-VL-3B via vLLM.
Output in `logs/ObjectNav_smoke/0_of_1/0_861/`: 25 `stepN/` folders (annotated RGB, panorama, CVM, nav map), `df_results.pkl`, `animation.gif`, `animation_cvalue_map.gif`, `animation_nav_map.gif`.

| metric | value |
|---|---|
| steps taken | 25 of 40 |
| wall clock | 5 min 7 s (about 13 s/step, single instance, cold server) |
| VLM calls | 75 (3 per step; GoalVLM adds a 4th only when GoalFlag fires) |
| outcome | `fp`: agent called stop at 3.77 m from goal (needs < 1.0 m) |
| action-parse failures | 10 of 25 steps (`success=0`, fell back to `default_action`) |

The parse failures are a Qwen2.5-VL-3B quality issue: it returned things like `{'action': 'go_to_location_1'}` instead of an integer. Expect this to depress the Phase 4 local-3B baseline. Cheap fixes to try before Phase 4: vLLM guided/JSON-schema decoding (`extra_body={"guided_json": ...}` in `src/api.py`), or a stricter one-line format instruction. Note `details.txt` is written empty on `_ERROR` steps, so the raw failed response is only in the console log.

`config/WMNav.yaml` is currently switched to `model_cls: QwenVLM`, `model: Qwen/Qwen2.5-VL-3B-Instruct`. Switch back to `GeminiVLM` / `gemini-2.0-flash` for Phase 2.

### vLLM fixes that were needed (already baked into `serve_vlm.sh`)
- `pip install vllm==0.8.5` pulled `transformers 5.16`, which breaks Qwen2.5-VL config parsing (`rope_type=default` vs `type=mrope`). Pinned `transformers==4.51.3` in the `vllm-server` env.
- At `--gpu-memory-utilization 0.45` with `--limit-mm-per-prompt image=5` the engine died with "No available memory for the cache blocks": profiling reserves activation memory for 5 max-resolution images. WMNav sends exactly one image per call (`encode_image(image[0])`), so `image=1`, `--max-num-seqs 16`, `--max-model-len 8192`, utilization 0.5 works. Server uses about 11 GB.
- Resulting KV cache is only 12.4k tokens (1.5 concurrent 8k requests). The panorama prompt is about 2.5k visual tokens, so for 10 parallel instances drop `--max-model-len` to 4096 and/or raise utilization to 0.6; measure with `htop` + `nvidia-smi` as in plan §5.3.
- Server log: `logs/vllm_server.log`. Stop with `pkill -f "vllm serve"`.

## Blocked on the user

- ~~HM3D val scenes~~ DONE 2026-09-10, see the section at the end of this file.
  `python -m habitat_sim.utils.datasets_download --username <u> --password <p> --uids hm3d_val_v0.1 hm3d_val_v0.2 --data-path data/_hm3d_dl`
  and move/symlink `.../hm3d-0.1/hm3d/val/*` into `data/hm3d_v0.1/val/` and `.../hm3d-0.2/hm3d/val/*` into `data/hm3d_v0.2/val/`.
- MP3D: EULA form, then `python2.7 download_mp.py --task habitat -o data/_mp3d_dl` (python2 is present at /usr/bin/python2).
- Gemini API key for the reference reproduction (Phase 2). Set in `WMNavigation/.env`.
- Model weights live in `habitat_wmNav/hf_cache` (`HF_HOME`), because `~/.cache/huggingface/hub/.locks` is root-owned and unwritable.
- `sudo` needs a password, so nothing system-level (apt, driver) was touched. tmux came from conda instead.

## 2026-09-10: hardware retest passed; Qwen-3B fix A/B on the smoke episode

**Hardware.** BIOS F8a flashed, RAPL PL1 = PL2 = 253 W. stress-ng Test A (30 min) and Test B (20 min, the one
that crashed the machine on Sep 8) both passed: max 90 C / 93 C, zero MCE or lockup lines. Details in
`logs/hwtest_2026-09-10/summary.txt`. The machine is considered stable; keep `rasdaemon` running.

**vLLM.** `serve_vlm.sh` at utilization 0.5 now fails at startup ("0.05 GiB KV cache available, 0.28 needed"):
the desktop holds ~0.66 GB on driver 595 and the profiling pass reserves more than it did on 20.04. Run it with
`bash WMNavigation/serve_vlm.sh Qwen/Qwen2.5-VL-3B-Instruct 0.6`: 11.7 GB used, KV cache 67k tokens
(8 concurrent 8k requests, far more than the 12.4k noted on Sep 6). Log: `logs/vllm_server_2026-09-10.log`.

**A/B of the two opt-in fixes**, one episode each, scene 00861 / toilet / seed 48, same server. Configs are
`config/WMNav_{guided,prompt,fixes}.yaml` (copies of `WMNav.yaml` with the flags flipped); runner
`logs/run_smoke.sh <config> <name>`; analysis `logs/analyze_smoke.py <run dirs>`.

| config | action parse failures | steps | stop dist | PredictVLM steps with all-zero scores | non-zero scores that are verbatim copies of the prompt example |
|---|---|---|---|---|---|
| paper prompts (baseline, Sep 6) | 9 / 25 | 25 | 3.77 m (fp) | 5 / 16 parsed | 11 / 11 |
| `guided_json` only | 0 / 19 | 19 | 2.76 m (fp) | 8 / 19 | 11 / 11 |
| `prompt_fixes` only | 21 / 40 | 40 (max_steps) | 1.95 m | 37 / 40 | 0 / 3 |
| both | 0 / 17 | 17 | 1.47 m (fp) | 16 / 17 | 0 / 1 |

Findings:
1. `guided_json: true` removes action-parse failures completely (0 in 36 steps over two runs) and costs nothing.
   Use it for every QwenVLM run. `_eval_response` handles the strict-JSON output.
2. Qwen2.5-VL-3B **cannot do the PredictVLM role** with either prompt. With the paper's bedroom example present,
   every non-zero direction score is the example copied verbatim ("Dead end with a recliner", "Dining area...")
   regardless of the image, so the curiosity map was noise in the Sep 6 baseline too. With the example removed
   (`prompt_fixes`), the model collapses to all-zero scores, except one genuinely reasoned step when the toilet was
   in view (`smoke_fixes/step9`: 90 -> 10, 150 -> 8, ...). The panorama itself is unambiguous (open doorway at 90,
   hallway at 270 in `smoke_fixes/step3/panoramic.png`), so this is model capacity, not input quality.
3. `prompt_fixes` without guided decoding made action parsing worse (21/40). Do not enable it alone.
4. Stop-distance differences (3.77 / 2.76 / 1.95 / 1.47 m) are single-episode noise; do not read them as a ranking.

Consequences for the plan: the Phase 4 local-3B baseline should run with `guided_json: true, prompt_fixes: false`
(the honest reading is "3B navigates on ActionVLM alone"). For plan §6.2 (heterogeneous roles) the first experiment
is now obvious: keep 3B for Action/Plan/Goal and give PredictVLM a stronger model (Qwen2.5-VL-7B, or Gemini), and
measure whether a real curiosity map changes SR/SPL. A goal-neutral answer example is a cheaper thing to try first.
`prompt_fixes` should probably be split into two flags (single-brace action format vs. drop-example) before that.

## 2026-09-10 (later): HM3D val scenes installed

Matterport approval received. The downloader authenticates with an **API token** (Token ID as `--username`,
Token Secret as `--password`, created at https://my.matterport.com/settings/account/devtools), not the account
password. The uids named earlier in this file (`hm3d_val_v0.1/v0.2`) do not exist in habitat-sim 0.3.1; the
correct ones are:

```bash
python -m habitat_sim.utils.datasets_download --username <TOKEN_ID> --password <TOKEN_SECRET> \
  --uids hm3d_val_habitat_v0.2 hm3d_val_configs_v0.2 hm3d_val_habitat_v0.1 hm3d_val_configs_v0.1 \
  --data-path data/_hm3d_dl          # 6.6 GB total, ~8 MB/s here
```

Result: `data/_hm3d_dl/versioned_data/hm3d-0.{1,2}/hm3d/val/` with 100 scenes each (`*.basis.glb` + `*.basis.navmesh`,
no semantic files; WMNav does not use semantics). Wiring into the WMNav tree:
- `data/hm3d_v0.{1,2}/val/<scene>` are relative symlinks into `_hm3d_dl` (all 100 per version; the old 00861 link
  to the example package was replaced).
- `data/hm3d_v0.{1,2}/hm3d_annotated_basis.scene_dataset_config.json` is the downloaded
  `hm3d_val_basis.scene_dataset_config.json` with its globs prefixed `val/` (the file must sit one level above `val/`
  because `WMNav_env.py` loads it from the version root). The previous v0.2 config, which came from the example
  package and only listed example/minival/test globs, is kept as `*.example.bak`.
- `scripts/check_scenes.py`: hm3d_v0.2 36/36 scenes, 1000/1000 episodes runnable; hm3d_v0.1 20/20 scenes,
  2000/2000 episodes. MP3D still 0/11 (EULA pending).
- `data_smoke/` is untouched and still points at the example copy of 00861.

`logs/run_full1.sh` runs one episode from the full v0.2 val set (`--config WMNav_guided`), used as the load test.

### Upstream bug found on the first full-val episode (scene 00877, bed)

`WMNavAgent._get_goal_position` loops over the goal arrows looking for the number GoalVLM returned and uses
`r, theta` after the loop. If the number is not one of the drawn arrows (GoalVLM said 7 at step 9 when fewer
arrows existed), `r` is unbound and the step raises. The raise happens *before* the `called_stopping` branch in
`_choose_action`, so once the model has called stop, every following step crashes the same way and the episode
runs to `max_steps` with nothing recorded (`df_results.pkl` froze at step 8, `finish_status` stayed `running`).
This affects GeminiVLM runs too, i.e. the paper's reported numbers may include such episodes as failures.

Fix (in `src/WMNav_agent.py`): `_goal_module` now discards a number that is not 0 and not in `a_goal.values()`
(logged as a warning, treated like a parse failure), and `_response_schema('goal', num_actions=len(a_goal))`
caps the guided-decoding integer at the number of arrows actually drawn. Validation: rerun as
`logs/ObjectNav_fullval_1ep_fix/` (see `logs/fullval_1ep_fix_run.log`).
Validation result: same episode re-run terminates correctly at step 10, `finish_status=success`, 0.25 m from the
bed, 0 parse failures. The warning fired exactly once, at the stop step, and shows the real trigger: `a_goal` was
an **empty dict** (no goal arrows could be projected) yet `_goal_module` was still called and the model answered 1.
With zero arrows the schema cap is not applied (`num_actions=0`), so the guard is what saves it. Cheap follow-up:
skip the GoalVLM call entirely when `a_goal` is empty (saves one VLM call per such step).

This was the first episode from the full HM3D v0.2 val set on this machine, so the multi-scene pipeline is proven
end to end with Qwen2.5-VL-3B + guided JSON. The `SSD Load Failure ... .basis.scn` line at scene load is habitat
looking for semantic annotations the val package does not ship; WMNav does not use them, ignore it.

## 2026-09-10 (evening): Gemini key, Table II sweep started with local Qwen-3B

**Gemini.** Key provided by the user and stored in `WMNavigation/.env.gemini` (gitignored; `.env` itself is tracked in
git, do not put keys there). The key authenticates, but two problems:
1. `gemini-2.0-flash` (the plan's Phase 2 model) is retired (404). Available: gemini-2.5-flash / 2.5-pro /
   2.5-flash-lite, gemini-3.x previews. Closest replacement: **gemini-2.5-flash**. It thinks by default and bills
   thoughts as output at $2.50/M, so `GeminiVLM` now accepts `reasoning_effort` (config `WMNav_gemini.yaml` sets
   `none`) and knows the 2.5 prices. Not yet verified against the API because of (2).
2. The Google project is **over its monthly spending cap**: every request returns 429. Raise it at
   https://ai.studio/spend. Until then no Gemini run is possible.
When the cap is raised: `set -a; source WMNavigation/.env.gemini; set +a` in the shell, then one smoke episode with
`--config WMNav_gemini` to check thinking is really off (`usage.completion_tokens` should be ~100-300 per call) and
to measure cost per episode before the 1000-episode sweep (rough estimate 120-160k calls; at ~2k input tokens/call
that is $60-100 input plus output, if thinking is off).

**Sweep started 2026-09-10 ~19:55: Table II row f (full method), HM3D v0.2, 1000 episodes, Qwen2.5-VL-3B + guided JSON.**
```bash
cd WMNavigation && CFG=WMNav_guided bash parallel_1gpu.sh repro-hm3dv2-qwen3b hm3d_v0.2 6 167
```
`parallel_1gpu.sh` now takes `CFG=` from the environment and runs the aggregator with `WANDB_MODE=offline` (no
wandb login on this machine). 6 tmux sessions `ObjectNav_repro-hm3dv2-qwen3b_<i>/6` + `aggregator_repro-hm3dv2-qwen3b`;
launcher log `logs/sweep_qwen3b.log`; results `logs/ObjectNav_repro-hm3dv2-qwen3b/<i>_of_6/`; per-instance text logs
`logs/ObjectNav_repro-hm3dv2-qwen3b/<i>_of_6.txt`. ~40 MB of PNG/GIF per episode (log_freq 1) -> ~40 GB total.
Expected ~3.5 min/episode/instance -> roughly 10 h. Stop with `tmux kill-server` (also kills the aggregator).
Expect SR well below the paper's 72.2: the 3B PredictVLM produces no real curiosity signal (see the A/B above).

**Thermal note, 20:07.** With 6 instances the package reached 95-97 C with active PROCHOT throttling (~70 package
throttle events/s), driven by P-cores 4-7 (coretemp labels Core 16/20/24/28 = core_id 16-28 = cpus 8-15, at 91-97 C and 5.3 GHz), the
P-cores vLLM does not use (it is pinned to cpus 0-7), where the habitat instances landed. E-cores are core_id 32-47 = cpus 16-31. Instances 4 and 5 were paused with `kill -STOP` (pids in
`logs/sweep_paused_pids.txt`) to drop the load to 4 instances; resume with `kill -CONT <pid>` once the other four
finish or once single-core boost is capped. Cap that costs nothing for this VLM-bound workload (needs sudo):
`echo 90 > /sys/devices/system/cpu/intel_pstate/max_perf_pct` (~5.1 GHz max; 100 restores). Not persistent across
reboots; a udev/systemd unit or `intel_pstate` kernel param would be. 20:20: cap lowered to 85 and all six main.py processes pinned with `taskset -a -pc 10-31` (off the hottest P-core,
cpus 8-9). Stress tests A/B never exceeded 93 C because
they load all cores evenly; this workload is bursty and per-core, i.e. closer to the regime that crashed the old BIOS.
20:15: cap applied (`intel_pstate/max_perf_pct = 90`), instances 4 and 5 resumed, sweep back to 6 instances.
`ras-mc-ctl --errors` run for the first time on this install: no Memory / PCIe AER / Extlog / MCE errors, which also
closes the last open item of the hardware retest. The cap is not persistent; if it proves necessary, add a systemd
oneshot (`ExecStart=/bin/sh -c 'echo 90 > /sys/devices/system/cpu/intel_pstate/max_perf_pct'`) or accept the reset.
**Sep 11, 04:30.** Even with `max_perf_pct 80` and habitat pinned to cpus 10-31, the package showed burst peaks of
95-97 C every 30-60 min and one 100 C sample (sustained level 81-93 C, throttling low, rate ~46 episodes/h). Since
100 C is where the old BIOS crashed, all six main.py processes were re-pinned to the E-cores only
(`taskset -a -pc 16-31`), leaving P-cores 4-7 idle. 443/1000 episodes done at that point. If the episode rate drops
by more than ~25 % from this, revert to `10-31` and pause two instances instead.
**Sep 11, 06:48: unattended-upgrades replaced the NVIDIA userspace (595.84 -> 595.91.07) mid-sweep** while the
loaded kernel module is still 595.84 (`/sys/module/nvidia/version`). Running processes (vLLM, six habitat instances)
are unaffected and the sweep continues, but `nvidia-smi` fails with "Driver/library version mismatch" and **no new
CUDA process can start until a reboot** (a vLLM restart would fail). Reboot after the sweep finishes, before any new
GPU work. To prevent a repeat during long runs either `sudo apt-mark hold 'nvidia-*595*' 'libnvidia-*595*'` or add
`"nvidia-";` to `Unattended-Upgrade::Package-Blacklist` in `/etc/apt/apt.conf.d/50unattended-upgrades`.
Also note: `intel_pstate/max_perf_pct=80` and the E-core pinning are lost at that reboot.

## 2026-09-11: sweep killed by OOM at 09:51 — status and resume plan

**Sweep `repro-hm3dv2-qwen3b` (Table II row f, HM3D v0.2, Qwen2.5-VL-3B guided JSON) is dead: 649/1000 episodes done.**
Ran 2026-09-10 19:50 → 2026-09-11 09:48. Nothing is running (no tmux server, no habitat, no vLLM).

Cause: the six habitat instances leaked ~1 GB/h each (15–18.5 GB RSS each, 100 GB total at the end, 125 GB box,
2 GB swap full). Kernel OOM killed Firefox tabs at 09:48/09:49, then at 09:51 `systemd-oomd` killed the whole
GNOME Terminal scope (232 processes: Claude Code CLI, tmux server, 6 instances, aggregator, vLLM). The leak is the
per-episode `habitat_sim.Simulator` create/close in `WMNav_env._initialize_episode` (habitat-sim 0.3.1 does not free
everything on `close()`; ~110 recreations per instance although each instance only visits 5–6 scenes).

Results so far (649 eps, metric = `goal_reached`/`spl` from `df_results.pkl`, as the aggregator computes them):
SR **48.7** (paper 72.2), SPL **19.3** (paper 33.3), SPL of successes 39.7. finish_status: 316 success, 186 fp
(false stop), 147 max_steps. Per-instance SR 41.7–59.8. Mean 20.2 steps/ep (15.9 success, 24.2 failure).
Done episode index ranges: 0–112, 167–260, 334–440, 501–615, 668–790, 835–931 (instance blocks of 167).
Aggregation script: load the last row of every `logs/ObjectNav_repro-hm3dv2-qwen3b/<i>_of_6/<ep>/df_results.pkl`.

Timing (from instance logs / vLLM log): median 20 s/step, ~3 VLM calls/step (39.6k chat completions), 7.1 min/episode
per instance of which GIF encoding 0.4 min (6 %). Throughput 51 ep/h with 6 instances on cpus 10–31, 39 ep/h after
the 04:31 E-core-only pinning. vLLM was idle or serving 1 request in 75 % of samples → GPU is not the bottleneck;
more instances scale ~linearly until CPU heat / RAM.

Also still open: NVIDIA userspace 595.91.07 vs loaded kernel module 595.84 (unattended-upgrade 06:48) → no CUDA
process can start until reboot.

### Resume plan (agreed 2026-09-11 16:40, not yet implemented — code changes start after the reboot)
1. Reboot. Then `sudo apt-mark hold 'nvidia-*595*' 'libnvidia-*595*'` (or blacklist `nvidia-` in
   `/etc/apt/apt.conf.d/50unattended-upgrades`). Re-apply `intel_pstate/max_perf_pct` (80) and make it a systemd oneshot.
2. `src/WMNav_env.py` `run_experiment`: skip an episode if its `df_results.pkl` already exists (keeps the 649 done,
   makes the sweep restartable). **Mandatory before any relaunch — the loop otherwise redoes and overwrites everything.**
3. `src/WMNav_env.py` `_initialize_episode` / `simWrapper.py`: reuse the Simulator while `scene_path` is unchanged
   (reconfigure or reset agent state only), recreate on scene change. Removes the leak and the per-episode scene load.
4. Launcher: run each instance in a restart loop with a memory cap (e.g. `systemd-run --user --scope -p MemoryMax=12G`),
   so a runaway instance dies alone and resumes on the next unfinished episode.
5. Start the sweep in its own scope / tmux server, not inside the GNOME Terminal scope where Claude Code runs; close
   Firefox during the run.
6. Speed: set `log_freq` high / disable GIF creation for the sweep (only `df_results.pkl` feeds Table II); run 8
   instances pinned to cpus 10–31 with the cap, fall back to E-cores (16–31) if package temp peaks > 95 C.
   Do NOT change prompts / JSON schema (would no longer be a Table II reproduction).
   Expected for the remaining 351 episodes: ~6 h with 6 instances, ~4–5 h with 8.
Relaunch command stays: `cd WMNavigation && CFG=WMNav_guided bash parallel_1gpu.sh repro-hm3dv2-qwen3b hm3d_v0.2 6 167`
(same NAME so results land in the same directory; `INSTANCES` must stay 6 so the episode blocks match; more parallelism
must come from a second launcher pass or per-block sub-instances, to be decided when implementing step 2).

## 2026-09-14: Gazebo track started — host prepared, reboot pending

Scoping and planning for the Habitat → Gazebo transfer study are in `RESEARCH_SCOPES_GAZEBO.md`, `GAZEBO_TRACK_PLAN.md`
and the archive `docs/gazebo_track_2026-09/` (research sweeps, page sources, conversation transcripts, memory copies).
Host changes made today via `gazebo_track/scripts/host_setup.sh` (run with sudo):
- resume-plan item 1 done except the reboot: 17 `nvidia-*595*`/`libnvidia-*595*` packages held, unattended-upgrades
  blacklist drop-in `/etc/apt/apt.conf.d/51nvidia-blacklist`;
- `ailab` added to group `docker`; NVIDIA Container Toolkit 1.20.0 installed and registered (`/etc/docker/daemon.json`);
- `cpu-perf-cap.service` makes `intel_pstate/max_perf_pct=80` persistent (replaces the manual echo).
After the reboot: `bash gazebo_track/scripts/verify_setup.sh`, then `bash gazebo_track/scripts/download_hm3d_glb.sh`
with the Matterport token (needs `hm3d_val_glb_v0.2`, the uncompressed-texture pack; the `.basis.glb` files on disk
cannot be converted for Gazebo).
- 2026-09-14 20:20: `hm3d_val_glb_v0.2` (4.0 GB, 100 scenes, plain `.glb` with embedded JPEG textures) and `hm3d_example_glb`
  (3 scenes) downloaded into `data/_hm3d_dl/versioned_data/hm3d-0.2/hm3d/{val,example}/`, next to the existing
  `.basis.glb`/`.navmesh` files; the `data/hm3d_v0.2/val/*` symlinks therefore expose both variants. These are the
  converter inputs for `gazebo_track/hm3d2gz`. `data/_hm3d_dl` is now 11 GB.
- 2026-09-14 20:30–20:50 (post-reboot): `verify_setup.sh` all OK (driver 595.91.07 kernel == userspace; nvidia runtime; GPU
  visible in a container). `docker pull` initially failed with "unauthorized" because `~/.docker/config.json` held a stale
  Docker Hub login (user `sultanmukashev`); backed up to `~/.docker/config.json.bak-2026-09-14` and ran `docker logout`.
  Pulled `osrf/ros:jazzy-desktop-full` and `ros:jazzy-ros-base`. Jazzy apt has everything needed: ros-gz 1.0.24 (Harmonic),
  rosbridge-server 2.7.1, slam-toolbox 2.8.5, cv-bridge, pcl-conversions, message-filters, tf-transformations, armadillo, ompl.
- Architecture decision forced by packaging: `habitat-sim` conda builds exist only for Python 3.9 (0.2.5–0.3.3, aihabitat
  channel), while Jazzy's `rclpy` is Python 3.12. ApexNav's `ros2-jazzy` branch imports both in one process, which cannot
  work with stock packages. Resolution: the container (`gazebo_track/docker/Dockerfile.ros2-jazzy`) holds only the ROS 2 side
  (C++ planner, Gazebo Harmonic, rosbridge, our rclpy nodes); ApexNav's Python, Habitat and the VLM servers run on the host
  in conda env `apexnav` (py3.9, `scripts/setup_apexnav_host_env.sh`) and reach ROS 2 through rosbridge (`ws://localhost:9090`)
  via a small rclpy-compatible shim (`gazebo_track/ros2shim`). WMNav's agent will use the same shim later.
- Model weights (GroundingDINO 694 MB, YOLOv7-e6e 304 MB, MobileSAM 41 MB) in `gazebo_track/third_party/ApexNav/data/`.
- Host conda env `gztools` (py3.11: trimesh, pygltflib, open3d) for `gazebo_track/hm3d2gz/convert_scene.py`.
- 2026-09-14 22:10 **Gate G0 passed**: `run_habitat_eval.sh hm3dv2 test_epi_num=0` (ApexNav's own `habitat_evaluation.py`,
  unmodified, Python 3.9 on the host) drove the ROS 2 `exploration_manager` in container `planner1` via rosbridge :9091 and the
  `ros2shim`; episode 0 (HM3D v0.2 val) ended in success in <100 s. Blocker found and fixed on the way: autobahn's pure-Python
  websocket XOR masking saturated the reactor thread at ~3 MB per 0.25 s of image frames, starving incoming messages — installing
  `wsaccel` (C masker) fixed it. Also: the host shell's ROS 2 Humble env must be stripped (PYTHONPATH etc.) before running the
  py3.9 code; `tf_transformations` is provided by `ros2shim/shadow/tf_transformations.py` (transforms3d-based).
- 2026-09-14 22:22 **Metric parity established**: habitat-lab's `distance_to_goal` at reset (ObjectNav config, agent radius 0.18 /
  height 0.88, navmesh recomputed by habitat-lab, navigable area 101.9 m²) equals our geodesic service on the navmesh from
  `hm3d2gz/recompute_navmesh.py` to 3 decimals on three GLAQ4DNUx5U episodes (10.698 / 9.493 / 3.171 m). The episode file's
  `info.geodesic_distance` can differ (14.849 for the toilet episode) — that is a dataset-generation artifact; habitat-lab's
  SPL uses that field as the reference length, and so does `objectnav_evaluator`. Success in Gazebo therefore uses exactly
  Habitat's geodesic criterion.
- Gazebo smoke run (ApexNav, scene 00861, episode index 2 "bed"): first attempt lost the single trigger (planner stayed in
  WAIT_TRIGGER); evaluator now re-sends the trigger every second until the first action arrives (as habitat_evaluation.py
  does). Second attempt runs: planner init scan executing at ~1.8 s/step with perception sync.
- 2026-09-14 22:29 **Gate G2 passed**: first full ApexNav ObjectNav episode in Gazebo with real perception (scene 00861, episode
  index 2, "bed", GT pose, discrete protocol, sync perception): success, SPL 0.756, DTG 0.05 m, 58 steps (17 forward, 38 turns,
  look down/up, stop), 4.2 m path, 0 collisions, 105 s wall time (~1.8 s/step incl. perception). Result JSON:
  `logs/gz/gz_smoke/00861-GLAQ4DNUx5U/ep_002_id2_bed.json`; aggregate with `gazebo_track/analysis/aggregate.py`.
- 2026-09-14 23:05 Gazebo C2 batch (scene 00861, 28 episodes) first attempts failed with the planner stuck in INIT: the perception
  node (rosbridge, volatile subscription) missed the single latched `/detector/label` publish, so it never published the
  confidence threshold. Evaluator now republishes the label every second in the trigger loop and every 20 steps. Batch relaunched
  (`logs/gz/c2_gt_00861`). Habitat C0 on the same scene (planner1, `logs/c0/habitat_GLAQ4DNUx5U.log`): 14/15 success so far.
  All 36 HM3D v0.2 val scenes converted (`data/gazebo/{models,worlds,navmesh,episodes}`), 0 failures.
- 2026-09-14 23:30 **Habitat C0 done for scene 00861** (ApexNav, ros2 planner via shim, planner1): 27 episodes counted —
  23 success, 3 false positive, 1 step-out; SR 85.2 %, SPL 43.2 %, SoftSPL 44.0 %, DTG 0.86 m. Per-episode records in
  `gazebo_track/third_party/ApexNav/videos/c0_GLAQ4DNUx5U/record.txt`. Gazebo C2 batch on the same scene is running
  (first episode, the 14.8 m toilet, ~3.7 s/step while it shared the VLM servers with C0).
- 2026-09-14 23:20 Pairing works: `analysis/habitat_order.py` shows habitat-lab iterates scene GLAQ4DNUx5U in file order (record
  task No. n ↔ dataset index n−1); `analysis/pair.py` joins ApexNav's Habitat record with Gazebo `ep_*.json` by index. First
  paired point (index 2, bed): Habitat SPL 0.793 vs Gazebo SPL 0.756, both successful. C2 batch relaunched with the perception
  sync keyed on `/blip2/cosine_score` (per processed frame; `clouds_with_scores` only fires on detections, which made most steps
  wait out the 6 s timeout → ~4 s/step). Evaluator now also logs per-step exec / perception-wait / planner-wait seconds.
- 2026-09-14 23:40 C2 batch running cleanly: per-step timing now exec ≈1.6 s (30° turn at 0.8 rad/s incl. settle), perception
  wait 0.0–0.3 s, planner wait ≈0 s → ~1.7 s/step (Habitat-mode ApexNav ≈0.5 s/step). Executor speeds raised for the next runs
  (v 0.5 m/s, ω 1.2 rad/s). Lesson: never publish to `/habitat/state` by hand while a batch runs (an EPISODE_FINISH resets the
  planner mid-episode); the evaluator now resets a mid-episode planner itself at episode start.
- 2026-09-14 23:50 Frozen evaluation subset: `data/gazebo/subset200.json` (200 episodes, 33–34 per category, all 36 scenes,
  3–8 per scene, mean geodesic 5.98 m; `analysis/make_subset.py --seed 0`). Habitat counterpart dataset with only those episodes:
  `data/objectnav_hm3d_v2_subset200/` (symlinked as ApexNav `data/datasets/objectnav/hm3d/v2_subset200`), so ApexNav's
  `habitat_evaluation.py` runs exactly the subset in the same per-scene order. Gazebo subset runner: `scripts/run_gz_subset.sh`.
- 2026-09-15 00:20 **slam_toolbox pose source working** (pose_source:=slam). Three fixes were needed: every TF-consuming node runs
  on sim time (`use_sim_time: true`, `/clock` bridged); Gazebo names sensor frames `habitatbot/base_link/lidar` and
  `habitatbot/camera_link/rgbd` (the SDF `gz_frame_id` is not honoured) so the static TFs target those; and slam_toolbox in Jazzy
  is a lifecycle node — the launch now runs `ros2 lifecycle set /slam_toolbox configure` then `activate`. gz OdometryPublisher
  initialises odom at the spawn pose in world coordinates, so the slam map frame ≈ world; the bridge applies the same
  episode-relative transform to all pose sources. Yaw error vs GT ≤ 6° over a 3 m test pattern; /habitat/odom at ~2.5 Hz in slam mode.
- WMNav resume items 2–3 implemented (not yet run): `WMNav_env.run_experiment` skips episodes whose `df_results.pkl` exists
  (`cfg.skip_done`, default on); `_get_sim_wrapper()` reuses the `SimWrapper` while `scene_path` is unchanged and closes it
  on scene change / at the end (`cfg.reuse_simulator`, default on; `SimWrapper.reset()` is a no-op while kept alive).
  Backups: `src/*.py.bak-2026-09-14`. Smoke test pending (GPU busy with the C1/C2 batches).
- 2026-09-15 00:40 First paired Habitat-vs-Gazebo results (ApexNav, scene 00861, GT pose): idx0 toilet SPL 0.331→0.459,
  idx1 sofa 0.420→0.487, idx2 bed 0.793→0.755; all six runs successful. Gazebo path length = sum of achieved forward
  displacements. C2 batch continues (~2–3 min/episode).
- 2026-09-15 01:05 **E-B renderer pilot** (`analysis/render_parity.py`, scene 00861, 12 random navigable poses, Habitat .basis.glb
  render vs Gazebo unlit world at identical camera poses): grayscale SSIM 0.76 mean (0.68–0.78), mean |pixel diff| 60/255;
  BLIP-2 ITM cosine (6 HM3D labels) mean |Habitat−Gazebo| 0.018, correlation 0.87, mean 0.129 (Habitat) vs 0.144 (Gazebo).
  Side-by-side pairs in `logs/eb/00861/pair_*.png`, numbers in `pairs.json`. Next: more poses/scenes, YOLO detection
  agreement (client return type to be checked), and the lit variant.
- 2026-09-15 02:00 **Habitat C1 (sliding ON) done for scene 00861** (ApexNav via shim, 28 episodes): SR 75.0 %, SPL 36.1 %,
  SoftSPL 37.8 %, DTG 1.77 m — versus C0 (sliding OFF, ApexNav's default): SR 85.7 %, SPL 44.4 %. Paired: 5 episodes succeed only
  with sliding off (all sliding-on failures are step-outs), 2 only with sliding on (C0 had a false positive / false negative there).
  Reading: ApexNav's planner assumes a blocked move does not displace the agent; with sliding on, the agent slides along walls
  into states the planner does not model → longer paths and timeouts. Records: `ApexNav/videos/c1_GLAQ4DNUx5U/record.txt`.
- 2026-09-15 02:20 E-B lit variant (PBR + directional light, same 12 poses): BLIP-2 cosine corr 0.787, mean |diff| 0.027 vs unlit
  0.870 / 0.018 → the unlit world is closer to Habitat's flat-shaded renders at the perception level (`logs/eb/00861_lit`).
- vLLM Qwen2.5-VL-3B at gpu-memory-utilization 0.42 fails KV-cache sizing while the ApexNav perception servers (~7 GB) run;
  WMNav resume smoke test deferred until the Gazebo batch releases the GPU (or use --max-model-len 4096).

### 2026-09-15 evening — C2 batch stall: bridge image subscriptions died silently (fixed, batch resumed)

- Symptom: after episode 5 of `logs/gz/c2_gt_00861`, every episode was "aborted" with 0 steps: planner stuck in INIT
  ("No odom || No target confidence threshold"). Gazebo itself was fine (raw `/habitatbot/odom` 28 Hz, camera 10 Hz, RTF 1.0),
  the perception node was alive and the confidence threshold flowed at 1 Hz. The bridge node (`habitat_iface_bridge`) was idle
  in `rclpy.spin` (py-spy): its `on_gt`/`on_odom` callbacks still fired but `on_depth`/`on_rgb` never did — the two large-image
  BEST_EFFORT subscriptions (~1.2 MB/msg, CycloneDDS, `--network host`, host `net.core.rmem_max` was 208 kB) stopped
  delivering after ~1 h while the graph (`ros2 topic info -v`) still listed them as connected. A fresh subscriber received the
  same topics fine, so it was reader-side state, not the publisher. Five episodes (6–10) were wasted at 180 s each.
- Fixes: (1) bridge watchdog (2 s timer): if no depth frame for 5 s while the pose still updates → destroy and re-create the
  two image subscriptions (logged as ERROR); backwards-sim-time guard on the publish rate gate; throttled "no pose/rgb yet"
  warning. (2) evaluator: when the planner never produces an action after the 120 s trigger loop → `InfraFailure`, exit code 3,
  no episode JSON (previously it wrote a 0-step "aborted" record and moved on). (3) orchestrator `run_gz_episodes.sh`:
  `start_sim()` + restart loop on exit 3 (restarts gz container + perception, resumes; `MAX_RESTARTS` default 3), saves
  `docker logs` per attempt as `sim_HHMMSS.log`, `SLOT` env (gzsim$SLOT / planner$SLOT / rosbridge 9090+SLOT / domain SLOT,
  per-slot perception process tagged with `hydra.run.dir=/tmp/hydra_slot$SLOT`). (4) host sysctl `/etc/sysctl.d/60-cyclonedds.conf`:
  rmem_max 2 GiB, rmem_default 8 MiB, ipfrag_time 3, ipfrag_high_thresh 128 MiB (applied live; containers share the host netns).
- Bookkeeping: the 0-step records ep_006–ep_010 were deleted so the resume reruns them; ep_005 (false_stop, 153 steps) is kept.
  colcon workspace is a symlink-install (`.colcon/build/<pkg>/<pkg> -> /ws/src/...`), so Python edits are live without rebuild.
- Relaunched: slot 0 = C2 baseline resume (`c2_gt_00861`, all remaining episodes); slot 2 (new `planner2`, domain 2, rosbridge
  9092) = collision-model variant `ROBOT_MODEL=habitatbot_c20 WORLD_SUFFIX=_fullcol`, run `c2b_c20_fullcol_00861`, episodes
  3,4,5 first (the Gazebo-only failures), navmesh alias `00861-GLAQ4DNUx5U_fullcol.navmesh -> 00861-GLAQ4DNUx5U.navmesh`.
  Perception model servers are shared by both slots (ApexNav `server_wrapper` serialises requests with lockfiles in the ApexNav cwd).
- **Follow-up (same evening): the stall had started much earlier and silently.** Frame dumps of the first run are identical from
  ep 3 step 51 onward (`md5sum`: ep 3 5/40 distinct frames, ep 4 1/45, ep 5 1/17; eps 0–2 all distinct). The bridge republishes
  its latest RGB with every depth frame, so when only its RGB subscription died (ep 3, ~1 h in) the planner and perception kept
  receiving fresh depth/odom plus a **frozen RGB** — ApexNav scored the same image over and over (identical BLIP-2 cosine 0.247
  in perception.log) and could never detect the target. Eps 3–5 of `c2_gt_00861` are therefore invalid (moved to
  `invalid_stale_rgb/` with a README) and are rerun; the "collision-model" reading of eps 3–4 is not disproved (the robot did get
  wedged, 150 blocked forwards in ep 4) but must be re-tested on valid runs. Bridge now also tracks RGB staleness (watchdog
  re-subscribes on either stream) and drops a frame if |rgb stamp − depth stamp| > 0.5 s (ERROR log). Containers get
  `CYCLONEDDS_URI` with `SocketReceiveBufferSize min=32MB` (CycloneDDS 0.10.5, rmw 2.2.4); planner0/planner2 restarted with it.
  Both slots relaunched ~22:40 with the guarded bridge (slot 0: eps 3,4,5,7–27; slot 2: variant eps 3,4,5).
- QA rule from now on: an episode is valid only if its saved frames are mostly distinct; add this check to `aggregate.py`.
- Were the Habitat C0/C1 runs (planner1, domain 1) affected? Perception there runs in-process on Habitat observations (no ROS
  images), so a frozen RGB is impossible; only the planner's depth feed goes through rosbridge→DDS. planner1's log shows 58
  episode starts (2 smoke + 28 C0 + 28 C1) with no gap > 15 min, no INIT stalls mid-run and 50 "Reach the object successfully"
  lines vs 45 recorded successes — no sign of a stall. C0/C1 stand.
- Valid rerun of ep 3 (tv_monitor) on slot 0: **false stop after 81 steps, 0 collisions**, dtg 7.06 m, `expl_result=1`
  ("Reach the object successfully"). Final frame (`frames_003_id0_tv_monitor/step_081.png`): the robot faces a small black-framed
  window with blinds — a TV look-alike. Habitat's C0 run of the same episode succeeded (SPL 0.68). So the first Gazebo-only
  failure on this scene is perception-level (renderer/appearance → detector false positive), not collision. To do: render the
  stop pose (-1.42, 6.95, yaw -0.08 rad, ROS frame) in both simulators and compare detector outputs (E-B at a failure pose).
- Valid results so far (22:5x): baseline slot 0 — ep 3 false stop (window), ep 4 **wedged again** (112 steps, 25 blocked forwards,
  26 contacts, path 4.4 m, planner's "Escaping stuck" L/R/F pattern from step ~57, then STOP with expl_result 0; final pose
  (-4.45, -0.96, 1.21) ROS — a different spot from the invalid run's wedge at (-1.85, 3.89)). Variant slot 2 (c20 + fullcol) —
  ep 3 **success** SPL 0.731, 115 steps, 0 contacts.
- Caveat before attributing ep 3 to the collision model: the ApexNav planner runs on real-time FSM timers and both slots share
  the perception servers, so repeats of one episode are not bitwise identical even with SYNC=true. Run-to-run variance must be
  measured (plan: 2 repeats for ApexNav) — schedule baseline and variant repeats of eps 3–5 on slot 2 after its current run.
- **Off-navmesh wedges.** Both ep-4 wedge poses are *not navigable* on the ObjectNav navmesh (r 0.18 / h 0.88 / climb 0.2):
  new run (-4.45, -0.96): snap distance 0.177 m, clearance 0.000 m; invalid run (-1.85, 3.89): snap 0.049 m, clearance 0.000 m.
  The ep-3 false-stop pose is navigable (clearance 0.148 m). In Habitat the agent is kinematically confined to the navmesh, so
  it can never reach such a pose; in Gazebo the body slid ~5–18 cm past the navmesh boundary and then every MOVE_FORWARD was
  blocked while the planner (which trusts odom, not contacts) kept commanding forward/escape patterns. This is the
  "collision-model / navmesh-confinement" transfer failure class. Frames at the wedge show no obstacle in the camera FOV
  (contact geometry below the camera's view or a decimation artefact) — checking mesh penetration at the pose (below).
- **Mesh-penetration check at the wedge poses** (gztools/trimesh, 3 M surface samples, body cylinder r 0.18):
  the *default* collision mesh of 00861 has only **37,463 faces** (the converter's `--decimate 200000` target collapsed further;
  earlier notes saying "200k" are wrong), the `_fullcol` mesh 408,713. At the new ep-4 wedge the decimated mesh's nearest wall
  in the body band is at radial **0.201 m** (2 cm outside the body), while the full-res mesh touches the body (min radial 0.179 m,
  at h 0.31 m) — i.e. the decimated geometry is *more permissive* than the true one, and the true one is itself only at the
  physical limit. The navmesh (recast, cell_size 0.05) inflates obstacles by agent radius + cell size ≈ 0.23 m, so a passage
  narrower than ~0.46 m is non-navigable in Habitat while a 0.36 m body physically fits: the pose is 0.177 m outside the navmesh.
  Nothing in the 0.10–0.20 m band → the clearance change (c20) is irrelevant here; the mesh resolution and the radius are what matter.
- New robot variant `habitatbot_r23` (c20 + body radius 0.23 m = navmesh-equivalent footprint). Ablation ladder for C2:
  `habitatbot` + decimated (default) → `habitatbot_c20` + `_fullcol` → `habitatbot_r23` + `_fullcol` (kinematically closest to
  Habitat's navmesh confinement). Decision after slot 2's ep 4/5 and the repeats.
- `habitatbot_r23` load test (domain 3, `_fullcol` world): spawns, drives (0.83 m in 3 s of 0.25 m/s command hold), turns, no
  contacts at the ep-0 start pose, RTF 1.0. Queued on slot 2 after the repeats: `c2c_r23_fullcol_00861` eps 3,4,5.
- Valid rerun of ep 5 (toilet) on slot 0: **success** SPL 0.484, 177 steps, 0 contacts — Habitat C0 failed this episode.
- Variant run `c2b_c20_fullcol_00861` (c20 robot + full-res mesh) finished: ep 3 **success** 0.731, ep 4 **success** 0.456 (0
  contacts, 259 steps — the baseline wedged here), ep 5 **fail by 2 cm**: dtg 0.216 m (threshold 0.2), 241 steps, 25 blocked
  forwards / 26 contacts in the last ~90 steps next to the toilet, planner reported "reached" then STOP. Baseline valid rerun:
  ep 3 false stop, ep 4 wedge, ep 5 success 0.484. RGB validity counters healthy (distinct/received 0.94–0.99).
  → collision model changes *which* episodes fail, not obviously how many; repeats (queued) are needed before any claim.
- Bug in my slot-2 queue: the chain's `pgrep -f` pattern was contained in the Bash wrapper's own command line (heredoc text), so
  it waited forever. Relaunched the chain scripts from disk.
- **Why the robot looks "wedged in every direction" (00:5x).** Teleporting the c20 robot to the ep-5 stuck pose gives *no*
  contacts and it drives away freely; the full-res mesh has nothing within the body radius there (nearest surface 0.198 m).
  Cause is in my executor: `_drive` aborts a MOVE_FORWARD on the first contact-sensor report (exec 0.1 s, achieved 0.000). After
  one bump the body rests against the wall, the contact sensor keeps reporting, and every later forward — in any heading — is
  aborted immediately. Habitat's `allow_sliding=false` refuses a move only if the *forward path* leaves the navmesh; a resting
  side/back contact does not veto moving away. Both "wedge" failures (baseline ep 4, variant ep 5) and the escape-pattern loops
  are therefore partly an executor artefact on top of the real geometry difference. Fix: progress-based blocking (`block_mode=
  progress`: abort only when contact coincides with no forward progress over ~0.15 s), kept behind a flag so running batches
  are unaffected; validate in the replay harness, then restart C2 with it (finished C2 episodes must be rerun for consistency).
- Baseline repeat (slot 2) ep 3: **success** SPL 0.853 — vs false stop in the first valid baseline run → run-to-run variance is
  large; the earlier "variant fixed ep 3" reading is void. Slot 0 ep 9 (tv_monitor): false stop after 39 steps, 0 contacts.
- Replay harness `gazebo_track/scripts/replay_jam.py` (spare sim on domain 3) reproduces the ep-5 doorway jam exactly in
  contact mode: body grazes the wall on its right (contact 0.187 m from the axis at h 0.47), and every later forward is
  aborted at once; a 5 cm back-off shows the body is free to move along the passage. Progress mode: grazing contact with motion
  completes the step (flagged `collided`), head-on wall → blocked after the 0.15 s stall with 3–5 mm creep per push (no
  tunnelling in 9 pushes; body pitches ≤0.6°). Added `_release`: after a blocked forward, reverse ≤5 cm until the contact sensor
  is quiet, so repeated blocked commands cannot accumulate penetration. Test artefacts seen: a stale velocity command or a
  late-applied `set_pose` moved the test robot between scripts — replay now settles and verifies the start pose (retries).
- Slot 0 (contact mode) ep 10 sofa success 0.506; ep 11 sofa **fail, dtg=inf** (final pose could not be snapped to the navmesh:
  another contact-mode wedge, 26 contacts). Slot 2 baseline repeat ep 4 **success** 0.587 (first valid run: wedge).
- Progress mode alone is not enough: with the abort-on-contact veto gone, the zero-gravity body under velocity forcing **rides
  up obstacles** — head-on wall test: pitch 3°→76°, z +0.55 m over 18 pushes; the doorway replay climbed onto the toilet bowl
  (pitch 28°, z +0.15) in the final probe. Neither can happen to Habitat's upright cylinder. Fix: `_cmd` now also commands
  body-frame angular x/y = −4·(roll, pitch) and linear z = −3·(z − z_ref) (z_ref = episode spawn floor height), i.e. a
  velocity-level planar constraint; the evaluator wires it for every non-contact block mode (`gt_rp` from the model pose).
  Validation (tests A2/B2) pending. If the hold is insufficient, plan B is an exact planar mechanism (world→prismatic x→prismatic
  y→revolute z→body with joint velocity control). Floor following (z_ref from the navmesh height at the current xy, once per
  action) is still to do — Habitat agents follow the navmesh height; the hovering body keeps the start floor height.
- Tests A2/B2 (hold on): wall pushes keep pitch ≤3.5° and z within 1.2 cm (was 76°, +0.55 m); doorway passes and the toilet
  probe blocks without climbing. Residual: each blocked push still left ~6 mm creep and ~2.5° yaw drift (pushing at an angle
  rotates the body). Final semantics for the discrete executor (progress mode): a MOVE_FORWARD either completes (grazing
  contacts allowed and counted) or, when contact + stall, the body is driven back to its **pre-action pose** (x, y, yaw;
  holonomic velocity command, ≤0.8 s) — Habitat's "blocked move changes nothing". Validation A3/B3 pending.
- Slot 2: contact-mode baseline repeat finished 3/3 successes (ep 5: 0.344); the contact-mode variant repeat and r23 runs were
  cancelled (superseded by the executor change). Slot 0 continues the contact-mode C2 to the end as the ablation reference
  (ep 12 tv_monitor success 0.694 despite 25 contacts). Two more self-kills of my shell by `pkill -f` patterns that appeared
  literally in the same command (exit 144): build patterns from variables or use `[x]` brackets, and never mention the pattern
  text elsewhere in the same command.
- Tests A3/B3/B4: doorway passes and blocks at the toilet without climbing; wall pushes now end within the release tolerance
  (residual ≤ tol per blocked push; tolerance tightened to 4 mm / 0.5°), pitch ≤0.3°, roll 0, z within 3 mm. Progress mode +
  hold + return-to-start release is now the evaluator default (`block_mode=progress`); contact mode remains selectable.
- 01:3x launched `c2p_gt_00861` (slot 2, progress mode, baseline robot + decimated mesh, eps 3,4,5) — first progress-mode data,
  to be compared with the contact-mode baseline (`c2_gt_00861`) and its repeat (`c2rep2_gt_00861`) on the same episodes via
  `analysis/repeats.py`. Slot 0 keeps running the contact-mode C2 (ep 13+ of 28).
- **Perception sync timeouts.** With two slots sharing the model servers, the 3 s wait for the post-action perception result
  timed out on 5.5 % of logged steps in slot 0 (49/888; p99 latency = the cap) and 20 % in the first minutes of the slot-2
  progress run → those steps were planned on stale detections (impossible in Habitat's synchronous loop). Default
  `perception_timeout` raised to 15 s (waiting is slow, not wrong); per-episode `perc_timeouts` recorded; `aggregate.py`
  reports the count (contact-mode C2 so far: 52 over 13 episodes — a known limitation of that reference run). The slot-2
  progress run was restarted with the new default (its first ep 3 with the 3 s cap: success 0.851, discarded).
- **First progress-mode results (`c2p_gt_00861`, eps 3–5, 02:0x):** 3/3 successes, SPL 0.38 / 0.67 / 0.36, contacts 0/2/0 (the
  two grazing contacts in ep 4 no longer blocked). Cross-run table (repeats.py) for eps 3–5 — contact-mode baseline 1/3,
  its repeat 3/3, c20+fullcol variant 2/3, progress 3/3; outcome agreement across the four runs 0/3 episodes. Ep 3 has now
  four distinct outcomes (false stop / 0.85 / 0.73 / 0.38) with the same robot and mesh → variance is the dominant term at
  n=1. The full 28-episode progress-mode run started on slot 2 (same run name, eps 3–5 kept); a progress-mode repeat on slot 0
  is queued for when the contact-mode reference batch finishes.
- **E-B at the false-stop poses** (`logs/eb/00861_falsestops`, `render_parity.py --poses`): ep-3 window stop — YOLOv7 reports
  `tv` in **both** the Habitat and the Gazebo render (hab: teddy bear, tv; gz: bed, tv), BLIP-2 cosine for "tv" 0.121 vs 0.164.
  So the window→TV false positive is a *detector* property of the scene, not a renderer artefact; Habitat's run simply never
  visited that pose (trajectory divergence). Ep-9 stop pose: no `tv` in either render (gz adds `toilet`; hab adds `microwave`).
  Across both poses SSIM 0.75, MAD 54, BLIP-2 cosine corr 0.973 with Gazebo systematically higher (0.155 vs 0.132).
  Side-by-side renders (`pair_00/01.png`): geometry and textures match; Gazebo unlit is slightly darker / less saturated (MAD
  ≈54 of 255). BLIP-2 cosine is systematically higher in Gazebo (+0.023 mean, corr 0.97) — relevant because ApexNav's stop and
  confidence logic thresholds these scores (`/detector/confidence_threshold` 0.5 on detector confidence; ITM cosine feeds the
  value map). To test later in E-B: an exposure/gamma-matched Gazebo render (mean-brightness equalisation) to see whether the
  ITM shift is brightness alone.
- **Perception stalls are self-inflicted.** Slot 0's 3 s sync timeouts cluster at 23:20, 23:59, 00:00–00:08, 00:32, 01:09–11,
  01:17–19, 01:34–41 — every cluster coincides with one of my interventions (starting/relaunching a Gazebo container, the r23
  load tests, the replay harness, the E-B render job). The E-B job at 01:35–01:38 also blanked slot 2's perception for ~4 min
  (ep 0 of `c2p_gt_00861`: steps ~77–95 all hit the 15 s cap → quarantined in `invalid_perception_stall/`, reruns on relaunch).
  Mechanism: ApexNav's VLM client (`vlm/server_wrapper.py`) posts with `timeout=1` and retries immediately (re-sending the full
  image) for 20 s, then raises → a busy server becomes a retry storm and then dropped frames. Patched to `timeout=10`, give up
  after 60 s (latency only; applies to new perception processes). `aggregate.py` now marks episodes with ≥3 steps at the 15 s cap
  invalid. **Rule: while batches run, do not start Gazebo instances, VLM clients or anything else on the GPU.** The E-B and
  replay tools go into the gaps between batches.
- Date correction: the host clock (journal) shows these early-morning entries are **2026-09-15**, not 09-16; fixed throughout.
- **Periodic perception stalls (02:5x).** Eps 10–11 of the progress run were flagged invalid (14 steps each at the 15 s cap)
  although nothing of mine ran then. Both slots stall *together* for ~3 min about every 15 min since ~02:00 (02:12–15,
  02:27–32, 02:43–47; slot 0 shows the same windows as 3 s timeouts). No request errors in the perception client log.
  Host: no throttling (GPU 2.7 GHz, 59 °C, 0x0 throttle reasons), no memory pressure, load ~9 on 32 cores. tailscaled
  reconfigures DNS/routes 2–9× every minute all night (4.5k journal lines / 3 h) — constant, so not the 15-min trigger by
  itself, but a standing disturbance for NIC-bound Cyclone DDS. A sampler (`scratchpad/stall_sampler.log`, 10 s cadence) records
  perception-log growth vs. DDS delivery of `/blip2/cosine_score` inside gzsim2 to separate "perception not producing" from
  "DDS not delivering" at the next window (~03:00). Prepared fix if DDS: pin Cyclone to loopback (`run_planner_container.sh`
  default now loopback + unicast peers 127.0.0.1, MaxAutoParticipantIndex 60; the sim-side script gets the same at the next gap —
  it must not be edited while running instances execute it). Slot-0 repeat keeps the old DDS config for consistency.
- **Two orchestration bugs (03:0x).** (1) I edited `run_gz_episodes.sh` (BLOCK_MODE plumbing) while slot 0 was executing it;
  bash re-read the file at a shifted offset and the instance died at the end with "syntax error near `done`" (exit 2) — results
  were already written, only the final perception pkill/echo were lost. The script body is now wrapped in `main() {…}; main "$@"`
  so bash parses it completely before running (edits are safe for instances started after this change). (2) The launcher starts
  the perception node in a `( … nohup … & )` subshell that inherits the launcher's command line and outlives it, so my
  `pgrep -f "run_gz_episodes.sh … <run> gt"` waiters never saw the run end. Waiters now key on the evaluator's `docker exec … run_episodes
  --ros-args … <run>` process and kill lingering perception processes by PID. Contact-mode C2 finished 03:02: **SR 53.6 %, SPL
  29.8 (n=28)** vs Habitat C0 85.7/44.4 (paired agreement 54 %, 11 Habitat-only vs 2 Gazebo-only successes); 7 of 13 failures are
  ≥20-contact wedges (3 ended off the navmesh), 6 are contact-free perception/exploration failures; 383 steps hit the 3 s
  perception cap. This is the executor-ablation reference, not the C2 headline.
- **Stall sampler (03:0x) — the stall is on the perception side, not DDS.** 02:58:45–03:00:39: the slot-2 perception log stopped
  growing (0 cosine lines per 10 s), GPU utilization fell from ~50 % to 1–12 %, and the evaluator waited 15 s per step; DDS
  showed nothing only because nothing was produced. Duration ≈115 s, then full rate again; next stall began 03:05:19. Both
  slots stall together. Working hypothesis: ApexNav's client-side lock-file protocol (`vlm/server_wrapper.py`: one lock file per
  server shared by both perception processes, stale locks removed only after **120 s**) — a lock left behind or held blocks both
  clients for exactly ~2 min. A catcher (`scratchpad/stall_catcher.sh`) now dumps py-spy stacks of both perception processes,
  the lock-file listing, websocket/server sockets and GPU state at the next stall.
- **Stall caught (03:09:49, `scratchpad/stall_dumps/`).** Both perception nodes silent, GPU 12 %, both rosbridge websockets
  fully drained (Recv-Q = Send-Q = 0), no open connections to the model servers; py-spy: the slot-2 perception node was inside
  the VLM client's lock-wait loop (`server_wrapper._send_request`, `while os.path.exists(lock): sleep(1 ms)`, YOLO call) while
  my 20-s snapshots of the shared `ApexNav/lockfiles/` were empty (hydra does not chdir; both slots share that directory).
  Either the lock flickers under the other slot's client or the stat blocks. Fix applied for new perception processes:
  per-slot lock directories (`APEXNAV_LOCKDIR=$A/lockfiles_slot$SLOT`, env-read in `vlm/server_wrapper.py`), which removes the
  cross-slot coupling entirely. A second catcher samples lock files + server sockets every second during a stall and dumps both
  stacks non-blockingly. Slot-2 rerun waiter v3 also restarts planner2 on loopback DDS and passes the same DDS config to gzsim2.
- 03:45: no 15 s perception waits on either slot since 03:25 (first stall-free 20 min since 02:00); catcher2 armed, nothing
  caught yet. The servers' access logs show the request rate dropping to ~zero during the 03:09 stall, i.e. the clients stopped
  sending — consistent with the lock-wait stack. Trigger still unidentified; per-slot lock dirs + loopback DDS arrive with the
  slot-2 rerun (waiter v3). Progress-mode tallies so far: `c2p_gt_00861` 18 valid eps (7 success), `c2p_rep2_gt_00861` 9 eps
  (6 success); several contact-mode wedge episodes (11, 17, 18, 19) succeed in progress mode.
- **04:22 — progress-mode pass `c2p_gt_00861` complete.** Valid episodes (22 of 28; 6 quarantined for perception stalls, now
  rerunning): **SR 90.9 %, SPL 44.4** vs Habitat C0 85.7 % / 44.4 and contact-mode C2 53.6 % / 29.8. Contact-mode wedge episodes
  11, 17, 18, 19, 21, 23, 25 all succeed in progress mode. Waiter v3 handover worked: quarantine → planner2 restarted with
  CycloneDDS pinned to loopback (`NetworkInterface lo`, unicast peer 127.0.0.1, MaxAutoParticipantIndex 60) → gzsim2 relaunched
  with the same config → evaluator up in progress mode. Root-owned `frames_*` dirs of the quarantined episodes could not be
  moved; the rerun overwrites them (frame dumps of those episodes are mixed across runs — JSON records are authoritative).
  Slot 0's repeat continues on the old DDS config (10 successes in 12 valid so far); its waiter will move it to loopback after.
- 04:27 slot-2 rerun health on loopback DDS + per-slot locks (`lockfiles_slot2`): RGB 3.34 Hz, BLIP-2 cosine 3.33 Hz (perception
  keeps up 1:1), evaluator stepping normally. This slot is now the "fixed infrastructure" reference: if its 6 rerun episodes show
  no 15 s waits while slot 0 (old DDS config, shared lock dir) still does, the two fixes are confirmed.
- 04:42 interim: progress-mode `c2p_gt_00861` (slot 2, incl. reruns) SR 92.0 % / SPL 44.2 (n=25 valid); repeat
  `c2p_rep2_gt_00861` (slot 0) SR 90.0 % / SPL 53.4 (n=20 valid, eps 0 and 17 flagged for perception stalls). Over the 17 common
  valid episodes both runs have SR 88.2 %; outcome agreement 13/17. Contact-mode C2 by comparison: 53.6 % / 29.8.
- **Container (re)starts are a confirmed stall trigger.** Slot 0's only 15 s waits since 04:00 are at 04:22–04:23 (7 steps of
  ep 17) — exactly when the slot-2 waiter recreated planner2 and gzsim2 (EGL/world load + DDS discovery burst + CPU spike). No
  stalls on either slot since 04:23 (slot 2 on loopback DDS + per-slot locks; slot 0 still on the old config). Rule: (re)start
  containers only when no other slot is mid-episode; where unavoidable (the waiters), the validity filter quarantines the tainted
  episode and the rerun pass picks it up — the loop converges because each restart taints at most one episode elsewhere.
- **ROOT CAUSE of the perception blackouts (04:5x).** `gazebo_track/logs/vlm_grounding_dino.log`: 12 × HTTP 500 with
  `AttributeError: 'GroundingDINO' object has no attribute 'poss'` (GroundingDINO's forward keeps `self.poss` as per-call scratch
  state → not thread-safe; Flask's dev server is threaded, so two perception clients hitting it concurrently race); the SAM
  server shows 4 similar 500s. ApexNav's client (`send_request`) then prints "Error: Request failed. Retrying in 20-30 seconds",
  sleeps 20–30 s and retries the same frame — up to 10 times, then **exit()** (would kill the perception process). Each 500 costs
  20–30 s of perception silence; clusters of them are the 2–8 min blackouts (gdino access-log gaps of 463 s and 219 s). The
  client-side lock files were ApexNav's cross-process serialisation; sharing them between two slots gave the earlier lock-wait
  starvation, and my per-slot lock dirs (04:22) removed the serialisation and exposed the server race directly. Fix: serve
  requests strictly one at a time in the servers (`app.run(..., threaded=False)`) — the correct place for the mutual exclusion —
  and keep per-slot client locks. Requires a server restart (≈1–2 min of failed requests → tainted episodes are quarantined by
  the validity filter and rerun).
- 04:58 launched `scratchpad/night_finisher.sh` (copy the recipe into `gazebo_track/scripts/` tomorrow): (1) restart the four VLM
  servers with `threaded=False` (both running slots lose ~1–2 min of perception → those episodes get quarantined); (2) wait for
  both evaluators to finish; (3) synchronized passes: quarantine invalid records of `c2p_gt_00861` (slot 2) and
  `c2p_rep2_gt_00861` (slot 0), restart planner0/planner2 on loopback DDS, relaunch both slots together (so neither is
  mid-episode when containers start), wait, repeat until both runs have 28 valid records (max 3 passes); (4) write
  `logs/gz/SUMMARY_00861.md` (aggregates, pairing vs Habitat C0, cross-run table).
- 04:54 VLM servers restarted with `threaded=False` (25 s; both perception clients back at full rate within a minute; the
  restart window cost each client 1–2 retries). From here on, a 500 from a server should not recur; the finisher then reruns the
  quarantined episodes of both progress runs.
- 05:07 verification, 13 min after the `threaded=False` restart: **0 server 500s, 0 new client retries, 0 perception stalls on
  either slot** (two slots + loopback DDS on slot 2 / NIC DDS on slot 0, per-slot lock dirs). The perception-stall problem is
  closed: (a) shared client lock files → starvation (02:00–03:10), (b) unserialised requests → server races → 500 → 20–30 s
  client retries (04:22–04:53); both removed by server-side serialisation + per-slot client locks.
- 05:20 standings (valid episodes only): `c2p_gt_00861` 27/28 valid, **SR 92.6 %, SPL 45.5**, 0 stalled steps (only ep 12,
  which spanned the server restart, is flagged); `c2p_rep2_gt_00861` 22 valid so far, SR 90.9 %, SPL 51.0 (eps 0, 17, 23
  flagged; 3 episodes still running). Habitat C0: 85.7 % / 44.4. The finisher reruns the flagged episodes on both slots together.
- 05:20 finisher pass 1: quarantined `c2p_gt_00861` ep 12 and `c2p_rep2_gt_00861` eps 0, 17, 23 (valid 27/28 and 25/28);
  both planners restarted on loopback DDS; both slots relaunched together (progress mode, per-slot locks, single-threaded
  servers). Slot-0 repeat pass finished 05:20 with eps 24–27 all successes (0.194 / 0.255 / 0.655 / 0.748).
- 05:24 pass-1 health: gzsim0/gzsim2/planner0/planner2 all on loopback CycloneDDS, both evaluators stepping (perc waits 0.2 s),
  perception clients with `lockfiles_slot0/2`, servers single-threaded. This is the reference infrastructure configuration for
  all further Gazebo runs (recipe: `run_planner_container.sh` default + `CDDS_URI` export for `run_gz_episodes.sh`).
- **05:33 — `c2p_gt_00861` complete and fully valid (28/28): SR 92.9 %, SPL 45.6, SoftSPL 46.1, 0.39 contacts/episode, 0
  stalled steps.** Per category SR: bed 100, chair 100, plant 100, sofa 100, toilet 80 (ep 7 false stop), tv_monitor 75 (ep 9
  false stop). Paired with Habitat C0 (85.7 / 44.4): agreement 79 %, Habitat-only successes 2, Gazebo-only 4. Contact-mode
  executor on the same episodes: 53.6 / 29.8. Slot-0 repeat `c2p_rep2_gt_00861`: 26/28 valid so far (eps 17, 23 rerunning).

### 2026-09-15 05:47 — night result, scene 00861 (28 episodes), all records valid (`logs/gz/SUMMARY_00861.md`)

| run | executor | SR | SPL | SoftSPL | contacts/ep | vs Habitat C0 (85.7 / 44.4): agree, hab-only, gz-only |
|---|---|---|---|---|---|---|
| `c2_gt_00861` | contact (abort on first contact) | 53.6 | 29.8 | 32.7 | 12.4 | 54 %, 11, 2 |
| `c2p_gt_00861` | progress + hold + release | **92.9** | **45.6** | 46.1 | 0.39 | 79 %, 2, 4 |
| `c2p_rep2_gt_00861` | progress (repeat) | **92.9** | **51.0** | 55.7 | 0.39 | 79 %, 2, 4 |

- Progress-mode repeats agree on 24/28 episode outcomes (the 4 flips are all contact-free false stops / successes on
  toilet, tv_monitor, bed — perception-side variance); SPL differs by 5 points between repeats.
- Remaining Gazebo failures in progress mode (2 per run) are detector false positives (window → tv) and exploration; no wedges.
- Habitat→Gazebo gap for ApexNav on this scene is therefore ≈0 in SR once the executor obeys Habitat's blocked-move
  semantics; the 32-point drop of the first executor was an artefact. This reframes the paper's decomposition: executor
  semantics is a first-class factor alongside rendering, pose and dynamics.
- Infrastructure state at hand-over: VLM servers single-threaded (4 up), planner0/planner2 on loopback DDS, gzsim0/gzsim2
  stopped (idle rendering), perception clients stopped, `finish_scene_reruns.sh` = the finisher recipe.

### 2026-09-15 morning — week 2 start: frozen subset (200 eps, 36 scenes)

- New `gazebo_track/scripts/run_gz_subset_lockstep.sh`: two slots in lockstep over scene pairs (both containers start together,
  so no slot is mid-episode during a container start), quarantine + rerun passes built in (validity filter), aggregate at the
  end. Smoke test `lockstep_smoke` (2 scenes × 1 ep) running. planner1 restarted on loopback DDS too.
- Habitat C0 on the subset launched on the host: `run_habitat_eval.sh hm3dv2 habitat.dataset.data_path=…/v2_subset200/… 
  video_output_path=videos/c0_subset200`, planner1 (rosbridge 9091), own VLM lock dir `lockfiles_habitat`; log
  `logs/c0/habitat_subset200.log`, records `ApexNav/videos/c0_subset200/record.txt` (resumable via continue.txt).
- 08:49 lockstep smoke test passed (scenes 00800 and 00802, one episode each, both successes, no reruns needed, containers
  stopped). Habitat hydra note: `{split}` in a CLI override is rejected by the override grammar ("mismatched input '{'") — pass
  the literal `…/v2_subset200/val/val.json.gz`. Habitat C0 subset run producing episodes (ep 1 success).
- 08:50 **week-2 driver started** (`gazebo_track/scripts/week2_driver.sh`, log `logs/gz/week2_driver.log`): progress-mode C2
  repeats `c2p_subset200_r1/r2/r3` via the lockstep runner (two slots), E-B renderer study on 20 scenes × 12 poses with the new
  `--match-brightness` scoring between r1 and r2 (`logs/eb/subset20`), then `c3p_subset200_r1` with slam pose. Expected ≈10 h
  per repeat. Habitat C0 runs concurrently on the host (third VLM client; servers are single-threaded).
- 08:55 first lockstep pair healthy (00800 on slot 0, 00802 on slot 2, both stepping at ~1.4 s/step, perception waits ≤0.3 s);
  Habitat C0 subset at 33 s/episode (7/200 done, all successes so far); GPU 12 GB / 50 % with two Gazebo slots + Habitat +
  servers. Expected: Habitat done ≈10:40; r1 ≈ 19:00; r2 ≈ 05:00 (+ E-B ≈ 30 min); r3 ≈ 15:00 on 16 Sep; C3 after.
- 09:0x collision-model ablation queued (`gazebo_track/scripts/week2b_collision_ablation.sh`, waits for the week-2 driver):
  3-scene subset `data/gazebo/subset_col3.json` (00861, 00815, 00821; 22 eps), variants c20 + full-res mesh and r23 + full-res
  mesh, 3 repeats each (`c2p_col3_{c20fc,r23fc}_r{1,2,3}`); baseline on those scenes comes from `c2p_subset200_r*`. Full-res
  collision conversions for 00815/00821 running niced on CPU (`logs/gz/fullcol_conversions.log`); navmesh aliases created.
  ROBOT_MODEL / WORLD_SUFFIX are inherited by the lockstep runner from the environment.
- 09:18 full-res collision variants ready: `00815-h1zeeAwLh9Z_fullcol` (397,359 faces, 39 MB) and `00821-eF36g7L6Z9M_fullcol`
  (442,180 faces, 46 MB), worlds `*_fullcol_unlit.sdf`, navmesh aliases; the ablation driver's preconditions are met.
- **09:2x — floor following was missing.** First 10 subset episodes (scenes 00800/00802) in progress mode: SR 50 %, ~10 blocked
  forwards per episode. At the blocked positions the navmesh floor is +0.05…+0.12 m above the episode spawn floor (00800 ep 10:
  median +0.10, 27 blocked forwards; 00802 ep 3: 41), i.e. raised floor sections (bathrooms) — the hovering body kept its spawn
  height with 0.10 m clearance, so a 10 cm step is a wall; Habitat's agent rides the navmesh height (max_climb 0.2). Frame at
  the block: robot pressed against a vanity on a raised bathroom floor. Fix: `follow_floor()` in the evaluator — before each
  action query the navmesh height (geodesic server `/snap`) under the robot and, for MOVE_FORWARD, 0.25 m ahead; set the
  executor's z reference to the higher one and let the height hold lift the body (`settle_z`) before moving; `floor_dz_max`
  recorded per episode. The week-2 driver, ablation waiter and both slots were stopped; `c2p_subset200_r1` (10 eps) is invalid
  for the intended condition and will be deleted; test run `floortest` (00800 eps 10, 15; 00802 ep 3) in progress.
- 09:5x floor-following test (`logs/gz/floortest`): blocked forwards 27→0 (00800 ep 10), 29→1 (00800 ep 15, now success
  0.264), 41→0 (00802 ep 3); ep 10 rode the navmesh up 0.69 m (stairs) with 0 contacts; remaining failures are contact-free
  false stops. Step time rises to ~3.4 s on stairs (height settle before each move). Invalid `c2p_subset200_r1` deleted; week-2
  driver and ablation waiter restarted (r1 from scratch, floor following on). Habitat C0 at 50/200 (unaffected).
- 09:48 r1 restarted with floor following: first pair (00800 / 00802) stepping normally; ablation waiter queued behind the
  driver; Habitat C0 at 53/200. Hands off the GPU from here; periodic checks only.
- 10:2x **Habitat run deadlock**: at 09:43:48 the planner (planner1) stayed in WAIT_ACTION_FINISH while `habitat_evaluation.py`
  waited for `/habitat/plan_action` — one lost message on the rosbridge path, and ApexNav's Habitat loop has no recovery.
  Patched `habitat_evaluation.py` with a 60 s watchdog (re-sends ACTION_FINISH to nudge the FSM); run relaunched (resumes at
  ep 53 via continue.txt).
- 10:2x **r1 still blocked on stairs / coarse mesh**: per-episode blocked forwards 7/27/35/3/16 on 00800 eps 9/14/15/21 and
  00802 ep 3 (floor_dz_max up to 0.91 m = staircases; ep 14 nearly flat → decimated-mesh phantom contacts suspected).
  `follow_floor` now also samples the navmesh 0.45 m ahead (body front edge after the move) and caps the lift at 0.3 m/action.
  Driver + slots stopped again; test `floortest2` (decimated) vs `floortest2_fc` (full-res collision) on 00800 eps 9,14,15 and
  00802 ep 3 queued after the full-res conversions of those scenes. Decision after the test: baseline collision mesh.
- 10:34 the Habitat handshake deadlock recurred right after the resume and the new 60 s watchdog recovered it (planner
  WAIT_ACTION_FINISH → nudged with ACTION_FINISH → PLAN_ACTION → stepping resumed). Root cause is an occasionally lost
  `/habitat/plan_action` or `/habitat/state` message on the rosbridge/roslibpy path (Habitat mode publishes 640×480 RGB+depth as
  base64 JSON at each step); harmless to results in the synchronous Habitat loop, costs ≤60 s per event.
- 11:20 **collision-mesh comparison (`floortest2` decimated vs `floortest2_fc` full-res, floor following v2)**: decimated —
  blocked forwards 0/0/14/0 on 00800 eps 9/14/15 and 00802 ep 3 (ep 14 climbed 0.70 m of stairs with 0 contacts; ep 15 success
  0.727 despite 14 blocks); full-res — 2/12/5 blocked (4/13/9 contacts) on eps 9/14/3, ep 15 pending: the fine scan mesh snags the
  body more, not less. **Decision: baseline C2 keeps the decimated collision mesh + floor following v2**; full-res stays an
  ablation variant (with c20 / r23). All 36 `_fullcol` conversions finished (ALL_FULLCOL_DONE). Week-2 driver + ablation waiter
  restart automatically when the comparison ends (`scratchpad/restart_week2.sh`). Habitat C0 at 116/200, one watchdog recovery.
- 11:33 driver restarted (r1 pass 1: 34 scenes). The 11 records of scenes 00800/00802 from the 09:43 attempt (floor following
  with 0.25 m lookahead only) moved to `invalid_v1_lookahead/`; the runner's pass 2 reruns them with the final executor.
- 11:37 comparison complete: decimated 0/0/14/0 blocked (1/4 success) vs full-res 2/12/0/5 blocked (0/4 success) on 00800 eps
  9/14/15 and 00802 ep 3 — decision stands (decimated baseline). r1 running from scene pair 00803/00808 with the final executor;
  ablation waiter alive; Habitat C0 ≈120/200.
- 11:55 `gazebo_track/analysis/pair_subset.py`: pairs a multi-scene Habitat `record.txt` with a Gazebo subset run. Note the
  subset dataset (`make_subset_datasets.py`) renumbers Habitat episode ids 0..n−1 per scene in subset-list order, so the join is
  positional (category cross-checked); all 133 Habitat episodes so far match. Final pairing once r1 and C0 are complete.
- 12:06 r1 (final executor) at 15 valid episodes: SR 80.0, SPL 35.8, 0.7 blocked forwards and 1.1 contacts per episode; 0
  perception stalls and 0 server errors since the restart; Habitat C0 152/200 (1 watchdog recovery). Load ≈21 on 32 cores with
  two Gazebo slots + Habitat + servers; GPU 11.7 GB / 68 %.
- **12:50 Habitat C0 on the frozen 200-episode subset complete** (`ApexNav/videos/c0_subset200/record.txt`, parsed to
  `logs/c0/c0_subset200.json`): **SR 76.5 %, SPL 39.4 %, SoftSPL 42.4 %, DTG 1.14 m** (n=200; 2.5 h wall, 1 watchdog recovery).
  Per category SR/SPL: bed 88.2/50.8, chair 82.4/41.1, plant 51.5/18.5, sofa 81.8/44.8, toilet 84.8/47.7, tv_monitor 69.7/32.9.
  Failure types: 24 false positives, 6 step-outs, 9 false negatives, 3 no-frontier, 4 stuck, 1 infeasible. Consistent with
  ApexNav's published HM3D-v2 level → the rosbridge/shim Habitat baseline is sound at scale. Trailing "Unexpected error occurred:"
  (empty) is printed after the last episode by the script's shutdown path — harmless.
- 12:55 interim pairing C0 vs r1 (31 common episodes, `pair_subset.py`): SR 71.0 % (Habitat) vs 74.2 % (Gazebo), agreement 84 %,
  Habitat-only 2 / Gazebo-only 3, SPL 34.1 vs 32.7 — the scene-00861 parity result holds so far across scenes.
- 13:45 r1 at 46 valid episodes: SR 76.1 / SPL 39.1; paired with C0 on the same 46: Habitat 73.9 / 37.5, agreement 80 %,
  Habitat-only 4 / Gazebo-only 5. One isolated 15 s perception wait since 13:00, no server errors. Load ≈6 with Habitat finished.
- **14:5x planner memory leak.** The harness killed my periodic check for low host memory (transient spike; 53 GB used / 70 GB
  available at inspection). Real cause underneath: ApexNav's `exploration_node` grows ≈0.2 GB per episode (planner1 13.0 GB after
  200 Habitat episodes; planner0/2 10.8/11.5 GB after ~50) — maps/clouds are not released on EPISODE_FINISH. planner1 stopped
  (Habitat done). New `gazebo_track/scripts/planner_janitor.sh <run>`: restarts planner0/planner2 in parallel at every
  "slot0 -> …" pair start (both slots are in their 30 s sensor warm-up; ~12 s restart; loopback DDS re-applied). Armed for r1;
  the driver's later runs (r2, r3, C3, ablation) need the janitor re-armed per run name — folded into the driver later (the
  running driver script must not be edited).
- 15:0x `gazebo_track/scripts/janitor_supervisor.sh` follows the driver logs ("start <run>") and re-targets the planner janitor
  to the active run (r2, r3, C3, ablation runs), so the planner restarts at pair boundaries continue across the whole chain.
- 14:15 janitor validated: at the 00827/00829 pair start both planners (11.2 / 11.9 GB) were recreated within 1 s inside the
  sensor warm-up window; memory back to 1.5–1.8 GB; both evaluators connected normally and are stepping. Planner memory is now
  bounded per scene pair (≤ ~3 GB growth). r1 at 57 valid episodes (SR 70.2 %).
- 14:30 memory after the janitor: 22 GB used / 101 GB available. One r1 record (00824 ep 2) was flagged by the stall rule for 4 × 15 s
  waits at steps 0–3 — perception warm-up when both slots' perception nodes start together against the shared servers, then a
  normal, successful episode. `aggregate.perc_stalls` now ignores the first 5 steps (startup grace); the running lockstep passes
  pick the rule up immediately (they import aggregate.py per call).
- 14:50 started the paper plan `docs/paper/PAPER_PLAN.md` (thesis, contributions, section outline, tables T1–T9 + A1, figures
  F1–F11 with data sources and status, statistics, numbers in hand, remaining experiments, writing tasks). Preliminary figures
  rendered by `docs/paper/make_prelim_figures.py` (apexnav env): `figures/figA_00861_outcomes.*` (outcome matrix + CI bars),
  `figures/figB_subset_per_category.*` (73 paired subset episodes so far). Re-run the script as runs complete.
- 15:27 r1 at 83 valid episodes (16 scenes): SR 68.7 / SPL 35.4; paired with C0 on the same 83: Habitat 77.1 / 42.3, agreement
  75 %, Habitat-only 14 / Gazebo-only 7 — the cross-scene gap is currently ≈8 SR points (wider than on 00861; repeats decide).
  Memory 24 GB used; janitor cycling planners at every pair; 0 server errors. One record flagged (00839 ep 2) — inspected below.
- 15:30 flagged record 00831 ep 2: 15 s waits at steps 4–7 (first episode of the slot run; perception warm-up), then normal and
  successful → startup grace in `aggregate.perc_stalls` widened from 5 to 10 steps. A genuine stall still invalidates an episode
  (≥3 stalled steps after step 10). All 84 r1 records valid under the new rule.
- 15:35 drafted paper §3 (benchmark construction) and §4 (executor semantics) in `docs/paper/draft_sections.md` — both rest on
  completed work; numbers marked [prelim] are refreshed at milestones.
- 15:40 drafted §5 (experimental setup) and Appendix A (infrastructure faults table) in `docs/paper/draft_sections.md`.

### 2026-09-15 16:xx — host powered off mid-r1; stack resumed as systemd user units; paper §1–2 drafted

- **15:44 clean power-off** (journal: `Reached target System Power Off`, no MCE/oops/oomd lines — not a crash), boot at 16:03.
  r1 was mid-pair (00843 / 00844); 91 valid r1 records survived (episodes are written only at episode end, nothing partial).
  Post-reboot checks all OK: driver 595.91.07 kernel == userspace, 17 nvidia packages held, `cpu-perf-cap` applied (80),
  `/etc/sysctl.d/60-cyclonedds.conf` persisted (rmem_max 2 GiB), rasdaemon active, `verify_setup.sh` all OK.
- New **`gazebo_track/scripts/resume_week2_stack.sh`** (idempotent): starts the 4 VLM servers + geodesic server, planner0/planner2,
  waits for the 5 service ports, then janitor supervisor → week-2 driver → collision-ablation waiter. Every group is a transient
  **systemd user unit** (`gz-vlm-servers`, `gz-geodesic`, `gz-janitor`, `gz-week2`, `gz-week2b`) with its own cgroup, so
  systemd-oomd can no longer take the terminal, the servers and the chain down together (11 Sep lesson), and nothing depends on
  a session scratchpad any more (the 11:20 `restart_week2.sh` lived in `/tmp` and was lost at this reboot). Inspect with
  `systemctl --user list-units 'gz-*'`, stop the chain with `systemctl --user stop gz-week2 gz-week2b gz-janitor`.
- 16:15 stack up in 15 s (servers had cached weights); driver resumed `c2p_subset200_r1` pass 1 with 20 scenes still
  missing episodes (first pair 00800 eps 3,9,10,14,15,21,26 / 00802 eps 1,3,6,8,17 — the records moved to
  `invalid_v1_lookahead/` at 11:33, now rerun with the final executor). Both slots stepping at ~1.4 s/step, perception waits
  ≤0.3 s, 0 errors; GPU 11.7 GB / 44 %, host 20 GB used. Janitor re-armed for r1 (`active run -> c2p_subset200_r1`).
  Expected: r1 done ≈ 21:30–22:00, then E-B (30 min), r2 ≈ 08:00 on 16 Sep, r3 ≈ 18:00, C3 after; ablation waits for the driver.
- **Paper** (`docs/paper/`): §1 Introduction, §2 Related work (2.1 protocol, 2.2 zero-shot VLM ObjectNav, 2.3 sim-to-real /
  sliding, 2.4 ROS + Gazebo ObjectNav, 2.5 evaluation methodology) and Table 1 (parity checklist, §3.6) added to
  `draft_sections.md`; `refs.bib` created (46 entries keyed to the placeholders; 17 marked VERIFY = arXiv id known, title/author
  to check). `PAPER_PLAN.md` §8 lists what is still to write (§6–8, abstract; figures F1, F3).
- 16:2x–16:4x paper tooling while r1 runs (all CPU-only, `apexnav` env): `gazebo_track/analysis/paper_tables.py` generates
  T2 (00861 executor conditions incl. C1, exact McNemar, Wilcoxon on SPL, failure taxonomy, repeat agreement) and T3/T4/T5/T9
  for the subset from whatever repeats exist (`docs/paper/tables/`, plus `paired_subset.csv` and `numbers.json`). Found and
  fixed on the way: ApexNav's "seconds spend in this task" is *cumulative* (record.txt is newest-first), so per-episode wall
  time = difference of consecutive values (Habitat C0 subset: 61 s/episode; 00861: 109 s). Figures: `docs/paper/make_fig_overview.py`
  (Fig. 1) and `make_fig_executor.py` (Fig. 3: wedge frame `c2_gt_00861` ep 4 step 101 + GT trajectory from evaluator.log +
  action strip; ride-up sketch from the wall-test numbers; blocked-forward tiers from the floortest records and the superseded
  first-attempt counts; contract flow). Draft text: §6 skeleton, §7 Discussion, §8 Conclusion, abstract added to
  `docs/paper/draft_sections.md`. Prelim figures refreshed (101 pairs).
- Interim reading of r1 at 101 paired episodes (prelim, one repeat): Gazebo 66.3 vs Habitat 74.3 SR, agreement 76 %, Habitat-only
  16 / Gazebo-only 8, McNemar p = 0.15; SPL 34.8 vs 39.4 (Wilcoxon p = 0.06). The deficit sits in `toilet` (94 → 71 %, n = 17);
  other categories within ~6 points. 7 of 101 Gazebo episodes still have ≥ 10 blocked forwards under the final executor
  (bathroom doorways / fixtures), so a residual collision-model effect exists across scenes even though it vanished on 00861.
  Failure classes: false-positive stops 24/200 (Habitat) vs 27/101 (Gazebo) — the false-positive *rate* is higher in Gazebo
  so far (12 % vs 27 %); check whether that holds at n = 200 and whether E-B explains it.

## 2026-09-19: week-2 chain complete (unattended 15–17 Sep), full-subset results change the thesis; week 3 launched

- **Chain timeline** (`logs/gz/week2_driver.log`, `week2b_ablation.log`): r1 complete 15 Sep 21:39 → E-B 20 scenes × 12 poses
  21:39–22:14 → r2 complete 16 Sep 08:05 → r3 complete 18:24 → C3 (slam) complete 17 Sep 03:39 → collision ablation (6 runs,
  22 eps each) 03:41–13:18. All 200/200 valid in every subset run, 22/22 in every ablation run, **zero quarantines**, zero
  infra restarts. Host idle from 17 Sep 13:18 to 19 Sep 08:57 (no reboot; planners up 44 h; servers up).
- **Results (tables regenerated with `paper_tables.py`, now also T5b gap composition, T6, T7, T8):** Habitat C0 76.5 / 39.4;
  Gazebo C2 (final executor, GT pose) 64.0 / 65.0 / 63.0 SR → **64.0 ± 1.0**, SPL 32.8 ± 1.6; McNemar p < 0.001 in each repeat
  (Hab-only 32–38 vs Gz-only 9–11); agreement 76–80 %; repeat-to-repeat agreement 80–81 %, identical in all three 71 %.
  Gap composition: false-positive stops +10.7 pp (24 → 43–48 episodes, mostly contact-free), planner-stuck +4.7, step budget
  +1.0, no-frontier −3.5. Wedged (≥10 blocked fwd) 18–20 per repeat. Every category drops (toilet −19 … plant −7). Per scene:
  Gazebo below Habitat on 28/36, above on 5 (incl. **00861 +11** — the reference scene was among the most favourable), equal 3;
  scene-level Spearman 0.61. C3 slam: 51.5 / 28.2 (−12.5 more; contacts 8.6, 35 wedged, 60 FP stops). Ablation (22 eps):
  decimated 78.8 ± 10.5, full-res+c20 77.3 ± 7.9, full-res+r23 66.7 ± 10.5 (contacts 4.6); Habitat 77.3 on those episodes.
  E-B: Gazebo darker by a global gain of 1.65; SSIM 0.65 → 0.86 matched; BLIP-2 r 0.87 → 0.91, mean shift +0.018 → +0.004;
  YOLO label sets identical on only 52 % of poses.
- **Thesis revised** (PAPER_PLAN §1): the 15 Sep reading "Gazebo matches Habitat within noise once the executor is fixed" held
  only on scene 00861. Two gaps: the executor removes the catastrophic one; a systematic 12.5-point residual remains, dominated
  by contact-free false-positive stops and accompanied by renderer-level perception differences (higher ITM scores, different
  labels). Causal test still needed: C2 with an exposure-matched bridge (gain ≈ 1.65 on RGB before the perception stack).
- **Paper**: §6 Results written in full; §1 findings, §7 (7 subsections), §8, abstract rewritten; figures F6 (agreement),
  F7 (repeatability), F8 (renderer), F9 (taxonomy), F10 (collision), F11 (timing), F12 (per-scene gap, new) via
  `docs/paper/make_result_figures.py`; figA/figB refreshed (200 pairs). Fixed in `paper_tables.py`: T7 variable clash; ad-hoc
  globs must filter directories (`c2p_subset200_r*` also matches the `.driver.log` files).
- **08:57 week 3 launched** (`gazebo_track/scripts/week3_driver.sh` as unit `gz-week3`): Habitat C0 *repeat* on the subset
  (planner1 :9091, `videos/c0_subset200_rep1`, `logs/c0/habitat_subset200_rep1.log`) concurrently with the **contact-abort
  executor on the full subset** (`c2c_subset200_r1`, BLOCK_MODE=contact = original executor, two slots, own planner janitor;
  the week-2 janitor supervisor was stopped). Expected: Habitat ≈ 11:30, contact run ≈ 20:00–23:00. Lesson (exit 144 again):
  a launcher whose command text contains a script name that the launched script later `pgrep -f`s kills the launching shell —
  write the file in one command, launch in another.
- 09:3x **exposure-matched condition implemented and queued.** `habitat_iface_bridge` gets a `rgb_gain` parameter (default 1.0 =
  unchanged; applied as `clip(rgb * gain, 0, 255)` exactly like `render_parity.py --match-brightness`), `sim.launch.py` passes
  `rgb_gain:=` (ParameterValue float), `run_gz_episodes.sh` forwards `RGB_GAIN`. Packages are installed with `setup.py develop`
  (symlinks), so the change is live at the next container start; syntax checked on host and in the container. `week4_driver.sh`
  (unit `gz-week4`) waits for `gz-week3`, runs a 1-episode smoke (`c2g_smoke`, RGB_GAIN=1.65) and asserts the first saved frame is
  1.25–1.95× brighter than the same frame of `c2p_subset200_r1`, then runs `c2g_subset200_r1..r3` (progress executor, GT pose,
  gain 1.65). If the false-positive excess disappears, the residual gap is rendering-through-thresholds; if not, viewpoint
  divergence / narrow-passage geometry remain.
- 09:4x **Decision (user): WMNav is out of Paper 1.** C4 removed from the draft (three contributions), plan updated; the WMNav
  Table II sweep, its resume code and the ROS 2 port stay parked as follow-up work. Remaining paper work: fold in week 3 / week 4,
  verify the 17 VERIFY bib entries, LaTeX manuscript, Fig. 2, internal review, artifact checklist.
- 09:3x–09:4x paper: bibliography verified against arxiv.org (14 entries), MDPI/PubMed (Sensors 2026: Das, Hussain, Nawaz) and
  Springer/dblp (RoboCup 2024 chapter: Duarte et al.); arXiv 2507.01667 turned out to be Monaci et al., "What does really matter
  in image goal navigation?" — not a sliding replication — so §2.3 now cites it only for "simulator shortcuts change what
  end-to-end policies learn". Fig. 2 (scene/episode matching) rendered from the 00861 E-B pairs + navmesh top-down.
  **LaTeX manuscript**: conda env `tex` (tectonic 0.17 + pandoc); `docs/paper/latex/build_tex.py` converts the Markdown draft and
  `docs/paper/tables/*.md` into IEEEtran journal `main.tex` (citations `[key]` → \cite, "Table N"/"Fig. N" → \ref, pipe tables →
  adjustbox tabulars, T5b merged into Table V, untitled figure copies via NOTITLE=1 FIGDIR=...); `tectonic main.tex` → 13 pages,
  0 undefined refs/cites. Lessons: a raw `%` in a caption comments out the rest of the line ("File ended while scanning use of
  \@xdblarg"); hard-coded float numbers in prose diverge from LaTeX's numbering — always \ref.
- 09:4x `docs/paper/ARTIFACT_RELEASE.md`: what is released (pipeline, HabitatBot, bridge/evaluator, runners, analysis, subset
  definitions, per-episode records, ApexNav GPL-3.0 patch series), what is not (HM3D meshes/worlds, weights, full frame dumps),
  and the pre-release checklist (path cleanup, pins, secret scan, Zenodo). Wide manuscript tables pruned to the columns the text
  uses (`DROP_COLS` in `build_tex.py`). Week 3 at 09:40: contact-abort 20/200 valid (SR 50 %, 7 wedged), Habitat repeat 47/200.
  Next session: when `gz-week3`/`gz-week4` finish → `paper_tables.py`, `make_result_figures.py` (+ NOTITLE copy), `build_tex.py`,
  tectonic; update §4.2/§5.3/§6.4/§6.8/§7.3/§7.4 with the contact-abort, Habitat-repeat and exposure-matched results.
- 11:0x–11:3x page budget: main manuscript 13 → **10 pages**, supplement 5 pages. Moves: T4/T7/T8, parity checklist (T1) and the
  fault table to the supplement (S1–S5); Figs. 4, 5, 11, 2 to the supplement (S1–S4); single-column variants of Figs. 7, 9, 10, 11;
  wide tables pruned to the columns quoted in the text; prose tables rendered with content-sized `p{}` columns (legible) instead of
  `adjustbox` scaling; §2 shortened by a quarter, §7.4–7.5 tightened, Fig. 1/3 narrowed. Habitat repeat 144/200 at 11:27
  (55 s/episode), contact-abort run 57/200 (SR 54.4 %).
- **12:35 Habitat C0 repeat complete** (`videos/c0_subset200_rep1`, parsed to `logs/c0/c0_subset200_rep1.json`; 3.5 h, 3 handshake
  watchdog recoveries): SR 74.5 / SPL 38.5 / SoftSPL 41.4 vs 76.5 / 39.4 / 42.4 in the first run; outcome agreement 94.0 %
  (8 Habitat-only vs 4 repeat-only, McNemar p = 0.39), per-episode SPL sd 1.9 points. Gazebo repeats: 80.7 % pairwise, SPL sd
  10.6. Reading: Habitat is not deterministic under the real-time ROS planner, but two thirds of Gazebo's flip rate is created by
  the physical loop, and the 20–24 % Habitat–Gazebo disagreement is far above Habitat's 6 % repeatability floor. Folded into
  T3 (row), T9 (text line), §1, §5.3, §6.5, §7.4 and the abstract; manuscript rebuilt: 10 pages exactly (last page full), so the
  contact-abort paragraph tonight will need a compensating trim. Contact-abort run at 88/200 (SR ≈ 56 %) at 12:30.
- **17:16 week 3 finished** (`gz-week3`): contact-abort executor on the full subset (`c2c_subset200_r1`, 200/200 valid, 8.3 h):
  SR 53.5 / SPL 30.1 / SoftSPL 36.8, agreement with Habitat 70 % (53 Habitat-only vs 7 Gazebo-only), 16.9 blocked forwards and
  17.1 contacts per episode, **54 wedged episodes (27 %)**, planner "stuck" verdicts 53, false-positive stops 35 (episodes wedge
  before they can false-stop). Against the final executor (64.0 ± 1.0) the contract is worth **10.5 points at scale** (39 on
  00861) — about half of the 23-point gap of a naive port; the other half is the 12.5-point residual. Folded into T3 (row), T5
  (column), Fig. 9, §1, §4.2, §6.4, §7.1, §8, abstract and the plan's thesis. Manuscript trimmed back to 10 pages (a few
  redundant sentences; Figs. 6/12 at 0.9 text width). No `[in progress]` markers remain in the draft.
- **17:22 week 4 started** (`gz-week4`): smoke check passed — first frame of 00800 ep 3 with RGB_GAIN=1.65 has mean 143.9 vs 87.2
  in r1 (ratio 1.65) — then `c2g_subset200_r1` (exposure-matched bridge, progress executor, GT pose) on two slots; r2, r3 follow.
  Expected r1 ≈ 03:30 on 20 Sep. Fold-in is automatic in `paper_tables.py` (rows "Gazebo C2, exposure-matched bridge r*" in T3,
  columns in T5); §6.8/§7.3 then need the causal-test verdict written.

## 2026-09-20: exposure-matched C2 (week 4) — the causal test says "not exposure"

- Week 4 timeline (`gz-week4`): smoke 17:17–17:22 on 19 Sep (frame ratio 1.65), `c2g_subset200_r1` 17:22 → 02:54, r2 → 12:32,
  r3 running (57/200 at 15:24, done ≈ 22:00). **r1/r2: SR 64.0 / 65.0, SPL 32.2 / 33.4, false-positive stops 44 / 45, wedged
  17 / 18, contacts 3.8 / 4.4 per episode — identical to the baseline C2 (64.0 / 65.0 / 63.0, FP 43–48, wedged 18–20).**
  Paired exposure-vs-baseline: agreement 76–78 % (baseline-vs-baseline 80–81 %), discordant ≈ 22/22, McNemar p ≥ 0.65,
  Wilcoxon p ≥ 0.36; pooled 64.5 vs 64.0 vs Habitat 76.5. Per-category shifts within noise. Exposure r1 vs r2 agreement 74 %.
- **YOLO on brightness-matched renders** (`gazebo_track/analysis/yolo_matched.py`, offline from the saved E-B pairs, 240 poses;
  Habitat re-detection 100 % consistent): identical label sets 50.8 % (raw 51.7 %), Jaccard 0.69 (0.70). The detector reports
  *more* target-class objects in Gazebo (chair 67 vs 62, plant 43 vs 36, couch 53 vs 51, tv 27 vs 24); target-class labels only
  in the Gazebo render 45 raw / 51 matched vs only in Habitat 25 / 20. → The false-positive excess is appearance/rendering
  beyond brightness (unlit decimated scan: texture filtering, no shading, seams) plus viewpoint divergence — not exposure.
  Written into §1, §6.8, §7.3 (rewritten), §7.6, §7.7, §8, abstract; T8 gets the matched-YOLO summary; T3/T5 get the exposure
  rows/columns (incomplete runs are filtered out of the manuscript tables and Fig. 9 until complete).
- Proposed decisive follow-up (not run): **render swap** — Gazebo physics with Habitat's renderer at the same pose (habitat-sim
  render in the host geodesic-server process, published on /habitat/camera_rgb). Separates appearance from viewpoint divergence.
- 15:3x–16:0x **render-swap condition implemented ("C2-hr")**: `gazebo_track/objectnav_evaluator/host/render_server.py` (habitat-sim
  renders the HM3D scene at the Gazebo robot's GT pose: 640×480, HFoV 79°, camera 0.88 m, sensor-node pitch = −tilt; p_hab =
  (−y, z, −x)_ros, yaw identical; 3–27 ms per frame, mean 12 ms), bridge parameter `render_url` (falls back to the Gazebo frame and
  counts failures), launch arg `render_url:=`, `RENDER_SWAP=1` in `run_gz_episodes.sh` (starts one server per slot on :877$SLOT,
  waits for /health, stops it at the end). Standalone test on 00800 ep 3 at the nominal start pose: correct-tilt render vs the
  Gazebo frame MAD 35.6 after brightness matching (wrong tilt: 59.0); Habitat is 1.70× brighter. `week5_driver.sh` (unit
  `gz-week5`, waits for `gz-week4`): 1-episode smoke with brightness-ratio + render-failure checks, then `c2h_subset200_r1`, `r2`.
  Evaluator action ids are `[stop, move_forward, turn_left, turn_right, look_down, look_up]` (4 = look_down) — noted because the
  first test used the standard habitat-lab order and rendered the ceiling.
- 15:4x render-swap alignment check (00800 ep 3 start pose vs the saved Gazebo frame `step_001.png`): brightness-matched MAD by
  Habitat pitch −30°/−26°/−23°/−20°/−17°/0°: 35.6/21.9/14.4/27.7/35.7/66.6 → best at −23°, i.e. the saved Gazebo frame was
  captured before the tilt joint finished its 30° move (frames are the bridge's last message, ≤0.25 s old); yaw-offset sweep is
  minimal at 0 (27.7 vs 31–34 at ±0.08–0.15 rad). Conventions confirmed (E-B had already shown matched SSIM up to 0.98 at
  identical poses). **`gz-week5` launched 15:36** (waits for `gz-week4`, then `c2h_smoke` → `c2h_subset200_r1`, `r2`; ≈ 22:00 →
  08:30 → 18:30 on 21 Sep). Week-4 r3 at 61/200.
- **22:2x post-mortem (my fault): week-4 r3 and the week-5 smoke died on 20 Sep 16:24–16:27.** My 15:35 edit of `run_gz_episodes.sh`
  added `render_url:="$RENDER_URL"` to the sim launch; with RENDER_SWAP off the value is empty and `ros2 launch` rejects
  `render_url:=` as "malformed launch argument", so every gzsim container started after the edit exited at once (evaluator
  `docker exec` → "container is not running", three quick passes, driver moved on: r3 stopped at 70/200 valid, SR 65.7).
  The week-5 smoke then failed for a second reason: the render-server subshell sourced conda under `set -eu`
  (`activate-binutils: ADDR2LINE: unbound variable`). Fixes: `${RENDER_URL:+render_url:="$RENDER_URL"}` and `set +eu` in that
  subshell; launch tested with and without the argument (bridge falls back and logs "render swap failed" when no server).
  Lesson: syntax checks do not cover launch-argument parsing; never edit the episode runner while a chain is running without a
  one-container launch test. Units restarted 22:3x: `gz-week4` resumes r3 (130 episodes, ≈ 04:00), then `gz-week5` smoke +
  `c2h_subset200_r1` (≈ 14:40) + `r2` (≈ 01:10 on 22 Sep). Check-ins rescheduled to 04:52, 09:52, 15:22, 01:52.

## 2026-09-21: exposure condition final; render-swap run started

- 04:48 week 4 finished: `c2g_subset200_r3` 200/200 valid, SR 66.5 / FP 43 / wedged 16 → **exposure-matched C2 over three repeats:
  SR 64.0 / 65.0 / 66.5 (65.2 ± 1.3) vs baseline 64.0 ± 1.0; SPL 32.7 ± 0.6 vs 32.8 ± 1.6; FP stops 43–45 vs 43–48; wedged 16–18
  vs 18–20; agreement with baseline runs 76–80.5 %.** Folded into T3/T5/F9, §1 (65.2 ± 1.3), §6.8 (three-repeat wording), plan;
  manuscript rebuilt, 10 pages.
- 04:49 week 5 started automatically: smoke `c2h_smoke` (RENDER_SWAP=1) passed at 04:53 — first frame mean 148.5 vs 87.2 in the
  Gazebo reference (ratio 1.70), 0 render-swap failures, episode 00800/3 success SPL 0.73 in 118 steps (Gazebo C2 r1: success).
  `c2h_subset200_r1` running since 04:53:44 (36 scenes, render server per slot on :8770/:8772). Expected done ≈ 15:00; r2 ≈ 01:30
  on 22 Sep. Check-ins: 09:52 (health), 15:22 (fold r1 + §7.3 verdict), 01:52 (fold r2, final status).
- 09:2x **navigation videos** (user request): `docs/paper/make_videos.py` builds time-lapse mp4s from the saved frames (every 10 steps
  + final) and the logged poses (every ~5 steps): per run one row = top-down navmesh with the growing trajectory, start/goals/view
  points, blocked-step marker + the latest agent frame; verdict shown at the end. Produced in `docs/paper/videos/`:
  `wedge_vs_contract_00861_ep4.mp4` (contact-abort vs final executor, 12 s), `false_positive_00823_ep6.mp4` (Habitat-solved
  toilet episode: C2 vs exposure-matched, 20 s), `render_swap_00800_ep3.mp4` (Gazebo vs Habitat renderer, 8 s). 1152×884, 4 fps,
  libx264 (pad filter for even dimensions). Full-frame-rate egocentric + chase-camera videos need a dedicated run with
  `frame_every=1` (and a chase camera in the robot SDF) in the GPU gap after week 5. Render-swap r1 at 88/200 (SR 67.0), 0 render
  failures.
- 09:52 health check (scheduled): `gz-week5` active, `c2h_subset200_r1` at **94/200 valid — SR 64.9, SPL 36.8, FP stops 17,
  wedged 10, contacts 4.6/ep**; newest evaluator log 8 s old; 0 render-swap failures in the newest sim logs; only :8772 listening
  because slot 0 had finished scene 00835 (its render server is stopped per scene) while slot 2 works on 00839 — normal lockstep.
  Interim reading: SR equal to the baseline (64.0), false-positive stops possibly fewer (17/94 ≈ 18 % vs 22–24 %), wedges same —
  wait for 200. No action taken.
- 10:0x reading package for the user: `docs/paper/README.md` index; dated PDFs `docs/paper/DRAFT_main_2026-09-21.pdf` (10 pp) and
  `DRAFT_supplementary_2026-09-21.pdf` (7 pp); `docs/paper/make_html.py` → `docs/paper/html/draft.html` (self-contained: text from the
  Markdown master, 12 figures as JPEG data URIs, generated tables, 3 videos; 3.8 MB), published as private artifact
  https://claude.ai/artifact/GnUj9FrrAzH1WnHpNjQThx (republish the same file to update).
- **15:2x render swap r1 complete** (`c2h_subset200_r1`, 200/200, 0 render failures, 10.5 h): SR 62.5 / SPL 33.0 / SoftSPL 36.9,
  FP stops 45 (33 with zero blocked), stuck 10, wedged 18, contacts 4.2, blocked 3.6 — the baseline again. Paired: vs Habitat
  agreement 77 %, 37 Habitat-only vs 9 swap-only (p < 0.001); vs C2 r1/r2/r3 agreement 75.5/75.5/76.5 %, McNemar p 0.78/0.57/1.0,
  Wilcoxon p 0.39/0.74/0.20. Per category noise-level shifts. **Rendering is excluded entirely (exposure and appearance).**
  r2 stopped at its first pair (would only repeat a null result; partial dir parked as `logs/gz/_aborted_c2h_r2`, frames are root-owned).
- **New protocol difference found while explaining the residual: perception cadence.** The bridge publishes at 4 Hz during motion,
  so the perception node processes ≈5 frames per step (5.6 / 5.1 / 5.0 on scenes 00803 / 00821 / 00861, from "Computed cosine
  score" lines vs steps) against exactly one per step in Habitat mode — five times the detections per step, several from
  mid-action viewpoints. Disclosed in §3.4 and Table 1; hypothesised in §6.8/§7.3 alongside viewpoint divergence.
  Implemented `publish_mode=per_step` in the bridge (subscribes to /habitat/state; releases one observation on READY(0) and
  ACTION_FINISH(2)), launch arg `publish_mode:=`, `PUBLISH_MODE` env in the runner (always passed, default continuous). Parse-checked
  in the container. `week6_driver.sh` (unit `gz-week6`): smoke with rgb_frames/steps ∈ [0.7, 1.6] and ≤3 perception timeouts,
  then `c2s_subset200_r1`, `r2`. Launched 15:3x. Check-ins: 20:52 health, 02:52 (22 Sep) fold + verdict.
- Paper: §6.8 "Neither is appearance" paragraph, §7.3 rewritten (rendering excluded; viewpoint divergence vs cadence), §1/§8/abstract
  clauses, §3.4 and Table 1 disclose the cadence; plan thesis updated; manuscript rebuilt; reading page rebuilt.
- 15:2x–15:3x per-step cadence smoke #1 failed as designed to be caught: every step waited the full 15 s for perception. Cause: the
  evaluator waits for the post-action perception result *before* publishing ACTION_FINISH, and my bridge released the single
  observation only on ACTION_FINISH → deadlock (the shim's synchronizer and QoS were fine; manual triggers released one frame each).
  Fix: evaluator publishes `/evaluator/observe` (Int32 step) right after each executed action; bridge `per_step` releases one
  observation on that topic and on READY(0) only; the saved camera frame now comes after the perception wait (post-action frame in
  both modes). Parse-checked in the container; `gz-week6` relaunched 15:31 (smoke → `c2s_subset200_r1`).
- **15:35 per-step cadence smoke passed**: 96 steps, 96 observations received (1.00 per step vs ≈5 in continuous mode), 0 perception
  timeouts, episode 00800/3 success SPL 0.85. `c2s_subset200_r1` started 15:35:27 (two slots, PUBLISH_MODE=per_step); expected
  done ≈ 02:00 on 22 Sep (per-step waits are short, so possibly faster). Check-ins 20:52 / 02:52.
- 20:52 health check (scheduled): `gz-week6` active, `c2s_subset200_r1` (one observation per step) at **93/200 valid**, newest log 8 s
  old, 1.00 frame/step, 0 perception timeouts, 274 s/episode. **Interim: SR 72.0, SPL 38.3, FP stops 16 (17 %), wedged 7 — on the same
  93 episodes the baseline repeats score 68.8 / 62.4 / 66.7 (mean 65.9) with 21–23 FP stops and 6–8 wedged.** Cadence therefore
  looks like it removes part of the residual (≈+6 points, ≈25 % fewer false-positive stops) with wedges unchanged; at 93 episodes
  the per-episode noise is still ±5 points, so no claim before 200. No action taken.

## 2026-09-22: perception cadence explains most of the residual

- **02:13 `c2s_subset200_r1` complete** (one observation per action; 200/200 valid, 1.00 frame/step, 0 perception timeouts, 10.6 h):
  **SR 71.5 [65.5, 77.5] / SPL 36.3 / SoftSPL 39.6; FP stops 37 (29 zero-blocked), stuck 6, step budget 13, wedged 12, contacts 2.8,
  blocked 2.2/ep**, steps 173, 285 s/ep. Baseline C2: 64.0 ± 1.0, FP 43–48, stuck 12–15, wedged 18–20, contacts 4.2. Paired: vs
  Habitat agreement 82.0 %, 23 Hab-only vs 13 per-step-only, McNemar p = 0.13 (n.s.), Wilcoxon SPL p = 0.25; vs C2 r1/r2/r3 agreement
  78.5/78.5/81.5 %, per-step-only 29/28/27 vs C2-only 14/15/10, McNemar p 0.032/0.066/0.008. Per category (Hab/C2/per-step):
  bed 88/77/74, chair 82/68/79, plant 52/44/55, sofa 82/69/73, toilet 85/66/82, tv 70/60/67; better than the C2 mean on 22 scenes,
  worse on 9. **Gap accounting: Habitat 76.5 → C2 64.0 → per-step 71.5: cadence = 7.5 of the 12.5 residual points; 5 remain (n.s.).**
  Mechanism reading: five detections per step make the planner commit earlier to approaching candidates → more stuck verdicts,
  contacts and wedges in cluttered rooms, plus more false-positive stops; one observation per action removes most of that.
  r2 started 02:13 (≈ 13:00). Written into §1 (three-part decomposition), §6.2, §6.8 ("Cadence is most of it"), §7.1, §7.3
  (rewritten), §7.6, §7.7 (new item 7: state and match the perception cadence), §8, abstract; plan thesis rewritten.
- 03:1x manuscript rebuilt with the cadence result: 10 pages after trimming three clauses and narrowing Figs. 1/3 to 0.72 text width;
  supplement 8 pages; dated PDFs now `docs/paper/DRAFT_*_2026-09-22.pdf`; reading page republished (artifact version 3).
  `c2s_subset200_r2` running (fold-in check 13:52).
- **12:18 `c2s_subset200_r2` complete; week 6 finished; all planned experiments done.** Per-step cadence over two repeats:
  SR 71.5 / 75.0 (73.2 ± 2.5), SPL 36.3 / 37.0 (36.6 ± 0.5), FP stops 37 / 39, stuck 6 / 2, wedged 12 / 10, contacts 2.8 / 2.6,
  blocked 2.2 / 2.1. vs Habitat: agreement 82.0 / 79.5 %, discordant 23:13 / 22:19, McNemar p 0.13 / 0.76, Wilcoxon SPL p 0.25 /
  0.16 (not significant). vs each baseline repeat: per-step wins 27–38 vs 10–16, p ≤ 0.066 in all six pairings (≤ 0.032 in five).
  r1 vs r2 agreement 82.5 %, SPL sd 7.1. Category (Hab/C2/per-step): bed 88/77/72, chair 82/68/84, plant 52/44/58, sofa 82/69/71,
  toilet 85/66/82, tv 70/60/73; per scene better than C2 on 26 / worse 7; vs Habitat below on 14, above on 10.
  **Gap accounting: Habitat 76.5 → C2 64.0 → per-step 73.2 = cadence 9.2 of 12.5 points; 3.2 remain (n.s.).** Updated §1, §6.2,
  §6.8, §7.1, §7.3, §7.6, §7.7, §8, abstract, plan thesis; PDFs and reading page rebuilt. Planner containers stopped (GPU idle:
  servers only, 9.3 GB). Remaining paper work: author list/acknowledgements, internal review read, release checklist; optional
  experiments: trajectory replay (viewpoint divergence, host-only), Fig. 3(b) wall-test trace, full-rate videos.

## 2026-09-22 16:05 — paper legibility pass, style rules and validator

- **Print-size figures.** `docs/paper/make_print_figures.py` regenerates Fig. 1 (overview), Fig. 2 (executor), Fig. 3
  (agreement) and Fig. 6 (renderer) at 7.1 in with 6–7.5 pt type, so they are placed at native width (scale 1.00) instead of
  being shrunk from 11–14 in (which printed 3–4 pt text). Overlaps fixed: Fig. 1's interface labels had run into the boxes
  (corridor between the columns widened, labels shortened to two lines at 6 pt, full topic names left to the caption);
  Fig. 2(a) had two overlapping photographs and a legend on top of the axis label (now one frame + action strip, legend below);
  Fig. 2(d) boxes enlarged so the contract text fits inside; Fig. 3's heat-map tick labels no longer collide.
- **Tables.** Table III (outcome classes) groups the repeats of one condition into one column ("128 / 130 / 126") and is a
  full-width float: natural 8.29 in against 7.14 in, scale 0.86 instead of the illegible 0.23. The collision-model table moved
  to the supplement (Table S4). Prose tables in one-column floats sized their `p{}` columns in `\textwidth` → a 350 pt overfull
  box; they now use `\columnwidth`.
- **Bugs found by reading the compiled PDF.** (1) `SHORT_HEAD` in `build_tex.py` is emitted verbatim, so its unescaped `%`
  printed as `SR % [95\{},% CI]` and `$p$` as literal text; escaping it fixed the headers (an unescaped `%` there also kills the
  build with "Misplaced \noalign"). (2) "Tables 3 and 5" converted only the first number → literal "Tables II and 5".
  (3) Two `§6.x` placeholders in the draft. (4) The hand-typed "Table S4" for the fault table was off by three after the
  supplement gained floats (now S7); `SUPP_TABS` also had `tab:t9` one too high. (5) `fig9`/`fig12` carried baked-in
  "Fig. N — …" titles that contradicted the LaTeX numbers (both now gated on `NOTITLE`). (6) Negative numbers used hyphen-minus.
- **`docs/paper/PAPER_STYLE_RULES.md`** (17 rules) and **`docs/paper/latex/check_paper.py`** (12 automated checks: page budget,
  undefined refs, figure scale ≥ 0.85, table shrink ≤ 15 %, markers, literal float numbers, uncited floats, headline numbers,
  bib completeness, supplement S-numbering, figures carrying their own number, unresolved placeholders, header escaping).
  Everything passes except the page budget: the main paper is 11 pages; RA-L's own limit is 8, so a condensation pass is due.
- Wording: the two different "12.5 points" (Habitat→Gazebo residual and the slam-pose cost) now carry their absolute values;
  the internal run name "E-B" became condition "R (renderer comparison)".
- Rebuilt `DRAFT_main_2026-09-22.pdf` (11 pp) and `DRAFT_supplementary_2026-09-22.pdf` (8 pp); reading page republished
  (artifact version 5).

### Number cross-check of the compiled manuscript (22 Sep 16:30)

A dedicated pass re-derived every printed number from `docs/paper/tables/*.md`, `numbers.json` and `paired_subset.csv`.
Seven claims were wrong and are corrected in `draft_sections.md`:

| where | was | now |
|---|---|---|
| §4.2 contact-abort | "7 of its 13 failures are wedges" | 9 (T2 and §6.1 both say 9) |
| §7.1 | "a 40-point executor artefact" | 39 (92.9 − 53.6) |
| §6.2 wall time | "266 s" (repeat 1 only) | 272 ± 5 s, 1.6 s/step (three-repeat mean) |
| §6.2 SPL test | "significant in two of three" | all three (p = 0.003, 0.044, <0.001) |
| §3.5 quarantines | "the four 200-episode runs or the six ablation runs" | the eleven 200-episode Gazebo runs (enumerated) |
| §7.1 failure anatomy | "a quarter involve blocking, three quarters contact-free" | about a third / about half (recomputed per episode) |
| §6.5, §7.4 | disagreement "20–24 %" | 20–25 % (20.5 / 23.5 / 24.5) |

Also: SPL of the per-step condition 36.6 → 36.7 (mean of 36.3 and 37.0); agreement ranges 76–80 → 75–80 %;
`Gazebo C2 (progress executor, 3 repeat(s))` and the "of 200 so far" title left over from the preliminary figures removed.
Spearman ρ was only in the prose; it is now computed by `paper_tables.py` (`scene_rho`) into `numbers.json`
(C2 0.608 → 0.61, C3 0.481 → 0.48, both as printed). Everything else reconciled, including the gap decomposition summing
to −12.5, every class column summing to 200, and all abstract/intro/discussion repetitions of the headline numbers.

Supplement legibility fixed the same way as the main paper: `PRINT=1` now renders `figA`, `figB`, `fig2_matching` and
`fig12_per_scene` at 7.1 in (they were drawn at 11–12.5 in and shrunk to scale 0.50–0.70), the per-category figure became a
full-width float, and Table S3 lost two columns (scale 0.62 → 0.96). `check_paper.py` now applies the figure/table scale
rules to `supplementary.log` as well.

**Open:** the main paper is 11 pages; RA-L allows 8. Condensation is the next paper task (see PAPER_PLAN §Writing).

## 2026-09-27 — Paper 2 plan written

`~/Desktop/habitat_wmNAV/paper2_when_to_think/` (next to this repository, planning only, no code):
`PLAN.md` turns scopes S3 + S4 (+ optional S7) into a concrete plan — "Learning When to Think: query timing as a
control problem for VLM object navigation". Three claims: a learned gate beats fixed cadences and confidence
thresholds on SR and success-weighted completion time at fewer queries; it transfers from Habitat training (cached
perception + the latency model measured in Paper 1) to Gazebo without fine-tuning; and a Gazebo/ROS 2 ObjectNav
benchmark with pedestrians, semantic goals and a time-aware metric. The gate is a ROS 2 node between the bridge and
the perception servers, hooked on the existing `publish_mode`, `/evaluator/observe`, `/blip2/cosine_score` and
`/detector/clouds_with_scores`; a new `publish_mode=gated` is the only bridge change. Experiment matrix P0–P7
(≈60 repeats, ≈25 days of runs), timeline from Paper 1's submission (≈1 Mar 2027) to ICRA 2028, risks (HuNavSim on
Harmonic/Jazzy is the main integration risk) and four open decisions for the user. Nothing starts before Paper 1 is
submitted; Paper 1's remaining task is still the 11 → 8 page condensation.

## 2026-09-28 — bird's-eye video run; a DDS mismatch that looked like a planner deadlock

- **Finding (corrected).** Calling `run_gz_episodes.sh` directly, without the `CDDS_URI` that `run_gz_subset_lockstep.sh`
  exports, starts the sim container with CycloneDDS' default config (multicast on the first interface, here the
  tailscale address) while the planner container is pinned to loopback without multicast. The two never discover each
  other: the planner logs "No odom || No target confidence threshold" forever (the threshold arrives via rosbridge, odom
  never), the evaluator sees `planner state None` and fails with `planner never produced an action after trigger`. My
  first reading, that `PUBLISH_MODE=per_step` starves a fresh planner of odom, was wrong: continuous mode failed the same
  way. **Rule:** any driver that calls `run_gz_episodes.sh` must export the same `CDDS_URI` line as the lockstep runner
  (the bird's-eye driver now does). Whether per_step also needs an odom keep-alive for a cold planner is untested.
- **Bird's-eye camera.** Worlds `data/gazebo/worlds/00861-GLAQ4DNUx5U_unlit_birdseye{14,8}.sdf` = the scene world plus a
  static camera 10.6 m above the episode floor looking straight down, near clip 8.3 m (cuts the ceiling and any upper
  floor), 1280×960, 5 Hz, hfov 1.2 rad → 14.5 m across the floor. gz-sensors' `<save>` element does write PNGs
  (`birdseye_cam::link::birdseye_N.png`, root-owned, 1.4 MB each) but only after a delay; the driver additionally
  bridges `/birdseye/image` into ROS inside the sim container and saves frames with `gazebo_track/scripts/save_image_topic.py`
  (with `times.csv`: index, sim time, host time). Driver: `gazebo_track/scripts/birdseye_driver.sh` (unit `gz-birdseye`),
  video assembly: `docs/paper/make_birdseye_video.py` (top-down frames + robot-camera inset + caption, 2× sim time).
  Frames are root-owned: delete them with `docker run --rm -v .../birdseye:/x apexnav-jazzy:latest rm -rf /x/framesN`.
- **Bird's-eye run outcome (28 Sep 14:01).** Both episodes recorded in one pass (`gz-birdseye`, condition C2, continuous
  cadence, GT pose): ep. 8 (bed) success, SPL 0.61, 230 steps, 0 contacts; ep. 14 (plant) false-positive stop 12.2 m from the
  goal after 247 steps, 0 contacts — one clip of each headline outcome. Records in `logs/gz/birdseye_00861_ep{8,14}/`,
  top-down frames in `logs/gz/birdseye/frames{8,14}/` (≈1.8 k PNG each at 5 Hz, root-owned), videos
  `docs/paper/videos/birdseye_00861_ep{8,14}.mp4` (960×720, 2× sim time, robot-camera inset) from
  `make_birdseye_video.py`, which now streams frames into ffmpeg (the PNG round trip was killed twice by the harness).
  Earlier failed attempts moved to `logs/gz/_failed_birdseye_*`. planner0 removed afterwards; only `gz-geodesic` and
  `gz-vlm-servers` stay up.
- **Bird's-eye clip overlay (14:09).** `make_birdseye_video.py` now draws the trajectory, start, goal instance and its
  view points (only those on the episode floor) and a heading marker from the evaluator log's per-5-step poses; the
  top-down camera projection is pinhole with `u = 640 + F·(cy − y)/10.6`, `v = 480 + F·(cx − x)/10.6`, `F = 640/tan(0.6)`
  (verified against the robot to ≈10 px). Known blemish: in ep. 14 the start marker sits under the robot-camera inset.
  Overleaf package: `scratchpad/overleaf_does_it_survive_physics_2026-09-28.zip` (main.tex, supplementary.tex, refs.bib, 12 figures).

## 2026-09-28 15:55 — physics-evidence clips (chase camera), attitude-hold switch

- **`habitatbot_chase`** (`habitatbot_description/models/`): the C2 robot with identical physics plus a rigid third-person
  camera (`/habitatbot/chase/image`, 960×720, 10 Hz, 1.9 m behind and 0.95 m above the body link, pitched 0.5 rad down),
  an orange base and a translucent orange cylinder drawn exactly on the collision shape, so contacts are visible. Video use
  only (extra rendering). Lesson: a plain `camera` sensor publishes on `<topic>` verbatim (no `/image` suffix; `rgbd_camera`
  appends `/image`) — the first attempt waited for a topic that never appeared.
- **`attitude_hold` evaluator parameter** (`ATTITUDE_HOLD=false` in `run_gz_episodes.sh`): progress blocking without the
  attitude/height hold, i.e. the Fig. 2(b) ride-up condition as a runnable ablation. `FRAME_EVERY` env also added.
- **Recorders**: `save_image_topic.py` (frames + `times.csv`) and `log_pose_topic.py` (`pose.csv`: host time, x, y, z,
  roll, pitch, yaw from the bridged `/model/habitatbot/pose`), both started inside the sim container by
  `physics_clips_driver.sh` (unit `gz-physics-clips`). Clips: `wedge` (00861 ep 4, contact-abort), `rideup` (00873 ep 7,
  progress without hold, 300-step cap), `final` (00800 ep 21, C2: raised bathroom floor, 24 contacts / 17 blocked in r1).
  Assembly: `docs/paper/make_chase_video.py` → `docs/paper/videos/physics_<name>.mp4` (red frame flash on contact, BLOCKED
  tag, live pitch and height from `pose.csv`).
- **Pass 1 invalid (16:00).** Both first clips stopped after ~40 steps with 0 contacts and ~1 m of path: the chase
  variant's full-height translucent body cylinder was visible to the robot's own RGB-D camera (a grey block in the upper
  half of the frame and the rim at the bottom), so the depth map showed an obstacle at 0.18 m and the planner gave up.
  Rule for any visual added to HabitatBot: it must stay below 0.40 m (camera at 0.88 m, max look-down 30°, half-VFOV 32°
  → the lower image edge is 62° below horizontal; a 0.18 m-radius body top at 0.40 m sits at 69°). Model fixed (solid
  orange body 0.10–0.40 m); pass 2 (`gz-physics-clips2`) re-records `final`, `wedge2`, `wedge2pair`, `wedge3`, `rideup`.
  Bird's-eye clips re-encoded with a hollow ring marker (the robot is visible inside) and an inset that moves to the other
  top corner when the robot would be under it.
- **Pass 2 verified (16:10).** With the fixed `habitatbot_chase`, the robot-camera frames of clip `final` match the paper's
  own C2 frames of the same episode (00800 ep 21): the white rounded shape at the bottom of look-down frames is the
  original base visual and is present in every measured run, not an artefact of the chase variant.
- **Pass 2 outcomes (16:25).** `final` (00800 ep 21, C2): success, SPL 0.37, 175 steps, 14 contacts, 11 blocked, height
  following −0.35 m down a staircase. `wedge2` (00813 ep 11, contact-abort): wedged, 97 steps, 23 contacts, 2.5 m path;
  its pair under the final executor failed by a false-positive stop (that episode succeeds in only 1 of the 3 paper repeats —
  a bad pairing choice). `wedge3` (00853 ep 7, contact-abort): textbook wedge, 220 steps at the cap, 111 contacts, 2 m path;
  the final executor solves this episode in 3 of 3 paper repeats → pass 3 records the pair (`wedge3pair`).
  `rideup` (00873 ep 7, progress blocking, `attitude_hold=false`): 274 steps, 70 contacts, 67 blocked, **max pitch 1.4°,
  max rise 0.02 m — no ride-up.** Reason: today's progress executor always returns a blocked move to its pre-action pose
  (`_release`), and that alone prevents the creep that let the 15 Sep intermediate executor climb; the attitude hold is the
  second line of defence. Worth one sentence in §4.2. The Fig. 2(b) ride-up is therefore re-enacted as a wall test
  (`rideup_test.py` with `_release` disabled, `walltest_driver.sh`, unit `gz-walltest`, 20 pushes at (0.21, 1.11) facing +y,
  wall 0.9 m ahead on the ep-8 floor of 00861), with and without the contract.
- **Wall test re-enactment (16:31): no ride-up with today's model.** 20 head-on pushes without hold and without return-to-pose
  (`rideup_test.py nohold`): pushes 1–3 free (0.25 m), 4–5 partial with contact, 6–20 blocked after the 0.15 s stall with
  0.1–3 mm creep each; pitch peaks at 1.2°, z unchanged. The 15 Sep observation (pitch 76°, +0.55 m over 18 pushes) was
  made with the body's original friction; the collision now carries `mu 0.05`, and that change is not in these notes.
  **Paper precision item for §4.2 / Fig. 2(b):** state that the ride-up was observed with the intermediate executor and the
  original body friction, and that the released body (mu 0.05) plus return-to-pose already prevents it; the attitude/height
  hold is a safeguard rather than the sole fix. The wall-test clips still show the contact physics (the body stops at the
  wall, contact sensor, no tunnelling); they do not show a ride-up.
- **Delivered clips (16:35).** `physics_final` (C2, 00800 ep 21: success, 14 contacts, 11 blocked, stairs), `physics_wedge3`
  (contact-abort, 00853 ep 7: wedged, 111 contacts) + `physics_wedge3pair` (final executor, same episode: success, 3 contacts),
  `walltest_nohold` / `walltest_hold` (20 head-on pushes: contact, creep, no tunnelling; no ride-up), bird's-eye ep 8 / ep 14
  (ring marker, moving inset). Kept but not headline: `physics_wedge2` (wedge), `physics_wedge2pair` (false-positive stop),
  `physics_rideup` (no hold: 70 contacts, pitch ≤ 1.4°). Containers removed; `gz-geodesic` and `gz-vlm-servers` stay up.

## 2026-09-29 — condition codes defined before use (reader feedback)

The user found the condition codes (C1/C2/C3/C4) used from §1 and §3 onwards but defined only in §5.1. Two defects, both
fixed in `draft_sections.md`: (1) the Introduction labelled its three contributions **(C1) (C2) (C3)**, colliding with the
condition codes — now **(i) (ii) (iii)**; (2) a **Conditions** paragraph at the end of §3.1 now defines C0–C3, the four C2
variants (contact-abort executor, exposure-matched bridge, **C2-hr** render swap, **C2-ps** one observation per action), R and
the collision-model ablation, and names C4–C6 as protocol-only; §5.1 keeps only the run details (R metrics, collision
configurations). C2-hr / C2-ps, which the tables always used, are now also used in §3.5 and §6.8 text. Fig. 1's caption points
at §3.1. No section renumbering (the float map keys on 6.x headings). A check confirms no code is used before line 109 of the
draft. Rebuilt: 11 pages (unchanged), validator passes except the page budget; Overleaf zip and dated PDFs refreshed
(`DRAFT_*_2026-09-29.pdf`).
- **Same day, second build (user request): no follow-up work, no unrun conditions.** Removed from the draft: the §1 sentence
  announcing a WMNav follow-up, the C4–C6 definition sentence in §3.1, the "wheeled variant reserved for C4/C5" clause in
  §3.3, "(C6 later)" in the parity table, "the WMNav port is follow-up work" and "(C4/C5 in the protocol)" in §7.6, the
  "trajectory-replay test … is pending" clause in §7.6 (now "the remaining 3 points are not attributed") and the
  "can be apportioned by replaying Gazebo trajectories" clause in §7.3. WMNav remains only as a cited prior method in §1/§2
  (five citations). The compiled sources contain no C4/C5/C6/follow-up/pending. Still 11 pages. Overleaf zip, dated PDFs,
  reading page and PDF page refreshed.
- **§5.2 Agent rewritten as research prose (user request).** No commit hash or branch in the manuscript: the subsection now
  describes what ApexNav is, that the authors' public implementation is used with the planner unmodified (exact version pinned
  in the released artifact — `ARTIFACT_RELEASE.md` keeps `1ec9d15`), what each perception model does, and the protocol
  constants. Same cleanup: parity-table Planner row, the `apexnav` bib note (branch/commit/licence dropped; journal field
  set), the internal bridge-mode name `per_step` in §6.8, and the "writes record.txt" / "(+ watchdog)" labels inside Fig. 1.

## 2026-09-29 (evening) — full paper review: number audit, logic fixes, figures redrawn, condensed to 8 pages

Pre-review sources are kept in `docs/paper/backup_2026-09-29_pre_review/` (draft, builder, figure scripts, tables, PDFs).
- **Numbers re-checked against the raw records** (verification script `scratchpad/verify/verify.py` of this session). Corrected:
  collision mesh is ≈200 k faces on 35 scenes (37 k only on 00861; full resolution 268–464 k), not "≈37 k"; exposure-matched vs
  C2 agreement 76–80.5 % and McNemar p ≥ 0.35 (was 75–80 %, p ≥ 0.65); perception cap hit on 0.05 % of steps (16 / 34 446 in r1),
  planner median 0.06 s (was 0.1 %, 0.05 s); frames per action ≈5, per-scene median 4.9 (the "5.0–5.6" came from log lines of three
  scenes); C2 failures with no contact 51–61 % (text said "about half"); beds get *worse* under C2-ps (78 → 72), which the text hid.
  The Gazebo visual is the full-resolution GLB (text said "decimated scan is drawn"). ApexNav's success distance is 0.2 m
  (habitat-lab default 0.1 m). A stalled forward is always released to the pre-action pose (the old §4.3 "counts as executed
  0.11 m" was wrong; `executor.py` `_drive` / `_release`).
- **Logic fixes.** The abstract, intro and conclusion mixed two quantities ("contact-abort costs 32 points on 00861 and 10.5 across
  the subset": 32 is vs Habitat, 10.5 is vs the final executor); now: naive port −23.0 vs Habitat, executor +10.5 (39.3 on 00861),
  cadence +9.3, remainder 3.3 n.s. (paired CI [−8.5, +2.0]), rendering +1.2 / −1.5 (CIs include 0), pose −12.5. The methods claimed
  "every Gazebo condition is run three times" although C3, contact-abort and C2-hr have one repeat and C2-ps two — now stated.
  "Two gaps" vs "three parts" harmonised; §7.5 still blamed "a perception gap (exposure, detector outputs)" after the causal tests
  had excluded rendering — rewritten around cadence. Duplicate recommendation number (7) fixed. Per-scene Spearman ρ = 0.61 is at
  Gazebo's own repeat-to-repeat level (0.38–0.58; Habitat vs its repeat 0.82), now said. The two ApexNav perception front ends
  (Habitat script, one query per step; ROS node from `real_world_test_example`, every frame) are now described and listed as a
  limitation. Section references "§6.8" did not match IEEE numbering; the builder now writes "Sec. VI-D".
- **Ride-up (Fig. 2b of the old draft).** No trace was ever logged; the panel was a sketch, and the 28 Sep note that the 15 Sep
  ride-up happened "with the body's original friction" is not supported: `habitatbot/model.sdf` (mu 0.05) was last modified
  14 Sep 21:41, before the 15 Sep test. The paper now states the measured values only and that a repeat without hold and without
  return-to-pose shows no ride-up (cause not isolated); the panel was dropped.
- **Figures.** Fig. 1 relaid (clipped geodesic box, label under an arrow, "detector label" → detections/ITM scores vs goal
  category, perception front ends). Executor figure now three panels (wedge; paired floor test 27/29/41 → 0/1/0 — the old panel
  mixed runs and showed unrun bars as zeros; contract flow with the correct release semantics). New Fig. 2 (`make_headline.py`):
  decomposition with paired 95 % bootstrap CIs. Renderer figure: SSIM labels were scene means, now the pictured pairs' values
  (0.77/0.99, 0.38/0.64). Supplement figures fixed: agreement titles one decimal, repeatability title truncation and hidden
  2/3 = 0 segment, taxonomy uses condition codes, per-scene axis legible, 00861 bars, scene-matching labels, per-category now also
  shows C2-ps.
- **Tables.** New compact headline table (`tables/T3c_headline.md`, one row per condition, paired ΔSR CIs); the per-repeat table
  moved to the supplement; the mean row no longer puts "60.5 (all repeats)" / "pooled ΔSR" into agreement columns; Table S4 (renderer)
  header was split by the pipes in "|Δcos|" (columns shifted) — fixed; "−0.000" printed as 0.000; minus signs in tables; the
  "of which wedged" row renamed "wedged episodes, any outcome" (20/18/18 include 2–3 successes). `paper_tables.py` now rounds half up
  (changed two cells: contact-abort contacts 17.1 → 17.2, C2-ps r2 contacts 2.6 → 2.7).
- **Bibliography.** Two internal notes were printed inside references ([25] Monaci, [30] Duarte); removed. Venues added (ApexNav RA-L
  10(11), WMNav IROS 2025, Kadian RA-L 5(4), HM3D-Sem CVPR 2023, L3MVN IROS 2023, GAMap NeurIPS 2024, TriHelper IROS 2024, Silwal
  ICRA 2024, SEEK RSS 2024, HomeRobot CoRL 2023, GOAT RSS 2024); arXiv-only entries print their arXiv id. Now cited: Gazebo, ROS 2,
  slam_toolbox, GroundingDINO, YOLOv7, MobileSAM, BLIP-2.
- **Length.** 6 400 → 4 800 words; main paper **8 pages incl. references** (RA-L limit), supplement 7 pages (Tables S1–S10,
  Figs. S1–S9, three appendix sections). `check_paper.py` now fails above 8 pages; all checks pass. Title block no longer prints the
  build path; RA-L keywords. Overleaf package: `docs/paper/overleaf/` and `docs/paper/overleaf_does_it_survive_physics_2026-09-29.zip`
  (ASCII-only TeX, compiles standalone). Still open: author list/affiliations, acknowledgements, the html reading page
  (`make_html.py` not updated for the new structure).

## 2026-10-05 — plan for more agents + TurtleBot; git release; presentation v1; TurtleBot physics spike

Plan (approved by the user): `~/.claude/plans/indexed-strolling-matsumoto.md` — agents VLFM + PIRLNav + ASCENT (ASCENT behind a GPU-memory
gate), physical TurtleBot 4 with a camera mast at 0.88 m (condition C4), Habitat ×1 + Gazebo ×3 per new agent, commit and push to main.
- **Git**: `.gitignore` rewritten (HM3D-derived worlds/models/navmeshes, weights, frame dumps, videos, third-party clones, `.env.*`,
  raw session transcripts excluded; per-episode `ep_*.json`, run driver logs and `logs/habitat_records/` kept). Third-party clones
  pinned in `gazebo_track/third_party/README.md` with our changes as patches (`patches/`). Root `README.md` written. Maintainer
  e-mail in the ROS package metadata replaced by a placeholder. Six commits pushed to `origin/main` (5d1d049..666e68b), authored
  as the repo's existing author (the machine's global git identity belongs to someone else).
- **Presentation v1** (14 slides, plain language, current results; new experiments marked in progress):
  https://claude.ai/artifact/Rra4kAQPUAMi4BmJoXzY24 (private).
- **TurtleBot spike** (`gazebo_track/scripts/tb4_spike.{sh,py}`, `tb4_hm3d_spike.py`, test worlds in
  `habitatbot_description/test_worlds/`, model `habitatbot_description/models/turtlebot4_mast/`):
  - bullet-featherstone: the wheels receive opposite velocities on a turn command (joint states −2.44 / +2.44 rad/s) but the body
    does not yaw at all (Δyaw 0.000 in 2 s) — the 14 Sep failure, now isolated to the engine (same model turns under dartsim).
    Casters resting on the floor also carried the weight and made the wheels slip (forward 0.15 m instead of 0.39 m).
  - dartsim on a flat world: forward 0.389 m (0.2 m/s × 2 s), turn 1.52 rad (0.8 rad/s × 2 s), stops at the wall at x = 1.83
    (front at the wall face), no tunnelling.
  - dartsim on HM3D: the old segfault is `dart::collision::detail::OdeMesh::fillArrays` dereferencing the assimp normals of a
    normal-less OBJ. `hm3d2gz/add_obj_normals.py` writes `collision_n.obj` with vertex normals → the 00861 scene loads in 2.5 s,
    the robot settles, drives 0.385 m, turns 1.557 rad — and in the third test drives down a staircase (z −0.31 m, pitch 14°).
    Hence a **cliff guard** in the evaluator (a forward is refused when the navmesh 0.25/0.45 m ahead is > 3 cm lower, as a real
    TurtleBot's cliff sensors would).
  - Teleporting the articulated model with set_pose after it was pressed against an edge made dartsim diverge (z −145 m); removing
    and re-creating the model (`gz_respawn`) avoids it. Contact with a 1.5 cm box edge still diverges occasionally → the evaluator
    flags `physics_fault` (body left the floor) and `aggregate.valid` quarantines such records for rerun.
  - Climbing: with frictionless fixed casters (r 0.025 m) the robot does not climb 1–10 cm steps; HM3D raised bathroom floors
    (5–12 cm) and stairs are therefore not traversable, as for a real TurtleBot 4. The evaluator records `climb_blocks` and
    `cliff_blocks` per episode.
- **Wheeled worlds**: `hm3d2gz/make_wheeled_worlds.py` → `data/gazebo/worlds/<scene>_wheeled_unlit.sdf` (gravity, dartsim, 4 ms,
  `collision_n.obj`), 36 scenes. `run_gz_episodes.sh` with `ROBOT_MODEL=turtlebot4_mast` selects them and passes
  `kinematics=diffdrive respawn=true cliff_guard=0.03 navmesh_scene=<scene>` to the evaluator; executor diff-drive mode reverses
  straight back and turns to the start yaw after a blocked forward (contract (ii) for a non-holonomic base).
- **Permissions**: the auto-mode classifier refused (a) reading two run-driver scripts plus listing the systemd units and
  containers ("credential leakage") and (b) reading `gazebo_track/ros2shim/ros2shim/core.py` ("data exfiltration"). Both are
  needed for the Habitat-side ROS server and for launching the multi-day run queue; asked the user to allow them.
- **TurtleBot smoke tests on 00861 (6 subset episodes, slot 4, per-step cadence) — what had to change** (2026-10-05 evening):
  1. `respawn` (remove + create the model per episode) crashes Gazebo's renderer (Ogre2 depth camera re-creation segfault) →
     plain set_pose; on dartsim it is stable once the test world bug below was fixed.
  2. The flat test world's 20 m floor ended exactly at the 1.5 cm step (y = 10): the "dartsim divergence on edges" was the robot
     spawned half off the floor. Floor enlarged to 40 m; no divergence since.
  3. Robot model: cylinder wheels sank through box edges (ODE cylinder–box) → sphere wheel collisions; a rigid four-point stance
     (two casters) lost wheel contact on bumpy scans → one front caster as the Create 3, centre of mass 3 cm ahead of the axle;
     body ground clearance 0.04 → 0.015 m (low scan protrusions now bump the body instead of lifting a wheel); camera link
     mass/inertia/damping as HabitatBot's, no joint friction (dartsim models it: 0.05 N m / P 1.5 left a 1.7° tilt offset and
     look_down never settled within 2.5 s); DiffDrive deceleration 2 m/s², 6 rad/s² plus a final yaw correction in the executor
     (the base coasted ~6° past every 30° turn). Flat test: climbs 1 cm, not 1.5 cm; tilt settles in 0.67 s.
  4. The decimated 00861 collision mesh (37 k faces) bridges floor and stone pillars with large slanted triangles: the robot
     climbed them and tipped over at the same doorway three times. Wheeled worlds now use the full-resolution collision mesh
     (`collision_full_n.obj`, 268–464 k faces).
  5. Falls through the floor (z −48, −63, −38 m) after scraping thin scanned objects: safety floor (navmesh lowered 6 cm) plus a
     2 ms physics step; remaining rare falls are physics faults → record moved to `invalid/`, simulator restarted, episode rerun
     (worked: 00861 ep 23 rerun succeeded, SPL 0.43). Tip-overs (> 57° for 0.5 s) count as genuine failures; a tilt hazard
     (> 11.5°) blocks and undoes a forward or stops a turn, as the Create 3's hazard handling.
  6. Cliff guard false positives (95 refused forwards on the level upper floor of 00861 ep 24): the geodesic service's /snap
     returns the query point itself when habitat-sim calls it navigable (≈0.5 m vertical slack) and snaps to the nearest
     patch in 3-D otherwise. New `objectnav_evaluator/navmesh_floor.py` projects vertically onto the navmesh triangles (read
     from the world's safety-floor OBJ); cliff threshold 5 cm.
  Smoke v9 (before fix 6): TurtleBot 3/6 successes (eps 8, 23, 26; SPL 0.73/0.43/0.52) vs cylinder C2-ps 6/6 and 4/6 on the same
  episodes; 1.8–1.9 s per step (cylinder 1.6).
  7. Smoke v11: the robot drove under the dining table of 00861 (body 0.35 m tall, mast and camera without collision) with the
     camera inside the tabletop and jammed there; the falls through the floor were in the same area (no scanned floor under a
     table, no navmesh there either). Fixes: mast and camera collide and report contacts (topic `/habitatbot/contacts`);
     per-storey safety slabs (`storey_planes_n.obj`: navmesh levels ≥ 5 m², > 1.8 m apart, under the lowest level of each
     storey, 6 cm down, padded 0.5 m); turns stop after 1 s without rotation progress; navmesh height lookups bounded to
     [z − 0.5, z + 0.3] (an unbounded lookup next to a wall returned the storey below: fake fall / fake cliff); the fall check
     is now "more than 0.6 m below the spawn height" only.
  **Smoke v12 (final configuration), 00861, 6 subset episodes, per-step cadence:** 3/6 successes (eps 24, 26, 27; SPL 0.45, 0.66,
  0.78), failures all planner "stuck" verdicts (ep 23 with 27 tilt hazards); 0 physics faults, 0 tip-overs, 0 cliff blocks;
  1.7–1.9 s per step (cylinder 1.6). Same episodes on the cylinder: C2-ps 6/6 (r1) and 4/6 (r2). Ready for full runs (C4-ps).

## 2026-10-06

- **Smoke v13 (TurtleBot, 00802 eps 1,3,6,8,17) failed on turning**, not on falls: ep 8 slid 0.25 m during its first in-place
  turns and then every turn achieved ~0 rad for 85 actions; ep 17 jumped 180° in one turn and wedged after three colliding
  forwards. 1/5 success vs 5/5 and 4/5 for the cylinder (C2-ps r1/r2) on the same episodes. The v12 "ready" verdict was premature.
- **Cause: the safety floor was above the real floor.** It was the recomputed navmesh lowered by 6 cm, assuming the navmesh sits
  ~3.6 cm above the scan. Habitat's default navmesh (cell height 0.2 m) floats a **median 8.4 cm above the scanned floor across the
  36 scenes (2–18 cm by scene; 00802: 16.9 cm, 86 % of samples > 6 cm)**, so in 00802 the "safety" plane was ~9 cm above the floor:
  the TurtleBot rode on an invisible, tilted, faceted plane (turn probe at the ep-8 spawn: 0.13–0.29 rad per commanded 0.52,
  2.5–4.5 cm drift per turn, pitch up to 14°). Scan floor under the spawn is flat (−2 cm everywhere within 0.3 m, nothing up to 1 m).
  Earlier body-clearance tuning (1.5 / 3 / 4 cm) was confounded by this plane.
- **Fix (make_wheeled_worlds.py):** the safety floor is now the navmesh subdivided to ≤ 0.3 m edges with each vertex ray-cast
  (open3d) onto the full-resolution scan and placed 3 cm below the floor it hits (scene-median offset where the scan has a hole:
  ≤ 0.11 % of vertices); storey slabs 6 cm below the 10th-percentile scan floor of their storey; `navmesh_n.obj` exported for the
  evaluator. Per-scene offsets: `logs/gz/navmesh_floor_offset.json`. Turn probe after the fix: robot flat (pitch −0.002), 0.49 rad
  per commanded turn, ≤ 1 cm drift. Evaluator (diffdrive): floor lookups read the scan floor (`drop=0.03`), the near-wall fallback
  is the robot's own contact height, the robot spawns on the scan floor, and the final pose is projected vertically onto the
  navmesh before the geodesic query (Habitat's agent stands on the navmesh).
- **Not a confound for the published C0/C2 comparison:** habitat-lab 0.3.1 rebuilds the navmesh at evaluation time with the same
  default settings (`default_agent_navmesh=True`, `habitat_simulator.py:355`), so native Habitat's agent and the hovering cylinder
  (which follows `/snap` navmesh heights; C2-ps 00802 `floor_dz_max` median 0.10 m) ride the same surface. It IS a difference for the
  wheeled robot: its camera is 0.88 m above the real floor, i.e. a median 8.4 cm lower than Habitat's — report it with C4.
- **VLFM agent** (`gazebo_track/agents/vlfm`, README there): VLFM's HM3D policy without habitat-lab in venv `~/venvs/vlfm` (over env
  `apexnav` + frontier_exploration, depth_camera_filtering). VLFM's HM3D eval already uses its own depth frontiers
  (`compute_frontiers` defaults to True) — so the wrapper is VLFM as published. PointNav checkpoint pickles a habitat config →
  `export_pointnav_sd.py` saves the state_dict; VLFM's habitat-free net with `discrete_actions=True` + a categorical head loads it
  with no missing keys. Direct habitat-sim loop on 00800 eps 3,9,10: 2/3; through the Habitat ROS server: 2/3, ep 3 identical
  (94 steps). Runners are agent-agnostic now (`AGENT=apexnav|vlfm`, `gazebo_track/agents/<agent>/launch.sh`; the planner container
  runs rosbridge only for non-ApexNav agents; the Gazebo evaluator accepts the `/agent/observed` heartbeat).
- **PIRLNav cannot be run:** all released checkpoints (habitat-on-web S3) return 404; Ram81/pirlnav issue #11, no mirror.
- Runs started: `gz-vlfm-hab` (VLFM through the Habitat server, slot 3, `logs/gz/vlfm_hab_r1`); `gz-habsrv` continues (ApexNav
  through the Habitat server, slot 1). Smoke v14 (TurtleBot, fixed floor, same 8 episodes, slot 4) and VLFM Gazebo smoke (slot 0).
- 01:00–01:50 **TurtleBot validation:** smoke v15 (footprint cliff guard, 00802) 4/5, smoke v16 (footprint guard + void rule, both
  scenes) **7/8, 0 tip-overs, 0 physics faults, 0 perception timeouts** (cylinder C2-ps r1 8/8, r2 6/8 on the same episodes). The
  three episodes that tipped in v14 (00802 eps 3 and 8 at the stairs, 00861 ep 7 into an unscanned void) are upright in v16
  (eps 8 and 7 succeed). Queues: `gz-queue-main` (slots 4/6: C4-ps r1–r3, then C2-ps r3) and `gz-queue-vlfm` (slots 0/2: VLFM
  C2-ps r1–r3); chase-camera clips `gz-tb4-clips` (slot 8, model `turtlebot4_mast_chase`).
- ASCENT: policy builds from its own `eval_ascent_hm3d.yaml` through `agents/ascent/ascent_node.py` (needed: GroundingDINO and
  MobileSAM submodules for its client imports, `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1`, openpyxl). Qwen2.5-7B 4-bit: 5.4 GB, ~2 s per
  answer. RAM++ and D-FINE servers verified on CPU (`aux_server.py --device cpu`, ~2.3 s per image under load). End-to-end smoke
  waits for GPU headroom (the two Habitat runs end ~04:00).
- Lesson: a waiter `while pgrep -f "[t]b4_smoke16"` deadlocks when its own command line (or another waiter's) contains the
  string — the bracket trick only hides the pgrep process itself. Wait on PIDs or unit states instead.
- 01:40–02:20 **C4-ps r1 stopped after ~20 min (moved to `_aborted_c4s_subset200_r1_netramps`)**: 00800 ep 3 wedged (56 turns, last
  ones 0 rad) — a wheel in a 3–7 cm, ~0.2 m scan dent in an otherwise flat floor. Checking the scan-based safety net then showed a
  worse flaw: linear interpolation between 0.3 m-spaced vertices across risers made **invisible ramps up to 23–32 cm above the real
  floor on 0.7–1.5 % of the net** (a wheeled robot could climb stairs on them). Rebuilt (`make_wheeled_worlds.py`): 0.15 m triangles,
  1.5 cm below the scan, **flat triangles only** (vertex spread ≤ 2.5 cm), **pits filled** (vertex > 1.5 cm below a ring of floor
  0.25 m around it with ≥ 6 of 8 ring points within 1.5 cm of the ring median; risers fail that test). After: net > 1 cm above the scan
  on ≤ 0.5 % of samples (filled pits, ≤ 6 cm) in all 36 scenes; the 00800 dent is bridged.
  **Storey slabs** stood inside stairwells within robot height (32 656 walkable sample points over 25 scenes even at 0.5 m below
  each storey's lowest floor): replaced by **one fall net per scene, 3 m below its lowest scanned walkable floor** (a fall onto it
  is a physics fault → rerun). Evaluator: safety-net lookups use `drop=0.015`. Smoke v17 (9 episodes) validates the rebuild.
- Chase camera for the TurtleBot clips moved to 1.0 m behind / 1.64 m up / 0.8 rad down / HFoV 1.6 (1.9 m behind ended up inside
  walls in small rooms).
- 02:45 **Smoke v17 (final worlds), 9 episodes: 6 successes, 0 tip-overs, 0 faults, 0 invalid**; every turn achieved its 30°. The
  three failures are all planner false-positive stops (expl_state 4, STOP 2.2–8.9 m from the goal), not body physics: 00800 ep 3
  (the dent episode: no wedge now), 00802 ep 3 (8 cliff blocks at the top of the stairs, then turned away), 00861 ep 24. C4-ps queue restarted (`gz-queue-main`, slots 4/6) and the TurtleBot clips
  (`gz-tb4-clips`, slot 8).
- 02:30 **The TurtleBot saw its own mast.** The chase clip's robot-camera inset showed a flat light-grey shape over the lower half
  of every frame while the camera looked down (ApexNav's first ~13 steps and every later look-down). `scripts/tb4_camtest.py`
  (flat world, tilt sweep, one visual removed at a time): it is `mast_visual` — its top 5 mm under the lens, cut by the near-clip
  plane. 50 % of the image at 30° tilt. All C4 episodes so far had it (smokes v13–v17 validated physics only; 4 queue episodes set
  aside in `_aborted_c4s_subset200_r1_mastview`). Visibility flags/masks are NOT honoured by this Gazebo's rgbd_camera (tested).
  Fix: mast 5 cm behind the lens with a bracket → 0 % self-view at 0° and 30° (at 57° the base top appears, as on a real robot;
  ApexNav uses 30°). C4 queue restarted 02:3x.
- **Same artifact, small, in the published cylinder model:** its mast top is 3 cm under the lens → an arc over **1.9 % of the
  image** (bottom centre, depth ~0.05–0.1 m) while looking down; ApexNav's mapper uses depth from 0 m, so it enters its map.
  VLFM never tilts → unaffected. Kept unchanged for C2-ps r3 (comparability with r1/r2); ablation model `habitatbot_mastback`
  (mast 6 cm behind the lens, 0 % self-view) queued as `c2s_mastback_r1` (`queues/ablation.txt`, auto-starts after the VLFM queue) to measure its effect; report
  in the paper's limitations either way.
- 03:55 **ApexNav through the Habitat ROS server (`hab_apexnav_srv_r1`, 200/200 valid): SR 69.0 % vs native C0 76.5 %** — ΔSR
  −7.5 pp [−12.5, −2.5], agreement 84.5 %, native-only 23 / server-only 8, McNemar p = 0.011 (native vs its repeat: −2.0, n.s.).
  Same process and cadence as Gazebo C2-ps, in Habitat: C2-ps r1/r2 vs the server +2.5 / +6.0 pp (n.s.). So the published 3.3 pp
  "remainder" between native C0 and C2-ps is a **front-end** difference, not physics or rendering.
  **Cause (strong evidence):** ApexNav's ROS perception node (`real_world_test_habitat.py`, used for every non-native condition)
  publishes a constant detection-confidence threshold 0.5 on `/detector/confidence_threshold`; its Habitat evaluation publishes the
  per-category LLM fusion threshold (bed 0.65, couch 0.6, chair 0.5, tv 0.45, toilet 0.45, plant 0.4). Where the node is looser
  (bed, couch) false-positive stops triple — bed 3→9, couch 4→10 (C2-ps 8–10 for both) — and SR drops ~15 pp; chair (equal
  threshold) is unchanged; tv (stricter) gains step-budget failures (3→7). Causal test running: `gz-habsrv-thr`
  (`hab_apexnav_srv_llmthr_r1`, same server, node switch `APEXNAV_THRESHOLD_FROM_LLM=1`, verified on the topic: bed → 0.65).
  The switch defaults off, so all running/queued ApexNav conditions keep the published node behaviour.
- 07:50 **Correction — the fixed threshold is only a minor part.** Causal test `hab_apexnav_srv_llmthr_r1` (node publishes the
  per-category LLM threshold, verified on the topic): **SR 71.0 %** vs 69.0 % with the fixed 0.5 (+2.0 pp [−2.5, +7.0], n.s.); bed/couch
  false-positive stops only 9→7 / 10→9. Still −5.5 pp vs native (p = 0.071). The 03:55 entry's "strong evidence" overstated it.
- 08:10 **Second front-end difference: asynchronous perception.** ApexNav's Habitat evaluation computes the ITM score and the detections
  for each new observation and publishes both before the planner may act. Our Habitat server — and the Gazebo evaluator, same rule —
  release the planner on the FIRST perception message. Diagnostic (`hab_syncdiag`, 00800 eps 3/9/10, new per-step `sync_state` in the
  server records): the planner was released with only one of the two results in 30–47 % of steps (detections of the current frame
  missing in 11–16 steps per episode, ITM missing in 22–27). New server option `--sync-all` / `HAB_SYNC_ALL=1` waits for both.
  Running: `gz-habsrv-sync` (slot 3, sync-all, threshold 0.5) and `gz-habsrv-syncthr` (slot 1, sync-all + LLM threshold).
  Same applies to all published Gazebo conditions (shared front end; decomposition steps unaffected).
- 09:30 **C4-ps r1 paused and repaired.** (a) Physics "fault" 00844 ep 15 was a genuine fall: held at a stair edge by the forward guard
  (39 cliff blocks), the robot turned in place, swung its caster over the edge and fell ~0.8 m onto scanned stairs. A Create 3's
  cliff sensors stay active while it rotates → **turn guard**: a 30° turn is refused if its swept front arc (r 0.10/0.17 m, every
  5°) passes over a drop > 5 cm or a void; and a drop > 0.6 m onto scanned floor is now **`fell`** (episode failure, like `tipped`),
  only a drop with nothing scanned below stays a physics fault. (b) While checking, the **void rule produced false cliffs at walls**:
  a point inside a wall has no floor under it and is off the eroded navmesh, so forwards were refused up to ~0.4 m before walls
  (00823 ep 25: 103 "cliff" blocks beside a wall). A void now also needs open air at body height (`NavmeshFloor.occupied`: no scan
  geometry 0.05–0.5 m above the floor within 5 cm). Offline check: the wall spot is free in all headings; stair edges, the 00861
  void and the 00844 pre-fall pose still blocked. **27 of 107 r1 episodes quarantined** (`invalid/*_preturnguard.json`: every
  episode with ≥ 1 cliff block, i.e. every one the guards touched, + the fall) and rerun by the queue's finisher; the 80 kept never
  triggered a guard. Queue restarted 09:5x.
- 11:41 C4-ps r1, 00843 ep 4 (rerun): physics fault at step 200 — the body went from the upper storey (z 3.3) to the fall net (z −11.5).
  It had been pinned for ~65 steps among obstacles around (5.9, 7.1), off the walkable navmesh (scan floor present, no safety net
  there): contact forces pushed it through the floor mesh (solver artifact) → correctly an infrastructure fault, rerun by the
  finisher. Rate so far ≈ 1 per 200 episodes; if an episode faults in all three passes it will be reported as such.
- 12:55 **Front end resolved (in Habitat, same 200 episodes):** native C0 76.5 / repeat 74.5; ApexNav through the Habitat ROS server
  with the published node: 69.0 (−7.5, p = 0.011); + per-category LLM threshold: 71.0; + synchronous perception (`--sync-all`):
  **73.0 (−3.5 [−9.0, +2.0] vs native, p = 0.28; −1.5 vs the native repeat)** — FP stops 40 → 36 → 32 (native 24). Each fix ≈ +2 pp,
  individually n.s.; together the ROS front end is no longer distinguishable from native. One record (00800 ep 10, 3 perception
  stalls at 15 s during the crowded first scene) was quarantined and rerun (success, 0 stalls). Pending: sync-only run (0.5
  threshold) to complete the split. Paper consequence: with the published node, Gazebo C2-ps (73.3) ≥ Habitat via the same node
  (69.0) — physics + rendering ≈ 0 once executor and cadence match; the old "remainder" is the deployment front end.
- 14:55 **Front-end split complete.** Sync-only run (`hab_apexnav_srv_syncall_r1`, node's fixed 0.5 threshold): **SR 74.5 %** —
  +5.5 pp vs the published asynchronous release [+1.0, +10.5], p = 0.035; −2.0 vs native (n.s.). The LLM threshold adds nothing on
  top (sync + LLM 73.0). → **Asynchronous perception is the front-end effect; the fixed threshold is not.**
  VLFM r1 Gazebo C2-ps complete: 67.5 % vs VLFM Habitat server 63.5 % (+4.0 [−2.5, +10.5], n.s.).
  C4-ps r1 at 156/200 valid, SR 64.7 %, 2 tip-overs. ASCENT smoke deferred: its servers hung the chain (`a || b &` in servers.sh
  kept the pipe open; fixed) and with Qwen loaded the GPU reached 21.9 / 24.5 GB while both queues run — too close for the shared
  perception servers; run it when a queue pair is idle.
- 15:30 **TurtleBot videos redone** (user: "still cylinder", "why slow"). The measured model draws the body as plain cylinders (its
  camera never sees it); the video model `turtlebot4_mast_chase` now uses the official TurtleBot 4 meshes (nav2_minimal_tb4_description,
  Apache-2.0, official poses) — physics, sensors and joints verified identical to `turtlebot4_mast` (visuals and chase camera stripped,
  byte-equal); robot-camera self-view 0 % at 0° and 30° (`tb4_camtest.py`, now also saves the chase view). "Slow": Gazebo runs at
  real-time factor 1.00 (142 s sim / 143 s wall); the videos were choppy because chase frames were saved at 3.9 Hz (target 5) and
  rendered as if 5 Hz at x2 (= x2.5). Now: chase camera 30 Hz, 0.75 m behind / 0.75 m up, saver 20 Hz (15 Hz delivered), playback rate
  from the measured capture rate, x1 real time, trimmed to start 2 s before the first step. Time budget (bed episode, 58 actions in
  107 s): driving/turning 90 s at TurtleBot 4 speed (0.3 m/s), perception 14 s, planner 1 s — the stop-and-go is the agents' discrete
  Habitat action protocol (25 cm / 30° per decision, full stop, observe, decide), not the simulator.

## 2026-10-07 — TurtleBot guard repair (slits), quarantine crash, stale-RGB rule

- **False voids at unscanned slits boxed the TurtleBot in.** 00843 ep 19 (C4-ps r2): 264 refused turns + 10 refused forwards next to
  a 5 cm unscanned slit (probably a glass shower partition: no floor, no ceiling, floor on both sides) — the void rule (no scan floor,
  off the navmesh, open air at body height) blocked the turn arc both ways. **Fix (`run_episodes.py` `hazard` / `hazard_extends`):**
  a drop or void counts only if it continues 8 cm further out along the ray from the robot's centre; a wheel rolls over a narrower
  slit. The new rule can only remove blocks, so an episode in which no guard fired replays identically. Offline check of the
  evaluator's own functions (scratchpad `guard_check_real.py`): 00843 spot turns free (forward still blocked by the real 15 cm hole
  ahead), 00823 wall spot free, 00861 void / 00802 stairs (2 poses + control) / 00844 edge still blocked. Guard-touched episodes had
  SR 31–35 % vs 71–77 % untouched → **121 C4-ps records quarantined** (r1 41, r2 51, r3 29; `invalid*/…_preslitfix.json`), queue
  `gz-queue-main` (slots 4/6) restarted 15:3x: reruns them, then r3, then `c2s_subset200_r3`.
- **Silent quarantine crash.** The container evaluator creates `invalid/` as root (physics faults); the lockstep runner's
  `remaining()` then hit PermissionError moving a stale record there, printed nothing to the TODO list, and the run was logged as
  finished with 00843 ep 19 unquarantined (r2 only). Fix: falls back to `invalid_host/` (skipped by `aggregate.load` like `invalid/`),
  the runner stops with "remaining() FAILED" instead of finishing, and the evaluator chmods `invalid/` 0777.
- **Stale-RGB rule made movement-aware** (`aggregate.valid`): distinct frames are compared with the steps that moved the camera
  (|achieved| > 0.01), not all steps — refused actions legitimately repeat the view. Over all 4,779 Gazebo records only 00843 ep 19
  changes validity (stale → valid); every published run is unchanged.
- 2026-10-08 **All queues finished.** C4-ps r1/r2/r3 (after the slit-fix reruns of 121 records): 64.5 / 64.5 / 65.5 % (64.8 ± 0.6);
  C2-ps r3 71.5 % (C2-ps 72.7 ± 2.0 over three repeats); mast ablation `c2s_mastback_r1` 75.0 % (mast arc not a cost on the
  cylinder). The slit fix changed the rerun episodes' SR by 0 / +9.8 / 0 pp (r1 / r2 / r3). `make_agents.py` → T14: TurtleBot vs
  cylinder −7.8 [−13.5, −2.2] overall; −4.2 [−9.2, +1.0] on the 173 episodes whose shortest path is drivable; −30.9 [−50.6, −9.9]
  on the 27 that need a step (> 1.5 cm up / > 5 cm down) → about half of the body cost is non-climbable steps. Tip-overs 5/3/2,
  one fall; wedged episodes 26/23/26 vs 12/10/14. Remaining refused turns (19 episode-runs with ≥ 30) checked at their final
  poses: real hazards in the simulated world (00862: 7–9 cm sunken floor; 00839/00876: wide unscanned areas with no floor) — and
  ApexNav repeats a refused turn instead of trying the other direction (00869 ep 20: right was free, 158 refused lefts).
  `c2s_mastback_r1` lockstep exited 2 after finishing (script edited while bash was reading it; data complete); its gzsim0/2 and
  idle planner0–3 containers stopped by hand. ASCENT servers up (`gz-ascent-servers`, GPU 17.8 GB with the shared servers);
  Habitat smoke `ascent_hab_smoke` (00800 eps 3, 9, 10, slot 1) started 21:1x.
- 21:15 **ASCENT started.** Habitat smoke (`ascent_hab_smoke`, 00800 eps 3/9/10): 1/3 success (bed, 202 steps, 2 cm), 0 stalls, max
  perception wait 2.5 s. Gazebo queue `gz-queue-ascent` (slots 0/2, `queues/ascent.txt`, three C2-ps repeats) running; first two
  episodes 0/2 (500-step budget, 46 collisions each; ASCENT also had 27 collisions in its Habitat success — its own "Force Move"
  stuck recovery — so not a Gazebo artefact; too early to judge). ~2 s per step in Gazebo vs 0.8 s in Habitat. GPU 22.7 / 24.5 GB
  (shared servers 5.6 GB after stopping YOLOv7, which only ApexNav uses — restart with `start_vlm_servers.sh start`; Qwen 6.2 GB;
  RAM++/D-FINE 3.5 GB; two ASCENT agents ~2 GB each; two Gazebo renderers) → the ASCENT Habitat run can't run alongside: chained
  after the Gazebo queue (`gz-chain-ascent-hab` → `ascent_hab_r1`, slot 1).

## 2026-10-11 — ASCENT complete; paper and decks final for the extension

- ASCENT Gazebo C2-ps r1/r2/r3 65.0 / 68.5 / 69.0 % (67.5 ± 2.2; r2 done 10 Oct 03:23, r3 19:20), Habitat ROS server
  `ascent_hab_r1` 68.0 % (done 11 Oct 04:38; 200/200 valid). ΔSR −0.5 [−6.8, 5.8], McNemar p 0.488 / 1.000 / 0.888. Blocked moves per
  episode: ASCENT 20.9 in Habitat vs ApexNav 4.6 / VLFM 6.6; in Gazebo 6.9–7.5 vs 2.1–2.2 → its contacts are its own behaviour.
  All three agents transfer without measurable loss once executor, cadence and front end match.
- Paper: ASCENT row in Table III (T13c), §6.7, intro, abstract, conclusion; 8 pages, check PASS; `DRAFT_*_2026-10-11.pdf`,
  Overleaf `overleaf_does_it_survive_physics_2026-10-11(.zip)`. Web deck (slides `next`, `timeline`, `summary`) and PowerPoint
  `docs/presentation/Does_It_Survive_Physics_2026-10-11.pptx` (`make_pptx.py`) updated.
- Housekeeping: `gz-ascent-servers` stopped (Qwen/RAM++/D-FINE, ~10 GB); YOLOv7 restarted (unit `gz-vlm-yolo`, RemainAfterExit) so
  the shared server set is complete again for ApexNav; idle planner0–2 containers stopped. GPU 9.3 GB (shared servers only).

## 2026-10-12 — Full review pass (paper, decks, docs, methods)

Independent number audit (~330 claims vs tables/raw records) + method checks. Fixed (paper still 8 pp, check PASS;
pre-review copy `docs/paper/backup_2026-10-12_pre_review/`; PDFs `DRAFT_*_2026-10-12.pdf`, Overleaf `..._2026-10-12`):
- Errors: §4.1 "9 of its 13 failures are wedges" → 7 (9 wedged in all, 2 succeeded); §6.1 sliding "the direction reported for
  other agents" → the opposite (ApexNav assumes a blocked move does not displace the agent); App. C.2 Spearman Habitat vs C2-ps mean
  0.58 → 0.62 (three repeats); Fig. S3 legend "mean of 2" → 3; range/bound endpoints: VLFM p ≥ 0.27 → 0.26, exposure p ≥ 0.35 → 0.34,
  C2-hr p ≥ 0.57 → 0.56, nine pairings p ≤ 0.072 → 0.073, guard refusals 520–650 → 524–651; two perception-stall quarantines (not
  one; the second in `hab_apexnav_srv_llmthr_syncall_r1`); "32 cores" → 24 (32 threads); "no language model is queried" scoped to
  ApexNav; "matches distance_to_goal on 28 of 28" → the three episodes actually checked (2026-09-14 22:22 entry); Table S2 caption;
  C.2 no longer claims Table 4 has a C2-ps column (Fig. 5 has it).
- Overstatements: "the front end costs as much" → "alone costs 7.5"; the release-on-first-message rule is the evaluator's (both the
  Gazebo evaluator and the Habitat server release on the first of /detector/clouds_with_scores or /blip2/cosine_score — same rule in
  both worlds, verified in code), not something ApexNav's node does; "the remainder is the front end" → "consistent with";
  rendering "explains none / unchanged / inconsequential" → "no measurable effect" (CIs allow several points); "transfer without
  loss" → "without measurable loss"; "mostly on steps" → "about half" (27 step episodes carry 46–53 % of the 7.8); flip-rate
  attribution now mentions the asynchronous release; "means stable to about one point" → sd 0.6–2.2; contact-free statistic now
  the matching one (Habitat-solved & C2-failed: 56–64 % no contact); Spearman comparison like-for-like; abstract "every published
  benchmark success rate"; 00861 "adds 39.3"; collision ablation "cannot rule out an effect where the gap is".
- New findings from the method checks: (1) TurtleBot "wedged episodes double" was cliff refusals counted as blocked forwards — wall
  wedges 12–15/repeat vs cylinder 10–14; 11–14/repeat are held at drops by the cliff guard. (2) The guard corrections reran only
  guard-touched episodes (26 + 121 records): selection gives those a fresh draw while others keep their first; estimated upward bias
  of C4-ps SR ≈ 1.7 pp (episodes touched 0/1/2/3 times of 3: 136/26/19/19; SR untouched 71.8 vs reruns 37.2). Disclosed in §3.4,
  §6.7, App. A. (3) Camera height confound C2-ps vs C4-ps: the cylinder's camera follows the navmesh (median 8.4 cm above the scan),
  the TurtleBot's the scanned floor; now stated in §3.2/§6.7. (4) A 1500 s wall cap ended 3 cylinder episodes (1 ApexNav, 2 ASCENT)
  before 500 steps; disclosed in App. A.
- Moved to the supplement to stay at 8 pages: the 30-episode anatomy sentence and the C0-mean sensitivity (App. C.1); trimmed §2.3,
  §3.2, §5, §6.4–6.6 details.
- Docs: root README (headline table, extension results, links), docs/paper/README, PAPER_PLAN thesis values; both decks (TurtleBot
  slide, front-end wording, summary). Correction to the 2026-10-05 note: the TurtleBot climbs 1.5 cm (tb4_spike result.json), not 1 cm.
- Optional runs that would remove the remaining caveats (not started): fresh C4-ps ×3 under the final guard code (≈36 h; removes the
  rerun-selection bias); Gazebo C2-ps with synchronous release (sync-all) ×1–3 (≈10–30 h; tests "remainder = front end" directly);
  an H-ROS repeat (≈3 h; the front-end numbers are single runs); a 200-episode geodesic parity check vs habitat-lab (CPU, ~1 h).

## 2026-10-13 — Bias-removing runs started; geodesic parity on all 200 episodes

- **Geodesic parity, all 200 subset episodes** (`gazebo_track/analysis/geodesic_parity.py` → `logs/gz/geodesic_parity.csv`):
  habitat-lab's `distance_to_goal` at reset (ApexNav's `habitat_eval_hm3dv2` config, patch_config) equals our geodesic service on
  `data/gazebo/navmesh/<scene>.navmesh` on 200/200 (max |diff| < 0.1 mm), so Gazebo success uses exactly Habitat's criterion. Paper
  §3.2 and Table S1 now say "all 200". Note: the subset's `episode_id` repeats within a scene (first attempt matched only 131) —
  `index` (position in the scene's episode list, ApexNav's order) is the episode key.
- **Evaluator option `sync_all`** (run_episodes.py; runner env `SYNC_ALL=true`): release the planner only when both perception
  results (detections and ITM score) of the post-action frame are in, as ApexNav's Habitat evaluation does; default off (all
  existing conditions unchanged). Every Gazebo record now also stores `sync_state` (which results were in at each release).
  The old comment "clouds_with_scores only carries frames with detections" was wrong: H-ROS sync-all waited 0.34 s median, 5
  timeouts in 39,233 steps. Smoke `c2y_smoke` (2 eps): both successes, all releases (1,1), max wait 0.93 s.
- Running (systemd user units): `gz-queue-c2y` (slots 0/2, `queues/c2sync.txt`: C2-ps-sync ×3, `c2y_subset200_r*`),
  `gz-queue-c4f` (slots 4/6, `queues/c4fresh.txt`: fresh C4-ps ×3 under the final guard code, `c4f_subset200_r*`),
  `gz-habsrv-r2` (slot 1, `hab_apexnav_srv_r2`) and `gz-habsrv-sync-r2` (slot 3, HAB_SYNC_ALL=1, `hab_apexnav_srv_syncall_r2`).
  The roslibpy "fragment" exception in the H-ROS logs also occurred in r1 and causes no stalls.

## 2026-10-14 — Final runs in; paper, decks and docs final

- **C2-ps-sync** (`c2y_subset200_r1–r3`, planner waits for both perception results): 72.5 / 72.0 / 72.5 (72.3 ± 0.3), −0.3 [−2.7, 1.8]
  vs C2-ps, 0 quarantines. **H-ROS repeats**: async r2 68.0 (two perception-stall records quarantined and rerun → 200/200), sync r2 73.0.
  Means: H-ROS 68.5 (−8.0 [−12.8, −3.5] vs C0), H-ROS-sync 73.8 (−2.8 n.s.), sync effect in Habitat +5.3 [1.0, 9.3]. Gazebo vs
  H-ROS with the same release rule: +4.2 [−0.4, 8.9] (first message), −1.4 [−6.8, 3.6] (both). → The release rule matters in Habitat
  only; perception waits are similar in both worlds (async 0.22–0.25 s, sync 0.33 s), mechanism not isolated. The paper no longer
  says the 3.8-point remainder "is (consistent with) the front end"; it says it is not physics (Gazebo level with Habitat under the
  same front end), and that the front end costs 8.0 points inside Habitat.
- **Fresh TurtleBot repeats** (`c4f_subset200_r1–r3`, final guard rules): 59.5 / 60.0 / 63.0 (60.8 ± 1.9); 5 physics faults rerun.
  vs cylinder −11.8 [−17.7, −6.3]; step episodes (27) 65.4 → 28.4 (−37.0), drivable (173) 73.8 → 65.9 (−7.9 [−13.3, −2.9],
  now significant). Wall wedges 16–20/repeat (cylinder 10–14) + 16–17 held at drops; tip-overs 2–4; one fall. The old selectively
  rerun repeats (`c4s_subset200_r*`, 64.8) overstated SR by 4.0 [0.3, 7.7] (my 1.7 estimate was too low); they are superseded and
  reported only in App. A. `make_agents.py` now reads `c4f_*`; `make_headline.py` has the `ysync` row and 2-run H-ROS rows.
- Paper rebuilt (8 pp, check PASS; trimmed §3.3/§6.7/§7.1, diagnostic sentence moved to App. C.1); PDFs `DRAFT_*_2026-10-14.pdf`,
  Overleaf `overleaf_does_it_survive_physics_2026-10-14(.zip)` (compiles standalone); pptx `Does_It_Survive_Physics_2026-10-14.pptx`;
  web deck (frontend, next, turtlebot, result incl. new chart, summary, timeline); READMEs. No runs active.

## 2026-11-11 — Paper restructured after the review of 9 Nov (15 remarks); 8 pages, check PASS

Plan: `~/.claude/plans/pasted-content-id-5c32-1-mutable-pixel.md` (approved). Pre-restructure copy (master, builder, checker,
style rules, plan, refs.bib, tables, figure scripts, both .tex/.pdf): `docs/paper/backup_2026-11-09_pre_restructure/` (gitignored).
- **Remarks → changes.** Abstract rewritten: it opens with the state of research (VLM-based zero-shot ObjectNav agents lead HM3D
  in Habitat, a kinematic simulator), has no "We ask" / "We argue", and ends with a one-line release statement (251 → 198 words,
  12 → 2 numbers). Related work merged into the Introduction in the requested order: ObjectNav → Habitat, HM3D and the protocol
  → classic methods (frontiers, SLAM, YOLO / Mask R-CNN, SemExp, PONI, DD-PPO, Habitat-Web) → semantic and VLM methods → the
  missing physics evaluation → our methodology → contributions (last paragraph; no citation after it). New Sec. II Simulation
  Environments (Habitat-Sim / habitat-lab / HM3D vs ROS 2 / Gazebo Harmonic; Table I) and Sec. III State-of-the-Art Navigation
  Models (shared modular pipeline, Fig. 2; ApexNav, VLFM, ASCENT; shared perception models). Benchmark construction is now inside
  Sec. V Experiments (conditions; scenes, robots, episodes; protocol and metric parity; validity and statistics; agents). Code
  text written in words everywhere, tables and figure labels included (MOVE_FORWARD → "the forward action", slam_toolbox →
  "SLAM Toolbox", topic paths, x=y settings, STOP/INIT, tv_monitor → "TV"). Results: each subsection opens with the finding in
  words, carries one or two numbers, points to a figure or table and closes with an interpretation; CIs, p-values and per-repeat
  ranges live in the tables and App. C. Science unchanged (one correction, below).
- **Floats.** Main text 6 figures + 2 tables (was 4 + 3): Fig. 1 overview and Fig. 3 executor redrawn one column (3.49 × 3.24 in
  and 3.49 × 3.01 in; Fig. 1's column headers became the strips "Habitat side / held fixed / Gazebo side"); new Fig. 2
  architecture (fig14), Fig. 5 outcome classes (fig15, replaces Table 5) and Fig. 6 agent transfer (fig17, replaces Table 13);
  new Table I simulators (T16, six aspects); Fig. 4 decomposition and Table II subset as before. To the supplement: renderer
  figure (S4), Table 5 (S5), Table 13 (S11), and, in the page cut below, the episode figure and the full simulator table (S1).
  New supplement figures: S5 scene 00829 episode 22 under Habitat, C2 and C2-ps; S9 distance to the goal at false-positive
  stops; S10 camera views at six such stops; S14 TurtleBot on drivable vs step episodes. Supplement: 13 pages, Figs. S1–S14,
  Tables S1–S15. Label fix: `make_fig_executor.py` and `make_result_figures.py` (timing figure, S13) had action 4 as "look up"
  and 5 as "look down"; the evaluator uses 4 = look down, 5 = look up. Labels fixed and figures regenerated; no data changed.
- **Checkers (remark 3).** New `latex/check_prose.py`: rules E1–E8 of PAPER_STYLE_RULES section E (section order, contributions
  last, abstract, register, no code text, number density, sentence length, em dashes; `--stats`, `--hook`), run by
  `check_paper.py` as rule 14 together with E5 on the built PDFs, captions and placed figures. New `latex/make_paper.sh` (build →
  tectonic main + supplement → check; `--if-stale`, `--stop-hook`). Project `.claude/settings.json`: PostToolUse hook on
  Edit/Write/MultiEdit (`check_prose.py --hook`, exit 2 with the violations) and Stop hook (`make_paper.sh --stop-hook`, blocks
  the end of a turn once). Hook test: MOVE_FORWARD typed into a paragraph → exit 2 with the E5 message, removed → exit 0. The
  same token in a heading passed, because `parse()` keeps headings as block metadata; E4/E5 now scan headings too (retest exit 2).
  `check_paper.py` rule 2 now also counts undefined references and citations in the supplement's logs (a `\cite` and a
  main-figure `\ref` injected into an appendix in a scratch copy → FAIL "2 in the supplement"); style rule 8c documents why.
  Old master against the new rules: 148 violations (E1 2, E2 1, E3 2, E4 6, E5 40, E6 58, E7 37, E8 2); now 0.
- **Plugins (remark 15)**, project scope in `.claude/settings.json`: `humanizer@humanizer` (blader/humanizer) and
  `ml-paper-writing@ai-research-skills` (Orchestra-Research/AI-Research-SKILLs, sparse checkout of `.claude-plugin` and
  `20-ml-paper-writing`: skills ml-paper-writing, academic-plotting, systems-paper-writing, presenting-conference-talks).
  Hooks and plugins load only in a Claude Code session started at the repository root (this one started in `~`, so the checks
  were run by hand). academic-plotting's diagram mode needs Gemini; the diagrams are matplotlib.
- **Readability, before → after** (`check_prose.py` counts, Sections I–VIII): 4,635 → 4,472 words; numbers per 100 words 7.1
  → 2.2 (Results 14.5 → 3.8); sentences over 30 words 65 → 6; sentences with ≥ 3 numbers 48 → 4 (Results 30 → 2, back to back
  14 → 0).
- **Correction (the one science-facing change).** The parity table (App. B) said Gazebo runs "as fast as compute allows". All
  148 converted worlds (`data/gazebo/worlds`, written by `convert_scene.py`, `--rtf` default 1.0) set `<real_time_factor>1.0`,
  and `sim.launch.py` passes no override, so the row now reads "simulation paced to wall-clock time (real-time factor 1)". The
  "unlocked RTF" in the `sim.launch.py` docstring (line 5) is stale; not changed in this paper-only commit. Also restored in
  Sec. VI-A: wall sliding (C1) lowers 00861 success to 75.0 % "but the difference is not significant" (p = 0.45, App. C), and
  "the opposite of its effect on other agents"; the number cut had dropped both.
- **Number audit** (every number in the new master that is not in the old master, `tables/*.md` or `numbers*.json`): two new
  quantities, both traced. Episode 00829/22: H-ROS repeats 205 and 96 steps; C2 stops 6.32 / 6.33 / 6.31 m from the goal in all
  three repeats; C2-ps succeeds after 100 / 100 / 96 actions. Fig. S14: TurtleBot climb blocks 2.3 per drivable vs 13.6 per
  step episode; SR 73.8 vs 65.4 (cylinder) and 65.9 vs 28.4 (TurtleBot) on 173 drivable and 27 step episodes. No old number
  lost; headline values match `numbers.json`.
- **Page budget.** First full rewrite: 10 pages (2.29 columns over 8). Mixed cut (the user's choice): episode figure and full
  simulator table to the supplement (main text keeps the six-aspect Table I), ≈ 450 words of Experiments procedure to App. C,
  Introduction −150 words, passing citations dropped, IEEE "et al." for more than six authors → 9 pages (+0.87). Trims, a
  table-width fix and IEEE venue abbreviations → +0.51; content-preserving tightening → +0.20; Figs. 1 and 3 one column →
  8 pages with 0.32 column spare (0.19 with a four-author block and five `\thanks`). Gauge: pdftotext word boxes on pages ≥ 8,
  with the text block fixed at y = 53.0–748.1 pt.
- **Bibliography** 49 → 70 entries, none removed: 20 references (MP3D, Gibson, AI2-THOR, ProcTHOR, Habitat 2.0, Habitat-Web,
  DD-PPO, SemExp, ANS, PONI, CoW, ZSON, CLIP, Yamauchi frontiers, YOLO, Mask R-CNN, RAM++, D-FINE, Qwen2.5, DART), each
  confirmed against two sources (arXiv plus CrossRef, OpenReview or Semantic Scholar), plus IEEEtran's style-control entry. 60
  cited (was 44). No longer cited: habitat-lab issue 2146, HomeRobot, NavDP, TriHelper; added and dropped again in the cut:
  AI2-THOR, ANS, ProcTHOR, OpenFMNav, VLMaps (uncited entries do not print). ASCENT's tagger is RAM++
  (`ram_plus_swin_large_14m.pth` in its code).
- **Builder / checker fixes.** Prose tables get p{} widths ∝ (longest cell)^0.7 minus the column padding (Table I overflowed by
  2·ncol·`\tabcolsep`); `caps_hits()` ignores STOP inside small-caps runs (IEEEtran sets table captions in small caps, and
  pdftotext returns them in capitals); appendices carry no citations and no main-float numbers (rule 8c).
- **Verification.** `make_paper.sh` PASS: main 8 pages, supplement 13; 0 undefined references in either; every placed figure at
  scale 1.00, Table II 0.95, supplement tables ≥ 0.88 (S5 0.96, S9 0.94, S12 0.88); prose rules E1–E8 pass. Every page rendered
  at 110 dpi and inspected. Supplement page 4 has an empty left column (text, `\clearpage`, then the floats); removing the
  `\clearpage` did not help, so the layout stays.
- **Open (not changed):** fig2's panel title is not gated on NOTITLE and its map may be mirrored (`make_fig_matching.py:19`);
  untypeset table notes still name code (`T3_subset.md:36`, `T8_renderer.md:29`); the Create 3 climb limit has no documented
  source; the near-miss reading of Fig. S9 is not in the text (geodesic distance alone cannot separate a misidentified object
  from a true one seen through a wall or across floors); the stale `sim.launch.py` docstring.
- Deliverables: PDFs `DRAFT_*_2026-11-11.pdf`; Overleaf `overleaf/` and `overleaf_does_it_survive_physics_2026-11-11(.zip)`.

## 2026-11-29 — native VLFM/ASCENT evaluation

Journal reviewer request: VLFM and ASCENT in their **own published habitat-lab evaluation** (their trainers, their HM3D configs) on
the frozen 200-episode subset, 2 repeats each, to set beside the H-ROS runs (`logs/gz/vlfm_hab_r1` 63.5 %, `logs/gz/ascent_hab_r1`
68.0 %, success at 0.2 m). Code: `gazebo_track/native_eval/` (new), summary `docs/paper/summarise_native.py`. Records:
`logs/native/<agent>_r<k>/<scene>/ep_<index>_id<orig id>_<category>.json` (index = subset200.json key), log `logs/native/<run>.log`,
resolved config `logs/native/<run>/config.yaml`, settings + versions `settings.json`.

- **Environments.** VLFM: new conda env **`vlfm_native`** (VLFM's pins): python 3.9.19, habitat-sim 0.2.4 headless+bullet (conda
  aihabitat), habitat-lab / habitat-baselines 0.2.420230405 (PyPI), torch 1.12.1+cu113 / torchvision 0.13.1, numpy 1.26.4,
  opencv-python 4.5.5.64, open3d 0.19.0, flask 3.1.3, frontier_exploration @8523aa8 and depth_camera_filtering @39d6e2f (the
  commits in `~/venvs/vlfm`); VLFM @584ed56 from `gazebo_track/third_party/vlfm` on PYTHONPATH (not pip-installed; groundingdino,
  lavis, mobile_sam and yolov7 are server-side only and not installed). `~/venvs/vlfm` and the other envs are untouched.
  ASCENT: the existing `~/venvs/ascent` (over conda `apexnav`): habitat-sim 0.3.1, habitat-lab / habitat-baselines 0.3.1 = the clean
  v0.3.1 clone `gazebo_track/third_party/habitat-lab` (no local diff; the version ASCENT pins), torch 2.6.0+cu124, transformers
  4.46.3, bitsandbytes 0.48.2; ASCENT @8f7bbf9 with its own `third_party/` (frontier_exploration @8523aa8, VLFM @584ed56).
- **Entry points.** `vlfm_native.py` runs the body of VLFM's `vlfm.run.main` (config `experiments/vlfm_objectnav_hm3d`,
  `VLFMTrainer`, `HabitatITMPolicyV2`); `ascent_native.py` runs `ascent.run.main` (`eval_ascent_hm3d.yaml`, `AscentTrainer`,
  `Ascent_Policy`). Both are called through hydra with the agent's own config path; `run_native.sh <agent> <run> [dataset]` sets
  the environment, a GPU guard (agent need + 3 GB reserve) and resumes (episodes without a record are re-run from a filtered copy
  of the dataset, up to 3 passes). Data symlinks (both clones, untracked): `data/scene_datasets/hm3d_v0.2` → `data/hm3d_v0.2`,
  `data/datasets/objectnav/hm3d/{v2_subset200_uid,v2_smoke3_uid,v2_ascent_smoke3_uid}`; VLFM's `data/dummy_policy.pth` made by
  its own `python -m vlfm.utils.generate_dummy_policy`.
- **Dataset.** `data/objectnav_hm3d_v2_subset200_uid/` (`native_eval/make_uid_dataset.py`): the 200 subset episodes, same
  order/goals/starts, plus `info.subset_index` (and `orig_episode_id`). Needed because **habitat-lab's ObjectNav loader renumbers
  episode_id to the position in each content file**, so the record writer cannot key on episode_id (the first VLFM smoke wrote
  ep_000/001/002 for indices 3/9/10). `episode_id` is also set to str(index) for readability (overwritten on loading).
- **Settings, both agents (from the resolved configs, also in every record):** habitat-lab ObjectNav-v1 HM3D benchmark config —
  success = STOP within **0.1 m** geodesic of a goal view point, **500** steps, **allow_sliding False**, forward 0.25 m, turn 30°
  (tilt 30°), agent radius 0.18 m, height 0.88 m, RGB-D 640×480 HFoV 79°, depth 0.5–5 m, end_on_success. VLFM: habitat's default
  episode iterator (shuffle True, seed 100), no video (habitat-baselines 0.2.4 default `video_option: []` → `visualize=False`, as
  in H-ROS; ITMPolicyV2 updates its value map every step either way). ASCENT: `shuffle: False`, `video_option: [disk]` as
  published (→ `visualize=True`, as the H-ROS node, which built the policy from the same yaml; videos in `<run>/video`, ~1 GB/run),
  nearby 3.0 m, top-3, obstacle-map area 1.5.
- **Deviations (none in a decision path):**
  (1) Perception: the benchmark's shared servers (ApexNav's server modules, same checkpoints; GroundingDINO :12181, BLIP-2 ITM
  :12182, MobileSAM :12183, YOLOv7 :12184 = VLFM's own default ports) through the client adapters of the H-ROS nodes
  (`agents/vlfm/vlfm_node.py`, `agents/ascent/ascent_node.py`): thresholds sent per request (VLFM's / ASCENT's server defaults),
  no lock files, 10 s HTTP timeout. ASCENT: Qwen2.5-7B-Instruct 4-bit NF4 (`agents/ascent/qwen_server.py`) and its RAM++ / D-FINE
  servers, as in H-ROS and Gazebo. So native vs H-ROS differs only in the evaluation front end (habitat-lab env + trainer vs ROS).
  (2) **No HM3D semantic annotations on this machine** (only the habitat meshes; 00861's example copy aside): frontier_exploration's
  `FrontierExplorationMap` (VLFM's `top_down_map`, ASCENT's `multi_floor_map` subclass) draws the target bounding boxes from the
  semantic scene and raised IndexError. Override `draw_goal_aabbs=False` + `native_common.patch_no_semantics()` (empty target-bbox
  mask when the semantic scene has no objects). These only feed videos and VLFM's `failure_cause` labels → **`failure_cause` in
  the records is not meaningful** (target never "seen"); use stop / distance / steps. Fixing it needs the
  `hm3d_val_semantic_annots_v0.2` download (Matterport token).
  (3) A read-only measure `native_record` (pose, collision flag and action per step; path length; start geodesic; STOP flag) and
  a per-episode writer hooked on `vlfm.utils.episode_stats_logger.log_episode_stats` (both trainers call it once per episode).
  (4) CPU thread pools capped at 4 (`OMP/OPENBLAS/MKL/NUMBA_NUM_THREADS`; uncapped VLFM kept ~9 cores busy beside the
  wall-clock-paced Gazebo queues). The first 20 uncapped r1 episodes are in `logs/native/_aborted/vlfm_r1_unthrottled` (r1
  restarted from scratch; the re-run first episode was identical: 00802/1 STOP at 0.106 m after 441 steps).
- **Smoke tests.** VLFM (`gz-native-vlfm-smoke`, 00800 indices 3/9/10, `logs/native/vlfm_smoke`): 2/3 native successes (bed 189
  steps 0.046 m; TV 219 steps 0.058 m); sofa = false-positive STOP at 0.285 m after 126 steps — **identical to H-ROS** (0.285 m,
  126 steps); H-ROS's bed/TV successes took 130/99 steps. Run twice: identical. 0.23–0.4 s/step; GPU 1.95 GB + 0.27–0.53 GB sim
  worker. ASCENT (`gz-native-ascent-smoke`, three short episodes 00877/26 chair, 00832/2 bed, 00827/10 sofa,
  `logs/native/ascent_smoke`), **CPU-light because the GPU was full** (Qwen2.5-7B bf16 on the CPU = smoke-only
  `native_eval/qwen_cpu_server.py`, client timeout 300 s via `NATIVE_SMOKE_QWEN_TIMEOUT`; RAM++ / D-FINE on the CPU; agent 1.3 GB +
  0.3 GB sim on the GPU; guard unit `gz-native-ascent-smoke-guard` would have stopped it below 2.5 GB free): 3/3 records, 1/3 native
  success (chair, 33 steps, 0.044 m — identical to H-ROS); bed and sofa STOP at 0.156 / 0.155 m = failures at 0.1 m, successes at
  0.2 m (H-ROS: bed 0.150 m after 35 steps; sofa 0.155 m after 37 steps, identical). One Qwen answer was not JSON ("Index: None"), handled by
  ASCENT's own fallback (also seen in the H-ROS logs). The chained unit repeats the smoke with the GPU servers before its full runs.
- **Units.** `gz-native-vlfm`: `vlfm_r1` then `vlfm_r2` (one at a time: two VLFM processes would leave ~3.5 GB free next to the
  Gazebo renderers, which grow with the scene); ~55 s/episode → about 3 h per repeat. `gz-native-ascent`
  (`native_eval/chain_ascent.sh`): reads (never touches) `gz-queue-ra`, `gz-queue-rb`, `gz-native-vlfm`; once all are inactive
  and ≥ 14.3 GB GPU is free (Qwen 6.2 + RAM++/D-FINE 3.5 + agent 1.6 GB + 3 GB reserve) it starts ASCENT's GPU servers
  (`agents/ascent/servers.sh`, inside the unit), stops the CPU smoke servers if still up, runs the GPU smoke `ascent_smoke_gpu`
  (same 3 episodes; full runs only if 3/3 records), then `ascent_r1`, `ascent_r2` one at a time (H-ROS ASCENT took 9.3 h for
  200 episodes). Log `logs/native/chain_ascent.log`.
- **First signal (partial, not a result):** VLFM r1 STOPs often land 0.1–0.2 m from a view point (00802: 0.106 m, 0.158 m), and
  H-ROS VLFM's own records give 41.5 % at 0.1 m vs 63.5 % at 0.2 m (ASCENT 48.0 vs 68.0) → the success radius alone separates the
  agents' published rule from the benchmark's; the summary reports both.
- Summary when the runs are in: `~/miniconda3/envs/apexnav/bin/python docs/paper/summarise_native.py --out
  docs/paper/tables/T_native.md --csv docs/paper/tables/native_paired.csv` (per-run SR/SPL at the native rule, SR@0.1, SR@0.2,
  SPL@0.2, mean ± sd; paired ΔSR vs H-ROS per repeat and pooled, bootstrap CI, McNemar, Wilcoxon on SPL@0.2).
- Lessons: hydra overrides with `{split}` must be quoted (`habitat.dataset.data_path='…/{split}/{split}.json.gz'`); structured
  configs added at run time must be module-level classes (habitat's VectorEnv pickles the config to forkserver workers); do not
  edit `run_native.sh` / `chain_ascent.sh` while a unit executes them (bash reads scripts incrementally).
