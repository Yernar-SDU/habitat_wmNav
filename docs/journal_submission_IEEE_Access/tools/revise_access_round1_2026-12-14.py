#!/usr/bin/env python3
"""IEEE Access round 1 (14 Dec 2026): define abbreviations at first use in the main text, as the IEEE Access submission
guidelines require ("even if they have already been defined in the abstract"). Run once on source/master.tex:
   python3 tools/revise_access_round1_2026-12-14.py && python3 tools/build_access.py"""
from pathlib import Path
P = Path(__file__).resolve().parent.parent / "source" / "master.tex"
s = P.read_text()
R = [(r"the 1000 buildings of HM3D \cite{hm3d}", r"the 1000 buildings of Habitat-Matterport 3D (HM3D) \cite{hm3d}"),
     (r"Vision--language models removed this restriction.", r"Vision--language models (VLMs) removed this restriction."),
     (r"They built a geometric map with SLAM,", r"They built a geometric map with simultaneous localisation and mapping (SLAM),"),
     (r"For PointNav, disabling wall sliding", r"For point-goal navigation (PointNav), disabling wall sliding"),
     (r"what end-to-end ImageNav policies learn", r"what end-to-end image-goal navigation (ImageNav) policies learn"),
     (r"into Gazebo Harmonic \cite{gazebo,gzharmonic} and ROS 2 \cite{ros2}", r"into Gazebo Harmonic \cite{gazebo,gzharmonic} and the Robot Operating System 2 (ROS 2) \cite{ros2}"),
     (r"95\,\% CI from a scene-level cluster bootstrap", r"95\,\% confidence interval (CI) from a scene-level cluster bootstrap")]
for a, b in R:
    n = s.count(a)
    if n != 1:
        raise SystemExit(f"anchor found {n}x: {a[:70]!r}")
    s = s.replace(a, b)
P.write_text(s)
print("abbreviations defined at first use")
