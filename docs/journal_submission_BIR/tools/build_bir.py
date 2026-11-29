#!/usr/bin/env python3
"""Derive the Biomimetic Intelligence and Robotics (Elsevier/KeAi) submission from the
11 Nov 2026 RA-L package in ../source_2026-11-11.

Writes ../manuscript/manuscript.tex, ../manuscript/refs.bib and
../supplementary/supplementary.tex. Every replacement asserts that its anchor
exists, so a changed source fails loudly instead of silently.

Changes against the RA-L version:
  * elsarticle front matter (authors, SDU affiliation, structured abstract, keywords),
    single-column review layout with line numbers, numbered references (elsarticle-num);
  * novelty claims corrected after the prior-art check of 26 Nov 2026 (CMU exploration
    environment, SONAR, SSR-ZSON, NaVILA, HumanoidVLN, RPV; ROS-X-Habitat's Gazebo demo;
    RTNav discussed as related evidence);
  * hard-coded IEEE section numbers ("Sec. V-A") replaced by \\ref; "App. A/C" pointed at the
    numbered sections of the supplement (S2, S4.x);
  * supplementary videos cited; journal declarations added before the references.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
if (ROOT / "manuscript" / "manuscript.tex").exists() and "--force" not in sys.argv:
    raise SystemExit("manuscript/manuscript.tex and supplementary/supplementary.tex are the masters since the review and "
                     "humanizer pass of 26 Nov 2026; edit them directly. Rerun with --force only to regenerate from the RA-L source.")
SRC = ROOT / "source_2026-11-11"
EMAIL = r"EMAIL-TO-BE-ADDED"


def rep(text, old, new, count=1):
    n = text.count(old)
    if n == 0:
        raise SystemExit(f"anchor not found: {old[:80]!r}")
    if count != 0 and n != count:
        raise SystemExit(f"anchor found {n}x, expected {count}: {old[:80]!r}")
    return text.replace(old, new)


# ---------------------------------------------------------------- main manuscript
main = (SRC / "main.tex").read_text()
body_start = main.index(r"\section{Introduction}")
body = main[body_start:]

PREAMBLE = r"""\documentclass[preprint,12pt]{elsarticle}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}
\usepackage{graphicx,booktabs,amsmath,amssymb,url,xcolor,textcomp,adjustbox}\newsavebox{\tabbox}
\usepackage{lineno,rotating}
\usepackage[hidelinks]{hyperref}
\hyphenation{Gaze-bo Habi-tat}
\journal{Biomimetic Intelligence and Robotics}

\begin{document}
\begin{frontmatter}

\title{Does It Survive Physics? A Habitat-to-Gazebo Transfer Study of Vision--Language Object Navigation}

\author[sdu]{Yernar Akhmetbek}
\author[sdu]{Darkhan Zholtayev\corref{cor1}}
\ead{%EMAIL%}
\author[sdu]{Ayaulym Parmash}
\cortext[cor1]{Corresponding author.}
\address[sdu]{Department of Computer Science, SDU University, Abylai Khan St.\ 1/1, Karasai District, Kaskelen 040900, Almaty Region, Kazakhstan}

\begin{abstract}
\textbf{Background:} Object-goal navigation (ObjectNav) agents that pair vision--language models with frontier-based exploration achieve the strongest zero-shot results on the HM3D benchmark. These results come from Habitat, a kinematic simulator in which the agent moves along a navigation mesh without physical contact, and it is unclear how much of this performance survives on a physical body.
\textbf{Methods:} A Habitat-to-Gazebo transfer benchmark converts HM3D scenes into Gazebo worlds, reproduces Habitat's robot, episodes and metrics, and runs unmodified agents in both simulators through one ROS 2 interface. Paired, repeated experiments on a frozen episode subset isolate action execution, perception timing, the perception front end, rendering, the pose source and the robot body.
\textbf{Results:} A direct port of ApexNav loses 23.0 success points. Most of this loss comes from two properties of the evaluation protocol: how a physical body executes a blocked discrete action, and how often the agent perceives between actions. Once both match Habitat, the remaining difference is not significant, and it vanishes when the same perception front end runs in both simulators. Rendering has no measurable effect, and VLFM and ASCENT also transfer without measurable loss. A wheeled TurtleBot 4 loses 11.8 points, most severely on episodes whose shortest path contains steps it cannot climb.
\textbf{Conclusions:} Physics-grounded evaluations of vision--language navigators should state how blocked actions are executed and how often the agent perceives, and should report repeated, paired measurements. The benchmark, the action-execution contract and the evaluation protocol are released.
\end{abstract}

