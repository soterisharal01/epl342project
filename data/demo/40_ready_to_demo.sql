-- MDMS-Cy, DEMO-1: ΚΑΤΑΣΤΑΣΗ "έτοιμο για επίδειξη" της βάσης για την προφορική εξέταση (7-8/12/2026).
-- Τρέχει ΜΟΝΟ στο release build (build_all.py --release), ΜΕΤΑ το data/small/00_base.sql και το sql/import.sql.
-- Δεν αλλάζει το create.sql ούτε το 00_base.sql. Τεκμηρίωση: docs/25-ready-to-demo.md.
--
-- Τι προσθέτει (ό,τι ήδη υπάρχει στο base/large δεν ξαναγράφεται, βλ. πίνακα ελέγχου στο doc 25):
--   1. prosumer1: καταναλωτής με φωτοβολταϊκά (εξαγωγή 2.8.0), ενεργός μετρητής, 1.8.0 + 2.8.0, τιμολόγια.
--   2. consumer3: καταναλωτής με αίτημα GDPR σε "Pre-approved" (περιμένει τον Admin), με ωμές μετρήσεις
--      Σεπ/Οκτ 2026 (παλαιότερες του 1 μηνός), aggregates, πληρωμές.
--   3. Ενεργός μετρητής SN-DEMO-OLD1 με ιστορικό > 1 έτους (εγκατάσταση 1/9/2025, aggregates 1/10/2025-19/11/2026),
--      με αίτημα βλάβης του κατόχου, έτοιμος για εργασία Replacement.
--   4. Εργασία Installation (Assigned) για τον tech1 σε νέο υποστατικό του prosumer1 (ζωντανή εγκατάσταση).
--   5. Καταγεγραμμένο πακέτο "Meter not active" (μετρητής σε αναμονή επιβεβαίωσης) μέσω sp_dso_ingest_packet.
-- Όπου υπάρχει διαδικασία, καλείται η διαδικασία (καταχώριση, υποβολή GDPR, προέγκριση, αίτημα, εργασία, λήψη πακέτου).
-- Άμεσα INSERT μόνο εκεί που μια διαδικασία δεν μπορεί να γράψει παρελθόν (εγκαταστάσεις, ιστορικό μετρήσεων, πληρωμές).
-- Όλοι οι χρόνοι σε UTC. Κωδικός όλων των χρηστών demo: Mdms2026! (ίδιο hash με το 00_base.sql).
SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

-- ---------------------------------------------------------------------------------------------
-- 0. Βοηθητικοί πίνακες: 0..499 και 0..95 (θέσεις 15λέπτου μέσα στην ημέρα)
-- ---------------------------------------------------------------------------------------------
DROP TABLE IF EXISTS #t500;
DROP TABLE IF EXISTS #n96;
CREATE TABLE #t500 (n INT NOT NULL PRIMARY KEY);
INSERT #t500 (n) SELECT TOP (500) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 FROM sys.all_objects;
CREATE TABLE #n96 (n INT NOT NULL PRIMARY KEY);
INSERT #n96 (n) SELECT n FROM #t500 WHERE n < 96;
GO

-- ---------------------------------------------------------------------------------------------
-- 1. Τρεις εκτελέσεις VEE που "έκλεισαν" τις ιστορικές μετρήσεις (το VALIDATED_READING δείχνει σε VEE_RUN)
-- ---------------------------------------------------------------------------------------------
INSERT VEE_RUN (PeriodFrom, PeriodTo, StartedAt, FinishedAt) VALUES
  ('2025-10-01', '2025-10-08', '2025-10-09 01:00:00', '2025-10-09 01:02:00'),
  ('2026-09-01', '2026-10-08', '2026-10-09 01:00:00', '2026-10-09 01:02:00'),
  ('2026-11-13', '2026-11-20', '2026-11-20 01:00:00', '2026-11-20 01:02:00');
GO

