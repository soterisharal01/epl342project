# Handoff: DOC-6 Final ER in ERDPlus

Lock: free

Branch: task/DOC-6-erdplus-final
Doc: docs/22-er-diagram.md
Status: finished (in review), PR #51

## Next step
Review and merge PR #51. Then rebuild the printed documents and the zip on `main`: `python sql/tools/make_zip.py`
(the user manual includes doc 22).

## Done so far
- 2026-11-28: the team decided the final ER is the ERDPlus diagram, not the generated Chen pictures. The team's ERDPlus ER
  was corrected to the final schema and the professor's changes, and laid out (no overlaps, no line through a shape).
  `READING_EDIT` was fixed (identified by meter and OBIS code, partial keys IntervalStart and EditNo). New check
  `sql/tools/erdplus_check.py` (56/56, 0 problems). `er_diagram.py` no longer draws Chen pictures (deleted from
  `docs/img/er/`); the relational pictures are unchanged. Doc 22 rewritten around the ERDPlus diagram; manual §14 shows it.

## Blockers / open questions
- The relational schema in the ERDPlus account (`mdms-er-Relational Schema`) is from Phase A and was not redone; doc 22 uses
  the relational diagram from `er_diagram.py`.

## How to test
`python sql/tools/erdplus_check.py` prints `problems: 0`. `python sql/tools/er_diagram.py --no-render` prints
`coverage problems: 0` and leaves the relational `.dot` files unchanged. Open doc 22 on GitHub and check the pictures.
Import `docs/img/er/erdplus/mdms-er-final.erdplus` at erdplus.com (Diagrams → Import).
