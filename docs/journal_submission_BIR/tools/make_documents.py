"""Highlights, cover letter and declarations for the BIR submission (python-docx)."""
import sys
from pathlib import Path
from docx import Document
from docx.shared import Pt

D = Path(sys.argv[1])
DATE = "4 December 2026"   # cover-letter date: change and rerun if the submission day differs
HIGHLIGHTS = [
    "Unmodified VLM navigators run in Habitat and Gazebo on identical HM3D episodes",
    "A naive Habitat-to-Gazebo port of ApexNav loses 23.0 success points",
    "Blocked-move execution and perception cadence explain most of the loss",
    "Rendering changes did not detectably change success in paired tests",
    "A wheeled TurtleBot 4 loses 11.8 points, mostly on steps it cannot climb",
]
for h in HIGHLIGHTS:
    assert len(h) <= 85, (len(h), h)
print("highlight lengths:", [len(h) for h in HIGHLIGHTS])


def doc():
    d = Document()
    st = d.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
    return d


d = doc(); d.add_heading("Highlights", level=1)
for h in HIGHLIGHTS:
    d.add_paragraph(h, style="List Bullet")
d.save(D / "Highlights.docx")

TITLE = ("Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to Gazebo: "
         "Effects of Action Execution, Perception Cadence and Robot Body")
d = doc()
for line in ["Department of Computer Science, SDU University",
             "Abylai Khan St. 1/1, Kaskelen 040900, Almaty Region, Kazakhstan", "", DATE, "",
             "The Editor-in-Chief", "Biomimetic Intelligence and Robotics", ""]:
    d.add_paragraph(line)
d.add_paragraph("Dear Editor-in-Chief,")
d.add_paragraph(
    f"We submit the manuscript “{TITLE}” for consideration as a Full Length Article in Biomimetic "
    "Intelligence and Robotics.")
d.add_paragraph(
    "Zero-shot object-goal navigation agents that combine vision–language models with frontier-based exploration "
    "report their results in Habitat, a kinematic simulator in which the robot moves along a navigation mesh "
    "without physical contact. Whether these results hold for a robot with a body is an open question for "
    "anyone who deploys such agents. Our study runs three state-of-the-art agents (ApexNav, VLFM and ASCENT) "
    "unmodified in Habitat and in the Gazebo physics simulator, on identical HM3D episodes and with identical "
    "metrics, and decomposes the difference with paired, repeated experiments.")
d.add_paragraph(
    "A direct port of ApexNav loses 23.0 success points. Most of this loss comes from two properties of the "
    "evaluation protocol: how the body executes a blocked discrete action, and how many frames the agent perceives "
    "per action. With both matched, the remaining difference of 3.8 points is not significant; with the same perception "
    "front end in both simulators it is 1.4 points, and losses larger than 6.0 points are excluded at 95 % confidence. "
    "A body as wide as Habitat's eroded navigation mesh raises the remaining difference to 8.0 points. Rendering "
    "changes did not detectably change success. VLFM shows no significant loss, and ASCENT loses 6.0 points against "
    "its native evaluation, 5.5 of them already inside Habitat. A wheeled TurtleBot 4 loses 11.8 points, mostly on "
    "routes with steps it cannot climb. From these results we derive an explicit "
    "action-execution contract and reporting recommendations for physics-grounded evaluation of "
    "vision–language navigators.")
d.add_paragraph(
    "The work fits the journal's scope in autonomous systems, motion planning and control, and artificial "
    "intelligence for robotics. Scanned houses have been used in Gazebo before to evaluate single systems; to our "
    "knowledge this is the first paired transfer study that runs the same unmodified agents in both simulators on "
    "identical episodes and attributes the difference step by step, with scene-clustered statistics. The benchmark, robot models, evaluator and per-episode records "
    "are released to support reproducibility.")
d.add_paragraph(
    "This manuscript is original, has not been published, and is not under consideration by any other journal. "
    "All authors have approved the manuscript and agree with its submission. The authors declare no competing "
    "interests. Supplementary material (16 pages) and four short videos accompany the submission.")