-- ---------------------------------------------------------------------------------------------
-- 2. prosumer1: καταχώριση (διαδικασία), υποστατικό (διαδικασία), μετρητής, συμβόλαιο, τιμολόγια
--    Υποστατικό στον μετασχηματιστή-φύλλο T-NIC-A01 (L1 T-ROOT -> L2 T-NIC -> L3 T-NIC-A -> φύλλο).
-- ---------------------------------------------------------------------------------------------
DECLARE @pw VARCHAR(255) = '$2y$10$9.385gryv47XiLky6c9V8O8Q4hKNuLvd3U/2gssSr7furIeuVaorS';
DECLARE @op INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'operator');
DECLARE @tech INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'tech1');
DECLARE @tr INT = 100004;   -- leaf T-NIC-A01 (ID fixed by the large set; coordinates below are its geofence centre)
DECLARE @lat DECIMAL(9,6), @lon DECIMAL(9,6);
SELECT @lat = (g.MinLat + g.MaxLat) / 2, @lon = (g.MinLon + g.MaxLon) / 2
FROM TRANSFORMER t JOIN GEOFENCE g ON g.GeofenceID = t.GeofenceID WHERE t.TransformerID = @tr;
DECLARE @u INT, @p INT, @m INT, @t INT, @b INT, @c INT, @i1 INT;
CREATE TABLE #r (Id INT);

INSERT #r EXEC sp_auth_register_consumer @Username = N'prosumer1', @PasswordHash = @pw, @Email = 'prosumer1@example.cy',
     @Phone = '99000011', @FirstName = N'Αντρέας', @LastName = N'Φωτίου', @Channels = 'Email,SMS';
SELECT @u = Id FROM #r; DELETE #r;

INSERT #r EXEC sp_consumer_add_premise @UserID = @u, @Address = N'Οδός Ηλιακή 12, Λευκωσία', @PostalCode = '2108',
     @Latitude = @lat, @Longitude = @lon, @UsageType = 'Residential', @ParishID = 2, @SchemeID = 2, @StartDate = '2026-01-15';
SELECT @p = Id FROM #r; DELETE #r;

-- Μετρητής ενεργός (εγκατάσταση από τον tech1, επιβεβαίωση από τον operator, 10-11/11/2026)
INSERT METER (SerialNumber, NetworkID, Firmware, MaxLoadAmps, Latitude, Longitude, Status, ModelID, CommTypeID, TransformerID)
VALUES ('SN-DEMO-PRO1', 'EAC-DEMO-PRO1', '2.0.1', 60, @lat, @lon, 'Active', 1, 1, @tr);
SET @m = SCOPE_IDENTITY();
INSERT METER_CONNECTED_PHASE (MeterID, ConnectedPhase) VALUES (@m, 'L1');
INSERT FIELD_TASK (TaskType, ScheduledFrom, ScheduledTo, Status, Result, CreatedAt, CompletedAt, TechnicianID, PremiseID, MeterID, RequestID)
VALUES ('Installation', '2026-11-10 09:00:00', '2026-11-10 11:00:00', 'Done', N'Εγκαταστάθηκε ο μετρητής SN-DEMO-PRO1',
        '2026-11-08 09:00:00', '2026-11-10 10:30:00', @tech, @p, NULL, NULL);
SET @t = SCOPE_IDENTITY();
INSERT METER_INSTALLATION (InstalledAt, ConfirmationStatus, ConfirmedAt, ConfirmComment, MeterID, PremiseID, ConfirmedBy, TaskID)
VALUES ('2026-11-10 10:00:00', 'Confirmed', '2026-11-11 09:00:00', N'Έλεγχος εγγράφων OK', @m, @p, @op, @t);

-- Λογαριασμός, συμβόλαιο (προμηθευτής 1), τιμολόγια, πληρωμή
INSERT BANK_ACCOUNT (IBAN, HolderName, UserID) VALUES ('CY17002001280000000000007001', N'Αντρέας Φωτίου', @u);
SET @b = SCOPE_IDENTITY();
INSERT ACCOUNT_FOR (BankAccountID, PremiseID) VALUES (@b, @p);
INSERT SUPPLY_CONTRACT (StartDate, EndDate, UserID, PremiseID, SupplierID, TariffTypeID) VALUES ('2026-01-15', NULL, @u, @p, 1, 1);
SET @c = SCOPE_IDENTITY();
INSERT INVOICE (IssueDate, PeriodFrom, PeriodTo, Amount, Status, UserID, ContractID)
VALUES ('2026-10-05', '2026-09-01', '2026-09-30', 41.10, 'Paid', @u, @c);
SET @i1 = SCOPE_IDENTITY();
INSERT PAYMENT (Amount, PaidAt, Reference, InvoiceID, BankAccountID) VALUES (41.10, '2026-10-12 10:15:00', N'PAY-DEMO-PRO1-01', @i1, @b);
INSERT INVOICE (IssueDate, PeriodFrom, PeriodTo, Amount, Status, UserID, ContractID)
VALUES ('2026-11-05', '2026-10-01', '2026-10-31', 36.20, 'Issued', @u, @c);
-- Ο aggregator βλέπει το υποστατικό στο χαρτοφυλάκιο 1
INSERT INCLUDES (PortfolioID, PremiseID, StartDate, EndDate) VALUES (1, @p, '2026-11-01', NULL);
DROP TABLE #r;
GO

