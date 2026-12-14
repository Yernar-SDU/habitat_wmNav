#!/usr/bin/env python3
"""Build the IEEE Access version of the manuscript from the final BIR master (14 Dec 2026).

The text has one source: source/master.tex (and source/refs.bib), a snapshot of the final BIR text taken on 14 Dec 2026
(the BIR folder stays frozen as the record of that submission). Edit the master, or apply a dated revise script, and rerun:   python3 tools/build_access.py
Writes manuscript/manuscript.tex and manuscript/refs.bib (flat folder: class, fonts, logos and figures sit next to it).

IEEE Access rules applied (template ACCESS_latex_template_20260513, ieeeaccess.ieee.org, Dec 2026):
  double-column ieeeaccess class; abstract one paragraph, 150-250 words, no abbreviations or references;
  index terms in alphabetical order; funding in the first-page footnote; AI use disclosed in the Acknowledgment
  (tool, sections, purpose); biographies after the references; \\EOD after the last paragraph; IEEEtran references.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIR = ROOT / "source"   # text master: snapshot of the final BIR text (14 Dec 2026); edit here
OUT = ROOT / "manuscript"
s = (BIR / "master.tex").read_text()


def between(a, b):
    i = s.index(a) + len(a)
    return s[i:s.index(b, i)]


def words(t):
    t = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", t).replace("--", "-").replace("\\,", " ").replace("\\%", "%")
    return len(t.split())


# ---------------------------------------------------------------- abstract: one paragraph, no headings, no abbreviations
ab = between(r"\begin{abstract}", r"\end{abstract}")
ab = re.sub(r"\\textbf\{(?:Background|Methods|Results|Conclusions):\}\s*", "", ab)
ab = " ".join(l.strip() for l in ab.strip().splitlines() if l.strip())
for a, b in [("the HM3D benchmark", "the Habitat-Matterport 3D benchmark"),
             ("converts HM3D scenes", "converts Habitat-Matterport 3D scenes")]:
    assert ab.count(a) == 1, a
    ab = ab.replace(a, b)
assert "HM3D" not in ab and "\\cite" not in ab
NW = words(ab)
assert 150 <= NW <= 250, NW

# ---------------------------------------------------------------- index terms: alphabetical, IEEE capitalisation
kw = [k.strip() for k in between(r"\begin{keyword}", r"\end{keyword}").split(r"\sep")]
kw = sorted(kw, key=lambda k: k.lower())
PROPER = {"Gazebo", "Habitat"}
kw = [k if (i == 0 or k in PROPER) else k[0].lower() + k[1:] for i, k in enumerate(kw)]
kw[0] = kw[0][0].upper() + kw[0][1:]
KW = ", ".join(kw) + "."

# ---------------------------------------------------------------- body: Introduction ... Conclusion
body = s[s.index(r"\section{Introduction}"):s.index(r"\section*{CRediT")]
body = body.replace("\\suppressfloats[t]\n", "")
body, n = re.subn(r"\\includegraphics\[width=0\.\d+\\textwidth\]", r"\\includegraphics[width=\\columnwidth]", body)
assert n == 6, n


def to_star(t, label):
    j = t.index(r"\label{" + label + "}")
    a = t.rindex(r"\begin{table}[!t]", 0, j)
    b = t.index(r"\end{table}", j)
    return t[:a] + r"\begin{table*}[!t]" + t[a + len(r"\begin{table}[!t]"):b] + r"\end{table*}" + t[b + len(r"\end{table}"):]


body = to_star(body, "tab:conditions")
# Table 2 spans both columns here: widen its text columns to the IEEE text width (about 18 cm instead of 13.7 cm)
old_spec = r"p{2.75cm}>{\raggedright\arraybackslash}p{3.35cm}ccc>{\raggedright\arraybackslash}p{1.45cm}"
assert body.count(old_spec) == 1
body = body.replace(old_spec, r"p{3.6cm}>{\raggedright\arraybackslash}p{5.6cm}ccc>{\raggedright\arraybackslash}p{2.2cm}")
body = to_star(body, "tab:contrasts")
assert body.count(r"\begin{sidewaystable}") == 1
body = body.replace(r"\begin{sidewaystable}", r"\begin{table*}[!t]").replace(r"\end{sidewaystable}", r"\end{table*}")
assert "sidewaystable" not in body and "linenumbers" not in body


# ---------------------------------------------------------------- declarations from the BIR master
def sec(name):
    i = s.index(r"\section*{" + name)
    i = s.index("}", i) + 1
    j = s.find(r"\section*{", i)
    j = j if j != -1 else s.index(r"\bibliographystyle", i)
    return s[i:j].strip()


DATA = sec("Data availability")
FUND = sec("Funding")
assert "github.com/Yernar-SDU/habitat_wmNav" in DATA and "did not receive any specific grant" in FUND
AI = (r"The authors used Claude (Anthropic), through the Claude Code tool, to draft and edit the text of all sections, to "
      r"write and debug the simulation-interface, analysis and figure-generation code, to check the numbers in the text "
      r"against the experimental records, to search the literature, and to obtain an internal pre-submission review. The "
      r"authors reviewed and edited all of this content and take full responsibility for the article.")

TITLE = between(r"\title{", "}\n")
assert TITLE.startswith("Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to Gazebo")
SHORT = "Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to Gazebo"

# Biographies: facts only from the authors. Fields in [brackets] are still to be supplied (see SUBMISSION_CHECKLIST.md).
BIOS = r"""
\begin{IEEEbiographynophoto}{Yernar Akhmetbek}
is a Ph.D. student with the Department of Computer Science, SDU University, Kaskelen, Kazakhstan. [Degrees with university
and year; research interests.]
\end{IEEEbiographynophoto}