d.add_paragraph("Thank you for considering our work.")
d.add_paragraph("Sincerely,")
d.add_paragraph("Darkhan Zholtayev (corresponding author), on behalf of Yernar Akhmetbek, Ayaulym Parmash and Aierke Myrzabayeva")
d.add_paragraph("Department of Computer Science, SDU University, Kaskelen, Kazakhstan")
d.add_paragraph("E-mail: darkhan.zholtayev@sdu.edu.kz")
d.save(D / "Cover_letter.docx")

d = doc(); d.add_heading("Declarations (text also included at the end of the manuscript)", level=1)
sections = [
    ("Declaration of competing interest (paste into the Elsevier declarations tool, then upload the .docx it generates)",
     "The authors declare that they have no known competing financial interests or personal relationships that "
     "could have appeared to influence the work reported in this paper."),
    ("Funding",
     "This research did not receive any specific grant from funding agencies in the public, commercial, or "
     "not-for-profit sectors."),
    ("CRediT authorship contribution statement",
     "Yernar Akhmetbek: Conceptualization, Methodology, Software, Investigation, Formal analysis, Data curation, "
     "Visualization, Writing – original draft. Ayaulym Parmash: Validation, Writing – review & editing. Aierke "
     "Myrzabayeva: Validation, Writing – review & editing. Darkhan Zholtayev: Conceptualization, Supervision, Project "
     "administration, Writing – review & editing."),
    ("Data availability",
     "The scene converter, robot models, ROS 2 bridge and evaluator, the executor contract, the frozen "
     "200-episode subset, the per-episode records of every condition and the analysis scripts are available at "
     "https://github.com/Yernar-SDU/habitat_wmNav. The HM3D scans are distributed by their owners under the HM3D "
     "licence and are not redistributed; the converter regenerates the Gazebo worlds from them."),
    ("Declaration of generative AI and AI-assisted technologies in the manuscript preparation process",
     "During the preparation of this work the authors used Claude (Anthropic), through the Claude Code tool, in "
     "order to draft and edit the manuscript text, to write and debug the simulation-interface, analysis and "
     "figure-generation code, to check the numbers in the text against the experimental records, to search the "
     "literature, and to obtain an internal pre-submission review. After using this tool, the authors reviewed and "
     "edited the content as needed and take full responsibility for the content of the published article."),
]
for h, t in sections:
    d.add_heading(h, level=2); d.add_paragraph(t)
d.save(D / "Declarations.docx")
# Title page (BIR Guide for Authors: article title, author names, affiliations, corresponding author with e-mail).
# Same wording as the manuscript's front matter; EM offers "Title Page" as a separate item.
AFF = ("Department of Computer Science, SDU University, Abylai Khan St. 1/1, Karasai District, Kaskelen 040900, "
       "Almaty Region, Kazakhstan")
AUTHORS = ["Yernar Akhmetbek", "Ayaulym Parmash", "Aierke Myrzabayeva", "Darkhan Zholtayev"]
d = doc()
r = d.add_paragraph().add_run(TITLE); r.bold = True; r.font.size = Pt(16)
p = d.add_paragraph()
for i, name in enumerate(AUTHORS):
    if i: p.add_run(", ")
    p.add_run(name); s_ = p.add_run("a,*" if name == "Darkhan Zholtayev" else "a"); s_.font.superscript = True
p = d.add_paragraph(); s_ = p.add_run("a"); s_.font.superscript = True; p.add_run(" " + AFF)
p = d.add_paragraph(); s_ = p.add_run("*"); s_.font.superscript = True
p.add_run(" Corresponding author: Darkhan Zholtayev, " + AFF + ". E-mail: darkhan.zholtayev@sdu.edu.kz")
d.save(D / "Title_page.docx")
print("saved Highlights.docx, Cover_letter.docx, Declarations.docx, Title_page.docx")