-- ---------------------------------------------------------------------------------------------
-- 3. consumer3: ο καταναλωτής του αιτήματος GDPR (υποστατικό στο φύλλο T-LIM-C01, Λεμεσός)
-- ---------------------------------------------------------------------------------------------
DECLARE @pw VARCHAR(255) = '$2y$10$9.385gryv47XiLky6c9V8O8Q4hKNuLvd3U/2gssSr7furIeuVaorS';
DECLARE @op INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'operator');
DECLARE @tech INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'tech1');
DECLARE @tr INT = 100024;   -- leaf T-LIM-C01
DECLARE @lat DECIMAL(9,6), @lon DECIMAL(9,6);
SELECT @lat = (g.MinLat + g.MaxLat) / 2, @lon = (g.MinLon + g.MaxLon) / 2
FROM TRANSFORMER t JOIN GEOFENCE g ON g.GeofenceID = t.GeofenceID WHERE t.TransformerID = @tr;
DECLARE @u INT, @p INT, @m INT, @t INT, @b INT, @c INT, @i INT;
CREATE TABLE #r (Id INT);

INSERT #r EXEC sp_auth_register_consumer @Username = N'consumer3', @PasswordHash = @pw, @Email = 'consumer3@example.cy',
     @Phone = '99000012', @FirstName = N'Χρίστος', @LastName = N'Κυριάκου', @Channels = 'Email';
SELECT @u = Id FROM #r; DELETE #r;

INSERT #r EXEC sp_consumer_add_premise @UserID = @u, @Address = N'Οδός Αρχαίου Θεάτρου 4, Λεμεσός', @PostalCode = '3036',
     @Latitude = @lat, @Longitude = @lon, @UsageType = 'Residential', @ParishID = 3, @SchemeID = 1, @StartDate = '2026-05-15';
SELECT @p = Id FROM #r; DELETE #r;

INSERT METER (SerialNumber, NetworkID, Firmware, MaxLoadAmps, Latitude, Longitude, Status, ModelID, CommTypeID, TransformerID)
VALUES ('SN-DEMO-GDP1', 'EAC-DEMO-GDP1', '1.4.2', 60, @lat, @lon, 'Active', 1, 1, @tr);
SET @m = SCOPE_IDENTITY();
INSERT METER_CONNECTED_PHASE (MeterID, ConnectedPhase) VALUES (@m, 'L1');
INSERT FIELD_TASK (TaskType, ScheduledFrom, ScheduledTo, Status, Result, CreatedAt, CompletedAt, TechnicianID, PremiseID, MeterID, RequestID)
VALUES ('Installation', '2026-05-20 09:00:00', '2026-05-20 11:00:00', 'Done', N'Εγκαταστάθηκε ο μετρητής SN-DEMO-GDP1',
        '2026-05-18 09:00:00', '2026-05-20 10:30:00', @tech, @p, NULL, NULL);
SET @t = SCOPE_IDENTITY();
INSERT METER_INSTALLATION (InstalledAt, ConfirmationStatus, ConfirmedAt, ConfirmComment, MeterID, PremiseID, ConfirmedBy, TaskID)
VALUES ('2026-05-20 10:00:00', 'Confirmed', '2026-05-21 09:00:00', N'Έλεγχος εγγράφων OK', @m, @p, @op, @t);

