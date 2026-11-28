# 22. ER and relational diagrams

[← Back to the menu](../README.md)

> **Status: written (tasks DOC-2 and DOC-6, decision B13).** The final ER is the ERDPlus diagram below, checked against
> the final [sql/create.sql](../sql/create.sql) (56 tables, 96 foreign keys) by
> [sql/tools/erdplus_check.py](../sql/tools/erdplus_check.py). The relational diagram is drawn from `create.sql` by
> [sql/tools/er_diagram.py](../sql/tools/er_diagram.py).

## Final ER diagram (ERDPlus)

The team's ERDPlus ER, corrected by an AI session (Claude) to match the final `create.sql` and the four changes of the 20/11
meeting with the professor, then laid out again in ERDPlus. The pictures are exported from ERDPlus with **Download image**.

- **Editable file:** [mdms-er-final.erdplus](img/er/erdplus/mdms-er-final.erdplus). Open it at erdplus.com → **Diagrams** →
  **Import** → choose the file.
- **Size:** 47 entities (10 of them weak), 87 relationships, 228 attributes, 11 notes.
- **Whole diagram:** [er-full.png](img/er/erdplus/er-full.png), 12976 × 6272 px; zoom in to read it.

[![Final ER diagram, whole](img/er/erdplus/er-preview.png)](img/er/erdplus/er-full.png)

The same diagram in three parts, easier to read:

Users, geography and billing:

[![ER: users, geography and billing](img/er/erdplus/er-area-users-billing.png)](img/er/erdplus/er-area-users-billing.png)

Field work and meters:

[![ER: field work and meters](img/er/erdplus/er-area-field-meters.png)](img/er/erdplus/er-area-field-meters.png)

Grid, readings and VEE:

[![ER: grid, readings and VEE](img/er/erdplus/er-area-grid-readings.png)](img/er/erdplus/er-area-grid-readings.png)

**Notation (ERDPlus).**

| Shape | Meaning |
|---|---|
| Rectangle | entity |
| Double rectangle | weak entity |
| Diamond | relationship |
| Double diamond | identifying relationship of a weak entity |
| Oval | attribute |
| Underlined oval | key |
| Partly underlined oval | partial key of a weak entity |
| Double oval | multivalued attribute |
| Oval with ovals around it | composite attribute: `Slot` of `AVAILABILITY`, `Period` of the two aggregates |

The marks at the ends of a line are read across the relationship: a bar means one, a crow's foot means many and a circle
means optional; two bars mean exactly one. The three recursive relationships write the role of each line next to it:

- `CREATES`: admin (0,1) / operator (0,M). An admin creates operator accounts; `CreatedBy` is set only for operators.
- `APPROVES`: operator (0,1) / technician (0,M).
- `PARENT_OF`: parent (0,1) / child (0,M). For example, "parent (0,1)" means a transformer has at most one parent.

Layout, measured in ERDPlus on 28/11: no two shapes overlap, and no line crosses a shape or a label it does not connect to.
Lines may still cross each other.

## Relational diagram

All 56 tables ([SVG](img/er/relational.svg), large):

[![Relational](img/er/relational.png)](img/er/relational.svg)

By area, easier to read ([users](img/er/relational-users.svg), [meters](img/er/relational-meters.svg),
[field](img/er/relational-field.svg), [grid](img/er/relational-grid.svg)):

[![Relational users](img/er/relational-users.png)](img/er/relational-users.svg)
[![Relational meters](img/er/relational-meters.png)](img/er/relational-meters.svg)
[![Relational field](img/er/relational-field.png)](img/er/relational-field.svg)
[![Relational grid](img/er/relational-grid.png)](img/er/relational-grid.svg)

How to read it: one box per table with every column and type. `PK` is the primary key, `FK` a foreign key, `UQ` a column in a
UNIQUE constraint or unique index, and an *italic* column may be NULL. On the arrows, the crow's foot is at the table that
holds the foreign key and the bar is at the table it points to.

## The ER in words

**Users and companies.**
- `USER_ACCOUNT` is one entity for every login. Its attribute `Role` has 8 values (Admin, Operator, Consumer, Technician, DSO,
  TSO, Supplier, Aggregator), and one username has exactly one role.
