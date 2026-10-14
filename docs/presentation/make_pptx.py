#!/usr/bin/env python3
"""Simple PowerPoint deck of the project ("Does It Survive Physics?"), built from the paper's figures and numbers.
   python docs/presentation/make_pptx.py            (needs python-pptx and Pillow; any env)
Writes docs/presentation/Does_It_Survive_Physics_<date>.pptx. Numbers are those of docs/paper/tables (9 Oct 2026)."""
import os, sys
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
FIG = "docs/paper/latex/figures"; IMG = os.environ.get("IMGDIR", "docs/presentation/img")
DATE = "2026-10-14"; OUT = f"docs/presentation/Does_It_Survive_Physics_{DATE}.pptx"
NAVY, TEXT, GREY, LIGHT = RGBColor(0x14, 0x21, 0x3D), RGBColor(0x2E, 0x37, 0x45), RGBColor(0x6A, 0x71, 0x79), RGBColor(0xEE, 0xF1, 0xEE)
TEAL, RED, WHITE = RGBColor(0x1B, 0x7F, 0x6B), RGBColor(0xB4, 0x47, 0x2A), RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]; W, H = prs.slide_width, prs.slide_height; M = Inches(0.7)


def text(slide, x, y, w, h, runs, size=20, color=TEXT, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.1, wrap=True):
    """runs: a string, or a list of paragraphs; a paragraph is a string or a list of (text, {size, color, bold}) runs."""
    tb = slide.shapes.add_textbox(x, y, w, h); tf = tb.text_frame; tf.word_wrap = wrap; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align; p.line_spacing = spacing
        for t, st in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run(); r.text = t; f = r.font; f.name = FONT; f.size = Pt(st.get("size", size))
            f.bold = st.get("bold", bold); f.color.rgb = st.get("color", color)
    return tb


def title(slide, t, sub=None):
    text(slide, M, Inches(0.45), W - 2 * M, Inches(0.7), t, size=32, color=NAVY, bold=True)
    if sub: text(slide, M, Inches(1.15), W - 2 * M, Inches(0.7), sub, size=17, color=GREY)


def box(slide, x, y, w, h, fill=LIGHT):
    s = slide.shapes.add_shape(1, x, y, w, h); s.fill.solid(); s.fill.fore_color.rgb = fill; s.line.fill.background(); s.shadow.inherit = False
    return s


def picture(slide, path, x, y, w, h):
    """fit the image into the box, keep aspect, centre it"""
    iw, ih = Image.open(path).size; sc = min(w / iw, h / ih); pw, ph = int(iw * sc), int(ih * sc)
    return slide.shapes.add_picture(path, x + (w - pw) // 2, y + (h - ph) // 2, pw, ph)


def table(slide, x, y, w, rows, col_w, size=18, head_color=NAVY, row_h=Inches(0.5), colors=None, aligns=None):
    t = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, row_h * len(rows)).table
    for j, cw in enumerate(col_w): t.columns[j].width = int(w * cw)
    for i, row in enumerate(rows):
        t.rows[i].height = row_h
        for j, val in enumerate(row):
            c = t.cell(i, j); c.fill.solid(); c.fill.fore_color.rgb = WHITE if i else LIGHT
            c.margin_left = c.margin_right = Inches(0.08); c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame; tf.word_wrap = True; p = tf.paragraphs[0]; p.text = ""
            p.alignment = (aligns[j] if aligns else PP_ALIGN.LEFT)
            r = p.add_run(); r.text = val; f = r.font; f.name = FONT; f.size = Pt(size); f.bold = (i == 0)
            f.color.rgb = (head_color if i == 0 else (colors.get((i, j), TEXT) if colors else TEXT))
    return t


def footer(slide, n):
    text(slide, M, H - Inches(0.45), Inches(8), Inches(0.3), "Does It Survive Physics? · Habitat → Gazebo ObjectNav", size=11, color=GREY)
    text(slide, W - M - Inches(1), H - Inches(0.45), Inches(1), Inches(0.3), str(n), size=11, color=GREY, align=PP_ALIGN.RIGHT)


