# Task board

[← Back to the menu](../README.md) · How tasks move: [03-workflow.md](03-workflow.md)

Anyone can take any `○` task whose **Needs** are all `✓`, in table order unless the group decides otherwise.
**In progress is not written here.** It is a pushed branch `task/<ID>-<slug>` with a note in `docs/handoff/<ID>.md`.
The row turns `👀` on the task branch when the PR opens, and `✓` on `main` at merge.

`○` free · `👀` in review · `✓` merged · `✂` cut · ★ = must be shown in the demo

## Lanes: what can run in parallel

A **lane** is a set of files that only **one** task may edit at a time. Tasks in different lanes never touch the same files,
so they run in parallel safely. Before claiming a task, check [claims.md](claims.md): if another task **of the same lane**
has a row there, pick a task from a free lane instead.

| Lane | Files it owns | Queue (in order) |
|---|---|---|
| 1 DSO | `sql/procs_dso.sql`, `sql/tests/test_dso.sql`, `sources/dso/` | DSO-2 ★ → DSO-3 → DSO-4 ★ → DSO-5 → DSO-6 |
| 2 TEC | `sql/procs_technician.sql`, `sql/tests/test_technician.sql`, `sources/technician/`, `sources/operator/tec_*` | TEC-2/3/4 ★ → TEC-6 ★ → TEC-7 ★ → TEC-8 → TEC-9 → TEC-10 |
| 3 CON | `sql/procs_consumer.sql`, `sql/tests/test_consumer.sql`, `sources/consumer/` | CON-3 → CON-6 |
| 4 GDP | `sql/procs_gdpr.sql`, `sql/tests/test_gdpr.sql`, `sources/*/gdp_*` | GDP-2 → GDP-3 |
| 5 ADM | `sql/procs_admin.sql`, `sql/tests/test_admin.sql`, `sources/admin/`, `sources/operator/adm_*` | ADM-3 → ADM-4 |
| 6 MKT | `sql/procs_market.sql`, `sql/tests/test_market.sql`, `sources/supplier/`, `sources/aggregator/` | MKT-4 |
| 7 TSO | `sql/procs_tso.sql`, `sql/tests/test_tso.sql`, `sources/tso/` | TSO-5 → TSO-6 |
| 8 DATA | `data/gen/`, `data/large/`, `data/import.sql` | DAT-1..4 → PRF-4 |
| 9 PERF | `sql/indexes.sql` | PRF-1, PRF-2, PRF-3 (one at a time) |
| 10 DOCS | one document per task | SEC-1/2, CCY-1, EXT-1, DOC-1..5, REL-5 (any number at once, one task per file) |

Shared files (`sql/create.sql`, `data/small/00_base.sql`, the PHP skeleton, `README.md`, `docs/next-session.md`) belong to no lane:
change them only through the schema-change process or in the coordinating session.
## Foundation