- The role-specific columns (`RawRetentionMonths`, `BirthDate`, `Photo`, `ApprovalStatus`, ...) are optional attributes that a
  row CHECK ties to the role. The diagram is plain ER, with no ISA triangle (decision D32 of Phase A).
- Relationships that only one role can take part in (a technician is `ASSIGNED_TO` a task, a TSO user is the one a shed order
  is `ORDERED_BY`) are drawn to `USER_ACCOUNT`; the stored procedure checks the role.
- `USER_ACCOUNT` has two recursive relationships: `CREATES` (an admin creates operator accounts) and `APPROVES` (an operator
  approves a technician).
- `WORKS_FOR_SUPPLIER` and `WORKS_FOR_AGGREGATOR` link a supplier or aggregator login to its company (`SUPPLIER`,
  `AGGREGATOR`).
- `NotificationChannel` (Email, SMS) is a multivalued attribute of the account.

**Geography and premises.**
- `DISTRICT` 1:N `MUNICIPALITY` 1:N `PARISH`, through `PART_OF_DISTRICT` and `PART_OF_MUNICIPALITY`.
- A `PREMISE` is `LOCATED_IN` a parish and `UNDER_SCHEME` a supply scheme.
- `HOLDING` is a weak entity of the consumer (`HOLDS`) and the premise (`HOLDING_OF`), with partial key `StartDate` and the
  attribute `EndDate`. So a premise can change hands and one consumer can come back later; a filtered unique index allows one
  open holding per pair.
- A `CONSUMPTION_THRESHOLD` is set by a consumer (`SETS`) for a premise (`THRESHOLD_FOR`).

**Billing and requests.**
- `SUPPLY_CONTRACT` ties consumer, premise, supplier and tariff (`CONTRACT_OF`, `CONTRACT_FOR`, `SUPPLIED_BY`, `ON_TARIFF`).
- An `INVOICE` is `ISSUED_TO` a consumer and may be `BILLED_UNDER` a contract.
- A `PAYMENT` `SETTLES` an invoice and is `PAID_FROM` a `BANK_ACCOUNT`. The consumer `OWNS_ACCOUNT` the bank account, and
  `ACCOUNT_FOR` is the M:N link between bank account and premise.
- A `SERVICE_PURCHASE` (a paid MDMS-Cy service) is `PURCHASE_OF` a `SERVICE_TYPE`, `PURCHASE_FOR` a premise and `CHARGED_IN` an
  invoice.
- A consumer `SUBMITS` a `SERVICE_REQUEST` (meter check or fault report) for a premise (`REQUEST_PREMISE`), optionally about a
  meter (`REQUEST_METER`).
- A `PORTFOLIO` is managed by an aggregator (`MANAGES`) and `INCLUDES` premises: M:N, with `StartDate` and `EndDate`.
- `GDPR_REQUEST` has four links to `USER_ACCOUNT`: the consumer who asks (`REQUESTS_GDPR`), the operator who pre-approves
  (`PRE_APPROVES`), and who decides (`FINAL_APPROVES`, `FINAL_APPROVES_ADMIN`).
- `AUDIT_LOG` is `PERFORMED_BY` an account.

**Meters.**
- A `METER` is `OF_MODEL` a `METER_MODEL`, `USES_COMM` a `COMM_TYPE` and is `SERVED_BY` a `TRANSFORMER`; a trigger allows only
  leaf transformers.
- `ConnectedPhase` (L1, L2, L3) is a multivalued attribute of the meter.
- `METER_INSTALLATION` is the history of a meter at a premise: `INSTALLED`, `INSTALLED_AT`, `CONFIRMS`, and 1:1 `DONE_IN` a
  field task.
- A `TELEMETRY_PACKET` is `SENT_BY` a meter.
- `OBIS_CODE` says what a reading measures.

**Readings, VEE and aggregates.** Every weak entity here belongs to a meter (or transformer) and an OBIS code, through two
identifying relationships:

| Weak entity | Identifying relationships | Partial key | Other links |
|---|---|---|---|
| `RAW_READING` | `MEASURED`, `READ_CODE` | `IntervalStart` | comes `FROM_PACKET` |
| `VALIDATED_READING` | `VALIDATED_OF`, `VALIDATED_CODE` | `IntervalStart` | `FINALIZED_IN` a `VEE_RUN` |
| `READING_EDIT` | `EDIT_OF`, `EDIT_CODE` | `IntervalStart`, `EditNo` | `EDITED_BY` an account, `APPLIED_RULE` a `VEE_RULE` |
| `METER_AGGREGATE` | `METER_AGG`, `METER_AGG_CODE` | `Period` (`PeriodType`, `PeriodStart`) | |
| `TRANSFORMER_AGGREGATE` | `TRANS_AGG`, `TRANS_AGG_CODE` | `Period` (`PeriodType`, `PeriodStart`) | |

`READING_EDIT` hangs on meter and code, not on a raw reading, because an estimate for a gap has no raw row. `RULE_FOR` is the
M:N link between VEE rule and OBIS code.

**Grid.**
- A `GEOFENCE` (a rectangle) is the `SERVICE_AREA` of exactly one `TRANSFORMER` (1:1).
- `TRANSFORMER` has the recursive `PARENT_OF`: a strict tree, and the root has no parent.
- `TRANSFORMER_CURRENT_STATE` (the latest value per transformer and code) is a weak entity of the transformer (`TRANS_STATE`)
  and the code (`STATE_CODE`).
- A `LOAD_SHED_ORDER` `SHEDS` a transformer and is `ORDERED_BY` a TSO user.
- A `REMOTE_COMMAND` `TARGETS` a meter, is `REQUESTED_BY` and `APPROVED_BY` accounts, and may belong to a shed order
  (`SHED_COMMAND`). `COMMAND_ATTEMPT` is its weak entity (`TRIES`, partial key `AttemptNo`).

**Field work.**
- A `FIELD_TASK` is `ASSIGNED_TO` a technician, `TASK_AT` a premise and `TASK_ON` a meter. `RESOLVED_BY` links it to a
  `SERVICE_REQUEST`.
- An `ATTACHMENT` is `EVIDENCE` of a task. `TASK_NOTE` is a weak entity of the task (`HAS_NOTE`, partial key `NoteNo`), and an
  account `WROTE` it.
- `NOTIFIES` links tasks and accounts (M:N).
- `AVAILABILITY` is a weak entity of the technician account (`DECLARES`, composite partial key `Slot`). `AVAILABLE_IN` links an
  availability slot to municipalities (M:N).
- `IN_CATEGORY` links technicians to `TECHNICIAN_CATEGORY` (M:N).
- A `DOCUMENT` belongs to a technician (`TECH_DOC`) or a meter (`METER_DOC`) and is reviewed by an operator (`REVIEWS`).
- An `EVENT` is `EVENT_ON` a meter, `EVENT_FROM` a packet and `FOUND_DURING` a task, and `LEADS_TO` tasks (M:N).

## Mapping rules, ER to relational (as used in create.sql)

1. An entity becomes a table, and its key attribute becomes the primary key. Where the entity has no natural key, the key is a
   surrogate `...ID` identity column.
2. A weak entity becomes a table whose primary key is the owners' keys plus the partial key (for example
   `TASK_NOTE (TaskID, NoteNo)`, `HOLDING (UserID, PremiseID, StartDate)`). The identifying foreign keys are NOT NULL, with
   `ON DELETE CASCADE` where the child means nothing without the owner.
3. A 1:N relationship becomes a foreign key on the N side: NOT NULL when the "one" side is mandatory, NULL when it is
   optional.
4. A 1:1 relationship becomes a foreign key with a UNIQUE constraint (`TRANSFORMER.GeofenceID`, `METER_INSTALLATION.TaskID`).
5. An M:N relationship becomes its own table whose primary key is the two foreign keys, and its own attributes become columns.
   There are 7: `ACCOUNT_FOR`, `AVAILABLE_IN`, `IN_CATEGORY`, `INCLUDES`, `LEADS_TO`, `NOTIFIES`, `RULE_FOR`.