\begin{IEEEbiographynophoto}{Ayaulym Parmash}
[Degrees with university and year; current position; research interests.]
\end{IEEEbiographynophoto}

\begin{IEEEbiographynophoto}{Aierke Myrzabayeva}
[Degrees with university and year; current position; research interests.]
\end{IEEEbiographynophoto}

\begin{IEEEbiographynophoto}{Darkhan Zholtayev}
[Degrees with university and year; current position at SDU University; research interests.]
\end{IEEEbiographynophoto}
"""

doc = r"""\documentclass{ieeeaccess}
% IEEE Access version, built by tools/build_access.py from the BIR master; do not edit the text here.
\usepackage{cite}
\usepackage{amsmath,amssymb,amsfonts}
\usepackage{graphicx}
\usepackage{textcomp}
\usepackage{booktabs,array,url,adjustbox}\newsavebox{\tabbox}\setlength{\abovetopsep}{3pt}
\graphicspath{{./}{figures/}}
\hyphenation{Gaze-bo Habi-tat}

\begin{document}
\history{Date of publication xxxx 00, 0000, date of current version xxxx 00, 0000.}
\doi{10.1109/ACCESS.2024.0429000}

\title{""" + TITLE + r"""}
\author{\mbox{\uppercase{Yernar Akhmetbek}\authorrefmark{1}}, \mbox{\uppercase{Ayaulym Parmash}\authorrefmark{1}},
\mbox{\uppercase{Aierke Myrzabayeva}\authorrefmark{1}}, AND \mbox{\uppercase{Darkhan Zholtayev}\authorrefmark{1}}}

\address[1]{Department of Computer Science, SDU University, Kaskelen 040900, Kazakhstan}
\tfootnote{""" + FUND + r"""}

\markboth
{Y. Akhmetbek \headeretal: """ + SHORT + r"""}
{Y. Akhmetbek \headeretal: """ + SHORT + r"""}

\corresp{Corresponding author: Darkhan Zholtayev (e-mail: darkhan.zholtayev@sdu.edu.kz).}

\begin{abstract}
""" + ab + r"""
\end{abstract}

\begin{keywords}
""" + KW + r"""
\end{keywords}

\titlepgskip=-21pt

\maketitle

""" + body.rstrip() + r"""

\section*{Code and Data Availability}
""" + DATA + r"""

\section*{Acknowledgment}
""" + AI + r"""

\bibliographystyle{IEEEtran}
\bibliography{refs}
""" + BIOS + r"""
\EOD

\end{document}
"""
(OUT / "manuscript.tex").write_text(doc)

# ---------------------------------------------------------------- references: IEEEtran prints a note, not a volume, for early access
bib = (BIR / "refs.bib").read_text()
old = "journal={IEEE Robot. Autom. Lett.}, volume={Early access}, year={2026}"
assert bib.count(old) == 1
(OUT / "refs.bib").write_text(bib.replace(old, "journal={IEEE Robot. Autom. Lett.}, year={2026}, note={early access}"))
print(f"wrote manuscript/manuscript.tex (abstract {NW} words; index terms: {KW}) and manuscript/refs.bib")
