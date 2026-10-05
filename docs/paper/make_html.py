#!/usr/bin/env python
"""Reading version of the draft: one self-contained HTML page (docs/paper/html/draft.html) from draft_sections.md, the generated
tables, the titled figures (as JPEG data URIs) and the videos. Run with the apexnav env python (PIL); pandoc from the tex env."""
import base64, glob, io, os, re, subprocess, datetime
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT); OUT = "docs/paper/html"; os.makedirs(OUT, exist_ok=True)
PANDOC = os.path.expanduser("~/miniconda3/envs/tex/bin/pandoc")
def pandoc(md): return subprocess.run([PANDOC, "-f", "markdown", "-t", "html5", "--wrap=none"], input=md, capture_output=True, text=True, check=True).stdout

md = open("docs/paper/draft_sections.md").read()
secs = re.split(r"^(## .+)$", md, flags=re.M); head = secs[0]; parts = [(secs[i][3:].strip(), secs[i + 1]) for i in range(1, len(secs), 2)]
abstract = next(b for h, b in parts if h.startswith("Abstract")).strip()
body_parts = [(h, b) for h, b in parts if not h.startswith("Abstract")]
def fix(html):
    html = re.sub(r"<code>\[([^\]<]+)\]</code>", r'<span class="cite">[\1]</span>', html)          # citation placeholders
    html = re.sub(r"<em>\[(prelim|[^\]<]*in progress[^\]<]*)\]</em>", r'<span class="flag">[\1]</span>', html)
    html = html.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return html
toc = []; sections_html = []
for h, b in body_parts:
    num = re.match(r"^(\d+)\.\s*(.*)$", h); sid = "s" + (num.group(1) if num else re.sub(r"\W+", "-", h.lower())[:20])
    title = num.group(2) if num else h.replace("Appendix A — ", "Appendix A: ").replace(" (draft table)", "")
    title = re.sub(r"\s*\*\(.*?\)\*\s*$", "", title)
    toc.append((sid, (num.group(1) + ". " if num else "") + title))
    inner = fix(pandoc(re.sub(r"^### (\d+\.\d+)\s*", r"### \1 ", b, flags=re.M)))
    sections_html.append(f'<section id="{sid}"><h2>{(num.group(1) + "&ensp;" if num else "")}{title}</h2>{inner}</section>')

# figures (titled set), draft numbering
FIGS = [("fig1_overview", "Figure 1", "One planner, two worlds: the same ApexNav planner and perception servers serve Habitat and Gazebo through one ROS 2 topic contract."),
        ("fig2_matching", "Figure 2", "The same scene, episodes and poses in both simulators (scene 00861)."),
        ("fig3_executor", "Figure 3", "Why the executor is a variable: wedge, ride-up, height following, and the final contract."),
        ("figA_00861_outcomes", "Figure 4", "Scene 00861: per-episode outcomes and SR/SPL across executor conditions."),
        ("figB_subset_per_category", "Figure 5", "Frozen subset: per-category success, Habitat vs Gazebo (mean of three repeats)."),
        ("fig6_agreement", "Figure 6", "Paired Habitat vs Gazebo outcomes per repeat and per-episode SPL."),
        ("fig7_repeatability", "Figure 7", "Run-to-run variance across three Gazebo repeats."),
        ("fig8_renderer", "Figure 8", "Renderer comparison at identical poses."),
        ("fig9_taxonomy", "Figure 9", "Outcome classes per condition, including the contact-abort and exposure-matched runs."),
        ("fig10_collision", "Figure 10", "Collision-model ablation on 22 episodes of three scenes."),
        ("fig11_timing", "Figure 11", "Step timing in Gazebo."),
        ("fig12_per_scene", "Figure 12", "Per-scene transfer gap over the 36 scenes.")]
def img_uri(path, maxw=1500, q=86):
    im = Image.open(path).convert("RGB")
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True); return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), im.width, im.height
figs_html = []
for stem, label, cap in FIGS:
    p = f"docs/paper/figures/{stem}.png"
    if not os.path.exists(p): continue
    uri, w, h = img_uri(p); figs_html.append(f'<figure id="{stem}"><img src="{uri}" width="{w}" height="{h}" alt="{label}" loading="lazy"><figcaption><b>{label}.</b> {cap}</figcaption></figure>')