-- Ιστορικό πληρωμών: 3 πληρωμένα τιμολόγια (Ιούλιος-Σεπτέμβριος 2026) + 1 εκδοθέν (Οκτώβριος)
INSERT BANK_ACCOUNT (IBAN, HolderName, UserID) VALUES ('CY17002001280000000000007002', N'Χρίστος Κυριάκου', @u);
SET @b = SCOPE_IDENTITY();
INSERT ACCOUNT_FOR (BankAccountID, PremiseID) VALUES (@b, @p);
INSERT SUPPLY_CONTRACT (StartDate, EndDate, UserID, PremiseID, SupplierID, TariffTypeID) VALUES ('2026-05-15', NULL, @u, @p, 1, 1);
SET @c = SCOPE_IDENTITY();
INSERT INVOICE (IssueDate, PeriodFrom, PeriodTo, Amount, Status, UserID, ContractID)
VALUES ('2026-08-05', '2026-07-01', '2026-07-31', 58.30, 'Paid', @u, @c);
SET @i = SCOPE_IDENTITY();
INSERT PAYMENT (Amount, PaidAt, Reference, InvoiceID, BankAccountID) VALUES (58.30, '2026-08-11 09:20:00', N'PAY-DEMO-GDP1-07', @i, @b);
INSERT INVOICE (IssueDate, PeriodFrom, PeriodTo, Amount, Status, UserID, ContractID)
VALUES ('2026-09-05', '2026-08-01', '2026-08-31', 63.75, 'Paid', @u, @c);
SET @i = SCOPE_IDENTITY();
INSERT PAYMENT (Amount, PaidAt, Reference, InvoiceID, BankAccountID) VALUES (63.75, '2026-09-10 18:05:00', N'PAY-DEMO-GDP1-08', @i, @b);
INSERT INVOICE (IssueDate, PeriodFrom, PeriodTo, Amount, Status, UserID, ContractID)
VALUES ('2026-10-05', '2026-09-01', '2026-09-30', 49.90, 'Paid', @u, @c);
SET @i = SCOPE_IDENTITY();
INSERT PAYMENT (Amount, PaidAt, Reference, InvoiceID, BankAccountID) VALUES (49.90, '2026-10-13 12:40:00', N'PAY-DEMO-GDP1-09', @i, @b);
INSERT INVOICE (IssueDate, PeriodFrom, PeriodTo, Amount, Status, UserID, ContractID)
VALUES ('2026-11-05', '2026-10-01', '2026-10-31', 44.20, 'Issued', @u, @c);
DROP TABLE #r;
GO

-- ---------------------------------------------------------------------------------------------
-- 4. Ενεργός μετρητής SN-DEMO-OLD1 με ιστορικό > 1 έτους, στο υποστατικό του consumer2 (φύλλο T-NIC-B01),
--    μαζί με αίτημα βλάβης (Submitted) από τον κάτοχο: ο operator δημιουργεί από αυτό την εργασία Replacement.
-- ---------------------------------------------------------------------------------------------
DECLARE @op INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'operator');
DECLARE @tech INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'tech1');
DECLARE @u INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'consumer2');
DECLARE @tr INT = 100014;   -- leaf T-NIC-B01
DECLARE @lat DECIMAL(9,6), @lon DECIMAL(9,6);
SELECT @lat = (g.MinLat + g.MaxLat) / 2, @lon = (g.MinLon + g.MaxLon) / 2
FROM TRANSFORMER t JOIN GEOFENCE g ON g.GeofenceID = t.GeofenceID WHERE t.TransformerID = @tr;
DECLARE @p INT, @m INT, @t INT;
CREATE TABLE #r (Id INT);

INSERT #r EXEC sp_consumer_add_premise @UserID = @u, @Address = N'Οδός Παλαιού Μετρητή 3, Λευκωσία', @PostalCode = '1070',
     @Latitude = @lat, @Longitude = @lon, @UsageType = 'Residential', @ParishID = 1, @SchemeID = 1, @StartDate = '2025-08-01';
SELECT @p = Id FROM #r; DELETE #r;

INSERT METER (SerialNumber, NetworkID, Firmware, MaxLoadAmps, Latitude, Longitude, Status, ModelID, CommTypeID, TransformerID)
VALUES ('SN-DEMO-OLD1', 'EAC-DEMO-OLD1', '1.2.0', 60, @lat, @lon, 'Active', 1, 2, @tr);
SET @m = SCOPE_IDENTITY();
INSERT METER_CONNECTED_PHASE (MeterID, ConnectedPhase) VALUES (@m, 'L1');
INSERT FIELD_TASK (TaskType, ScheduledFrom, ScheduledTo, Status, Result, CreatedAt, CompletedAt, TechnicianID, PremiseID, MeterID, RequestID)
VALUES ('Installation', '2025-09-01 09:00:00', '2025-09-01 11:00:00', 'Done', N'Εγκαταστάθηκε ο μετρητής SN-DEMO-OLD1',
        '2025-08-29 09:00:00', '2025-09-01 10:30:00', @tech, @p, NULL, NULL);