def notes(slide, t): slide.notes_slide.notes_text_frame.text = t


def big(slide, x, y, w, num, label, color=NAVY, numsize=48, labsize=18, fill=LIGHT, h=Inches(1.9)):
    box(slide, x, y, w, h, fill)
    text(slide, x + Inches(0.2), y + Inches(0.15), w - Inches(0.4), Inches(numsize * 1.2 / 72), num, size=numsize, color=color, bold=True)
    ly = Inches(0.25 + numsize * 1.25 / 72)
    text(slide, x + Inches(0.2), y + ly, w - Inches(0.4), h - ly - Inches(0.1), label, size=labsize, color=TEXT)


slides = []
def new():
    s = prs.slides.add_slide(BLANK); slides.append(s); return s

# 1 title ---------------------------------------------------------------------------------------------------------------------
s = new(); box(s, 0, 0, W, H, NAVY)
text(s, M, Inches(2.2), W - 2 * M, Inches(1.2), "Does It Survive Physics?", size=54, color=WHITE, bold=True)
text(s, M, Inches(3.4), W - 2 * M, Inches(1.0), "Moving vision-language navigation agents from Habitat to Gazebo", size=28, color=RGBColor(0xC9, 0xD3, 0xDF))
text(s, M, Inches(5.6), W - 2 * M, Inches(0.5), f"ObjectNav on HM3D · ApexNav, VLFM, ASCENT · cylinder robot and TurtleBot 4 · status {DATE}", size=16, color=RGBColor(0x9F, 0xB0, 0xC4))
notes(s, "A transfer study: the same navigation agents, the same houses and episodes, once in Habitat (no physics) and once in Gazebo (physics, a real robot body, a real-time perception loop).")

# 2 question -------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "Habitat has no physics", "Every published ObjectNav result comes from a simulator without physics")
cw = (W - 2 * M - Inches(0.4)) // 2; y0 = Inches(1.95); hh = Inches(3.5)
for k, (head, items, fill) in enumerate([("Habitat (kinematic)", ["robot teleports 0.25 m along a walkable mesh", "turns by exactly 30°", "perfect position, no noise", "never touches anything"], LIGHT),
                                         ("Gazebo / a real robot", ["a body with a collision volume", "a controller moves it over time", "walls, raised floors, stairs", "a live, real-time perception loop"], RGBColor(0xE3, 0xF1, 0xEC))]):
    x = M + k * (cw + Inches(0.4)); box(s, x, y0, cw, hh, fill)
    text(s, x + Inches(0.35), y0 + Inches(0.3), cw - Inches(0.7), Inches(0.6), head, size=26, color=NAVY, bold=True)
    text(s, x + Inches(0.35), y0 + Inches(1.0), cw - Inches(0.7), hh - Inches(1.1), ["•  " + i for i in items], size=20, spacing=1.25)
text(s, M, Inches(5.75), W - 2 * M, Inches(0.8), "Question: how much of the published success survives the move to physics — and why?", size=26, color=TEAL, bold=True)
footer(s, 2); notes(s, "Habitat is excellent for training and fast evaluation, but it abstracts away everything physical. Nobody had measured this for the new vision-language ObjectNav agents.")

# 3 setup ----------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "One agent, two worlds", "Same agent process, same perception models; the world and the body change")
picture(s, f"{FIG}/fig1_overview_print.png", M, Inches(1.75), W - 2 * M, Inches(4.6))
text(s, M, Inches(6.55), W - 2 * M, Inches(0.4), "36 HM3D houses · 200 frozen episodes with identical starts and goals · Habitat's exact success metric", size=16, color=GREY)
footer(s, 3); notes(s, "Left: what differs, the world and the body (a hovering cylinder or a wheeled TurtleBot 4). Middle: who plays Habitat's role: ApexNav's own evaluation script, our Habitat ROS server, or our Gazebo bridge and evaluator. Right: what is shared: the agent process (ApexNav, VLFM or ASCENT), the perception models, the houses and episodes, and a geodesic service so success is measured exactly as in Habitat.")

