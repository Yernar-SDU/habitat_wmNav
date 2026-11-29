#!/usr/bin/env python3
"""Revision of 29 Nov 2026: independent review (major revision, M1-M10 + minor items) and humanizer pass.

Edits ../manuscript/manuscript.tex and ../manuscript/refs.bib in place; every anchor must exist exactly once.
Numbers for the scene-clustered contrasts come from habitat_wmNav/docs/paper/tables/numbers_clustered.json.
Run once:  python3 tools/revise_2026-11-29.py   (a second run fails on the first anchor, by design).
"""
import json, re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "manuscript" / "manuscript.tex"
BIB = ROOT / "manuscript" / "refs.bib"
NUM = ROOT.parent / "habitat_wmNav" / "docs" / "paper" / "tables" / "numbers_clustered.json"
s = TEX.read_text()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor found {n}x (expected {count}): {old[:90]!r}")
    s = s.replace(old, new)


def r1(x): return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
def sg(x): v = r1(x); return ("+" if v > 0 else ("$-$" if v < 0 else "")) + f"{abs(v):.1f}"

# ------------------------------------------------------------------ title and abstract (M1, M3, minor 18)
rep(r"\title{Does It Survive Physics? A Habitat-to-Gazebo Transfer Study of Vision--Language Object Navigation}",
    r"\title{Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to Gazebo: Effects of Action Execution, Perception Cadence and Robot Body}")
a0 = s.index(r"\begin{abstract}"); a1 = s.index(r"\end{abstract}")
s = s[:a0] + r"""\begin{abstract}
\textbf{Background:} Object-goal navigation (ObjectNav) agents that pair vision--language models with frontier-based exploration achieve the strongest zero-shot results on the HM3D benchmark. These results come from Habitat, a kinematic simulator in which the agent moves along a navigation mesh without physical contact, and it is unclear how much of this performance remains when a simulated body executes the actions.
\textbf{Methods:} The 36 HM3D validation scenes were converted into Gazebo worlds. Unmodified agents were run in Habitat and in Gazebo on the same 200 frozen episodes and scored by the same success rule. A sequential ablation, with one to three repeats per condition and scene-clustered paired statistics, varied the execution of blocked actions, the perception cadence, the perception front end, rendering, the pose source and the robot body.
\textbf{Results:} A direct port of ApexNav lost 23.0 success points. Most of this loss came from two properties of the evaluation protocol: how a blocked discrete action is executed, and how many frames the agent perceives per action. With both matched to Habitat and the same perception front end in both simulators, the difference was 1.4 points, and the 95\,\% interval excluded losses larger than 6.0 points. Rendering changes did not detectably change success, and VLFM and ASCENT showed no significant difference under the matched protocol. A wheeled TurtleBot 4 lost 11.8 points, and 37.0 points on episodes whose shortest path contains a step it cannot climb.
\textbf{Conclusions:} For these agents, Habitat results carry over to a Habitat-like body in a physics simulator once action execution and perception cadence are stated and matched, while a wheeled body adds losses that the kinematic benchmark does not show. The benchmark, the executor contract and the evaluation protocol are released.
""" + s[a1:]

rep(r"the body (a hovering cylinder or a wheeled TurtleBot~4)", r"the body (a zero-gravity cylinder or a wheeled TurtleBot~4)")

# ------------------------------------------------------------------ introduction (M9, humanizer)
rep("Habitat's numbers rest on a kinematic abstraction.", "Habitat evaluates agents with a kinematic motion model.")
rep("Earlier sim-to-real studies show that this abstraction leaks.",
    "Earlier sim-to-real studies show that this model changes measured performance.")
rep(r"although large ImageNav studies find simulation predictive of real performance \cite{silwal2023}.",
    r"although a large ImageNav study found simulated and real results strongly correlated (0.93) \cite{silwal2023}. "
    r"Truong et al.\ compared Habitat with the physics simulator iGibson for legged robots and found that added physics "
    r"fidelity did not improve real-world transfer \cite{truong2022}.")
rep("Physics has entered the evaluation only partially.", "Few ObjectNav evaluations include physical simulation.")
rep(r"Scanned houses have since reached Gazebo. The CMU", r"Matterport3D scenes have since been imported into Gazebo. The CMU")
rep("Each of these studies evaluates one system in one simulator set-up, and none runs the same agent in both simulators.",
    "Each of these studies evaluates one system in one simulator set-up, and none compares the same agent across "
    "simulators on paired episodes.")
rep(r"Other Gazebo-based VLM navigation systems are demonstrations or are evaluated in Habitat \cite{seek}. "
    r"Physics-grounded benchmarks in Isaac Sim evaluate vision-and-language navigation with legged and humanoid bodies "
    r"\cite{navila,humanoidvln}, not object search.",
    r"SEEK, an object-search planner built on semantic priors distilled from language models, is evaluated quantitatively "
    r"in Habitat, compared with a baseline in a Gazebo office and deployed on a legged robot \cite{seek}. In Isaac Sim, "
    r"physics-grounded benchmarks evaluate vision-and-language navigation with legged and humanoid bodies "
    r"\cite{navila,humanoidvln} and intent-driven object search over 176 scenes \cite{intentionnav}, and iGibson "
    r"benchmarks navigation with physical interaction \cite{igibson}; none of them has a kinematic counterpart. In "
    r"vision-and-language navigation, Krantz and Lee studied the gap between an abstract and a continuous version of the "
    r"same task by transferring agents from one to the other \cite{krantz2022}.")
rep(r"A recent deployment of a Habitat-evaluated ObjectNav policy on two real robots reports an 8.4-point gap to its "
    r"simulated success rate over 66 trials \cite{rpv}. Taken together, no study",
    r"A recent deployment of a Habitat-evaluated ObjectNav policy on a Spot robot reports an 8.4-point gap to its "
    r"simulated success rate over 66 trials \cite{rpv}. Perception scheduling has been studied for compute budgets: "
    r"SKIP skips sensorimotor updates of a modular ObjectNav agent when their effect on the map is small \cite{skip}. "
    r"No study")