SET @t = SCOPE_IDENTITY();
INSERT METER_INSTALLATION (InstalledAt, ConfirmationStatus, ConfirmedAt, ConfirmComment, MeterID, PremiseID, ConfirmedBy, TaskID)
VALUES ('2025-09-01 10:00:00', 'Confirmed', '2025-09-02 09:00:00', N'Έλεγχος εγγράφων OK', @m, @p, @op, @t);

INSERT #r EXEC sp_consumer_submit_request @UserID = @u, @PremiseID = @p, @MeterID = @m, @RequestType = 'Fault report',
     @Description = N'Ο μετρητής λειτουργεί 14 μήνες και δείχνει ασταθείς ενδείξεις το βράδυ. Ζητώ αντικατάσταση.';
DROP TABLE #r;
GO

-- ---------------------------------------------------------------------------------------------
-- 5. Έγγραφα εξοπλισμού των τριών νέων ενεργών μετρητών (Accepted, 3 τύποι: όπως θέλει η επιβεβαίωση)
-- ---------------------------------------------------------------------------------------------
INSERT DOCUMENT (DocType, DocNumber, IssueDate, ExpiryDate, FilePath, ReviewStatus, ReviewComment, ReviewedAt, TechnicianID, MeterID, ReviewedBy)
SELECT v.DocType, CONCAT(N'DOC-', m.SerialNumber, N'-', v.k), CAST(DATEADD(DAY, -30, i.InstalledAt) AS DATE),
       CAST(DATEADD(YEAR, 5, i.InstalledAt) AS DATE), CONCAT(N'docs/', m.SerialNumber, N'_', v.k, N'.pdf'),
       'Accepted', N'OK', i.ConfirmedAt, NULL, m.MeterID, i.ConfirmedBy
FROM METER m
JOIN METER_INSTALLATION i ON i.MeterID = m.MeterID
CROSS JOIN (VALUES ('Calibration certificate', 1), ('CE and protocol declaration', 2), ('Encryption certificate', 3)) AS v (DocType, k)
WHERE m.SerialNumber IN ('SN-DEMO-PRO1', 'SN-DEMO-GDP1', 'SN-DEMO-OLD1');
GO

-- ---------------------------------------------------------------------------------------------
-- 6. Ιστορικό μετρήσεων των τριών μετρητών. ΕΝΑ σύνολο συναρτήσεων παράγει ΟΛΕΣ τις 15λεπτες τιμές στη μνήμη (#ser)
--    και από αυτές γράφονται: (α) ωμές + επικυρωμένες μόνο για τις ημέρες "δείγμα", (β) τα aggregates, ώστε να
--    συμφωνούν ακριβώς με τις 15λεπτες τιμές. Ενέργεια ανά 15λεπτο σε milli-kWh, μετρητής = αρχική τιμή + σώρευση.
--    Δείγματα (15λεπτες): prosumer 18-19/11/2026 (1.8.0 και 2.8.0), consumer3 1-7/9 και 1-7/10/2026,
--    SN-DEMO-OLD1 1-7/10/2025 και 13-19/11/2026. Day aggregates: για το SN-DEMO-OLD1 κάθε ημέρα 1/10/2025-19/11/2026
--    (415 ημέρες), Month aggregates για τους 13 πλήρεις μήνες 10/2025-10/2026.
-- ---------------------------------------------------------------------------------------------
DECLARE @mp INT = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-DEMO-PRO1');
DECLARE @mg INT = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-DEMO-GDP1');
DECLARE @mo INT = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-DEMO-OLD1');
DECLARE @r25 INT = (SELECT RunID FROM VEE_RUN WHERE PeriodFrom = '2025-10-01' AND PeriodTo = '2025-10-08');
DECLARE @r26a INT = (SELECT RunID FROM VEE_RUN WHERE PeriodFrom = '2026-09-01' AND PeriodTo = '2026-10-08');
DECLARE @r26n INT = (SELECT RunID FROM VEE_RUN WHERE PeriodFrom = '2026-11-13' AND PeriodTo = '2026-11-20');
DECLARE @d1 DATE = '2025-10-01', @d2 DATE = '2026-09-01', @d3 DATE = '2026-10-01', @d4 DATE = '2026-11-13', @d5 DATE = '2026-11-18';

DROP TABLE IF EXISTS #cfg;
DROP TABLE IF EXISTS #sample;
DROP TABLE IF EXISTS #ser;
CREATE TABLE #cfg (MeterID INT NOT NULL, Code VARCHAR(20) NOT NULL, StartCtr DECIMAL(15,4) NOT NULL,
                   DFrom DATE NOT NULL, DTo DATE NOT NULL, Kind CHAR(1) NOT NULL, AllDays BIT NOT NULL);
