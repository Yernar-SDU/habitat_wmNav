#!/usr/bin/env python3
"""Build the IEEEtran (RA-L) manuscript from docs/paper/draft_sections.md, docs/paper/tables/*.md, docs/paper/figures/*.pdf and refs.bib.
   python3 docs/paper/latex/build_tex.py && (cd docs/paper/latex && ~/miniconda3/envs/tex/bin/tectonic main.tex)
The Markdown draft stays the editing master; this script is deterministic and re-runnable."""
import os, re, glob, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); os.chdir(ROOT)
OUT = "docs/paper/latex"; os.makedirs(f"{OUT}/figures", exist_ok=True)
DRAFT = open("docs/paper/draft_sections.md").read()
def _roman(n): return ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][n]
DRAFT = DRAFT[:DRAFT.index("## 1.")] + re.sub(r"§(\d+)(?:\.(\d+))?", lambda m: "Sec.\u00a0" + _roman(int(m.group(1))) + (f"-{chr(64 + int(m.group(2)))}" if m.group(2) else ""), DRAFT[DRAFT.index("## 1."):])

UNI = {"→": r"$\rightarrow$", "←": r"$\leftarrow$", "≤": r"$\leq$", "≥": r"$\geq$", "±": r"$\pm$", "×": r"$\times$", "≈": r"$\approx$", "°": r"$^{\circ}$",
       "−": "$-$", "ρ": r"$\rho$", "Δ": r"$\Delta$", "∧": r"$\wedge$", "…": r"\ldots{}", "—": "---", "–": "--", "’": "'", "‘": "`", "“": "``", "”": "''",
       "§": r"\S", "≠": r"$\neq$", "∞": r"$\infty$", "μ": r"$\mu$", "½": r"\textonehalf{}", "\u202f": "\\,", "\u00a0": "~", "★": r"$\star$", "·": r"$\cdot$", "′": "'", "″": "''", "ĺ": "l", "ő": r'\H{o}', "≥": r"$\geq$",
       "é": r"\'e", "ö": r'\"o', "ü": r'\"u', "á": r"\'a", "č": r"\v{c}", "É": r"\'E", "π": r"$\pi$", "θ": r"$\theta$", "σ": r"$\sigma$"}
