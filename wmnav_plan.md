# WMNav: Reproduction & Research Plan

**Paper:** *WMNav: Integrating Vision-Language Models into World Models for Object Goal Navigation* — arXiv:2503.02247, IROS 2025 **Oral**. Nie, Guo, Duan, Zhang, Chen (CAS Institute of Automation / Wuhan U / UTS / XJTU / Waytous).
**Code:** https://github.com/B0B8K1ng/WMNavigation (177★, 27 commits)
**Built on:** VLMnav (Goetting, Singh, Loquercio — arXiv:2411.05755)

**Target machine:** Ubuntu 20.04.6 LTS · i9-14900K (24C/32T) · RTX 4090 24 GB · 2 TB SSD

---

## 0. Why this is the right pick, briefly

- Pure Python, conda-installed. No ROS, no C++, no catkin. Your OS choice is irrelevant to it.
- `habitat-sim=0.3.1` — the modern branch, not the torch≤1.9 legacy trap.
- `model_cls: GeminiVLM | QwenVLM` is a **config line**. Heavy API model and local Qwen behind one OpenAI-compatible interface.
- `parallel.sh` ships multi-GPU parallel evaluation with Flask aggregation and wandb logging. Almost nobody else does.
- **It has a documented, exploitable weakness in its own ablation table** (§6.1). That's your paper.

---

## 1. What WMNav actually does

Three VLM roles inside a world-model loop. Understand this before you touch code, because your contribution lives in the role structure.

### 1.1 Per-step loop

At each step the agent rotates through **six headings** {30°, 90°, 150°, 210°, 270°, 330°} capturing six RGB-D frames, stitched into a panorama `I_t^pan`.

**① PredictVLM (the world model).** Takes the panorama, outputs a *curiosity value* 0–10 per direction — the predicted likelihood the goal lies that way.

```
Score_t = PredictVLM(I_t^pan)
```

**② Curiosity Value Map (memory).** A `map_size × map_size × 1` top-down grid, values 0–10. Initialised to **all 10** (target could be anywhere). Scores are projected from egocentric to top-down using depth + pose, then fused:

```
M_t^cv(u,v) = min( M_{t-1}^cv(u,v),  M_t^nav(u,v) )
```

The `min` is the key design choice: **curiosity only ever decreases.** A room you've seen without the goal drops to 0 permanently. This is what kills the back-and-forth oscillation that plagues frontier methods.

The map is then re-projected onto the panorama, per-direction averages taken, and the highest-scoring direction `ᾱ` selected.

**③ PlanVLM (subtask decomposition).** Given the selected view `I_t(ᾱ)` and the previous subtask, emits a new subtask plus a `GoalFlag`:

```
SubTask_t, GoalFlag_t = PlanVLM( I_t(ᾱ), SubTask_{t-1} )
```

Subtasks are intermediate objectives — "find the corridor leading to the bedroom" → "reach the bedroom door" → "approach the bed". They serve as a **dense pseudo-reward** in an otherwise sparse task. Together with `GoalFlag` they form the *cost* `c_t`, which is fed back into the prompts of the policy VLMs. That prompt-conditioning **is** the optimisation — no weights are ever updated.

**④ Two-stage Action Proposer + ReasonVLM.** Actions are **polar coordinates** `(r_t, θ_t)`, not discrete primitives. K vectors are sampled at angular intervals from the navigable region, filtered against the exploration map, distance-clipped, then annotated back onto the image as numbered arrows. ReasonVLM picks one.

- *Exploration stage* → `ActionVLM` selects from the filtered candidate set.
- *Goal-approaching stage* (fires once GoalFlag is true) → `GoalProposer` densely re-samples with the length constraint **removed**, and `GoalVLM` picks the vector terminating at the goal's ground location. Stopping is then **geometric**, not VLM-judged:

```
StopFlag = (DistanceToGoal < d_thres)
```

That last decision — refusing to let the VLM call `stop` — is why their stopping is reliable.

### 1.2 The critical thing to notice

`PredictVLM`, `PlanVLM`, and `ReasonVLM` are three **different jobs with different requirements**, and the paper uses **the same model for all three**. Table III states it explicitly: *"for each row of the table, all the VLMs used in the framework are guaranteed to be of the same model."*

