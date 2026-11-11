# Paper style rules — what every edit of the manuscript must satisfy

These rules are checked automatically by `python3 docs/paper/latex/check_paper.py` (run it after every rebuild; it exits
non-zero on a violation and prints the offending item). Rules marked (manual) are for the author's read-through.
**Automation (9 Nov 2026).** `bash docs/paper/latex/make_paper.sh` builds, compiles and checks in one step. Two Claude Code hooks
in the project's `.claude/settings.json` run the checks without being asked: after every edit of `draft_sections.md` the prose
rules of section E (`check_prose.py --hook`, seconds), and at the end of every turn in which a paper source changed the full
`make_paper.sh` (a failure blocks the end of the turn once). Project hooks load in a session started at the repository root.

## A. Legibility (the reader must never need to zoom)
1. **Figure text ≥ 6 pt as printed.** Effective size = font size in the figure × (placed width / native width). Draw figures at
   print width — 7.1 in for two-column (`figure*`) and 3.4 in for one-column (`figure`) — with 7–8 pt fonts (6.5 pt minimum for tick
   labels), so the placed scale is ≈ 1.0. Never draw at 12 in and shrink. The checker reads native widths from the figure PDFs
   and placement widths from `main.tex` and flags any figure with scale < 0.85.
2. **Table text ≥ 6 pt as printed.** Tables are set in `\scriptsize` (7 pt); `adjustbox` may shrink a table by at most 15 %
   (checker: natural width / placed width, from `TABLEWIDTH` lines in `build.log`). If a table does not fit: drop columns that
   the text already quotes, shorten row labels, split into two tables, or move to the supplement — never shrink further.
3. **No overlaps.** Sub-panels, legends, annotations and axis labels must not touch or cover each other or the panel edges
   (manual: inspect every regenerated figure at 100 % once). Every text box must contain its text with padding.
4. **Frames and photographs** keep their aspect ratio; side-by-side images have a visible gap (≥ 4 px at native size).
4b. **A figure never carries its own number or a title that repeats the caption.** Generation scripts must gate every
   `suptitle`/`set_title("Fig. N — …")` on the `NOTITLE` environment variable; the figures under `docs/paper/latex/figures/` are
   always generated with `NOTITLE=1`. The checker extracts the text of every placed figure and fails on a "Fig. N" inside it.

## B. Structure and numbering
4c. **Labels inside a figure are content, not decoration:** if a label needs more than ~15 characters per line to sit in the
   space available, shorten it and move the full form into the caption.
5. Figures and tables are referenced only through `\ref` (the builder converts "Fig. N" / "Table N" in the Markdown master); the
   checker flags any literal "Fig. 3" or "Table 2" in `main.tex` that is not a `\ref`.
6. Every figure and table in the main text is cited in the text at least once, and appears after (or on the page of) its first
   citation. Supplement items are cited as S-numbers.
7. Captions are one to three sentences: what is shown, then what to notice. No abbreviations that the caption does not expand.
8. Page budget: **RA-L's limit is 8 pages including references**; the checker fails above 8 (met 29 Sep 2026 with ≈0.4 column to spare
   for the author block; after the restructure of 11 Nov 2026, 0.32 column to spare, 0.19 with a four-author block and
   affiliation notes). The supplement is unlimited.
8b. **Supplement numbering is positional.** LaTeX numbers supplement floats in source order, so `SUPP_FIGS` / `SUPP_TABS` in
   `build_tex.py` must list them in the order they are emitted, and any S-number typed by hand in `draft_sections.md` (the
   infrastructure-fault table, which has no label) must be rechecked after every change. The checker compares the mapping with the
   order of the labelled floats in `supplementary.tex`.
8c. **Appendices cite no references and no main-text floats.** The supplement is compiled on its own, without a bibliography and
   without the main floats, so a `[key]` citation or a "Fig. 13" in an appendix typesets as "?" (the builder turns both into
   `\cite` / `\ref`). Name the work in words, or point to the main text by section. The checker counts undefined references and
   citations in the supplement's logs as well as the main paper's (rule 10).

## C. Text hygiene
9. No working markers or unresolved cross-references in the manuscript: `[prelim]`, `in progress`, `TODO`, `VERIFY`, `XXX`, `??`,
   `§6.x`. Multi-float references ("Tables 3 and 5") must convert **both** numbers; the checker flags a half-converted one.
9b. Internal run names (`c2g`, `E-B`, `c2s`) never appear in the manuscript; conditions are C0–C3, C2-hr, C2-ps and R.
10. Every citation key exists in `refs.bib` and every bibliography entry has title, author, year (checker: undefined citations,
    `VERIFY` notes in the bib).
