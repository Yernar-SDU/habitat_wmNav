#!/usr/bin/env python3
"""Round 4a (30 Nov 2026): fixes from the reviewer's submission-readiness check (manuscript, supplement, bibliography).
Run once:  python3 tools/revise_round4a_2026-11-30.py"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
F = {"m": ROOT / "manuscript" / "manuscript.tex", "s": ROOT / "supplementary" / "supplementary.tex", "b": ROOT / "manuscript" / "refs.bib"}
T = {k: p.read_text() for k, p in F.items()}


def rep(k, old, new):
    n = T[k].count(old)
    if n != 1:
        raise SystemExit(f"[{k}] anchor found {n}x: {old[:90]!r}")
    T[k] = T[k].replace(old, new)


rep("m", "and with the same perception front end in both simulators it shrinks to 1.4 points.",
    "and with the same perception front end in both simulators it shrinks to 1.4 points for a body of Habitat's agent "
    "radius; a body as wide as Habitat's eroded navigation mesh stays 8.0 points below Habitat.")
rep("m", "isolate action execution, perception timing, the perception front end,", "isolate action execution, perception cadence, the perception front end,")
rep("m", "The benchmark, the action-execution contract and the evaluation protocol are released.\n\\end{abstract}",
    "The benchmark and the evaluation protocol are released.\n\\end{abstract}")
rep("m", "most severely on episodes whose shortest path contains steps it cannot climb.\n\\textbf{Conclusions:}",
    "mostly on episodes whose shortest path has steps it cannot climb.\n\\textbf{Conclusions:}")
rep("m", "The interaction is +0.4 points [$-$5.4, +6.3], so the two effects add up and their split does not depend on the order of the ablation.",
    "The interaction is not detectable (+0.4 points [$-$5.4, +6.3]), so the split measured in sequence is close to the "
    "split in the other order. These two runs had a mean perception wait of 0.4\\,s instead of 0.25\\,s, because native "
    "Habitat evaluations shared the perception servers.")
rep("m", "the matched protocol no longer reaches Habitat's success.",
    "the matched protocol no longer reaches Habitat's success. Both C2-ps-r23 runs shared the perception servers with "
    "native Habitat evaluations, which raised the mean perception wait from 0.25 to 0.4\\,s.")
rep("m", "whose effects add up (interaction +0.4 points).", "with no detectable interaction between them (+0.4 points [$-$5.4, +6.3]).")
rep("m", "A body as wide as Habitat's eroded navigation mesh lowers success by a further 4.2 points.",
    "With a body as wide as Habitat's eroded navigation mesh, the matched protocol remains 8.0 points below Habitat.")
rep("m", "so the server reproduces the native evaluation.", "so the server agrees with the native evaluation within this interval.")
rep("m", "43 of its stops lie between 0.1 and 0.2\\,m from a view point.",
    "43 of its stops lie between 0.1 and 0.2\\,m from a view point. VLFM's published 52.5\\,\\% \\cite{vlfm} refers to "
    "the HM3D v1 episodes, not to this subset of the v2 episodes.")
rep("m", "their Habitat reference is therefore the Habitat ROS server, not their native habitat-lab evaluation.",
    "their Habitat reference is therefore the Habitat ROS server. Both were also run twice in their native habitat-lab evaluation.")
rep("m", "A stop pose off the navigation mesh is snapped to the mesh within the agent radius before its geodesic distance is computed.",
    "In Gazebo, a stop pose off the navigation mesh is snapped to the mesh within the agent radius before its geodesic "
    "distance is computed; Habitat's agent never leaves the mesh.")
rep("m", "Two conditions added during review complete the design:", "Two further conditions complete the design:")
rep("m", "The four runs added during review shared the perception servers", "The four contact-abort-ps and C2-ps-r23 runs shared the perception servers")
rep("m", r"Supplementary Tables~S1--S15 and Figs.~S1--S14 give every repeat, outcome class, per-category and per-scene result, the renderer comparison and the timing.",
    r"Supplementary Tables~S1--S16 and Figs.~S1--S14 give the repeats of every condition (Tables~S14 and S16), the "
    r"outcome classes, per-category and per-scene results, the renderer comparison and the timing.")
rep("m", r"$-$14.8 [$-$21.0, $-$8.3] \\", r"$-$14.8 [$-$21.0, $-$8.5] \\")
rep("m", r"$-$8.0 [$-$13.5, $-$2.5] \\", r"$-$8.0 [$-$13.3, $-$2.5] \\")
rep("m", "Three properties of the interface between agent and world affected success: how a blocked action is executed, how many frames the agent perceives per action, and how perception results reach the planner.",
    "Two properties of the interface between agent and world clearly affected success, how a blocked action is executed "
    "and how many frames the agent perceives per action, and a third, how perception results reach the planner, probably did.")
rep("m", "Habitat's own evaluation fixes all three implicitly.", "Habitat's own evaluation fixes all of them implicitly.")

n14 = T["s"].count("every repeat of every subset condition")
T["s"] = T["s"].replace("every repeat of every subset condition", "every repeat of the main Gazebo subset conditions (the other repeats are in Table~S16)")
print("S14 scope sentences:", n14)
S16 = r"""
\section{Repeats of the remaining conditions}
Table~S16 lists the repeats that Table~S14 does not contain: the Habitat ROS server with both release rules, Gazebo C2-ps with synchronous release, the contact-abort executor with one observation per action, the cylinder with the navmesh-equivalent radius of 0.23\,m under C2-ps, and VLFM in its native habitat-lab evaluation. The contact-abort-ps and C2-ps-r23 runs shared the perception servers with the native Habitat evaluations, which raised their mean perception wait from 0.25 to 0.4\,s without timeouts.

