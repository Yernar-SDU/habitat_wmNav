# Submission package: Biomimetic Intelligence and Robotics (BIR)

Paper: *Does It Survive Physics? A Habitat-to-Gazebo Transfer Study of Vision–Language Object Navigation*
Authors: Yernar Akhmetbek, Darkhan Zholtayev, Ayaulym Parmash (Department of Computer Science, SDU University)
Prepared 26 Nov 2026 from the 11 Nov 2026 RA-L draft (`source_2026-11-11/`).

**Journal facts (checked 26 Nov 2026):** Scopus CiteScore 11.5 (2025), Q1 in Control and Systems Engineering (91st
percentile), Computer Science misc. (90th) and Artificial Intelligence (86th); IF 8.6 (ESCI); open access.
**APC fully waived for articles submitted before 31 Dec 2026** (normally USD 1,800).
Submit at https://www.editorialmanager.com/birob/ → article type *Full Length Article*.
Save a dated screenshot of https://www.scopus.com/sourceid/21101147569 for your records.

## Still to do before submitting (only the authors can do these)

- [ ] **Corresponding author and e-mail.** The manuscript currently names Darkhan Zholtayev (as in your MDPI paper) with
      the placeholder `EMAIL-TO-BE-ADDED`. Change both in `tools/build_bir.py` (`EMAIL = ...` and `\corref{cor1}`), and in
      `documents/Cover_letter.docx` (signature, e-mail, date).
- [ ] **CRediT roles.** Check the statement at the end of the manuscript; Ayaulym Parmash's roles (Validation,
      Writing – review & editing) are a guess.
- [ ] **Funding.** The manuscript says the work received no specific grant. Replace it if there is a grant (with number).
- [ ] **Generative-AI declaration.** Required by Elsevier; check that the wording matches how the tool was used.
- [ ] **Code link must work.** The data statement points to https://github.com/Yernar-SDU/habitat_wmNav, which is not
      publicly reachable now (private or access removed). Make it public, or change the URL (optionally archive a release
      on Zenodo and cite its DOI).
- [ ] **Competing-interest form.** Generate it with Elsevier's declarations tool (paste the text from
      `documents/Declarations.docx`), save as .docx and upload it.
- [ ] ORCID iDs of all authors (encouraged).
- [ ] Read the whole PDF once (`manuscript/manuscript.pdf`).
- [ ] Do **not** submit the same paper to any other journal while it is under review at BIR.

## Revision of 29 Nov 2026 (independent review + humanizer pass)

An independent reviewer agent (no prior knowledge of the paper) recommended *major revision* (10 major, 23 minor items).
Its factual claims were checked against the sources; it was right on ROS-X-Habitat's authors, ApexNav's published 76.2 %
and MINCO, RPV (Spot only), the H-ROS FP count in S11/S12, the ride-up and quarantine inconsistencies and five missing
references, and wrong on SEEK (it does use Gazebo) and the C2-ps contact rounding. Applied by
`tools/revise_2026-11-29.py` (manuscript) and direct edits (supplement); backup of the previous version in
`backup_2026-11-26_pre_review/`. Main changes:
- New title: *Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to Gazebo: Effects of Action Execution,
  Perception Cadence and Robot Body*. Abstract rewritten (249 words).
- No "vanishes / no effect / is not the cause": every non-significant result is stated with its interval
  (matched protocol: −1.4 points, losses > 6.0 excluded).
- New statistics (`habitat_wmNav/docs/paper/make_clustered_stats.py`): scene-cluster bootstrap CIs, scene-level
  sign-flip tests, Holm adjustment over 15 contrasts (new Table 3). All significant effects stay significant.
- Corrected claim: most of Gazebo's run-to-run variation comes from the asynchronous perception release (Habitat with
  the same front end agrees with itself on only 86.0 %), not from physics.
- Condition table (Table 2); executor contract split into robot-implementable parts and simulation scaffolding;
  TurtleBot executor, reset mechanism, success rule, path length and 4 Hz rationale stated; limitations extended.