6. A multivalued attribute becomes a table `(owner key, value)` with a composite primary key: `CONSUMER_NOTIFICATION_CHANNEL`,
   `METER_CONNECTED_PHASE`.
7. A composite attribute becomes its parts as columns (`Slot` gives `AvailDate`, `FromTime`; `Period` gives `PeriodType`, `PeriodStart`).
8. A recursive relationship becomes a foreign key to the same table (`ParentTransformerID`, `CreatedBy`, `ApprovedBy`).
9. Rules a picture cannot show become CHECKs, filtered unique indexes and triggers: one role per account, one open holding,
   leaf-only meters, immutable validated readings.

So 56 tables = 47 entities (37 + 10 weak) + 7 M:N relationships + 2 multivalued attributes. The other 80 relationships of the
diagram are the 80 foreign keys outside the M:N and multivalued tables.

## Changes since Phase A

The Phase A ER had 62 entities (plain Chen, without EER). The final one has 56 tables, after the four changes of the 20/11
meeting ([04-database-schema.md](04-database-schema.md)):

- **Removed:** the seven role entities (`CONSUMER`, `SYSTEM_ADMIN`, `SYSTEM_OPERATOR`, `FIELD_TECHNICIAN`, `MARKET_USER`,
  `TSO_OPERATOR`, `DSO_OPERATOR`) and their identifying `IS_...` relationships. One username has one role, an attribute of
  `USER_ACCOUNT`. Every relationship that pointed to a role entity now points to `USER_ACCOUNT`.
- **Split:** `READING` became `RAW_READING` (`VeeStatus` instead of `Status`, no `UsedValue`) and `VALIDATED_READING`
  (immutable). `READING_EDIT` now hangs on meter and OBIS code (`EDIT_OF`, `EDIT_CODE`), because an estimate for a gap has no raw
  row.
- **Transformers:**
  - `TRANSFORMER` has a recursive `PARENT_OF` (a strict tree).
  - `GEOFENCE` lost its parent and its `Level`, and is 1:1 with a transformer.
  - `GEOFENCE_AGGREGATE` and `GEOFENCE_CURRENT_STATE` became `TRANSFORMER_AGGREGATE` (with `ComputedAt`) and
    `TRANSFORMER_CURRENT_STATE`, stored for leaves only, with period Day, Month or Year.
- **Smaller:** `GDPR_REQUEST` got `RequestType` (Erasure or Retention), and `REQUESTS_ERASURE` became `REQUESTS_GDPR`.
  `UNIQUE (Email)` on accounts was dropped. `HOLDING` stays a weak entity, as in Phase A (decision D5).
- The repo docs do not list table-level differences for the other tables, so none are claimed here. The data dictionary
  ([20-data-dictionary.md](20-data-dictionary.md)) is the column-level truth.

## Coverage check

`python sql/tools/erdplus_check.py` compares the ERDPlus file with `create.sql`, table by table, and in both directions:
- every table is drawn;
- an entity's attributes are exactly its non-foreign-key columns, and its key columns are keys;
- every foreign key is a relationship between the right entities, with the right cardinality and identifying flag;
- every entity is a table and every relationship is a foreign key or an M:N table.

It exits with code 1 if anything differs. Result for the current schema: **56 of 56 tables, 0 problems**. The table below is
`docs/img/er/erdplus/coverage.md`; the number in brackets is the count of foreign keys.