rep(r"moves from Habitat into Gazebo Harmonic \cite{gazebo} and ROS 2",
    r"moves from Habitat into Gazebo Harmonic \cite{gazebo,gzharmonic} and ROS 2")
rep("Paired, repeated measurements on 200 episodes from all 36 validation scenes decompose the difference,",
    "Paired, repeated measurements on 200 episodes from all 36 validation scenes attribute the difference step by step,")
rep(r"The second is the \emph{perception cadence}, how often the agent perceives between actions. Once both match Habitat, "
    r"the remaining difference is not significant, and it disappears when the same perception front end runs in both "
    r"simulators. Rendering has no measurable effect, VLFM and ASCENT transfer the same way, and the wheeled body loses "
    r"most severely on episodes with steps it cannot climb.",
    r"The second is the \emph{perception cadence}, the number of frames the agent perceives per action. With both matched "
    r"to Habitat and the same perception front end in both simulators, the remaining difference is small and not "
    r"significant. Rendering changes did not detectably change success, VLFM and ASCENT show no significant difference "
    r"under the matched protocol, and the wheeled body loses 11.8 points, most of them on episodes with steps it cannot "
    r"climb.")
rep(r"\textbf{(ii)} A causal decomposition of the transfer gap into executor semantics, perception cadence, perception "
    r"front end, rendering, collision model, pose source, body and run-to-run variance, with paired statistics over "
    r"repeats. \textbf{(iii)} A protocol for physics-grounded evaluation of VLM navigators: an explicit executor contract, "
    r"a stated perception cadence,",
    r"\textbf{(ii)} A sequential ablation of the transfer gap over executor semantics, perception cadence, perception "
    r"front end, rendering, collision model, pose source and body, with paired, scene-clustered statistics over repeats "
    r"and a measurement of run-to-run variance. \textbf{(iii)} A protocol for physics-grounded evaluation of VLM "
    r"navigators: an explicit executor contract that separates what a robot can implement from simulation scaffolding, "
    r"a stated perception cadence,")

# ------------------------------------------------------------------ sections 2-3
rep(r"These differences are what a deployment inherits, and the experiments of Section~\ref{sec:5} isolate them one at a "
    r"time. Gazebo is also slower: an episode takes more than four times as long as in Habitat.",
    r"A robot that executes discrete actions faces these differences, and Section~\ref{sec:5} varies them one at a time. "
    r"A Gazebo episode takes about 4.5 times as long as a Habitat episode (272\,s against 61\,s).")
rep(r"Numbered interfaces: (1) how often frames reach the agent (one per action in Habitat and in C2-ps, a 4\,Hz stream "
    r"in C2); (2) how a discrete action is executed (a kinematic navmesh step or a physical body, Section~\ref{sec:4}).}",
    r"The numbers mark interfaces, not steps: (1) how many frames reach the agent per action (one in Habitat and in "
    r"C2-ps, a 4\,Hz stream in C2); (2) how a discrete action is executed (a kinematic navmesh step or a physical body, "
    r"Section~\ref{sec:4}). The perception front end (Section~\ref{sec:frontend}) sits between the perception models "
    r"and the target decision.}")
rep(r"A language model, queried once per category beforehand, lists the classes that are easily confused with the target "
    r"and sets a detection threshold.",
    r"A language model, queried once per category beforehand, lists the classes that are easily confused with the target "
    r"and sets a detection threshold. On a real robot, ApexNav replaces the discrete actions by continuous trajectories "
    r"planned with MINCO \cite{apexnav}; the benchmark protocol keeps the discrete actions.")

# ------------------------------------------------------------------ section 4 (M3, minor 8, humanizer)
rep(r"\caption{The executor is a variable. (a)", r"\caption{Effect of the executor rule on blocked moves. (a)")
rep(r"\emph{Contact-abort}, the natural first implementation,", r"\emph{Contact-abort}, the simplest implementation,")
rep("Nothing in the geometry prevents motion: teleporting the robot to the same pose gives no contact and a free drive.",
    "The wedge is an artefact of the executor. A robot teleported to the same pose has no contact and drives freely.")
rep(r"This removes the veto. In an early wall test the zero-gravity body then pitched and rode up the wall "
    r"(76$^{\circ}$ after 18 pushes), which an attitude and height hold prevented.",
    r"This removes the veto. In an early wall test, a previous version of the zero-gravity body pitched and rode up the "
    r"wall (76$^{\circ}$ after 18 pushes). The final contract holds attitude and height as a safeguard; with the final "
    r"body, a repeat of the test showed no ride-up even without the hold (supplementary Section~S4.9).")
rep(r"(ii) A blocked move returns the body to its pre-action position and yaw, so a forward either completes its "
    r"0.25\,m or changes nothing, as in Habitat. (iii) Velocity control holds roll, pitch and height.",
    r"(ii) A blocked move is undone: a holonomic velocity command drives the body back to its pre-action position and "
    r"yaw within 0.8\,s, so a forward either completes its 0.25\,m or changes nothing, as in Habitat. (iii) Proportional "
    r"velocity control holds roll, pitch and height.")
rep(r"whereas Habitat confines a point to a mesh eroded by the radius plus one 0.05\,m cell.",
    r"whereas Habitat confines a point to a mesh eroded by the radius plus one 0.05\,m cell. The Gazebo body can "
    r"therefore come up to 5\,cm closer to walls than Habitat's agent, which favours Gazebo in narrow passages. With the "
    r"navmesh-equivalent radius of 0.23\,m, success on 22 episodes of three scenes fell by 10.6 points "
    r"(Section~\ref{sec:pose}).")
