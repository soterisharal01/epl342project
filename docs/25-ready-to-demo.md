# 25. Ready-to-demo database state (DEMO-1)

[← Back to the menu](../README.md) · Task: DEMO-1 in [tasks.md](tasks.md) · Build: [23](23-release.md) · Demo script: [24](24-demo-script.md) · Data sets: [13](13-data-sets.md)

> **Status: written, built (`ALL.sql` generated), not yet run against a database.** The owner of the member database runs it after review ([23](23-release.md) steps 3 to 6, then `verify_release.sql`: section 6 must say `OK` on every line).

## Why

The course announced that for the live exam (7 to 8 December) the database must already be initialised with the large synthetic set (more than 10,000 rows) **and** contain ready scenarios, so the examiner can try every workflow without waiting for us to prepare data. The rows are also part of the second delivery (after the exam, by Wednesday 10/12).
The release build ([23](23-release.md)) now ends with `data/demo/40_ready_to_demo.sql`. It runs after `sql/import.sql` and changes neither `create.sql` nor `00_base.sql`.

## Audit: what the release build provided before DEMO-1, and what was added

| # | Requirement | Before DEMO-1 | Added by DEMO-1 |
|---|---|---|---|
| 1 | Role accounts with known credentials | Admin `admin`, Operator `operator`, Consumer `consumer1` (two non-PV premises), Technician `tech1` (Approved), DSO `dso1`, TSO `tso1`, Supplier `supplier1`, Aggregator `aggregator1`, all with the shared demo password. Also `consumer2` (premise 3 on Net Metering, meter 3 exports 2.8.0), 1,000 large-set consumers `lc_NNNNN`, 25 technicians `lt_NNN`. | **`prosumer1`**: a Consumer who is explicitly a prosumer (Net Metering premise, active meter with 1.8.0 import and 2.8.0 PV export, invoices, payment). **`consumer3`**: the consumer of the GDPR request (below). |
| 2a | Technician waiting for approval by the Operator | **`tech2`** (Pending, with three Pending documents). | Nothing. The Operator first accepts the three documents, then approves (the procedure needs one accepted, valid document per type). |
| 2b | Installed meter waiting for Operator confirmation | **Meter 5**, serial `SN-0005`, network id `EAC-LIM-2002`: Installation Pending, 3 Pending equipment documents. | Nothing for this one. Extra: an `Assigned` Installation task for `tech1` at a new premise of `prosumer1`, so the whole install-and-confirm path can be shown live. |
| 2b | Active meter with history over one year, ready for replacement | **MISSING** (every large-set meter was installed in September 2026 or later). | **`SN-DEMO-OLD1`** (`EAC-DEMO-OLD1`), premise of `consumer2`: installed and confirmed 1-2/9/2025, Active. History: Day aggregates for every day 1/10/2025 to 19/11/2026 (415 days) and Month aggregates for the 13 full months 10/2025 to 10/2026. The owner has an open fault request (`Submitted`) on it, so the Operator can create the Replacement task from it. |
| 2c | Raw 15-minute bundle with a gap and a spike, Pending, ready for VEE | **Meter 1** (`EAC-NIC-1001`), day 20/11/2026 00:00 to 05:45, all Pending: reading **02:30 missing** (gap), **04:00 jump 25.4** (spike), **05:00 voltage 198.5 V** (undervoltage event). | Nothing. (It can be consumed only once: rebuild the database after a rehearsal.) |
| 2c | Packet for a missing or unconfirmed meter, failure recorded | One packet from the unknown id `EAC-XXX-9999` (`Unknown meter`) and its `Unmatched packet` event. | A recorded packet from the **unconfirmed meter** `EAC-LIM-2002` (`Meter not active` + event), written by `sp_dso_ingest_packet` itself. Paste-ready JSON for a **fresh unknown meter** and an **unconfirmed meter**: section "Packets to paste" below. |
| 2d | GDPR request at final approval | **MISSING** (no GDPR request existed). | A request of **`consumer3`**: submitted by the consumer, reviewed and pre-approved by the Operator through the real procedures, status `Pre-approved`, waiting for the Admin. The consumer has raw readings from 1-7/9/2026 and 1-7/10/2026 (older than a month on any exam day), Day aggregates for those days, a bank account, a contract and four invoices with three payments. |
| 3 | Hierarchy of at least 3 levels with linked transformers and meters | **Present**: 50 transformers, each with its own geofence (1:1): `T-ROOT` (L1) → `T-NIC` / `T-LIM` (L2) → four MV substations `T-NIC-A`, `T-NIC-B`, `T-LIM-C`, `T-LIM-D` (L3) → 40 LV leaves `T-NIC-LAKATAMIA` ... (L4); the three base leaves hang under L2. 1,000 large-set meters sit on the leaves. | Nothing. Meters added on leaves `T-NIC-LAKATAMIA` (`SN-DEMO-PRO1`), `T-NIC-ALAMBRA` (`SN-DEMO-OLD1`), `T-LIM-AG-TYCHONAS` (`SN-DEMO-GDP1`), with validated readings in the latest interval, so "Refresh current state" has data from six meters (see the note below). |
| 0 | Large set, more than 10,000 rows | **Present**: 78,609 rows in the large set plus about 2,200 base rows. | Total after DEMO-1: about 88,000 rows (`verify_release.sql` 6a checks `> 10,000`). |

