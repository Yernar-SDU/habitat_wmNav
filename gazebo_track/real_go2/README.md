# Real-robot check on a Unitree Go2: how to run it

The pre-registered protocol is `docs/real_go2/PROTOCOL.md`; read it first. This file is the operators' how-to: laptop setup,
the bring-up checks, and the commands of a session. Paths are relative to the repository root.

## Files

| File | Role |
|---|---|
| `go2_driver.py` | `/cmd_vel` → Unitree sport-mode `Move` (caps 0.35 m/s, 0.25 m/s, 0.8 rad/s), arm gate `/operator/arm`, 0.2 s watchdog, `/go2/odom`; `backend:=fake` integrates the pose in a 6 m room for dry runs |
| `proximity.py` | L1 lidar → `/go2/obstacle_ahead` (front corridor, 0.30 m), `/go2/emergency` (ring around the body), `/go2/front_clearance` |
| `depth_to_m.py` | RealSense aligned depth (16-bit mm) → 32-bit metres for the bridge |
| `fake_camera.py` | replays saved 640×480 frames with a constant depth (dry runs) |
| `launch/real.launch.py` | robot-side stack: RealSense, depth converter, proximity, driver (or the fake robot and camera) |
| `docker/` | the `apexnav-real` image (ApexNav planner image + RealSense driver + Unitree messages) |
| `episodes_example.json` | template of the episode list; the real list is `episodes.json` |
| `scripts/pack_for_laptop.sh` | packs the image, ApexNav's conda env, the third-party code and dry-run frames for the laptop |
| `scripts/vlm_tunnel.sh`, `scripts/check_link.sh` | SSH tunnel to the perception servers; time per request through it |
| `scripts/camera_params.py` | writes `camera.env` (intrinsics, field of view, camera height) from `camera_info` |
| `scripts/run_robot_real.sh`, `run_planner_real.sh`, `run_perception_real.sh`, `run_runner_real.sh` | the four processes of a session |
| `scripts/dry_run.sh` | the whole chain with a fake robot and camera |
| `tests/` | `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest gazebo_track/real_go2/tests -q` |

The episode runner is `gazebo_track/objectnav_evaluator/objectnav_evaluator/run_real_episodes.py` (metrics in
`real_metrics.py`); the analysis is `docs/paper/make_real_stats.py`.

**Never run `~/quadruped_sdu/deploy/ros2_nav_node.py` at the same time**: it publishes a zero velocity on `/cmd_vel` at 10 Hz.

## 0. Once: prepare the laptop

1. On the GPU workstation: `~/miniconda3/bin/pip install conda-pack` (once), then
   `bash gazebo_track/real_go2/scripts/pack_for_laptop.sh <folder on a USB drive>`. It writes four archives (several GB).
2. On the laptop (Ubuntu 22.04 with Docker and Miniconda, this repository cloned): unpack them as the header of
   `pack_for_laptop.sh` says.
3. SSH key login from the laptop to the workstation, so the tunnel does not ask for a password.
4. Ethernet to the Go2: give the laptop's port a static address in the robot's network, for example `192.168.123.222/24`
   without a gateway; the Go2 answers on `192.168.123.161`. The port's name (`ip -br link`, for example `enp3s0`) is `IFACE`
   below.
5. Dry run on the laptop, with the tunnel up (section 1) but without the robot:
   `bash gazebo_track/real_go2/scripts/dry_run.sh start logs/gz/c2s_subset200_r1/00800-TEEsavR23oF/frames_003_id4_bed`, then
   `bash gazebo_track/real_go2/scripts/dry_run.sh run logs/real_dry/laptop 40`, then
   `python3 docs/paper/make_real_stats.py logs/real_dry/laptop --out /tmp/dry` and `dry_run.sh stop`.
   **Pass:** four runs end normally, and *Detections per action* is about 1 in R1 and **at least 3 in R2**. This is the network
   check of the protocol (section 9). Below 3, connect the laptop to the workstation's campus network and repeat.

## 1. A session

On the workstation, start the perception servers (they bind to localhost only; never open their ports):

```bash
R=~/Desktop/habitat_wmNAV/habitat_wmNav
systemd-run --user --unit=gz-vlm --collect --working-directory=$R bash -c \
  "bash $R/gazebo_track/scripts/start_vlm_servers.sh start; sleep 20; while pgrep -f '^python -m vlm\.' >/dev/null; do sleep 30; done"
bash $R/gazebo_track/scripts/start_vlm_servers.sh status      # four ports up
```

On the laptop, from the repository root, with the Go2 standing (remote in hand):