Hold that thought until §6.2.

---

## 2. Reproduction targets

### Table I — main results (Gemini 1.5 Pro)

| Benchmark | SR % | SPL % |
|---|---|---|
| HM3D **v0.1** (2000 eps, 20 scenes, 6 cats) | **58.1** | **31.2** |
| MP3D (2195 eps, 11 scenes, 21 cats) | **45.4** | **17.2** |

### Table II — ablation on HM3D **v0.2** (1000 eps, 36 scenes)

| # | Memory | SD | TAP | SR % | SPL % |
|---|---|---|---|---|---|
| a | None | ✗ | ✗ | 65.8 | 25.8 |
| b | None | ✓ | ✗ | 67.4 | 33.1 |
| c | Text-Image | ✓ | ✗ | 62.0 | 29.6 |
| d | **CVM** | ✗ | ✗ | 69.5 | **34.9** |
| e | **CVM** | ✓ | ✗ | 70.1 | 34.7 |
| f | **CVM** | ✓ | ✓ | **72.2** | 33.3 |

*SD = subtask decomposition, TAP = two-stage action proposer, CVM = curiosity value map.*

### Table III — VLM ablation (HM3D v0.1)

| VLM | SR % | SPL % |
|---|---|---|
| Gemini 1.5 Flash | 53.5 | 27.0 |
| Gemini 2.0 Flash | 57.9 | 30.7 |
| Gemini 1.5 Pro | 58.1 | 31.2 |

Note the repo's default config is `gemini-2.0-flash`, i.e. **the second-best row**, not the paper's headline. Reproducing 58.1 requires switching to 1.5 Pro. Reproducing with the default should land near 57.9.

---

## 3. Protocol warnings — read before claiming anything

These will bite you at review time if you don't handle them now.

**① The step budget is 40, not 500.** *"We set 40 as the agent's maximal navigation steps."* Every other paper in this space (ApexNav, AECNav, SysNav, SG-Nav) uses **500**. The reconciliation is that a WMNav "step" is one polar-coordinate move of up to `max_action_dist: 1.7 m` plus a six-frame panorama, whereas a standard step is a 0.25 m primitive. Roughly, 40 WMNav decisions ≈ 270 primitive steps of travel, plus 240 rotation actions for the panoramas. **You must state this explicitly** in any comparison table, and ideally report a primitive-action count alongside.

**② The paper contradicts itself on `d_thres`.** Section IV-B: *"d_thres is set to 1.0, which means if the agent stops when the distance to the goal is less than 0.1m, the episode is considered successful."* 1.0 and 0.1 can't both be right. Standard ObjectNav is **1.0 m**. Verify against `config/WMNav.yaml` and the env code, and record what you actually ran.

**③ The headline HM3D-v0.2 number (72.2) lives in an ablation table**, not the main results table. Main results are v0.1 and MP3D. When AECNav's comparison table cites "WMNav 72.2/33.3 on HM3D-v2," it's pulling from Table II row f.

**④ Gemini is stochastic.** Set temperature to 0 wherever the API allows, pin the model version string (`gemini-2.0-flash` is a moving alias), and run ≥3 seeds.

**⑤ Agent geometry:** cylinder r=0.18 m, h=0.88 m; camera 640×480, HFoV 79°, **pitched down 14°**. That downward tilt is load-bearing — it's what makes navigable-area estimation work. Don't "fix" it.

---

## 4. Environment build on Ubuntu 20.04

### 4.1 Your OS is fine, and has one advantage

glibc 2.31 clears every floor that matters. habitat-sim conda binaries are built against old glibc. Conda supplies its own Python 3.9, so Ubuntu's system 3.8 is irrelevant.

**Bonus:** MP3D's official `download_mp.py` requires **python2.7**, which is a one-line apt install on 20.04 and a genuine nuisance on 24.04. Your OS choice makes the MP3D download easier.

**The one caveat** is vLLM (needed only for the local-Qwen path). Current vLLM releases want Python 3.10+ and glibc ≥ 2.35 for several targets, and recent wheels assume CUDA 12.9+. On 20.04 you pin to the 0.7.x–0.8.x era, which is what WMNav's README asks for anyway (`vllm>0.7.2`). Since vLLM runs as a **separate HTTP server**, it doesn't need to share the conda env — or even the host. Containerise it if the pin fights you.

