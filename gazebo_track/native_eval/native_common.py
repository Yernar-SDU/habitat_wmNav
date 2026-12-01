"""Shared pieces of the native habitat-lab evaluations of VLFM and ASCENT (journal review, 29 Nov 2026).

Nothing here changes a decision of either agent. It adds
  - one read-only habitat-lab measure, `native_record`: per step it reads the agent state from the simulator (pose, collision
    flag) and the executed action, and keeps the step count, the path length (SPL's definition), the geodesic distance at reset
    (DistanceToGoal, i.e. to the goal view points) and whether STOP was called;
  - a per-episode JSON writer hooked into `vlfm.utils.episode_stats_logger.log_episode_stats`, which both trainers (VLFM's
    VLFMTrainer and ASCENT's AscentTrainer, a copy of it) call once per finished episode with that episode's info dict;
  - a wrapper around the trainer entry (`execute_exp`) that appends the measure to the composed config and saves the config.
Works with habitat-lab 0.2.4 (VLFM) and 0.3.1 (ASCENT).

Records: <out>/<scene>/ep_<index:03d>_id<orig episode id>_<category>.json, `index` = the subset200.json key (the episode's
position in the full v0.2 val content file). habitat-lab renumbers episode_id per content file on loading, so the key is carried
in episode.info["subset_index"] (make_uid_dataset.py) and read by the measure.
Action codes in `actions` follow habitat-lab: 0 stop, 1 forward, 2 left, 3 right, 4 look_up, 5 look_down.
"""
import json, math, os, time
from dataclasses import dataclass
from typing import Any

import numpy as np

ACTION_CODE = {"stop": 0, "move_forward": 1, "turn_left": 2, "turn_right": 3, "look_up": 4, "look_down": 5}
STATE = {"out": None, "agent": None, "run": None, "subset": {}, "settings": {}, "versions": {}}


# ---------------------------------------------------------------- the measure
def _yaw(q):
    """heading about +Y of a habitat agent rotation (quaternion w, x, y, z), CCW positive, 0 = facing -Z"""
    w, x, y, z = q
    return math.atan2(2.0 * (w * y + x * z), 1.0 - 2.0 * (y * y + x * x))


from habitat.core.embodied_task import Measure  # noqa: E402
from habitat.core.registry import registry  # noqa: E402
from habitat.config.default_structured_configs import MeasurementConfig  # noqa: E402


@dataclass
class NativeRecordMeasurementConfig(MeasurementConfig):   # module level: the config is pickled to the env workers
    type: str = "NativeRecord"


@registry.register_measure
class NativeRecord(Measure):
    cls_uuid = "native_record"

    def __init__(self, sim, config, *args: Any, **kwargs: Any):
        self._sim = sim; self._config = config
        super().__init__()

    def _get_uuid(self, *args: Any, **kwargs: Any) -> str:
        return self.cls_uuid

    def _pose(self):
        st = self._sim.get_agent_state()
        p = np.array(st.position, dtype=np.float64)
        r = st.rotation
        q = [float(r.w), float(r.x), float(r.y), float(r.z)] if hasattr(r, "w") else [float(v) for v in r]
        return p, q

    def reset_metric(self, episode, task, *args: Any, **kwargs: Any):
        task.measurements.check_measure_dependencies(self.uuid, ["distance_to_goal"])
        self._t0 = time.time(); self._steps = 0; self._path = 0.0; self._coll = 0; self._acts = []
        # habitat-lab's ObjectNav loader renumbers episode_id to the position in the content file; the subset key travels in info
        info = getattr(episode, "info", None) or {}
        self._sidx = int(info.get("subset_index", -1))
        p, q = self._pose(); self._prev = p
        self._geo0 = float(task.measurements.measures["distance_to_goal"].get_metric())
        self._traj = [[round(float(v), 3) for v in p] + [round(_yaw(q), 3)]]
        self._set(task, p, q)

    def update_metric(self, episode, task, *args: Any, action=None, **kwargs: Any):
        self._steps += 1
        p, q = self._pose()
        self._path += float(np.linalg.norm(p - self._prev, ord=2)); self._prev = p
        if getattr(self._sim, "previous_step_collided", False): self._coll += 1
        name = action.get("action") if isinstance(action, dict) else action
        if isinstance(name, (int, np.integer)):
            try: name = task.get_action_name(int(name))
            except Exception: name = int(name)
        self._acts.append(str(ACTION_CODE.get(name, name)))
        self._traj.append([round(float(v), 3) for v in p] + [round(_yaw(q), 3)])
        self._set(task, p, q)

    def _set(self, task, p, q):
        # scalars only, plus two strings (skipped by habitat-baselines' extract_scalars_from_info)
        self._metric = dict(subset_index=self._sidx, steps=self._steps, path_length=self._path, geodesic_start=self._geo0, collisions=self._coll,
                            stop_called=float(bool(getattr(task, "is_stop_called", False))),
                            x=float(p[0]), y=float(p[1]), z=float(p[2]), qw=q[0], qx=q[1], qy=q[2], qz=q[3], yaw=_yaw(q),
                            wall_time=time.time() - self._t0,
                            actions=",".join(self._acts), traj=json.dumps(self._traj, separators=(",", ":")))


