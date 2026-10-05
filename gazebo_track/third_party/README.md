# Third-party code (not vendored)

These projects are cloned here by the setup scripts and are **not** committed to this repository. Pin them to the
commits below; our local changes are kept as patches in `patches/`.

| Directory | Upstream | Commit / tag | Licence | Local changes |
|---|---|---|---|---|
| `ApexNav/` | https://github.com/Robotics-STAR-Lab/ApexNav (branch `ros2-jazzy`) | `1ec9d15` | GPL-3.0 | `patches/ApexNav-1ec9d15-ros2-jazzy.patch`: 60 s handshake watchdog in `habitat_evaluation.py`, single-threaded Flask perception servers and per-slot client lock directories in `vlm/server_wrapper.py` (infrastructure only), and an opt-in switch `APEXNAV_THRESHOLD_FROM_LLM=1` in `real_world_test_example/real_world_test_habitat.py` that publishes the per-category LLM detection threshold as `habitat_evaluation.py` does (default unchanged: the node's constant 0.5). |
| `GroundingDINO/` | https://github.com/IDEA-Research/GroundingDINO | `856dde2` | Apache-2.0 | `patches/GroundingDINO-856dde2.patch`: CUDA extension builds against the installed PyTorch |
| `habitat-lab/` | https://github.com/facebookresearch/habitat-lab | `v0.3.1` (`1426167`) | MIT | none |
| `yolov7/` | https://github.com/WongKinYiu/yolov7 | `a207844` | GPL-3.0 | none |
| `vlfm/` | https://github.com/bdaiinstitute/vlfm | `584ed56` | MIT | none (wrapper: `gazebo_track/agents/vlfm`) |
| `ascent/` | https://github.com/Zeying-Gong/ascent (with its submodules) | `8f7bbf9` | MIT | none (wrapper and 4-bit Qwen server: `gazebo_track/agents/ascent`) |
| `pirlnav/` | https://github.com/Ram81/pirlnav | `8235b0e` | MIT | not used: its released checkpoints are no longer downloadable (S3 404, issue #11) |

```bash
cd gazebo_track/third_party
git clone -b ros2-jazzy https://github.com/Robotics-STAR-Lab/ApexNav.git && git -C ApexNav checkout 1ec9d15
git -C ApexNav apply ../patches/ApexNav-1ec9d15-ros2-jazzy.patch
git clone https://github.com/IDEA-Research/GroundingDINO.git && git -C GroundingDINO checkout 856dde2
git -C GroundingDINO apply ../patches/GroundingDINO-856dde2.patch
git clone https://github.com/facebookresearch/habitat-lab.git && git -C habitat-lab checkout v0.3.1
git clone https://github.com/WongKinYiu/yolov7.git && git -C yolov7 checkout a207844
git clone https://github.com/bdaiinstitute/vlfm.git && git -C vlfm checkout 584ed56
git clone https://github.com/Zeying-Gong/ascent.git && git -C ascent checkout 8f7bbf9 && git -C ascent submodule update --init --recursive
```
VLFM and ASCENT setup (virtual environments over conda env `apexnav`, weights): `gazebo_track/agents/README.md`.
Model weights are fetched by `gazebo_track/scripts/download_weights.sh`. ApexNav expects `GroundingDINO/` and `yolov7/` to be
reachable from its own directory (see its README). `patches/ApexNav_local_SETUP_NOTES.md` is the setup log kept inside the
ApexNav clone. The Habitat C0 records produced by `ApexNav/habitat_evaluation.py` are copied to `logs/habitat_records/` so the
analysis runs without the clone.