### 4.2 System prep

```bash
# NVIDIA driver for RTX 4090 (AD102, sm_89) — needs >= 520; use 550
sudo add-apt-repository ppa:graphics-drivers/ppa
sudo apt update && sudo apt install nvidia-driver-550
sudo reboot
nvidia-smi          # confirm driver 550+, 24576 MiB

sudo apt install tmux git build-essential python2   # python2 for MP3D download
```

Enable Ubuntu Pro ESM (free, personal, up to 5 machines) — 20.04 standard support ended April 2025.

### 4.3 Core environment

```bash
# Miniconda if not present
conda create -n wmnav python=3.9 cmake=3.14.0 -y
conda activate wmnav
conda install habitat-sim=0.3.1 withbullet headless -c conda-forge -c aihabitat -y

git clone https://github.com/B0B8K1ng/WMNavigation
cd WMNavigation
pip install -e .
pip install -r requirements.txt
```

**Smoke test before anything else:**

```python
python -c "import habitat_sim; print(habitat_sim.__version__)"
```

If that fails, stop. Nothing downstream matters.

### 4.4 vLLM server (separate env — do NOT put this in `wmnav`)

```bash
conda create -n vllm-server python=3.10 -y
conda activate vllm-server
pip install "vllm==0.8.5"        # pin; newer wants glibc 2.35+
pip install accelerate qwen-vl-utils

# 3B fits comfortably alongside habitat instances on one 4090
vllm serve Qwen/Qwen2.5-VL-3B-Instruct \
  --port 8000 --host 0.0.0.0 --dtype bfloat16 \
  --limit-mm-per-prompt image=5,video=5 \
  --gpu-memory-utilization 0.45
```

`--gpu-memory-utilization 0.45` is essential. vLLM defaults to 0.9 and will eat the GPU you need for Habitat instances. See §5.2.

Then in `.env`:

```
GEMINI_BASE_URL="http://localhost:8000/v1"
GEMINI_API_KEY="EMPTY"
```

and in `config/WMNav.yaml`:

```yaml
vlm_cfg:
  model_cls: QwenVLM
  model_kwargs:
    model: Qwen/Qwen2.5-VL-3B-Instruct
```

### 4.5 Datasets

Set `DATASET_ROOT` in `.env`. WMNav expects this exact tree:

```
<DATASET_ROOT>/
├── hm3d_v0.1/val/00800-TEEsavR23oF/{*.navmesh,*.glb}
│   └── hm3d_annotated_basis.scene_dataset_config.json
├── objectnav_hm3d_v0.1/val/{content/*.json.gz, val.json.gz}
├── hm3d_v0.2/val/00800-TEEsavR23oF/{*.basis.navmesh,*.basis.glb}
│   └── hm3d_annotated_basis.scene_dataset_config.json
├── objectnav_hm3d_v0.2/val/{content/*.json.gz, val.json.gz}
├── mp3d/17DRP5sb8fy/{*.glb,*.house,*.navmesh,*_semantic.ply}
│   └── mp3d_annotated_basis.scene_dataset_config.json
└── objectnav_mp3d/val/{content/*.json.gz, val.json.gz}
```

Note v0.1 uses `*.glb` / `*.navmesh` while v0.2 uses `*.basis.glb` / `*.basis.navmesh`. Getting this wrong produces confusing scene-load failures.

Episode datasets:
- `objectnav_hm3d_v1.zip`, `objectnav_hm3d_v2.zip`, `objectnav_mp3d_v1.zip` from `dl.fbaipublicfiles.com/habitat/data/datasets/objectnav/`

Scene datasets require applications — **start both on day 1**:
- HM3D: https://matterport.com/habitat-matterport-3d-research-dataset → val splits only, you don't need train
- MP3D: https://niessner.github.io/Matterport/ → EULA, **1–2 week turnaround**, then `python2.7 download_mp.py`

**Disk budget:** HM3D val v0.1 + v0.2 + MP3D habitat variant + episodes ≈ 40–60 GB. Your 2 TB is not a constraint. Reserve ~100 GB for logs, gifs, and visualisations — `save_visualization` output grows fast.

---

## 5. Compute planning for one 4090

### 5.1 The VLM call budget is the real cost