# 4 robots ---------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "Two robot bodies", "Both carry the same camera at 0.88 m; inset: the robot's own view")
cw = (W - 2 * M - Inches(0.4)) // 2
for k, (img, cap) in enumerate([(f"{IMG}/cylinder.jpg", "Cylinder: Habitat's agent shape with a collision volume (main experiments)"),
                                (f"{IMG}/turtlebot.jpg", "TurtleBot 4: wheels, gravity, cliff sensors, camera mast")]):
    x = M + k * (cw + Inches(0.4)); picture(s, img, x, Inches(1.85), cw, Inches(4.2))
    text(s, x, Inches(6.15), cw, Inches(0.7), cap, size=18, color=TEXT)
footer(s, 4); notes(s, "The cylinder is deliberately Habitat's agent shape, so the main experiments isolate collisions and timing. The TurtleBot 4 adds what a real robot has: wheels that can slip, gravity, a body that can tip, and no way to climb steps higher than about 1.5 cm. Inset: the robot's own camera.")

# 5 main result ----------------------------------------------------------------------------------------------------------------
s = new(); title(s, "The 23-point gap has three parts", "None of them is physics or rendering")
picture(s, f"{FIG}/fig13_decomposition_print.png", M, Inches(1.75), Inches(7.2), Inches(4.55))
rows = [["points", "what changes"], ["−23.0", "naive port: 53.5 % vs Habitat's 76.5 %"], ["+10.5", "executor contract"], ["+8.7", "one image per action"],
        ["3.8", "left over: not significant, not physics"], ["≈ 0", "rendering: no measurable effect"], ["−12.5", "more if position comes from SLAM"]]
table(s, Inches(8.2), Inches(1.85), Inches(4.45), rows, [0.27, 0.73], size=17, row_h=Inches(0.58),
      colors={(1, 0): RED, (2, 0): TEAL, (3, 0): TEAL, (6, 0): RED}, aligns=[PP_ALIGN.RIGHT, PP_ALIGN.LEFT])
text(s, M, Inches(6.4), W - 2 * M, Inches(0.4), "Success rate on 200 episodes in 36 houses; key conditions repeated three times; paired 95 % confidence intervals on the right of the chart.", size=14, color=GREY)
footer(s, 5); notes(s, "Each arrow is one change with its paired effect. The naive port loses 23 points; the executor contract wins back 10.5; one image per action wins back 8.7. The 3.8 that remain are not significant, and the second row is consistent with them: ApexNav's ROS software already costs 7.5 points inside Habitat. Rendering changes nothing measurable; estimated position from SLAM costs another 12.5.")

# 6 executor -------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "Finding 1: what “blocked” means", "In Habitat a blocked step simply does not happen; a naive physical robot stops at every touch and gets wedged")
picture(s, f"{FIG}/fig3_executor_print.png", M, Inches(1.95), W - 2 * M, Inches(3.4))
big(s, M, Inches(5.35), Inches(3.8), "53.5 → 64.0 %", "with Habitat's blocked-move rule (+10.5)", color=TEAL, numsize=28, labsize=16, h=Inches(1.45))
big(s, M + Inches(4.1), Inches(5.35), Inches(3.8), "27 % → 9 %", "episodes where the robot wedges", color=TEAL, numsize=28, labsize=16, h=Inches(1.45))
text(s, M + Inches(8.3), Inches(5.55), W - 2 * M - Inches(8.3), Inches(1.3), "Contract: a blocked move returns the robot to where it was; the body follows the floor height.", size=17, color=TEXT)
footer(s, 6); notes(s, "With contact-abort, one grazing contact leaves the body 1–2 cm from a wall, the sensor keeps firing and every later forward is vetoed. The executor contract implements Habitat's own semantics: a forward either completes its 25 cm or changes nothing.")