| ID | Task | Doc | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| F-1 | Schema: `create.sql`, `drop.sql`, `test-step0.sql`, the professor's changes | [04](04-database-schema.md) | | 22/11 | ✓ | 56 tables, 17/17 OK (PR #4) |
| F-2 | Base data `data/small/00_base.sql`: one user per role, geography, OBIS, transformer tree, premises, active meters, readings, aggregates | [13](13-data-sets.md) | | 22/11 | ✓ | 10 users, 5 meters, 1,102 raw, 960 validated (PR #4) |
| F-3 | PHP skeleton + `procs_common.sql` + `test_local.sh` + `CLAUDE.md` | [12](12-php-web-app.md) | | 22/11 | ✓ | Login tested for every role; test_common 11/11 OK (PR #4) |
| F-4 | Plan, guide, task board | [03](03-workflow.md) | | 21/11 | ✓ | Replaced by REL-0 |

## ADM: admin, operator catalogs ([05](05-users-roles-login.md))

| ID | Task | Spec | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| ADM-1 | ★ Consumer self-registration (procedure + page) | III.1.1 | | 24/11 | ✓ | `sp_auth_register_consumer`, `register_consumer.php` (PR #4) |
| ADM-2 | Admin: create Operator/DSO/TSO/Supplier/Aggregator users, suspend/activate, view the audit log | General | | 25/11 | ✓ | |
| ADM-3 | Operator catalogs: meter models, service types, tariffs | General | | 25/11 | ✓ | |
| ADM-4 | PHP pages: admin users, log, operator catalogs | IV | ADM-2, ADM-3 | 29/11 | ✓ | |

## CON: consumers ([06](06-consumers.md))

| ID | Task | Spec | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| CON-1 | ★ Premises + bank accounts | III.1.1 | | 24/11 | ✓ | `sp_consumer_add_premise`, `list_premises`, `end_holding`, `add_bank_account`, `list_bank_accounts`, pages `10_premises`, `20_bank` (PR #4) |
| CON-2 | ★ Readings: current month free, history through a purchased service, within retention | III.1.2 | | 26/11 | ✓ | |
| CON-3 | Thresholds, notification channels, power-quality events | III.1.2 | | 26/11 | ✓ | |
| CON-4 | ★ Check/fault requests + history | III.1.3 | | 25/11 | ✓ | `sp_consumer_submit_request`, `list_requests`, `cancel_request`, `list_meters`, page `30_requests` (PR #4) |
| CON-5 | ★ Invoices, payments, paying an invoice | III.1.3 | | 26/11 | ✓ | `sp_consumer_list_invoices`, `list_payments`, `pay_invoice`, page `40_billing` (PR #4) |
| CON-6 | PHP pages for CON-2 and CON-3 | IV | CON-2, CON-3 | 29/11 | ✓ | |
| CON-7 | Fix: consumer procedures call `dbo.fn_consumer_holds`, which fails on the department server (per-user schemas) | Bug | | 22/11 | ✓ | Now an inline table-valued function; 37/37 OK on a member database; PR #8 |

## GDP: GDPR and retention ([07](07-gdpr-and-retention.md))

| ID | Task | Spec | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| GDP-1 | ★ GDPR: submit → operator pre-approves → admin decides → apply | III.1.4 | | 27/11 | ✓ | |
| GDP-2 | Retention: raw 3 years, or 1 month after GDPR | III.1.4 | | 27/11 | ✓ | Agreement X5 |
| GDP-3 | PHP pages: consumer, operator and admin GDPR; retention button | IV | GDP-1, GDP-2 | 29/11 | ✓ | |

## TEC: technicians and meters ([08](08-technicians-and-meters.md))

| ID | Task | Spec | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| TEC-1 | ★ Technician registration + categories | III.2.1 | | 24/11 | ✓ | |
| TEC-2 | Technician documents | III.2.1 | | 24/11 | ✓ | |
| TEC-3 | Availability (time + area) | III.2.1 | | 25/11 | ✓ | |
| TEC-4 | ★ Operator: approve/reject technician, review documents | III.2.1 | TEC-1, TEC-2 | 25/11 | ✓ | |
| TEC-5 | ★ Field tasks: create (also from a consumer request), assign, accept, notes, complete | III.2.2 | | 26/11 | ✓ | Agreement X1 |
| TEC-6 | ★ Meter install/replace + equipment documents | III.2.3 | TEC-5 | 26/11 | ✓ | |
| TEC-7 | ★ Operator: confirm meter → Active | III.2.3 | TEC-6 | 26/11 | ✓ | |
| TEC-8 | Remote commands + attempts until ACK | III.2.4 | | 27/11 | ✓ | |
| TEC-9 | Anti-tamper checks, event → new task | III.2.4 | TEC-5 | 27/11 | ✓ | Agreements X4, X8 |
| TEC-10 | PHP pages: technician, operator (technicians, meters, tasks) | IV | TEC-4, TEC-5, TEC-7 | 29/11 | ✓ | |

## MKT: suppliers and aggregators ([11](11-suppliers-aggregators.md))

| ID | Task | Spec | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| MKT-1 | ★ Supplier aggregates (Day-Ahead) | III.5.1–5.2 | | 27/11 | ✓ | Agreement X6 |
| MKT-2 | Aggregator portfolio + aggregates | III.5.1 | | 27/11 | ✓ | |
| MKT-3 | ★ Intraday provisional (from raw) | III.5.2 | | 27/11 | ✓ | |
| MKT-4 | PHP pages: supplier, aggregator | IV | MKT-1, MKT-2, MKT-3 | 29/11 | ✓ | |

## DSO: ingestion and VEE ([09](09-dso-ingestion-vee.md))

| ID | Task | Spec | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| DSO-1 | ★ Ingest JSON packet → `TELEMETRY_PACKET` + `RAW_READING`, failures as events | III.3.1 | | 25/11 | ✓ | Agreements X2, X4 |
| DSO-2 | ★ VEE: validation (range, spike, gaps), estimation (interpolation), write `VALIDATED_READING` | III.3.2 | | 26/11 | ✓ | Base data has Pending raw rows to work on |
| DSO-3 | Suspect readings + manual edit | III.3.2 | DSO-2 | 26/11 | ✓ | |
| DSO-4 | ★ Aggregates: meter (Day/Month/Year) + leaf transformer | III.3.2 | DSO-2 | 27/11 | ✓ | |
| DSO-5 | Analytics: under/over-voltage, phase imbalance, **technical losses**, suspected theft → `EVENT` (types in B14) | II.C | | 27/11 | ✓ | |
| DSO-6 | PHP pages: DSO | IV | DSO-1, DSO-2, DSO-4 | 29/11 | ✓ | |

## TSO: transformer tree ([10](10-tso-transformers.md))

| ID | Task | Spec | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| TSO-1 | ★ New transformer + geofence, tree (recursive CTE), locate geofence from coordinates | III.4.1 | | 25/11 | ✓ | |
| TSO-2 | ★ Current state (refresh leaves + sum upwards) | III.4.2 | | 27/11 | ✓ | |
| TSO-3 | ★ Aggregates at any level (month → quarter) | Professor | | 27/11 | ✓ | |
| TSO-4 | ★ Load shedding on every meter below a transformer | II.D | | 27/11 | ✓ | Agreement X3 |
| TSO-5 | PHP pages: TSO | IV | TSO-1, TSO-2, TSO-3, TSO-4 | 29/11 | ✓ | |
| TSO-6 | Leaflet map (bonus +10%) | Bonus | TSO-1 | 2/12 | ✓ | Only if time allows |
| MAP-1 | Realistic network map: real free-area geography, Greek/English tiles, readable markers | [10](10-tso-transformers.md) | TSO-6 | 3/12 | ✓ | `geo.py` guards, `netmap.js`, Esri tiles; no existing ID changed (+3 district rows) |

## DAT: large data ([13](13-data-sets.md))

| ID | Task | Spec | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| DAT-1 | Large data: users, premises, contracts, invoices | IV | | 30/11 | ✓ | |
| DAT-2 | Large data: technicians, tasks, documents, portfolios | IV | | 30/11 | ✓ | |
| DAT-3 | Large data: readings (200k–500k), packets | IV | | 30/11 | ✓ | |
| DAT-4 | `.dat` files + `sql/import.sql` load cleanly on an empty database | V.A | DAT-1, DAT-2, DAT-3 | 30/11 | ✓ | |
| DAT-5 | `sql/select.sql`: one `EXEC` for every main function of every role, plus the analytics (aggregates per tree level, losses, events), for the examiner to run in SSMS | V.A | all ★ tasks | 2/12 | ✓ | `sql/select.sql` part 2, E01–E37 (read procedures only); runs with 0 errors on base data |

## PRF, SEC, CCY, EXT: quality and documents

| ID | Task | Doc | Needs | Due | Status | Notes |
|---|---|---|---|---|---|---|
| PRF-1 | Index on invoices | [14](14-indexes-and-performance.md) | | 1/12 | ✓ | |
| PRF-2 | Index on field tasks | [14](14-indexes-and-performance.md) | TEC-5 | 1/12 | ✓ | |
| PRF-3 | Index on readings + before/after case | [14](14-indexes-and-performance.md) | DSO-2 | 1/12 | ✓ | |
| PRF-4 | 10,000-request test (95% < 2 s) | [14](14-indexes-and-performance.md) | DAT-4 | 1/12 | ✓ | `sql/perf/perf_10000.py`: 10,000 calls, 100% under 2 s (p95 62.6 ms); numbers in doc 14 |
| SEC-1 | SQL injection and access check of every page | [16](16-security.md) | all page tasks | 1/12 | ✓ | `sql/tools/check_pages.py` (6 rules, 0 FAIL on main and on PR #36) + `sql/tests/test_security.sql` (18 OK); doc 16 section 7 |
| SEC-2 | Security document | [16](16-security.md) | | 2/12 | ✓ | Chapter (b) of DOC-4 |
| CCY-1 | Concurrency / contention document | [15](15-concurrency.md) | DSO-2 | 2/12 | ✓ | Chapter (a) of DOC-4 |
| EXT-1 | Extensibility document | [17](17-extensibility.md) | | 2/12 | ✓ | Chapter (c) of DOC-4 |

## DOC, REL: final deliverables ([18](18-deliverables-and-timeline.md))

| ID | Task | Needs | Due | Status | Notes |
|---|---|---|---|---|---|
| REL-0 | Docs restructure: README menu, component docs, start/stop protocol, no personal ownership | | 21/11 | ✓ | PR #7 |
| REL-1 | Integration on the demo database `sharal01` + `~sharal01/public_html/mdms` | all ★ tasks | 30/11 | 👀 | 25/11 on `sharal01`: release build 0 errors, `verify_release.sql` all OK (22.3 MB), `select.sql` 0 errors, site deployed, `smoke_site.py` 53 pages 0 problems. Left: after #45–#47 (schema changed) rebuild `sharal01` and redeploy `sources/` (steps 1–12 again), then the click checklist ([23](23-release.md) step 13) |
| DOC-1 | User manual (with every component's section) | | 2/12 | ✓ | Manual complete in `docs/21-user-manual.md` (PR #35): all roles, TEC sections, 50 screenshots in `docs/img/manual/` (`shoot.py` reruns them), ER from DOC-2 linked. Re-run `shoot.py` after the demo DB rebuild. |
| DOC-2 | New ER diagram (Chen, ERD+) + relational diagram matching the final `create.sql` | REL-1 | 2/12 | ✓ | Decision B13; `docs/22-er-diagram.md`, `sql/tools/er_diagram.py` |
| DOC-3 | Data dictionary (every table and column explained) | | 2/12 | ✓ | `docs/20-data-dictionary.md`, generated by `sql/tools/dictionary.py` |
| DOC-4 | **One** separate document with (a) contention, (b) security, (c) extension (+ indexes, before/after, 10,000-request test) | SEC-2, CCY-1, EXT-1 | 2/12 | ✓ | docx: the separate document |
| DOC-6 | Final ER in ERDPlus (replaces the generated Chen pictures; relational diagram stays from DOC-2) | DOC-2 | 2/12 | 👀 | PR #51. `docs/img/er/erdplus/` (`.erdplus` + pictures), doc 22 rewritten, manual §14; `sql/tools/erdplus_check.py`: 56/56 tables, 0 problems; layout measured in ERDPlus: 0 overlaps, 0 lines through shapes |
| DOC-8 | Printed user manual in Greek (structure like good manuals, our own content) + ER on A3 | DOC-6, DOC-7 | 4/12 | 👀 | `docs/26-egxeiridio-xristi.md`, `sql/tools/manual_gr.py`, `dictionary_gr.py`; 63 pages; `MDMS-Cy_ER_A3.pdf` 13 pages; `make_zip.py` builds both |
| DOC-7 | Printed user manual: concise v3 (34 pages) built by `sql/tools/manual_concise.py`; full v2 kept | DOC-1 | 3/12 | ✓ | PR #56. v3 = manual in 12.zip; all 56 tables / 323 column rows / 107 CHECK names / 175 UI labels / 25 ★ screenshots kept (checked by script against v2 and create.sql) |
| REL-2 | Clean-database rehearsal: drop → create → procs → indexes → data | REL-1 | 3/12 | ✓ | 22/11 on `apieri01`: `build_all.py --release --drop` ran clean, `verify_release.sql` all OK (16.7 MB), `select.sql` 0 errors, `smoke_site.py` 53 pages 0 problems. Repeat on `sharal01` as part of REL-1 |
| REL-3 | 30-minute demo rehearsal (everyone presents and explains an area they did not build) | REL-2 | 3/12 | ○ | Pack ready, needs the human: script in [24](24-demo-script.md); presenters 1 to 4 to be named |
| REL-4 | `12.zip` + printed `docx/` + Moodle upload before 11:00 | REL-3 | 4/12 | 👀 | 3/12: final `deliverables/` built and verified (PR REL-11): `12.zip` 156 files = main, manual 34 pages, separate document; **team review, then upload by 4/12 11:00 and print** |
| REL-5 | `sql/select.sql`: demo and analytic queries for the exam (not part of the build) | | 2/12 | ✓ | 27 queries; ran with 0 errors on `sharal01` (REL-1, 25/11) |
| FIX-1 | Spec re-check fixes: current state stored for every node (III.4.2, B16); aggregates only from finished VEE days (III.3.2); a new tenant sees nothing of the previous holder (B18) | | 26/11 | ✓ | PR #45 (merged 25/11). Found by a line-by-line check of the spec; 773 OK locally. **After merge: rebuild `sharal01` (REL-1 runbook).** |
| FIX-2 | Review fixes after FIX-1: pending closes finished months/years whose month row was skipped (late Suspect edit, empty last day); consumer history test passes after November; pending technicians upload documents; unit check on ingestion | FIX-1 | 27/11 | ✓ | PR #46 (merged 25/11). 25/11: full build + tests on a member database in SSMS, 0 FAIL. PR #46 |
| FIX-3 | Review follow-up: aggregates immutable by trigger; retention purge keeps days without a Day aggregate; explicit isolation levels in 4 procedures (doc 15) | FIX-2 | 27/11 | ✓ | PR #47 (merged 25/11). 792 OK locally; `main` with #46 + #47 run in SSMS on a member database 25/11: 0 FAIL. Schema change (2 triggers): **every member rebuilds; rebuild `sharal01` after merge** |
| DEMO-1 | Ready-to-demo database state for the live exam (course announcement): prosumer login, pending technician and meter, old meter, VEE bundle, failed packets, GDPR request awaiting the Admin, 3+ level tree | REL-1 | 4/12 | ✓ | `data/demo/40_ready_to_demo.sql` runs last in `build_all.py --release`; audit and logins in [25](25-ready-to-demo.md); `verify_release.sql` section 6. Built, **not run**: the owner of the member database runs it after review |

## Old IDs

Commits and PR #4 use the old IDs: S1→ADM-1, S2→ADM-2, S3→ADM-3, S4→CON-1, S5→CON-2, S6→CON-3, S7→CON-4, S8→CON-5,
S9→GDP-1, S10→GDP-2, S11→ADM-4/CON-6/GDP-3, S12→DAT-1, S13→PRF-1/SEC-1, S14→SEC-2; D1–D9→TEC-1–9, D10–D12→MKT-1–3,
D13→TEC-10/MKT-4, D14→DAT-2, D15→PRF-2, D16→EXT-1, D17→DOC-1; A1–A5→DSO-1–5, A6–A9→TSO-1–4, A10→DSO-6/TSO-5,
A11→DAT-3, A12→PRF-3, A13→PRF-4, A14→CCY-1, A15→TSO-6; E1→REL-1, E2→DOC-2, E3→DOC-3, E4→REL-2, E5→REL-3, E6→REL-4, E7→DAT-4/DAT-5, E8→DOC-4.
