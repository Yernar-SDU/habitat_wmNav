# Artifact release checklist — Habitat→Gazebo ObjectNav transfer benchmark

Goal: a reviewer can (1) reproduce every number in the paper from the released per-episode records, and (2) re-run the
benchmark on their own machine from public data plus our code. Started 19 Sep 2026; tick items as they are done.

## A. What is released (under the repository, MIT unless noted)

| Component | Path (this repo) | Notes |
|---|---|---|
| Scene pipeline | `gazebo_track/hm3d2gz/` (`convert_scene.py`, `recompute_navmesh.py`, `episode_meta.py`), `gazebo_track/scripts/convert_all_scenes.sh` | GLB → Z-up Gazebo model + decimated collision mesh + navmesh + episode metadata. **No HM3D meshes are redistributed** (Matterport licence); users download `hm3d_val_glb_v0.2` themselves. |
| HabitatBot | `gazebo_track/habitatbot_description/models/{habitatbot,habitatbot_c20,habitatbot_r23,habitatbot_dd}` | SDF models; `habitatbot_dd` (diff-drive) is unused in Paper 1 and marked experimental. |
| Sim launch + bridge | `gazebo_track/habitatbot_gz/`, `gazebo_track/habitat_iface_bridge/` | ROS 2 Jazzy packages; `rgb_gain` parameter for the exposure-matched condition. |
| Evaluator + executor | `gazebo_track/objectnav_evaluator/` (`run_episodes.py`, `executor.py`, `host/geodesic_server.py`) | Discrete protocol, executor contract (§4), validity counters, geodesic metrics via habitat-sim PathFinder. |
| ros2shim | `gazebo_track/ros2shim/` | rclpy-compatible shim over rosbridge for Python 3.9 hosts. |
| Docker recipe | `gazebo_track/docker/` (`Dockerfile.ros2-jazzy`, `entrypoint.sh`, `build.sh`, `run.sh`) | Image build is reproducible from public sources; pin the base image digest before release. |
| Runners | `gazebo_track/scripts/` (`run_gz_episodes.sh`, `run_gz_subset_lockstep.sh`, `run_habitat_eval.sh`, `run_planner_container.sh`, `start_vlm_servers.sh`, `planner_janitor.sh`, `week*_driver.sh`, `resume_week2_stack.sh`) | Remove machine-specific paths (`/home/ailab/...` defaults in `run_episodes.py` `host_repo`, `finish_scene_reruns.sh`). |
| Analysis | `gazebo_track/analysis/` (`aggregate.py`, `pair_subset.py`, `repeats.py`, `paper_tables.py`, `render_parity.py`, `make_subset*.py`) and `docs/paper/make_*.py`, `docs/paper/latex/build_tex.py` | One command regenerates every table and figure from the records. |
| Frozen subset | `data/gazebo/subset200.json`, `data/gazebo/subset_col3.json`, `data/objectnav_hm3d_v2_subset200/` (episode ids only) | Episode definitions are derived from the public HM3D ObjectNav v2 dataset; redistributing the filtered `val.json.gz` needs a licence check (it contains only episode metadata, no meshes). |
| Per-episode records | `logs/gz/c2p_subset200_r{1,2,3}`, `c3p_subset200_r1`, `c2c_subset200_r1`, `c2g_subset200_r*`, `c2p_col3_*`, `c2_gt_00861`, `c2p_gt_00861`, `c2p_rep2_gt_00861`, `logs/eb/subset20`, Habitat `record.txt` files | Release the `ep_*.json` records and `pairs.json`; **frames (PNG) are large** (~40 GB) — release a 1-frame-per-episode thumbnail set or none. |
| ApexNav patch set | diff of `gazebo_track/third_party/ApexNav` against upstream `ros2-jazzy` commit 1ec9d15 | ApexNav is **GPL-3.0**: release the patches (handshake watchdog, `threaded=False` servers, `APEXNAV_LOCKDIR`) as a patch series under GPL-3.0, separate from the MIT code. |

## B. Before release

- [ ] Replace absolute paths with repo-relative defaults; add a `configure.sh` that writes the few machine-specific values.
- [ ] Pin: Docker base image digest, habitat-sim 0.3.1, ApexNav commit, GroundingDINO / YOLOv7 / MobileSAM / BLIP-2 weights (hashes + download script `download_weights.sh`).
- [ ] `README` quick start: host setup → data download (Matterport token) → convert → one episode → subset run → tables.
- [ ] Re-run `paper_tables.py` and the figure scripts from a clean clone on the released records; diff against the paper.
- [ ] Licence files: MIT for our code; GPL-3.0 patch series for ApexNav changes; note HM3D and MP3D terms.
- [ ] Strip secrets: `WMNavigation/.env*` (Gemini key) and any token in scripts/logs (`grep -rn "token\|api_key\|AIza" --include=*.sh --include=*.py --include=*.md`).
- [ ] Decide on the frames: thumbnails per episode (first + last frame) or none; keep full frames on request.
- [ ] Zenodo deposit of records + subset definitions (DOI in the paper); code on GitHub with a release tag matching the submission.
- [ ] Reproducibility statement in the paper appendix: hardware (i9-14900K, RTX 4090, 128 GB), wall time per run, seeds (subset seed 0; planner is real-time and not seedable — hence repeats).

## C. Not released
HM3D meshes and converted worlds (`data/gazebo/models`, `data/gazebo/worlds`), model weights (download scripts only), full frame dumps, WMNav artefacts (out of Paper 1).