# 7 rendering ------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "Finding 2: rendering is not the cause", "The renderers differ (brightness ×1.65; detector labels agree on only 52 % of identical views), but outcomes do not")
cw = (W - 2 * M - Inches(0.8)) // 3
big(s, M, Inches(2.1), cw, "+1.2", "Gazebo images brightness-matched to Habitat (3 repeats) — not significant", color=NAVY, h=Inches(2.2))
big(s, M + cw + Inches(0.4), Inches(2.1), cw, "−1.5", "Gazebo robot sees Habitat's own rendered images — not significant", color=NAVY, h=Inches(2.2))
big(s, M + 2 * (cw + Inches(0.4)), Inches(2.1), cw, "45", "false stops even with Habitat's pixels (Gazebo 43–48)", color=RED, h=Inches(2.2))
text(s, M, Inches(4.8), W - 2 * M, Inches(1.2), "With Habitat's own pixels, the Gazebo robot still stops in front of things Habitat's agent does not. The difference lies in the loop, not the picture.", size=22, color=TEXT)
footer(s, 7); notes(s, "Two causal tests. First, every Gazebo image multiplied by the measured brightness gain. Second, a render swap: at every step Habitat renders the image at the robot's exact pose. Neither changes the success rate.")

# 8 cadence --------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "Finding 3: how often the robot looks", "This turned out to matter more than physics")
cw = (W - 2 * M - Inches(0.4)) // 2
big(s, M, Inches(1.95), cw, "1 image", "per action in Habitat's evaluation, taken after the move", color=NAVY, numsize=54, labsize=20, h=Inches(2.2))
big(s, M + cw + Inches(0.4), Inches(1.95), cw, "≈ 5 images", "per action on a ROS robot: the camera streams at 4 Hz while moving", color=RED, numsize=54, labsize=20, h=Inches(2.2))
text(s, M, Inches(4.4), W - 2 * M, Inches(0.8), "64.0 → 72.7 %", size=44, color=TEAL, bold=True)
text(s, M, Inches(5.2), W - 2 * M, Inches(0.5), "success in Gazebo with one image per action (3 repeats, +8.7 points)", size=20)
text(s, M, Inches(5.75), W - 2 * M, Inches(0.9), "Fewer false stops (43–48 → 37–39) and far fewer “stuck” verdicts (12–15 → 2–6). A real robot also runs at the camera rate — this matters for deployment.", size=20)
footer(s, 8); notes(s, "This was the surprise: the difference is a protocol choice, not physics. Restoring one image per action recovers 8.7 points (95 % interval 4.2 to 13.0) and leaves a difference to Habitat that is no longer significant.")

# 9 front end ------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "Finding 4: the robot's software", "The remaining 3.8 points are not physics; our Habitat ROS server runs the robot software inside Habitat too")
cw = (W - 2 * M - Inches(0.9)) // 4
for k, (num, lab, col) in enumerate([("76.5 %", "Habitat, ApexNav's own evaluation script", NAVY), ("68.5 %", "Habitat, ApexNav's ROS robot software (2 runs)", RED),
                                     ("73.8 %", "Habitat, ROS software waiting for both perception results", TEAL), ("72.7 %", "Gazebo, same ROS software (72.3 % waiting for both)", TEAL)]):
    big(s, M + k * (cw + Inches(0.3)), Inches(2.0), cw, num, lab, color=col, numsize=38, labsize=17, h=Inches(2.4))
text(s, M, Inches(4.75), W - 2 * M, Inches(1.4), [[("Acting on the first of two perception results costs 8 points in Habitat but nothing in Gazebo. With the same software in both worlds, ", {}), ("Gazebo is level with Habitat", {"bold": True}), (" (+4.2 or −1.4 points, not significant).", {})]], size=22)
footer(s, 9); notes(s, "Every Gazebo run uses the ROS perception node ApexNav's authors released for real robots; Habitat's numbers come from their separate evaluation script. Run inside Habitat (two runs), this front end alone costs 8.0 points (p at most 0.011): the node's two perception results arrive as separate messages and the planner is released on the first. Waiting for both results recovers 5.3 in Habitat but changes nothing in Gazebo (72.3 against 72.7 %); we did not isolate why. Once executor, cadence and software match, physics and rendering cost this agent nothing measurable.")

