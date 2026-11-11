#!/usr/bin/env python3
"""Validate the built manuscript against docs/paper/PAPER_STYLE_RULES.md. Run after build_tex.py + `tectonic --keep-logs main.tex`
(the TABLEWIDTH/FIGPLACE lines live in main.log):  python3 docs/paper/latex/check_paper.py   (exit 1 on any violation)"""
import os, re, subprocess, sys, json
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D); sys.path.insert(0, D); bad = []
PAGE_LIMIT = 8   # RA-L: 8 pages including references
def fail(m): bad.append(m); print("FAIL", m)
def ok(m): print("ok  ", m)
log = open("main.log", errors="ignore").read() if os.path.exists("main.log") else ""; log += open("build.log", errors="ignore").read(); tex = open("main.tex").read()
# 1. page budget
pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", "main.pdf"], capture_output=True, text=True).stdout).group(1))
(ok if pages <= PAGE_LIMIT else fail)(f"main paper {pages} pages (RA-L limit {PAGE_LIMIT}, references included)")
# 2. undefined references / citations, in the supplement too: it has no bibliography and no main floats, so a citation or a
#    main-float reference left in an appendix (rule 8c) is undefined only in supplementary.log
UNDEF = r"(Reference|Citation) `[^']+' .* undefined"
slogs = "".join(open(f, errors="ignore").read() for f in ("supplementary.log", "build_supp.log") if os.path.exists(f))
n_undef, s_undef = len(re.findall(UNDEF, log)), len(re.findall(UNDEF, slogs))
(ok if n_undef + s_undef == 0 else fail)(f"{n_undef} undefined references/citations in the main paper, {s_undef} in the supplement")
# 3. figure effective scale: native width from the PDF, placed width from FIGPLACE
TEXTW, COLW = 7.16, 3.5   # IEEEtran journal, inches
for key, path, width in re.findall(r"FIGPLACE (\S+) (\S+) (\S+)", log):
    w = width.replace("\\", ""); m = re.match(r"([\d.]*)(textwidth|columnwidth)", w)
    if m: placed = float(m.group(1) or 1.0) * (TEXTW if m.group(2) == "textwidth" else COLW)
    else: placed = float(re.match(r"([\d.]+)in", w).group(1))
    info = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout; ps = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info)
    native = float(ps.group(1)) / 72; scale = placed / native
    (ok if scale >= 0.85 else fail)(f"{key} ({os.path.basename(path)}): native {native:.1f} in placed {placed:.2f} in -> scale {scale:.2f} (fonts of 7 pt print as {7*scale:.1f} pt)")
# 4. table shrink factor from TABLEWIDTH lines
for lab, w, of, tot in re.findall(r"TABLEWIDTH (\S+) ([\d.]+)pt (of) ([\d.]+)pt", log):
    sc = min(1.0, float(tot) / float(w)); (ok if sc >= 0.85 else fail)(f"table {lab}: natural {float(w)/72.27:.2f} in vs {float(tot)/72.27:.2f} in -> scale {sc:.2f}")
# 5. markers and literal float numbers
for pat, msg in [(r"\[prelim", "[prelim] marker"), (r"in progress", "'in progress' marker"), (r"\bTODO\b|VERIFY|XXX", "TODO/VERIFY/XXX"), (r"(?<!~\\ref\{)\b(Fig|Table)\.? [0-9]+\b", "literal figure/table number (use \\ref)")]:
    hits = [m.group(0) for m in re.finditer(pat, tex)]
    hits = [h for h in hits if not (pat.startswith("(?<!") and re.search(r"(Table|Fig\.) S\d", h))]
    (ok if not hits else fail)(f"{msg}: {len(hits)} in main.tex" + (f" e.g. {hits[:3]}" if hits else ""))
