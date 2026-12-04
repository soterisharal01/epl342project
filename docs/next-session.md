# Next session

> Written by `finish` at the end of every session and read first by `start`. The newest copy on any branch wins.

**Written:** 2026-12-03 21:40 UTC · Merged this session: #52 DSO page fix, #53 course-site facts, #54 DEMO-1 ready-to-demo data,
#55 MAP-1 realistic map, #56 DOC-7 concise manual, and the final deliverables (REL-11).

## State
- **Final deliverables are in `deliverables/`** (see its README): `12.zip` (156 files, identical to `main`), the concise user
  manual (34 pages) and the separate document. Earlier versions are kept in `deliverables/previous/`.
- **Team review is open:** every member checks the files with the checklist in `deliverables/README.md` and replies "agree"
  or what to change before 4/12 09:00.
- Member database `apieri01`: release build + demo data (49 OK / 0 FAIL). The full test build passed 793 OK / 0 FAIL on 3/12.
- Local demo: WSL PHP on port 8342 (doc 02); map now on real OSM buildings in the free areas, with the occupied area and the UN buffer zone.

## Next actions
1. **4/12 before 11:00:** after the team agrees, upload `deliverables/12.zip` to Moodle; check it opens after upload.
   If anything changes before that, rebuild with `python sql/tools/make_zip.py` and copy the three files into `deliverables/`.
2. **Print** `deliverables/MDMS-Cy_User_Manual.docx` and `MDMS-Cy_Contention_Security_Extension.docx` (and optionally
   `docs/img/er/erdplus/er-full.png` on A3) for the lab.
3. **Before 7/12 (REL-1, owner of `sharal01`):** rebuild and redeploy with `docs/23-release.md`
   (`build_all.py --release --drop`, `verify_release.sql` must be all OK, `smoke_site.py` on the live URL).
4. **Book the lab slot with the TA (evaluation 7–8/12); REL-3 rehearsal** with `docs/24-demo-script.md` (fill Presenter 1–4);
   rebuild the demo database after the rehearsal (VEE and GDPR scenarios are single use).
5. **By 10/12:** second submission: the ready-to-demo data (`docs/25-ready-to-demo.md`).

## Warnings
- No grading guide will be given (TA, 3/12): correctness and completeness count, performance/concurrency is part of correctness, originality is extra, design = mainly the ER (doc 18).
- `make_zip.py` now builds the **concise** manual (`sql/tools/manual_concise.py`); the full Markdown stays in `docs/20`, `21`, `22`.