| Table | Drawn as | Columns | Foreign keys |
|---|---|---|---|
| `SUPPLIER` | entity | ok | ok (0) |
| `AGGREGATOR` | entity | ok | ok (0) |
| `USER_ACCOUNT` | entity | ok | ok (4) |
| `CONSUMER_NOTIFICATION_CHANNEL` | multivalued attribute `NotificationChannel` of `USER_ACCOUNT` | ok | ok |
| `DISTRICT` | entity | ok | ok (0) |
| `MUNICIPALITY` | entity | ok | ok (1) |
| `PARISH` | entity | ok | ok (1) |
| `SUPPLY_SCHEME` | entity | ok | ok (0) |
| `PREMISE` | entity | ok | ok (2) |
| `CONSUMPTION_THRESHOLD` | entity | ok | ok (2) |
| `METER_MODEL` | entity | ok | ok (0) |
| `COMM_TYPE` | entity | ok | ok (0) |
| `GEOFENCE` | entity | ok | ok (0) |
| `TRANSFORMER` | entity | ok | ok (2) |
| `METER` | entity | ok | ok (3) |
| `SERVICE_REQUEST` | entity | ok | ok (3) |
| `HOLDING` | weak entity | ok | ok (2) |
| `BANK_ACCOUNT` | entity | ok | ok (1) |
| `TARIFF_TYPE` | entity | ok | ok (0) |
| `SUPPLY_CONTRACT` | entity | ok | ok (4) |
| `INVOICE` | entity | ok | ok (2) |
| `PAYMENT` | entity | ok | ok (2) |
| `SERVICE_TYPE` | entity | ok | ok (0) |
| `SERVICE_PURCHASE` | entity | ok | ok (3) |
| `ACCOUNT_FOR` | M:N relationship `ACCOUNT_FOR` | ok | ok |
| `TECHNICIAN_CATEGORY` | entity | ok | ok (0) |
| `DOCUMENT` | entity | ok | ok (3) |
| `FIELD_TASK` | entity | ok | ok (4) |
| `ATTACHMENT` | entity | ok | ok (1) |
| `AVAILABILITY` | weak entity | ok | ok (1) |
| `TASK_NOTE` | weak entity | ok | ok (2) |
| `IN_CATEGORY` | M:N relationship `IN_CATEGORY` | ok | ok |
| `AVAILABLE_IN` | M:N relationship `AVAILABLE_IN` | ok | ok |
| `NOTIFIES` | M:N relationship `NOTIFIES` | ok | ok |
| `TELEMETRY_PACKET` | entity | ok | ok (1) |
| `EVENT` | entity | ok | ok (3) |
| `LEADS_TO` | M:N relationship `LEADS_TO` | ok | ok |
| `METER_INSTALLATION` | entity | ok | ok (4) |
| `LOAD_SHED_ORDER` | entity | ok | ok (2) |
| `REMOTE_COMMAND` | entity | ok | ok (4) |
| `COMMAND_ATTEMPT` | weak entity | ok | ok (1) |
| `METER_CONNECTED_PHASE` | multivalued attribute `ConnectedPhase` of `METER` | ok | ok |
| `OBIS_CODE` | entity | ok | ok (0) |
| `VEE_RULE` | entity | ok | ok (0) |
| `VEE_RUN` | entity | ok | ok (0) |
| `RAW_READING` | weak entity | ok | ok (3) |
| `VALIDATED_READING` | weak entity | ok | ok (3) |
| `READING_EDIT` | weak entity | ok | ok (4) |
| `RULE_FOR` | M:N relationship `RULE_FOR` | ok | ok |
| `METER_AGGREGATE` | weak entity | ok | ok (2) |
| `TRANSFORMER_AGGREGATE` | weak entity | ok | ok (2) |
| `TRANSFORMER_CURRENT_STATE` | weak entity | ok | ok (2) |
| `PORTFOLIO` | entity | ok | ok (1) |
| `INCLUDES` | M:N relationship `INCLUDES` | ok | ok |
| `GDPR_REQUEST` | entity | ok | ok (4) |
| `AUDIT_LOG` | entity | ok | ok (1) |

`python sql/tools/er_diagram.py` checks the relational diagram the same way (`docs/img/er/coverage.md`: 56 of 56).

## Regenerating

- **ER:** edit the diagram in ERDPlus. Then export the file (or rebuild it from the saved diagram) to
  `docs/img/er/erdplus/mdms-er-final.erdplus`, export the picture with **Download image**, and run
  `python sql/tools/erdplus_check.py`. It must print `problems: 0`.
- **Relational:** run the generator. The output is deterministic: two runs give byte-identical `.dot` files (the same SHA-256
  is printed at the end). Do not edit the `.dot` files by hand.

```
python sql/tools/er_diagram.py              # needs Graphviz: dot on the PATH, or Ubuntu in WSL
python sql/tools/er_diagram.py --no-render  # only the .dot files and coverage.md
python sql/tools/erdplus_check.py           # ERDPlus ER against create.sql
```
