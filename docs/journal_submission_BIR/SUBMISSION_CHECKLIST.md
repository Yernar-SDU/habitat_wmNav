# Submission package: Biomimetic Intelligence and Robotics (BIR)

Paper: *Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to Gazebo: Effects of Action Execution,
Perception Cadence and Robot Body*
Authors: Yernar Akhmetbek, Ayaulym Parmash, Aierke Myrzabayeva, Darkhan Zholtayev (corresponding,
darkhan.zholtayev@sdu.edu.kz); all Department of Computer Science, SDU University
Prepared 26 Nov 2026 from the 11 Nov 2026 RA-L draft (`source_2026-11-11/`); final state 4 Dec 2026.

**Journal facts (checked 26 Nov 2026):** Scopus CiteScore 11.5 (2025), Q1 in Control and Systems Engineering (91st
percentile), Computer Science misc. (90th) and Artificial Intelligence (86th); IF 8.6 (ESCI); open access.
**APC fully waived for articles submitted before 31 Dec 2026** (normally USD 1,800).
Submit at https://www.editorialmanager.com/birob/ → article type *Full Length Article*.
Save a dated screenshot of https://www.scopus.com/sourceid/21101147569 for your records.

## Still to do before submitting (only the authors can do these)

- [x] Cover-letter date: 4 December 2026 (`DATE` in `tools/make_documents.py`; change and rerun if you submit later).
- [ ] Follow `UPLOAD/00_SUBMISSION_STEPS.txt`: item type for every file and the text for every form field.
- [x] **Competing-interest form** (done 4 Dec: `UPLOAD/10_Declaration_of_interest.docx`). Elsevier's declarations tool (https://declarations.elsevier.com/) needs a one-time
      passcode sent to your e-mail: choose "I have nothing to declare", download the Word file and upload it as
      "Declaration of Interest Statement".
- [ ] ORCID iDs of all authors (encouraged).
- [ ] Read the final PDF once (`UPLOAD/02_Manuscript.pdf`).
- [ ] Submit before 31 Dec 2026 (APC waiver). Do **not** submit the same paper to any other journal while it is under
      review at BIR.

Done and confirmed by the authors: corresponding author and e-mail, author order (1 Dec), CRediT roles, funding (no
specific grant), generative-AI declaration, public code repository (https://github.com/Yernar-SDU/habitat_wmNav,
public since 1 Dec 2026 after a full-history secret scan).

## Revision of 4 Dec 2026 (final pre-submission check)

The reviewer agent checked the ASCENT edits for consistency and every page of both PDFs. All its findings were verified
against the records before editing. Applied by `tools/revise_round5_2026-12-04.py` plus direct layout edits; the
previous sources are in `backup_2026-12-04_pre_round5/`.
- Abstract and Conclusion: the radius result is now compared like for like. Against C0, the matched protocol is 3.8
  points below Habitat with the 0.18 m body (not significant) and 8.0 points below with the 0.23 m body (Holm p = 0.046).
  The 1.4-point figure is the comparison with the same front end in both simulators. ASCENT: 6.0 points below its native
  evaluation, 5.5 of them already inside Habitat (native − Habitat ROS server). The unused abbreviation "(ObjectNav)" was
  dropped; the abstract is 249 words.
- Section 6.8: new episode-level intervals: ASCENT C2-ps − native −6.0 [−11.3, −0.7]; VLFM +2.5 [−2.8, +8.5]. The
  server effect for ASCENT is now "probably" (McNemar p = 0.052). "Habitat" → "Habitat ROS server" wherever that is the
  reference (text, Fig. 6 panel label, Tables S11 and S12, Section S4.8). Native rows added to Table S11; native values
  in parentheses in Table S12.
- Cover letter aligned with the abstract; supplement page count (16).
- Supplement bookkeeping: Table S16 in the contents list and caption (VLFM and ASCENT), run counts in Section S4.10.
- Layout: Table 2 rebuilt with ragged-right columns (no hyphenated codes, no overfull lines), space between captions and
  top rules; the empty page 2 removed (Fig. 1 now cited in the first Introduction paragraph and placed on page 3);
  Table 3 overfull fixed; reference [34] prints "IEEE Robot. Autom. Lett. Early access (2026)"; proper nouns in reference
  titles protected (ObjectNav, Habitat-Matterport 3D, 3D, LLM, Sim2Real, Sim-2-Sim, Gazebo Harmonic, Robot Operating
  System 2, Segment Anything); Tables S6, S8, S11 and S15 full width (no longer shrunk to 4–5 pt); Table S16 narrowed
  to fit its column and placed directly after its section.