Note on map changes (MAP-1): the demo script references transformers by ID (leaves 100004, 100006, 100014, 100024 of the large set) and takes premise and meter coordinates from a real meter (an OSM building) of the leaf at build time, so it does not depend on the grid layout. If the map task re-parents leaves under new district nodes, the tree depth stays at least 3 (root 1 → 2 or 3 → leaf); the exact node names in the TSO steps of the demo script should then be read from the tree page.

## What "history over one year" consists of

The meter `SN-DEMO-OLD1` does **not** have a full year of 15-minute rows (that would be 35,000 rows for one meter and would endanger the 27 MB cap). It has:
- installation date 1/9/2025 (confirmed 2/9/2025), more than a year before the exam;
- **Day aggregates for every day** from 1/10/2025 to 19/11/2026 (415 days, 1.8.0) and **Month aggregates** for 10/2025 to 10/2026 (13 months): this is what the consumer history pages and the supplier/DSO views read ([06](06-consumers.md), [09](09-dso-ingestion-vee.md));
- **full 15-minute raw and validated rows** for two sample weeks: 1-7/10/2025 and 13-19/11/2026 (14 days x 96 = 1,344 rows each).
The Day aggregates of the sample days equal the sum of their 15-minute rows exactly (one generator produces both). Days between the two weeks have aggregates only. Say this plainly if asked.

The other two history meters are smaller: `SN-DEMO-GDP1` has 15-minute rows for 1-7/9 and 1-7/10/2026 (1,344 rows each table) with their Day aggregates; `SN-DEMO-PRO1` has 18-19/11/2026 for 1.8.0 and 2.8.0.

## Logins

Password for **all** users: the shared demo password in the header of `data/small/00_base.sql` (`Mdms2026!`).

| Username | Role | What to show with it |
|---|---|---|
| `consumer1` | Consumer (simple) | Premises, meters, readings (buy November history first), requests, invoices, **submit a GDPR request live** |
| `prosumer1` | Consumer, **prosumer** | Premise on Net Metering; readings 18-19/11/2026 with **1.8.0 import and 2.8.0 PV export**; invoices; a second premise `Οδός Νέας Εγκατάστασης 8` waiting for a meter |
| `consumer2` | Consumer | Premise 3 (Net Metering, base meter 3 with export) and the premise with the old meter `SN-DEMO-OLD1` and its fault request |
| `consumer3` | Consumer | The GDPR request in "final approval" (log in to show the request status; the Admin decides) |
| `tech1` | Technician (Approved) | Task list: the Assigned installation of 8/12 at `Οδός Νέας Εγκατάστασης 8`; accept, register meter, complete |
| `tech2` | Technician (Pending) | Log in to show a pending technician can only upload documents |
| `operator` | Operator (ΛΣ) | Pending technician `tech2` (review three documents, approve), pending meter `SN-0005` (confirm), fault request of `consumer2` → Replacement task, GDPR requests |
| `dso1` | DSO | Paste the packets below, run VEE on 20/11, suspect readings, events, aggregates |
| `tso1` | TSO | 4-level tree, current state, load shedding, map |
| `supplier1` | Supplier | Day-Ahead / Intraday for own customers (contracts of supplier 1, including `prosumer1` and `consumer3`) |
| `aggregator1` | Aggregator | Portfolio 1 (includes the premise of `prosumer1`) |
| `admin` | Admin | **The Pre-approved GDPR request of `consumer3`**: Approve, then Apply; retention preview; audit log |

The large set has 1,000 more consumers (`lc_00001` to `lc_01000`) and 25 technicians (`lt_001` to `lt_025`), same password.

## Packets to paste (DSO page "Εισαγωγή πακέτου")

All packets use the JSON of the assignment appendix. Each is ready to paste.

