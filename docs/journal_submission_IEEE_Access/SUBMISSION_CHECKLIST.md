# Submission package: IEEE Access

Paper: *Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to Gazebo: Effects of Action Execution,
Perception Cadence and Robot Body*
Authors: Yernar Akhmetbek, Ayaulym Parmash, Aierke Myrzabayeva, Darkhan Zholtayev (corresponding,
darkhan.zholtayev@sdu.edu.kz); all Department of Computer Science, SDU University
Prepared 14 Dec 2026, after the rejection by Biomimetic Intelligence and Robotics. The BIR package in
`../journal_submission_BIR/` is frozen as the record of that submission.

## Journal facts (checked 14 Dec 2026 on ieeeaccess.ieee.org)

- **APC USD 2,160** plus local taxes, no page charges. IEEE members 5 % off (not student members), Society members 20 %;
  country discounts only if all authors are in an eligible country (Kazakhstan is not listed); some university libraries
  hold an IEEE deposit account that pays APCs.
- Submit at the IEEE Publishing Portal: https://publishingportal.ieee.org/app/publication-venue?id=J-6287639
- A LaTeX (or Word) file and a PDF are both required, with exactly the same content; files at most 40 MB, videos at most
  100 MB (any published video also becomes the graphical abstract).
- Double-column, single-spaced, IEEE Access template (`tools/ACCESS_latex_template_20260513.zip`).
- Abstract 150-250 words, one paragraph, self-contained, no abbreviations, footnotes or references. Index terms in
  alphabetical order; 3-10 keywords are selected in the portal. Abbreviations are defined at first use in the main text,
  even if the abstract defines them.
- Short biographies are required for ALL authors, below the references (photos are optional).
- AI-generated content is disclosed in the Acknowledgment: name of the tool, the sections, and how it was used.
- The submitting author needs a public, populated ORCID iD. The IEEE Grammar Checker must be run during submission.
  A list of opposed reviewers is optional. No page limit; fewer than 20 pages recommended.
- Not used by IEEE Access: highlights, a separate graphical abstract, the Elsevier declaration form, a title page.

## Still to do (only the authors can do these)

- [ ] Decide on the APC (USD 2,160); ask the SDU library whether it has an IEEE deposit account.
- [x] BIR decision letter (BIROB-D-26-00368, Editor-in-Chief Max Q.-H. Meng): desk rejection without peer review. The
      editor's only comment: "Although the problems being addressed are potentially of interest to our readership, your
      manuscript does not meet the required quality standards to be considered for further review." A quality judgement,
      not scope.
- [ ] Before submitting to IEEE Access: find and fix what made the editor judge the quality insufficient (see the
      candidate weaknesses discussed on 14 Dec: no real robot, contribution framed as an evaluation of existing agents,
      dense presentation with many condition codes, length, text largely drafted with an AI tool).
- [ ] Biographies for all four authors (degrees with university and year, current position, research interests; a
      passport-style photo is optional). Placeholders in `[brackets]` sit in `tools/build_access.py` (`BIOS`).
- [ ] Public ORCID iD for the submitting author. (Co-author e-mails are known from the BIR letter; kept out of the
      public repository.)
- [ ] In the portal: run the IEEE Grammar Checker, select 3-10 keywords, approve the PDF.

## Done

- IEEE Access version built from the final BIR text (`tools/build_access.py`): 12 pages, abstract one paragraph of 247
  words with "Habitat-Matterport 3D" spelled out, index terms alphabetical, Figures 1-6 at column width, Tables 2-4 across
  both columns (Table 2 widened to the text width), funding in the first-page footnote, code and data availability, AI use
  in the Acknowledgment, IEEEtran references (ASCENT "early access"), biographies section with placeholders, `\EOD`.
  The only layout warnings left come from the IEEE class itself (its own sample has the same ones).
- Abbreviations defined at first use: HM3D, VLM, SLAM, PointNav, ImageNav, ROS 2, CI
  (`tools/revise_access_round1_2026-12-14.py`, applied to `source/master.tex`).
- Supplement (`tools/build_supplement_access.py`): references to the main text use IEEE numbering
  (Section IV, Section VI-E; tables keep Arabic numbers in IEEE Access). 16 pages.
- Cover letter (`tools/make_documents_access.py` -> `documents/Cover_letter.docx`), dated 14 December 2026.

## Files

| Item | File |
|---|---|
| Text master (edit here) | `source/master.tex`, `source/refs.bib` (snapshot of the final BIR text) |
| Manuscript (generated, flat folder) | `manuscript/manuscript.tex`, `refs.bib`, six `fig*_print.pdf`, IEEE class, fonts and logos |
| Manuscript PDF | `manuscript/manuscript.pdf` |
| Supplement | `supplementary/supplementary.tex` (generated), `supplementary.pdf` |
| Cover letter | `documents/Cover_letter.docx` |
| Upload set | `UPLOAD/` (filled once the biographies are in) |

The IEEE template files (class, fonts, logos) are not in the public repository copy; unzip
`tools/ACCESS_latex_template_20260513.zip` (or download it from ieeeaccess.ieee.org) into `manuscript/`, without its
sample `access.*` files and sample photos.

## Rebuild

```bash
cd ~/Desktop/habitat_wmNAV/journal_submission_IEEE_Access
python3 tools/build_access.py                  # manuscript/manuscript.tex + refs.bib from source/master.tex
python3 tools/build_supplement_access.py       # supplementary/supplementary.tex + figures
# pdfLaTeX from TeX Live 2026 in Docker (the class needs pdfLaTeX; tectonic/XeTeX cannot build it)
cd manuscript && docker run --rm --user $(id -u):$(id -g) -e HOME=/tmp -v "$PWD":/work -w /work texlive/texlive:latest \
  sh -c "pdflatex manuscript && bibtex manuscript && pdflatex manuscript && pdflatex manuscript"
cd ../supplementary && docker run --rm --user $(id -u):$(id -g) -e HOME=/tmp -v "$PWD":/work -w /work texlive/texlive:latest \
  sh -c "pdflatex supplementary && pdflatex supplementary"
cd .. && /tmp/docvenv/bin/python tools/make_documents_access.py documents
```