- Fig. 6 redrawn with `habitat_wmNav/docs/paper/make_print_figures_bir.py fig17` (label "minus Habitat ROS server").
- Humanizer pass on the final text (all 26 patterns of blader/humanizer 3.1.0; `tools/revise_round6_humanizer_2026-12-04.py`).
  The word-level scan of manuscript, supplement and cover letter was clean. Fixed in the manuscript: a sentence repeating
  its heading (Perception cadence), a sentence announcing Fig. 5, a closer restating the −1.4 result, a repeated claim and
  re-definition of "false-positive stop", a staged opener in the Introduction, "contributions … are as follows" with bold
  numerals, and Title Case top-level headings (now sentence case). No fact or number changed. The supplement needed no edit.
  The skill is now also installed as a personal skill (`~/.claude/skills/humanizer/`), because the plugin's root-level
  skill was not loaded.

- Final file check (4 Dec): every upload file verified (see `UPLOAD/00_FILE_LOCATIONS_AND_CHECKS.txt`). Data release fixed:
  6,374 per-episode records and `logs/gz/path_steps.csv` that the data-availability statement promises were not on GitHub;
  committed (54c5b61, fe227cc). A fresh clone now recomputes Tables 3 and 4, Fig. 6, the native evaluations and the
  supplement tables identically.

## Revisions of 29 Nov – 1 Dec 2026 (reviewer-requested experiments)

- Run: contact-abort with one observation per action (2 repeats), C2-ps with the 0.23 m body (2 repeats), and VLFM and
  ASCENT in their native habitat-lab evaluation (2 repeats each, identical outcomes). Applied by
  `tools/revise_round3_2026-11-30.py`, `tools/revise_round4a_2026-11-30.py` and direct edits; Holm family now 21
  contrasts (`habitat_wmNav/docs/paper/make_clustered_stats.py`); Table S16 added.
- Results: no detectable executor × cadence interaction (+0.4 points [−5.4, +6.3]); the 0.23 m body lowers C2-ps by 4.2
  points (not significant) and puts it 8.0 points below C0 (significant); native VLFM agrees with the Habitat ROS server
  within 1 point; native ASCENT is 5.5 points above it.
- Aierke Myrzabayeva added as third author (1 Dec); abstract restored to the authors' preferred version with minimal fixes.

## Revision of 29 Nov 2026 (independent review + humanizer pass)

An independent reviewer agent (no prior knowledge of the paper) recommended *major revision* (10 major, 23 minor items).
Its factual claims were checked against the sources; it was right on ROS-X-Habitat's authors, ApexNav's published 76.2 %
and MINCO, RPV (Spot only), the H-ROS FP count in S11/S12, the ride-up and quarantine inconsistencies and five missing
references, and wrong on SEEK (it does use Gazebo) and the C2-ps contact rounding. Applied by
`tools/revise_2026-11-29.py` and `tools/revise_round2_2026-11-29.py` (manuscript) and direct edits (supplement); backup of
the previous version in `backup_2026-11-26_pre_review/`. Main changes:
- New title (above). Abstract rewritten as a structured abstract (≤ 250 words).
- No "vanishes / no effect / is not the cause": every non-significant result is stated with its interval
  (matched protocol with the same front end: −1.4 points, losses > 6.0 excluded).
- New statistics: scene-cluster bootstrap CIs, scene-level sign-flip tests, Holm adjustment (new Table 3).
- Run-to-run variation: synchronous release removes most of Habitat's run-to-run variation but little of Gazebo's
  (C2-ps-sync repeats agree on 84.0–86.5 %), so most of Gazebo's variation comes from the simulation loop itself.
- Condition table (Table 2); executor contract split into robot-implementable parts and simulation scaffolding;
  TurtleBot executor, reset mechanism, success rule, path length and 4 Hz rationale stated; limitations extended.
- Humanizer (blader/humanizer 3.1.0, enabled in all sessions): staged contrasts, closers, run-ups and long sentences
  removed; new sentences checked against the banned-phrase list of `habitat_wmNav/docs/paper/latex/check_prose.py`.
- AI-use statement in Elsevier's form plus one Methods sentence on AI-assisted software (confirmed by the authors).

## What changed against the RA-L draft

1. Elsevier `elsarticle` layout: title page with SDU affiliation, structured abstract, 7 keywords, single column with
   line numbers, numbered references (`elsarticle-num`).