# 10 agents --------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "Other agents transfer the same way", "Habitat: the agent's own ROS process via our Habitat server. Gazebo: cylinder robot, one image per action, 3 repeats")
rows = [["agent", "Habitat", "Gazebo", "difference"], ["ApexNav (RA-L 2025)", "68.5 %", "72.7 %", "+4.2, not significant"], ["VLFM (ICRA 2024)", "63.5 %", "67.0 %", "+3.5, not significant"],
        ["ASCENT (RA-L 2026)", "68.0 %", "67.5 %", "−0.5, not significant"], ["PIRLNav (CVPR 2023)", "—", "—", "dropped: weights no longer downloadable"]]
table(s, M, Inches(2.0), W - 2 * M, rows, [0.28, 0.14, 0.14, 0.44], size=20, row_h=Inches(0.62), colors={(4, 3): RED}, aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.LEFT])
text(s, M, Inches(5.5), W - 2 * M, Inches(0.9), "With the same software in both worlds and one image per action, none of the three agents loses anything measurable to physics.", size=22, color=TEAL, bold=True)
footer(s, 10); notes(s, "Each agent runs with its own published configuration; the wrappers only change how it receives images and sends actions. ASCENT is blocked far more often than the other agents in both worlds (21 blocked moves per episode in Habitat against 5 to 7), so its bumping is its own behaviour, not Gazebo's. ASCENT's 7-billion-parameter language model runs in 4-bit precision to fit our 24 GB GPU (a reported deviation). PIRLNav's checkpoints are hosted on a bucket that now returns 'not found'.")

# 11 turtlebot -----------------------------------------------------------------------------------------------------------------
s = new(); title(s, "TurtleBot 4: −12 points", "ApexNav, one image per action, 3 repeats per body (TurtleBot: fresh repeats under the final rules)")
rows = [["episodes", "cylinder", "TurtleBot 4", "difference"], ["all 200", "72.7 %", "60.8 %", "−11.8"], ["173 with a drivable shortest path", "73.8 %", "65.9 %", "−7.9"],
        ["27 with a step it cannot climb", "65.4 %", "28.4 %", "−37.0"]]
table(s, M, Inches(1.95), W - 2 * M, rows, [0.40, 0.17, 0.17, 0.26], size=20, row_h=Inches(0.6), colors={(1, 3): RED, (2, 3): RED, (3, 3): RED}, aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT])
cw = (W - 2 * M - Inches(0.8)) // 3
for k, (num, lab) in enumerate([("16–20", "wall wedges per repeat (cylinder 10–14)"), ("16–17", "episodes per repeat held at drops by the cliff guard"), ("2–4", "tip-overs per repeat")]):
    big(s, M + k * (cw + Inches(0.4)), Inches(4.55), cw, num, lab, numsize=28, labsize=16, h=Inches(1.7))
text(s, M, Inches(6.4), W - 2 * M, Inches(0.4), "Step = a rise above 1.5 cm or a drop deeper than 5 cm on the shortest route: thresholds, raised bathroom floors, stairs.", size=14, color=GREY)
footer(s, 11); notes(s, "Only the body changes: wheels, gravity, cliff sensors, a camera mast at the same 0.88 m. These are three fresh repeats under the final guard rules; the first repeats had rerun only guard-touched episodes and overstated success by about 4 points. On the 27 episodes with a step it cannot climb, success falls from 65 to 28 %; on the other 173 it still loses about 8 points, which also contains its camera riding about 8 cm lower than the navmesh-following cylinder. Wall wedges rise from 10-14 to 16-20 per repeat and 16-17 more episodes are held at drops by the cliff guard. One behaviour only a real body exposes: when the cliff sensors refuse a turn, ApexNav keeps asking for the same turn instead of trying the other direction.")

