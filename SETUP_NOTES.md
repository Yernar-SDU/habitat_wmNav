# WMNav setup notes (this machine)

Companion to `wmnav_plan.md`. Records what was actually done, what differs from the plan, and how to run things.
Last updated: 2026-09-06.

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

- HM3D val scenes: need Matterport HM3D credentials. Then, in the `wmnav` env:
  `python -m habitat_sim.utils.datasets_download --username <u> --password <p> --uids hm3d_val_v0.1 hm3d_val_v0.2 --data-path data/_hm3d_dl`
  and move/symlink `.../hm3d-0.1/hm3d/val/*` into `data/hm3d_v0.1/val/` and `.../hm3d-0.2/hm3d/val/*` into `data/hm3d_v0.2/val/`.
- MP3D: EULA form, then `python2.7 download_mp.py --task habitat -o data/_mp3d_dl` (python2 is present at /usr/bin/python2).
- Gemini API key for the reference reproduction (Phase 2). Set in `WMNavigation/.env`.
- Model weights live in `habitat_wmNav/hf_cache` (`HF_HOME`), because `~/.cache/huggingface/hub/.locks` is root-owned and unwritable.
- `sudo` needs a password, so nothing system-level (apt, driver) was touched. tmux came from conda instead.