INSERT #cfg (MeterID, Code, StartCtr, DFrom, DTo, Kind, AllDays) VALUES
  (@mp, '1.8.0', 3200.0, '2026-11-18', '2026-11-19', 'L', 0),
  (@mp, '2.8.0', 1500.0, '2026-11-18', '2026-11-19', 'P', 0),
  (@mg, '1.8.0',  900.0, '2026-09-01', '2026-10-07', 'L', 0),
  (@mo, '1.8.0', 4100.0, '2025-10-01', '2026-11-19', 'L', 1);

CREATE TABLE #sample (MeterID INT NOT NULL, D DATE NOT NULL, RunID INT NOT NULL, VAt DATETIME2(0) NOT NULL, PRIMARY KEY (MeterID, D));
INSERT #sample (MeterID, D, RunID, VAt)
SELECT @mp, DATEADD(DAY, t.n, @d5), @r26n, '2026-11-20 01:00:00' FROM #t500 t WHERE t.n <= 1
UNION ALL SELECT @mg, DATEADD(DAY, t.n, @d2), @r26a, '2026-10-09 01:00:00' FROM #t500 t WHERE t.n <= 6
UNION ALL SELECT @mg, DATEADD(DAY, t.n, @d3), @r26a, '2026-10-09 01:00:00' FROM #t500 t WHERE t.n <= 6
UNION ALL SELECT @mo, DATEADD(DAY, t.n, @d1), @r25, '2025-10-09 01:00:00' FROM #t500 t WHERE t.n <= 6
UNION ALL SELECT @mo, DATEADD(DAY, t.n, @d4), @r26n, '2026-11-20 01:00:00' FROM #t500 t WHERE t.n <= 6;

CREATE TABLE #ser (MeterID INT NOT NULL, Code VARCHAR(20) NOT NULL, Ts DATETIME2(0) NOT NULL, D DATE NOT NULL,
                   E INT NOT NULL, Ctr DECIMAL(15,4) NOT NULL, PRIMARY KEY (MeterID, Code, Ts));