rep(r"We propose (i)--(iv) as the default contract for discrete-action VLM navigators on physical or physically "
    r"simulated platforms and release the implementation.",
    r"Parts (i) and (ii), together with reporting blocked moves and contacts, apply to any robot that executes discrete "
    r"actions. Parts (iii) and (iv) emulate Habitat's upright agent that follows the floor; they are simulation "
    r"scaffolding with no counterpart on a wheeled robot, whose contract is given in Section~\ref{sec:scenes}. The "
    r"implementation is released.")

# ------------------------------------------------------------------ section 5 (M6, M7, M8, minor 3, 11)
rep(r"Two simulators should disagree only where a physical world would disagree with a kinematic abstraction. Everything "
    r"that is a choice of the \emph{agent} is therefore held fixed: scenes, episodes, actions, camera, success rule, "
    r"planner and perception models (Table~S2 in the supplement). Only the \emph{world} changes.",
    r"The scenes, episodes, actions, camera, success rule, planner and perception models are held fixed (Table~S2 in the "
    r"supplement). The simulator, the body, the execution loop and, in some conditions, the perception front end change. "
    r"Table~\ref{tab:conditions} lists every condition.")
c0 = s.index(r"\textbf{C0} is Habitat with ApexNav's own evaluation")
c1 = s.index(r"\subsection{Scenes, robots and episodes}")
COND_PAR = r"""\textbf{C0} is Habitat with ApexNav's own evaluation and wall sliding disabled, as published; \textbf{C1} enables sliding (reference scene only). \textbf{C2}, the main physics condition, is Gazebo with the final executor of Section~\ref{sec:4}, ground-truth pose and a 4\,Hz camera stream. Each variant of C2 changes one factor: the contact-abort executor; an \emph{exposure-matched} bridge that scales every RGB frame by the measured renderer gain; RGB frames rendered by Habitat-Sim at the robot's pose, with Gazebo depth (\textbf{C2-hr}, Habitat render); one observation per executed action (\textbf{C2-ps}, per step); and SLAM Toolbox pose \cite{slamtoolbox} from a 2-D lidar (\textbf{C3}). \textbf{C4-ps} is C2-ps with a wheeled TurtleBot 4 under gravity. \textbf{H-ROS} serves an agent's own ROS process from Habitat-Sim through a \emph{Habitat ROS server} that offers the bridge's interface and release rule, with one observation per action; it isolates the perception front end from the world. The suffix \textbf{-sync} marks conditions in which the planner is released only when both perception results of a frame have arrived. \textbf{R} compares the renderers at 240 identical poses without navigating, and a collision ablation varies mesh resolution, body radius and clearance.

\begin{table}[!t]
\centering
\caption{Conditions for ApexNav on the 200-episode subset. Frames: frames reaching the perception stack per action. Release: when the planner is released after an action (first of the two perception results, or both). Pose: ground truth (GT) or SLAM Toolbox. VLFM and ASCENT run once in H-ROS and three times in C2-ps.}
\label{tab:conditions}
\scriptsize
\begin{tabular}{@{}lllllll@{}}
\toprule
Code & World & Body and executor & Frames & Release & Pose & Repeats \\
\midrule
C0 & Habitat, ApexNav's script & navmesh agent; blocked move does nothing & 1 & both & GT & 1 (+1) \\
C1 & Habitat, sliding on & navmesh agent; blocked move slides & 1 & both & GT & 1 (scene 00861) \\
H-ROS & Habitat ROS server & navmesh agent; blocked move does nothing & 1 & first & GT & 2 \\
H-ROS-sync & Habitat ROS server & navmesh agent; blocked move does nothing & 1 & both & GT & 2 \\
contact-abort & Gazebo & cylinder; abort on contact & $\approx$5 & first & GT & 1 \\
C2 & Gazebo & cylinder; final contract & $\approx$5 & first & GT & 3 \\
C2 + exposure & Gazebo, RGB $\times$1.65 & cylinder; final contract & $\approx$5 & first & GT & 3 \\
C2-hr & Gazebo, Habitat-rendered RGB & cylinder; final contract & $\approx$5 & first & GT & 1 \\
C2-ps & Gazebo & cylinder; final contract & 1 & first & GT & 3 \\
C2-ps-sync & Gazebo & cylinder; final contract & 1 & both & GT & 3 \\
C3 & Gazebo & cylinder; final contract & $\approx$5 & first & SLAM & 1 \\
C4-ps & Gazebo, gravity & TurtleBot 4; wheeled contract & 1 & first & GT & 3 \\
\bottomrule
\end{tabular}
\end{table}

"""
s = s[:c0] + COND_PAR + s[c1:]

rep(r"The 36 HM3D v0.2 validation scenes \cite{hm3d} are converted", r"The 36 HM3D v0.2 validation scenes \cite{hm3d,hm3dsem} are converted")
rep("It runs under gravity, and guards emulate its cliff sensors.",
    "It runs under gravity. A forward that advances less than 5\\,cm is blocked, and the base then drives straight back "
    "and turns to its start yaw, because a differential drive cannot move sideways. Footprint and turn guards emulate "
    "the Create 3's cliff sensors and refuse a move over a drop deeper than 5\\,cm or an open void.")
rep("A stratified subset of 200 episodes, 3--8 per scene and 33--34 per category, is frozen",
    "A stratified subset of 200 episodes, 3--8 per scene and 33--34 per category, drawn with a fixed seed, is frozen")
