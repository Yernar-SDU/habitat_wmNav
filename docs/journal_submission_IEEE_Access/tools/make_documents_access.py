"""Cover letter for the IEEE Access submission (python-docx):  /tmp/docvenv/bin/python tools/make_documents_access.py documents
Numbers and wording follow the manuscript (source/master.tex)."""
import sys
from pathlib import Path
from docx import Document
from docx.shared import Pt

D = Path(sys.argv[1])
DATE = "14 December 2026"   # change and rerun if the submission day differs
TITLE = ("Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to Gazebo: "
         "Effects of Action Execution, Perception Cadence and Robot Body")
d = Document(); st = d.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
for line in ["Department of Computer Science, SDU University", "Abylai Khan St. 1/1, Kaskelen 040900, Almaty Region, Kazakhstan", "",
             DATE, "", "The Editor-in-Chief", "IEEE Access", ""]:
    d.add_paragraph(line)
d.add_paragraph("Dear Editor-in-Chief,")
d.add_paragraph(f"We submit the manuscript “{TITLE}” for consideration as a research article in IEEE Access.")
d.add_paragraph(
    "Zero-shot object-goal navigation agents that combine vision–language models with frontier-based exploration "
    "report their results in Habitat, a kinematic simulator in which the robot moves along a navigation mesh "
    "without physical contact. Whether these results hold for a robot with a body is an open question for "
    "anyone who deploys such agents. Our study runs three state-of-the-art agents (ApexNav, VLFM and ASCENT) "
    "unmodified in Habitat and in the Gazebo physics simulator, on identical Habitat-Matterport 3D episodes and with "
    "identical metrics, and decomposes the difference with paired, repeated experiments.")
d.add_paragraph(
    "A direct port of ApexNav loses 23.0 success points. Most of this loss comes from two properties of the "
    "evaluation protocol: how the body executes a blocked discrete action, and how many frames the agent perceives "
    "per action. With both matched, the remaining difference of 3.8 points is not significant; with the same perception "
    "front end in both simulators it is 1.4 points, and losses larger than 6.0 points are excluded at 95 % confidence. "
    "A body as wide as Habitat's eroded navigation mesh raises the remaining difference to 8.0 points. Rendering "
    "changes did not detectably change success. VLFM shows no significant loss, and ASCENT loses 6.0 points against "
    "its native evaluation, 5.5 of them already inside Habitat. A wheeled TurtleBot 4 loses 11.8 points, mostly on "
    "routes with steps it cannot climb. From these results we derive an explicit action-execution contract and "
    "reporting recommendations for physics-grounded evaluation of vision–language navigators.")
d.add_paragraph(
    "The work fits IEEE Access's coverage of robotics, autonomous systems and artificial intelligence. Scanned houses "
    "have been used in Gazebo before to evaluate single systems; to our knowledge this is the first paired transfer "
    "study that runs the same unmodified agents in both simulators on identical episodes and attributes the difference "
    "step by step, with scene-clustered statistics. The benchmark, robot models, evaluator and the per-episode records "
    "of every condition are public, and the released scripts recompute every reported number from them.")
d.add_paragraph(
    "This manuscript is original, has not been published, and is not under consideration by any other journal. "
    "All authors have approved the manuscript and agree with its submission. The authors declare no competing "
    "interests. A supplementary PDF (16 pages) and four short videos accompany the submission.")
d.add_paragraph("Thank you for considering our work.")
d.add_paragraph("Sincerely,")
d.add_paragraph("Darkhan Zholtayev (corresponding author), on behalf of Yernar Akhmetbek, Ayaulym Parmash and Aierke Myrzabayeva")
d.add_paragraph("Department of Computer Science, SDU University, Kaskelen, Kazakhstan")
d.add_paragraph("E-mail: darkhan.zholtayev@sdu.edu.kz")
d.save(D / "Cover_letter.docx")
print("saved", D / "Cover_letter.docx")
