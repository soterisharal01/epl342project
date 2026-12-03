#!/usr/bin/env python3
"""Builds the LARGE synthetic data set (DAT-1..4): data/large/<NN>_<TABLE>.dat + sql/import.sql.

Run from the repo root:  python data/gen/large.py        (fixed seed: output is always identical)

Loads AFTER data/small/00_base.sql. Every IDENTITY table uses IDs from 100000 upward, usernames start with
'lc_' (consumers) / 'lt_' (technicians), serials 'LSN-', NetworkIDs 'LEAC-', IBANs 'CY99...', so nothing
collides with the base data or the test_* data. Empty field in a .dat = NULL. Times are UTC.
"""
import csv
import json
import os
import random
import re
import sys
from datetime import datetime, timedelta, date

R = random.Random(342100)
G = random.Random(342101)     # geography only, so the other random data do not depend on the map
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geo as GEOM      # noqa: E402  coarse occupied-area / land polygons
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUTDIR = os.path.join(ROOT, 'data', 'large')
IMPORT = os.path.join(ROOT, 'sql', 'import.sql')
BASE = 100000
PW = '$2y$10$9.385gryv47XiLky6c9V8O8Q4hKNuLvd3U/2gssSr7furIeuVaorS'   # same demo hash as base.py (Mdms2026!)

N_CONSUMERS = 1000
N_EXTRA_PREMISES = 100
N_TECH = 25
N_CONTRACTS = 800
N_READING_METERS = 40         # 1 per leaf (department DB is capped at 27 MB, see data/README.md)
READ_START = datetime(2026, 11, 1)
READ_DAYS = 7
SLOTS = 96


class Num(str):
    """A number already formatted as text (exact decimals, no float drift)."""


def num3(milli):
    return Num(f'{milli // 1000}.{milli % 1000:03d}')


def sqlq(v):
    if v is None:
        return 'NULL'
    if isinstance(v, Num):
        return str(v)
    if isinstance(v, bool):
        return '1' if v else '0'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(round(v, 4))
    if isinstance(v, datetime):
        return "'" + v.strftime('%Y-%m-%d %H:%M:%S') + "'"
    if isinstance(v, date):
        return "'" + v.isoformat() + "'"
    s = str(v).replace("'", "''")
    return ("'" + s + "'") if s.isascii() else ("N'" + s + "'")


def datv(v):
    if v is None:
        return ''
    if isinstance(v, datetime):
        return v.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float):
        return repr(round(v, 4))
    return str(v)


os.makedirs(OUTDIR, exist_ok=True)
for f in os.listdir(OUTDIR):
    if f.endswith('.dat'):
        os.remove(os.path.join(OUTDIR, f))
os.makedirs(os.path.dirname(IMPORT), exist_ok=True)
imp = open(IMPORT, 'w', encoding='utf-8', newline='\n')
TABLES = {}          # table -> (cols, rows) kept for self-checks
COUNTS = []
_since_go = [0]
_fileno = [0]


def go():
    imp.write('GO\n')
    _since_go[0] = 0


def emit(table, cols, rows, identity=False):
    _fileno[0] += 1
    TABLES[table] = (cols, rows)
    COUNTS.append((table, len(rows)))
    with open(os.path.join(OUTDIR, f'{_fileno[0]:02d}_{table}.dat'), 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f, lineterminator='\n')
        wr.writerow(cols)
        for r in rows:
            wr.writerow([datv(v) for v in r])
    imp.write(f'-- {table}: {len(rows)} rows\n')
    if identity:
        imp.write(f'SET IDENTITY_INSERT {table} ON;\n')
    for i in range(0, len(rows), 1000):
        chunk = rows[i:i + 1000]
        imp.write(f'INSERT {table} ({", ".join(cols)}) VALUES\n')
        imp.write(',\n'.join('(' + ','.join(sqlq(v) for v in r) + ')' for r in chunk) + ';\n')
        _since_go[0] += len(chunk)
        if _since_go[0] >= 2000:
            go()
    if identity:
        imp.write(f'SET IDENTITY_INSERT {table} OFF;\n')
    go()


FIRST = ['Μαρία', 'Γιώργος', 'Ελένη', 'Νίκος', 'Άννα', 'Κώστας', 'Σοφία', 'Δημήτρης', 'Ανδρέας', 'Χριστίνα', 'Πέτρος',
         'Ιωάννα', 'Μιχάλης', 'Στέλλα', 'Αντρέας', 'Δέσποινα', 'Παναγιώτης', 'Κατερίνα', 'Σάββας', 'Μαριλένα']
LAST = ['Γεωργίου', 'Ιωάννου', 'Παπαδόπουλος', 'Χαραλάμπους', 'Δημητρίου', 'Νικολάου', 'Κωνσταντίνου', 'Αντωνίου',
        'Χριστοδούλου', 'Σάββα', 'Ανδρέου', 'Παύλου', 'Μιχαήλ', 'Κυριάκου', 'Θεοδώρου', 'Λοΐζου']
STREETS = ['Λεωφ. Μακαρίου', 'Οδός Ερμού', 'Οδός Αρχιεπισκόπου', 'Οδός Ηρώων', 'Λεωφ. Στροβόλου', 'Οδός Κύκνων',
           'Οδός Ελευθερίας', 'Οδός Ομήρου', 'Οδός Ιπποκράτους', 'Οδός Αθηνών', 'Οδός Ρήγα Φεραίου', 'Οδός Σταδίου']