rep(r"Success follows ApexNav's rule, a stop within 0.2\,m geodesic distance of a goal view point. While the body moves, "
    r"the bridge publishes at 4\,Hz, so in C2 the perception stack processes about five frames per action. C2-ps removes "
    r"this cadence difference.",
    r"Success follows ApexNav's rule, a stop within 0.2\,m geodesic distance of a goal view point (habitat-lab's default "
    r"is 0.1\,m), and the evaluator applies it to every agent. Path length for SPL counts completed forward displacement "
    r"only, so blocked excursions add nothing. The bridge streams camera frames at 4\,Hz, close to the 3.3\,Hz that the "
    r"shared perception node sustains with two simulators running, so in C2 the perception stack processes about five "
    r"frames per action; real cameras stream at 15--30\,Hz. C2-ps removes this cadence difference.")
rep(r"Most conditions therefore run two or three times (Table~\ref{tab:t3} and supplementary Table~S14), and single-run "
    r"conditions are read against the spread of the repeated ones. All comparisons are paired on identical episodes: "
    r"exact McNemar tests \cite{mcnemar} on success, Wilcoxon signed-rank tests on SPL, and 95\,\% bootstrap confidence "
    r"intervals for means and paired differences. They use per-episode success averaged over a condition's repeats.",
    r"Most conditions therefore run two or three times (Table~\ref{tab:conditions}), and single-run conditions are read "
    r"against the spread of the repeated ones. All comparisons are paired on identical episodes. Each contrast is tested "
    r"once, on per-episode success averaged over the repeats of each condition, with a two-sided sign-flip permutation "
    r"test at the scene level. Its 95\,\% confidence interval comes from a scene-level cluster bootstrap, because the 200 "
    r"episodes are nested in 36 scenes, and the p-values are Holm-adjusted over the 15 contrasts of the study "
    r"(Table~\ref{tab:contrasts}). Exact McNemar tests \cite{mcnemar} per repeat and episode-level bootstrap intervals "
    r"are given for comparison (Table~\ref{tab:t3} and supplementary Table~S14). The first C0 run was fixed as the "
    r"reference before the subset runs; the second, made later as a repeatability check, serves as a sensitivity "
    r"analysis. Where a reference has two runs (H-ROS), its per-episode success is averaged over both. Supplementary "
    r"Tables~S1--S15 and Figs.~S1--S14 give every repeat, outcome class, per-category and per-scene result, the renderer "
    r"comparison and the timing.")
rep(r"with its planner unmodified; infrastructure patches do not alter decisions (Table~S3), and its 500-step budget is kept.",
    r"with its planner unmodified; the infrastructure fixes listed in Table~S3 act on message delivery and restarts, not "
    r"on the planner's code, and its 500-step budget is kept.")
rep(r"VLFM and ASCENT each run once through the Habitat ROS server and three times in C2-ps.",
    r"VLFM and ASCENT each run once through the Habitat ROS server and three times in C2-ps; their Habitat reference is "
    r"therefore the Habitat ROS server, not their native habitat-lab evaluation. The benchmark software and analysis "
    r"scripts were written with the help of an AI coding assistant (Claude, Anthropic); the authors tested the software, "
    r"and every reported number is computed by the released scripts from the per-episode records.")

# ------------------------------------------------------------------ section 6 (M1, M2, M4, M5, M6, minors)
rep("On scene 00861, where the benchmark was developed, the executor accounts for the entire gap.",
    "On scene 00861, where the benchmark was developed, replacing contact-abort by the final executor removes the gap.")
rep("ApexNav's planner assumes that a blocked move leaves the agent where it was, and sliding breaks that assumption.",
    "A plausible explanation, not tested here, is that ApexNav's planner assumes a blocked move leaves the agent where it "
    "was, which sliding breaks.")

d = {c["name"]: c for c in json.load(open(NUM))["contrasts"]}
def P(p): return "$<$0.001" if p < 0.001 else f"{p:.3f}"
ROWS = [("naive port: contact-abort vs C0", "Contact-abort $-$ C0 (naive port)"),
        ("executor: C2 vs contact-abort", "C2 $-$ contact-abort (executor)"),
        ("cadence: C2-ps vs C2", "C2-ps $-$ C2 (cadence)"),
        ("residual: C2-ps vs C0", "C2-ps $-$ C0"),
        ("C2-ps-sync vs C0", "C2-ps-sync $-$ C0"),
        ("front end in Habitat: H-ROS vs C0", "H-ROS $-$ C0 (front end, first message)"),
        ("sync release in Habitat: H-ROS-sync vs H-ROS", "H-ROS-sync $-$ H-ROS (release rule, Habitat)"),
        ("H-ROS-sync vs C0", "H-ROS-sync $-$ C0"),
        ("same front end, synchronous release: C2-ps-sync vs H-ROS-sync", "C2-ps-sync $-$ H-ROS-sync (same front end)"),
        ("same front end, first-message release: C2-ps vs H-ROS", "C2-ps $-$ H-ROS (same front end)"),
        ("sync release in Gazebo: C2-ps-sync vs C2-ps", "C2-ps-sync $-$ C2-ps (release rule, Gazebo)"),
        ("exposure match: C2+exp vs C2", "C2 + exposure $-$ C2"),
        ("Habitat renderer: C2-hr vs C2", "C2-hr $-$ C2 (renderer)"),
        ("estimated pose: C3 vs C2", "C3 $-$ C2 (pose)"),
        ("C2 vs C0", "C2 $-$ C0")]
lines = []
for key, lab in ROWS:
    c = d[key]
    lines.append(f"{lab} & {c['k_test']}/{c['k_ref']} & {sg(c['dSR'])} & [{sg(c['ci_scene'][0])}, {sg(c['ci_scene'][1])}] "
                 f"& {P(c['p'])} & {P(c['p_holm'])} \\\\")
