# Handoff: DOC-8 Printed user manual in Greek

Lock: free

Branch: task/DOC-8-manual-gr
Doc: docs/26-egxeiridio-xristi.md
Status: finished (in review)

## Next step
Team review of `deliverables/MDMS-Cy_Egxeiridio_Xristi.docx` and `deliverables/MDMS-Cy_ER_A3.pdf` before 4/12 09:00;
merge; upload `deliverables/12.zip` to Moodle by 11:00. Print the manual on A4 and the ER PDF on A3 (landscape).

## Done so far
- 2026-12-04: Greek manual written from our own docs (21, 22, 23, 25, the sources and create.sql), with a structure
  like the sample manuals the team saw (overview, installation, role-by-role tables with procedures, numbered steps
  and figures, design, extras, difficulties, ER, dictionary, limitations, appendix). No text was taken from them.
  `sql/tools/manual_gr.py` fills in the Greek data dictionary (dictionary_gr.py), the ER pages and the appendix,
  numbers figures and tables, and writes the contents list with page numbers. The ER is split into a 4x3 grid:
  one A4 page per part in the manual, and the same parts on A3 (`MDMS-Cy_ER_A3.pdf`, letters about 1.5 mm).
  `make_zip.py` now puts the Greek manual and the A3 PDF in `docx/`; the concise English manual moved to
  `deliverables/previous/`.

## Blockers / open questions
- Member names are not on the title page (the team chose "Ομάδα 12" only); add them in Word if wanted.
- The separate document (contention, security, extension) stays in English.

## How to test
`python sql/tools/manual_gr.py` (needs pandoc, python-docx, Pillow; LibreOffice for the page numbers of the contents).
Open the docx: 63 pages, contents with page numbers, 15 numbered tables, 51 figures. `python sql/tools/make_zip.py`:
159 files, `docx/` has the three documents.