# tables
tabs_html = []
for f, label in [("T2_scene00861.md", "Table 2 (with T5a/T9a)"), ("T3_subset.md", "Tables 3, 4, 5, 9, 7"), ("T6_collision.md", "Table 6"), ("T8_renderer.md", "Table 8")]:
    if os.path.exists(f"docs/paper/tables/{f}"): tabs_html.append(f'<div class="tblock"><h3 class="eyebrow">{label} · generated from the per-episode records</h3>{fix(pandoc(open(f"docs/paper/tables/{f}").read()))}</div>')
# videos
vids_html = []
for f, cap in [("wedge_vs_contract_00861_ep4.mp4", "Executor semantics: the contact-abort executor wedges against the window wall; the final contract completes the same episode (scene 00861, episode 4)."),
               ("false_positive_00823_ep6.mp4", "A toilet episode Habitat solves: Gazebo baseline and exposure-matched bridge (scene 00823, episode 6)."),
               ("render_swap_00800_ep3.mp4", "Render swap: Gazebo renderer vs Habitat renderer with identical physics and executor (scene 00800, episode 3).")]:
    p = f"docs/paper/videos/{f}"
    if os.path.exists(p): vids_html.append(f'<figure class="video"><video controls preload="metadata" playsinline src="data:video/mp4;base64,{base64.b64encode(open(p,"rb").read()).decode()}"></video><figcaption>{cap} Time-lapse: one frame per logged step; camera frames every 10 steps.</figcaption></figure>')
