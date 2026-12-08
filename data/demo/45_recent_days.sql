-- MDMS-Cy, FIX-4: μετρήσεις για ΚΑΘΕ ημέρα μέχρι χθες + σημερινές Pending για το VEE.
-- Τρέχει ΜΟΝΟ στο release build (build_all.py --release), ΜΕΤΑ το data/demo/40_ready_to_demo.sql.
-- Οι ημερομηνίες είναι ΣΧΕΤΙΚΕΣ με την ώρα του build (SYSUTCDATETIME), ώστε η βάση να είναι "τρέχουσα" την ημέρα της
-- εξέτασης: ξαναχτίστε τη βάση το πρωί της εξέτασης (docs/23-release.md).
--
-- Τι προσθέτει (μετρητές των καταναλωτών του demo):
--   * consumer1 (SN-0001, SN-0002), consumer2 (SN-0003, SN-0004): 1.8.0 από 21/11/2026 μέχρι ΧΘΕΣ, επικυρωμένα.
--     Η 20/11 μένει όπως ήταν: Pending 00:00-05:45 για το σενάριο VEE (spike 04:00, κενό 02:30, υπόταση 05:00).
--   * prosumer1 (SN-DEMO-PRO1): 1.8.0 και 2.8.0 από 20/11/2026 μέχρι ΧΘΕΣ, επικυρωμένα.
--   * ΣΗΜΕΡΑ: Pending μετρήσεις από 00:00 μέχρι το προηγούμενο 15λεπτο, για ζωντανό VEE, με ένα spike (SN-0002, 02:00)
--     και ένα κενό (SN-0001, 02:30) αν η ώρα του build είναι μετά από αυτά.
--   * Day aggregates (μετρητή και φύλλου) και το κλείσιμο του Νοεμβρίου: από τη ΔΙΑΔΙΚΑΣΙΑ sp_dso_build_aggregates_pending.
-- Έτσι: ο πελάτης βλέπει 15λεπτα του τρέχοντος μήνα (δωρεάν) και του προηγούμενου (με αγορά ιστορικού). Μετά από GDPR
-- (1 μήνας = μόνο ο τρέχων μήνας, FIX-4) τα 15λεπτα του προηγούμενου μήνα σβήνονται και τα αθροίσματα μένουν.
-- Μέγεθος: περίπου 96 x 6 σειρές x (ημέρες από 20/11) γραμμές RAW και ίσες VALIDATED (~2 MB στις 8/12).
SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

DROP TABLE IF EXISTS #t200;
DROP TABLE IF EXISTS #n96;
CREATE TABLE #t200 (n INT NOT NULL PRIMARY KEY);
INSERT #t200 (n) SELECT TOP (200) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 FROM sys.all_objects;
CREATE TABLE #n96 (n INT NOT NULL PRIMARY KEY);
INSERT #n96 (n) SELECT n FROM #t200 WHERE n < 96;
GO

DECLARE @now DATETIME2(0) = CAST(SYSUTCDATETIME() AS DATETIME2(0));
DECLARE @today DATE = CAST(@now AS DATE);
DECLARE @yday DATE = DATEADD(DAY, -1, @today);
-- το τελευταίο ΟΛΟΚΛΗΡΩΜΕΝΟ 15λεπτο σήμερα (η αρχή του): μέχρι εκεί γράφονται οι σημερινές Pending
DECLARE @lastSlot DATETIME2(0) = DATEADD(MINUTE, -15, DATEADD(MINUTE, (DATEDIFF(MINUTE, CAST(@today AS DATETIME2(0)), @now) / 15) * 15,
                                                         CAST(@today AS DATETIME2(0))));

IF @yday < '2026-11-21'
BEGIN
    PRINT 'FIX-4: build date before 22/11/2026, no recent days to add.';
    RETURN;
END;

DECLARE @m1 INT = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-0001');
DECLARE @m2 INT = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-0002');
DECLARE @m3 INT = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-0003');
DECLARE @m4 INT = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-0004');
DECLARE @mp INT = (SELECT MeterID FROM METER WHERE SerialNumber = 'SN-DEMO-PRO1');

