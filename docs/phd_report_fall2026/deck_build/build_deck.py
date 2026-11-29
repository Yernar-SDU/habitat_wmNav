"""Build the Fall-2026 progress-report deck on the SDU template (python-pptx)."""
import copy, sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image

TEMPLATE = sys.argv[1]
OUT = sys.argv[2]
FIG = __import__("os").path.join(__import__("os").path.dirname(__file__), "fig") + "/"
VID = "/home/ailab/Desktop/habitat_wmNAV/habitat_wmNav/docs/paper/videos/"

NAVY = RGBColor(0x2C, 0x2E, 0x57)
TITLE = RGBColor(0x0C, 0x2B, 0x6C)
ORANGE = RGBColor(0xF2, 0x6B, 0x43)
GOLD = RGBColor(0xFB, 0xAE, 0x40)
TEAL = RGBColor(0x1B, 0x7A, 0x6E)
INK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x5A, 0x66)
TINT = RGBColor(0xEE, 0xF0, 0xF7)
TINT_O = RGBColor(0xFD, 0xEF, 0xE6)
TINT_T = RGBColor(0xE6, 0xF3, 0xF1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation(TEMPLATE)
L_CONTENT = prs.slide_layouts[1]          # "3_Title Slide": white, navy footer, number
tmpl = list(prs.slides)
SLIDENUM_XML = None
for sh in tmpl[1].shapes:
    if sh.is_placeholder and sh.placeholder_format.idx == 12:
        SLIDENUM_XML = copy.deepcopy(sh._element)


def _strip_placeholders(slide, keep=(0,)):
    for sh in list(slide.placeholders):
        if sh.placeholder_format.idx not in keep:
            sh._element.getparent().remove(sh._element)


def new_slide(title, notes=None):
    s = prs.slides.add_slide(L_CONTENT)
    _strip_placeholders(s)
    t = s.shapes.title
    t.text = title
    for p in t.text_frame.paragraphs:
        p.alignment = PP_ALIGN.LEFT
        for r in p.runs:
            r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = TITLE
            r.font.name = "Cambria"
    s.shapes._spTree.append(copy.deepcopy(SLIDENUM_XML))
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def _set_bullet(p, char="•", indent=0.28):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent + 0.0))))
    pPr.set("indent", str(int(-Inches(indent))))
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for e in pPr.findall(qn(tag)):
            pPr.remove(e)
    bu = etree.SubElement(pPr, qn("a:buChar")); bu.set("char", char)


def _no_bullet(p):
    pPr = p._p.get_or_add_pPr()
    etree.SubElement(pPr, qn("a:buNone"))