def register_measure():
    """kept for the entry scripts: the measure registers on import of this module"""
    return NativeRecordMeasurementConfig


def patch_no_semantics():
    """HM3D v0.2 val semantic annotations are not installed on this machine (only the habitat meshes + navmeshes; neither the
    benchmark nor ApexNav's evaluation needs them, and VLFM/ASCENT drop the semantic sensor). frontier_exploration's
    FrontierExplorationMap (VLFM's `top_down_map` measure; ASCENT's `multi_floor_map` subclasses it) draws the target objects'
    bounding boxes from the semantic scene. They feed only the videos and VLFM's failure-cause labels (was_target_seen /
    was_false_positive), never a decision, and without semantic objects the lookup raises IndexError. With no semantic objects
    the mask is left empty; with semantics the original runs. (habitat's own goal-AABB drawing: draw_goal_aabbs=False override.)
    Call at import time: the measures live in the env worker processes."""
    from frontier_exploration.measurements import FrontierExplorationMap
    if getattr(FrontierExplorationMap, "_native_patched", False):
        return
    orig = FrontierExplorationMap._draw_target_bbox_mask

    def _draw_target_bbox_mask(self, episode):
        if len(self._sim.semantic_annotations().objects) == 0:
            self._static_metrics["target_bboxes_mask"] = np.zeros_like(self._top_down_map)
            return
        return orig(self, episode)

    FrontierExplorationMap._draw_target_bbox_mask = _draw_target_bbox_mask
    FrontierExplorationMap._native_patched = True


# ---------------------------------------------------------------- config hook
def wrap_execute_exp(module, measure_cfg_cls):
    """module.execute_exp(cfg, mode) -> append the measure, save the resolved config, then run the agent's own trainer"""
    from omegaconf import OmegaConf
    from habitat.config import read_write
    orig = module.execute_exp

    def execute_exp(cfg, mode):
        with read_write(cfg):
            cfg.habitat.task.measurements["native_record"] = measure_cfg_cls()
        out = STATE["out"]; os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "config.yaml"), "w") as f: f.write(OmegaConf.to_yaml(cfg))
        h = cfg.habitat
        STATE["settings"] = dict(
            success_distance=float(h.task.measurements.success.success_distance),
            max_episode_steps=int(h.environment.max_episode_steps),
            allow_sliding=bool(h.simulator.habitat_sim_v0.allow_sliding),
            forward_step_size=float(h.simulator.forward_step_size), turn_angle=float(h.simulator.turn_angle),
            agent_radius=float(h.simulator.agents.main_agent.radius), agent_height=float(h.simulator.agents.main_agent.height),
            data_path=str(h.dataset.data_path), video_option=list(cfg.habitat_baselines.eval.video_option))
        with open(os.path.join(out, "settings.json"), "w") as f:
            json.dump(dict(STATE["settings"], versions=STATE["versions"], agent=STATE["agent"], run=STATE["run"]), f, indent=1)
        print(f"[native] {STATE['agent']} {STATE['run']}: {STATE['settings']}", flush=True)
        return orig(cfg, mode)

    module.execute_exp = execute_exp


