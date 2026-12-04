#!/usr/bin/env python3
"""Round 5 (4 Dec 2026): fixes from the reviewer's final pre-submission check (ASCENT edits + page-by-page layout).
Numbers checked before editing (habitat_wmNav records, episode-level bootstrap 2000 resamples, seed 0):
  ASCENT  C2-ps (3 repeats) - native habitat-lab (2 identical repeats, 0.2 m rule) = -6.0 [-11.3, -0.7]
  VLFM    C2-ps - native = +2.5 [-2.8, +8.5]
  ApexNav C2-ps - C0 = -3.8 [-8.7, +1.3] (Table 4); scene-clustered -3.8 [-8.7, +0.8], C2-ps-r23 - C0 -8.0 (Holm 0.046)
  6.0 = 5.5 (native - Habitat ROS server) + 0.5 (Habitat ROS server - C2-ps)
Run once:  python3 tools/revise_round5_2026-12-04.py"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
F = {"m": ROOT / "manuscript" / "manuscript.tex", "s": ROOT / "supplementary" / "supplementary.tex", "b": ROOT / "manuscript" / "refs.bib"}
T = {k: p.read_text() for k, p in F.items()}


def rep(k, old, new, count=1):
    n = T[k].count(old)
    if n != count:
        raise SystemExit(f"[{k}] anchor found {n}x (expected {count}): {old[:90]!r}")
    T[k] = T[k].replace(old, new)


# ===================================================================== manuscript
# 1-2. abstract: like-for-like radius comparison (both against C0), ASCENT clause with a verb and its decomposition;
#      the unused abbreviation (ObjectNav) goes so the abstract stays at 249 words
rep("m", "Object-goal navigation (ObjectNav) agents that pair", "Object-goal navigation agents that pair")
rep("m", "Once both match Habitat, the remaining difference is not significant, and with the same perception front end in "
         "both simulators it shrinks to 1.4 points for Habitat's agent radius; a body as wide as Habitat's eroded navigation "
         "mesh stays 8.0 points below. Rendering does not measurably change success; VLFM shows no significant loss, ASCENT "
         "about 6 points against its native evaluation.",
    "Once both match Habitat, the remaining difference (3.8 points) is not significant; it shrinks to 1.4 with the same "
    "perception front end in both simulators and grows to 8.0 with a body as wide as Habitat's eroded navigation mesh. "
    "Rendering does not measurably change success. VLFM shows no significant loss; ASCENT loses 6.0 points against its "
    "native evaluation, 5.5 already in Habitat.")

# 3. section 6.8: name the reference, hedge the borderline server effect, interval for the -6.0, VLFM against native
rep("m", "VLFM gains 3.5 points and ASCENT loses 0.5 between Habitat and C2-ps, and neither difference is significant.",
    "VLFM gains 3.5 points and ASCENT loses 0.5 between the Habitat ROS server and C2-ps, and neither difference is significant.")
rep("m", "so the server agrees with the native evaluation within this interval.",
    "so the server agrees with the native evaluation within this interval; VLFM's C2-ps success is 2.5 points above the "
    "native evaluation ([$-$2.8, +8.5]).")
rep("m", r"so for ASCENT the server underestimates the native result, and its Gazebo C2-ps success of 67.5\,\% lies 6.0 points below the native evaluation.",
    r"so for ASCENT the server probably underestimates the native result. Its Gazebo C2-ps success of 67.5\,\% lies 6.0 "
    r"points below the native evaluation ([$-$11.3, $-$0.7], episode-level), and 5.5 of these points are already lost "
    r"inside Habitat, between the native evaluation and the Habitat ROS server.")
rep("m", "on all episodes and split by whether the shortest path is drivable or crosses a step.}",
    "on all episodes and split by whether the shortest path is drivable or crosses a step. Against their native "
    "habitat-lab evaluations, the C2-ps changes are +2.5 points for VLFM and $-$6.0 for ASCENT.}")

# 4. conclusion: the same like-for-like wording as the abstract
rep("m", "With both matched and the same perception front end in both simulators, the remaining difference is 1.4 points, "
         "within an interval that excludes losses larger than 6.0 points. With a body as wide as Habitat's eroded navigation "
         "mesh, the matched protocol remains 8.0 points below Habitat.",
    "With both matched, the difference to Habitat's own evaluation is 3.8 points and not significant; with the same "
    "perception front end in both simulators it is 1.4 points, within an interval that excludes losses larger than 6.0 "
    "points. A body as wide as Habitat's eroded navigation mesh raises the difference to Habitat's own evaluation from "
    "3.8 to 8.0 points.")
rep("m", "and ASCENT lies 6.0 points below its native evaluation.",
    "and ASCENT lies 6.0 points below its native evaluation. Of these 6.0 points, 5.5 are already lost inside Habitat, "
    "between the native evaluation and the Habitat ROS server.")

# 5. Table 2: ragged-right columns, codes never broken, space between caption and top rule (booktabs \abovetopsep)
rep("m", r"\usepackage{lineno,rotating}", r"\usepackage{lineno,rotating,array}\setlength{\abovetopsep}{3pt}")
rep("m", r"\setlength{\tabcolsep}{3pt}\begin{tabular}{@{}p{1.55cm}p{2.75cm}p{4.0cm}p{0.8cm}p{0.85cm}p{0.7cm}p{1.45cm}@{}}",
    r"\setlength{\tabcolsep}{3pt}\begin{tabular}{@{}l>{\raggedright\arraybackslash}p{3.0cm}>{\raggedright\arraybackslash}p{4.4cm}ccc>{\raggedright\arraybackslash}p{1.75cm}@{}}")

# 6. front matter: no empty page 2; Fig. 1 cited where Habitat is introduced and kept off the page that ends the abstract
rep("m", "\\end{frontmatter}\n\\clearpage\n", "\\end{frontmatter}\n")
i0 = T["m"].index("\\label{sec:1}\n") + len("\\label{sec:1}\n")
i1 = T["m"].index("\\end{figure}\n", i0) + len("\\end{figure}\n")
fig1 = T["m"][i0:i1]
assert fig1.startswith("\\begin{figure}[!t]") and "\\label{fig1}" in fig1, fig1[:80]
T["m"] = T["m"][:i0] + T["m"][i1:].lstrip("\n")
rep("m", "and moves the agent kinematically along a navigation mesh.",
    "and moves the agent kinematically along a navigation mesh (Fig.~\\ref{fig1}, top).")
rep("m", "\n\nEarly ObjectNav systems were modular.", "\n\n\\suppressfloats[t]\n" + fig1 + "\nEarly ObjectNav systems were modular.")

# 7-8. references: ASCENT early access printed as "IEEE Robot. Autom. Lett. Early access (2026)"; protect proper nouns
B = [("journal={IEEE Robot. Autom. Lett.}, year={2026}, note={early access}",
      "journal={IEEE Robot. Autom. Lett.}, volume={Early access}, year={2026}"),
     ("title={ObjectNav Revisited:", "title={{ObjectNav} Revisited:"),
     ("title={Habitat-Matterport 3D Dataset ({HM3D}): 1000 Large-scale 3D Environments",
      "title={{Habitat-Matterport 3D} Dataset ({HM3D}): 1000 Large-scale {3D} Environments"),
     ("title={Habitat-Matterport 3D Semantics Dataset}", "title={{Habitat-Matterport 3D} Semantics Dataset}"),
     ("title={Habitat Navigation Challenge 2023: ObjectNav on", "title={{Habitat Navigation Challenge} 2023: {ObjectNav} on"),
     ("Online 3D Scene Graph Prompting for LLM-based", "Online {3D} Scene Graph Prompting for {LLM}-based"),
     ("title={Sim2Real Predictivity:", "title={{Sim2Real} Predictivity:"),
     ("title={Robot Operating System 2:", "title={{Robot Operating System 2}:"),
     ("title={Faster Segment Anything:", "title={Faster {Segment Anything}:"),
     ("title={Sim-2-Sim Transfer", "title={{Sim-2-Sim} Transfer"),
     ("title={Rethinking Sim2Real: Lower Fidelity Simulation Leads to Higher Sim2Real Transfer",
      "title={Rethinking {Sim2Real}: Lower Fidelity Simulation Leads to Higher {Sim2Real} Transfer"),
     ("title={Gazebo Harmonic}", "title={{Gazebo Harmonic}}")]
for old, new in B:
    rep("b", old, new)

# ===================================================================== supplement
rep("s", "S15~composition of the success-rate gap.", "S15~composition of the success-rate gap; S16~repeats of the remaining conditions.")
rep("s", "and the additional results that the paper cites.",
    "and the additional results that the paper cites; Section S5 lists the remaining repeats and Section S6 the videos.")

# S4.8: name the Habitat reference and add the native evaluations
rep("s", r"VLFM reaches 63.5\,\% in Habitat and 67.0 $\pm$ 0.9\,\% in C2-ps.",
    r"VLFM reaches 63.5\,\% through the Habitat ROS server and 67.0 $\pm$ 0.9\,\% in C2-ps.")
rep("s", r"ASCENT reaches 68.0\,\% in Habitat and 67.5 $\pm$ 2.2\,\% in C2-ps.",
    r"ASCENT reaches 68.0\,\% through the Habitat ROS server and 67.5 $\pm$ 2.2\,\% in C2-ps.")
rep("s", r"with McNemar p $\geq$ 0.48.",
    r"with McNemar p $\geq$ 0.48. In their native habitat-lab evaluations (two identical repeats each, success under "
    r"the 0.2\,m rule) VLFM reaches 64.5\,\% and ASCENT 73.5\,\%; against these, C2-ps differs by +2.5 points "
    r"[$-$2.8, 8.5] for VLFM and by $-$6.0 points [$-$11.3, $-$0.7] for ASCENT.")

# Table S11: reference named in every row, native rows added, full width
for a in ("ApexNav", "VLFM", "ASCENT"):
    rep("s", f"{a}: Habitat $\\rightarrow$ Gazebo &", f"{a}: Habitat ROS server $\\rightarrow$ C2-ps &")
rep("s", r"ASCENT: Habitat ROS server $\rightarrow$ C2-ps & 68.0 & 67.5 $\pm$ 2.2 & $-$0.5 [$-$6.8, +5.8] & 64 $\rightarrow$ 62--68 & 37--40 \\",
    r"ASCENT: Habitat ROS server $\rightarrow$ C2-ps & 68.0 & 67.5 $\pm$ 2.2 & $-$0.5 [$-$6.8, +5.8] & 64 $\rightarrow$ 62--68 & 37--40 \\" + "\n"
    r"ApexNav: native habitat-lab (C0) $\rightarrow$ C2-ps & 76.5 & 72.7 $\pm$ 2.0 & $-$3.8 [$-$8.7, +1.3] & 24 $\rightarrow$ 37--39 & 10--14 \\" + "\n"
    r"VLFM: native habitat-lab $\rightarrow$ C2-ps & 64.5 & 67.0 $\pm$ 0.9 & +2.5 [$-$2.8, +8.5] & --- $\rightarrow$ 27--29 & 9--10 \\" + "\n"
    r"ASCENT: native habitat-lab $\rightarrow$ C2-ps & 73.5 & 67.5 $\pm$ 2.2 & $-$6.0 [$-$11.3, $-$0.7] & --- $\rightarrow$ 62--68 & 37--40 \\")
rep("s", r"Top: each agent's own process in Habitat (through the Habitat ROS server) and in Gazebo C2-ps (cylinder, one observation per action).",
    r"Top: each agent's own process in Habitat, through the Habitat ROS server or in the agent's native habitat-lab "
    r"evaluation (VLFM and ASCENT: two identical repeats, success under the 0.2\,m rule; FP stops not recorded), and in "
    r"Gazebo C2-ps (cylinder, one observation per action).")

# Table S12: native evaluation in parentheses for every agent
rep("s", r"VLFM & 63.5 & 30.5 & 3 &", r"VLFM & 63.5 (64.5) & 30.5 & 3 &")
rep("s", r"ASCENT & 68.0 & 31.9 & 3 &", r"ASCENT & 68.0 (73.5) & 31.9 & 3 &")
rep("s", r"Habitat through the Habitat ROS server (ApexNav: native habitat-lab C0 in parentheses) against Gazebo C2-ps,",
    r"Habitat through the Habitat ROS server (in parentheses: the native habitat-lab evaluation, C0 for ApexNav, under "
    r"the 0.2\,m rule) against Gazebo C2-ps; $\Delta$SR, agreement and McNemar $p$ are against the Habitat ROS server;")

# S4.10: run counts of every condition
rep("s", "C2, the exposure-matched condition, C2-ps, C2-ps-sync, C4-ps and the Gazebo conditions of VLFM and ASCENT run "
         "three times, C0 and ApexNav's two Habitat ROS server conditions twice, and the other subset conditions once.",
    "C2, the exposure-matched condition, C2-ps, C2-ps-sync, C4-ps and the Gazebo conditions of VLFM and ASCENT run three "
    "times; C0, ApexNav's two Habitat ROS server conditions, contact-abort-ps, C2-ps-r23 and the native habitat-lab "
    "evaluations of VLFM and ASCENT twice; and contact-abort, C2-hr, C3 and the Habitat ROS server runs of VLFM and "
    "ASCENT once.")

# Table S16: caption names both native agents; section starts after the deferred tables so that its table follows it
rep("s", r"Native VLFM: VLFM's own habitat-lab evaluation, SR in parentheses under its own 0.1\,m rule.",
    r"VLFM and ASCENT native: the agent's own habitat-lab evaluation, SR in parentheses under its own 0.1\,m rule.")
rep("s", "\n\\section{Repeats of the remaining conditions}", "\n\\clearpage\n\\section{Repeats of the remaining conditions}")

# Tables S6, S8, S11, S15: single-column tables shrunk to 4-5 pt -> full width
for lab in ("tab:t4", "tab:t7", "tab:t13", "tab:t12"):
    s = T["s"]; j = s.index("\\label{" + lab + "}")
    a = s.rindex("\\begin{table}[!t]", 0, j); b = s.index("\\end{table}", j)
    assert s.rfind("\\begin{table", a + 1, j) == -1 and s.find("\\begin{table", j, b) == -1, lab
    body = s[a:b + len("\\end{table}")]
    assert body.count("max width=\\columnwidth") == 1, lab
    body = (body.replace("\\begin{table}[!t]", "\\begin{table*}[!t]", 1).replace("max width=\\columnwidth", "max width=\\textwidth")
            [:-len("\\end{table}")] + "\\end{table*}")
    T["s"] = s[:a] + body + s[b + len("\\end{table}"):]

for k, p in F.items():
    p.write_text(T[k])
print("round 5 applied")