today = datetime.date.today().strftime("%d %b %Y")
toc_html = "".join(f'<li><a href="#{sid}">{t}</a></li>' for sid, t in toc) + '<li><a href="#figures">Figures</a></li><li><a href="#tables">Tables</a></li><li><a href="#videos">Videos</a></li>'
page = f'''<title>Does It Survive Physics?</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400&display=swap">
<style>
:root{{--bg:#f6f7f5;--paper:#fdfdfb;--ink:#1b1f1e;--ink2:#4a5654;--mute:#7c8987;--rule:#d9dedc;--accent:#1f8a7e;--accent-ink:#156a61;--flag:#b9591f;--code:#eef1ef;--shadow:0 1px 2px rgba(20,30,28,.06)}}
@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{--bg:#131817;--paper:#191f1e;--ink:#e7ebe9;--ink2:#b7c1be;--mute:#8a9694;--rule:#2b3432;--accent:#5fc3b6;--accent-ink:#8ad7cc;--flag:#e0925e;--code:#212928;--shadow:none}}}}
:root[data-theme="dark"]{{--bg:#131817;--paper:#191f1e;--ink:#e7ebe9;--ink2:#b7c1be;--mute:#8a9694;--rule:#2b3432;--accent:#5fc3b6;--accent-ink:#8ad7cc;--flag:#e0925e;--code:#212928;--shadow:none}}
body{{background:var(--bg);color:var(--ink);font-family:Newsreader,Georgia,"Times New Roman",serif;font-size:18px;line-height:1.55;padding-inline:16px;padding-block:0 64px;font-optical-sizing:auto}}
a{{color:var(--accent-ink);text-decoration-thickness:1px;text-underline-offset:3px}} a:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
.wrap{{max-width:1180px;margin:0 auto;display:grid;grid-template-columns:230px minmax(0,1fr);gap:48px}}
@media (max-width:900px){{.wrap{{grid-template-columns:minmax(0,1fr)}} nav.toc{{position:static;max-height:none;border-right:0;border-bottom:1px solid var(--rule);padding:0 0 16px}}}}
header.mast{{max-width:1180px;margin:0 auto;padding-block:40px 24px;border-bottom:1px solid var(--rule)}}
.eyebrow{{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);font-weight:500;margin:0 0 10px}}
h1{{font-weight:500;font-size:clamp(30px,4.2vw,46px);line-height:1.12;margin:0 0 14px;text-wrap:balance;max-width:26ch}}
.status{{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:14px;color:var(--ink2);display:flex;flex-wrap:wrap;gap:8px 22px;margin-top:6px}} .status b{{color:var(--ink);font-weight:600}}
nav.toc{{position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto;padding-block:28px;border-right:1px solid var(--rule);padding-right:16px;font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:13.5px;line-height:1.45}}
nav.toc ol{{list-style:none;margin:0;padding:0;display:grid;gap:8px}} nav.toc a{{color:var(--ink2);text-decoration:none}} nav.toc a:hover{{color:var(--accent-ink)}}
main{{max-width:70ch;padding-block:28px}}
.abstract{{border-left:3px solid var(--accent);padding:4px 0 4px 20px;margin:0 0 36px;font-size:17.5px;color:var(--ink2)}} .abstract p{{margin:0}}
section{{margin:0 0 44px}} h2{{font-weight:500;font-size:28px;line-height:1.2;margin:0 0 16px;text-wrap:balance;padding-top:12px;border-top:1px solid var(--rule)}}
h3{{font-family:"IBM Plex Sans",system-ui,sans-serif;font-weight:600;font-size:15px;letter-spacing:.01em;color:var(--ink);margin:26px 0 8px}} h3.eyebrow{{margin:28px 0 10px}}
p{{margin:0 0 14px}} em{{font-style:italic}} strong{{font-weight:600}}
code{{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:.86em;background:var(--code);padding:1px 5px;border-radius:3px}}
.cite{{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:.78em;color:var(--accent-ink);vertical-align:baseline}} .flag{{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:.78em;color:var(--flag);background:transparent;border:1px solid var(--flag);border-radius:3px;padding:0 4px}}
.table-wrap{{overflow-x:auto;margin:14px 0 22px;border:1px solid var(--rule);border-radius:4px;background:var(--paper)}} table{{border-collapse:collapse;font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:12.5px;line-height:1.35;font-variant-numeric:tabular-nums;min-width:100%}}
th,td{{padding:6px 10px;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top;white-space:nowrap}} th{{font-weight:600;color:var(--ink2);background:var(--code)}} td:first-child,th:first-child{{white-space:normal;min-width:14ch}}
figure{{margin:0 0 30px;background:var(--paper);border:1px solid var(--rule);border-radius:4px;padding:10px;box-shadow:var(--shadow)}} figure img{{display:block;width:100%;height:auto;max-width:100%}} figcaption{{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:13.5px;line-height:1.45;color:var(--ink2);padding:10px 4px 2px}}
figure.video video{{width:100%;height:auto;display:block;background:#000;border-radius:2px}}
.wide{{max-width:none}} .tblock h3{{color:var(--mute)}} .tblock h1,.tblock h2{{font-size:20px;border:0;padding:0;margin:18px 0 6px}}
@media (prefers-reduced-motion:no-preference){{html{{scroll-behavior:smooth}}}}
</style>
<header class="mast"><p class="eyebrow">Manuscript draft · RA-L / IROS 2027 track · built {today}</p>
<h1>Does It Survive Physics? A Habitat-to-Gazebo Transfer Study of Vision–Language Object Navigation</h1>
<div class="status"><span><b>Status</b> full draft; results final except the render-swap condition (running)</span><span><b>PDF</b> 10 pages + 7-page supplement (<code>docs/paper/DRAFT_*.pdf</code>)</span><span><b>Master</b> <code>docs/paper/draft_sections.md</code></span></div></header>
<div class="wrap"><nav class="toc" aria-label="Contents"><p class="eyebrow">Contents</p><ol>{toc_html}</ol></nav>
<main>
<div class="abstract"><p class="eyebrow">Abstract</p>{fix(pandoc(abstract))}</div>
{"".join(sections_html)}
<section id="figures" class="wide"><h2>Figures</h2><p>Numbered as in the text; the PDF moves Figures 2, 4, 5, 10 and 11 to the supplement.</p>{"".join(figs_html)}</section>
<section id="tables" class="wide"><h2>Tables</h2><p>Generated by <code>gazebo_track/analysis/paper_tables.py</code>; the manuscript prunes columns and moves Tables 1, 4, 7, 8 and 9 to the supplement.</p>{"".join(tabs_html)}</section>
<section id="videos" class="wide"><h2>Videos</h2>{"".join(vids_html)}</section>
</main></div>
'''
open(f"{OUT}/draft.html", "w").write(page); print(f"draft.html written: {os.path.getsize(f'{OUT}/draft.html')/1e6:.1f} MB, {len(sections_html)} sections, {len(figs_html)} figures, {len(tabs_html)} table blocks, {len(vids_html)} videos")
