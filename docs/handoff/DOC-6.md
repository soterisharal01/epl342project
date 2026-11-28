# Handoff: DOC-6 ERDPlus version of the final ER

Lock: free

Branch: task/DOC-6-erdplus-final
Doc: docs/22-er-diagram.md
Status: finished (in review)

## Next step
Review the PR (open the pictures; optionally import the .erdplus file in ERDPlus). After a schema change, edit the diagram
in ERDPlus, export it again (Diagrams → open → Download image) and replace the files in `docs/img/er/erdplus/`.

## Done so far
- 2026-11-28: corrected the team's ERDPlus ER to the final schema and the professor's changes, laid it out (no overlaps,
  no line through a shape), exported the picture, cut three area pictures, added the section to doc 22, fixed the CREATES
  sentence (an admin creates operator accounts). Files: `docs/img/er/erdplus/*`, `docs/22-er-diagram.md`.

## Blockers / open questions
- The relational schema in ERDPlus (`mdms-er-Relational Schema` in the account) is from Phase A and was not redone;
  doc 22 already has the relational diagram from `er_diagram.py`.

## How to test
Open docs/22-er-diagram.md on GitHub and check the four links and the preview picture. Import
`docs/img/er/erdplus/mdms-er-final.erdplus` at erdplus.com (Diagrams → Import): 47 entities, 86 relationships.
