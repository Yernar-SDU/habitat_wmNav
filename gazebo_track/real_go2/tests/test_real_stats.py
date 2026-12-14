"""docs/paper/make_real_stats.py on synthetic runner records: pairing, the validity rule, McNemar, and the decision rule."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(ROOT, "docs", "paper", "make_real_stats.py")


def rec(index, cond, success, outcome, det, timeouts=0):
    key = f"{index:03d}_idt{index}_tv"
    first = "R1" if index % 2 == 1 else "R2"
    return dict(episode_key=key, index=index, episode_id=f"t{index}", category="tv", condition=cond,
                run_order=1 if cond == first else 2, success=success, outcome=outcome, spl=0.5 if success else 0.0,
                steps=120, path_length=6.0, blocked_forward=1, frames_per_action=1.0 if cond == "R1" else 5.0,
                perc_per_action=det, perc_results_drain={"cos": 0, "cld": 0}, perc_timeouts=timeouts,
                actions=[[1, 0.25, False, 1.0, 0.3, 0.1], [0, 0.0, False, 0.0, 0.0, 0.1]], wall_time=300.0, emergencies=0,
                final_distance_m=0.6 if success else 3.0)


def write(d, recs):
    for r in recs:
        os.makedirs(os.path.join(d, r["condition"]), exist_ok=True)
        json.dump(r, open(os.path.join(d, r["condition"], f"ep_{r['episode_key']}.json"), "w"))


def run(tmp_path, recs):
    d = tmp_path / "runs"; out = tmp_path / "out"
    write(str(d), recs)
    subprocess.run([sys.executable, SCRIPT, str(d), "--out", str(out)], check=True, capture_output=True, text=True)
    return json.load(open(out / "numbers_real.json")), (out / "T_real.md").read_text()


# (R1 success, R1 outcome, R2 success, R2 outcome) for episodes 1-6: R1 4/6, R2 2/6; discordant 3 vs 1; FP stops 1 vs 3
SIX = [(1, "success", 0, "false_positive"), (1, "success", 0, "false_positive"), (1, "success", 1, "success"),
       (0, "false_positive", 0, "false_positive"), (0, "step_budget", 1, "success"), (1, "success", 0, "step_budget")]


def six(det_r2=4.5):
    recs = []
    for i, (s1, o1, s2, o2) in enumerate(SIX, start=1):
        recs += [rec(i, "R1", bool(s1), o1, 1.0), rec(i, "R2", bool(s2), o2, det_r2)]
    return recs


def test_pairs_mcnemar_and_decision(tmp_path):
    recs = six() + [rec(7, "R1", True, "success", 1.0), rec(7, "R2", False, "false_positive", 4.5, timeouts=3),   # invalid pair
                    rec(8, "R1", True, "success", 1.0)]                                                            # unpaired
    num, md = run(tmp_path, recs)
    assert num["n_pairs"] == 6
    assert num["invalid"] == ["007_idt7_tv"] and num["unpaired"] == ["008_idt8_tv"]
    assert abs(num["success"]["R1"] - 400 / 6) < 1e-9 and abs(num["success"]["R2"] - 200 / 6) < 1e-9
    assert abs(num["diff"] - 100 / 3) < 1e-9 and num["discordant"] == [3, 1]
    assert abs(num["mcnemar_p"] - 0.625) < 1e-9                       # exact two-sided: 2 * (1 + 4) / 16
    assert num["classes"]["R1"]["false_positive"] == 1 and num["classes"]["R2"]["false_positive"] == 3
    assert num["decision"].startswith("supported")
    assert "| 001_idt1_tv | tv | R1 |" in md and "| 002_idt2_tv | tv | R2 |" in md   # order from run_order


def test_manipulation_check_fails(tmp_path):
    num, _ = run(tmp_path, six(det_r2=2.0))
    assert num["decision"].startswith("not informative")


def test_contradicted(tmp_path):
    recs = [dict(r, condition="R2" if r["condition"] == "R1" else "R1") for r in six()]   # swap the conditions
    for r in recs:
        r["perc_per_action"] = 4.5 if r["condition"] == "R2" else 1.0
    num, _ = run(tmp_path, recs)
    assert num["decision"].startswith("contradicted")
