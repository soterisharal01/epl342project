-- verify_release.sql (REL-1): read-only checks after the release build. Changes nothing.
-- Run in SSMS or: run_sql.ps1 -File sql\tools\verify_release.sql   (every line must say OK)
-- Large-set rows have IDs >= 100000 (exact counts); base rows are counted separately.

-- 1. Space: the data file must stay under 27 MB (the department cap).
SELECT CAST(SUM(FILEPROPERTY(name, 'SpaceUsed')) * 8 / 1024.0 AS DECIMAL(9,2)) AS UsedMB,
       CAST(SUM(size) * 8 / 1024.0 AS DECIMAL(9,2)) AS AllocatedMB,
       CASE WHEN SUM(FILEPROPERTY(name, 'SpaceUsed')) * 8 / 1024.0 < 27 THEN 'OK under 27 MB' ELSE 'FAIL over the cap' END AS Verdict
FROM sys.database_files WHERE type_desc = 'ROWS';

-- 2. Query Store must be off.
SELECT CASE WHEN actual_state_desc = 'OFF' THEN 'OK query store off' ELSE 'FAIL query store ' + actual_state_desc END AS QueryStore
FROM sys.database_query_store_options;

-- 3. Row counts: expected = rows of the large set (docs/13-data-sets.md) + the rows data/demo/40_ready_to_demo.sql adds with IDs >= 100000
--    (the rows of data/demo/45_recent_days.sql depend on the build date and are left out here; section 7 checks them)
--    (DEMO-1: +2 users, +4 premises, +3 meters, +6 invoices, +4 payments, +3,072 raw and validated rows, +446 meter aggregates, +31 packets).
SELECT t.Name, t.Expected, t.Actual, CASE WHEN t.Actual = t.Expected THEN 'OK' ELSE 'FAIL' END AS Verdict
FROM (
  SELECT 'USER_ACCOUNT (large)' AS Name, 1027 AS Expected, (SELECT COUNT(*) FROM USER_ACCOUNT WHERE UserID >= 100000) AS Actual UNION ALL
  SELECT 'PREMISE (large)' AS Name, 1104 AS Expected, (SELECT COUNT(*) FROM PREMISE WHERE PremiseID >= 100000) AS Actual UNION ALL
  SELECT 'METER (large)' AS Name, 1003 AS Expected, (SELECT COUNT(*) FROM METER WHERE MeterID >= 100000) AS Actual UNION ALL
  SELECT 'INVOICE (large)' AS Name, 2406 AS Expected, (SELECT COUNT(*) FROM INVOICE WHERE InvoiceID >= 100000) AS Actual UNION ALL
  SELECT 'PAYMENT (large)' AS Name, 1604 AS Expected, (SELECT COUNT(*) FROM PAYMENT WHERE PaymentID >= 100000) AS Actual UNION ALL
  SELECT 'RAW_READING (large meters)' AS Name, 33984 AS Expected, (SELECT COUNT(*) FROM RAW_READING WHERE MeterID >= 100000 AND NOT (MeterID = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-DEMO-PRO1') AND IntervalStart >= '2026-11-20')) AS Actual UNION ALL
  SELECT 'VALIDATED_READING (large)' AS Name, 33984 AS Expected, (SELECT COUNT(*) FROM VALIDATED_READING WHERE MeterID >= 100000 AND NOT (MeterID = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-DEMO-PRO1') AND IntervalStart >= '2026-11-20')) AS Actual UNION ALL
  SELECT 'METER_AGGREGATE (large)' AS Name, 768 AS Expected, (SELECT COUNT(*) FROM METER_AGGREGATE WHERE MeterID >= 100000 AND NOT (PeriodStart >= '2026-11-20' OR (PeriodType = 'Month' AND PeriodStart = '2026-11-01'))) AS Actual UNION ALL
  SELECT 'TELEMETRY_PACKET (large)' AS Name, 311 AS Expected, (SELECT COUNT(*) FROM TELEMETRY_PACKET WHERE PacketID >= 100000 AND NOT (MeterID IN (SELECT MeterID FROM METER WHERE SerialNumber IN ('SN-0001', 'SN-0002', 'SN-0003', 'SN-0004', 'SN-DEMO-PRO1')) AND TransmissionTimestamp >= '2026-11-20 06:00' AND RawPayload LIKE N'{"id":%')) AS Actual UNION ALL
  SELECT 'Base users (UserID < 1000)' AS Name, 10 AS Expected, (SELECT COUNT(*) FROM USER_ACCOUNT WHERE UserID < 1000) AS Actual
) AS t;

-- 4. The three indexes of indexes.sql exist.
SELECT n.Name, CASE WHEN i.name IS NULL THEN 'FAIL missing' ELSE 'OK' END AS Verdict
FROM (VALUES ('IX_INVOICE_User_IssueDate'), ('IX_FIELD_TASK_Technician_Status'), ('IX_RAW_READING_Pending')) AS n(Name)
LEFT JOIN sys.indexes i ON i.name = n.Name;

-- 5. Demo users exist (one per role).
SELECT u.Username, CASE WHEN a.UserID IS NULL THEN 'FAIL missing' ELSE 'OK ' + a.Role END AS Verdict
FROM (VALUES ('consumer1'),('operator'),('tech1'),('dso1'),('tso1'),('supplier1'),('aggregator1'),('admin')) AS u(Username)
LEFT JOIN USER_ACCOUNT a ON a.Username = u.Username;

-- 6. DEMO-1: the database is "ready to demo" (docs/25-ready-to-demo.md). Read-only. Every line must say OK.
--    Dates are relative to now (UTC), so the checks stay true on the exam days 7-8/12/2026.

-- 6a. Total rows of all user tables (the course asks for more than 10,000).
SELECT 'Total rows in user tables' AS Item, SUM(ps.row_count) AS Actual,
       CASE WHEN SUM(ps.row_count) > 10000 THEN 'OK' ELSE 'FAIL' END AS Verdict
FROM sys.dm_db_partition_stats ps JOIN sys.tables t ON t.object_id = ps.object_id
WHERE ps.index_id IN (0, 1);

-- 6b. Role accounts: one active account per role, consumer simple + prosumer, known demo users.
SELECT u.Username, u.ExpectedRole,
       CASE WHEN a.UserID IS NULL THEN 'FAIL missing'
            WHEN a.Role <> u.ExpectedRole OR a.AccountStatus <> 'Active' THEN 'FAIL role or status'
            WHEN u.Username = 'prosumer1' AND NOT EXISTS (
                 SELECT 1 FROM HOLDING h JOIN METER_INSTALLATION i ON i.PremiseID = h.PremiseID AND i.RemovedAt IS NULL
                 JOIN METER m ON m.MeterID = i.MeterID AND m.Status = 'Active'
                 JOIN VALIDATED_READING e ON e.MeterID = m.MeterID AND e.ObisCode = '2.8.0' AND e.Value > 0
                 JOIN PREMISE p ON p.PremiseID = h.PremiseID AND p.SchemeID = (SELECT SchemeID FROM SUPPLY_SCHEME WHERE Name = 'Net Metering')
                 WHERE h.UserID = a.UserID AND h.EndDate IS NULL) THEN 'FAIL prosumer has no PV export on an active meter'
            ELSE 'OK' END AS Verdict
FROM (VALUES ('consumer1','Consumer'),('prosumer1','Consumer'),('consumer3','Consumer'),('tech1','Technician'),('operator','Operator'),
             ('dso1','DSO'),('tso1','TSO'),('supplier1','Supplier'),('aggregator1','Aggregator'),('admin','Admin')) AS u (Username, ExpectedRole)
LEFT JOIN USER_ACCOUNT a ON a.Username = u.Username;

-- 6c. Pending workflows (item 2 of the course announcement).
SELECT c.Item, c.Actual, CASE WHEN c.Actual >= 1 THEN 'OK' ELSE 'FAIL' END AS Verdict
FROM (
  SELECT '2a technician Pending approval (tech2)' AS Item,
         (SELECT COUNT(*) FROM USER_ACCOUNT WHERE Role = 'Technician' AND ApprovalStatus = 'Pending' AND AccountStatus = 'Active') AS Actual UNION ALL
  SELECT '2b meter installed, confirmation Pending (SN-0005), 3 equipment documents',
         (SELECT COUNT(*) FROM METER_INSTALLATION i JOIN METER m ON m.MeterID = i.MeterID
           WHERE i.ConfirmationStatus = 'Pending' AND m.Status = 'Pending confirmation'
             AND (SELECT COUNT(DISTINCT d.DocType) FROM DOCUMENT d WHERE d.MeterID = m.MeterID AND d.ReviewStatus <> 'Rejected') = 3) UNION ALL
  SELECT '2b Active meter, installed > 1 year ago, history > 1 year, not removed (SN-DEMO-OLD1)',
         (SELECT COUNT(*) FROM METER m JOIN METER_INSTALLATION i ON i.MeterID = m.MeterID AND i.RemovedAt IS NULL AND i.ConfirmationStatus = 'Confirmed'
           WHERE m.Status = 'Active' AND i.InstalledAt < DATEADD(YEAR, -1, SYSUTCDATETIME())
             AND (SELECT DATEDIFF(DAY, MIN(a.PeriodStart), MAX(a.PeriodStart)) FROM METER_AGGREGATE a WHERE a.MeterID = m.MeterID AND a.PeriodType = 'Day') > 365
             AND EXISTS (SELECT 1 FROM RAW_READING r WHERE r.MeterID = m.MeterID AND r.IntervalStart < DATEADD(YEAR, -1, SYSUTCDATETIME()))) UNION ALL
  SELECT '2b ... and the owner has an open fault request on it (source of the Replacement task)',
         (SELECT COUNT(*) FROM SERVICE_REQUEST q JOIN METER m ON m.MeterID = q.MeterID WHERE m.SerialNumber = 'SN-DEMO-OLD1' AND q.Status = 'Submitted') UNION ALL
  SELECT '2c raw bundle Pending with gap (02:30 missing) and spike (04:00 jump > 20) on meter 1 (EAC-NIC-1001)',
         (SELECT COUNT(*) FROM RAW_READING r
           JOIN RAW_READING q ON q.MeterID = r.MeterID AND q.ObisCode = r.ObisCode AND q.IntervalStart = DATEADD(MINUTE, -15, r.IntervalStart)
           WHERE r.MeterID = 1 AND r.ObisCode = '1.8.0' AND r.VeeStatus = 'Pending' AND r.IntervalStart = '2026-11-20 04:00:00'
             AND r.ReceivedValue - q.ReceivedValue > 20
             AND NOT EXISTS (SELECT 1 FROM RAW_READING g WHERE g.MeterID = 1 AND g.ObisCode = '1.8.0' AND g.IntervalStart = '2026-11-20 02:30:00')
             AND EXISTS (SELECT 1 FROM RAW_READING g WHERE g.MeterID = 1 AND g.ObisCode = '1.8.0' AND g.IntervalStart = '2026-11-20 02:15:00')) UNION ALL
  SELECT '2c recorded failure: packet from an unknown meter + its event',
         (SELECT COUNT(*) FROM TELEMETRY_PACKET p JOIN EVENT e ON e.PacketID = p.PacketID AND e.EventType = 'Unmatched packet' WHERE p.IngestStatus = 'Unknown meter') UNION ALL
  SELECT '2c recorded failure: packet from the not-yet-confirmed meter EAC-LIM-2002 + its event',
         (SELECT COUNT(*) FROM TELEMETRY_PACKET p JOIN EVENT e ON e.PacketID = p.PacketID WHERE p.IngestStatus = 'Meter not active' AND p.ReceivedNetworkID = 'EAC-LIM-2002') UNION ALL
  SELECT '2c the paste-ready ghost id EAC-GHOST-0001 is still unused (live demo stays fresh)',
         CASE WHEN NOT EXISTS (SELECT 1 FROM METER WHERE NetworkID = 'EAC-GHOST-0001') AND NOT EXISTS (SELECT 1 FROM TELEMETRY_PACKET WHERE ReceivedNetworkID = 'EAC-GHOST-0001') THEN 1 ELSE 0 END UNION ALL
  SELECT '2d GDPR request Pre-approved (waits for Admin); consumer has raw > 1 month old, aggregates and payments',
         (SELECT COUNT(*) FROM GDPR_REQUEST g
           WHERE g.Status = 'Pre-approved' AND g.RequestType = 'Erasure' AND g.PreApprovedBy IS NOT NULL AND g.DecidedAt IS NULL
             AND EXISTS (SELECT 1 FROM HOLDING h JOIN METER_INSTALLATION i ON i.PremiseID = h.PremiseID
                          JOIN RAW_READING r ON r.MeterID = i.MeterID
                          WHERE h.UserID = g.ConsumerID AND r.IntervalStart < DATEADD(MONTH, -1, SYSUTCDATETIME()))
             AND EXISTS (SELECT 1 FROM HOLDING h JOIN METER_INSTALLATION i ON i.PremiseID = h.PremiseID
                          JOIN METER_AGGREGATE a ON a.MeterID = i.MeterID WHERE h.UserID = g.ConsumerID)
             AND EXISTS (SELECT 1 FROM PAYMENT pay JOIN INVOICE v ON v.InvoiceID = pay.InvoiceID WHERE v.UserID = g.ConsumerID)) UNION ALL
  SELECT '2d ... the log shows submit, start review and pre-approve',
         (SELECT COUNT(*) FROM GDPR_REQUEST g
           WHERE g.Status = 'Pre-approved' AND (SELECT COUNT(*) FROM AUDIT_LOG l WHERE l.ObjectType = 'GDPR_REQUEST' AND l.ObjectID = CAST(g.GdprRequestID AS VARCHAR(100))
                                                  AND l.Action IN ('Submit', 'Start review', 'Pre-approve')) = 3) UNION ALL
  SELECT '2 live install: Assigned Installation task for tech1 at a premise without a meter',
         (SELECT COUNT(*) FROM FIELD_TASK f JOIN USER_ACCOUNT u ON u.UserID = f.TechnicianID AND u.Username = 'tech1'
           WHERE f.TaskType = 'Installation' AND f.Status = 'Assigned'
             AND NOT EXISTS (SELECT 1 FROM METER_INSTALLATION i WHERE i.PremiseID = f.PremiseID))
) AS c;

-- 6d. Item 3: transformer/geofence hierarchy of at least 3 levels (L1 -> L2 -> L3), meters on the leaves,
--     validated readings in the latest interval so the current state can be computed (sp_tso_refresh_current_state).
;WITH t AS (
    SELECT TransformerID, ParentTransformerID, 1 AS Lvl FROM TRANSFORMER WHERE ParentTransformerID IS NULL
    UNION ALL
    SELECT c.TransformerID, c.ParentTransformerID, t.Lvl + 1 FROM TRANSFORMER c JOIN t ON c.ParentTransformerID = t.TransformerID)
SELECT x.Item, x.Actual, CASE WHEN x.Actual >= x.Need THEN 'OK' ELSE 'FAIL' END AS Verdict
FROM (
  SELECT 'Levels of the transformer tree (L1 root, L2, L3 ...)' AS Item, (SELECT MAX(Lvl) FROM t) AS Actual, 3 AS Need UNION ALL
  SELECT 'Leaf transformers (level 3 or deeper) that carry meters', (SELECT COUNT(DISTINCT m.TransformerID) FROM METER m JOIN t ON t.TransformerID = m.TransformerID WHERE t.Lvl >= 3), 3 UNION ALL
  SELECT 'Transformers that have their own geofence (all of them)', (SELECT COUNT(*) FROM TRANSFORMER tr JOIN GEOFENCE g ON g.GeofenceID = tr.GeofenceID), (SELECT COUNT(*) FROM TRANSFORMER) UNION ALL
  SELECT 'Meters in the latest validated interval (current state input)',
         (SELECT COUNT(DISTINCT v.MeterID) FROM VALIDATED_READING v
           WHERE v.ObisCode IN ('1.8.0', '2.8.0') AND v.IntervalStart = (SELECT MAX(IntervalStart) FROM VALIDATED_READING WHERE ObisCode IN ('1.8.0', '2.8.0'))), 3
) AS x;

-- 7. FIX-4 (data/demo/45_recent_days.sql): readings for every day up to yesterday, today's Pending for VEE,
--    aggregates up to yesterday, and the calendar-month retention rule (1 month = the current month only).
SELECT t.Name, t.Verdict FROM (
  SELECT 'consumer1 SN-0001: validated 15-min for yesterday (96)' AS Name,
         CASE WHEN (SELECT COUNT(*) FROM VALIDATED_READING v JOIN METER m ON m.MeterID = v.MeterID
                    WHERE m.SerialNumber = 'SN-0001' AND v.ObisCode = '1.8.0'
                      AND CAST(v.IntervalStart AS DATE) = DATEADD(DAY, -1, CAST(SYSUTCDATETIME() AS DATE))) = 96
              THEN 'OK' ELSE 'FAIL (rebuild today: dates are relative to the build)' END AS Verdict UNION ALL
  SELECT 'Day aggregate for yesterday (SN-0001, 1.8.0)',
         CASE WHEN EXISTS (SELECT 1 FROM METER_AGGREGATE a JOIN METER m ON m.MeterID = a.MeterID
                           WHERE m.SerialNumber = 'SN-0001' AND a.ObisCode = '1.8.0' AND a.PeriodType = 'Day'
                             AND a.PeriodStart = DATEADD(DAY, -1, CAST(SYSUTCDATETIME() AS DATE))) THEN 'OK' ELSE 'FAIL' END UNION ALL
  -- SN-0001..4: November closes only after the 20/11 VEE scenario is run and aggregates are built (a month closes when
  -- all its days are validated). The prosumer has no pending day, so its November is closed by the build.
  SELECT 'Month aggregate November 2026 (SN-DEMO-PRO1)',
         CASE WHEN EXISTS (SELECT 1 FROM METER_AGGREGATE a JOIN METER m ON m.MeterID = a.MeterID
                           WHERE m.SerialNumber = 'SN-DEMO-PRO1' AND a.PeriodType = 'Month' AND a.PeriodStart = '2026-11-01') THEN 'OK' ELSE 'FAIL' END UNION ALL
  SELECT 'Pending readings today for a live VEE',
         CASE WHEN EXISTS (SELECT 1 FROM RAW_READING WHERE VeeStatus = 'Pending' AND IntervalStart >= CAST(SYSUTCDATETIME() AS DATE))
              OR DATEPART(HOUR, SYSUTCDATETIME()) = 0 THEN 'OK' ELSE 'FAIL' END UNION ALL
  SELECT '20/11 VEE scenario still Pending (SN-0001 00:00-05:45)',
         CASE WHEN EXISTS (SELECT 1 FROM RAW_READING r JOIN METER m ON m.MeterID = r.MeterID
                           WHERE m.SerialNumber = 'SN-0001' AND r.VeeStatus = 'Pending' AND r.IntervalStart = '2026-11-20 04:00') THEN 'OK' ELSE 'FAIL' END UNION ALL
  SELECT 'Retention 1 month = current month only (fn_retention_cutoff)',
         CASE WHEN NOT EXISTS (SELECT 1 FROM fn_retention_cutoff(SYSUTCDATETIME()) WHERE RetentionMonths = 1
                               AND Cutoff <> CAST(DATEFROMPARTS(YEAR(SYSUTCDATETIME()), MONTH(SYSUTCDATETIME()), 1) AS DATETIME2(0)))
              THEN 'OK' ELSE 'FAIL' END
) t;