- Humanizer (blader/humanizer 3.1.0, now enabled in all sessions): staged contrasts, closers, run-ups and long
  sentences removed; every new sentence checked with the paper's prose checker.
- AI-use statement rewritten in Elsevier's form (modelled on published Elsevier statements) plus one Methods sentence
  on AI-assisted software. **Authors must confirm it matches their use.**
- Not done (authors' decision, 29 Nov): the three experiments the reviewer ranked necessary (native VLFM/ASCENT
  evaluation, contact-abort with one observation per action, radius 0.23 m under C2-ps). They are stated as
  limitations next to the affected claims.

## What changed against the RA-L draft

1. Elsevier `elsarticle` layout: title page with SDU affiliation, structured abstract (240 words, limit 250),
   7 keywords, single column with line numbers, numbered references (`elsarticle-num`).
2. **Novelty claims corrected** after the prior-art check: removed "no HM3D scene has been run in Gazebo before" and
   "Gazebo VLM-navigation systems are demonstrations or are evaluated in Habitat". Added the CMU exploration
   development environment (Matterport3D in Gazebo), SONAR (MP3D ObjectNav in Gazebo), SSR-ZSON (HM3D/MP3D in a combined
   Habitat–Gazebo simulation), NaVILA and HumanoidVLN (physics VLN in Isaac Sim), RPV (Habitat-to-real ObjectNav,
   8.4-point gap) and ROS-X-Habitat's Gazebo demo. The claim is now: first study to run the *same unmodified agents in
   both simulators on identical episodes* and trace the difference to its causes. RTNav is discussed as related evidence.
3. Section references: IEEE "Sec. V-A" → `\ref`; the broken "App. A / App. C" pointers now go to supplementary
   Sections S2, S4.3, S4.8, S4.9, S4.10 and Table S14.
4. Results table set landscape (scale 93 %, about 6.5 pt text).
5. Declarations added before the references (CRediT, competing interest, funding, data availability, generative AI).
6. Supplementary material: authors added, sections numbered S1–S5, cross-references to the main text use the new
   section numbers, captions for the four videos (Section S5).

## Files

| Upload as | File |
|---|---|
| Manuscript (LaTeX source) | `UPLOAD/01_Manuscript_LaTeX_source.zip` (tex, bib, bbl, 6 figures) |
| Manuscript PDF (for checking) | `UPLOAD/02_Manuscript.pdf` (26 pages) |
| Highlights | `UPLOAD/03_Highlights.docx` (5 bullets, 67–78 characters each) |
| Graphical abstract | `UPLOAD/04_Graphical_abstract.tif` (2656 × 1062 px; PDF in `graphical_abstract/`) |
| Figures 1–6 | `UPLOAD/05_Figure_1..6.tif` (600 dpi; vector PDFs in `figures_separate/`) |
| Supplementary material | `UPLOAD/06_Supplementary_material.pdf` (13 pages; source zip next to it) |
| Supplementary videos S1–S4 | `UPLOAD/07_Video_S*.mp4` (50 MB in total) |
| Cover letter | `UPLOAD/08_Cover_letter.docx` |
| Declarations (text) | `UPLOAD/09_Declarations_text.docx` |

`Overleaf_manuscript.zip` = the manuscript source; upload to Overleaf with *New Project → Upload Project*.

## Rebuild after an edit

```bash
cd ~/Desktop/habitat_wmNAV/journal_submission_BIR
python3 tools/build_bir.py                                   # regenerates manuscript/ and supplementary/ .tex
(cd manuscript && ~/bin/tectonic -X compile manuscript.tex --keep-intermediates)
(cd supplementary && ~/bin/tectonic -X compile supplementary.tex)
/tmp/docvenv/bin/python tools/make_documents.py documents     # highlights, cover letter, declarations (needs python-docx)
~/miniconda3/envs/apexnav/bin/python tools/make_graphical_abstract.py graphical_abstract/Graphical_abstract \
    ../habitat_wmNav/docs/presentation/img/cylinder.jpg ../habitat_wmNav/docs/presentation/img/turtlebot.jpg
```
Then refresh the files in `UPLOAD/` (see the table above).