;WITH x AS (
    SELECT c.MeterID, c.Code, c.StartCtr, c.Kind, DATEADD(DAY, t.n, c.DFrom) AS D, n.n AS S,
           DATEADD(MINUTE, 15 * n.n, CAST(DATEADD(DAY, t.n, c.DFrom) AS DATETIME2(0))) AS Ts,
           DATEDIFF(DAY, '2025-01-01', DATEADD(DAY, t.n, c.DFrom)) AS Dn
    FROM #cfg c
    JOIN #t500 t ON t.n <= DATEDIFF(DAY, c.DFrom, c.DTo)
    CROSS JOIN #n96 n),
e AS (
    SELECT MeterID, Code, StartCtr, D, Ts,
           CASE WHEN Kind = 'L' THEN 120 + ((S * 37 + Dn * 11) % 180)
                                     + CASE WHEN S BETWEEN 64 AND 80 THEN 250 WHEN S < 20 THEN -40 ELSE 0 END
                WHEN S BETWEEN 22 AND 60 THEN 700 - ABS(S - 41) * 30 + ((S * 13 + Dn * 7) % 60)
                ELSE 0 END AS E
    FROM x)
INSERT #ser (MeterID, Code, Ts, D, E, Ctr)
SELECT MeterID, Code, Ts, D, E,
       CAST(StartCtr + SUM(E) OVER (PARTITION BY MeterID, Code ORDER BY Ts ROWS UNBOUNDED PRECEDING) / 1000.0 AS DECIMAL(15,4))
FROM e;

-- Ένα πακέτο ανά (μετρητής, ημέρα-δείγμα), όπως στο large set (μικρό JSON)
INSERT TELEMETRY_PACKET (ReceivedNetworkID, TransmissionTimestamp, ReceivedAt, NetworkType, SignalDbm, RawPayload, IngestStatus, ErrorMessage, MeterID)
SELECT m.NetworkID, DATEADD(MINUTE, 1425, CAST(s.D AS DATETIME2(0))), DATEADD(SECOND, 20, DATEADD(MINUTE, 1425, CAST(s.D AS DATETIME2(0)))),
       'NB-IoT', -88, CONCAT(N'{"id":"', m.NetworkID, N'","day":"', CONVERT(VARCHAR(10), s.D, 23), N'","intervals":96}'),
       'Accepted', NULL, s.MeterID
FROM #sample s JOIN METER m ON m.MeterID = s.MeterID;

INSERT RAW_READING (MeterID, ObisCode, IntervalStart, ReceivedValue, VeeStatus, PacketID)
SELECT s.MeterID, s.Code, s.Ts, s.Ctr, 'Validated', p.PacketID
FROM #ser s
JOIN #sample sp ON sp.MeterID = s.MeterID AND sp.D = s.D
JOIN TELEMETRY_PACKET p ON p.MeterID = s.MeterID AND p.TransmissionTimestamp = DATEADD(MINUTE, 1425, CAST(s.D AS DATETIME2(0)));

INSERT VALIDATED_READING (MeterID, ObisCode, IntervalStart, Value, Quality, RunID, ValidatedAt)
SELECT s.MeterID, s.Code, s.Ts, CAST(s.E / 1000.0 AS DECIMAL(15,4)), 'Validated', sp.RunID, sp.VAt
FROM #ser s JOIN #sample sp ON sp.MeterID = s.MeterID AND sp.D = s.D;

INSERT METER_AGGREGATE (MeterID, ObisCode, PeriodType, PeriodStart, SumValue, ReadingCount, EstimatedCount)
SELECT s.MeterID, s.Code, 'Day', s.D, CAST(SUM(s.E) / 1000.0 AS DECIMAL(18,4)), COUNT(*), 0
FROM #ser s JOIN #cfg c ON c.MeterID = s.MeterID AND c.Code = s.Code
WHERE c.AllDays = 1 OR EXISTS (SELECT 1 FROM #sample sp WHERE sp.MeterID = s.MeterID AND sp.D = s.D)
GROUP BY s.MeterID, s.Code, s.D;

;WITH mm AS (
    SELECT s.MeterID, s.Code, DATEFROMPARTS(YEAR(s.D), MONTH(s.D), 1) AS M, s.D, s.E
    FROM #ser s JOIN #cfg c ON c.MeterID = s.MeterID AND c.Code = s.Code WHERE c.AllDays = 1)
INSERT METER_AGGREGATE (MeterID, ObisCode, PeriodType, PeriodStart, SumValue, ReadingCount, EstimatedCount)
SELECT MeterID, Code, 'Month', M, CAST(SUM(E) / 1000.0 AS DECIMAL(18,4)), COUNT(*), 0
FROM mm GROUP BY MeterID, Code, M
HAVING COUNT(DISTINCT D) = DAY(EOMONTH(M));

-- Aggregates του φύλλου μετασχηματιστή για τις ημέρες-δείγμα του prosumer και του consumer3 (ένας μετρητής ανά φύλλο εδώ)
INSERT TRANSFORMER_AGGREGATE (TransformerID, ObisCode, PeriodType, PeriodStart, SumValue, MeterCount, ComputedAt)
SELECT m.TransformerID, s.Code, 'Day', s.D, CAST(SUM(s.E) / 1000.0 AS DECIMAL(18,4)), 1, DATEADD(MINUTE, 3, sp.VAt)
FROM #ser s
JOIN #sample sp ON sp.MeterID = s.MeterID AND sp.D = s.D
JOIN METER m ON m.MeterID = s.MeterID
WHERE s.MeterID IN (@mp, @mg)
GROUP BY m.TransformerID, s.Code, s.D, sp.VAt;

DROP TABLE #ser; DROP TABLE #sample; DROP TABLE #cfg;
GO

-- ---------------------------------------------------------------------------------------------
-- 7. Αίτημα GDPR (Right to be Forgotten) του consumer3 σε στάδιο ΤΕΛΙΚΗΣ ΕΓΚΡΙΣΗΣ: το έχει υποβάλει ο ίδιος
--    και ο operator το έχει εξετάσει και προεγκρίνει (Pre-approved). Περιμένει τον Admin ("Έγκριση", μετά "Εφαρμογή").
-- ---------------------------------------------------------------------------------------------
DECLARE @op INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'operator');
DECLARE @u INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'consumer3');
DECLARE @g INT;
CREATE TABLE #g (Id INT);
CREATE TABLE #g2 (Id INT, Status VARCHAR(12));
INSERT #g EXEC sp_gdpr_submit @UserID = @u, @RequestType = 'Erasure';
SELECT @g = Id FROM #g;
INSERT #g2 EXEC sp_gdpr_start_review @UserID = @op, @GdprRequestID = @g;
INSERT #g2 EXEC sp_gdpr_preapprove @UserID = @op, @GdprRequestID = @g, @Approve = 1,
     @Comment = N'Ταυτότητα επιβεβαιώθηκε. Προέγκριση: περιμένει την τελική απόφαση του Admin.';
DROP TABLE #g; DROP TABLE #g2;
GO

-- ---------------------------------------------------------------------------------------------
-- 8. Ζωντανή εγκατάσταση: νέο υποστατικό του prosumer1 (φύλλο T-NIC-A03) και εργασία Installation (Assigned) για τον tech1.
--    Ο tech1 την αποδέχεται, καταχωρεί μετρητή SN-DEMO-NEW1 / EAC-DEMO-NEW1 (coordinates of the task premise), ο operator τον επιβεβαιώνει.
-- ---------------------------------------------------------------------------------------------
DECLARE @op INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'operator');
DECLARE @tech INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'tech1');
DECLARE @u INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'prosumer1');
DECLARE @p INT;
DECLARE @lat DECIMAL(9,6), @lon DECIMAL(9,6);   -- centre of leaf 100006 (T-NIC-A03), read at runtime
SELECT @lat = (g.MinLat + g.MaxLat) / 2, @lon = (g.MinLon + g.MaxLon) / 2
FROM TRANSFORMER t JOIN GEOFENCE g ON g.GeofenceID = t.GeofenceID WHERE t.TransformerID = 100006;
CREATE TABLE #r (Id INT);
INSERT #r EXEC sp_consumer_add_premise @UserID = @u, @Address = N'Οδός Νέας Εγκατάστασης 8, Λευκωσία', @PostalCode = '2108',
     @Latitude = @lat, @Longitude = @lon, @UsageType = 'Residential', @ParishID = 2, @SchemeID = 2, @StartDate = '2026-11-20';