-- Ρυθμίσεις σειρών: από ποια ημέρα, και η ένδειξη ("κοντέρ") από την οποία συνεχίζει.
-- Για τους μετρητές 1-4 η 20/11 μένει μισή (Pending ως 05:45): προσθέτουμε 4 kWh για τις ώρες 06:00-23:45 της 20/11
-- που δεν στάλθηκαν, ώστε η ένδειξη της 21/11 να είναι λογική (το κοντέρ συνεχίζει να γράφει).
DROP TABLE IF EXISTS #cfg;
CREATE TABLE #cfg (MeterID INT NOT NULL, Code VARCHAR(20) NOT NULL, Kind CHAR(1) NOT NULL, DFrom DATE NOT NULL,
                   StartCtr DECIMAL(15,4) NOT NULL, PRIMARY KEY (MeterID, Code));
INSERT #cfg (MeterID, Code, Kind, DFrom, StartCtr)
SELECT m.MeterID, '1.8.0', 'L', '2026-11-21',
       4.0 + (SELECT MAX(r.ReceivedValue) FROM RAW_READING r
              WHERE r.MeterID = m.MeterID AND r.ObisCode = '1.8.0' AND r.IntervalStart < '2026-11-21')
FROM (VALUES (@m1), (@m2), (@m3), (@m4)) m(MeterID)
UNION ALL
SELECT @mp, c.Code, c.Kind, '2026-11-20',
       (SELECT MAX(r.ReceivedValue) FROM RAW_READING r
        WHERE r.MeterID = @mp AND r.ObisCode = c.Code AND r.IntervalStart < '2026-11-20')
FROM (VALUES ('1.8.0', 'L'), ('2.8.0', 'P')) c(Code, Kind);

IF EXISTS (SELECT 1 FROM #cfg WHERE MeterID IS NULL OR StartCtr IS NULL)
    THROW 59001, N'FIX-4: λείπει μετρητής ή αρχική ένδειξη του demo (τρέξτε πρώτα το 40_ready_to_demo.sql).', 1;

-- Όλα τα 15λεπτα από DFrom μέχρι και το @lastSlot (σήμερα). Ενέργεια ανά 15λεπτο σε milli-kWh (ίδιος τύπος με το 40).
DROP TABLE IF EXISTS #ser;
CREATE TABLE #ser (MeterID INT NOT NULL, Code VARCHAR(20) NOT NULL, Ts DATETIME2(0) NOT NULL, D DATE NOT NULL,
                   E INT NOT NULL, Ctr DECIMAL(15,4) NULL, PRIMARY KEY (MeterID, Code, Ts));