1. **Unknown meter** (recorded as `Unknown meter` + an `Unmatched packet` event; no reading is lost or invented):
```json
{"Meter_Network_ID":"EAC-GHOST-0001","Transmission_Timestamp":"2026-12-07T09:00:00Z","Cell_Signal_Strength_dBm":-97,"Network_Type":"NB-IoT","Telemetry_Payload":[{"obis":"1.8.0","value":10.0,"unit":"kWh"}]}
```
2. **Meter not yet confirmed** (`SN-0005`; recorded as `Meter not active` + event). Paste it **before** the Operator confirms the meter; after confirmation the same JSON is accepted:
```json
{"Meter_Network_ID":"EAC-LIM-2002","Transmission_Timestamp":"2026-12-07T09:15:00Z","Cell_Signal_Strength_dBm":-95,"Network_Type":"NB-IoT","Telemetry_Payload":[{"obis":"1.8.0","value":10.0,"unit":"kWh"}]}
```
3. **Valid packet** for the prosumer meter (accepted, two Pending raw rows):
```json
{"Meter_Network_ID":"EAC-DEMO-PRO1","Transmission_Timestamp":"2026-12-07T09:00:00Z","Cell_Signal_Strength_dBm":-88,"Network_Type":"NB-IoT","Telemetry_Payload":[{"obis":"1.8.0","value":3500.0,"unit":"kWh"},{"obis":"2.8.0","value":1600.0,"unit":"kWh"}]}
```
Already recorded failures (visible in "Πρόσφατα πακέτα" and "Συμβάντα δικτύου" from the first minute): `EAC-XXX-9999` (Unknown meter, 20/11) and `EAC-LIM-2002` (Meter not active, 2/12).

## Scenario facts the demo relies on

- **VEE bundle:** meter 1 (`EAC-NIC-1001`), run for 20/11/2026 00:00 to 21/11/2026 00:00. Result: spike 25.4 at 04:00 is Suspect, the missing 02:30 is Estimated, 198.5 V at 05:00 raises an Undervoltage event. The other base meters (2, 3, 4) have Pending rows in the same window and are validated normally.
- **TSO current state:** the reference interval is the newest validated 15-minute slot of the whole database. Before the VEE run it is 19/11/2026 23:45, where **six meters** have validated data (base meters 1 to 4, `SN-DEMO-PRO1`, `SN-DEMO-OLD1`); after the VEE run of 20/11 it moves to 20/11 05:45 (four base meters). Either way every level of the tree shows totals. Refresh the state first.
- **GDPR apply:** after the Admin approves and applies the request of `consumer3`, the account becomes `deleted_<id>`, raw and validated readings older than one month are purged (1-7/9 and 1-7/10/2026), while Day aggregates, invoices and payments stay ([07](07-gdpr-and-retention.md)). Before applying, the retention preview shows the rows that will go.
- **Replacement:** `sp_tech_install_meter` on a Replacement task closes the installation of `SN-DEMO-OLD1`, marks it `Retired` and leaves its history untouched.
- **Installation form values** (task at `Οδός Νέας Εγκατάστασης 8`): serial `SN-DEMO-NEW1`, network id `EAC-DEMO-NEW1`, firmware `2.0.1`, 60 A, latitude and longitude of the task premise (shown on the task page; the coordinates of a real building in leaf `T-NIC-EGKOMI`), model `SP-100`, communication `NB-IoT`, phase `L1`. For the Replacement of `SN-DEMO-OLD1` use serial `SN-DEMO-NEW2`, network id `EAC-DEMO-NEW2`, latitude and longitude of the old meter's premise (a real building of leaf `T-NIC-ALAMBRA`), same model, `PLC`, `L1`.
- **Rebuild rule:** each scenario can be consumed once (VEE, GDPR apply, approvals, installs). After any rehearsal run the release build again ([23](23-release.md)). Dates in the data are fixed (2025-2026); the checks use "now", so they stay true on every day from 3/12 to 10/12/2026.

## Size

The additions are small: about 3,100 raw and 3,100 validated rows, 446 aggregates, 31 packets, 2 users, 3 meters and a few dozen finance rows: about 0.7 MB. The release build was about 22 MB on the demo database, so it stays well under the 27 MB cap. `verify_release.sql` check 1 prints the real number after the run.

## How it was built (for the exam)

- `data/demo/40_ready_to_demo.sql`, one file, Greek comments, every batch separated by `GO`. Called from `build_all.py --release` only (the default and `--tests` builds are unchanged).
- Through the **real procedures**: `sp_auth_register_consumer`, `sp_consumer_add_premise`, `sp_consumer_submit_request`, `sp_gdpr_submit`, `sp_gdpr_start_review`, `sp_gdpr_preapprove`, `sp_task_create`, `sp_dso_ingest_packet`.
- Direct `INSERT` only where a procedure always uses "now": past installations and confirmations, history of readings and aggregates, past invoices and payments. All CHECKs and foreign keys of `create.sql` are respected; the immutability triggers are not touched (only INSERTs).
- Verification: section 6 of `sql/tools/verify_release.sql` (read-only, `OK`/`FAIL` per scenario).
