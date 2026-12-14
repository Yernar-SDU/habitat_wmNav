#!/usr/bin/env python3
"""IEEE Access supplement from the BIR supplement (single source):  python3 tools/build_supplement_access.py
Only the references to the main text change: IEEE Access numbers sections with Roman numerals (tables stay Arabic)."""
import shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT.parent / "journal_submission_BIR" / "supplementary"
OUT = ROOT / "supplementary"
s = (SRC / "supplementary.tex").read_text()
for old, new, n in [("Section 4 of the main text", "Section~IV of the main text", 3), ("Section 6.5 of the main text", "Section~VI-E of the main text", 1)]:
    assert s.count(old) == n, (old, s.count(old))
    s = s.replace(old, new)
assert "of the main text" in s and "Section 4 of" not in s
(OUT / "supplementary.tex").write_text(s)
if (OUT / "figures").exists():
    shutil.rmtree(OUT / "figures")
shutil.copytree(SRC / "figures", OUT / "figures")
print("wrote supplementary/supplementary.tex and supplementary/figures/")