sens = d["sensitivity: C2-ps vs mean of both C0 runs"]
CONTRAST_TAB = r"""
\begin{table}[!t]
\centering
\caption{The 15 contrasts of the study on the 200-episode subset. $\Delta$SR: difference in success rate (points) of per-episode success averaged over repeats; 95\,\% CI from a scene-level cluster bootstrap (36 scenes); p from a two-sided scene-level sign-flip permutation test, then Holm-adjusted over the 15 contrasts. Against the mean of both C0 runs instead of the first, C2-ps $-$ C0 is """ + sg(sens["dSR"]) + " [" + sg(sens["ci_scene"][0]) + ", " + sg(sens["ci_scene"][1]) + r"""].}
\label{tab:contrasts}
\scriptsize
\begin{tabular}{@{}lccccc@{}}
\toprule
Contrast & Repeats & $\Delta$SR & 95\,\% CI & p & p (Holm) \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}
"""
rep(r"\subsection{The frozen subset: decomposition of the gap}\label{sec:subset}",
    r"\subsection{The frozen subset: a sequential ablation of the gap}\label{sec:subset}" + CONTRAST_TAB)
rep("a deficit of 12.5 points that is significant in every repeat.",
    "a deficit of 12.5 points that is significant in every repeat and after Holm adjustment (Table~\\ref{tab:contrasts}).")
rep("The remaining 3.8 points to Habitat are not significant. The decomposition is sequential: each step is measured with "
    "the preceding changes in place, so the parts add up by construction but could interact. Neither change touches the "
    "planner or the perception models: two choices that Habitat makes implicitly at the interface between agent and "
    "world account for most of the naive port's loss.",
    "The remaining 3.8 points to Habitat are not significant (2.8 points against the mean of both C0 runs). The steps "
    "are measured in sequence, each with the preceding changes in place, so they add up by construction and their split "
    "depends on the order. Cadence also changes wedges and blocked forwards (Table~S5), so it interacts with the "
    "executor; the missing combination, contact-abort with one observation per action, was not run. Neither change "
    "modifies the planner or the perception models. Both concern the interface between agent and world, which Habitat "
    "fixes implicitly, and together they recover 19.2 of the 23.0 points.")
rep(r"In these episodes the agent stops in front of an object that it takes for the target. Such stops also lie farther "
    r"from the goal in Gazebo than in Habitat (supplementary Section~S4.3), which marks them as misidentifications of "
    r"distant objects.",
    r"Most of these are false-positive stops, in which the agent stops in front of an object that it takes for the "
    r"target. Gazebo's false-positive stops lie farther from the goal than Habitat's (median 5.4\,m against 2.3\,m; "
    r"supplementary Section~S4.3), so they are not near misses.")
rep("A loss this diffuse points to a systematic difference in the agent's loop, which the next two subsections examine.",
    "Because the loss is spread over categories and scenes, the next subsections test factors that act on every episode: "
    "rendering, perception cadence and the perception front end.")
rep(r"\subsection{Rendering is not the cause}", r"\subsection{Effect of rendering}")
rep("Gazebo's frames are darker than Habitat's by a global factor (Fig.~S4, Table~S7).",
    "Gazebo's frames are darker than Habitat's by a global factor of 1.65 (1.32--1.78 per scene; Fig.~S4, Table~S7).")
rep(r"Matching the exposure (+1.2 points) and replacing Gazebo's frames by Habitat-Sim renders at the robot's pose "
    r"(C2-hr, $-$1.5 points) leave success unchanged within noise.",
    r"Neither matching the exposure with that global gain (" + sg(d["exposure match: C2+exp vs C2"]["dSR"]) + r" points ["
    + sg(d["exposure match: C2+exp vs C2"]["ci_scene"][0]) + ", " + sg(d["exposure match: C2+exp vs C2"]["ci_scene"][1])
    + r"]) nor replacing Gazebo's RGB frames by Habitat-Sim renders at the robot's pose (C2-hr, "
    + sg(d["Habitat renderer: C2-hr vs C2"]["dSR"]) + " [" + sg(d["Habitat renderer: C2-hr vs C2"]["ci_scene"][0]) + ", "
    + sg(d["Habitat renderer: C2-hr vs C2"]["ci_scene"][1]) + r"]) changed success detectably.")
rep("The renderer differences are real, but they have no measurable effect on this agent.",
    "Both tests ran at the 4\\,Hz cadence of C2, and their intervals do not exclude effects of up to about 7 points.")
rep("What the rendering tests leave is the loop, and one property of the loop is not physical at all: how often the agent "
    "perceives. With the camera",
    "The next factor is the perception cadence. With the camera")
rep("In one episode of scene 00829",
    "The change from the 4\\,Hz stream to one observation per action alters three things together: the number of frames "
    "fused per action, whether frames are taken in mid-motion, and the load on the shared perception servers. These "
    "experiments do not separate them. In one episode of scene 00829")
