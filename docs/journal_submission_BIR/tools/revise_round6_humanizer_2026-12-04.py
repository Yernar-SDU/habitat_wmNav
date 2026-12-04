#!/usr/bin/env python3
"""Round 6 (4 Dec 2026): humanizer 3.1.0 pass over the final manuscript (all 26 patterns; the lexical layer was clean).
Only structural tells are fixed; no fact, number or citation changes.
  §24 heading repeated in the first sentence      (Perception cadence)
  §4/§25 sentence announcing a figure            (Anatomy of the residual)
  §2 closer restating a number given above        (The perception front end; its interval moves into the first mention)
  repeated claim + re-definition of a term        (Anatomy: false-positive stop, defined in the Introduction)
  staged opener repeated by the next sentence     (Introduction: Matterport3D in Gazebo)
  §4 run-up and §19 bold enumerators             (contributions)
  §20 Title Case top-level headings               (subsections already use sentence case, as Elsevier does)
Run once:  python3 tools/revise_round6_humanizer_2026-12-04.py"""
from pathlib import Path

TEX = Path(__file__).resolve().parent.parent / "manuscript" / "manuscript.tex"
s = TEX.read_text()


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"anchor found {n}x: {old[:90]!r}")
    s = s.replace(old, new)


rep("The next factor is the perception cadence. With the camera streaming", "With the camera streaming")
rep(r"Fig.~\ref{fig15} shows how the outcomes change. Relative to Habitat's 47 failures, each C2 repeat adds about 25.",
    r"Relative to Habitat's 47 failures, each C2 repeat adds about 25 (Fig.~\ref{fig15}).")
rep("Neither difference is significant, and the second interval excludes losses larger than 6.0 points.",
    "Neither difference is significant, and the second interval, [$-$6.0, +3.0], excludes losses larger than 6.0 points.")
rep(" With executor, cadence and front end matched, the remaining difference between the simulators is $-$1.4 points [$-$6.0, +3.0].", "")
rep("have no contact at all. Most of these are false-positive stops, in which the agent stops in front of an object that it takes for the target.",
    "have no contact at all, and most of these end in a false-positive stop.")
rep(r"Matterport3D scenes have since been imported into Gazebo. The CMU exploration development environment \cite{cmuexplore} imports Matterport3D scenes into Gazebo and can render the camera images with Habitat.",
    r"Matterport3D scenes have since been imported into Gazebo by the CMU exploration development environment \cite{cmuexplore}, which can also render the camera images with Habitat.")
rep(r"The three contributions of this paper are as follows. \textbf{(i)}", "This paper makes three contributions. (i)")
rep(r"\textbf{(ii)}", "(ii)")
rep(r"\textbf{(iii)}", "(iii)")
for old, new in [("Simulation Environments", "Simulation environments"), ("State-of-the-Art Navigation Models", "State-of-the-art navigation models"),
                 ("Executing Discrete Actions on a Physical Body", "Executing discrete actions on a physical body"),
                 ("Results and Analysis", "Results and analysis")]:
    rep(r"\section{" + old + "}", r"\section{" + new + "}")
TEX.write_text(s)
print("round 6 (humanizer) applied")