11. Numbers: one decimal for percentages and SPL, rounded half up (73.25 → 73.3; `hu()` in `paper_tables.py`, `f1()` in `make_headline.py`), integers for counts; a mean is always followed by ± sd or a CI with the sample
    size stated once per table. The same quantity has the same value everywhere (checker: SR/SPL headline numbers in the abstract,
    §1, §6 and the plan must match `docs/paper/tables/numbers.json`).
12. Units with a thin space (`0.25\,m`, `92.9\,\%`), en dash for ranges (64–76), minus sign `−` in numbers, straight quotes never
   (the builder converts "…" to typographic quotes). Section references are written §N.M in the master and typeset as Sec. VI-D.
13. Terminology is fixed: *executor*, *blocked move*, *wedge* (≥ 10 blocked forwards), *false-positive stop*, *perception cadence*,
    *repeat* (not "run") for repeated conditions, condition codes C0–C3, C2-ps, C2-hr. Introduce each at first use.
14. Sentences under ~30 words; no more than one number-heavy sentence in a row without a plain-language sentence (now checked
    automatically by E6 and E7).

## D. Process
15. Edit the Markdown master (`draft_sections.md`), never `main.tex`; regenerate tables and figures with the scripts; rebuild and
    check with `bash docs/paper/latex/make_paper.sh`; look at every page that changed once (`pdftoppm -r 110`).
16. Record the change in `SETUP_NOTES.md` (dated) and, if it changes a claim, in `PAPER_PLAN.md` §1.
17. **Raw TeX that bypasses the escaper must be escaped by hand.** `SHORT_HEAD` in `build_tex.py` holds TeX that is emitted
    verbatim, so every `%` in it needs a backslash; an unescaped one comments out the row and the build dies with
    "Misplaced \noalign". The checker verifies the values of that table.

## E. Readability and register (review of 9 Nov 2026; `latex/check_prose.py`, also run by `check_paper.py` as rule 14)
Checked on the master from "## 1." on. Citations, section and float references, condition codes (C0–C4, C2-ps, H-ROS, …) and
names that contain digits (ROS 2, TurtleBot 4, BLIP-2, YOLOv7, HM3D, scene ids) are not counted as numbers; a range (43–48) or a
resolution (640×480) counts as one number.
- **E1 Section order:** I Introduction (with related work), II Simulation Environments, III State-of-the-Art Navigation Models,
  IV Executing Discrete Actions on a Physical Body, V Experiments, VI Results and Analysis, VII Discussion, VIII Conclusion.
  No stand-alone related-work section.
- **E2 Contributions last:** exactly one contributions paragraph; it closes the Introduction (a one-line roadmap may end it), and
  no citation follows the word "contributions". The Introduction cites at least 30 distinct works, because it carries the
  related work: background (Habitat, HM3D, protocol) → classic methods → semantic and VLM methods → the missing physics
  evaluation → our methodology → contributions.
- **E3 Abstract:** 150–220 words; the first sentence states the current state of research (no we/our/this work, no numbers);
  at most 4 numbers; no citations; no "We ask" / "We argue".
- **E4 Register:** no rhetorical first person (we ask, we argue, we believe), no colloquialisms (the whole story, the usual
  suspect), no contractions, and none of the AI-writing tells listed in `check_prose.py` (crucial, pivotal, delve, underscore,
  showcase, highlight, enhance, robust, additionally, serves as, not only … but, …). Also checked in the master's headings and in
  figure and table captions.
- **E5 No code text:** no code spans, identifiers (MOVE_FORWARD, slam_toolbox, distance_to_goal), assignments (x=y), topic paths
  (/habitat/) or action and state names in capitals (STOP, INIT). Write the thing in words: "the forward action", "SLAM
  Toolbox", "habitat-lab's distance-to-goal measure", "wall sliding disabled". Also checked in the master's headings, in the
  built PDFs (tables come from `tables/*.md`), in every placed figure (pdftotext) and for `\texttt` in the TeX.
- **E6 Numbers:** at most 4 numbers per sentence (6 in the supplement); never two sentences in a row with 3 or more; at most 6
  numbers per 100 words per subsection in Sections IV–VI and 4 elsewhere. Report the finding in words, give the one or two numbers
  that carry it, and leave CIs, p-values and per-repeat ranges to the tables.
- **E7 Sentence length:** no sentence above 40 words; at most 15 % of a section's sentences above 30 words.
- **E8 Dashes:** at most 2 em dashes per paragraph; prefer a comma, colon or a new sentence.