# ---------------------------------------------------------------- per-episode records
def _scalars(d):
    out = {}
    for k, v in d.items():
        if isinstance(v, (bool, np.bool_)): out[k] = bool(v)
        elif isinstance(v, (int, float, np.integer, np.floating)): out[k] = float(v) if isinstance(v, (float, np.floating)) else int(v)
        elif isinstance(v, np.ndarray) and v.size == 1: out[k] = float(v.item())
        elif isinstance(v, str) and len(v) < 200: out[k] = v
    return out


def write_record(episode_id, scene_id, infos, failure_cause):
    scene = os.path.basename(os.path.dirname(scene_id))
    nr = dict(infos.get("native_record") or {})
    index = int(nr.get("subset_index", -1))
    if index < 0:
        raise RuntimeError(f"episode {scene_id} {episode_id} carries no subset_index (dataset not made by make_uid_dataset.py)")
    meta = STATE["subset"].get((scene, index), {})
    traj = json.loads(nr.pop("traj", "[]")); acts = nr.pop("actions", "")
    rec = dict(
        agent=STATE["agent"], run=STATE["run"], simulator="habitat-lab (native)", versions=STATE["versions"],
        scene=scene, scene_id=scene_id, index=index, habitat_episode_id=str(episode_id), episode_id=meta.get("episode_id"),
        category=meta.get("category"),
        label=meta.get("label"),
        success=bool(infos.get("success", 0) == 1), spl=float(infos.get("spl", 0.0)), soft_spl=float(infos.get("soft_spl", 0.0)),
        distance_to_goal=float(infos.get("distance_to_goal", float("nan"))),
        stop_called=bool(nr.get("stop_called", 0)), steps=int(nr.get("steps", -1)), path_length=nr.get("path_length"),
        geodesic_start=nr.get("geodesic_start"), geodesic_start_subset=meta.get("geodesic_distance"),
        collisions=nr.get("collisions"),
        final_position=[nr.get("x"), nr.get("y"), nr.get("z")], final_rotation_wxyz=[nr.get("qw"), nr.get("qx"), nr.get("qy"), nr.get("qz")],
        final_yaw=nr.get("yaw"), wall_time=nr.get("wall_time"), t_end=time.strftime("%Y-%m-%dT%H:%M:%S"),
        failure_cause=failure_cause, **{f"native_{k}": v for k, v in STATE["settings"].items() if k != "video_option"},
        infos={k: v for k, v in _scalars(infos).items() if not k.startswith("native_record")},
        actions=acts, trajectory=traj)
    d = os.path.join(STATE["out"], scene); os.makedirs(d, exist_ok=True)
    fn = os.path.join(d, f"ep_{index:03d}_id{meta.get('episode_id', 'x')}_{meta.get('category', 'x')}.json")
    with open(fn + ".tmp", "w") as f: json.dump(rec, f, indent=0)
    os.replace(fn + ".tmp", fn)
    print(f"[native] record {scene} ep {index} {meta.get('category')}: success={rec['success']} spl={rec['spl']:.3f} "
          f"dtg={rec['distance_to_goal']:.3f} steps={rec['steps']} stop={rec['stop_called']}", flush=True)


def install(agent, run, out_dir, subset_json, versions):
    """call in the main process before the trainer runs (after `vlfm.utils.episode_stats_logger` is importable)"""
    STATE.update(agent=agent, run=run, out=os.path.abspath(out_dir), versions=versions)
    sub = json.load(open(subset_json))
    STATE["subset"] = {(e["scene_id"], int(e["index"])): e for e in sub["episodes"]}
    import vlfm.utils.episode_stats_logger as esl
    orig = esl.log_episode_stats

    def log_episode_stats(episode_id, scene_id, infos):
        err = None
        try:
            cause = orig(episode_id, scene_id, infos)
        except Exception as e:   # the trainers catch this themselves and use "Unknown"; keep that behaviour
            err = e; cause = "Unknown"
        try:
            write_record(episode_id, scene_id, infos, cause)
        except Exception as e:
            print(f"[native] RECORD FAILED for {scene_id} {episode_id}: {e!r}", flush=True)
        if err is not None:
            raise err
        return cause

    esl.log_episode_stats = log_episode_stats