\begin{keyword}
Object-goal navigation \sep Vision--language models \sep Sim-to-sim transfer \sep Physics simulation \sep Gazebo \sep Habitat \sep Benchmarking
\end{keyword}

\end{frontmatter}

\linenumbers

""".replace("%EMAIL%", EMAIL)

# --- novelty: physics paragraph (prior-art check of 26 Nov 2026)
OLD_PHYS = body[body.index("Physics has entered the evaluation only partially."):
                body.index("Evaluation practice adds a second gap")]
NEW_PHYS = (
    r"Physics has entered the evaluation only partially. ROS-X-Habitat \cite{rosxhabitat} enabled physics inside Habitat, "
    r"which lowered SPL from 0.495 to 0.455 and added stuck episodes. It also ran a Habitat point-goal agent in a Gazebo "
    r"demonstration world, but its authors judged importing Matterport scenes into Gazebo ``not practical''. "
    r"Habitat 2.0 \cite{habitat2} and Habitat 3.0 \cite{habitat3} add rigid-body physics for rearrangement and simulated "
    r"humans for collaboration, while ObjectNav benchmarks still move a kinematic agent on the navigation mesh "
    r"\cite{hm3d-objectnav}. Scanned houses have since reached Gazebo. The CMU exploration development environment "
    r"\cite{cmuexplore} imports Matterport3D scenes into Gazebo and can render the camera images with Habitat. Zero-shot "
    r"ObjectNav agents have been evaluated on Matterport3D episodes in Gazebo \cite{sonar} and on Matterport3D and HM3D "
    r"scenes in a combined Habitat--Gazebo simulation \cite{ssrzson}. Each of these studies evaluates one system in one "
    r"simulator set-up, and none runs the same agent in both simulators. Other Gazebo-based VLM navigation systems are "
    r"demonstrations or are evaluated in Habitat \cite{seek}. Physics-grounded benchmarks in Isaac Sim evaluate "
    r"vision-and-language navigation with legged and humanoid bodies \cite{navila,humanoidvln}, not object search. "
    r"A 900-trial TurtleBot 4 study in Gazebo uses named locations and reports no SPL \cite{sensors2026}, and Gazebo has "
    r"been found to over-estimate perception accuracy relative to a ray-traced simulator \cite{robocup-gz-isaac}. "
    r"Human-aware navigation platforms built on ROS 2, such as HuNavSim \cite{hunavsim} and Arena 4.0 \cite{arena4}, "
    r"benchmark navigation among simulated people, not object search." "\n\n")
body = rep(body, OLD_PHYS, NEW_PHYS)

OLD_EVAL = (r"Evaluation practice adds a second gap: confidence intervals and repeats are rarely reported for VLM navigators "
            r"(exceptions: \cite{fastslow,goat}), and latency almost never \cite{rtnav}. Taken together, no VLM ObjectNav "
            r"agent has been evaluated under physics on the episodes of its own Habitat benchmark with the same metrics.")
NEW_EVAL = (r"Evaluation practice adds a second gap: confidence intervals and repeats are rarely reported for VLM navigators "
            r"(exceptions: \cite{fastslow,goat}), and latency almost never. RTNav \cite{rtnav} shows that zero-shot "
            r"ObjectNav agents lose success when Habitat is stepped in real time and inference latency counts, but it stays "
            r"inside Habitat. A recent deployment of a Habitat-evaluated ObjectNav policy on two real robots reports an "
            r"8.4-point gap to its simulated success rate over 66 trials \cite{rpv}. Taken together, no study has run the "
            r"same VLM ObjectNav agents unmodified in Habitat and in a physics simulator on identical episodes and traced "
            r"the difference to its causes.")
body = rep(body, OLD_EVAL, NEW_EVAL)

body = rep(body,
           r"\textbf{(i)} An open Habitat-to-Gazebo transfer benchmark for ObjectNav in which three zero-shot agents run "
           r"unmodified in both simulators.",
           r"\textbf{(i)} An open Habitat-to-Gazebo transfer benchmark for ObjectNav in which three zero-shot agents run "
           r"unmodified in both simulators on identical HM3D episodes, scored with identical metrics.")

# --- discussion: relate the timing findings to RTNav
body = rep(body,
           r"The fusion then accepts it as the target; this mechanism was not tested directly.",
           r"The fusion then accepts it as the target; this mechanism was not tested directly. RTNav \cite{rtnav} reports "
           r"that zero-shot agents also lose success when Habitat itself is stepped in real time. Together with the "
           r"cadence and front-end results here, this points to the timing of perception, rather than physics, as the "
           r"property of the loop that a kinematic benchmark hides.")

# --- supplementary videos (must be cited in the text)
body = rep(body,
           r"It runs under gravity, and guards emulate its cliff sensors.",
           r"It runs under gravity, and guards emulate its cliff sensors. Supplementary Videos S1--S4 show both executors "
           r"on one episode, a complete ApexNav episode on the cylinder and an episode on the TurtleBot 4.")

# --- section labels and IEEE-style hard-coded section numbers
body = rep(body, r"\subsection{Shared perception models}", r"\subsection{Shared perception models}\label{sec:perception}")
body = rep(body, r"\subsection{Conditions}", r"\subsection{Conditions}\label{sec:conditions}")
body = rep(body, r"\subsection{Scenes, robots and episodes}", r"\subsection{Scenes, robots and episodes}\label{sec:scenes}")
body = rep(body, r"\subsection{The frozen subset: decomposition of the gap}",
           r"\subsection{The frozen subset: decomposition of the gap}\label{sec:subset}")
body = rep(body, r"(conditions in Sec.~V-A)", r"(conditions in Section~\ref{sec:conditions})")
body = rep(body, r"the experiments of Sec.~V isolate", r"the experiments of Section~\ref{sec:5} isolate")
body = rep(body, r"Sec.~IV", r"Section~\ref{sec:4}", count=0)
body = rep(body, r"Sec.~VI-B", r"Section~\ref{sec:subset}", count=0)
body = rep(body, r"Sec.~III-E", r"Section~\ref{sec:perception}")
body = rep(body, r"Sec.~V-B", r"Section~\ref{sec:scenes}")
if re.search(r"Sec\.~[IVX]", body):
    raise SystemExit("unconverted IEEE section reference left: " + re.search(r"Sec\.~[IVX-]+[A-Z]?", body).group(0))

# --- appendix references -> numbered sections of the supplementary material
body = rep(body, r"App. C gives the physics engines, the sensors and the episode matching.",
           r"Section~S4.9 of the supplementary material gives the physics engines, the sensors and the episode matching.")
body = rep(body, r"rules fixed before the subset runs (App. A)",
           r"rules fixed before the subset runs (supplementary Section~S2)")
body = rep(body, r"App. C gives the hardware and run times.",
           r"Supplementary Section~S4.10 gives the hardware and run times.")
body = rep(body, r"farther from the goal in Gazebo than in Habitat (App. C)",
           r"farther from the goal in Gazebo than in Habitat (supplementary Section~S4.3)")
body = rep(body, r"(Table~\ref{tab:t3} and App. C)", r"(Table~\ref{tab:t3} and supplementary Table~S14)")
body = rep(body, r"does not change C2-ps measurably (App. C)",
           r"does not change C2-ps measurably (supplementary Section~S4.8)")
if "App." in body:
    raise SystemExit("unconverted appendix reference left")

# --- figures: single-column review layout, place at about 0.75 text width
body = re.sub(r"\\typeout\{FIGPLACE[^}]*\}\n", "", body)
WIDTHS = {"fig1_overview": 0.72, "fig14_architecture": 0.72, "fig3_executor": 0.72,
          "fig13_decomposition": 0.80, "fig15_outcomes": 0.80, "fig17_agents": 0.80}
def _w(m):
    name = m.group(2)
    key = next(k for k in WIDTHS if name.startswith(k))
    return rf"\includegraphics[width={WIDTHS[key]:.2f}\textwidth]{{figures/{name}"
body = re.sub(r"\\includegraphics\[width=([0-9.]+)in\]\{figures/([A-Za-z0-9_]+)", _w, body)

# --- the 11-column results table is 647 pt wide: set it landscape (single-column layout is 390 pt)
body = rep(body, "\\begin{table*}[!t]", "\\begin{sidewaystable}")
body = rep(body, "\\end{table*}", "\\end{sidewaystable}")
body = rep(body, r"\begin{adjustbox}{max width=\textwidth}", r"\begin{adjustbox}{max width=\linewidth}")
body = rep(body, r"\sbox\tabbox{\begin{tabular}{lcccccccccc}", r"\setlength{\tabcolsep}{3.5pt}\sbox\tabbox{\begin{tabular}{lcccccccccc}")
body = rep(body, r"\typeout{TABLEWIDTH tab:t3 \the\wd\tabbox\space of \the\textwidth}",
           r"\typeout{TABLEWIDTH tab:t3 \the\wd\tabbox\space of \the\linewidth}")

# --- declarations (placed before the references, as the journal requires)
DECL = r"""
\section*{CRediT authorship contribution statement}
\textbf{Yernar Akhmetbek:} Conceptualization, Methodology, Software, Investigation, Formal analysis, Data curation, Visualization, Writing -- original draft.
\textbf{Darkhan Zholtayev:} Conceptualization, Supervision, Project administration, Writing -- review \& editing.
\textbf{Ayaulym Parmash:} Validation, Writing -- review \& editing.