Per step: 1 PredictVLM (panorama) + 1 PlanVLM (selected view) + 1 ReasonVLM (annotated view) ≈ **3–4 multimodal calls**. At 40 steps max, that's up to **~160 calls per episode**.

| Benchmark | Episodes | Approx. VLM calls per full sweep |
|---|---|---|
| HM3D v0.2 | 1,000 | ~120–160 k |
| HM3D v0.1 | 2,000 | ~240–320 k |
| MP3D | 2,195 | ~260–350 k |

**Price the Gemini path before you run it.** At these volumes a single full sweep is a real expense, and you will run many sweeps. This is precisely why the local-Qwen path matters and why I'd make it your default.

### 5.2 GPU memory split on 24 GB

| Consumer | VRAM |
|---|---|
| Qwen2.5-VL-**3B** bf16 + KV cache @ `--gpu-memory-utilization 0.45` | ~11 GB |
| Habitat instance | ~0.32 GB each (per README) |
| **Remaining for ~10–12 instances** | ~4 GB |
| Headroom | ~9 GB |

Qwen2.5-VL-**7B** needs ~16 GB and leaves too little for parallel Habitat instances on a single card. **Start with 3B.** Run 7B only for a final single-instance quality comparison, or rent a second GPU for it.

### 5.3 Parallelism

`parallel.sh` ships configured for a 5-GPU cluster. Rewrite for your box:

```bash
NUM_GPU=1
GPU_LIST=(0)
INSTANCES=10                    # CPU-bound; i9-14900K = 24C/32T
NUM_EPISODES_PER_INSTANCE=100   # 1000 eps / 10 instances (HM3D v0.2)
MAX_STEPS_PER_EPISODE=40
DATASET="hm3d_v0.2"
```

Habitat stepping is CPU-bound, so instance count tracks your 24 cores more than your VRAM. Start at 8, watch `htop` and `nvidia-smi`, tune upward. Leave 4+ threads for the vLLM server.

**Rough wall-clock estimate** (local 3B, 10 instances): ~1.5–2 min/episode amortised → **HM3D v0.2 full sweep in 3–4 hours**. MP3D roughly double (larger scenes). Budget 3× that for reruns and seeds. This is very comfortable on your hardware — you can iterate daily, which is the entire reason to prefer WMNav.

---

## 6. Where the research contribution is

Two openings, both grounded in the paper's own tables. The second is stronger and is where your dual-agent idea lands.

### 6.1 Their ablation shows TAP trades SPL for SR — and nobody noticed

Look at Table II again:

| Config | SR | SPL |
|---|---|---|
| (d) CVM only | 69.5 | **34.9** ← best SPL in the paper |
| (e) CVM + SD | 70.1 | 34.7 |
| (f) CVM + SD + TAP (**full model**) | **72.2** | 33.3 |

**The full model is not the best SPL configuration.** Adding TAP buys +2.1 SR and costs −1.4 SPL. The paper reports this and never discusses it.

The mechanism is clear from the method: the goal-approaching stage removes the length constraint and densely re-samples, so once `GoalFlag` fires the agent commits to a detour toward a candidate. When the flag fires on a **false positive**, that detour is pure wasted path — success is unaffected (it recovers) but SPL is permanently damaged.

**The fix writes itself: gate TAP on confidence.** Only enter goal-approaching when the target hypothesis is well supported; otherwise stay in exploration. Concretely:

