# Phase B deliverables: for team review

**Built 2026-12-04 from branch `task/DOC-8-manual-gr` (`main` at 679adcf + the Greek manual)** with
`python sql/tools/make_zip.py`. Do not edit these files by hand: change `docs/` or the sources, run the script again,
and replace the files here.

**Every member: open the files, check the list below, and reply in the team chat "agree" or what to change,
before 4/12 09:00.** Upload to Moodle by 11:00 (deadline 12:00).

## Final files (these are submitted)

| File | What | Where it goes |
|---|---|---|
| `12.zip` | `sources/`, `sql/`, `data/`, `docx/`: 159 files, 11.4 MB, no `config.php` | Moodle |
| `MDMS-Cy_Egxeiridio_Xristi.docx` | **User manual in Greek** (DOC-8), 63 pages: overview and architecture, installation, every role with its pages, procedures and screenshots, design choices, extras, difficulties, final ER (overview + one page per part), data dictionary, limitations, appendix of procedures per page | Moodle (in the zip) + **printed** for the lab |
| `MDMS-Cy_ER_A3.pdf` | The final ER on **13 A3 landscape pages** (overview + 12 parts), letters about 1.5 mm: the professor asked that the printed ER can be read | Moodle (in the zip) + **printed on A3**, attached to the manual |
| `MDMS-Cy_Contention_Security_Extension.docx` | Separate document: (a) contention points, (b) security, (c) extension, with indexes and the 10,000-request test (26 pages, English, unchanged text) | Moodle (in the zip) + **printed** for the lab |

The concise English manual of 3/12 is kept in `previous/` (with its zip). Printed: the relational schema is not needed
(professor); the SQL scripts in `sql/` are the schema.

## What was checked (2026-12-03)

- **Zip vs repository:** every file in `sources/`, `sql/` and `data/` is byte-identical to `main`; none missing (154 tracked files + `config.example.php` + 2 docx); no `config.php`, no `__pycache__`.
- **Database from the zip:** `build_all.py --release --drop` on a member database: 0 errors; `verify_release.sql` 49 OK / 0 FAIL (16.7–17.5 MB of the 27 MB cap, Query Store off, about 88,000 rows, every ready-to-demo scenario); `select.sql` 0 errors; `smoke_site.py` 53 pages, 0 problems. Full test build: **793 OK, 0 FAIL**.
- **Manual vs the assignment (section V.A):** instructions for use, design choices, extra features, difficulties, final ER diagram, data dictionary, limitations and improvements: all present.
- **Concise manual vs the full one** (script comparison): all 56 tables, all 323 column rows, all 107 CHECK constraints by name, all PK / unique / default / cascade / trigger lines, all 175 UI labels, and a screenshot for every ★ function (25). Removed from the printout only: screenshots of non-★ pages, the relational diagram (the professor said it is not needed), the "ER in words" text, the full text of CHECK rules (in `sql/create.sql`), the scenario list (in `docs/24-demo-script.md`).

## Review checklist for members

1. Open `MDMS-Cy_User_Manual.docx` in Word: your area's section reads correctly, screenshots are the right pages.
2. Final ER (section "Final ER diagram"): the three parts are your final ER.
3. Open `MDMS-Cy_Contention_Security_Extension.docx`: contention, security, extension chapters.
4. Open `12.zip`: the four folders are there; `sql/create.sql`, `sql/drop.sql`, `sql/import.sql`, `sql/select.sql`, `sql/indexes.sql` exist.
5. Prefer the full manual? It is kept in `previous/` (v2, about 110 pages): say so before 09:00.

## Earlier versions (kept, not submitted)

| File in `previous/` | What |
|---|---|
| `12_2026-11-28.zip` | Zip of 28/11 (before FIX-1..3 follow-ups, DEMO-1, MAP-1, the DSO page fix) |
| `MDMS-Cy_User_Manual_v1_2026-11-28.docx` | First printed manual (101 pages, screenshots of 22/11, old map) |
| `MDMS-Cy_User_Manual_v2_full_2026-12-03.docx` | Full manual with new screenshots and the ready-to-demo section (about 110 pages) |
| `MDMS-Cy_User_Manual_v3_concise_en_2026-12-03.docx` | Concise English manual (34 pages), submitted version until DOC-8 |
| `12_2026-12-03_concise_en.zip` | Zip with the concise English manual (156 files) |
| `MDMS-Cy_Contention_Security_Extension_2026-11-28.docx` | Separate document of 28/11 (same text; the new build has full-width tables) |

`phase-a/` holds the Phase A hand-in. `.gitignore` ignores `*.zip`, so zips here are added with `git add -f`.

## After the submission

- **Before the lab evaluation (7–8/12):** rebuild `sharal01` and redeploy (`docs/23-release.md`), book the slot with the TA, rehearse with `docs/24-demo-script.md`, rebuild the demo database after the rehearsal.
- **By Wednesday 10/12:** second submission: the ready-to-demo data (`data/demo/40_ready_to_demo.sql` + the release build, `docs/25-ready-to-demo.md`).