SELECT @p = Id FROM #r; DELETE #r;
INSERT #r EXEC sp_task_create @UserID = @op, @TaskType = 'Installation', @ScheduledFrom = '2026-12-08 09:00:00',
     @ScheduledTo = '2026-12-08 11:00:00', @TechnicianID = @tech, @PremiseID = @p;
DROP TABLE #r;
GO

-- ---------------------------------------------------------------------------------------------
-- 9. Καταγεγραμμένη αποτυχία λήψης: πακέτο από μετρητή σε αναμονή επιβεβαίωσης (EAC-LIM-2002 = SN-0005).
--    Η sp_dso_ingest_packet το γράφει ως 'Meter not active' + συμβάν, χωρίς καμία μέτρηση.
--    (Το πακέτο από άγνωστο μετρητή EAC-XXX-9999 υπάρχει ήδη από το 00_base.sql.)
-- ---------------------------------------------------------------------------------------------
DECLARE @dso INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'dso1');
DECLARE @json NVARCHAR(MAX) = N'{"Meter_Network_ID":"EAC-LIM-2002","Transmission_Timestamp":"2026-12-02T08:00:00Z","Cell_Signal_Strength_dBm":-95,"Network_Type":"NB-IoT","Telemetry_Payload":[{"obis":"1.8.0","value":10.0,"unit":"kWh"}]}';
CREATE TABLE #pk (PacketID BIGINT, IngestStatus VARCHAR(18), ReadingsStored INT, ErrorMessage NVARCHAR(1000));
INSERT #pk EXEC sp_dso_ingest_packet @UserID = @dso, @PayloadJson = @json;
DROP TABLE #pk;
GO

DROP TABLE IF EXISTS #n96;
DROP TABLE IF EXISTS #t500;
GO
PRINT N'40_ready_to_demo.sql: OK (prosumer1, consumer3 + αίτημα GDPR Pre-approved, SN-DEMO-OLD1 με ιστορικό > 1 έτους, εργασία Installation για tech1, πακέτο Meter not active)';