rep(r"\subsection{The perception front end}", r"\subsection{The perception front end}\label{sec:frontend}")
f0 = s.index("The remainder to Habitat is not physics either.")
f1 = s.index(r"\subsection{Pose source, collision model and variance}")
hsync = d["H-ROS-sync vs C0"]; same = d["same front end, synchronous release: C2-ps-sync vs H-ROS-sync"]
rel_h = d["sync release in Habitat: H-ROS-sync vs H-ROS"]; rel_g = d["sync release in Gazebo: C2-ps-sync vs C2-ps"]
FRONT = (r"C0 uses ApexNav's Habitat evaluation script, which delivers the detections and the image--text score of a frame "
         r"together. Every Gazebo condition instead uses the ROS perception node of ApexNav's real-robot release, which "
         r"publishes the two results as separate messages, and our evaluator releases the planner on the first of them. "
         r"The cleanest comparison therefore uses synchronous release on both sides. Habitat with the ROS node and "
         r"synchronous release (H-ROS-sync) is " + f"{abs(r1(hsync['dSR'])):.1f}" + r" points below C0 ["
         + sg(hsync["ci_scene"][0]) + ", " + sg(hsync["ci_scene"][1]) + r"], and Gazebo C2-ps-sync is "
         + f"{abs(r1(same['dSR'])):.1f}" + r" points below H-ROS-sync [" + sg(same["ci_scene"][0]) + ", "
         + sg(same["ci_scene"][1]) + r"]. Neither difference is significant, and the second interval excludes losses "
         r"larger than " + f"{-r1(same['ci_scene'][0]):.1f}" + r" points. With release on the first message, the same front "
         r"end costs 8.0 points inside Habitat (H-ROS), and synchronous release recovers "
         + f"{r1(rel_h['dSR']):.1f}" + r" of them. In Gazebo the release rule changes success by only "
         + sg(rel_g["dSR"]) + r" points [" + sg(rel_g["ci_scene"][0]) + ", " + sg(rel_g["ci_scene"][1]) + r"]. The cause "
         r"of this asymmetry was not isolated. In a three-episode diagnostic, 30--47\,\% of the steps in H-ROS were planned "
         r"without one of the two results (supplementary Section~S4.5); this fraction was not measured for the other "
         r"conditions. With executor, cadence and front end matched, the remaining difference between the simulators is "
         r"within the run-to-run spread of the conditions." + "\n\n")
s = s[:f0] + FRONT + s[f1:]
rep(r"\subsection{Pose source, collision model and variance}", r"\subsection{Pose source, collision model and variance}\label{sec:pose}")
rep(r"and doubles contacts and blocked forwards (Table~S8).",
    r"and doubles contacts and blocked forwards (Table~\ref{tab:t3}); the difference to C2 is significant after Holm "
    r"adjustment, and Table~S8 compares C3 with each C2 repeat.")
rep(r"The collision-model ablation (Table~S9) finds no effect of mesh resolution or clearance, whereas the "
    r"navmesh-equivalent radius of 0.23\,m costs 12 points.",
    r"In the collision-model ablation (Table~S9), the full-resolution mesh with 0.20\,m clearance scores as the "
    r"decimated baseline does (77.3 against 78.8\,\%); mesh resolution and clearance were changed together and cannot "
    r"be separated. The navmesh-equivalent radius of 0.23\,m costs a further 10.6 points (77.3 to 66.7\,\%).")
x = json.load(open(NUM))["extra"]
rep(r"Habitat, driven by the same real-time planner, agrees with itself on 94.0\,\%, so about two thirds of Gazebo's "
    r"flip rate comes from the physical loop, including its asynchronous perception release. Condition means are stable "
    r"to one or two points over three repeats. A single episode's outcome is therefore weak evidence about a condition, "
    r"whereas repeated means are reliable.",
    r"C0, driven by the same real-time planner through ApexNav's script, agrees with itself on 94.0\,\%. With the "
    r"asynchronous ROS front end inside Habitat (H-ROS), two runs agree on only " + f"{x['hros_self_agreement']:.1f}"
    + r"\,\%, and with synchronous release on " + f"{x['hsync_self_agreement']:.1f}" + r"\,\%. Most of Gazebo's "
    r"run-to-run variation therefore comes from the asynchronous release of perception results rather than from "
    r"physics. Single-episode outcomes say little about a condition, whereas condition means vary by 0.3--2.0 points "
    r"(sd) over three repeats.")
rep("VLFM gains 3.5 points and ASCENT loses 0.5 between Habitat and C2-ps, and neither difference is significant.",
    "VLFM gains 3.5 points and ASCENT loses 0.5 between Habitat and C2-ps, and neither difference is significant. Their "
    "Habitat reference is the Habitat ROS server (one run each), not their native habitat-lab evaluation, and only the "
    "matched protocol was run, so the executor and cadence effects were tested on ApexNav alone.")
rep("The TurtleBot 4 loses 11.8 points against the cylinder.",
    "The TurtleBot 4 loses 11.8 points against the cylinder. This contrast changes the body, gravity, the physics engine "
    "(DART instead of Bullet-Featherstone), the collision mesh, the camera height and the guards together.")
rep("The body also exposes an agent property that a cylinder hides: when a turn is refused, ApexNav repeats it instead of "
    "turning the other way.",
    "On the TurtleBot, ApexNav repeats a refused turn instead of turning the other way; the cylinder's turns are never "
    "refused.")

# ------------------------------------------------------------------ section 7 and conclusion (M1-M3, humanizer)
g0 = s.index("The physics simulator exposed three properties of grounding and deployment.")
g1 = s.index(r"\subsection{Recommendations for physics-grounded VLM-navigation results}")
s = s[:g0] + (
    r"Three properties of the interface between agent and world affected success: how a blocked action is executed, how "
    r"many frames the agent perceives per action, and how perception results reach the planner. Habitat's own "
    r"evaluation fixes all three implicitly. A robot that executes discrete actions must set them explicitly, and robots "
    r"that execute continuous trajectories, as ApexNav does with MINCO on hardware, face the same questions in their "
    r"local planner. With release on the first message, the ROS front end costs ApexNav 8.0 points inside Habitat; with "
    r"synchronous release the cost is 2.8 points and not significant. A plausible mechanism for the cadence effect is "
    r"that the extra frames, some taken in mid-motion, give the detector more chances to produce a confident false "
    r"detection, which the fusion then accepts as the target. This mechanism was not tested directly. RTNav "
    r"\cite{rtnav} reports that zero-shot agents also lose success when Habitat itself is stepped in real time, which "
    r"suggests that perception timing changes measured success by amounts comparable to the executor. Rendering changed "
    r"detector outputs without a detectable effect on success. The simulated TurtleBot 4 added failure modes that the "
    r"cylinder lacks: steps it cannot climb, tip-overs and refused moves." + "\n\n") + s[g1:]
