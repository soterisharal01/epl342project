# Handoff: DOC-7 Amended user manual (v2)

Lock: free

Branch: task/DOC-7-manual-update
Doc: docs/21-user-manual.md
Status: finished (in review)

## Next step
Coordinator checks the PNG pages and decides which manual is printed. Retake `docs/img/manual/*.png` with `shoot.py` once the demo DB is restored if any shot shows test data, then rerun `python sql/tools/build_manual_v2.py`.

## Done so far
- All manual screenshots retaken; new ones for prosumer1, consumer3, tech2.
- docs/21: new section 10 (ready-to-demo), map text, FIX behaviour, sections renumbered 11-16.
- sql/tools/build_manual_v2.py builds deliverables/MDMS-Cy_User_Manual_v2.docx (same pandoc call as make_zip.py).
- Page-by-page visual check through LibreOffice PDF (113 pages).

## Blockers / open questions
- Pages from docs 20 and 22 keep their own headings numbered 20 and 22.

## How to test
python sql/tools/build_manual_v2.py