;WITH x AS (
    SELECT c.MeterID, c.Code, c.Kind, DATEADD(DAY, t.n, c.DFrom) AS D, n.n AS S,
           DATEADD(MINUTE, 15 * n.n, CAST(DATEADD(DAY, t.n, c.DFrom) AS DATETIME2(0))) AS Ts,
           DATEDIFF(DAY, '2025-01-01', DATEADD(DAY, t.n, c.DFrom)) AS Dn
    FROM #cfg c
    JOIN #t200 t ON t.n <= DATEDIFF(DAY, c.DFrom, @today)
    CROSS JOIN #n96 n)
INSERT #ser (MeterID, Code, Ts, D, E)
SELECT MeterID, Code, Ts, D,
       CASE WHEN Kind = 'L' THEN 120 + ((S * 37 + Dn * 11 + MeterID * 5) % 180)
                                 + CASE WHEN S BETWEEN 64 AND 80 THEN 250 WHEN S < 20 THEN -40 ELSE 0 END
            WHEN S BETWEEN 22 AND 60 THEN 700 - ABS(S - 41) * 30 + ((S * 13 + Dn * 7) % 60)
            ELSE 0 END
FROM x
WHERE Ts <= @lastSlot;

-- Σημερινό spike: 25 kWh σε ένα 15λεπτο του SN-0002 στις 02:00 (το VEE το πιάνει ως Suspect)
UPDATE #ser SET E = E + 25000 WHERE MeterID = @m2 AND Code = '1.8.0' AND Ts = DATEADD(HOUR, 2, CAST(@today AS DATETIME2(0)));

UPDATE s SET Ctr = CAST(c.StartCtr + x.Cum / 1000.0 AS DECIMAL(15,4))
FROM #ser s
JOIN #cfg c ON c.MeterID = s.MeterID AND c.Code = s.Code
JOIN (SELECT MeterID, Code, Ts, SUM(E) OVER (PARTITION BY MeterID, Code ORDER BY Ts ROWS UNBOUNDED PRECEDING) AS Cum
      FROM #ser) x ON x.MeterID = s.MeterID AND x.Code = s.Code AND x.Ts = s.Ts;

-- Σημερινό κενό: το 02:30 του SN-0001 δεν στάλθηκε (το VEE το εκτιμά γραμμικά)
DELETE #ser WHERE MeterID = @m1 AND Code = '1.8.0' AND Ts = DATEADD(MINUTE, 150, CAST(@today AS DATETIME2(0)));

-- Μια εκτέλεση VEE που "έκλεισε" τις ημέρες ως χθες (το VALIDATED_READING δείχνει σε VEE_RUN)
INSERT VEE_RUN (PeriodFrom, PeriodTo, StartedAt, FinishedAt)
VALUES ('2026-11-20', CAST(@today AS DATETIME2(0)), DATEADD(MINUTE, -5, @now), DATEADD(MINUTE, -4, @now));
DECLARE @run INT = SCOPE_IDENTITY();

-- Ένα πακέτο ανά (μετρητής, ημέρα), όπως στο large set (μικρό JSON)
INSERT TELEMETRY_PACKET (ReceivedNetworkID, TransmissionTimestamp, ReceivedAt, NetworkType, SignalDbm, RawPayload, IngestStatus, ErrorMessage, MeterID)
SELECT m.NetworkID, d.Tx, DATEADD(SECOND, 20, d.Tx), 'NB-IoT', -88,
       CONCAT(N'{"id":"', m.NetworkID, N'","day":"', CONVERT(VARCHAR(10), d.D, 23), N'","intervals":', d.N, N'}'),
       'Accepted', NULL, d.MeterID
FROM (SELECT MeterID, D, COUNT(*) AS N, MAX(Ts) AS Tx FROM #ser GROUP BY MeterID, D) d
JOIN METER m ON m.MeterID = d.MeterID;

INSERT RAW_READING (MeterID, ObisCode, IntervalStart, ReceivedValue, VeeStatus, PacketID)
SELECT s.MeterID, s.Code, s.Ts, s.Ctr, CASE WHEN s.D < @today THEN 'Validated' ELSE 'Pending' END, p.PacketID
FROM #ser s
JOIN (SELECT MeterID, D, MAX(Ts) AS Tx FROM #ser GROUP BY MeterID, D) d ON d.MeterID = s.MeterID AND d.D = s.D
JOIN TELEMETRY_PACKET p ON p.MeterID = s.MeterID AND p.TransmissionTimestamp = d.Tx AND p.RawPayload LIKE N'{"id":"%';

INSERT VALIDATED_READING (MeterID, ObisCode, IntervalStart, Value, Quality, RunID, ValidatedAt)
SELECT s.MeterID, s.Code, s.Ts, CAST(s.E / 1000.0 AS DECIMAL(15,4)), 'Validated', @run,
       CASE WHEN DATEADD(HOUR, 25, CAST(s.D AS DATETIME2(0))) < @now THEN DATEADD(HOUR, 25, CAST(s.D AS DATETIME2(0))) ELSE @now END
FROM #ser s
WHERE s.D < @today;

DROP TABLE #ser; DROP TABLE #cfg;

-- Aggregates (μετρητή + φύλλου) για κάθε ημέρα που προστέθηκε, και κλείσιμο του Νοεμβρίου: με τη διαδικασία του DSO.
DECLARE @dso INT = (SELECT UserID FROM USER_ACCOUNT WHERE Username = 'dso1');
EXEC sp_dso_build_aggregates_pending @UserID = @dso, @From = '2026-11-20', @UpTo = @today;
GO

DROP TABLE IF EXISTS #t200;
DROP TABLE IF EXISTS #n96;
GO