\begin{table}[!h]
\centering
\caption{Repeats of the conditions that Table~S14 does not list (200 episodes each). SR under the 0.2\,m success rule; FP: false-positive stops; wedged: episodes with at least 10 blocked forwards (Gazebo only). Native VLFM: VLFM's own habitat-lab evaluation, SR in parentheses under its own 0.1\,m rule.}
\label{tab:s16}
\scriptsize
\begin{tabular}{lccc}
\toprule
condition & SR \% per repeat & FP stops per repeat & wedged per repeat \\
\midrule
H-ROS (first-message release) & 69.0 / 68.0 & 40 / 38 & --- \\
H-ROS-sync (synchronous release) & 74.5 / 73.0 & 29 / 32 & --- \\
C2-ps-sync & 72.5 / 72.0 / 72.5 & 39--42 & 11--14 \\
Contact-abort-ps & 61.0 / 62.5 & 30 / 26 & 50 / 45 \\
C2-ps-r23 (radius 0.23\,m) & 66.5 / 70.5 & 43 / 41 & 23 / 18 \\
VLFM native & 64.5 / 64.5 (43.0 / 43.0) & --- & --- \\
\bottomrule
\end{tabular}
\end{table}
"""
rep("s", "\n\\section{Supplementary videos}", S16 + "\n\\section{Supplementary videos}")

b = T["b"]
b = b.replace("@article{krantz2022,", "@inproceedings{krantz2022,").replace(
    "title={Sim-2-Sim Transfer for Vision-and-Language Navigation in Continuous Environments},\n  journal={arXiv:2204.09667}, year={2022}}",
    "title={Sim-2-Sim Transfer for Vision-and-Language Navigation in Continuous Environments},\n  booktitle={European Conference on Computer Vision (ECCV)}, year={2022}, note={arXiv:2204.09667}}")
b = b.replace("@article{truong2022,", "@inproceedings{truong2022,").replace(
    "title={Rethinking Sim2Real: Lower Fidelity Simulation Leads to Higher Sim2Real Transfer in Navigation},\n  journal={arXiv:2207.10821}, year={2022}}",
    "title={Rethinking Sim2Real: Lower Fidelity Simulation Leads to Higher Sim2Real Transfer in Navigation},\n  booktitle={Conference on Robot Learning (CoRL)}, year={2022}, note={arXiv:2207.10821}}")
b = b.replace("journal={IEEE Robotics and Automation Letters}, volume={5}, number={2}, year={2020}}",
              "journal={IEEE Robotics and Automation Letters}, volume={5}, number={2}, pages={713--720}, year={2020}}")
for chk in ("European Conference on Computer Vision (ECCV)}, year={2022}", "Conference on Robot Learning", "713--720"):
    assert chk in b, chk
b = re.sub(r"(@article\{ascent,[^\n]*?)year=\{2026\}", r"\1year={2026}, note={early access}", b, count=1)
b = re.sub(r"(@misc\{hm3d-objectnav,[^\n]*?)year=\{2023\}\}", r"\1year={2023}, note={accessed 29 Nov 2026}}", b, count=1)
T["b"] = b
for k, p in F.items():
    p.write_text(T[k])
print("round 4a applied")
