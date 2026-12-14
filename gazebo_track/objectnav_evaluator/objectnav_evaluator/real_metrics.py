"""Episode metrics for the real-robot check (no ROS imports, unit-tested in real_go2/tests).

Success follows the real-world ObjectNav rule of Gervet et al. (2023): the agent called STOP within `radius` metres of an
instance of the target category and the instance is visible in the last frame. The simulator's 0.2 m view-point rule cannot be
measured on a real floor. A run stopped by the safety operator (remote) or aborted is a failure.
"""


def real_success(stopped, aborted, final_distance_m, target_visible, radius=1.0):
    return bool(stopped and not aborted and final_distance_m is not None and final_distance_m <= radius and target_visible)


def real_spl(success, shortest_path_m, path_length_m):
    """SPL with the shortest path measured on the floor (tape or measuring wheel) and the path length from odometry."""
    L = max(float(path_length_m), 1e-6); l = float(shortest_path_m)
    return float(success) * l / max(L, l)


def real_soft_spl(final_distance_m, shortest_path_m, path_length_m):
    L = max(float(path_length_m), 1e-6); l = max(float(shortest_path_m), 1e-6)
    d = l if final_distance_m is None else float(final_distance_m)
    return max(0.0, 1.0 - d / l) * l / max(L, l)


def outcome(success, stopped, aborted, steps, max_steps):
    """Outcome class, as in the simulator tables: success, false-positive stop, step budget, intervention, other."""
    if success:
        return "success"
    if aborted:
        return "intervention"
    if stopped:
        return "false_positive"
    if steps >= max_steps:
        return "step_budget"
    return "other"


MODE = {"R1": "per_step", "R2": "continuous"}   # R1: one observation per action (= C2-ps); R2: 4 Hz stream (= C2)


def order_for(position):
    """Counterbalanced order of the two conditions for the episode at 1-based list position `position`."""
    return ("R1", "R2") if position % 2 == 1 else ("R2", "R1")