rep("(2) State the perception cadence in observations per action and match it to the reference benchmark.",
    "(2) State the perception cadence in observations per action, and report results both at the reference benchmark's "
    "cadence and at the deployed one.")
rep("(4) Pair episodes across simulators, with exact paired tests and confidence intervals on the paired difference.",
    "(4) Pair episodes across simulators, account for the clustering of episodes in scenes, and report confidence "
    "intervals on the paired differences.")
rep("(7) Evaluate on many scenes; the single-scene result here had the wrong sign.",
    "(7) Evaluate on many scenes: on the development scene Gazebo was 7.2 points above Habitat, whereas on the "
    "200-episode subset it was 12.5 points below.")
rep(r"We study three zero-shot modular agents and no learned end-to-end policy, because PIRLNav's checkpoints are no "
    r"longer available, and ASCENT runs its language model at 4-bit precision. The headline uses ground-truth pose, and "
    r"C3 quantifies one estimator. The cylinder hovers under velocity control.",
    r"We study three zero-shot modular agents and no learned end-to-end policy, because PIRLNav's checkpoints are no "
    r"longer available. ASCENT runs its language model at 4-bit precision. The headline uses ground-truth pose, and C3 "
    r"quantifies one estimator. The main body is a zero-gravity cylinder whose height and attitude are held by the "
    r"controller, so wheel--floor interaction is tested only on the TurtleBot 4. The ablation was run in one order: "
    r"contact-abort with one observation per action, the navmesh-equivalent radius on the full subset, and the "
    r"rendering and pose tests at one observation per action were not run, so the matched-protocol result holds for the "
    r"0.18\,m body and the rendering result for the 4\,Hz cadence. VLFM and ASCENT were compared with the Habitat ROS "
    r"server, not with their native evaluation. The executor and the validity rules were developed on scenes 00861, "
    r"00800 and 00802, which are part of the subset.")
h0 = s.index(r"Zero-shot VLM object navigators were run unmodified in Habitat and in a physics simulator")
h1 = s.index(r"\section*{CRediT authorship contribution statement}")
s = s[:h0] + (
    r"Zero-shot VLM object navigators were run unmodified in Habitat and in a physics simulator on identical HM3D "
    r"episodes, and the transfer gap was attributed step by step with paired, repeated measurements. For ApexNav a naive "
    r"port loses 23.0 success points. Most of the loss comes from the executor's blocked-move semantics and from the "
    r"perception cadence. With both matched and the same perception front end in both simulators, the remaining "
    r"difference is " + f"{abs(r1(same['dSR'])):.1f}" + r" points, within an interval that excludes losses larger than "
    + f"{-r1(same['ci_scene'][0]):.1f}" + r" points. Rendering changes did not detectably change success, estimated pose "
    r"costs a further 12.5 points, and VLFM and ASCENT show no significant difference under the matched protocol. A "
    r"wheeled TurtleBot 4 loses 11.8 points, most severely on episodes with steps it cannot climb. The pipeline, the "
    r"executor contract and the protocol are released so that physical evaluations of VLM navigators can be compared "
    r"with the kinematic numbers they extend." + "\n\n") + s[h1:]

# ------------------------------------------------------------------ Fig. 4 caption (M4, minor 6)
rep(r"\caption{Decomposition of the Habitat$\rightarrow$Gazebo gap on the 200-episode subset. Dots: success rate (mean "
    r"over repeats; ticks: repeats); arrows: the one change from the parent condition, with its paired effect in points; "
    r"``Habitat, ROS front end'': ApexNav's ROS perception node of the Gazebo conditions, run inside Habitat. Right: "
    r"paired difference to Habitat C0, 95\,\% bootstrap CI.}",
    r"\caption{Sequential ablation of the Habitat$\rightarrow$Gazebo gap on the 200-episode subset. Dots: success rate "
    r"(mean over repeats; ticks: individual repeats; the C0 repeat, 74.5\,\%, is listed in Table~\ref{tab:t3}). The chain "
    r"contact-abort $\rightarrow$ C2 $\rightarrow$ C2-ps changes one factor per step; exposure, renderer and pose are side "
    r"branches from C2, and the Habitat ROS front end (``Habitat, ROS front end'') is a branch from C0. Arrows give each "
    r"paired effect in points. Right: paired difference to C0 with 95\,\% episode-level bootstrap CI; scene-clustered "
    r"intervals are in Table~\ref{tab:contrasts}.}")

# ------------------------------------------------------------------ main results table: codes as row names, tests moved (minor 2)
t0 = s.index(r"\label{tab:t3}"); t0 = s.rindex(r"\caption{", 0, t0); t1 = s.index(r"\end{sidewaystable}", t0)
tab = s[t0:t1]
tab = re.sub(r"\\caption\{.*?\}\n\\label\{tab:t3\}",
             lambda m: r"\caption{Frozen subset (200 episodes, 36 scenes), one row per condition (codes in Table~\ref{tab:conditions}). SR, SPL: mean $\pm$ sd over repeats; contacts and blocked forwards: per episode (---: not recorded, no physical body); wedged ($\geq$10 blocked forwards) and false-positive (FP) stops: episodes per repeat; $\Delta$SR: paired difference to C0 of repeat-averaged per-episode success with an episode-level 95\,\% bootstrap CI. Scene-clustered intervals and tests are in Table~\ref{tab:contrasts}; per-repeat agreement and McNemar tests in Table~S14.}" + "\n" + r"\label{tab:t3}",
             tab, count=1, flags=re.S)
