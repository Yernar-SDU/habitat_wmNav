#!/usr/bin/env python3
"""Second review round (29 Nov 2026): reviewer moved to minor revision; fixes N1-N9 and the open minor items.
Facts checked in code/records before editing: repeat agreement (C2 80-81, C2-ps 79.5-84.0, C2-ps-sync 84.0-86.5,
H-ROS 86.0, H-ROS-sync 96.5 %); executor v 0.5 m/s, w 1.2 rad/s, 25 Hz, attitude/height gains 4 and 3 1/s, return to the
pre-action pose capped at 1.5 s; geodesic service snaps a stop pose to the navmesh within the agent radius; 1500 s cap.
Run once:  python3 tools/revise_round2_2026-11-29.py"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = {"m": ROOT / "manuscript" / "manuscript.tex", "s": ROOT / "supplementary" / "supplementary.tex", "b": ROOT / "manuscript" / "refs.bib"}
T = {k: p.read_text() for k, p in FILES.items()}


def rep(k, old, new, count=1):
    n = T[k].count(old)
    if n != count:
        raise SystemExit(f"[{k}] anchor found {n}x (expected {count}): {old[:90]!r}")
    T[k] = T[k].replace(old, new)


# ---- abstract (M1): front-end condition, ApexNav scope, sign
rep("m", "the difference was 1.4 points, and the 95\\,\\% interval", "the difference was $-$1.4 points, and the 95\\,\\% interval")
rep("m", r"\textbf{Conclusions:} Habitat results for these agents carry over to a Habitat-like body in a physics simulator once action execution and perception cadence are matched; a wheeled body adds losses that the kinematic benchmark does not show. The benchmark, the executor contract and the protocol are released.",
    r"\textbf{Conclusions:} For ApexNav, Habitat results carry over to a Habitat-like body in a physics simulator once action execution, perception cadence and the perception front end are matched; a wheeled body adds losses that the kinematic benchmark does not show. The benchmark and protocol are released.")
# keep the abstract on its own pages so that Fig. 1 cannot split it (minor 5)
rep("m", "\\end{frontmatter}\n", "\\end{frontmatter}\n\\clearpage\n")

# ---- introduction (N4, M5)
rep("m", r"although a large ImageNav study found simulated and real results strongly correlated (0.93) \cite{silwal2023}.",
    r"although a large study of pre-trained visual representations found simulated performance highly predictive of real performance (correlation 0.93) \cite{silwal2023}.")
rep("m", r"In Isaac Sim, physics-grounded benchmarks evaluate vision-and-language navigation with legged and humanoid bodies \cite{navila,humanoidvln} and intent-driven object search over 176 scenes \cite{intentionnav}.",
    r"In Isaac Sim, physics-grounded benchmarks evaluate vision-and-language navigation with legged and humanoid bodies \cite{navila,humanoidvln}, and IntentionNav evaluates intent-driven object search over 176 Isaac Sim scenes \cite{intentionnav}.")
rep("m", r"and VLFM \cite{vlfm}, ASCENT \cite{ascent} and a wheeled TurtleBot 4 test how far the findings generalise.",
    r"and VLFM \cite{vlfm}, ASCENT \cite{ascent} and a wheeled TurtleBot 4 check whether the matched-protocol result holds for other agents and for a wheeled body.")

# ---- section 2.1 definitions (minor 4)
rep("m", "Agents are ranked by success rate (SR), by success weighted by path length (SPL) \\cite{spl} and by its soft variant \\cite{softspl}.",
    "A view point is a navigable position from which a goal instance is visible. Agents are ranked by success rate (SR), by success weighted by path length (SPL) \\cite{spl}, which multiplies success by the ratio of the shortest-path length to the larger of the path driven and the shortest path, and by its soft variant \\cite{softspl}, which replaces success by the progress made towards the goal.")

# ---- section 4 (M8, writing leftovers)
rep("m", r"(ii) A blocked move is undone: a holonomic velocity command drives the body back to its pre-action position and yaw within 0.8\,s,",
    r"(ii) A blocked move is undone: a holonomic velocity command drives the body back to its pre-action position and yaw, within at most 1.5\,s,")
rep("m", r"(iii) Proportional velocity control holds roll, pitch and height.",
    r"(iii) Proportional velocity control holds roll, pitch and height (gains of 4 and 3\,s$^{-1}$; forward moves at 0.5\,m/s, turns at 1.2\,rad/s, commands at 25\,Hz).")
rep("m", r"whereas Habitat confines a point to a mesh eroded by the radius plus one 0.05\,m cell. The Gazebo body can therefore come up to 5\,cm closer to walls than Habitat's agent,",
    r"whereas Habitat confines a point to a mesh eroded by the radius plus one 0.05\,m cell. Some episodes therefore still wedge (Section~\ref{sec:subset}). Because of the erosion, the Gazebo body can also come up to 5\,cm closer to walls than Habitat's agent,")
rep("m", r"(Section~\ref{sec:pose}). Some episodes therefore still wedge (Section~\ref{sec:subset}). Parts (i)",
    r"(Section~\ref{sec:pose}). Parts (i)")

# ---- section 5 (M6, M8)
rep("m", r"Path length for SPL counts completed forward displacement only, so blocked excursions add nothing.",
    r"Path length for SPL counts completed forward displacement only, so blocked excursions add nothing. A stop pose off the navigation mesh is snapped to the mesh within the agent radius before its geodesic distance is computed.")
rep("m", r"and the p-values are Holm-adjusted over the 15 contrasts of the study (Table~\ref{tab:contrasts}).",
    r"and the p-values are Holm-adjusted over the 15 ApexNav contrasts (Table~\ref{tab:contrasts}). The comparisons for the other agents and the TurtleBot (Fig.~\ref{fig17}) use episode-level bootstrap intervals and are outside this family.")
rep("m", r"Two simulator instances run in lockstep on one machine; Supplementary Section~S4.10 gives the hardware and run times.",
    r"In every Gazebo condition two simulator instances run in lockstep on one machine and share its GPU and the perception servers; an episode is ended after 1500\,s of wall-clock time, which happened in three cylinder episodes. Supplementary Section~S4.10 gives the hardware and run times.")
rep("m", r"Each contrast is tested once,", r"A wedged episode has at least 10 blocked forwards, including episodes that later recover. Each contrast is tested once,")

# ---- section 6 (minor 9, 11, writing leftovers)
rep("m", "The final executor reaches 92.9\\,\\% in each of two repeats, level with Habitat.",
    "The final executor reaches 92.9\\,\\% in each of two repeats, 7.2 points above Habitat (not significant).")
rep("m", "Cadence also changes wedges and blocked forwards (Table~S5), so it interacts with the executor;",
    "Cadence also changes wedges and blocked forwards (Table~\\ref{tab:t3}), so it interacts with the executor;")
rep("m", "and it also reduces stuck verdicts, wedges and blocked forwards (Table~S5).",
    "and it also reduces the planner's stuck verdicts (Table~S5) and the wedges and blocked forwards (Table~\\ref{tab:t3}).")
rep("m", "The planner's own stuck verdict becomes more frequent, the step budget runs out about as often, and the no-frontier outcome disappears (Table~S5).",
    "The planner's own stuck verdict, in which it declares that it cannot proceed, becomes more frequent; the step budget runs out about as often; and the no-frontier outcome, in which exploration ends with no frontier left, disappears (Table~S5).")
rep("m", "and our evaluator releases the planner on the first of them.",
    "and in C2 and its variants our evaluator releases the planner on the first of them; the -sync conditions wait for both.")
rep("m", "With executor, cadence and front end matched, the remaining difference between the simulators is within the run-to-run spread of the conditions.",
    "With executor, cadence and front end matched, the remaining difference between the simulators is $-$1.4 points [$-$6.0, +3.0].")
rep("m", r"Most of Gazebo's run-to-run variation therefore comes from the asynchronous release of perception results rather than from physics.",
    r"In Gazebo, C2-ps repeats agree on 79.5--84.0\,\% and C2-ps-sync repeats on 84.0--86.5\,\%. Synchronous release removes most of Habitat's run-to-run variation but little of Gazebo's, so most of Gazebo's variation comes from the simulation loop itself (motion, contacts and timing), not from the release rule.")
rep("m", r"whereas condition means vary by 0.3--2.0 points (sd) over three repeats.",
    r"whereas condition means vary by 0.3--2.2 points (sd) over three repeats (all conditions with three repeats, including VLFM, ASCENT and the TurtleBot).")
rep("m", "(---: not recorded, no physical body)", "(---: not recorded in these conditions)")

# ---- section 7 (writing leftovers, minor 14, 19)
rep("m", r"and robots that execute continuous trajectories, as ApexNav does with MINCO on hardware, face the same questions in their local planner.",
    r"and robots that execute continuous trajectories, as ApexNav does with MINCO on hardware, make the corresponding choices in their local planner, which was not tested here.")
rep("m", r"which suggests that perception timing changes measured success by amounts comparable to the executor.",
    r"which suggests that perception timing matters in Habitat as well as in Gazebo.")
rep("m", "(3) Run at least three repeats, report mean $\\pm$ sd and per-episode agreement, and never attribute a single episode's outcome to a condition.",
    "(3) Run at least three repeats, report mean $\\pm$ sd and per-episode agreement, and never attribute a single episode's outcome to a condition; several single-run conditions here fall short of this.")
rep("m", r"which are part of the subset.",
    r"which are part of the subset. The global darkening of Gazebo's frames may come from a colour-space or tone-mapping setting of the unlit textures, which was not checked at the source.")

# ---- Fig. 4 caption (M4): say where the synchronous conditions are
rep("m", r"Right: paired difference to C0 with 95\,\% episode-level bootstrap CI; scene-clustered intervals are in Table~\ref{tab:contrasts}.}",
    r"Right: paired difference to C0 with 95\,\% episode-level bootstrap CI. The synchronous-release conditions, on which the residual comparison rests, and the scene-clustered intervals are in Table~\ref{tab:contrasts}.}")

# ---- supplement (N2, N3, S12 reference)
rep("s", r"\section{Contents}", r"\section{Contents}" + "\nAll confidence intervals in this supplement are episode-level bootstrap intervals (2000 resamples); the scene-clustered intervals and the Holm-adjusted tests of the main contrasts are in Table~3 of the main text.\n")
sup_sd = re.findall(r"[^.]*0\.6--2\.2[^.]*\.", T["s"])
for sent in sup_sd:
    T["s"] = T["s"].replace(sent, sent.replace("0.6--2.2", "0.3--2.2"))
print("supplement sd sentences updated:", len(sup_sd))
n12 = T["s"].count("per-repeat agreement and exact McNemar")
T["s"] = T["s"].replace("per-repeat agreement and exact McNemar", "per-repeat agreement and exact McNemar against the first Habitat ROS server run")
print("S12 caption updated:", n12)

# ---- references (minor 23)
T["b"] = re.sub(r"@article\{navila,(.*?)journal=\{arXiv:2412.04453\}, year=\{2024\}\}",
                r"@inproceedings{navila,\1booktitle={Robotics: Science and Systems (RSS)}, year={2025}, note={arXiv:2412.04453}}", T["b"], flags=re.S)
assert "Robotics: Science and Systems (RSS)}, year={2025}" in T["b"], "navila"

for k, p in FILES.items():
    p.write_text(T[k])
print("round 2 applied")