# ---------------------------------------------------------------- real geography (MAP-1)
# Hierarchy: root 1 > districts (2 Nicosia, 3 Limassol from base; 100044-100046 Larnaca, Paphos, Famagusta free area appended)
# > [substation MV: 100000-100003 under 2 and 3] > leaf LV transformer on a real neighbourhood/village (100004-100043).
# Places: data/gen/places.py. Positions of premises, meters and transformers are REAL OpenStreetMap building centroids from
# the offline snapshot data/gen/osm_buildings.json (fetch_osm.py, (c) OpenStreetMap contributors, ODbL); a leaf geofence is the
# bounding box of its buildings. Coast: data/gen/osm_coast.json. geo.py + osmgeo.py assert it all (free area, not in the sea).
import places as PL      # noqa: E402
import osmgeo as OG      # noqa: E402
MIDS, DISTRICTS, SEAT, H = PL.MIDS, PL.DISTRICTS, PL.SEAT, PL.H
GEO, TRF, LEAVES = [], [], []     # LEAVES: (transformer id, bbox, parish key)
N_PREM_TOTAL = N_CONSUMERS + N_EXTRA_PREMISES
COASTAL = {'LARNACA-CEN', 'KATO-PAFOS', 'AYIA-NAPA', 'PROTARAS', 'GERMASOGEIA', 'AG-TYCHONAS', 'KITI', 'OROKLINI', 'DROMOLAXIA',
           'TIMI', 'ZAKAKI', 'AG-ATHANASIOS', 'DERYNEIA', 'GEROSKIPOU'}     # buildings >= 300 m from the coast (no port, no beach)
USED = set()                       # building centroids already taken (every premise/transformer is a distinct building)


def bbox_of(boxes, pad):
    return (round(min(b[0] for b in boxes) - pad, 6), round(min(b[1] for b in boxes) - pad, 6),
            round(max(b[2] for b in boxes) + pad, 6), round(max(b[3] for b in boxes) + pad, 6))


def min_coast(key):
    return 300 if key in COASTAL else 120


def spare_near(keys, lat, lon):
    """Nearest unused building (inland enough) among the given leaf keys."""
    best = None
    for k in keys:
        for b in OG.candidates(k, min_coast(k)):
            if (b[0], b[1]) in USED:
                continue
            d = OG.dist_m(lat, lon, b[0], b[1])
            if best is None or d < best[0]:
                best = (d, b)
    assert best, f'no spare building near {lat},{lon}'
    USED.add((best[1][0], best[1][1]))
    return best[1]


leaf_defs = []                     # (parent kind/key, city, greek, latin, lat, lon, parish)
for name, parent, city, lv in MIDS:
    for gr, la, lat, lon in lv:
        leaf_defs.append((('mid', name), city, gr, la, lat, lon, 1 if city == 'NIC' else 3))
for dname, code, town, lv in DISTRICTS:
    for gr, la, lat, lon in lv:
        leaf_defs.append((('dist', code), code, gr, la, lat, lon, 3))      # only 3 parishes exist in the base data
NL = len(leaf_defs)
assert NL == 40
LEAF_POOL = {}                     # latin name -> {'res': [...], 'comm': [...]} buildings for its premises
LEAF_TR = {}                       # latin name -> transformer building
LEAF_BOX = {}
def box_on_land(b):
    """All corners and >= 90% of a 10x10 grid inside the box are on land per the fine OSM coastline."""
    n = ok = 0
    for i in range(11):
        for j in range(11):
            la, lo = b[0] + (b[2] - b[0]) * i / 10, b[1] + (b[3] - b[1]) * j / 10
            n += 1
            ok += OG.is_land(la, lo)
            if i in (0, 10) and j in (0, 10) and not OG.is_land(la, lo):
                return False
    return ok / n >= 0.9