names = {"Habitat C0 repeat &": "C0 repeat &", "Habitat C0 &": "C0 (Habitat) &", "Habitat, ApexNav ROS node &": "H-ROS &",
         "Habitat, ROS node, synchronous &": "H-ROS-sync &", "Gz contact-abort executor &": "Contact-abort (Gazebo) &",
         "Gz C2 (final executor) &": "C2 (final executor) &", "C2, exposure-matched &": "C2 + exposure &",
         "C2-hr, Habitat renderer &": "C2-hr &", "C2-ps, 1 observation/action &": "C2-ps &",
         "C2-ps, synchronous release &": "C2-ps-sync &", "C3, SLAM Toolbox pose &": "C3 (SLAM pose) &"}
out = []; renamed = 0
for ln in tab.split("\n"):
    if ln.count("&") == 10 and ln.rstrip().endswith("\\\\"):
        cells = [c.strip() for c in ln.rstrip()[:-2].split("&")]
        del cells[10]; del cells[8]
        ln = " & ".join(cells) + r" \\"
        for a, b in names.items():
            if ln.startswith(a):
                ln = b + ln[len(a):]; renamed += 1; break
    out.append(ln)
assert renamed == 11, f"renamed {renamed} rows"
tab = "\n".join(out).replace(r"\begin{tabular}{lcccccccccc}", r"\begin{tabular}{lcccccccc}")
assert tab.count(r"\begin{tabular}{lcccccccc}") == 1, "table spec"
s = s[:t0] + tab + s[t1:]
rep(r"\setlength{\tabcolsep}{3.5pt}\sbox\tabbox", r"\setlength{\tabcolsep}{5pt}\sbox\tabbox")

# ------------------------------------------------------------------ declarations: AI statement (Elsevier wording, published examples)
rep(r"During the preparation of this work the authors used Claude (Anthropic) to help write and edit the text, the "
    r"analysis and figure scripts, and to check the consistency between the text, the tables and the experimental "
    r"records. After using this tool, the authors reviewed and edited the content as needed and take full "
    r"responsibility for the content of the published article.",
    r"During the preparation of this work the authors used Claude (Anthropic), through the Claude Code tool, in order to "
    r"draft and edit the manuscript text, to write and debug the simulation-interface, analysis and figure-generation "
    r"code, to check the numbers in the text against the experimental records, to search the literature, and to obtain "
    r"an internal pre-submission review. After using this tool, the authors reviewed and edited the content as needed "
    r"and take full responsibility for the content of the published article.")
TEX.write_text(s)

# ------------------------------------------------------------------ bibliography (reviewer minor 23, M9)
b = BIB.read_text()
b = b.replace("author={Chen, Guanxiong and Savva, Manolis}", "author={Chen, Guanxiong and Yang, Haoyu and Mitchell, Ian M.}")
assert "Mitchell, Ian M." in b, "rosxhabitat authors"
def strip_eprint(m):   # arXiv-only entries carry the ID in 'journal'; drop eprint so the ID is printed once
    e = m.group(0)
    if re.search(r"journal=\{arXiv", e):
        e = re.sub(r",\s*eprint=\{[^}]*\}", "", e); e = re.sub(r",\s*archivePrefix=\{[^}]*\}", "", e)
    return e
b = re.sub(r"@\w+\{[^@]*", strip_eprint, b)
b = re.sub(r"(@article\{groundingdino,.*?)year=\{2023\}, journal=\{arXiv:2303.05499\}",
           r"\1booktitle={European Conference on Computer Vision (ECCV)}, year={2024}", b, flags=re.S)
b = b.replace("@article{groundingdino,", "@inproceedings{groundingdino,")
b = re.sub(r"(@inproceedings\{ramplus,.*?)booktitle=\{ACM MM\}, year=\{2025\}", r"\1booktitle={arXiv:2310.15200}, year={2023}", b, flags=re.S)
b += r"""

% ---- added 29 Nov 2026 after the independent review
@article{krantz2022,
  author={Krantz, Jacob and Lee, Stefan},
  title={Sim-2-Sim Transfer for Vision-and-Language Navigation in Continuous Environments},
  journal={arXiv:2204.09667}, year={2022}}
@article{truong2022,
  author={Truong, Joanne and Rudolph, Max and Yokoyama, Naoki and Chernova, Sonia and Batra, Dhruv and Rai, Akshara},
  title={Rethinking Sim2Real: Lower Fidelity Simulation Leads to Higher Sim2Real Transfer in Navigation},
  journal={arXiv:2207.10821}, year={2022}}
@article{igibson,
  author={Xia, Fei and Shen, William B. and Li, Chengshu and Kasimbeg, Priya and Tchapmi, Micael and Toshev, Alexander and Fei-Fei, Li and Mart{\'\i}n-Mart{\'\i}n, Roberto and Savarese, Silvio},
  title={Interactive {Gibson} Benchmark: A Benchmark for Interactive Navigation in Cluttered Environments},
  journal={IEEE Robotics and Automation Letters}, volume={5}, number={2}, year={2020}}
@article{skip,
  author={Liu, Yaotian and Nakkilla, Sri Sai Rakesh and Zhou, Xiangyu and Cao, Yu and Zhang, Jeff},
  title={Cross-Stage Sensorimotor Perception Scheduling and Sparse Map Encoding for Efficient Edge Embodied Navigation},
  journal={arXiv:2405.14154}, year={2024}}
@article{intentionnav,
  author={Qian, Lin and Li, Shijie and Lin, Sihao and Zhang, Xuan and Liu, Bangya and Li, Yanran and Yin, Hujun},
  title={{IntentionNav}: A Benchmark for Intent-Driven Object Navigation from Implicit Human Instruction},
  journal={arXiv:2605.23187}, year={2026}}
@misc{gzharmonic,
  author={{Open Robotics}},
  title={Gazebo Harmonic},
  howpublished={\url{https://gazebosim.org/docs/harmonic}}, year={2023}, note={accessed 29 Nov 2026}}
"""
BIB.write_text(b)
print("revision applied:", TEX, BIB)
