"""Highlights, cover letter and declarations for the BIR submission (python-docx)."""
import sys
from pathlib import Path
from docx import Document
from docx.shared import Pt

D = Path(sys.argv[1])
HIGHLIGHTS = [
    "Unmodified VLM navigators run in Habitat and Gazebo on identical HM3D episodes",
    "A naive Habitat-to-Gazebo port of ApexNav loses 23.0 success points",
    "Blocked-move execution and perception cadence explain most of the loss",
    "Rendering differences change detector outputs but not navigation success",
    "A wheeled TurtleBot 4 loses most on paths with steps it cannot climb",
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

TITLE = ("Does It Survive Physics? A Habitat-to-Gazebo Transfer Study of "
         "Vision–Language Object Navigation")
d = doc()
for line in ["Department of Computer Science, SDU University",
             "Abylai Khan St. 1/1, Kaskelen 040900, Almaty Region, Kazakhstan", "", "[date of submission]", "",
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
    "evaluation protocol rather than from physics: how the body executes a blocked discrete action, and how often "
    "the agent perceives between actions. Once both match Habitat, the remaining difference is not significant; "
    "rendering has no measurable effect; VLFM and ASCENT transfer without measurable loss; and a wheeled "
    "TurtleBot 4 loses most on routes with steps it cannot climb. From these results we derive an explicit "
    "action-execution contract and reporting recommendations for physics-grounded evaluation of "
    "vision–language navigators.")
d.add_paragraph(
    "The work fits the journal's scope in autonomous systems, motion planning and control, and artificial "
    "intelligence for robotics. Scanned houses have been used in Gazebo before to evaluate single systems; to our "
    "knowledge this is the first paired transfer study that runs the same unmodified agents in both simulators "
    "and attributes the difference to its causes. The benchmark, robot models, evaluator and per-episode records "
    "are released to support reproducibility.")
d.add_paragraph(
    "This manuscript is original, has not been published, and is not under consideration by any other journal. "
    "All authors have approved the manuscript and agree with its submission. The authors declare no competing "
    "interests. Supplementary material (13 pages) and four short videos accompany the submission.")
d.add_paragraph("Thank you for considering our work.")
d.add_paragraph("Sincerely,")
d.add_paragraph("[Corresponding author name], on behalf of Yernar Akhmetbek, Darkhan Zholtayev and Ayaulym Parmash")
d.add_paragraph("Department of Computer Science, SDU University, Kaskelen, Kazakhstan")
d.add_paragraph("E-mail: [corresponding author e-mail]")
d.save(D / "Cover_letter.docx")

d = doc(); d.add_heading("Declarations (text also included at the end of the manuscript)", level=1)
sections = [
    ("Declaration of competing interest (paste into the Elsevier declarations tool, then upload the .docx it generates)",
     "The authors declare that they have no known competing financial interests or personal relationships that "
     "could have appeared to influence the work reported in this paper."),
    ("Funding",
     "This research did not receive any specific grant from funding agencies in the public, commercial, or "
     "not-for-profit sectors. [Replace if the work was funded, e.g. by a grant of the Ministry of Science and "
     "Higher Education of the Republic of Kazakhstan, with the grant number.]"),
    ("CRediT authorship contribution statement [confirm the roles]",
     "Yernar Akhmetbek: Conceptualization, Methodology, Software, Investigation, Formal analysis, Data curation, "
     "Visualization, Writing – original draft. Darkhan Zholtayev: Conceptualization, Supervision, Project "
     "administration, Writing – review & editing. Ayaulym Parmash: Validation, Writing – review & editing."),
    ("Data availability",
     "The scene converter, robot models, ROS 2 bridge and evaluator, the executor contract, the frozen "
     "200-episode subset, the per-episode records of every condition and the analysis scripts are available at "
     "https://github.com/Yernar-SDU/habitat_wmNav. The HM3D scans are distributed by their owners under the HM3D "
     "licence and are not redistributed; the converter regenerates the Gazebo worlds from them."),
    ("Declaration of generative AI and AI-assisted technologies in the manuscript preparation process",
     "During the preparation of this work the authors used Claude (Anthropic) to help write and edit the text, the "
     "analysis and figure scripts, and to check the consistency between the text, the tables and the "
     "experimental records. After using this tool, the authors reviewed and edited the content as needed and "
     "take full responsibility for the content of the published article."),
]
for h, t in sections:
    d.add_heading(h, level=2); d.add_paragraph(t)
d.save(D / "Declarations.docx")
print("saved Highlights.docx, Cover_letter.docx, Declarations.docx")
