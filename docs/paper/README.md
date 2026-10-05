# Paper draft — where everything is (29 Sep 2026)

**Read these first**
- Browser version (private artifact, all figures/tables/videos inline): https://claude.ai/artifact/GnUj9FrrAzH1WnHpNjQThx — rebuilt by `make_html.py` (`html/draft.html`).
- `DRAFT_main_2026-09-22.pdf` — the manuscript (IEEEtran journal format, 10 pages incl. references; RA-L limit 8 + 2).
- `DRAFT_supplementary_2026-09-22.pdf` — supplementary tables S1–S6 and figures S1–S5 (7 pages).

**Editing master (Markdown, all prose)** — `draft_sections.md` (§1 Introduction … §8 Conclusion, Abstract, Appendix A).
Everything in the PDFs is generated from it plus the generated tables; edit here, never in `latex/main.tex`.

**Rebuild** (conda env `tex`, apexnav env for tables/figures):
```bash
~/miniconda3/envs/apexnav/bin/python gazebo_track/analysis/paper_tables.py          # tables -> docs/paper/tables/
~/miniconda3/envs/apexnav/bin/python docs/paper/make_headline.py                     # headline table T3c + Fig. 2 (decomposition, paired CIs)
~/miniconda3/envs/apexnav/bin/python docs/paper/make_print_figures.py                # Figs. 1, 3 (executor), 4 (renderer), S7 at print width
PRINT=1 NOTITLE=1 FIGDIR=docs/paper/latex/figures ~/miniconda3/envs/apexnav/bin/python docs/paper/make_result_figures.py   # supplement figures (also make_prelim_figures.py, make_fig_matching.py)
~/miniconda3/envs/apexnav/bin/python docs/paper/make_result_figures.py               # titled figures -> docs/paper/figures/
NOTITLE=1 FIGDIR=docs/paper/latex/figures ~/miniconda3/envs/apexnav/bin/python docs/paper/make_result_figures.py   # untitled for LaTeX
python3 docs/paper/latex/build_tex.py && (cd docs/paper/latex && ~/miniconda3/envs/tex/bin/tectonic --keep-logs main.tex && ~/miniconda3/envs/tex/bin/tectonic --keep-logs supplementary.tex && python3 check_paper.py)
```
(`make_prelim_figures.py`, `make_fig_overview.py`, `make_fig_executor.py`, `make_fig_matching.py` produce Figs. 4/5, 1, 3, 2 the same way.)

**Supporting material**
- `PAPER_PLAN.md` — thesis, contributions, table/figure inventory with status, statistics, numbers in hand, experiment queue, writing status.
- `tables/` — generated Markdown tables (T2 scene 00861, T3 subset headline, T4–T5, T6 collision, T7 pose, T8 renderer, T9 repeats), `paired_subset.csv`, `numbers.json`.
- `figures/` — all figures as PNG + PDF (titled versions); `latex/figures/` the untitled copies used in the PDFs.
- `videos/` — time-lapse navigation videos (wedge vs contract, false-positive stop, render swap); `make_videos.py`.
- `refs.bib` — bibliography (all entries verified 19 Sep 2026).
- `ARTIFACT_RELEASE.md` — code/data release checklist.
- `../../SETUP_NOTES.md` — dated evidence trail of every run and fix; `../../GAZEBO_TRACK_PLAN.md` — protocol and conditions.

**Status**: results final except the render-swap condition (repeat 1 finishes ≈ 15:00 today, repeat 2 ≈ 01:30 tomorrow); then
author list, an internal review read, and the release checklist remain.

**29 Sep 2026 review**: main paper 8 pages incl. references (RA-L limit), supplement 7 pages; Overleaf package `overleaf/` + `overleaf_does_it_survive_physics_2026-09-29.zip` (regenerate after every rebuild). Pre-review state in `backup_2026-09-29_pre_review/`. The html reading page (`make_html.py`) has not been updated to the new structure.
