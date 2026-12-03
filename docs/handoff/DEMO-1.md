# Handoff: DEMO-1 ready-to-demo database state

Lock: free

Branch: task/DEMO-1-ready-state
Doc: docs/25-ready-to-demo.md
Status: finished (in review)

## Next step
Review the PR. After merge, the owner of the member database runs the release build ([23](../23-release.md) steps 3 to 6): `python sql/tools/build_all.py --release --drop`, run `sql/build/ALL.sql`, then `verify_release.sql` (section 6 and the row-count table must say `OK` on every line).

## Done so far
- 2026-12-03: audit of the release build against the course announcement (table in doc 25). Gaps: explicit prosumer login, active meter with history over a year, GDPR request at final approval, recorded "Meter not active" failure.
- `data/demo/40_ready_to_demo.sql` (new, runs after `import.sql` in `--release` only): `prosumer1`, `consumer3` + GDPR request Pre-approved, meter `SN-DEMO-OLD1` (installed 1/9/2025, Day aggregates 415 days, Month aggregates 13 months, two sample weeks of 15-minute rows) with a fault request, Assigned install task for `tech1`, recorded `Meter not active` packet. Uses the real procedures wherever possible.
- `verify_release.sql`: expected row counts now include the demo rows; new section 6 checks every scenario.
- Docs: 25 (new), 24 (every step uses the ready scenarios), 23, 13, README, tasks.

## Blockers / open questions
- **Not run against any database** (no SQL Server available to the worker). The script was reviewed line by line against `create.sql` and the procedures; the first real run may show a typo. If a batch fails, fix the file in the repo and rebuild (the `--drop` makes it repeatable).
- Expected row counts in `verify_release.sql` (33,984 raw/validated, 768 meter aggregates, 311 packets, ...) were computed by hand from the script; if one line says `FAIL` with a small difference, check the arithmetic in the header comment before suspecting the data.

## How to test
`python sql/tools/build_all.py --release --drop`, run `sql/build/ALL.sql` on the member database (not on a database that matters), then `sql/tools/verify_release.sql` and `sql/select.sql`. Log in as `prosumer1`, `consumer3`, `admin` to see the scenarios ([25](../25-ready-to-demo.md) "Logins").