for L, (par, city, gr, la, lat, lon, parish) in enumerate(leaf_defs):
    need = len([i for i in range(N_PREM_TOTAL) if i % NL == L])
    sq = (lat - H, lon - H, lat + H, lon + H)
    for extra in (0, 150, 300, 500, 800, 1200):      # move the buildings away from the coast until the box is on land
        cand = OG.candidates(la, min_coast(la) + extra)
        if len(cand) < need + 5:
            break
        cand.sort()
        comm = [b for b in cand if b[2] in OG.COMMERCIAL]
        res = [b for b in cand if b[2] not in OG.COMMERCIAL]
        G.shuffle(comm)
        G.shuffle(res)
        kc = min(len(comm), -(-need // 5))
        sel_comm = comm[:kc]
        sel_res = res[:need - kc]
        if len(sel_res) < need - kc:
            sel_comm += comm[kc:kc + (need - kc - len(sel_res))]
        assert len(sel_comm) + len(sel_res) == need
        allb = sel_res + sel_comm
        cla, clo = sum(b[0] for b in allb) / need, sum(b[1] for b in allb) / need
        tb = None
        for b in sorted(cand, key=lambda b: OG.dist_m(cla, clo, b[0], b[1])):
            if (b[0], b[1]) not in {(x[0], x[1]) for x in allb}:
                tb = b
                break
        pts = allb + [tb]
        box = (round(max(min(b[0] for b in pts) - 0.0004, sq[0]), 6), round(max(min(b[1] for b in pts) - 0.0004, sq[1]), 6),
               round(min(max(b[0] for b in pts) + 0.0004, sq[2]), 6), round(min(max(b[1] for b in pts) + 0.0004, sq[3]), 6))
        if box_on_land(box):
            break
    else:
        box = None
    if box is None or not box_on_land(box):
        # compact fallback: the need+1 buildings closest to a seed building; try seeds until the box is on land
        cand = OG.candidates(la, min_coast(la))
        cand.sort()
        seeds = cand[::max(1, len(cand) // 80)]
        for seed in seeds:
            near = sorted(cand, key=lambda b: OG.dist_m(seed[0], seed[1], b[0], b[1]))[:need + 1]
            allb, tb = near[1:], near[0]
            pts = near
            box = (round(max(min(b[0] for b in pts) - 0.0004, sq[0]), 6), round(max(min(b[1] for b in pts) - 0.0004, sq[1]), 6),
                   round(min(max(b[0] for b in pts) + 0.0004, sq[2]), 6), round(min(max(b[1] for b in pts) + 0.0004, sq[3]), 6))
            if box_on_land(box):
                break
        comm = [b for b in allb if b[2] in OG.COMMERCIAL]
        res = [b for b in allb if b[2] not in OG.COMMERCIAL]
        sel_comm, sel_res = comm, res
    assert len(cand) >= need + 5 and box_on_land(box), f'{la}: only {len(cand)} usable buildings for {need} premises, or box not on land'
    LEAF_POOL[la] = {'res': sel_res, 'comm': sel_comm}
    for b in allb + [tb]:
        USED.add((b[0], b[1]))
    LEAF_TR[la] = tb
    LEAF_BOX[la] = box

gid = BASE
mid_ids = {}
for name, parent, city, lv in MIDS:      # substations first: ids 100000-100003
    mid_ids[name] = gid
    bb = bbox_of([LEAF_BOX[x[1]] for x in lv], 0.001)
    tb = spare_near([x[1] for x in lv], (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
    GEO.append((gid, f'Υποσταθμός {city}-{name} MV', *bb))
    TRF.append((gid, f'T-{city}-{name}', tb[0], tb[1], gid, parent))
    gid += 1
leaf_gid = gid
dist_gid = gid + NL
dist_ids = {d[1]: dist_gid + k for k, d in enumerate(DISTRICTS)}      # 100044.. appended
for par, city, gr, la, lat, lon, parish in leaf_defs:
    b = LEAF_BOX[la]
    tb = LEAF_TR[la]
    assert b[0] <= tb[0] <= b[2] and b[1] <= tb[1] <= b[3], f'{la}: transformer outside its box'
    pid = mid_ids[par[1]] if par[0] == 'mid' else dist_ids[par[1]]
    GEO.append((gid, f'{gr} LV', *b))
    TRF.append((gid, f'T-{city}-{la}', tb[0], tb[1], gid, pid))
    LEAVES.append((gid, b, parish, la))
    gid += 1
assert gid == dist_gid
for dname, code, town, lv in DISTRICTS:   # districts: tight box around their leaves, transformer on a spare building at the seat
    bb = bbox_of([LEAF_BOX[x[1]] for x in lv], 0.002)
    tb = spare_near([x[1] for x in lv], *SEAT[code])
    GEO.append((gid, dname, *bb))
    TRF.append((gid, f'T-{code} {town}', tb[0], tb[1], gid, 1))
    assert dist_ids[code] == gid
    gid += 1

# ---------------------------------------------------------------- users
users = []
UC = ['UserID', 'Username', 'PasswordHash', 'Role', 'Email', 'Phone', 'FirstName', 'LastName', 'AccountStatus',
      'CreatedBy', 'RawRetentionMonths', 'BirthDate', 'Photo', 'ApprovalStatus', 'ApprovalDecidedAt', 'ApprovedBy',
      'SupplierID', 'AggregatorID']
for i in range(N_CONSUMERS):
    users.append((BASE + i, f'lc_{i + 1:05d}', PW, 'Consumer', f'lc{i + 1:05d}@example.cy', f'99{R.randint(100000, 999999)}',
                  R.choice(FIRST), R.choice(LAST), 'Active', None, 36, None, None, None, None, None, None, None))
TECH0 = BASE + N_CONSUMERS
for i in range(N_TECH):
    d = datetime(2026, 10, 1 + i % 20, 10, 0, 0)
    users.append((TECH0 + i, f'lt_{i + 1:03d}', PW, 'Technician', f'lt{i + 1:03d}@example.cy', f'96{R.randint(100000, 999999)}',
                  R.choice(FIRST), R.choice(LAST), 'Active', None, None,
                  date(R.randint(1975, 2000), R.randint(1, 12), R.randint(1, 28)), f'photos/lt_{i + 1:03d}.jpg',
                  'Approved', d, 2, None, None))
emit('USER_ACCOUNT', UC, users, True)
emit('CONSUMER_NOTIFICATION_CHANNEL', ['UserID', 'NotificationChannel'],
     [(BASE + i, 'Email') for i in range(N_CONSUMERS)] + [(BASE + i, 'SMS') for i in range(N_CONSUMERS) if i % 10 < 3])
emit('IN_CATEGORY', ['UserID', 'CategoryID'],
     [(TECH0 + i, 1) for i in range(N_TECH)] + [(TECH0 + i, 2) for i in range(N_TECH) if i % 2 == 0])

emit('GEOFENCE', ['GeofenceID', 'Name', 'MinLat', 'MinLon', 'MaxLat', 'MaxLon'], GEO, True)
emit('TRANSFORMER', ['TransformerID', 'Name', 'Latitude', 'Longitude', 'GeofenceID', 'ParentTransformerID'], TRF, True)

# ---------------------------------------------------------------- premises (leaf of premise i = i % NL)
NP = N_CONSUMERS + N_EXTRA_PREMISES
prem, pleaf = [], []
reading_idx = [i for i in range(N_READING_METERS)]          # meters 0..199 (5 per leaf) get readings
prosumer = {i for i in reading_idx if i % 7 == 0}           # 6 prosumers
for i in range(NP):
    leaf = LEAVES[i % NL]
    R.random(); R.random()     # keeps the main random stream (invoices, readings...) identical to the old placement
    if i in prosumer:
        scheme = 2 if i % 10 == 0 else 3
    else:
        scheme = 2 if R.random() < 0.04 else 1
    usage = R.choices(['Residential', 'Commercial', 'Industrial', 'Agricultural'], [80, 14, 3, 3])[0]
    pool = LEAF_POOL[leaf[3]]
    first, second = (pool['comm'], pool['res']) if usage in ('Commercial', 'Industrial') else (pool['res'], pool['comm'])
    bld = (first or second).pop()                  # a distinct real building: commercial/retail for Commercial and Industrial
    lat, lon = bld[0], bld[1]
    prem.append((BASE + i, f'{R.choice(STREETS)} {R.randint(1, 200)}', f'{R.randint(1000, 3999):04d}',
                 lat, lon, usage, leaf[2], scheme))
    pleaf.append(leaf)
# parish: NIC leaves -> parish 1 or 2, LIM -> parish 3
prem = [p[:6] + ((R.choice([1, 2]) if p[6] == 1 else 3), p[7]) for p in prem]
emit('PREMISE', ['PremiseID', 'Address', 'PostalCode', 'Latitude', 'Longitude', 'UsageType', 'ParishID', 'SchemeID'], prem, True)

holder = {}                                   # premise index -> consumer index
hold = []
for i in range(N_CONSUMERS):
    holder[i] = i
for j in range(N_EXTRA_PREMISES):
    holder[N_CONSUMERS + j] = (j * 7 + 3) % N_CONSUMERS
hstart = {}
for i in range(NP):
    hstart[i] = date(2026, 1, 1) + timedelta(days=R.randint(0, 120))
    hold.append((BASE + holder[i], BASE + i, hstart[i], None))
emit('HOLDING', ['UserID', 'PremiseID', 'StartDate', 'EndDate'], hold)

banks = []
for i in range(N_CONTRACTS):
    u = users[i]
    banks.append((BASE + i, f'CY99{900000000000000000 + i:024d}', f'{u[6]} {u[7]}', BASE + i))
emit('BANK_ACCOUNT', ['BankAccountID', 'IBAN', 'HolderName', 'UserID'], banks, True)
emit('ACCOUNT_FOR', ['BankAccountID', 'PremiseID'], [(BASE + i, BASE + i) for i in range(N_CONTRACTS)])
contracts = [(BASE + i, hstart[i], None, BASE + i, BASE + i, 1 if i % 3 else 2, 2 if prem[i][5] != 'Residential' else 1)
             for i in range(N_CONTRACTS)]
emit('SUPPLY_CONTRACT', ['ContractID', 'StartDate', 'EndDate', 'UserID', 'PremiseID', 'SupplierID', 'TariffTypeID'], contracts, True)

invoices, payments = [], []
iid = pid_ = BASE
months = [(2026, m) for m in range(8, 11)]        # Aug..Oct 2026 (3 months)
for ci in range(N_CONTRACTS):
    for k, (y, m) in enumerate(months):
        pf = date(y, m, 1)
        pt = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
        issue = pt + timedelta(days=5)
        amount = round(R.uniform(25, 190) * (2.5 if prem[ci][5] != 'Residential' else 1), 2)
        if k < 1 or (k == 1 and R.random() > 0.2):
            status = 'Paid'
        elif k == 1:
            status = 'Partially paid'
        else:
            status = 'Issued'
        invoices.append((iid, issue, pf, pt, amount, status, BASE + ci, BASE + ci))
        if status in ('Paid', 'Partially paid'):
            paid = amount if status == 'Paid' else round(amount / 2, 2)
            payments.append((pid_, paid, datetime.combine(issue + timedelta(days=R.randint(1, 18)), datetime.min.time()) + timedelta(hours=R.randint(7, 20), minutes=R.randint(0, 59)),
                             f'LPAY-{pid_}', iid, BASE + ci))
            pid_ += 1
        iid += 1
emit('INVOICE', ['InvoiceID', 'IssueDate', 'PeriodFrom', 'PeriodTo', 'Amount', 'Status', 'UserID', 'ContractID'], invoices, True)
emit('PAYMENT', ['PaymentID', 'Amount', 'PaidAt', 'Reference', 'InvoiceID', 'BankAccountID'], payments, True)

emit('PORTFOLIO', ['PortfolioID', 'Name', 'AggregatorID'], [(BASE + k, f'Χαρτοφυλάκιο LRG-{k + 1}', 1) for k in range(5)], True)
inc = []
for n, i in enumerate(sorted(prosumer) + list(range(1, N_CONSUMERS, 7))):
    if any(x[1] == BASE + i for x in inc):
        continue
    inc.append((BASE + (n % 5), BASE + i, date(2026, 5, 1), None))
emit('INCLUDES', ['PortfolioID', 'PremiseID', 'StartDate', 'EndDate'], inc)

# ---------------------------------------------------------------- meters (one per premise 0..1999), installations
meters, phases, tasks, insts = [], [], [], []
three = lambda i: i % 4 == 3
for i in range(N_CONSUMERS):
    leaf = LEAVES[i % NL]
    model = 2 if three(i) else 1
    meters.append((BASE + i, f'LSN-{i + 1:06d}', f'LEAC-{i + 1:06d}', R.choice(['1.4.2', '2.0.1']), 80 if model == 2 else 60,
                   prem[i][3], prem[i][4], 'Active', model, R.choice([1, 2, 3]), leaf[0]))
    phases += [(BASE + i, p) for p in (['L1', 'L2', 'L3'] if model == 2 else [R.choice(['L1', 'L2', 'L3'])])]
    day = datetime(2026, 9, 1) + timedelta(days=i % 50, hours=9 + (i // 50) % 8)
    tasks.append((BASE + i, 'Installation', day, day + timedelta(hours=2), 'Done', f'Εγκαταστάθηκε ο μετρητής LSN-{i + 1:06d}',
                  day - timedelta(days=2), day + timedelta(hours=1), TECH0 + i % N_TECH, BASE + i, None, None))
    insts.append((BASE + i, day + timedelta(hours=1), None, 'Confirmed', day + timedelta(days=1), 'Έλεγχος OK',
                  BASE + i, BASE + i, 2, BASE + i))
emit('METER', ['MeterID', 'SerialNumber', 'NetworkID', 'Firmware', 'MaxLoadAmps', 'Latitude', 'Longitude', 'Status', 'ModelID', 'CommTypeID', 'TransformerID'], meters, True)
emit('METER_CONNECTED_PHASE', ['MeterID', 'ConnectedPhase'], phases)
sreq = []
for k in range(80):
    i = R.randrange(N_CONSUMERS)
    st = R.choice(['Submitted', 'Assigned', 'Resolved', 'Cancelled'])
    sreq.append((BASE + k, R.choice(['Meter check', 'Fault report']), R.choice(['Ο μετρητής δείχνει λάθος κατανάλωση.', 'Διακοπές επικοινωνίας του μετρητή.', 'Ζητώ έλεγχο του μετρητή.']),
                 st, datetime(2026, 11, 1, 6) + timedelta(minutes=R.randint(0, 20 * 24 * 60)), BASE + i, BASE + i, BASE + i if k % 2 else None))
emit('SERVICE_REQUEST', ['RequestID', 'RequestType', 'Description', 'Status', 'SubmittedAt', 'UserID', 'PremiseID', 'MeterID'], sreq, True)
emit('FIELD_TASK', ['TaskID', 'TaskType', 'ScheduledFrom', 'ScheduledTo', 'Status', 'Result', 'CreatedAt', 'CompletedAt', 'TechnicianID', 'PremiseID', 'MeterID', 'RequestID'], tasks, True)
emit('METER_INSTALLATION', ['InstallationID', 'InstalledAt', 'RemovedAt', 'ConfirmationStatus', 'ConfirmedAt', 'ConfirmComment', 'MeterID', 'PremiseID', 'ConfirmedBy', 'TaskID'], insts, True)
docs, did = [], BASE
for t in range(N_TECH):
    for dt in ('ID card', 'Installer licence', 'Training certificate'):
        docs.append((did, dt, f'LDOC-{did}', date(2024, 1, 10), date(2030, 1, 10), f'docs/lt_{t + 1:03d}_{did}.pdf', 'Accepted', 'OK',
                     datetime(2026, 10, 5, 12), TECH0 + t, None, 2))
        did += 1
emit('DOCUMENT', ['DocumentID', 'DocType', 'DocNumber', 'IssueDate', 'ExpiryDate', 'FilePath', 'ReviewStatus', 'ReviewComment', 'ReviewedAt', 'TechnicianID', 'MeterID', 'ReviewedBy'], docs, True)

# ---------------------------------------------------------------- readings
RUN = BASE
emit('VEE_RUN', ['RunID', 'PeriodFrom', 'PeriodTo', 'StartedAt', 'FinishedAt'],
     [(RUN, READ_START, READ_START + timedelta(days=READ_DAYS), datetime(2026, 11, 11, 1, 0), datetime(2026, 11, 11, 1, 30))], True)

packets, raw, val = [], [], []
magg = {}
PKT_SLOTS = 96                     # one telemetry packet = 1 day of one meter (tiny JSON)
seq = BASE
VALIDATED_AT = datetime(2026, 11, 11, 1, 30)
for i in reading_idx:
    mid = BASE + i
    net = meters[i][2]
    codes = ['1.8.0'] + (['2.8.0'] if i in prosumer else [])
    counter = {'1.8.0': R.randint(2000, 20000) * 1000, '2.8.0': R.randint(500, 9000) * 1000}
    comm = 'NB-IoT'
    base_load = R.choice([150, 250, 350, 600]) if prem[i][5] == 'Residential' else R.choice([700, 1100])   # Wh per slot (x1000 below)
    for s0 in range(0, READ_DAYS * SLOTS, PKT_SLOTS):
        t_first = READ_START + timedelta(minutes=15 * s0)
        entries = {c: [] for c in codes}
        pk_rows = []
        for s in range(s0, s0 + PKT_SLOTS):
            ts = READ_START + timedelta(minutes=15 * s)
            h = ts.hour + ts.minute / 60
            for c in codes:
                if c == '1.8.0':
                    mult = 1.8 if 15 <= h < 20 else (0.6 if h < 5 else 1.0)
                    e = int(base_load * mult * R.uniform(0.8, 1.2))      # milli-kWh
                else:
                    e = int(max(0.0, 900 * (1 - abs(h - 10) / 5)) * R.uniform(0.85, 1.0)) if 5 <= h <= 15 else 0
                counter[c] += e
                entries[c].append(counter[c])
                pk_rows.append((c, ts, counter[c], e))
                k = (mid, c, ts.date())
                a = magg.setdefault(k, [0, 0])
                a[0] += e
                a[1] += 1
        t_last = READ_START + timedelta(minutes=15 * (s0 + PKT_SLOTS - 1))
        payload = json.dumps({'id': net, 'day': t_first.strftime('%Y-%m-%d'), 'obis': codes, 'intervals': PKT_SLOTS}, separators=(',', ':'))
        packets.append((seq, net, t_last + timedelta(minutes=15), t_last + timedelta(minutes=15, seconds=20), comm, -R.randint(70, 100),
                        payload, 'Accepted', None, mid))
        for c, ts, cv, e in pk_rows:
            raw.append((mid, c, ts, num3(cv), 'Validated', seq))
            val.append((mid, c, ts, num3(e), 'Validated', RUN))
        seq += 1
emit('TELEMETRY_PACKET', ['PacketID', 'ReceivedNetworkID', 'TransmissionTimestamp', 'ReceivedAt', 'NetworkType', 'SignalDbm', 'RawPayload', 'IngestStatus', 'ErrorMessage', 'MeterID'], packets, True)
emit('RAW_READING', ['MeterID', 'ObisCode', 'IntervalStart', 'ReceivedValue', 'VeeStatus', 'PacketID'], raw)
emit('VALIDATED_READING', ['MeterID', 'ObisCode', 'IntervalStart', 'Value', 'Quality', 'RunID'], val)   # ValidatedAt = column default (load time): saves ~10 MB
maggr = [(m, c, 'Day', d, num3(s), n, 0) for (m, c, d), (s, n) in sorted(magg.items())]
emit('METER_AGGREGATE', ['MeterID', 'ObisCode', 'PeriodType', 'PeriodStart', 'SumValue', 'ReadingCount', 'EstimatedCount'], maggr)
tagg = {}
leaf_of = {BASE + i: meters[i][10] for i in range(N_CONSUMERS)}
for (m, c, d), (s, n) in magg.items():
    a = tagg.setdefault((leaf_of[m], c, d), [0, set()])
    a[0] += s
    a[1].add(m)
emit('TRANSFORMER_AGGREGATE', ['TransformerID', 'ObisCode', 'PeriodType', 'PeriodStart', 'SumValue', 'MeterCount', 'ComputedAt'],
     [(t, c, 'Day', d, num3(s), len(ms), datetime(2026, 11, 11, 1, 35)) for (t, c, d), (s, ms) in sorted(tagg.items())], False)

# ---------------------------------------------------------------- self-checks
def pk(table, idx):
    cols, rows = TABLES[table]
    ix = [cols.index(c) for c in idx]
    keys = [tuple(r[j] for j in ix) for r in rows]
    assert len(keys) == len(set(keys)), f'duplicate key in {table} {idx}'
    return set(keys)


def col(table, c):
    cols, rows = TABLES[table]
    j = cols.index(c)
    return [r[j] for r in rows]


def fk(table, c, target, tc, nullable=False):
    ok = {k[0] for k in pk(target, [tc])} if target in TABLES else None
    assert ok is not None
    bad = [v for v in col(table, c) if v is not None and v not in ok]
    assert not bad, f'FK {table}.{c} -> {target}: {bad[:3]}'


BASE_IDS = {'USER': {1, 2, 3, 4, 5, 6, 7, 8, 9, 10}}
for t, i in [('USER_ACCOUNT', ['UserID']), ('USER_ACCOUNT', ['Username']), ('GEOFENCE', ['GeofenceID']), ('TRANSFORMER', ['TransformerID']),
             ('TRANSFORMER', ['GeofenceID']), ('PREMISE', ['PremiseID']), ('HOLDING', ['UserID', 'PremiseID', 'StartDate']),
             ('BANK_ACCOUNT', ['IBAN']), ('SUPPLY_CONTRACT', ['ContractID']), ('INVOICE', ['InvoiceID']), ('PAYMENT', ['PaymentID']),
             ('METER', ['MeterID']), ('METER', ['SerialNumber']), ('METER', ['NetworkID']), ('FIELD_TASK', ['TaskID']),
             ('METER_INSTALLATION', ['TaskID']), ('TELEMETRY_PACKET', ['PacketID']), ('RAW_READING', ['MeterID', 'ObisCode', 'IntervalStart']),
             ('VALIDATED_READING', ['MeterID', 'ObisCode', 'IntervalStart']), ('METER_AGGREGATE', ['MeterID', 'ObisCode', 'PeriodType', 'PeriodStart']),
             ('TRANSFORMER_AGGREGATE', ['TransformerID', 'ObisCode', 'PeriodType', 'PeriodStart']), ('INCLUDES', ['PortfolioID', 'PremiseID']),
             ('SERVICE_REQUEST', ['RequestID']), ('DOCUMENT', ['DocumentID']), ('METER_CONNECTED_PHASE', ['MeterID', 'ConnectedPhase'])]:
    pk(t, i)
# one open holding per (user, premise); one open contract per premise; one open install per meter
assert len(set(col('SUPPLY_CONTRACT', 'PremiseID'))) == N_CONTRACTS
assert len(set(col('METER_INSTALLATION', 'MeterID'))) == N_CONSUMERS
# FKs inside the set
fk('HOLDING', 'UserID', 'USER_ACCOUNT', 'UserID'); fk('HOLDING', 'PremiseID', 'PREMISE', 'PremiseID')
fk('BANK_ACCOUNT', 'UserID', 'USER_ACCOUNT', 'UserID'); fk('ACCOUNT_FOR', 'BankAccountID', 'BANK_ACCOUNT', 'BankAccountID'); fk('ACCOUNT_FOR', 'PremiseID', 'PREMISE', 'PremiseID')
fk('SUPPLY_CONTRACT', 'UserID', 'USER_ACCOUNT', 'UserID'); fk('SUPPLY_CONTRACT', 'PremiseID', 'PREMISE', 'PremiseID')
fk('INVOICE', 'ContractID', 'SUPPLY_CONTRACT', 'ContractID'); fk('PAYMENT', 'InvoiceID', 'INVOICE', 'InvoiceID'); fk('PAYMENT', 'BankAccountID', 'BANK_ACCOUNT', 'BankAccountID')
fk('INCLUDES', 'PortfolioID', 'PORTFOLIO', 'PortfolioID'); fk('INCLUDES', 'PremiseID', 'PREMISE', 'PremiseID')
fk('METER', 'TransformerID', 'TRANSFORMER', 'TransformerID')
fk('METER_CONNECTED_PHASE', 'MeterID', 'METER', 'MeterID'); fk('FIELD_TASK', 'TechnicianID', 'USER_ACCOUNT', 'UserID'); fk('FIELD_TASK', 'PremiseID', 'PREMISE', 'PremiseID')
fk('METER_INSTALLATION', 'TaskID', 'FIELD_TASK', 'TaskID'); fk('METER_INSTALLATION', 'MeterID', 'METER', 'MeterID'); fk('METER_INSTALLATION', 'PremiseID', 'PREMISE', 'PremiseID')
fk('TELEMETRY_PACKET', 'MeterID', 'METER', 'MeterID'); fk('RAW_READING', 'PacketID', 'TELEMETRY_PACKET', 'PacketID'); fk('RAW_READING', 'MeterID', 'METER', 'MeterID')
fk('VALIDATED_READING', 'RunID', 'VEE_RUN', 'RunID'); fk('METER_AGGREGATE', 'MeterID', 'METER', 'MeterID')
fk('SERVICE_REQUEST', 'UserID', 'USER_ACCOUNT', 'UserID'); fk('SERVICE_REQUEST', 'PremiseID', 'PREMISE', 'PremiseID'); fk('SERVICE_REQUEST', 'MeterID', 'METER', 'MeterID')
fk('DOCUMENT', 'TechnicianID', 'USER_ACCOUNT', 'UserID'); fk('TRANSFORMER_AGGREGATE', 'TransformerID', 'TRANSFORMER', 'TransformerID')
# geography: child geofence inside parent, transformer inside own geofence, new transformers only under base 1, 2 and 3
geo = {g[0]: g[2:] for g in GEO}
base_geo = {1: (34.50, 32.20, 35.75, 34.60), 2: (35.00, 33.28, 35.17, 33.45), 3: (34.62, 32.95, 34.76, 33.15)}   # = base.py
tr = {t[0]: t for t in TRF}
for t in TRF:
    g = geo[t[4]]
    assert g[0] < g[2] and g[1] < g[3]
    assert g[0] <= t[2] <= g[2] and g[1] <= t[3] <= g[3], 'transformer point outside own geofence'
    pb = geo[tr[t[5]][4]] if t[5] in tr else base_geo[t[5]]
    assert pb[0] <= g[0] and pb[1] <= g[1] and g[2] <= pb[2] and g[3] <= pb[3], f'geofence {t[0]} not inside parent'
assert {t[5] for t in TRF} - set(tr) <= {1, 2, 3}
parents = {t[5] for t in TRF}
leaf_ids = {l[0] for l in LEAVES}
assert not (leaf_ids & parents), 'a leaf has children'
assert all(m[10] in leaf_ids for m in meters), 'meter on non-leaf'
# leaf geofences are pairwise disjoint (and disjoint from base leaf geofences 4,5,6)
boxes = [geo[l[0]] for l in LEAVES] + [v[2] for v in PL.BASE_LEAVES.values()]
for a in range(len(boxes)):
    for b in range(a + 1, len(boxes)):
        A, B = boxes[a], boxes[b]
        assert A[2] <= B[0] or B[2] <= A[0] or A[3] <= B[1] or B[3] <= A[1], 'leaf geofences overlap'
for i in range(NP):
    g = geo[pleaf[i][0]]
    assert g[0] <= float(prem[i][3]) <= g[2] and g[1] <= float(prem[i][4]) <= g[3], 'premise outside leaf geofence'
for i, m in enumerate(meters):
    g = geo[m[10]]
    assert g[0] <= m[5] <= g[2] and g[1] <= m[6] <= g[3] and (m[5], m[6]) == (prem[i][3], prem[i][4])
    assert len([p for p in phases if p[0] == m[0]]) == (3 if m[8] == 2 else 1)
assert all(re.fullmatch(r'CY\d{26}', b[1]) and 15 <= len(b[1]) <= 34 for b in banks)
assert all(u[6] and u[7] for u in users)
# readings: counters non-decreasing and strictly increasing for 1.8.0; validated deltas match; 15-minute grid
last = {}
for (m, c, ts, v, st, p) in raw:
    assert ts.minute % 15 == 0 and ts.second == 0
    x = int(str(v).replace('.', ''))
    k = (m, c)
    if k in last:
        assert x > last[k] if c == '1.8.0' else x >= last[k], 'counter not increasing'
    last[k] = x
assert len(raw) == len(val)
prev = {}
for r, v in zip(raw, val):
    assert (r[0], r[1], r[2]) == (v[0], v[1], v[2])
    x = int(str(r[3]).replace('.', ''))
    if (r[0], r[1]) in prev:
        assert x - prev[(r[0], r[1])] == int(str(v[3]).replace('.', '')), 'validated != delta'
    prev[(r[0], r[1])] = x
tech_ok = [u for u in users if u[3] == 'Technician']
assert all(u[13] == 'Approved' and u[15] == 2 and u[14] and u[11] and u[12] for u in tech_ok)

# MAP-1: nothing in the occupied area or in the sea (geo.py). Leaf/substation/district boxes, every transformer, premise, meter.
for k, (key, nm, b) in PL.BASE_LEAVES.items():
    GEOM.check_box(f'base leaf {k}', b, land=False)
GEOM.check_box_centre('base district 2', base_geo[2])


def fine_box(what, b):
    """Leaf box: all corners and >= 90% of a 10x10 grid on land per the fine OSM coastline."""
    n = ok = 0
    for i in range(11):
        for j in range(11):
            la, lo = b[0] + (b[2] - b[0]) * i / 10, b[1] + (b[3] - b[1]) * j / 10
            n += 1
            ok += OG.is_land(la, lo)
            if i in (0, 10) and j in (0, 10):
                assert OG.is_land(la, lo), f'{what}: corner ({la}, {lo}) is in the sea'
    assert ok / n >= 0.9, f'{what}: box is mostly sea ({ok}/{n} land)'


def fine_point(what, lat, lon, building=True):
    assert not GEOM.occupied(lat, lon), f'{what} ({lat}, {lon}) is in the occupied area'
    assert OG.is_land(lat, lon), f'{what} ({lat}, {lon}) is in the sea'
    assert OG.coast_dist_m(lat, lon) >= 100, f'{what} ({lat}, {lon}) is less than 100 m from the coast (beach/port)'
    if building:
        assert OG.nearest_building_m(lat, lon) <= 30, f'{what} ({lat}, {lon}) is not on an OSM building centroid'


for g in GEO:
    if g[0] in leaf_ids:
        GEOM.check_box(f'geofence {g[0]} {g[1]}', g[2:], land=False)
        fine_box(f'geofence {g[0]} {g[1]}', g[2:])
    else:
        GEOM.check_box_centre(f'geofence {g[0]} {g[1]}', g[2:])   # district/substation boxes are bounding rectangles: centre only
for k, (key, nm, b) in PL.BASE_LEAVES.items():
    fine_box(f'base leaf {k}', b)
# the TSO tests add a leaf in 34.70-34.72 N, 33.05-33.07 E under Limassol and locate points in it: keep large leaves out of it
for g in GEO:
    if g[0] in leaf_ids:
        assert g[4] <= 34.70 or g[2] >= 34.72 or g[5] <= 33.05 or g[3] >= 33.07, f'{g[1]} overlaps the area used by test_tso.sql'
for t in TRF:
    fine_point(f'transformer {t[0]} {t[1]}', t[2], t[3])
for p_ in prem:
    fine_point(f'premise {p_[0]}', float(p_[3]), float(p_[4]))
for m_ in meters:
    fine_point(f'meter {m_[0]}', m_[5], m_[6])
assert len({(p_[3], p_[4]) for p_ in prem}) == len(prem), 'two premises on the same building'
assert all(len(p_) == 8 for p_ in prem)
print('self-checks OK')

# stored-size estimate: department DB cap is 27 MB and system objects use 16.5 MB, so the large set must stay <= 7 MB
# measured on the department DB (clustered index bytes/row); x1.2 for other indexes. Others: estimates.
ROWB = {'USER_ACCOUNT': 224, 'CONSUMER_NOTIFICATION_CHANNEL': 40, 'IN_CATEGORY': 12, 'GEOFENCE': 80, 'TRANSFORMER': 80, 'PREMISE': 96,
        'HOLDING': 30, 'BANK_ACCOUNT': 98, 'ACCOUNT_FOR': 12, 'SUPPLY_CONTRACT': 40, 'INVOICE': 52, 'PAYMENT': 70, 'PORTFOLIO': 60,
        'INCLUDES': 30, 'METER': 93, 'METER_CONNECTED_PHASE': 20, 'SERVICE_REQUEST': 200, 'FIELD_TASK': 163, 'METER_INSTALLATION': 93,
        'DOCUMENT': 150, 'VEE_RUN': 40, 'TELEMETRY_PACKET': 454, 'RAW_READING': 65, 'VALIDATED_READING': 75, 'METER_AGGREGATE': 50,
        'TRANSFORMER_AGGREGATE': 50}
EST_MB = sum(n * ROWB[t] * 1.2 for t, n in COUNTS) / 1e6
print(f'estimated stored size (measured bytes/row x 1.2): {EST_MB:.1f} MB')
assert EST_MB <= 7, EST_MB

# ---------------------------------------------------------------- header + footer of import.sql
imp.close()
body = open(IMPORT, encoding='utf-8').read()
head = [
    '-- MDMS-Cy: LARGE synthetic data set (DAT-1..4). Generated by data/gen/large.py: DO NOT edit by hand.',
    '-- Run order: drop.sql -> create.sql -> procs_*.sql -> indexes.sql -> data/small/00_base.sql -> THIS FILE.',
    '-- Runs on a database that has only the base data. IDs of every IDENTITY table start at 100000.',
    '-- The same rows are in data/large/NN_TABLE.dat (CSV, UTF-8, header row, empty field = NULL, times UTC).',
    '-- Sized for the 27 MB department database cap (16.5 MB used by system objects). No long transaction: every GO batch (~2000 rows) commits on its own (XACT_ABORT ON); on an error rebuild and rerun.',
    'SET NOCOUNT ON;', 'SET XACT_ABORT ON;', 'GO', '']
foot = ['', "PRINT N'import.sql: OK';"]
foot += [f"PRINT N'  {t}: {n}';" for t, n in COUNTS]
with open(IMPORT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(head) + body + '\n'.join(foot) + '\n')
tot = 0
for t, n in COUNTS:
    tot += n
print(f'{"table":24s} rows')
for t, n in COUNTS:
    print(f'{t:24s} {n}')
print('total rows', tot)