2. **Novelty claims corrected** after the prior-art check: removed "no HM3D scene has been run in Gazebo before" and
   "Gazebo VLM-navigation systems are demonstrations or are evaluated in Habitat". Added the CMU exploration
   development environment (Matterport3D in Gazebo), SONAR (MP3D ObjectNav in Gazebo), SSR-ZSON (HM3D/MP3D in a combined
   Habitat–Gazebo simulation), NaVILA and HumanoidVLN (physics VLN in Isaac Sim), RPV (Habitat-to-real ObjectNav,
   8.4-point gap) and ROS-X-Habitat's Gazebo demo. The claim is now: first study to run the *same unmodified agents in
   both simulators on identical episodes* and trace the difference to its causes. RTNav is discussed as related evidence.
3. Section references: IEEE "Sec. V-A" → `\ref`; the broken "App. A / App. C" pointers now go to supplementary
   sections.
4. Results table set landscape (Table 4).
5. Declarations added before the references (CRediT, competing interest, funding, data availability, generative AI).
6. Supplementary material: authors added, sections numbered S1–S6, cross-references to the main text use the new
   section numbers, captions for the four videos (Section S6).

## Files

| Upload as | File |
|---|---|
| Steps and form text | `UPLOAD/00_SUBMISSION_STEPS.txt` |
| Where every file is, and the check results | `UPLOAD/00_FILE_LOCATIONS_AND_CHECKS.txt` |
| LaTeX source files (one archive) | `UPLOAD/01_Manuscript_LaTeX_source.zip` (flat: tex, bib, bbl, 6 figures; EM cannot process subfolders; compiles on its own) |
| Manuscript PDF (for checking) | `UPLOAD/02_Manuscript.pdf` (32 pages) |
| Title page | `UPLOAD/11_Title_page.docx` (title, authors, affiliation, corresponding author; BIR review is single-anonymized) |
| Highlights | `UPLOAD/03_Highlights.docx` (5 bullets, 67–78 characters each) |
| Graphical abstract | `UPLOAD/04_Graphical_abstract.tif` (2656 × 1062 px; PDF in `graphical_abstract/`) |
| Figures 1–6 | `UPLOAD/05_Figure_1..6.pdf` (vector; 600-dpi TIFF versions in `figures_separate/`) |
| Supplementary material | `UPLOAD/06_Supplementary_material.pdf` (16 pages; source zip `06b_...` next to it) |
| Supplementary videos S1–S4 | `UPLOAD/07_Video_S*.mp4` (50 MB in total) with a still frame each |
| Cover letter | `UPLOAD/08_Cover_letter.docx` |
| Declarations (text) | `UPLOAD/09_Declarations_text.docx` |

`Overleaf_manuscript.zip` = the manuscript source; upload to Overleaf with *New Project → Upload Project*.

## Rebuild after an edit

The masters are `manuscript/manuscript.tex`, `manuscript/refs.bib` and `supplementary/supplementary.tex`; edit them
directly or with a new dated `tools/revise_*.py` script. Do not run `tools/build_bir.py`: it is the original RA-L
conversion and would overwrite the masters (it refuses without `--force`).

```bash
cd ~/Desktop/habitat_wmNAV/journal_submission_BIR
(cd manuscript && ~/bin/tectonic -X compile manuscript.tex --keep-intermediates --keep-logs)
(cd supplementary && ~/bin/tectonic -X compile supplementary.tex --keep-logs)
/tmp/docvenv/bin/python tools/make_documents.py documents     # highlights, cover letter, declarations (needs python-docx)
~/miniconda3/envs/apexnav/bin/python tools/make_graphical_abstract.py graphical_abstract/Graphical_abstract \
    ../habitat_wmNav/docs/presentation/img/cylinder.jpg ../habitat_wmNav/docs/presentation/img/turtlebot.jpg
# a manuscript figure, e.g. Fig. 6 (fig17), from the repository root:
#   FIGDIR=/tmp/figs ~/miniconda3/envs/apexnav/bin/python docs/paper/make_print_figures_bir.py fig17
```
Then refresh the files in `UPLOAD/` (see the table above) and check the abstract word count (≤ 250). Keep the LaTeX
zip flat (no folders): Elsevier's Editorial Manager cannot process subfolders, and the .tex finds the figures through
`\graphicspath{{./}{figures/}}` both flat and in `manuscript/figures/`.