def esc(t):
    t = t.replace("\\", r"\textbackslash{}")
    for a, b in [("%", r"\%"), ("&", r"\&"), ("_", r"\_"), ("#", r"\#"), ("$", r"\$"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")]: t = t.replace(a, b)
    for a, b in UNI.items(): t = t.replace(a, b)
    return t
def texttt(t):
    t = t.replace("\\", r"\textbackslash{}")
    for a, b in [("%", r"\%"), ("&", r"\&"), ("_", r"\_"), ("#", r"\#"), ("$", r"\$"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")]: t = t.replace(a, b)
    for a, b in UNI.items(): t = t.replace(a, b)
    return r"\texttt{" + t + "}"

# order of first citation, main text first, then the appendices (the supplement numbers its floats in emission order)
SUPP_FIGS = {k: f"S{i}" for i, k in enumerate(["fig2", "fig4", "fig12", "fig8", "fig16", "fig7", "fig6", "fig9", "fig18", "fig19", "fig5", "fig10", "fig11", "fig20"], 1)}
SUPP_TABS = {k: f"S{i}" for i, k in enumerate(["tab:t17", "tab:t1", "tab:t10", "tab:t2", "tab:t5", "tab:t4", "tab:t8", "tab:t7", "tab:t6", "tab:t9", "tab:t13", "tab:t14",
                                                "tab:t15", "tab:t11", "tab:t12"], 1)}
SUPP_MODE = False
BIBKEYS = set(re.findall(r"^@\w+\{([^,]+),", open("docs/paper/refs.bib").read(), re.M)); MISSING = set()
def inline(t):
    """markdown inline -> latex (citations, code, bold, italic) with escaping of plain text."""
    t = re.sub(r'"([^"\n]+)"', "“\\1”", t)   # straight double quotes -> typographic quotes (rule 12)
    out = []; i = 0
    tok = re.compile(r"`\[([^\]`]+)\]`|`([^`]+)`|\*\*(.+?)\*\*|\*(?!\s)(.+?)(?<!\s)\*")
    for m in tok.finditer(t):
        out.append(esc(t[i:m.start()])); i = m.end()
        if m.group(1) is not None:
            keys = [k.strip() for k in m.group(1).split(",")]
            for k in keys:
                if k not in BIBKEYS: MISSING.add(k)
            out.append(r"\cite{" + ",".join(keys) + "}")
        elif m.group(2) is not None: out.append(texttt(m.group(2)))
        elif m.group(3) is not None: out.append(r"\textbf{" + inline(m.group(3)) + "}")
        elif m.group(4) is not None: out.append(r"\emph{" + inline(m.group(4)) + "}")
    out.append(esc(t[i:])); s = "".join(out)
    s = re.sub(r"(\d) (%|\\%)", r"\1\\,\2", s)          # "92.9 %" -> thin space
    s = re.sub(r"(\d) (m|s|cm|mm|Hz|GB|MB|h|min)\b", r"\1\\,\2", s)
    s = re.sub(r"\bFigs\. (\d+)", r"Figs.~\\ref{fig\1}", s); s = re.sub(r"\bFig\. (\d+)", r"Fig.~\\ref{fig\1}", s)
    s = re.sub(r"(\\ref\{fig\d+\})--(\d+)", r"\1--\\ref{fig\2}", s)
    s = re.sub(r"\bTables (\d+)", r"Tables~\\ref{tab:t\1}", s); s = re.sub(r"\bTable (\d+)b?", r"Table~\\ref{tab:t\1}", s)
    while True:   # "Tables 3, 5 and 7": convert every number of the list, not only the first follow-on
        s2 = re.sub(r"(Tables~\\ref\{tab:t\d+\}(?:(?:,| and) \\ref\{tab:t\d+\})*)(,| and) (\d+)", r"\1\2 \\ref{tab:t\3}", s)
        s2 = re.sub(r"(Figs\.~\\ref\{fig\d+\}(?:(?:,| and) \\ref\{fig\d+\})*)(,| and) (\d+)", r"\1\2 \\ref{fig\3}", s2)
        if s2 == s: break
        s = s2
    s = re.sub(r"(\\ref\{tab:t\d+\})--(\d+)", r"\1--\\ref{tab:t\2}", s)
    if not SUPP_MODE:   # items moved to the supplement are cited by their S-number in the main text
        for k, sn in SUPP_FIGS.items(): s = s.replace("\\ref{" + k + "}", sn)
        for k, sn in SUPP_TABS.items(): s = s.replace("\\ref{" + k + "}", sn)
    return s

DROP_COLS = {"SoftSPL %", "DTG m", "wall s/ep", "paired n", "blocked fwd/ep", "SR % per repeat",
             "BLIP-2 mean shift (Gz−Hab) raw / matched", "MAD (8-bit) raw / matched"}   # quoted in the text; dropped from the typeset headline tables
SHORT_LABEL = [("Gazebo, contact-abort executor (ablation) r1", "Gz contact-abort r1"), ("Gazebo C2, exposure-matched bridge r", "Gz C2 exposure r"),
               ("Gazebo C2-hr, Habitat renderer (render swap) r", "Gz C2-hr Habitat render r"), ("Gazebo C2-ps, one observation per step r", "Gz C2-ps 1 obs/step r"),
               ("Gazebo C2 mean ± sd over repeats", "Gz C2 mean ± sd (r1–r3)"), ("Gazebo C3 (slam pose) r1", "Gz C3 SLAM r1"), ("Gazebo C2 r", "Gz C2 r"),
               ("Habitat C0 repeat 1", "Habitat C0 repeat"), ("Gazebo, contact-abort executor", "Gz contact-abort"), ("Gazebo, final executor (repeat)", "Gz final executor, repeat"),
               ("Gazebo, final executor", "Gz final executor"), ("Habitat C0 (sliding off)", "Habitat C0"), ("Habitat C1 (sliding on)", "Habitat C1 (sliding)")]
SHORT_HEAD = {"SSIM raw / brightness-matched": "SSIM raw / matched", "BLIP-2 ABSDCOS raw / matched": r"BLIP-2 $|\Delta\cos|$ raw / matched", "BLIP-2 corr raw / matched": "BLIP-2 $r$ raw / matched", "gain Gz→Hab": r"gain Gz$\rightarrow$Hab",
              "failure class": "outcome class", "Gazebo C2 (r1 / r2 / r3)": "C2 (r1 / r2 / r3)", "Gazebo C3 slam": "C3 (SLAM pose)", "Gz contact-abort": "contact-abort",
              "Gz C2 exposure-matched": "C2 exposure-matched", "Gz C2-hr Habitat render": "C2-hr", "Gz C2-ps 1 obs/step": "C2-ps (r1 / r2 / r3)",
              "false-positive stops": "FP stops", "agree with C0 %": r"agree C0 \%", "ΔSR vs C0 [95 % CI]": r"$\Delta$SR vs C0 [95\,\% CI]", "McNemar p vs C0": "McNemar $p$", "blocked/ep": "blocked", "SR %": r"SR \%", "SPL %": r"SPL \%", "identical label sets %": r"identical sets \%", "YOLO label Jaccard": "YOLO Jaccard", "SR % [95 % CI]": r"SR \% [95\,\% CI]", "SPL % [95 % CI]": r"SPL \%", "contacts/ep": "contacts", "agree %": r"agree \%", "Hab-only / Gz-only": "Hab / Gz only", "McNemar p": "McNemar $p$", "Wilcoxon p (SPL)": "Wilcoxon $p$",
              "Habitat SR % (native)": r"Hab.\ SR \%", "Habitat SPL %": r"Hab.\ SPL", "Gz repeats": "rep.", "Gz SR % (mean ± sd)": r"Gz SR \%", "Gz SPL %": "Gz SPL",
              "ΔSR pp [95 % CI]": r"$\Delta$SR [95\,\% CI]", "agree % per repeat": r"agree \%", "McNemar p per repeat": "McNemar $p$", "FP stops Hab → Gz": r"FP stops", "wedged eps": "wedged",
              "C2-ps SR % (cylinder)": r"C2-ps SR \%", "C4-ps SR % (TurtleBot)": r"C4-ps SR \%", "C2-ps SPL %": "C2-ps SPL", "C4-ps SPL %": "C4-ps SPL"}   # raw TeX: emitted verbatim, so every % must be escaped here
def num(c):
    """typeset a signed number with a real minus sign (hyphen-minus is not a minus)"""
    return re.sub(r"(?<![^\s\[(])-(?=\d)", r"$-$", c)   # only a leading or bracketed minus; en dashes (--) and hyphenated words stay
def compact_cell(h, c):
    if h == "SPL % [95 % CI]": c = re.sub(r"\s*\[.*\]$", "", c)          # SPL: mean only (CI in docs/paper/tables)
    if h == "condition":
        for a, b in SHORT_LABEL:
            if c.startswith(a): c = b + c[len(a):]; break
    return c
def tabular(lines, wide=True, drop=DROP_COLS):
    rows = [[c.strip() for c in l.replace("|Δcos|", "ABSDCOS").strip().strip("|").split("|")] for l in lines if l.strip().startswith("|")]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
    rows = [r for r in rows if not any("(in progress)" in c for c in r)]   # incomplete runs never enter the manuscript
    rows = [[("—" if ("(all repeats)" in c or c.startswith("pooled")) else c) for c in r] for r in rows]   # mean row: these cells are not agreement / discordant counts
    rows = [[re.sub(r"(?<![\d.])-(0\.0+)(?![\d])", r"\1", c) for c in r] for r in rows]   # -0.000 -> 0.000
    if not rows: return ""
    if drop and rows and len(rows[0]) > 8:
        keep = [i for i, h in enumerate(rows[0]) if h not in drop]; rows = [[r[i] for i in keep if i < len(r)] for r in rows]
    raw_head = None
    if rows and len(rows[0]) > 7:   # headline tables: compact cells and headers
        head = rows[0]; rows = [head] + [[compact_cell(h, c) for h, c in zip(head, r + [""] * (len(head) - len(r)))] for r in rows[1:]]
        raw_head = [SHORT_HEAD.get(h) for h in head]   # already TeX: emitted verbatim, never through inline()
    longest = max(len(c) for r in rows for c in r)
    if longest > 60:   # prose table (parity checklist, fault table): paragraph columns sized by content, footnotesize, no scaling
        ncol = max(len(r) for r in rows); w = [max(len(r[i]) if i < len(r) else 0 for r in rows) ** 0.7 for i in range(ncol)]; tot = sum(w)
        spec = "".join(f"p{{{0.995 * x / tot:.3f}\\dimexpr\\textwidth-{2 * ncol}\\tabcolsep\\relax}}" for x in w)   # the column gaps come off the width first
        tex = [r"\footnotesize", r"\begin{tabular}{" + spec + "}", r"\toprule", " & ".join(inline(c) for c in rows[0]) + r" \\", r"\midrule"]
        for r in rows[1:]: tex.append(" & ".join(inline(c) for c in (r + [""] * (ncol - len(r)))) + r" \\")
        tex += [r"\bottomrule", r"\end{tabular}"]; return "\n".join(tex)
    ncol = max(len(r) for r in rows); head, body = rows[0], rows[1:]; col = "l" + "c" * (ncol - 1)
    tabular.counter += 1; lab = tabular.current_label or f"tab{tabular.counter}"
    head_tex = [(raw_head[i] if raw_head and i < len(raw_head) and raw_head[i] else inline(c)) for i, c in enumerate(head)]
    tex = [r"\sbox\tabbox{\begin{tabular}{" + col + "}", r"\toprule", " & ".join(head_tex) + r" \\", r"\midrule"]
    for r in body: tex.append(" & ".join(num(inline(c)) for c in (r + [""] * (ncol - len(r)))) + r" \\")
    tex += [r"\bottomrule", r"\end{tabular}}", r"\typeout{TABLEWIDTH " + lab + r" \the\wd\tabbox\space of \the" + "\\" + ("textwidth" if wide else "columnwidth") + "}",
            r"\begin{adjustbox}{max width=" + (r"\textwidth" if wide else r"\columnwidth") + "}", r"\usebox\tabbox", r"\end{adjustbox}"]; return "\n".join(tex)
tabular.counter = 0; tabular.current_label = None

def pipe_table(lines, caption, label, wide=True, size=r"\scriptsize", extra=None):
    """extra: optional (subheading, lines) appended as a second tabular inside the same float."""
    tabular.current_label = label; body = tabular(lines, wide)
    if not body: return ""
    tex = [r"\begin{table*}[!t]" if wide else r"\begin{table}[!t]", r"\centering", size, r"\caption{" + caption + "}", r"\label{" + label + "}", body]
    if extra: tex += [r"\par\vspace{4pt}\emph{" + extra[0] + r"}\par\vspace{2pt}", tabular(extra[1], wide)]
    tex += [r"\end{table*}" if wide else r"\end{table}", ""]; return "\n".join(tex)

# ------------------------------------------------------------------ generated tables (docs/paper/tables)
def tables_from_md(path, wanted):
    """wanted: {heading-prefix: (label, caption override or None)} -> dict label -> latex"""
    txt = open(path).read().splitlines(); out = {}; cur = None; buf = []; title = ""
    def flush():
        nonlocal buf, cur, title
        if cur and buf:
            lab, cap = wanted[cur]; out[lab] = pipe_table(buf, cap or inline(title), lab); RAW[lab] = list(buf)
        buf = []
    for l in txt:
        if l.startswith("#"):
            flush(); h = l.lstrip("#").strip(); cur = None
            for k in wanted:
                if h.startswith(k): cur = k; title = re.sub(r"^T\d+[ab]? — ", "", h)
        elif cur is not None and l.strip().startswith("|"): buf.append(l)
        elif cur is not None and buf and not l.strip().startswith("|"): flush(); cur = None
    flush(); return out

T = {}; RAW = {}
T.update(tables_from_md("docs/paper/tables/T2_scene00861.md", {"T2": ("tab:t2", "Scene 00861 (28 episodes): executor conditions. Paired columns compare each condition with Habitat C0 on identical episodes (exact McNemar on success, Wilcoxon signed-rank on SPL); 95\\,\\% bootstrap CIs.")}))
T.update(tables_from_md("docs/paper/tables/T3c_headline.md", {"T3c": ("tab:t3", "Frozen subset (200 episodes, 36 scenes). SR, SPL: mean $\\pm$ sd over repeats; contacts, blocked forwards: per episode; wedged ($\\geq$10 blocked forwards) and false-positive (FP) stops: episodes per repeat; agreement, McNemar $p$: each repeat against C0 on identical episodes; $\\Delta$SR: paired difference to C0 of repeat-averaged per-episode success, 95\\,\\% bootstrap CI.")}))
T.update(tables_from_md("docs/paper/tables/T3_subset.md", {"T3": ("tab:t11", "Frozen subset, every repeat of every condition (200 episodes each; 95\\,\\% bootstrap CIs). Paired columns compare each repeat with Habitat C0 on identical episodes; the mean $\\pm$ sd row treats each C2 repeat as one draw."),
                                                           "T4": ("tab:t4", "Per-category success and SPL on the paired episodes (Gazebo C2: mean over three repeats; per-repeat values in the fifth column)."),
                                                           "T5 ": ("tab:t5", "Outcome classes per condition on the frozen subset (episodes of 200; repeats of one condition as r1 / r2 / r3). Habitat classes from ApexNav's own result string, Gazebo classes from the evaluator outcome and the planner's final state. The last row counts wedged episodes (${\\geq}$10 blocked forwards) of any outcome."),
                                                           "T5b": ("tab:t12", "Composition of the success-rate gap: change of each outcome class relative to Habitat C0, in percentage points of the 200 episodes."),
                                                           "T7": ("tab:t7", "Pose source: C3 (SLAM Toolbox) against each C2 repeat (ground-truth pose) on identical episodes.")}))
T.update(tables_from_md("docs/paper/tables/T6_collision.md", {"T6": ("tab:t6", "Collision-model ablation on 22 episodes of three scenes (progress executor, ground-truth pose, three repeats each). Baseline rows are the same episodes from the three C2 repeats.")}))
T.update(tables_from_md("docs/paper/tables/T8_renderer.md", {"T8": ("tab:t8", "Renderer comparison at identical poses (20 scenes $\\times$ 12 poses): SSIM raw and after matching Gazebo's brightness to Habitat by one global gain, BLIP-2 ITM score agreement (mean per-prompt $|\\Delta\\cos|$ and Pearson $r$), YOLOv7 label-set agreement.")}))
T.update(tables_from_md("docs/paper/tables/T13c_generalisation.md", {"T13c": ("tab:t13", "Other agents and a wheeled body. Top: each agent's own process in Habitat (through the Habitat ROS server) and in Gazebo C2-ps (cylinder, one observation per action). Bottom: ApexNav on the cylinder (C2-ps) and on the TurtleBot~4 (C4-ps), split by whether the episode's shortest path contains a step the TurtleBot cannot drive. Test SR: mean $\\pm$ sd over three repeats (TurtleBot: fresh repeats under the final guard rules); $\\Delta$SR: paired over episodes with 95\\,\\% bootstrap CI; FP stops and wedged episodes ($\\geq$10 blocked forwards; TurtleBot: against walls, plus episodes held at drops by the cliff guard) per repeat (range). ApexNav's Habitat reference is the mean of two H-ROS runs. ASCENT records no stop reason, so all its failed episodes count as FP stops.")}))
T.update(tables_from_md("docs/paper/tables/T13_agents.md", {"T13 ": ("tab:t14", "Transfer across agents, full detail: Habitat through the Habitat ROS server (ApexNav: native habitat-lab C0 in parentheses) against Gazebo C2-ps, per-repeat agreement and exact McNemar $p$, false-positive stops, wedged episodes and contacts per episode. ASCENT records no stop reason, so all its failed episodes count as false-positive stops.")}))
T.update(tables_from_md("docs/paper/tables/T14_turtlebot.md", {"T14": ("tab:t15", "Wheeled body, full detail: ApexNav on the cylinder (C2-ps) and on the TurtleBot~4 with camera mast (C4-ps), all episodes and split by the drivability of the shortest path (no rise $>$1.5\\,cm, no drop $>$5\\,cm), with SPL.")}))
t9 = tables_from_md("docs/paper/tables/T3_subset.md", {"T9": ("tab:t9", "Repeatability: pairwise outcome agreement (\\%) between the three Gazebo C2 repeats on the 200 common episodes.")})
T.update(t9)
ORDER = ["tab:t2", "tab:t3", "tab:t4", "tab:t5", "tab:t6", "tab:t7", "tab:t8", "tab:t9", "tab:t11", "tab:t12", "tab:t13", "tab:t14", "tab:t15"]
for lab in ORDER:
    if lab not in T: print("WARNING: table missing", lab)
# narrow tables as single-column floats
def narrow(tex):
    """table* -> one-column table; prose tables size their p{} columns in \\textwidth, which overflows one column (350 pt overfull box)"""
    return (tex.replace(r"\begin{table*}", r"\begin{table}").replace(r"\end{table*}", r"\end{table}")
               .replace(r"max width=\textwidth", r"max width=\columnwidth").replace(r"\dimexpr\textwidth-", r"\dimexpr\columnwidth-")
               .replace(r"\textwidth}p{", r"\columnwidth}p{")
               .replace(r"\textwidth}}", r"\columnwidth}}"))
for lab in ("tab:t4", "tab:t9", "tab:t7", "tab:t12", "tab:t13"):
    if lab in T: T[lab] = narrow(T[lab])
NARROW_INLINE = {"tab:t16", "tab:t17"}   # inline pipe tables of the master that are set in one column

# ------------------------------------------------------------------ figures
FIGS = {  # key: (file stem, wide, caption)
 "fig1": ("fig1_overview", False, "One agent process, two worlds. The same agent (ApexNav, VLFM or ASCENT) and perception servers (centre, held fixed) serve Habitat (top) and Gazebo (bottom) through one ROS~2 topic contract (conditions in Sec.~V-A); the world, the body (a hovering cylinder or a wheeled TurtleBot~4) and the node in Habitat's role differ."),
 "fig13": ("fig13_decomposition", False, "Decomposition of the Habitat$\\rightarrow$Gazebo gap on the 200-episode subset. Dots: success rate (mean over repeats; ticks: repeats); arrows: the one change from the parent condition, with its paired effect in points; ``Habitat, ROS front end'': ApexNav's ROS perception node of the Gazebo conditions, run inside Habitat. Right: paired difference to Habitat C0, 95\\,\\% bootstrap CI."),
 "fig2": ("fig2_matching", True, "The same scene, episode and poses in both simulators: navmesh of scene 00861 at one episode's start floor with the start, goal instances and view points (left); three identical poses rendered by Habitat (left half) and Gazebo (right half)."),
 "fig3": ("fig3_executor", False, "The executor is a variable. (a) Contact-abort wedge on scene 00861: after one grazing contact at step 57, every forward in every heading is vetoed. (b) Floor test on three bathroom episodes with 10\\,cm raised floors: blocked forwards with a fixed spawn height and with navmesh floor following. (c) The executor contract used in all C2 and C3 conditions."),
 "fig4": ("figA_00861_outcomes", True, "Scene 00861: per-episode outcomes (green = success) under four conditions, and SR/SPL with 95\\,\\% bootstrap confidence intervals."),
 "fig5": ("figB_subset_per_category", True, "Per-category success rate on the 200 paired episodes: Habitat C0, Gazebo C2 (mean of three repeats) and C2-ps (one observation per action, mean of three repeats)."),
 "fig6": ("fig6_agreement", True, "Paired Habitat C0 and Gazebo C2 outcomes for each repeat (2$\\times$2 contingency with agreement and discordant counts) and per-episode SPL (Gazebo: mean of three repeats)."),
 "fig7": ("fig7_repeatability_col", False, "Run-to-run variance across the three C2 repeats: number of repeats in which each episode succeeded, split by the Habitat outcome (top); per-episode SPL spread against mean SPL (bottom)."),
 "fig8": ("fig8_renderer", True, "Rendering at identical poses (condition R, 20 scenes $\\times$ 12 poses). Left: BLIP-2 ITM cosine scores for six prompts, raw and after matching Gazebo's brightness. Middle: YOLOv7 label-set agreement per pose. Right: two example pose pairs. Brightness matching aligns the ITM scores, but detector labels still differ on half of the poses."),
 "fig9": ("fig9_taxonomy_col", False, "Outcome classes per condition on the frozen subset (percent of 200 episodes); the number above each Gazebo bar is the count of wedged episodes ($\\geq$10 blocked forwards)."),
 "fig10": ("fig10_collision_col", False, "Collision-model ablation on 22 episodes of three scenes, progress executor, mean $\\pm$ sd over three repeats (dots = repeats); dashed line = Habitat C0 on the same episodes."),
 "fig11": ("fig11_timing_col", False, "Step timing in Gazebo (C2, repeat 1): execution time per action type, perception wait after each action, and wait for the planner's next action."),
 "fig12": ("fig12_per_scene", True, "Per-scene transfer gap over the 36 scenes: Gazebo C2 (mean of repeats) minus Habitat C0 success rate (bars) and C3 minus Habitat (crosses); episodes per scene in parentheses."),
 "fig14": ("fig14_architecture", False, "The modular pipeline shared by ApexNav, VLFM and ASCENT; coloured tags mark the parts specific to one agent (PointNav: a learned point-goal navigation policy). Numbered interfaces: (1) how often frames reach the agent (one per action in Habitat and in C2-ps, a 4\\,Hz stream in C2); (2) how a discrete action is executed (a kinematic navmesh step or a physical body, Sec.~IV)."),
 "fig15": ("fig15_outcomes", False, "Outcome of every episode of the 200-episode subset for ApexNav in Habitat (C0) and in each repeat of Gazebo C2 (frames at 4\\,Hz) and C2-ps (one frame per action). Numbers inside the bars count successes and false-positive stops; the right-hand column counts wedged episodes (10 or more blocked forward moves)."),
 "fig16": ("fig16_episode", False, "One episode under three conditions: scene 00829, target toilet, shortest path 7.0\\,m. Lines are ApexNav's paths, reconstructed from the executed actions (error at the stop below 0.07\\,m), for two Habitat repeats through the ROS server (dashed) and three repeats each of Gazebo C2 and C2-ps. Every C2 repeat stops at a sofa 6.3\\,m from the goal without any contact, whereas all Habitat and C2-ps repeats reach the toilet; right: the camera view at the stop of the first C2 and C2-ps repeat."),
 "fig17": ("fig17_agents", False, "Paired change in success rate, test minus reference, with 95\\,\\% bootstrap confidence intervals; right: both success rates and the change. Top: each agent in Gazebo C2-ps minus the same agent in Habitat through the ROS server (ApexNav: mean of two Habitat repeats; VLFM and ASCENT: one). Bottom: ApexNav on the TurtleBot~4 (C4-ps) minus the cylinder (C2-ps), on all episodes and split by whether the shortest path is drivable or crosses a step."),
 "fig18": ("fig18_fp_distance", False, "Geodesic distance to the goal at ApexNav's false-positive stops, as the cumulative share of stops for Habitat C0 and for each repeat of Gazebo C2 and C2-ps (logarithmic axis; stops with no navigable path to the goal in the right-hand column). Gazebo's false stops lie farther from the goal than Habitat's: the median, pooled over repeats, is 5.4\\,m for C2 and 4.3\\,m for C2-ps against 2.3\\,m for C0."),
 "fig19": ("fig19_stop_gallery", False, "The camera view at six false-positive stops of the first Gazebo C2 repeat: every episode in which that repeat stopped at least 1\\,m from the goal while Habitat C0 and all three C2-ps repeats succeeded. Each label gives the target and the geodesic distance to the goal at the stop. Four of the six stops follow no contact at all; the first follows a wedge, and its view shows the scan mesh at close range."),
 "fig20": ("fig20_turtlebot_steps", False, "ApexNav with the cylinder (C2-ps) and the TurtleBot~4 (C4-ps), split by whether the shortest path is drivable for the wheeled robot or crosses a step. (a) Success rate: mean of three repeats (bars) and each repeat (dots). (b) The TurtleBot's climb blocks (a forward move that advanced less than 5\\,cm where the floor ahead rises) and cliff blocks (a forward move refused at a drop) per episode; climb blocks are six times as frequent on step episodes."),
}
FIG_WIDTH = {"fig2": r"0.9\textwidth", "fig6": r"0.9\textwidth", "fig12": r"0.9\textwidth"}
def figure(key):
    stem, wide, cap = FIGS[key]
    if os.path.exists(f"{OUT}/figures/{stem}_print.pdf"): stem = stem + "_print"
    src = f"{OUT}/figures/{stem}.pdf"
    if not os.path.exists(src): print("WARNING: figure missing", src); return ""
    env = "figure*" if wide else "figure"; width = FIG_WIDTH.get(key, r"\textwidth" if wide else r"\columnwidth")
    if stem.endswith("_print"):   # drawn at print size: place at native width so type prints at its designed size
        import subprocess; ps = re.search(r"Page size:\s+([\d.]+) x", subprocess.run(["pdfinfo", src], capture_output=True, text=True).stdout)
        nat = float(ps.group(1)) / 72; width = f"{min(nat, 7.16 if wide else 3.5):.2f}in"
    return f"\\begin{{{env}}}[!t]\n\\centering\n\\typeout{{FIGPLACE {key} figures/{stem}.pdf {width}}}\n\\includegraphics[width={width}]{{figures/{stem}.pdf}}\n\\caption{{{cap}}}\n\\label{{{key}}}\n\\end{{{env}}}\n"

# where floats are injected: at the start of the section/subsection whose heading starts with the key text
FLOATS_AT = {"1. Introduction": ["fig1"], "3.1": ["fig14"], "4. Executing Discrete Actions on a Physical Body": ["fig3"], "6.2": ["tab:t3", "fig13"], "6.3": ["fig15"],
             "6.8": ["fig17"]}   # Table 16 is an inline pipe table of Sec. 2.3

# ------------------------------------------------------------------ prose
def convert_body(md):
    """paragraphs, inline pipe tables (-> table* with caption from the preceding '(Table N)' heading), bullet lists."""
    out = []; lines = md.splitlines(); i = 0; para = []
    def flush_para():
        nonlocal para
        if para: out.append(inline(" ".join(para).strip()) + "\n"); para = []
    while i < len(lines):
        l = lines[i]
        if l.strip().startswith("|"):
            flush_para(); tb = []
            while i < len(lines) and lines[i].strip().startswith("|"): tb.append(lines[i]); i += 1
            lab = convert_body.table_label or "tab:x"; ptab = pipe_table(tb, convert_body.table_caption or "", lab, wide=True)
            if lab in NARROW_INLINE: ptab = narrow(ptab)
            if lab in SUPP_TABS and not SUPP_MODE: INLINE_SUPP[lab] = ptab
            else: out.append(ptab)
            convert_body.table_caption = None; continue
        if l.startswith("- "):
            flush_para(); out.append(r"\begin{itemize}")
            while i < len(lines) and lines[i].startswith("- "): out.append(r"\item " + inline(lines[i][2:].strip())); i += 1
            out.append(r"\end{itemize}"); continue
        if not l.strip(): flush_para()
        else: para.append(l.strip())
        i += 1
    flush_para(); return "\n".join(out)
convert_body.table_caption = None; convert_body.table_label = None; INLINE_SUPP = {}

TABLE_CAPTIONS = {"1": "Benchmark parity checklist: what is held fixed between Habitat and Gazebo and what differs by construction.",
                  "10": "Infrastructure faults found while building the benchmark, their detectors and fixes, and the episodes they affected (development runs on scene 00861 and the 200-episode runs).",
                  "16": "The six aspects in which Habitat and Gazebo, as configured in this study, differ most.",
                  "17": "Habitat and Gazebo as configured in this study, in every aspect that the experiments touch. Habitat moves a point on a precomputed mesh in discrete jumps; Gazebo moves a body under control in real time."}
def take_table_marker(title):
    """a heading ending in '(Table N)' carries the inline pipe table that follows it: set its label and caption, strip the marker"""
    m = re.search(r"\s*\(Table (\d+)\)\s*$", title)
    if not m: return title
    convert_body.table_label = f"tab:t{m.group(1)}"; convert_body.table_caption = TABLE_CAPTIONS.get(m.group(1), ""); return title[:m.start()]
sections = re.split(r"^(## .+)$", DRAFT, flags=re.M)
abstract = ""; body_tex = []; appendix_tex = []
for k in range(1, len(sections), 2):
    head = sections[k][3:].strip(); body = sections[k + 1]
    if head.startswith("Abstract"): abstract = inline(" ".join(x.strip() for x in body.strip().splitlines() if x.strip())); continue
    is_app = head.startswith("Appendix")
    title = re.sub(r"^\d+\.\s*", "", head); title = re.sub(r"\s*\*\(.*?\)\*\s*$", "", title)
    if is_app: title = re.sub(r"^Appendix [A-Z] — ", "", title)
    title = take_table_marker(title)
    target = appendix_tex if is_app else body_tex
    target.append(r"\section{" + inline(title) + "}" + ("" if is_app else "\n\\label{sec:" + head.split(".")[0] + "}"))
    for key in FLOATS_AT.get(head, []):
        if key in SUPP_FIGS or key in SUPP_TABS: continue
        target.append(figure(key) if key.startswith("fig") else T.get(key, ""))
    subs = re.split(r"^(### .+)$", body, flags=re.M)
    target.append(convert_body(subs[0]))
    for j in range(1, len(subs), 2):
        sh = subs[j][4:].strip(); num = re.match(r"^(\d+\.\d+)", sh); stitle = re.sub(r"^\d+\.\d+\s*", "", sh)
        stitle = take_table_marker(stitle); stitle = re.sub(r"^[A-Z]\.\d+\s*", "", stitle)
        target.append(r"\subsection{" + inline(stitle) + "}")
        for key in FLOATS_AT.get(num.group(1) if num else "", []):
            if key in SUPP_FIGS or key in SUPP_TABS: continue
            target.append(figure(key) if key.startswith("fig") else T.get(key, ""))
        target.append(convert_body(subs[j + 1]))

main = r"""\documentclass[journal]{IEEEtran}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}
\usepackage{graphicx,booktabs,amsmath,amssymb,url,xcolor,textcomp,adjustbox}\newsavebox{\tabbox}
\usepackage[caption=false,font=footnotesize]{subfig}
\hyphenation{Gaze-bo Habi-tat}
\begin{document}
\bstctlcite{IEEEexample:BSTcontrol}   % IEEE reference style: more than six authors -> first author et al. (entry at the top of refs.bib)
\title{Does It Survive Physics? A Habitat-to-Gazebo Transfer Study of Vision--Language Object Navigation}
\author{Author names and affiliations to be added}
\markboth{Preprint}{}
\maketitle
\begin{abstract}
""" + abstract + r"""
\end{abstract}
\begin{IEEEkeywords}
Vision-based navigation, performance evaluation and benchmarking, simulation and animation, semantic scene understanding.
\end{IEEEkeywords}
""" + "\n".join(body_tex) + r"""
\bibliographystyle{IEEEtran}
\bibliography{refs}
\end{document}
"""
open(f"{OUT}/main.tex", "w").write(main); shutil.copy("docs/paper/refs.bib", f"{OUT}/refs.bib")

SUPP_DESC = {"tab:t1": "benchmark parity checklist", "tab:t10": "infrastructure faults, detectors and validity rules", "tab:t2": "reference scene 00861: executor conditions",
             "tab:t8": "renderer comparison per scene", "tab:t7": "pose source: C3 against each C2 repeat", "tab:t6": "collision-model ablation",
             "tab:t9": "pairwise agreement between the C2 repeats", "tab:t11": "every repeat of every subset condition", "tab:t12": "composition of the success-rate gap",
             "tab:t4": "per-category success and SPL", "tab:t14": "transfer across agents, full detail", "tab:t15": "wheeled body, full detail", "fig2": "scene and episode matching", "fig4": "per-episode outcomes on scene 00861", "fig5": "per-category success",
             "fig12": "per-scene transfer gap", "fig7": "run-to-run variance", "fig11": "step timing", "fig6": "paired outcome tables and per-episode SPL",
             "fig9": "outcome classes per condition", "fig10": "collision-model ablation",
             "tab:t5": "outcome classes per condition", "tab:t13": "other agents and the wheeled body, summary", "fig8": "rendering at identical poses",
             "fig16": "one episode under three conditions", "tab:t17": "Habitat and Gazebo as configured, every aspect",
             "fig18": "distance to the goal at false-positive stops", "fig19": "camera views at false-positive stops", "fig20": "TurtleBot~4 on drivable and step episodes"}
SUPP_TOC = ("Tables: " + "; ".join(f"{v}~{SUPP_DESC[k]}" for k, v in SUPP_TABS.items()) + ". Figures: " + "; ".join(f"{v}~{SUPP_DESC[k]}" for k, v in SUPP_FIGS.items())
            + ". Sections II--IV below give the fault table, the simulator comparison and parity checklist, and the additional results that the paper cites.")
# ------------------------------------------------------------------ supplementary document
SUPP_MODE = True
supp_floats = []
for key, sn in SUPP_FIGS.items():
    stem, wide, cap = FIGS[key]; FIGS[key] = (stem, wide, cap); f = figure(key); supp_floats.append(f)
for key in SUPP_TABS: supp_floats.append(T.get(key, INLINE_SUPP.get(key, "")))
supp = r"""\documentclass[journal]{IEEEtran}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}
\usepackage{graphicx,booktabs,amsmath,amssymb,url,xcolor,textcomp,adjustbox}\newsavebox{\tabbox}
\renewcommand{\thetable}{S\arabic{table}}\renewcommand{\thefigure}{S\arabic{figure}}
\begin{document}
\title{Supplementary Material: Does It Survive Physics? A Habitat-to-Gazebo Transfer Study of Vision--Language Object Navigation}
\author{Author names and affiliations to be added}
\markboth{Supplementary material}{}
\maketitle
\section{Contents}
""" + SUPP_TOC + r"""
""" + "\n".join(appendix_tex) + r"""
\clearpage
""" + "\n".join(supp_floats) + r"""
\end{document}
"""
open(f"{OUT}/supplementary.tex", "w").write(supp); print("supplementary.tex written")
print(f"main.tex written ({len(main)//1000} kB); tables {len(T)}; missing cite keys: {sorted(MISSING) or 'none'}")