# 6. every float label referenced
labels = re.findall(r"\\label\{((?:fig|tab:)[^}]+)\}", tex); refs = set(re.findall(r"\\ref\{([^}]+)\}", tex))
un = [l for l in labels if l not in refs]; (ok if not un else fail)(f"floats never referenced: {un}")
# 7. headline numbers consistent with numbers.json
N = json.load(open("../tables/numbers.json")); hab = N["subset"]["habitat_C0"]["SR"]; txt = subprocess.run(["pdftotext", "main.pdf", "-"], capture_output=True, text=True).stdout
(ok if f"{hab}" in txt else fail)(f"Habitat headline SR {hab} appears in the text")
# 8. bibliography VERIFY notes
nv = open("refs.bib").read().count("VERIFY"); (ok if nv == 0 else fail)(f"{nv} VERIFY notes in refs.bib")
# 9. supplement numbering: the S-numbers the main text cites must match the order the supplement typesets them in
def supp_numbering():
    src = open("supplementary.tex").read(); build = open("build_tex.py").read(); bad2 = []
    for env, mapping in (("table", "SUPP_TABS"), ("figure", "SUPP_FIGS")):
        order, n = {}, 0
        for m in re.finditer(r"\\begin\{" + env + r"\*?\}(.*?)\\end\{" + env + r"\*?\}", src, re.S):
            n += 1
            lab = re.search(r"\\label\{([^}]+)\}", m.group(1))
            if lab: order[lab.group(1)] = "S%d" % n
        block = re.search(mapping + r" = \{([^}]*)\}", build)
        want = dict(re.findall(r'"([^"]+)": "(S\d+)"', block.group(1))) if block else {}
        for lab, sn in want.items():
            got = order.get(lab)
            if got and got != sn: bad2.append("%s: main text cites %s, supplement typesets %s" % (lab, sn, got))
    return bad2
sn_bad = supp_numbering(); (ok if not sn_bad else fail)("supplement S-numbers match the main text" + ("" if not sn_bad else ": " + "; ".join(sn_bad)))

# 10. a figure must not carry its own "Fig. N" title: the caption owns the number (matplotlib suptitle left in by accident)
titled = []
_slog = open("supplementary.log", errors="ignore").read() if os.path.exists("supplementary.log") else ""
for key, path, _w in re.findall(r"FIGPLACE (\S+) (\S+) (\S+)", log + _slog):
    t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
    if re.search(r"\b(Fig\.|Figure|Table)\s?\d+\b", t): titled.append(f"{key} ({os.path.basename(path)})")
(ok if not titled else fail)("no figure carries its own figure number" + ("" if not titled else ": " + ", ".join(sorted(set(titled)))))
# 11. unresolved cross-reference placeholders ("§6.x") and half-converted multi-float references
both = tex + open("supplementary.tex").read()
ph = re.findall(r"\\S\d+\.x|§\d+\.x", both); (ok if not ph else fail)(f"{len(ph)} unresolved section placeholders (\\S6.x)")
half = re.findall(r"(?:Tables|Figs\.)~\\ref\{[^}]+\}(?:,| and) \d+", both)
(ok if not half else fail)("multi-float references all use \\ref" + ("" if not half else ": " + "; ".join(half)))
# 12. raw TeX injected into table headers must escape %  (an unescaped % comments out the row and breaks the alignment)
raw = re.search(r"^SHORT_HEAD = \{(.*)\}", open("build_tex.py").read(), re.M)
vals = re.findall(r'"[^"]*"\s*:\s*r?"([^"]*)"', raw.group(1)) if raw else []
badpc = [v for v in vals if re.search(r"(?<!\\)%", v)]
(ok if not badpc else fail)("table-header TeX escapes every %" + ("" if not badpc else ": " + ", ".join(badpc)))

# 13. the supplement obeys the same legibility rules (its floats are the ones that get forgotten)
slog = open("supplementary.log", errors="ignore").read() if os.path.exists("supplementary.log") else ""
for key, path, width in re.findall(r"FIGPLACE (\S+) (\S+) (\S+)", slog):
    w = width.replace("\\", ""); m = re.match(r"([\d.]*)(textwidth|columnwidth)", w)
    placed = float(m.group(1) or 1.0) * (TEXTW if m.group(2) == "textwidth" else COLW) if m else float(re.match(r"([\d.]+)in", w).group(1))
    info = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout; ps = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info)
    native = float(ps.group(1)) / 72; sc = placed / native
    (ok if sc >= 0.85 else fail)(f"supplement {key} ({os.path.basename(path)}): scale {sc:.2f}")
for lab, w, _of, tot in re.findall(r"TABLEWIDTH (\S+) ([\d.]+)pt (of) ([\d.]+)pt", slog):
    sc = min(1.0, float(tot) / float(w)); (ok if sc >= 0.85 else fail)(f"supplement table {lab}: scale {sc:.2f}")

# 14. prose rules E1-E8 on the master and code text in the built output (check_prose.py, PAPER_STYLE_RULES.md section E)
import check_prose
pv = check_prose.master_violations() + check_prose.output_violations(log + slog)
for m in pv: fail(m)
if not pv: ok("prose rules E1-E8: section order, contributions last, abstract, banned phrases, no code text, number density, sentence length")

print("\nRESULT:", "PASS" if not bad else f"{len(bad)} violation(s)"); sys.exit(1 if bad else 0)
