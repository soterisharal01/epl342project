#!/usr/bin/env python3
"""ONE-TIME helper (MAP-1): leaves whose village centre has too few mapped buildings in the OSM snapshot are moved to the densest
nearby square (still inside their parent box, free area, inland, disjoint from the other leaves). Fetches a +-0.025 deg window per
leaf (polite: one query each), rewrites the centre in places.py and replaces that leaf's entry in osm_buildings.json.
Data (c) OpenStreetMap contributors, ODbL. Not needed to regenerate the data sets.
"""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import places as P       # noqa: E402
import osmgeo as OG      # noqa: E402
import geo as GEOM       # noqa: E402
from fetch_osm import query, TYPES   # noqa: E402  (fetch_osm only runs its main part when executed)

MIN_BUILDINGS = int(os.environ.get('MINB', 80))
WIN = float(os.environ.get('WIN', 0.025))
ONLY = os.environ.get('ONLY')
COASTAL = {'LARNACA-CEN', 'KATO-PAFOS', 'AYIA-NAPA', 'PROTARAS', 'GERMASOGEIA', 'AG-TYCHONAS', 'KITI', 'OROKLINI', 'DROMOLAXIA',
           'TIMI', 'ZAKAKI', 'AG-ATHANASIOS', 'DERYNEIA', 'GEROSKIPOU'}
PARENT = {'NIC': (35.00, 33.28, 35.17, 33.45), 'LIM': (34.62, 32.95, 34.76, 33.15)}
TESTBOX = (34.70, 33.05, 34.72, 33.07)


def mc(k):
    return 300 if k in COASTAL else 120


leaves = []
for mid, parent, city, lv in P.MIDS:
    for gr, la, lat, lon in lv:
        leaves.append([la, city, lat, lon])
for dname, code, town, lv in P.DISTRICTS:
    for gr, la, lat, lon in lv:
        leaves.append([la, code, lat, lon])
fixed = [v[2] for v in P.BASE_LEAVES.values()]


def sq(lat, lon, h=P.H):
    return (lat - h, lon - h, lat + h, lon + h)


def apart(a, b):
    return a[2] + 0.0006 <= b[0] or b[2] + 0.0006 <= a[0] or a[3] + 0.0006 <= b[1] or b[3] + 0.0006 <= a[1]


bad = [l for l in leaves if (l[0] == ONLY if ONLY else len(OG.candidates(l[0], mc(l[0]))) < MIN_BUILDINGS)]
print('deficient:', [(l[0], len(OG.candidates(l[0], mc(l[0])))) for l in bad], flush=True)
for l in bad:
    key, city, lat0, lon0 = l
    w = WIN
    q = '[out:json][timeout:170];way["building"~"^(%s)$"](%s,%s,%s,%s);out center;' % (TYPES, lat0 - w, lon0 - w, lat0 + w, lon0 + w)
    res = query(q)
    blds = [[round(e['center']['lat'], 6), round(e['center']['lon'], 6), e['tags']['building']] for e in res['elements'] if e.get('center')]
    blds = [b for b in blds if OG.coast_dist_m(b[0], b[1]) >= mc(key) and OG.is_land(b[0], b[1])]
    others = [sq(o[2], o[3]) for o in leaves if o[0] != key] + fixed
    best = None
    for i in range(-int(w / 0.002), int(w / 0.002) + 1):
        for j in range(-int(w / 0.002), int(w / 0.002) + 1):
            la, lo = lat0 + i * 0.002, lon0 + j * 0.002
            s = sq(la, lo)
            if city in PARENT:
                p = PARENT[city]
                if not (p[0] <= s[0] and p[1] <= s[1] and s[2] <= p[2] and s[3] <= p[3]):
                    continue
            if not all(apart(s, o) for o in others):
                continue
            if not (s[2] <= TESTBOX[0] or s[0] >= TESTBOX[2] or s[3] <= TESTBOX[1] or s[1] >= TESTBOX[3]):
                continue
            if any(GEOM.occupied(x, y) for x, y in GEOM.box_corners(s)):
                continue
            n = sum(1 for b in blds if s[0] <= b[0] <= s[2] and s[1] <= b[1] <= s[3])
            score = n - 0.0 * OG.dist_m(lat0, lon0, la, lo)
            if best is None or score > best[0]:
                best = (score, la, lo, n)
    print(key, 'old', lat0, lon0, '-> new', round(best[1], 4), round(best[2], 4), 'buildings', best[3],
          'moved %d m' % OG.dist_m(lat0, lon0, best[1], best[2]), flush=True)
    l[2], l[3] = round(best[1], 4), round(best[2], 4)
    s = sq(l[2], l[3])
    OG.BUILDINGS[key] = sorted(b for b in blds if s[0] <= b[0] <= s[2] and s[1] <= b[1] <= s[3])
    txt = open(os.path.join(HERE, 'places.py'), encoding='utf-8').read()
    txt, n = re.subn(r"('%s', )[0-9.]+, [0-9.]+" % re.escape(key), r"\g<1>%s, %s" % (l[2], l[3]), txt)
    assert n == 1, key
    open(os.path.join(HERE, 'places.py'), 'w', encoding='utf-8', newline='').write(txt)
    json.dump(OG.BUILDINGS, open(os.path.join(HERE, 'osm_buildings.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    time.sleep(15)