- Track `GoalFlag` across consecutive steps and require k-of-n agreement before committing (AECNav's stopping rule is exactly this: τ_stop exceeded in ≥2 of 5 frames).
- Better: replace the binary flag with an **accumulated log-odds belief** per candidate location, à la AECNav — positive evidence when the goal is confirmed, negative when a visually-similar distractor scores higher, negative when an expected detection is missing. AECNav's ablation values this mechanism at **+12.8 SR**, and its code is unreleased.
- Cheapest first experiment: make the commit threshold a config parameter and sweep it. You will get an SR/SPL Pareto curve out of a config sweep, which is a figure.

**Target: 72.2 SR at ≥34.9 SPL.** That's beating the full model on SR-parity while recovering the best ablation's SPL — a clean, defensible claim.

### 6.2 Heterogeneous role assignment — your dual-agent plan, precisely

This is the better contribution.

WMNav has three VLM roles with genuinely different demands:

| Role | Input | Frequency | What it needs | Latency sensitivity |
|---|---|---|---|---|
| **PredictVLM** | full panorama | 1×/step | world knowledge, semantic priors, "where do beds live" | low — it's a slow prior |
| **PlanVLM** | 1 view | 1×/step | short-horizon reasoning, goal detection | medium |
| **ReasonVLM** | 1 annotated view | 1×/step, most decisive | *spatial* precision — picking arrow #7 vs #8 | high |

**Table III only ever tested homogeneous assignments.** Every row uses one model for all three roles. The paper says so in as many words.

That leaves the entire assignment space unexplored, and it is exactly the architecture you described: a heavyweight internet-connected model for global reasoning, a lightweight fast model for local decisions.

**The hypothesis worth testing:** PredictVLM benefits most from scale (it's a pure world-knowledge query), while ReasonVLM is a spatial-grounding task where a small model may be nearly as good and 10× cheaper. If true, `PredictVLM=Gemini-1.5-Pro, PlanVLM=3B, ReasonVLM=3B` gets most of the accuracy at a fraction of the cost and latency.

**Experiment design.** With 3 roles × 3 tiers (Gemini 1.5 Pro / Gemini 2.0 Flash / Qwen2.5-VL-3B local) the full grid is 27 cells. Don't run all 27 on 1000 episodes. Instead:

1. **Screen** on a fixed 200-episode HM3D-v0.2 subset — all 27 cells, ~1 GPU-day.
2. **Single-role sensitivity:** hold two roles at 3B, vary the third. Three curves, directly answering "which role deserves the big model?"
3. **Full evaluation** of the 3–4 Pareto-optimal assignments on the complete 1000 episodes, 3 seeds.
4. **Report the Pareto frontier**: SR vs. cost-per-episode, and SR vs. wall-clock-per-episode.

**Why this is publishable.** It is the first cost-aware analysis of role–model assignment in a modular VLM navigation agent. It produces an actionable deployment result (which is the robotics angle), it needs no training, it runs entirely on one 4090, and it directly extends a table the authors published as homogeneous-only. It also connects to the System-1/System-2 literature (GR00T N1, Helix) — cite that framing so a reviewer doesn't raise it as missing related work.

**Do §6.1 and §6.2 together and you have a paper:** an efficiency fix (adaptive TAP gating) plus a cost-efficiency analysis (heterogeneous roles), both validated on three benchmarks.

### 6.3 Secondary ideas, cheaper

- **CVM initialisation.** All cells start at 10 — a uniform prior. An LLM-derived room-category prior ("toilets are in bathrooms") could initialise it non-uniformly at zero online cost. The `min`-fusion rule makes this safe: an over-optimistic prior gets corrected downward by observation.
- **Panorama cost.** Six rotations per step is 240 rotation actions per episode. Test 4 headings vs 6 — if SR holds, that's a 33% cut in both VLM input tokens and simulator steps.
- **Local-model quality gap.** Table III shows a 4.6-point SR spread between Gemini 1.5 Flash and 1.5 Pro. Nobody has published where an open 3B/7B VLM sits on that scale for this task. That number alone is a useful contribution.
- **MP3D headroom.** WMNav's MP3D SPL is 17.2 versus AECNav's 25.9. MP3D is also where `table` lives (21 categories) if that experiment stays in scope.

---

## 7. Phased plan

### Phase 0 — Day 1, all parallel
- [ ] HM3D dataset application (val splits only).
- [ ] MP3D EULA — **longest lead time, 1–2 weeks**.
- [ ] Install nvidia-driver-550, reboot, confirm `nvidia-smi`.
- [ ] Enable Ubuntu Pro ESM.
- [ ] Get a Gemini API key (you need it for the reference reproduction even if you run local afterward).

### Phase 1 — Environment (Days 1–3)
Conda env, habitat-sim import test, WMNav install, vLLM server in a separate env, `python scripts/main.py` demo produces a gif in `logs/`.

**Gate: one episode completes end-to-end and you can watch the gif.**

### Phase 2 — Reference reproduction (Week 1–2)
HM3D v0.2, `gemini-2.0-flash`, single process first, then `parallel.sh` retuned for 1 GPU.

**Gate: 1000 episodes → SR within ±2.5 points of 72.2.** (±2.5 = 2 standard errors at N=1000; see §8.) If you land materially lower, debug before proceeding — check `d_thres`, the step budget, and the model alias.

### Phase 3 — Instrumentation (Week 2)
Before changing anything, log per episode: step count, primitive-action count, path length, per-role VLM call count and latency, token counts, `GoalFlag` transitions, TAP entry step, stop reason, and per-call cost. **This is your measurement apparatus for both contributions — build it once, properly.**

### Phase 4 — Local model baseline (Week 3)
Swap to Qwen2.5-VL-3B, full HM3D v0.2 sweep. Establishes your zero-cost iteration platform and produces the "where does an open 3B sit" number from §6.3.

### Phase 5 — Contribution A: adaptive TAP gating (Weeks 4–6)
Reproduce ablation rows d/e/f to confirm the SPL inversion is real on your setup, then implement k-of-n confirmation, then log-odds belief. Sweep the threshold.

### Phase 6 — Contribution B: heterogeneous roles (Weeks 6–9)
The four-step design in §6.2.

### Phase 7 — Full evaluation + writeup (Weeks 9–12)
HM3D v0.1, v0.2, MP3D. Three seeds. Pareto figures.

---

## 8. Statistical thresholds

| Benchmark | N | SE at reported SR | Minimum credible gain |
|---|---|---|---|
| HM3D v0.1 (58.1) | 2,000 | ±1.10 | **+2.2 pts** |
| HM3D v0.2 (72.2) | 1,000 | ±1.42 | **+2.8 pts** |
| MP3D (45.4) | 2,195 | ±1.06 | **+2.1 pts** |

The 200-episode screening subset has SE ≈ ±3.2 — fine for *ranking* 27 configurations, useless for claiming a win. Screen small, confirm large.

Always compare against **your own reproduction**, not the printed number, and say so.

---

## 9. Risk register

| Risk | Severity | Mitigation |
|---|---|---|
| MP3D EULA delay | Medium | Day-1 application. HM3D v0.1+v0.2 carry the project meanwhile. |
| Gemini API cost overrun | Medium | One reference sweep only, then local 3B for everything. Hard-cap billing. |
| vLLM pin fights 20.04 | Medium | Pin 0.8.x. Fallback: run vLLM in a 22.04 Docker container, WMNav talks to it over HTTP. |
| 4090 can't hold 7B + instances | Low | Expected. Use 3B; 7B only single-instance. |
| Reproduction misses 72.2 | Medium | Check model alias (repo default ≠ paper best), `d_thres`, step budget, dataset variant. Then open a GitHub issue — 3 open issues, maintainers appear responsive. |
| SPL inversion doesn't replicate | Medium | Then that's a finding too. Report it. |
| Heterogeneous roles show no gain | Low | Still publishable as a negative result with a cost-Pareto figure — "the small model suffices for role X" is useful either way. |

---

## 10. Publication path

WMNav went to **IROS 2025 (Oral)**. Comparable work lands at IROS, ICRA, RA-L, and CoRL. Given your timeline:

- **ICRA 2027** closed 15 September 2026. Gone.
- **IROS 2027** — deadline typically ~March 2027. Realistic if Phases 1–7 hold.
- **RA-L** — rolling submission, no deadline, ICRA/IROS presentation option. **Best target.** ApexNav, AECNav, ASCENT and SysNav all went this route.
- **Workshops** — ICRA/IROS/CVPR embodied-AI workshops have later deadlines and much lower bars. A strong intermediate step, and worth doing regardless.

Frame the contribution as systems/empirical, not conceptual novelty — that's what robotics venues reward, and it's what this work honestly is.

---

## 11. Open items for you

1. **Is `table` still a hard requirement?** It's in MP3D's 21 categories, not HM3D's 6. If yes, MP3D moves from optional to critical path and the EULA becomes your top blocker.
2. **Gemini budget ceiling?** Determines whether Phase 2's reference reproduction runs on the full 1000 episodes or a 200-episode subset.
3. **Deliverable — thesis, paper, or both?** Changes how much of Phase 7 you need.
4. **Team size?** Phases 5 and 6 parallelise cleanly across two people after Phase 4.