```bash
S=gazebo_track/real_go2/scripts; IFACE=enp3s0
bash $S/vlm_tunnel.sh user@workstation                       # terminal A, keep it open
bash $S/check_link.sh gazebo_track/third_party/ApexNav       # ApexNav's env active: time per request through the tunnel
bash $S/run_robot_real.sh $IFACE                             # RealSense, proximity, driver (container go2_real)
docker exec go2_real /entrypoint_real.sh python3 /ws/src/gazebo_track/real_go2/scripts/camera_params.py <camera height, m> > camera.env
echo "export CAM_DX=<camera offset ahead of the body centre, m>" >> camera.env
source camera.env && bash $S/run_planner_real.sh $IFACE      # planner + rosbridge (container planner_real)
source camera.env && bash $S/run_perception_real.sh logs/real/perception_$(date +%F).log     # terminal B, foreground
source camera.env && bash $S/run_runner_real.sh gazebo_track/real_go2/episodes.json logs/real/go2   # terminal C
```

The runner asks for each run: place the robot on the mark and press Enter; type `a` + Enter to abort (safety stop); at the end,
the distance to the nearest target instance (tape, m; blank if none in sight), whether it is visible in the last frame (the
prompt shows the frame's path) and notes. It names runs "run 1/2" and "run 2/2" only (blind operator). Completed runs are
skipped, so the runner can be stopped between runs (Ctrl-C, battery change) and started again. A run with three or more
perception timeouts is moved to `invalid/` and repeated once by the runner itself.

If the runner stops with "planner never produced an action", check the tunnel and the perception node (terminal B), restart the
node, then start the runner again. At the end: `docker rm -f go2_real planner_real`, Ctrl-C in terminals A and B, and
`systemctl --user stop gz-vlm` on the workstation.

## 2. Bring-up checks (day 1, before any episode)

Stop at the first check that fails. Write the results into the session notes; several of them go into the paper.

1. **Link:** `ping -c 3 192.168.123.161` answers.
2. **Robot topics:** in `docker exec -it go2_real /entrypoint_real.sh bash`, `ros2 topic hz /utlidar/robot_odom` and
   `ros2 topic hz /utlidar/cloud` show steady rates (if the cloud is missing, switch the L1 stream on in the Unitree app), and
   `/go2/odom`, `/go2/obstacle_ahead` and `/go2/front_clearance` publish.
3. **Camera:** `/go2/camera/color/image_raw` and `/go2/camera/depth_image` at about 30 Hz; `camera.env` shows 640×480
   intrinsics and a field of view of about 55°.
4. **Proximity:** a box held 0.2 m in front of the robot sets `/go2/obstacle_ahead`; standing in open space never sets
   `/go2/emergency`, a hand right next to a rear leg does. Adjust `self_x`, `self_y` and `margin` of `proximity.py` if needed.
5. **First motion**, in an open room, remote in hand, in the container shell:

   ```bash
   ros2 topic pub --once --qos-durability transient_local --qos-reliability reliable /operator/arm std_msgs/msg/Bool "{data: true}"
   ros2 topic pub -r 25 -t 25 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.15}}"      # 1 s forward
   ros2 topic pub -r 25 -t 25 /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 0.5}}"      # 1 s turn
   ros2 topic pub --once --qos-durability transient_local --qos-reliability reliable /operator/arm std_msgs/msg/Bool "{data: false}"
   ```

   Pass: the robot walks about 0.15 m and turns about 30°, and stops on its own within a fraction of a second after the last
   message (driver watchdog).
6. **Remote stop:** while a `/cmd_vel` stream is running, the remote's emergency stop must take over at once.
7. **Cable unplugged:** while a slow `/cmd_vel` stream is running, unplug the Ethernet cable. Pass: the robot stops by itself.
   If it keeps walking, stop it with the remote and do not run episodes until this is solved.
8. **Odometry:** walk the robot by remote around a taped 5 m square and note the closure error of `/go2/odom`.
9. **Network:** `check_link.sh` through the tunnel and the laptop dry run (section 0, step 5) pass.
10. **Pilot:** four episodes per condition from extra start marks (a separate list, out dir `logs/real/pilot`; not analysed).
    Check in the pilot records that forward moves achieve 0.25 m within 3 cm and turns 30° within 3° (the `actions` field
    holds the achieved motion, in m and rad), that open-space walking never stalls or triggers `/go2/emergency`, and that the
    robot never touches anything. Tune the executor settings or the proximity margins if needed, write the final values and
    any other change into section 12 of the protocol, set its status to FROZEN with the date, and commit the protocol, the
    episode list and the code **before the first data run**.

## 3. Rules during the data runs

- Do not change code, settings or the episode list once the protocol is frozen; a necessary change is a deviation and goes
  into section 12 of the protocol with its date.
- Run the analysis (`python3 docs/paper/make_real_stats.py logs/real/go2`) only after the last pair; the number of episodes is
  fixed in advance.
- Only the per-episode records are committed (`logs/real/**/ep_*.json`); frames can show people and stay on the lab machines.