# 12 recommendations -----------------------------------------------------------------------------------------------------------
s = new(); title(s, "What to report", "Recommendations for anyone testing a navigator on a robot")
recs = ["The executor contract: what “blocked” means", "The perception cadence: images per action", "Three or more repeats, with agreement",
        "Paired tests on identical episodes", "Causal tests before blaming rendering", "Many scenes: one house had the wrong sign", "The robot's own software, tested in the simulator too"]
cw = (W - 2 * M - Inches(0.4)) // 2
for k, r in enumerate(recs):
    x = M + (k % 2) * (cw + Inches(0.4)) if k < 6 else M; y = Inches(1.9) + (k // 2) * Inches(1.15); w = cw if k < 6 else W - 2 * M
    box(s, x, y, w, Inches(0.95))
    text(s, x + Inches(0.3), y, w - Inches(0.5), Inches(0.95), [[(f"{k + 1}   ", {"bold": True, "color": TEAL}), (r, {})]], size=20, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 12); notes(s, "The recommendations of the paper. Number 6 comes from our own experience: on the first reference house Gazebo beat Habitat, but it was one of only five such houses out of 36. Number 7 is new: ApexNav's robot software cost 7.5 points inside Habitat itself.")

# 13 status --------------------------------------------------------------------------------------------------------------------
s = new(); title(s, "Where the project stands")
rows = [["when", "what"], ["done", "VLFM and ASCENT: one Habitat run and three Gazebo repeats each"], ["done", "ApexNav on the TurtleBot: three repeats; third cylinder repeat; mast check"],
        ["done, 14 Oct", "review fixes; fresh TurtleBot and synchronous-release runs; paper final, 8 pages"],
        ["next", "author list, acknowledgements, final read"], ["target", "RA-L / IROS 2027 (deadline about 1 March 2027)"]]
table(s, M, Inches(1.6), W - 2 * M, rows, [0.2, 0.8], size=20, row_h=Inches(0.62), colors={(4, 0): TEAL, (5, 0): TEAL})
text(s, M, Inches(5.6), W - 2 * M, Inches(0.8), "Each Gazebo repeat takes 10–16 hours on one 24 GB GPU. Code, run records and the paper are in the project's GitHub repository.", size=18, color=GREY)
footer(s, 13); notes(s, "Every run resumes where it stopped if interrupted, and every episode record is checked for frozen camera frames, perception stalls and physics faults; invalid episodes are rerun automatically.")

# 14 summary -------------------------------------------------------------------------------------------------------------------
s = new(); box(s, 0, 0, W, H, NAVY)
text(s, M, Inches(0.9), W - 2 * M, Inches(2.6), "The gap between simulators is about how actions are executed, how often the agent looks and how its software hands results on — not how the world is drawn.", size=32, color=WHITE, bold=True, spacing=1.15)
cw = (W - 2 * M - Inches(1.2)) // 5
for k, (num, lab, col) in enumerate([("+10.5", "executor contract", RGBColor(0x7F, 0xC8, 0xB5)), ("+8.7", "one image per action", RGBColor(0x7F, 0xC8, 0xB5)),
                                     ("−8.0", "ROS software, even in Habitat", RGBColor(0xF2, 0xA8, 0x8F)), ("≈ 0", "rendering", RGBColor(0x7F, 0xC8, 0xB5)),
                                     ("−11.8", "wheeled body", RGBColor(0xF2, 0xA8, 0x8F))]):
    x = M + k * (cw + Inches(0.3))
    text(s, x, Inches(4.2), cw, Inches(0.9), num, size=42, color=col, bold=True)
    text(s, x, Inches(5.15), cw, Inches(0.9), lab, size=18, color=RGBColor(0xC9, 0xD3, 0xDF))
notes(s, "Two fixes win back most of the naive port's loss; ApexNav's own ROS software costs 8 points even inside Habitat, but not in Gazebo; rendering costs nothing; a real wheeled body costs about 12 points, 37 on episodes with a step it cannot climb and 8 elsewhere. VLFM and ASCENT transfer the same way.")

prs.save(OUT); print("wrote", OUT, len(prs.slides), "slides")
