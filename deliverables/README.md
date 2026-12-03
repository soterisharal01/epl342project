# Phase B deliverables (built files)

Built on 2026-11-28 with `python sql/tools/make_zip.py` from branch `task/DOC-6-erdplus-final` (`main` at 17fa9e8 + PR #51: final ER in ERDPlus). Do not edit these files by hand:
change the sources or `docs/`, then run the script again and replace the three files here.

| File | What | Where it goes |
|---|---|---|
| `12.zip` | `sources/`, `sql/`, `data/`, `docx/` (14.2 MB, 138 files, no `config.php`) | Moodle, by 4/12 11:00 |
| `MDMS-Cy_User_Manual.docx` | user manual, final ER (ERDPlus) + relational diagram, data dictionary (101 pages) | printed, lab |
| `MDMS-Cy_User_Manual_v2.docx` | **amended copy** (DOC-7, built 2026-12-03 with `python sql/tools/build_manual_v2.py`, 113 pages in LibreOffice): screenshots retaken on the current demo, new section 10 "Ready-to-demo scenarios and logins", new TSO map text (real OSM buildings, occupied area, buffer zone, Esri tiles), FIX-1 to FIX-3 behaviour, bullet lists no longer run together. The original file above is unchanged | printed, lab (if the group prefers it) |
| `MDMS-Cy_Contention_Security_Extension.docx` | contention points, security, extension (26 pages) | printed, lab |

Draft: the manual screenshots are from 22/11. After `sharal01` is rebuilt, retake them with `docs/img/manual/shoot.py`
and rebuild these files.

`.gitignore` ignores `*.zip` and `build/`, so these files were added with `git add -f`.