def text(slide, x, y, w, h, items, size=16, color=INK, bullets=False, space=6,
         anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, name=None, font="Calibri"):
    """items: list of str or (str, dict) or list-of-runs [(str, dict), ...]."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    first = True
    for it in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        runs = it if isinstance(it, list) else [it]
        popts = {}
        for r_ in runs:
            if isinstance(r_, tuple):
                t_, o = r_
            else:
                t_, o = r_, {}
            popts.update({k: v for k, v in o.items() if k in ("bullet", "level", "align")})
            r = p.add_run(); r.text = t_
            f = r.font; f.name = o.get("font", font); f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", False); f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
        p.alignment = popts.get("align", align)
        p.space_after = Pt(space)
        if popts.get("bullet", bullets):
            _set_bullet(p, indent=0.28 + 0.3 * popts.get("level", 0))
        else:
            _no_bullet(p)
    return tb


def image(slide, path, x, y, w, h, align="center", name=None):
    """Place image inside box (x,y,w,h) preserving aspect ratio."""
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    W, H = iw * s, ih * s
    X = x + (w - W) / 2 if align == "center" else x
    Y = y + (h - H) / 2
    pic = slide.shapes.add_picture(path, Inches(X), Inches(Y), Inches(W), Inches(H))
    if name:
        pic.name = name
    return pic


def card(slide, x, y, w, h, head, body, fill=TINT, headc=TITLE, size=14, headsize=17, name=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = 0.08
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    sh.shadow.inherit = False
    if name:
        sh.name = name
    items = [(head, {"bold": True, "size": headsize, "color": headc})]
    if isinstance(body, str):
        body = [body]
    text(slide, x + 0.15, y + 0.1, w - 0.3, h - 0.2, items + body, size=size, space=4)
    return sh


def stat(slide, x, y, w, value, label, color=TITLE, size=40):
    text(slide, x, y, w, 0.9, [(value, {"bold": True, "size": size, "color": color, "align": PP_ALIGN.CENTER})],
         font="Cambria")
    text(slide, x, y + 0.85, w, 0.7, [(label, {"size": 14, "color": MUTED, "align": PP_ALIGN.CENTER})])


def table(slide, x, y, w, rows, colw, size=13, head_fill=NAVY, rowh=0.36, bold_rows=()):
    nr, nc = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(rowh * nr))
    tbl = gt.table
    for j, cw in enumerate(colw):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(rowh)
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame; tf.word_wrap = True
            color = INK
            if isinstance(val, tuple):
                val, color = val
            tf.text = val
            for p in tf.paragraphs:
                p.alignment = PP_ALIGN.CENTER if (j > 0 and (len(val) <= 8 and any(ch.isdigit() for ch in val) or val == '—')) else PP_ALIGN.LEFT
                for r in p.runs:
                    r.font.size = Pt(size); r.font.name = "Calibri"
                    r.font.bold = (i == 0) or (i in bold_rows)
                    r.font.color.rgb = WHITE if i == 0 else color
            c.fill.solid()
            c.fill.fore_color.rgb = head_fill if i == 0 else (TINT if i % 2 == 0 else WHITE)
    return gt


def caption(slide, x, y, w, s):
    text(slide, x, y, w, 0.4, [(s, {"size": 12, "italic": True, "color": MUTED})])


# ---------------------------------------------------------------- slide 1 (template title)
s1 = tmpl[0]
for n_, sh in enumerate(s1.placeholders):
    idx = n_ * 2
    tf = sh.text_frame
    if idx == 0:
        tf.text = "Does It Survive Physics? A Habitat-to-Gazebo Transfer Study of Vision–Language Object Navigation"
        for p in tf.paragraphs:
            for r in p.runs:
                r.font.size = Pt(26); r.font.bold = True
    elif idx == 2:
        lines = ["Scientific Research Work of the Doctoral Student, Including Internship and Doctoral Dissertation (Progress Report, 5th semester, Fall 2026)",
                 "Akhmetbek Yernar, 242107002   |   Supervisor: Darkhan Zholtayev, PhD in Robotics Engineering",
                 "Kaskelen, November 2026"]
        # keep the first paragraph's formatting, rewrite runs
        paras = list(tf.paragraphs)
        for k, p in enumerate(paras):
            if k < len(lines):
                if p.runs:
                    p.runs[0].text = lines[k]
                    for r in p.runs[1:]:
                        r.text = ""
                else:
                    p.add_run().text = lines[k]
            else:
                for r in p.runs:
                    r.text = ""
        while len(tf.paragraphs) < len(lines):
            p = tf.add_paragraph(); p.add_run().text = lines[len(tf.paragraphs) - 1]
s1.notes_slide.notes_text_frame.text = (
    "Fifth-semester progress report. This semester continues the 14 May 2026 report: the VLM + TD3 work was tested only in "
    "hand-built Gazebo rooms; this semester I moved to the standard HM3D benchmark and asked how much of a VLM navigator's "
    "published success survives under physics.")

# ---------------------------------------------------------------- outline
s = new_slide("Outline", "Structure follows the SDU progress-report guidelines.")
left = ["Recap of the 14.05.2026 report", "Problem and motivation", "Aim and research questions",
        "Hypotheses and objectives", "Literature review and research gap", "Methodology"]
right = ["Data collection and data analysis", "Experimental results", "Demonstrations",
         "Publications and dissertation progress", "Internship results", "Further work (Gantt), risks, conclusion"]
for col, items, off in ((0, left, 1), (1, right, 7)):
    for k, it in enumerate(items):
        y = 1.75 + k * 0.78
        x = 0.9 + col * 6.1
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(0.52), Inches(0.52))
        circ.fill.solid(); circ.fill.fore_color.rgb = NAVY if col == 0 else ORANGE
        circ.line.fill.background()
        text(s, x, y + 0.06, 0.52, 0.4, [(str(off + k), {"bold": True, "size": 16, "color": WHITE, "align": PP_ALIGN.CENTER})])
        text(s, x + 0.7, y + 0.06, 5.2, 0.45, [(it, {"size": 18})])

# ---------------------------------------------------------------- recap
s = new_slide("Where the 14.05.2026 report ended",
              "Last semester: VLM goal generation + memory-augmented mapless TD3 in ROS-Gazebo. 85 % SR with Moondream, "
              "APF baseline 42 %, but only 33 % in the six-room layout, and all in hand-built rooms. These limitations define this semester.")
image(s, FIG + "may_pipeline.png", 0.6, 1.55, 7.4, 3.4)
caption(s, 0.6, 4.95, 7.4, "Spring 2026: VLM goal generation + JSON semantic memory + mapless TD3 controller (Pioneer 3-DX, ROS–Gazebo)")
stat(s, 0.6, 5.35, 2.4, "85 %", "SR, Moondream + TD3")
stat(s, 3.1, 5.35, 2.4, "42 %", "SR, APF baseline")
stat(s, 5.6, 5.35, 2.4, "33 %", "SR, six-room layout", color=ORANGE)
card(s, 8.4, 1.55, 4.4, 1.55, "Limitation 1: simulation only", "hand-built Gazebo rooms; no comparison with the literature's benchmark", fill=TINT_O, headc=ORANGE)
card(s, 8.4, 3.25, 4.4, 1.55, "Limitation 2: little diversity", "trained in one 5×5 m room; out-of-distribution failure in multi-room layouts", fill=TINT_O, headc=ORANGE)
card(s, 8.4, 4.95, 4.4, 1.7, "This semester", "move to the standard benchmark: 36 real HM3D houses, official ObjectNav episodes, state-of-the-art VLM agents", fill=TINT_T, headc=TEAL)

# ---------------------------------------------------------------- problem
s = new_slide("Problem: all published numbers are kinematic",
              "VLFM, ApexNav, WMNav and others are all evaluated in Habitat. Habitat's agent teleports 0.25 m along a navmesh, never "
              "touches anything, perceives exactly once per action. A real robot - and Gazebo - does not work this way.")
rows = [["Aspect", "Habitat (benchmark)", "Gazebo + ROS 2 (physics)"],
        ["Body", "point on a navmesh", "rigid cylinder or TurtleBot 4"],
        ["Action", "instant 0.25 m / 30° step", "velocity control over time"],
        ["Blocked move", "slides, or no motion", "defined by the executor"],
        ["Height and steps", "follows mesh, climbs 0.2 m", "held at floor / climbs 1.5 cm"],
        ["Rendering", "Habitat-Sim renderer", "OGRE 2, unlit scan, darker"],
        ["Time and sensing", "one frame per action", "continuous; camera at 4 Hz"]]
table(s, 0.6, 1.6, 7.6, rows, [2.1, 2.75, 2.75], size=14, rowh=0.55)
image(s, FIG + "cylinder.jpg", 8.6, 1.6, 4.2, 2.35)
image(s, FIG + "turtlebot.jpg", 8.6, 4.05, 4.2, 2.35)
caption(s, 8.6, 6.4, 4.2, "HabitatBot cylinder and TurtleBot 4 in an HM3D house (Gazebo)")
text(s, 0.6, 5.65, 7.6, 1.0, [[("Question: ", {"bold": True, "color": ORANGE}),
     ("how much of a VLM navigator's success survives when the same agent, on the same episodes, must move a body?", {})]], size=16)

# ---------------------------------------------------------------- aim & RQs
s = new_slide("Aim and research questions",
              "Aim: measure and explain the Habitat-to-physics transfer of zero-shot VLM ObjectNav agents, and turn the findings into an evaluation protocol.")
card(s, 0.6, 1.55, 12.1, 1.05, "Aim",
     "Measure and explain how the success of zero-shot vision–language ObjectNav agents changes from Habitat to a physics simulator (Gazebo + ROS 2), and derive an evaluation protocol for physics-grounded results.",
     fill=TINT, size=15)
rq = [("RQ1", "How much of SR and SPL measured in Habitat survives when the agent runs unmodified in Gazebo on identical HM3D episodes?"),
      ("RQ2", "Which factors explain the difference: executor, perception cadence, front end, rendering, collision model, pose, variance?"),
      ("RQ3", "Do the findings generalise to other agents (VLFM, ASCENT) and to a wheeled TurtleBot 4?"),
      ("RQ4", "What must a physics-grounded evaluation report to be comparable with kinematic benchmark numbers?")]
for k, (a, b) in enumerate(rq):
    y = 2.85 + k * 0.95
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), Inches(y), Inches(0.75), Inches(0.75))
    circ.fill.solid(); circ.fill.fore_color.rgb = NAVY; circ.line.fill.background()
    text(s, 0.7, y + 0.18, 0.75, 0.4, [(a, {"bold": True, "size": 14, "color": WHITE, "align": PP_ALIGN.CENTER})])
    text(s, 1.65, y + 0.1, 11.0, 0.7, [(b, {"size": 17})])

# ---------------------------------------------------------------- hypotheses & objectives
s = new_slide("Hypotheses and objectives",
              "Hypotheses were fixed before the 200-episode runs; verdicts come in the results section.")
text(s, 0.6, 1.5, 5.9, 0.4, [("Hypotheses", {"bold": True, "size": 18, "color": TITLE})])
hyps = [("H1", "Physical interaction (contacts, wedging, collision volume) is the main source of the gap"),
        ("H2", "Rendering differences cause false-positive stops"),
        ("H3", "The executor (what a blocked forward means) is a hidden variable larger than the CI"),
        ("H4", "A wheeled body loses mainly where geometry exceeds its climbing ability")]
for k, (a, b) in enumerate(hyps):
    card(s, 0.6, 2.0 + k * 1.15, 5.9, 1.0, a, b, size=14, headsize=15)
text(s, 6.9, 1.5, 5.9, 0.4, [("Objectives", {"bold": True, "size": 18, "color": TITLE})])
objs = ["Reproduce WMNav in Habitat with a local VLM",
        "Build a Habitat→Gazebo benchmark: scene converter, Habitat-equivalent robot, metric-matched evaluator, Habitat ROS server",
        "Decompose the gap for ApexNav with paired, repeated runs on 200 episodes / 36 scenes",
        "Repeat with VLFM, ASCENT and a TurtleBot 4",
        "Write the journal manuscript (RA-L / IROS 2027)",
        "Derive the next RL step of the dissertation"]
text(s, 6.9, 2.0, 5.9, 4.6, [(o, {"bullet": True}) for o in objs], size=16, space=8)

# ---------------------------------------------------------------- literature review
s = new_slide("Literature review: towards zero-shot VLM agents",
              "About 75 references in the report. Key point: strong zero-shot agents exist, real-robot evidence is small (6-190 trials), and nobody evaluated them under physics on their own benchmark episodes.")
stages = [("Classical / learned modular", "frontier exploration, SemExp, PONI; closed-set detectors", "2017–22"),
          ("End-to-end RL / IL", "DD-PPO, Habitat-Web, PIRLNav; trained categories only", "2020–23"),
          ("Mapless DRL control", "TD3 (Fujimoto), Cimurs et al.; our ICECCO + MDPI work", "2018–26"),
          ("Zero-shot VLM agents", "CoW, ZSON, ESC, VLFM, WMNav, ApexNav, ASCENT", "2022–26")]
for k, (h, b, yr) in enumerate(stages):
    x = 0.6 + k * 3.1
    card(s, x, 1.6, 2.9, 2.0, h, [b, (yr, {"size": 13, "italic": True, "color": MUTED})], size=14, headsize=16,
         fill=TINT if k != 3 else TINT_T, headc=TITLE if k != 3 else TEAL)
    if k < 3:
        ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.92), Inches(2.45), Inches(0.17), Inches(0.3))
        ar.fill.solid(); ar.fill.fore_color.rgb = GOLD; ar.line.fill.background()
rows = [["Evidence about transfer", "Finding"],
        ["Kadian et al. 2020 (PointNav)", "wall sliding off: sim–real correlation 0.18 → 0.84"],
        ["Gervet et al. 2023 (ObjectNav)", "end-to-end 77 % → 23 % on a real robot; modular agents hold"],
        ["ROS-X-Habitat 2022", "physics in Habitat: SPL 0.495 → 0.455; scans in Gazebo “not practical”"],
        ["VLFM, ApexNav, AECNav, SysNav", "real-robot trials: 6 to 190 per paper"],
        ["Evaluation practice", "repeats, CIs and latency rarely reported"]]
table(s, 0.6, 3.85, 12.1, rows, [4.2, 7.9], size=14, rowh=0.46)

# ---------------------------------------------------------------- research gap
s = new_slide("Research gap",
              "Three gaps that this semester's work addresses.")
gaps = [("1", "No physics evaluation on the benchmark's own episodes",
         "No VLM ObjectNav agent was evaluated under physics on the episodes of its Habitat benchmark with the same metrics."),
        ("2", "No causal decomposition",
         "No study separated execution, perception timing, rendering, collision, pose and body with controlled, paired experiments."),
        ("3", "Weak evaluation practice",
         "No repeats, no paired statistics, and no stated contract for executing discrete actions on a body.")]
for k, (n, h, b) in enumerate(gaps):
    x = 0.6 + k * 4.1
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 1.55), Inches(1.7), Inches(0.9), Inches(0.9))
    circ.fill.solid(); circ.fill.fore_color.rgb = ORANGE; circ.line.fill.background()
    text(s, x + 1.55, 1.87, 0.9, 0.6, [(n, {"bold": True, "size": 26, "color": WHITE, "align": PP_ALIGN.CENTER})])
    card(s, x, 2.85, 3.9, 2.6, h, b, size=15, headsize=17)
text(s, 0.6, 5.75, 12.1, 0.8, [[("This work: ", {"bold": True, "color": TEAL}),
     ("the same agent processes in Habitat and in Gazebo, on identical HM3D episodes, with one change per condition and paired statistics.", {})]], size=17)

# ---------------------------------------------------------------- methodology overview
s = new_slide("Methodology: one agent process, two worlds",
              "The planner binary and perception servers are identical; only the world, body and the node in Habitat's role change. "
              "Relevance to CS: distributed real-time ROS 2 software, deep VLM perception, experimental methodology for non-deterministic programs.")
image(s, FIG + "fig1_overview_print.png", 0.5, 1.5, 6.6, 5.3)
items = [("Design: ", {"bold": True, "color": TITLE}), ("controlled sim-to-sim experiment; everything the agent chooses is held fixed", {})]
text(s, 7.4, 1.6, 5.4, 5.2, [
    items,
    [("Scenes: ", {"bold": True, "color": TITLE}), ("36 HM3D v0.2 houses converted to Gazebo Harmonic (textured visual mesh, decimated collision mesh)", {})],
    [("Robots: ", {"bold": True, "color": TITLE}), ("HabitatBot cylinder r = 0.18 m with Habitat's camera; TurtleBot 4 under gravity", {})],
    [("Interface: ", {"bold": True, "color": TITLE}), ("one ROS 2 topic contract; evaluator with Habitat-identical geodesic success and SPL", {})],
    [("Relevance to CS: ", {"bold": True, "color": ORANGE}), ("deep vision–language models, asynchronous distributed software, benchmark design and statistics for stochastic programs", {})],
], size=16, space=10)

# ---------------------------------------------------------------- agents
s = new_slide("Three state-of-the-art zero-shot agents",
              "All three share a modular pipeline: obstacle map + frontiers, BLIP-2 value map, goal selector, local planner emitting discrete actions.")
image(s, FIG + "fig14_architecture_print.png", 0.5, 1.5, 6.3, 5.2)
card(s, 7.1, 1.55, 5.7, 1.45, "ApexNav (RA-L 2025)", "adaptive exploration, target-centric fusion with per-label confidence; official ROS 2 release, planner unmodified", size=14)
card(s, 7.1, 3.1, 5.7, 1.45, "VLFM (ICRA 2024)", "BLIP-2 value map on frontiers; learned PointNav policy drives the robot", size=14)
card(s, 7.1, 4.65, 5.7, 1.45, "ASCENT (RA-L 2026)", "one map per floor, stair climbing; Qwen2.5-7B (4-bit) chooses among the best frontiers", size=14)
caption(s, 7.1, 6.2, 5.7, "Shared perception servers: GroundingDINO, YOLOv7, MobileSAM, BLIP-2 (ASCENT: D-FINE, RAM++)")

# ---------------------------------------------------------------- executor
s = new_slide("The executor: discrete actions on a body",
              "Contact-abort wedges after one grazing contact. Final contract: progress-based blocking, return to pre-action pose, attitude/height hold, navmesh height following.")
image(s, FIG + "fig3_executor_print.png", 0.5, 1.5, 6.1, 5.3)
text(s, 6.9, 1.55, 5.9, 0.5, [("Naive: contact-abort", {"bold": True, "size": 18, "color": ORANGE})])
text(s, 6.9, 2.05, 5.9, 1.3, ["Abort the move when the contact sensor fires. After one grazing contact the body rests 1–2 cm from a wall and every later forward is vetoed: the episode wedges."], size=15)
text(s, 6.9, 3.35, 5.9, 0.5, [("Final executor contract", {"bold": True, "size": 18, "color": TEAL})])
text(s, 6.9, 3.85, 5.9, 2.9, [
    ("(i) blocked = contact and < 5 mm progress in 0.15 s", {"bullet": True}),
    ("(ii) a blocked move returns to the pre-action pose (Habitat: “changes nothing”)", {"bullet": True}),
    ("(iii) roll, pitch and height held by velocity control", {"bullet": True}),
    ("(iv) height follows the navmesh floor under and ahead of the body", {"bullet": True})], size=15, space=6)

# ---------------------------------------------------------------- conditions
s = new_slide("Experimental conditions: one change at a time",
              "Each condition changes one thing relative to its parent, so the gap decomposes step by step.")
rows = [["Code", "What changes"],
        ["C0", "Habitat, ApexNav's own evaluation, sliding off (published setting)"],
        ["H-ROS (-sync)", "Habitat via our Habitat ROS server with the agent's ROS perception node"],
        ["contact-abort", "Gazebo with the naive executor"],
        ["C2", "Gazebo, final executor, ground-truth pose, camera stream 4 Hz"],
        ["C2 + exposure / C2-hr", "RGB scaled by renderer gain 1.65 / Habitat-Sim pixels at the robot's pose"],
        ["C2-ps (-sync)", "one observation released per executed action"],
        ["C3", "SLAM Toolbox pose from the lidar"],
        ["C4-ps", "C2-ps on the wheeled TurtleBot 4 under gravity"],
        ["R", "renderer comparison at 240 identical poses"]]
table(s, 0.6, 1.55, 12.1, rows, [3.0, 9.1], size=15, rowh=0.5)

# ---------------------------------------------------------------- data collection
s = new_slide("Data collection",
              "32 full repeats of the frozen subset = 6,400 episodes, plus reference-scene and ablation runs. Validity rules fixed before the subset runs.")
vals = [("36", "HM3D v0.2 houses"), ("200", "frozen paired episodes"), ("6,400", "evaluated episodes (32 repeats)"),
        ("≈260 h", "simulator time"), ("3", "agents"), ("2", "robot bodies")]
for k, (v, l) in enumerate(vals):
    stat(s, 0.5 + k * 2.1, 1.6, 2.0, v, l, color=TITLE if k % 2 == 0 else ORANGE, size=34)
card(s, 0.6, 3.45, 3.9, 3.2, "Episodes", ["ObjectNav v2 episodes, stratified: 3–8 per scene, 33–34 per category", "identical start poses, goal view points and geodesic lengths in both simulators", "geodesic metric verified 200/200 against habitat-lab"], size=14)
card(s, 4.7, 3.45, 3.9, 3.2, "Per-episode records", ["actions with execution, perception and planning times", "contacts, blocked moves, floor-height changes", "SR, SPL, Soft-SPL, distance to goal, planner final state"], size=14)
card(s, 8.8, 3.45, 3.9, 3.2, "Validity and infrastructure", ["frozen streams, perception stalls, planner deadlocks detected per episode", "quarantine and rerun under rules fixed in advance", "RTX 4090, two simulators in lockstep, systemd units with resume"], size=14)

# ---------------------------------------------------------------- data analysis
s = new_slide("Data analysis",
              "All statistics paired on identical episodes. Gazebo is non-deterministic: repeats agree on 80-81 % of episodes, so repeats are part of the protocol.")
card(s, 0.6, 1.55, 5.9, 1.4, "Metrics", "SR, SPL, Soft-SPL, distance to goal; contacts and blocked forwards per episode; wedges; outcome classes (success, false-positive stop, stuck, step budget)", size=14)
card(s, 0.6, 3.1, 5.9, 1.2, "Repeats", "2–3 repeats per main condition, mean ± sd; pairwise outcome-agreement matrices", size=14)
card(s, 0.6, 4.45, 5.9, 1.2, "Paired tests", "exact McNemar on success, Wilcoxon signed-rank on SPL", size=14)
card(s, 0.6, 5.8, 5.9, 0.95, "Uncertainty", "95 % bootstrap CIs (2,000 resamples) of paired differences", size=14)
image(s, FIG + "fig6_agreement_print.png", 6.8, 1.6, 6.0, 3.2)
caption(s, 6.8, 4.8, 6.0, "Run-to-run agreement between repeats (from the paper's supplement)")
text(s, 6.8, 5.25, 6.0, 1.5, [[("Why it matters: ", {"bold": True, "color": ORANGE}),
     ("a single Gazebo run flips about one episode in five, yet three repeats pin the mean to 1–2 points.", {})]], size=15)

# ---------------------------------------------------------------- WMNav reproduction
s = new_slide("Preliminary step: reproducing WMNav in Habitat",
              "Started the semester by reproducing WMNav (IROS 2025) with a local Qwen2.5-VL-3B via vLLM; 649 of 1000 episodes: SR 48.7 vs 72.2 published. "
              "Gemini reference blocked by API spending cap. Decision on 19 Sep: focus on the physics-transfer study; WMNav is follow-up.")
stat(s, 0.7, 1.8, 3.0, "48.7 %", "SR, Qwen2.5-VL-3B (local)", color=ORANGE)
stat(s, 3.9, 1.8, 3.0, "72.2 %", "SR published (commercial VLM)")
stat(s, 0.7, 3.5, 3.0, "649", "of 1000 episodes run")
stat(s, 3.9, 3.5, 3.0, "≈20 s", "per step, 3 VLM calls")
text(s, 0.7, 5.2, 6.3, 1.5, [
    ("186 false-positive stops, 147 step-budget failures", {"bullet": True}),
    ("JSON-guided decoding removed action-parse failures", {"bullet": True}),
    ("Lesson: a 3B VLM is too weak for WMNav's prompts; physics transfer is the more fundamental question", {"bullet": True})], size=15)
image(s, FIG + "frame_birdseye_00861_ep14.jpg", 7.3, 1.6, 5.5, 4.2)
caption(s, 7.3, 5.85, 5.5, "Scene 00861 (HM3D), the development scene, here in Gazebo")

# ---------------------------------------------------------------- result decomposition
s = new_slide("Result 1: most of the gap is protocol, not physics",
              "Naive port loses 23.0 points. Final executor recovers 10.5. One observation per action recovers 8.7 more; remaining 3.8 is not significant. "
              "Rendering: no measurable effect. SLAM pose: −12.5.")
image(s, FIG + "fig13_decomposition_print.png", 0.4, 1.5, 7.6, 5.0)
caption(s, 0.4, 6.45, 7.6, "Success rate on 200 paired episodes; arrows = one change each; right: paired ΔSR vs Habitat, 95 % CI")
stat(s, 8.3, 1.6, 2.2, "−23.0", "naive port (contact-abort)", color=ORANGE)
stat(s, 10.6, 1.6, 2.2, "+10.5", "final executor", color=TEAL)
stat(s, 8.3, 3.25, 2.2, "+8.7", "1 observation / action", color=TEAL)
stat(s, 10.6, 3.25, 2.2, "−3.8", "remaining, n.s.", color=TITLE)
text(s, 8.3, 5.0, 4.5, 1.6, [
    ("Habitat C0: 76.5 % → Gazebo C2: 64.0 ± 1.0 % (p < 0.001 in every repeat)", {"bullet": True}),
    ("C2-ps: 72.7 ± 2.0 %; neither change touches planner or models", {"bullet": True})], size=15)

# ---------------------------------------------------------------- anatomy
s = new_slide("Result 2: the residual is false-positive stops",
              "Relative to Habitat's 47 failures each C2 repeat adds ~25; FP stops rise from 24 to 43-48. More than half of the Habitat-only successes have zero contacts.")
image(s, FIG + "fig15_outcomes_print.png", 0.4, 1.5, 7.4, 3.9)
caption(s, 0.4, 5.4, 7.4, "Outcome of all 200 episodes: Habitat C0, three Gazebo C2 repeats (4 Hz), three C2-ps repeats (1 frame/action)")
text(s, 8.1, 1.6, 4.7, 5.0, [
    ("False-positive stops: 24 → 43–48 (C2) → 37–39 (C2-ps)", {"bullet": True}),
    ("Most excess failures have no contact at all: the agent stops in front of an object it takes for the target", {"bullet": True}),
    ("Gazebo FP stops lie farther from the goal: median 5.4 m vs 2.3 m", {"bullet": True}),
    ("Every category loses; Gazebo below Habitat on 28 of 36 scenes", {"bullet": True}),
    ("The development scene 00861 is one of 5 where Gazebo wins: single-scene results can have the wrong sign", {"bullet": True, "color": ORANGE})],
    size=15, space=8)

# ---------------------------------------------------------------- rendering
s = new_slide("Result 3: rendering is not the cause",
              "Images differ (gain 1.65; YOLO labels agree on 52 % of poses), but exposure matching (+1.2) and Habitat pixels (−1.5) are both within noise. H2 rejected.")
image(s, FIG + "fig8_renderer_print.png", 0.4, 1.5, 12.5, 3.3)
caption(s, 0.4, 4.8, 12.5, "240 identical poses: BLIP-2 ITM scores raw and brightness-matched, YOLOv7 label-set agreement, example pose pairs")
card(s, 0.6, 5.25, 4.0, 1.45, "Images differ", "Gazebo darker by ×1.65; SSIM 0.65 → 0.86 after matching", size=14)
card(s, 4.75, 5.25, 4.0, 1.45, "Detector differs", "YOLOv7 label sets identical on only 52 % of poses", size=14)
card(s, 8.9, 5.25, 3.9, 1.45, "Outcomes do not", "exposure match +1.2, Habitat pixels −1.5: both n.s.", fill=TINT_T, headc=TEAL, size=14)

# ---------------------------------------------------------------- cadence & front end
s = new_slide("Result 4: when the agent perceives matters",
              "At 4 Hz ApexNav fuses ~5 detections per action, some mid-motion; Habitat gives exactly one. "
              "The ROS perception front end costs 8.0 points even inside Habitat; with the same front end Gazebo is level with Habitat.")
image(s, FIG + "fig16_episode_print.png", 0.4, 1.5, 6.4, 4.9)
caption(s, 0.4, 6.4, 6.4, "Scene 00829: all three C2 repeats stop at a sofa ~6 m from the toilet; Habitat and C2-ps reach it")
card(s, 7.1, 1.55, 5.7, 1.7, "Perception cadence (+8.7 points)",
     "4 Hz stream → ~5 fused detections per action, several mid-motion. One observation per action lowers FP stops, wedges and stuck verdicts.", size=14)
card(s, 7.1, 3.4, 5.7, 1.7, "Perception front end (−8.0 in Habitat)",
     "ApexNav's real-robot ROS node delivers detections and ITM score separately; run inside Habitat (H-ROS) it costs 8.0 points.", size=14)
card(s, 7.1, 5.25, 5.7, 1.45, "Same front end in both worlds",
     "Gazebo C2-ps vs H-ROS: +4.2 points, not significant: physics costs this agent nothing measurable", fill=TINT_T, headc=TEAL, size=14)

# ---------------------------------------------------------------- agents & body
s = new_slide("Result 5: other agents and a wheeled body",
              "VLFM +3.5, ASCENT −0.5 (both n.s.). TurtleBot 4: −11.8 overall, −37.0 on the 27 episodes whose shortest path has a step it cannot climb.")
image(s, FIG + "fig17_agents_print.png", 0.4, 1.5, 7.4, 4.5)
caption(s, 0.4, 6.0, 7.4, "Paired ΔSR with 95 % CIs: agents (Gazebo C2-ps − Habitat ROS server); body (TurtleBot 4 − cylinder)")
rows = [["", "Habitat / ref.", "Gazebo / test", "ΔSR"],
        ["ApexNav", "68.5", "72.7", "+4.2"],
        ["VLFM", "63.5", "67.0", "+3.5"],
        ["ASCENT", "68.0", "67.5", "−0.5"],
        ["TurtleBot 4, all 200", "72.7", "60.8", ("−11.8", ORANGE)],
        ["drivable path (173)", "73.8", "65.9", ("−7.9", ORANGE)],
        ["step on path (27)", "65.4", "28.4", ("−37.0", ORANGE)]]
table(s, 8.0, 1.6, 4.8, rows, [1.9, 1.0, 1.0, 0.9], size=13, rowh=0.48)
text(s, 8.0, 5.1, 4.8, 1.6, [
    ("thresholds, raised floors and stairs block the Create 3 base", {"bullet": True}),
    ("a refused turn is repeated instead of reversed: an agent property a cylinder hides", {"bullet": True})], size=14)

# ---------------------------------------------------------------- hypotheses verdict
s = new_slide("Hypotheses: verdicts",
              "H1 and H2 rejected; H3 and H4 supported.")
rows = [["Hypothesis", "Verdict", "Evidence"],
        ["H1 Physical interaction is the main source of the gap", ("rejected", ORANGE), "executor + cadence matched: −3.8 points, n.s.; most excess failures contact-free"],
        ["H2 Rendering causes false-positive stops", ("rejected", ORANGE), "exposure match +1.2, Habitat pixels −1.5: both within noise"],
        ["H3 The executor is a hidden variable", ("supported", TEAL), "53.5 vs 64.0 % (subset); 53.6 vs 92.9 % (reference scene)"],
        ["H4 Wheeled body loses where geometry exceeds climbing", ("supported", TEAL), "−37.0 points on step episodes vs −7.9 on drivable ones"]]
table(s, 0.6, 1.6, 12.1, rows, [4.6, 1.6, 5.9], size=15, rowh=0.85)
text(s, 0.6, 6.0, 12.1, 0.7, [[("Take-away: ", {"bold": True, "color": TITLE}),
     ("the physics simulator exposed grounding and deployment properties (executor, cadence, front end) that a real robot also has.", {})]], size=16)

# ---------------------------------------------------------------- demos (video)
def demo(title, vid, poster, cap, notes):
    s = new_slide(title, notes)
    iw, ih = Image.open(poster).size
    H = 4.75; W = H * iw / ih
    x = (13.333 - W) / 2
    try:
        s.shapes.add_movie(vid, Inches(x), Inches(1.5), Inches(W), Inches(H), poster_frame_image=poster, mime_type="video/mp4")
    except Exception as e:  # fall back to the still frame
        print("movie failed", e)
        image(s, poster, x, 1.5, W, H)
    caption(s, x, 6.35, W, cap)


demo("Demonstration 1: ApexNav in an HM3D house", VID + "birdseye_00861_ep14.mp4", FIG + "frame_birdseye_00861_ep14.jpg",
     "Bird's-eye view, scene 00861, episode 14 (find a plant); inset: robot camera. Click to play.",
     "Video embedded: ApexNav driving the HabitatBot cylinder in an HM3D scan converted to Gazebo.")
demo("Demonstration 2: TurtleBot 4 with camera mast", VID + "physics_tb4_chair.mp4", FIG + "frame_physics_tb4_chair.jpg",
     "Condition C4-ps, scene 00861, find a chair; chase camera with live robot-camera inset. Click to play.",
     "Video embedded: wheeled TurtleBot 4 under gravity; same camera height as the cylinder.")

# ---------------------------------------------------------------- publications
s = new_slide("Publications and publication attempts",
              "Published: ICECCO 2026 (IEEE Xplore, 24 Apr 2026). Submitted: MDPI journal (reported in May). This semester: Paper 1 manuscript complete, submission to RA-L/IROS before 1 March 2027.")
image(s, FIG + "pub_icecco.png", 0.5, 1.55, 4.0, 2.6)
card(s, 0.5, 4.3, 4.0, 2.4, "Published (IEEE, ICECCO 2026)", ["Autonomous mobile robot navigation in multi-room environments using TD3", ("DOI 10.1109/ICECCO67619.2026.11488749", {"size": 12, "color": MUTED})], size=14, headsize=15)
image(s, FIG + "pub_mdpi.png", 4.7, 1.55, 4.0, 2.6)
card(s, 4.7, 4.3, 4.0, 2.4, "Submitted (MDPI journal)", ["Semantically guided navigation via VLM-based goal generation and memory-augmented mapless TD3 control"], size=14, headsize=15)
image(s, FIG + "paper1_p1.png", 8.9, 1.55, 4.0, 2.6)
card(s, 8.9, 4.3, 4.0, 2.4, "This semester: Paper 1", ["Does It Survive Physics? 8 pp + supplement, first author", ("target: IEEE RA-L + IROS 2027, submit before 1 Mar 2027", {"size": 13, "color": TEAL, "bold": True})], fill=TINT_T, headc=TEAL, size=14, headsize=15)

# ---------------------------------------------------------------- my contribution + dissertation progress
s = new_slide("Dissertation progress",
              "Three of five research chapters exist as papers. Chapter 6 returns to deep RL, the core of the dissertation title.")
rows = [["Ch.", "Content", "Source", "Status"],
        ["1", "Introduction", "all reports", "outline"],
        ["2", "Literature review", "reports + this report", "drafted (~75 refs)"],
        ["3", "Mapless TD3 navigation, multi-room", "ICECCO 2026", ("published", TEAL)],
        ["4", "VLM goal generation + memory-augmented TD3", "MDPI manuscript", ("submitted", TEAL)],
        ["5", "Physics-grounded evaluation (Habitat→Gazebo)", "RA-L manuscript", ("complete", TEAL)],
        ["6", "Learning when to think: RL query timing", "Paper 2 plan", ("designed", ORANGE)],
        ["7", "Conclusions", "—", "not started"]]
table(s, 0.6, 1.6, 7.6, rows, [0.6, 3.6, 1.9, 1.5], size=14, rowh=0.55)
text(s, 8.5, 1.55, 4.3, 0.45, [("My role in Paper 1", {"bold": True, "size": 17, "color": TITLE})])
text(s, 8.5, 2.05, 4.3, 4.7, [
    ("design of the transfer study and decomposition", {"bullet": True}),
    ("scene converter, robots, bridge, evaluator, executor contract, Habitat ROS server, VLFM/ASCENT wrappers", {"bullet": True}),
    ("6,400 evaluated episodes, ≈260 h of simulation", {"bullet": True}),
    ("statistics, figures, number audit, manuscript; restructured after a 15-remark review (9 Nov)", {"bullet": True})], size=14, space=6)

# ---------------------------------------------------------------- internship
s = new_slide("Internship results",
              "TO BE COMPLETED BY THE STUDENT: host organisation, dates, host supervisor, tasks, results.")
card(s, 0.6, 1.6, 12.1, 2.2, "To be completed by the doctoral student",
     ["Host organisation and dates · supervisor at the host · tasks performed · results",
      "If the research internship took place at the SDU robotics laboratory: the benchmark development and the experiments of this report"],
     fill=TINT_O, headc=ORANGE, size=16)
image(s, FIG + "frame_physics_final.jpg", 4.3, 4.0, 4.7, 2.75)

# ---------------------------------------------------------------- further work (gantt)
s = new_slide("Further work: Gantt chart, all semesters",
              "Spring 2027: submit Paper 1; Paper 2 = RL gate deciding when to query the VLMs, trained in Habitat on cached perception and the measured latency model, "
              "evaluated in Gazebo with pedestrians (HuNavSim); real-robot validation; dissertation writing and defence.")
image(s, FIG + "gantt.png", 0.4, 1.45, 8.6, 5.35)
card(s, 9.2, 1.5, 3.6, 1.65, "Paper 1 → RA-L", "finalise authors, release code, submit before 1 Mar 2027", size=13, headsize=15)
card(s, 9.2, 3.25, 3.6, 1.85, "Paper 2: learning when to think", "DRL gate: continue / query / approach / stop; ICRA 2028", fill=TINT_T, headc=TEAL, size=13, headsize=15)
card(s, 9.2, 5.2, 3.6, 1.55, "Real robot + thesis", "validation on TurtleBot 4 / Pioneer; pre-defence June 2027", size=13, headsize=15)

# ---------------------------------------------------------------- risks
s = new_slide("Risks and mitigation", "Main risks for the final semester.")
rows = [["Risk", "Mitigation"],
        ["One GPU shared by simulators, perception and VLMs", "lockstep scheduling, cached perception for RL training, queues with resume"],
        ["Commercial VLM API cost (Gemini spending cap)", "local open models (Qwen2.5) served with vLLM"],
        ["Paper 1 rejected or major revision", "audited numbers, full supplement, released code; fallback ICRA 2028"],
        ["RL gate does not beat fixed cadences", "the pedestrian benchmark of Paper 2 stands on its own"],
        ["Access to a physical robot", "book laboratory time early; simulation results are self-contained"]]
table(s, 0.6, 1.6, 12.1, rows, [5.2, 6.9], size=15, rowh=0.7)

# ---------------------------------------------------------------- conclusion
s = new_slide("Conclusion",
              "Summary of the four answers and the link to the dissertation's DRL topic.")
concl = [("RQ1", "A naive Habitat→Gazebo port of ApexNav loses 23.0 success points on 200 paired episodes."),
         ("RQ2", "Executor (+10.5) and perception cadence (+8.7) explain most of it; the rest is the front end. Rendering: no effect; SLAM pose −12.5."),
         ("RQ3", "VLFM and ASCENT transfer without measurable loss; a TurtleBot 4 loses 11.8, mostly on steps (−37.0)."),
         ("RQ4", "Report the executor contract and cadence, run ≥ 3 repeats with paired tests, test rendering causally, use many scenes.")]
for k, (a, b) in enumerate(concl):
    y = 1.6 + k * 1.0
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), Inches(y), Inches(0.75), Inches(0.75))
    circ.fill.solid(); circ.fill.fore_color.rgb = NAVY; circ.line.fill.background()
    text(s, 0.7, y + 0.18, 0.75, 0.4, [(a, {"bold": True, "size": 14, "color": WHITE, "align": PP_ALIGN.CENTER})])
    text(s, 1.65, y + 0.08, 11.0, 0.85, [(b, {"size": 17})])
card(s, 0.6, 5.7, 12.1, 1.0, "Next: back to deep reinforcement learning",
     "When the robot perceives is a control variable worth 8.7 points: Paper 2 learns it with an RL policy.", fill=TINT_T, headc=TEAL, size=15)

# ---------------------------------------------------------------- references (template slide 4 + continuation)
refs = [
    "Batra, D., Gokaslan, A., Kembhavi, A., et al. (2020). ObjectNav revisited: On evaluation of embodied agents navigating to objects. arXiv:2006.13171.",
    "Cimurs, R., Suh, I. H., & Lee, J. H. (2022). Goal-driven autonomous exploration through deep reinforcement learning. IEEE Robotics and Automation Letters, 7(2), 730–737.",
    "Fujimoto, S., van Hoof, H., & Meger, D. (2018). Addressing function approximation error in actor-critic methods. In Proc. ICML (pp. 1587–1596).",
    "Gervet, T., Chintala, S., Batra, D., Malik, J., & Chaplot, D. S. (2023). Navigating to objects in the real world. Science Robotics, 8(79).",
    "Gong, Z., Li, R., Hu, T., et al. (2026). Stairway to success: An online floor-aware zero-shot object-goal navigation framework via LLM-driven coarse-to-fine exploration (ASCENT). IEEE Robotics and Automation Letters.",
    "Kadian, A., Truong, J., Gokaslan, A., et al. (2020). Sim2Real predictivity: Does evaluation in simulation predict real-world performance? IEEE Robotics and Automation Letters, 5(4), 6670–6677.",
    "Koenig, N., & Howard, A. (2004). Design and use paradigms for Gazebo, an open-source multi-robot simulator. In Proc. IROS.",
    "Macenski, S., Foote, T., Gerkey, B., Lalancette, C., & Woodall, W. (2022). Robot Operating System 2: Design, architecture, and uses in the wild. Science Robotics, 7(66).",
]
refs2 = [
    "Nie, D., Guo, X., Duan, Y., Zhang, R., & Chen, L. (2025). WMNav: Integrating vision-language models into world models for object goal navigation. In Proc. IROS.",
    "Ramakrishnan, S. K., et al. (2021). Habitat-Matterport 3D dataset (HM3D): 1000 large-scale 3D environments for embodied AI. In NeurIPS Datasets and Benchmarks.",
    "Savva, M., et al. (2019). Habitat: A platform for embodied AI research. In Proc. ICCV.",
    "Yokoyama, N., Ha, S., Batra, D., Wang, J., & Bucher, B. (2024). VLFM: Vision-language frontier maps for zero-shot semantic navigation. In Proc. ICRA.",
    "Zhang, M., Du, Y., Wu, C., et al. (2025). ApexNav: An adaptive exploration strategy for zero-shot object navigation with target-centric semantic fusion. IEEE Robotics and Automation Letters, 10(11), 11530–11537.",
    "Chen, G., & Savva, M. (2022). ROS-X-Habitat: Bridging the ROS ecosystem with embodied AI. In Proc. CRV.",
    "Ayaulym, P., Baidaly, I., & Akhmetbek, Y. (2026). Autonomous mobile robot navigation in multi-room environments using twin delayed deep deterministic policy gradient (TD3). In 2026 18th ICECCO. IEEE. https://doi.org/10.1109/ICECCO67619.2026.11488749",
    "McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. Psychometrika, 12(2), 153–157.",
]
s_ref = tmpl[3]
for sh in s_ref.placeholders:
    if sh.placeholder_format.idx == 0:
        sh.text_frame.text = "References (APA)"
        for p_ in sh.text_frame.paragraphs:
            p_.alignment = PP_ALIGN.LEFT
            for r_ in p_.runs:
                r_.font.size = Pt(30); r_.font.bold = True; r_.font.color.rgb = TITLE; r_.font.name = "Cambria"
    if sh.placeholder_format.idx == 2:
        sh._element.getparent().remove(sh._element)
text(s_ref, 0.76, 1.55, 11.8, 5.2, [(r, {"size": 14}) for r in refs], space=7)
s_ref.notes_slide.notes_text_frame.text = "Full list of about 75 references (APA) is in the written report."
s_ref2 = new_slide("References (APA, continued)", "Continued.")
text(s_ref2, 0.76, 1.55, 11.8, 5.2, [(r, {"size": 14}) for r in refs2], space=7)

# ---------------------------------------------------------------- order: title, content..., refs, refs2, Q&A
sldIdLst = prs.slides._sldIdLst
ids = list(sldIdLst)
title_id, empty2, empty3, ref_id, qa_id = ids[:5]
new_ids = ids[5:]
ref2_id = new_ids[-1]
content_ids = new_ids[:-1]
for e in ids:
    sldIdLst.remove(e)
for e in [title_id] + content_ids + [ref_id, ref2_id, qa_id]:
    sldIdLst.append(e)
for e in (empty2, empty3):          # drop the two empty template slides
    prs.part.drop_rel(e.get(qn("r:id")))

prs.core_properties.title = "Progress report Fall 2026 - Habitat-to-Gazebo transfer study"
prs.core_properties.author = "Akhmetbek Yernar"
prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