\section*{Declaration of competing interest}
The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.

\section*{Funding}
This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.

\section*{Data availability}
The scene converter, robot models, ROS 2 bridge and evaluator, the executor contract, the frozen 200-episode subset, the per-episode records of every condition and the analysis scripts are available at \url{https://github.com/Yernar-SDU/habitat_wmNav}. The HM3D scans are distributed by their owners under the HM3D licence and are not redistributed; the converter regenerates the Gazebo worlds from them.

\section*{Declaration of generative AI and AI-assisted technologies in the manuscript preparation process}
During the preparation of this work the authors used Claude (Anthropic) to help write and edit the text, the analysis and figure scripts, and to check the consistency between the text, the tables and the experimental records. After using this tool, the authors reviewed and edited the content as needed and take full responsibility for the content of the published article.

\bibliographystyle{elsarticle-num}
\bibliography{refs}
"""
body = rep(body, "\\bibliographystyle{IEEEtran}\n\\bibliography{refs}\n", DECL)

out = PREAMBLE + body
(ROOT / "manuscript" / "manuscript.tex").write_text(out)

# ---------------------------------------------------------------- bibliography
bib = (SRC / "refs.bib").read_text()
bib = re.sub(r"@IEEEtranBSTCTL\{.*?\n\}\n", "", bib, flags=re.S)
bib += r"""

% ---- added 26 Nov 2026 after the prior-art check (metadata from arXiv / project pages)
@inproceedings{cmuexplore,
  author={Cao, Chao and Zhu, Hongbiao and Yang, Fan and Xia, Yukun and Choset, Howie and Oh, Jean and Zhang, Ji},
  title={Autonomous Exploration Development Environment and the Planning Algorithms},
  booktitle={IEEE International Conference on Robotics and Automation (ICRA)}, year={2022},
  note={arXiv:2110.14573}}
@article{sonar,
  author={Wang, Yao and Sun, Zhirui and Chi, Wenzheng and Jia, Baozhi and Xu, Wenjun and Wang, Jiankun},
  title={{SONAR}: Semantic-Object Navigation with Aggregated Reasoning through a Cross-Modal Inference Paradigm},
  journal={arXiv:2509.24321}, year={2025}}
@article{ssrzson,
  author={Meng, Xiangyi and Li, Delun and Mao, Zihao and Yang, Yi and Song, Wenjie},
  title={{SSR-ZSON}: Zero-Shot Object Navigation via Spatial-Semantic Relations within a Hierarchical Exploration Framework},
  journal={arXiv:2509.24763}, year={2025}}
@article{navila,
  author={Cheng, An-Chieh and Ji, Yandong and Yang, Zhaojing and Gongye, Zaitian and Zou, Xueyan and Kautz, Jan and B{\i}y{\i}k, Erdem and Yin, Hongxu and Liu, Sifei and Wang, Xiaolong},
  title={{NaVILA}: Legged Robot Vision-Language-Action Model for Navigation},
  journal={arXiv:2412.04453}, year={2024}}
@inproceedings{humanoidvln,
  author={Pham, Quan-Dung and Dao, Anh and Nguyen, The-Anh and Nguyen-Dinh, Minh and Dang, Phuong Nam and Pham, Tri and Tran, Hung and Dao, Bach and Le, Tuyen P. and Nguyen, Truong and Nguyen, Quan},
  title={{HumanoidVLN}: A Physics-Grounded Simulator and Benchmark for Vision-Language Navigation Across Diverse Humanoid Embodiments},
  booktitle={IEEE-RAS 25th International Conference on Humanoid Robots (Humanoids)}, year={2026},
  note={arXiv:2608.12860}}
@inproceedings{rpv,
  author={Chua, Matthew and Scicluna, Adam and Paul, Gavin},
  title={Sim-to-Real Room-Mediated Object-Goal Navigation with {ROS} 2 and {Nav2}},
  booktitle={Australasian Conference on Robotics and Automation (ACRA)}, year={2026},
  note={arXiv:2611.19720}}
"""
(ROOT / "manuscript" / "refs.bib").write_text(bib)

# ---------------------------------------------------------------- supplementary material
sup = (SRC / "supplementary.tex").read_text()
sup = rep(sup, r"\author{Author names and affiliations to be added}",
          r"\author{Yernar Akhmetbek, Darkhan Zholtayev and Ayaulym Parmash\\ Department of Computer Science, SDU University, Kaskelen, Kazakhstan}")
sup = rep(sup, r"\renewcommand{\thetable}{S\arabic{table}}\renewcommand{\thefigure}{S\arabic{figure}}",
          r"\renewcommand{\thetable}{S\arabic{table}}\renewcommand{\thefigure}{S\arabic{figure}}"
          "\n" r"\renewcommand{\thesection}{S\arabic{section}}\renewcommand{\thesubsection}{\thesection.\arabic{subsection}}"
          "\n" r"\renewcommand{\thesubsectiondis}{\thesection.\arabic{subsection}}\renewcommand{\thesectiondis}{S\arabic{section}}")
sup = rep(sup, r"Sections II--IV below give", r"Sections S2--S4 below give")
sup = rep(sup, r"Sec.~VI-E", r"Section 6.5 of the main text")
sup = rep(sup, r"Sec.~IV", r"Section 4 of the main text", count=0)
if re.search(r"Sec\.~[IVX]", sup):
    raise SystemExit("unconverted section reference in supplement: " + re.search(r"Sec\.~[IVX-]+[A-Z]?", sup).group(0))
VIDEOS = r"""
\section{Supplementary videos}
\textbf{Video S1} (Video\_S1\_contact\_abort\_wedge.mp4). Contact-abort executor (ablation), HM3D scene 00813, target bed: after the first grazing contact every forward action is vetoed and the robot wedges.

\textbf{Video S2} (Video\_S2\_final\_executor\_same\_episode.mp4). The same episode under the final executor of condition C2: a blocked move returns the body to its pre-action pose and the planner continues.

\textbf{Video S3} (Video\_S3\_ApexNav\_episode\_birdseye.mp4). A complete ApexNav episode on the cylinder robot in Gazebo, HM3D scene 00861, target plant, seen from above with the robot camera inset.

\textbf{Video S4} (Video\_S4\_TurtleBot4.mp4). ApexNav on the wheeled TurtleBot 4 with camera mast (condition C4-ps), HM3D scene 00861, target chair, chase camera with the robot camera inset.
"""
sup = rep(sup, r"\end{document}", VIDEOS + "\n\\end{document}")
(ROOT / "supplementary" / "supplementary.tex").write_text(sup)
print("wrote manuscript.tex (%d chars), refs.bib, supplementary.tex" % len(out))
