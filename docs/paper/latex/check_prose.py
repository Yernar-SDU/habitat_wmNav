#!/usr/bin/env python3
"""Prose rules E1-E8 of docs/paper/PAPER_STYLE_RULES.md on the Markdown master (text from "## 1." onward, abstract and
appendices included) and the code-text rule E5 on the built PDFs, captions and placed figures.
    python3 docs/paper/latex/check_prose.py           # master + built output; exit 1 on any violation
    python3 docs/paper/latex/check_prose.py --stats   # per-section readability metrics (numbers per 100 words, long sentences)
    python3 docs/paper/latex/check_prose.py --hook    # Claude Code PostToolUse hook: tool JSON on stdin; checks the master when
                                                      # it was the edited file; violations to stderr with exit 2
check_paper.py imports master_violations() and output_violations()."""
import json, os, re, subprocess, sys

D = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(D, "..", "draft_sections.md"))

# E1: section order asked for by the review of 9 Nov 2026 (numbered "## N. Title" headings of the master)
SECTIONS = [r"Introduction", r"Simulation [Ee]nvironments", r"State[- ]of[- ]the[- ][Aa]rt [Nn]avigation [Mm]odels",
            r"Executing [Dd]iscrete [Aa]ctions", r"Experiments", r"Results", r"Discussion", r"Conclusion"]
DENSE = {4, 5, 6}           # E6: the method, experiment and result sections may carry 6 numbers per 100 words, the others 4
INTRO_MIN_CITED = 30        # E2: related work lives in the Introduction, so it cites the field before the contributions
CONTRIB = re.compile(r"\b(?:[Oo]ur|[Tt]he|[Tt]hree|[Mm]ain) contributions\b|\b[Ww]e contribute\b|\b[Tt]his (?:paper|work|article) contributes\b")

# E4: banned phrases (informal register, first-person rhetoric, contractions, AI-writing tells from the humanizer skill)
BANNED = [r"\bwe ask\b", r"\bwe argue\b", r"\bwe believe\b", r"\bwe feel\b", r"\bthe whole story\b", r"\bthe field knows\b",
          r"\bthe usual (?:first )?suspect\b", r"\w+n['’]t\b", r"\b(?:it|that|there|what|let)['’]s\b",
          r"\b(?:we|you|they|it|that|there)['’](?:re|ve|ll|d)\b",
          r"\bcrucial(?:ly)?\b", r"\bpivotal\b", r"\bdelv(?:e|es|ed|ing)\b", r"\bunderscor(?:e|es|ed|ing)\b",
          r"\bshowcas(?:e|es|ed|ing)\b", r"\btestament\b", r"\blandscape\b", r"\bintricate\b", r"\bmeticulous(?:ly)?\b",
          r"\bvibrant\b", r"\bgarner(?:s|ed|ing)?\b", r"\binterplay\b", r"\bhighlight(?:s|ed|ing)?\b",
          r"\benhanc(?:e|es|ed|ing|ement)\b", r"\badditionally\b", r"\bvaluable\b", r"\brobust(?:ly|ness)?\b",
          r"\bseamless(?:ly)?\b", r"\bgroundbreaking\b", r"\bserves as\b", r"\bstands as\b", r"\bnot (?:just|merely)\b",
          r"\bnot only\b", r"\bin the realm of\b", r"\bit is worth noting\b",
          r"\bkey (?:finding|insight|factor|role|challenge|component|takeaway|question|step)s?\b"]
BANNED_RE = re.compile("|".join(BANNED), re.I)

