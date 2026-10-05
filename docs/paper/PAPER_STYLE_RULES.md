# Paper style rules — what every edit of the manuscript must satisfy

These rules are checked automatically by `python3 docs/paper/latex/check_paper.py` (run it after every rebuild; it exits
non-zero on a violation and prints the offending item). Rules marked (manual) are for the author's read-through.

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
   for the author block). The supplement is unlimited.
8b. **Supplement numbering is positional.** LaTeX numbers supplement floats in source order, so `SUPP_FIGS` / `SUPP_TABS` in
   `build_tex.py` must list them in the order they are emitted, and any S-number typed by hand in `draft_sections.md` (the
   infrastructure-fault table, which has no label) must be rechecked after every change. The checker compares the mapping with the
   order of the labelled floats in `supplementary.tex`.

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
14. Sentences under ~30 words; no more than one number-heavy sentence in a row without a plain-language sentence.

## D. Process
15. Edit the Markdown master (`draft_sections.md`), never `main.tex`; regenerate tables and figures with the scripts; rebuild;
    run the checker; look at every page that changed once (`pdftoppm -r 110`).
16. Record the change in `SETUP_NOTES.md` (dated) and, if it changes a claim, in `PAPER_PLAN.md` §1.
17. **Raw TeX that bypasses the escaper must be escaped by hand.** `SHORT_HEAD` in `build_tex.py` holds TeX that is emitted
    verbatim, so every `%` in it needs a backslash; an unescaped one comments out the row and the build dies with
    "Misplaced \noalign". The checker verifies the values of that table.