# E5: code text. In the master: code spans (except `[citation]`), identifiers, assignments, topic paths, action names in capitals
CODE_MD = [(r"`[^`]+`", "code span"), (r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b", "ALL_CAPS identifier"),
           (r"\b[A-Za-z][a-z0-9]*_[a-z0-9_]+\b", "snake_case identifier"), (r"\b\w+=\w+", "x=y assignment"),
           (r"(?<![\w./])/[a-z][a-z0-9_]*/", "topic path"), (r"\b(?:STOP|INIT|FWD)\b", "action or state name in capitals")]
# ... and in the typeset PDFs and figures (pdftotext output)
CODE_PDF = [(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b", "identifier with underscore"),
            (r"(?<![\w./])/[a-z][a-z0-9_]*/", "topic path")]
CAPS = re.compile(r"\b(?:STOP|INIT|FWD)\b")


def caps_hits(t):
    """capital action names in pdftotext output, except inside an all-caps run: IEEEtran sets table captions and headings in
    small caps, which pdftotext returns in capitals ("NO STOP REASON"); the caption source is checked separately"""
    out = set()
    for m in CAPS.finditer(t):
        before = re.findall(r"[A-Za-z]{2,}", t[max(0, m.start() - 40):m.start()])[-1:]
        after = re.findall(r"[A-Za-z]{2,}", t[m.end():m.end() + 40])[:1]
        if not (before and after and before[0].isupper() and after[0].isupper()): out.add(m.group(0))
    return out

# E6: tokens that contain digits but are names, not quantities
COND = r"\b(?:C[0-4](?:-ps-sync|-ps|-hr|-abort)?|H-ROS(?:-sync)?)\b"
NAMES = [r"\bROS ?2\b", r"\bTurtleBot ?4\b", r"\bBLIP-2\b", r"\bYOLOv\d+\b", r"\bQwen\d+(?:\.\d+)?(?:-\d+B)?\b", r"\bHM3D\b",
         r"\bMP3D\b", r"\bMatterport3D\b", r"\bL3MVN\b", r"\b[23]-D\b", r"\bRTX \d+\b", r"\bCreate ?3\b", r"\bv\d+(?:\.\d+)?\b",
         r"\bogre2\b", r"\b\d+-bit\b", r"\bHabitat [23]\.0\b", r"\b\d{5}(?:-\w+)?\b", r"\b2×2\b", r"\bR-CNN\b", r"\bYOLO\d*\b"]
NUM = re.compile(r"№|(?<![\w.])[−+-]?\d+(?:\.\d+)?(?!\w)")
ABBR = re.compile(r"\b(?:et al|Figs?|Secs?|App|e\.g|i\.e|vs|cf|approx|resp|No)\.")
SEP = re.compile(r"(?<=[.!?])[\"”’)]*\s+(?=[A-Z(\[`*“\"0-9−§])")


def strip(s):
    """Plain text for counting words and numbers: citations, references, condition codes and digit-bearing names removed."""
    s = re.sub(r"`\[[^`\]]+\]`", " ", s)
    s = re.sub(r"\*\*|\*", "", s)
    s = re.sub(r"§\s?\d+(?:\.\d+)*(?:\([a-z]+\))?", "Sec", s)
    s = re.sub(r"\b(?:Figs?\.|Tables?|App\.)\s+(?:S?\d+[a-z]?|[A-C](?:\.\d)?)(?:(?:,\s*|\s+and\s+|–)S?\d+[a-z]?)*", "Ref", s)
    s = re.sub(r"\((?:\d|i{1,3}|iv|vi{0,3}|ix|x)\)", " ", s)
    s = re.sub(COND, "Cx", s)
    for p in NAMES: s = re.sub(p, "Name", s)
    s = re.sub(r"\d+(?:\.\d+)?×\d+(?:\.\d+)?", "№", s)
    s = re.sub(r"\b\d{1,3}(?: \d{3})+\b", "№", s)
    s = re.sub(r"[−+-]?\d+(?:\.\d+)?\s?–\s?[−+-]?\d+(?:\.\d+)?", "№", s)
    return s


def nums(s): return len(NUM.findall(strip(s)))
def words(s): return len([w for w in strip(s).split() if re.search(r"[\w№]", w)])


def sentences(text):
    t = ABBR.sub(lambda m: m.group(0)[:-1] + "\x00", text); out, start = [], 0
    for m in SEP.finditer(t):
        out.append((start, t[start:m.start()].replace("\x00", "."))); start = m.end()
    if t[start:].strip(): out.append((start, t[start:].replace("\x00", ".")))
    return out


def parse(text):
    """Blocks of the master from "## 1." on: dicts with sec (heading), num (section number, 'abstract' or 'appendix'), sub,
    line (first line number), text, table, lines [(lineno, offset)] for mapping sentence offsets back to lines."""
    lines = text.split("\n"); first = next((i for i, l in enumerate(lines) if l.startswith("## 1.")), len(lines))
    blocks, cur, st = [], [], {"sec": None, "num": None, "sub": None}

    def flush():
        if cur:
            off, offs = 0, []
            for ln, l in cur: offs.append((ln, off)); off += len(l) + 1
            blocks.append(dict(st, line=cur[0][0], text=" ".join(l for _, l in cur), table=cur[0][1].startswith("|"), lines=offs))
            cur.clear()
    for i in range(first, len(lines)):
        l, ln = lines[i], i + 1
        if l.startswith("## "):
            flush(); h = l[3:].strip(); m = re.match(r"(\d+)\.\s+(.*)", h)
            st = {"sec": h, "num": int(m.group(1)) if m else ("abstract" if h.lower() == "abstract" else "appendix"), "sub": None}
        elif l.startswith("### "): flush(); st = dict(st, sub=l[4:].strip())
        elif not l.strip(): flush()
        else:
            if cur and cur[-1][1].startswith("|") != l.startswith("|"): flush()
            cur.append((ln, l))
    flush()
    return lines[first:], blocks


def lineof(b, off): return max((ln for ln, o in b["lines"] if o <= off), default=b["line"])
def short(s, n=80): s = " ".join(s.split()); return s if len(s) <= n else s[:n - 1] + "…"


def master_violations(path=MASTER):
    text = open(path, encoding="utf-8").read(); body, blocks = parse(text); v = []
    heads = [l[3:].strip() for l in body if l.startswith("## ")]
    numbered = [re.sub(r"^\d+\.\s+", "", h) for h in heads if re.match(r"\d+\.", h)]
    # E1 section order, no stand-alone related-work section
    if len(numbered) != len(SECTIONS) or not all(re.match(p, h) for p, h in zip(SECTIONS, numbered)):
        v.append(f"E1 section order is {numbered}; required: Introduction (with related work), Simulation Environments, "
                 "State-of-the-Art Navigation Models, Executing Discrete Actions…, Experiments, Results…, Discussion, Conclusion")
    for l in body:
        if re.match(r"#{2,3} .*[Rr]elated [Ww]ork", l): v.append(f"E1 stand-alone related-work heading '{l.strip('# ')}' (merge it into the Introduction)")
    if "abstract" not in [b["num"] for b in blocks]: v.append("E3 no '## Abstract' section")
    prose = [b for b in blocks if not b["table"]]
    # E2 contributions: one paragraph, the Introduction's last, after all related work
    intro = [b for b in prose if b["num"] == 1]
    contrib = [b for b in prose if isinstance(b["num"], int) and CONTRIB.search(b["text"])]
    if len(contrib) != 1:
        v.append(f"E2 {len(contrib)} contributions paragraphs (lines {[b['line'] for b in contrib]}); exactly one, closing the Introduction")
    elif not intro or contrib[0] is not intro[-1]:
        v.append(f"E2 contributions paragraph at line {contrib[0]['line']} is not the last paragraph of the Introduction")
    elif re.search(r"`\[", contrib[0]["text"][CONTRIB.search(contrib[0]["text"]).start():]):
        v.append(f"E2 a citation follows the word 'contributions' (line {contrib[0]['line']}); cite all related work before it")
    cited = set(k.strip() for b in intro for c in re.findall(r"`\[([^`\]]+)\]`", b["text"]) for k in c.split(","))
    if len(cited) < INTRO_MIN_CITED:
        v.append(f"E2 the Introduction cites {len(cited)} distinct works; with related work merged into it, at least {INTRO_MIN_CITED}")
    # E3 abstract
    ab = " ".join(b["text"] for b in prose if b["num"] == "abstract")
    if ab:
        n_w, n_n = words(ab), nums(ab); s1 = sentences(ab)[0][1]
        if not 150 <= n_w <= 220: v.append(f"E3 abstract has {n_w} words (150–220)")
        if n_n > 4: v.append(f"E3 abstract carries {n_n} numbers (at most 4; results in words)")
        if re.search(r"\b(?:we|our|us|this (?:work|paper|study|article))\b", s1, re.I) or NUM.search(strip(s1)):
            v.append(f"E3 the abstract's first sentence must state the background (no we/our/this work, no numbers): «{short(s1)}»")
        if re.search(r"`\[", ab): v.append("E3 the abstract cites references")
    # E4 banned phrases, E5 code text: everything from "## 1." on, tables included
    for b in blocks:
        for m in BANNED_RE.finditer(b["text"]): v.append(f"E4 line {lineof(b, m.start())}: banned phrase '{m.group(0)}'")
        nocite = re.sub(r"`\[[^`\]]+\]`", lambda m: " " * len(m.group(0)), b["text"])   # same offsets, citations blanked
        for pat, what in CODE_MD:
            for m in re.finditer(pat, nocite):
                v.append(f"E5 line {lineof(b, m.start())}: {what} '{m.group(0)}' (write it in words)")
    first = len(text.split("\n")) - len(body)
    for k, l in enumerate(body):   # ... and in the headings, which parse() keeps as block metadata, not text
        if not l.startswith("#"): continue
        for m in BANNED_RE.finditer(l): v.append(f"E4 line {first + k + 1}: banned phrase '{m.group(0)}' in a heading")
        for pat, what in CODE_MD:
            for m in re.finditer(pat, l): v.append(f"E5 line {first + k + 1}: {what} '{m.group(0)}' in a heading (write it in words)")
    # E6 numbers, E7 sentence length, E8 em dashes (prose only)
    dens, longs = {}, {}
    for b in prose:
        main = isinstance(b["num"], int); cap = 4 if main or b["num"] == "abstract" else 6; prev = 0
        if b["text"].count("—") > 2: v.append(f"E8 line {b['line']}: {b['text'].count('—')} em dashes in one paragraph (at most 2)")
        for off, s in sentences(b["text"]):
            n, w, ln = nums(s), words(s), lineof(b, off)
            if n > cap: v.append(f"E6 line {ln}: {n} numbers in one sentence (at most {cap}): «{short(s)}»")
            if main and n >= 3 and prev >= 3: v.append(f"E6 line {ln}: second sentence in a row with 3 or more numbers: «{short(s)}»")
            if w > 40: v.append(f"E7 line {ln}: sentence of {w} words (at most 40): «{short(s)}»")
            prev = n
            if main:
                k = (b["num"], b["sub"]); d = dens.setdefault(k, [0, 0, b["line"]]); d[0] += n; d[1] += w
                L = longs.setdefault(b["num"], [0, 0]); L[0] += 1; L[1] += w > 30
    for (num, sub), (n, w, ln) in dens.items():
        lim = 6 if num in DENSE else 4
        if w and 100 * n / w > lim: v.append(f"E6 line {ln} ({sub or 'section ' + str(num)}): {100 * n / w:.1f} numbers per 100 words (at most {lim})")
    for num, (n, k) in longs.items():
        if k > max(1, int(0.15 * n)): v.append(f"E7 section {num}: {k} of {n} sentences exceed 30 words (at most 15 %)")
    return v


def pdftext(p):
    return subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, text=True).stdout if os.path.exists(p) else ""


def output_violations(placed_log=None):
    """E5 on the built output: no code font, no code identifiers in the typeset text or in any placed figure; E4 in captions."""
    if placed_log is None:
        placed_log = "".join(open(os.path.join(D, f), errors="ignore").read() for f in ("main.log", "supplementary.log") if os.path.exists(os.path.join(D, f)))
    v, seen = [], set()
    for key, path, _w in sorted(set(re.findall(r"FIGPLACE (\S+) (\S+) (\S+)", placed_log))):
        t = pdftext(path if os.path.isabs(path) else os.path.join(D, path))
        for pat, what in CODE_PDF + [(CAPS, "action or state name in capitals")]:
            hits = sorted(set(re.findall(pat, t)))
            if hits: seen.update(hits); v.append(f"E5 figure {key} ({os.path.basename(path)}): {what} {hits[:5]}")
    for name in ("main", "supplementary"):
        tex = open(os.path.join(D, name + ".tex")).read() if os.path.exists(os.path.join(D, name + ".tex")) else ""
        if "\\texttt" in tex: v.append(f"E5 {name}.tex: \\texttt (code font) in the manuscript")
        for cap in re.findall(r"\\caption\{(.*?)\}\s*\\label", tex, re.S):
            for m in BANNED_RE.finditer(cap): v.append(f"E4 {name}.tex caption: banned phrase '{m.group(0)}'")
            for m in CAPS.finditer(cap): v.append(f"E5 {name}.tex caption: action or state name in capitals '{m.group(0)}'")
        t = re.split(r"\n\s*(?:R\s?EFERENCES|References)\s*\n", pdftext(os.path.join(D, name + ".pdf")))[0]
        for pat, what in CODE_PDF:
            hits = sorted(set(re.findall(pat, t)) - seen)
            if hits: v.append(f"E5 {name}.pdf: {what} {hits[:6]} in the typeset text (tables, captions or prose)")
        hits = sorted(caps_hits(t) - seen)
        if hits: v.append(f"E5 {name}.pdf: action or state name in capitals {hits[:6]} in the typeset text (tables, captions or prose)")
    return v


def stats(path=MASTER):
    _, blocks = parse(open(path, encoding="utf-8").read()); rows = {}
    for b in blocks:
        if b["table"]: continue
        r = rows.setdefault(b["sec"], [0, 0, 0, 0, 0, 0])
        r[4] += b["text"].count("—")
        for _, s in sentences(b["text"]):
            n, w = nums(s), words(s); r[0] += w; r[1] += n; r[2] += 1; r[3] += w > 30; r[5] = max(r[5], w)
    print(f"{'section':44s} {'words':>6s} {'num/100w':>8s} {'sent':>5s} {'>30w':>5s} {'max w':>6s} {'em—':>4s}")
    for sec, (w, n, k, lg, em, mx) in rows.items():
        print(f"{short(sec, 44):44s} {w:6d} {100 * n / max(w, 1):8.1f} {k:5d} {lg:5d} {mx:6d} {em:4d}")


if __name__ == "__main__":
    if "--hook" in sys.argv:
        try: ev = json.load(sys.stdin)
        except ValueError: sys.exit(0)
        fp = (ev.get("tool_input") or {}).get("file_path") or ""
        if not fp or os.path.realpath(fp) != os.path.realpath(MASTER): sys.exit(0)
        v = master_violations()
        if not v: sys.exit(0)
        print(f"check_prose: {len(v)} violation(s) of PAPER_STYLE_RULES.md section E in draft_sections.md", file=sys.stderr)
        for m in v[:25]: print("  " + m, file=sys.stderr)
        if len(v) > 25: print(f"  … and {len(v) - 25} more: python3 docs/paper/latex/check_prose.py", file=sys.stderr)
        sys.exit(2)
    if "--stats" in sys.argv: stats(); sys.exit(0)
    v = master_violations() + output_violations()
    for m in v: print("FAIL", m)
    print("\nPROSE:", "PASS" if not v else f"{len(v)} violation(s)"); sys.exit(1 if v else 0)
