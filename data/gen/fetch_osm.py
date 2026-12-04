#!/usr/bin/env python3
"""ONE-TIME fetch of OpenStreetMap data used by large.py/base.py (MAP-1). Not needed to regenerate the data.

Writes data/gen/osm_buildings.json (building centroids per leaf) and data/gen/osm_coast.json (coastline vertices).
Data (c) OpenStreetMap contributors, ODbL (https://www.openstreetmap.org/copyright). One query per district, polite
User-Agent, no personal data. Run:  python data/gen/fetch_osm.py
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import places as P  # noqa: E402

URLS = ['https://z.overpass-api.de/api/interpreter', 'https://overpass.openstreetmap.fr/api/interpreter',
        'https://overpass-api.de/api/interpreter']
TYPES = 'house|residential|detached|apartments|yes|commercial|retail'


def query(q):
    for attempt in range(8):
        for u in URLS:
            try:
                req = urllib.request.Request(u, data=urllib.parse.urlencode({'data': q}).encode(),
                                             headers={'User-Agent': 'epl342-mdms-datagen'})
                with urllib.request.urlopen(req, timeout=180) as r:
                    return json.loads(r.read().decode('utf-8'))
            except Exception as e:      # busy server, timeout, bad JSON: back off and try the next mirror
                print('retry', u, str(e)[:60])
                time.sleep(5 + 10 * attempt)
    raise SystemExit('Overpass not reachable')


def main():
    groups = {}      # group -> list of (key, lat, lon)
    for mid, parent, city, lv in P.MIDS:
        groups.setdefault(city, []).extend((x[1], x[2], x[3]) for x in lv)
    for dname, code, town, lv in P.DISTRICTS:
        groups.setdefault(code, []).extend((x[1], x[2], x[3]) for x in lv)
    groups['BASE'] = []
    for k, (key, name, box) in P.BASE_LEAVES.items():
        groups['BASE'].append((key, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, box))

    out, allbox = {}, []
    for g, items in groups.items():
        squares = []
        for it in items:
            key, la, lo = it[0], it[1], it[2]
            if len(it) == 4:
                b = it[3]
            else:
                b = (la - P.H, lo - P.H, la + P.H, lo + P.H)
            squares.append((key, b))
            allbox.append(b)
        q = '[out:json][timeout:170];(' + ''.join(
            f'way["building"~"^({TYPES})$"]({b[0]},{b[1]},{b[2]},{b[3]});' for _, b in squares) + ');out center;'
        print('query', g, len(squares), 'squares')
        res = query(q)
        for key, b in squares:
            out[key] = []
        n = 0
        for e in res['elements']:
            c = e.get('center')
            if not c:
                continue
            for key, b in squares:
                if b[0] <= c['lat'] <= b[2] and b[1] <= c['lon'] <= b[3]:
                    out[key].append([round(c['lat'], 6), round(c['lon'], 6), e['tags']['building']])
                    n += 1
                    break
        print('  buildings', n)
        time.sleep(20)
    for k in out:
        out[k].sort()
    json.dump(out, open(os.path.join(HERE, 'osm_buildings.json'), 'w', encoding='utf-8'), separators=(',', ':'))

    # coastline: ways near the squares (padded 0.06 deg), keep vertices inside the padded box (land is on the LEFT of a way)
    pad = 0.06
    s, w = min(b[0] for b in allbox) - pad, min(b[1] for b in allbox) - pad
    n_, e_ = max(b[2] for b in allbox) + pad, max(b[3] for b in allbox) + pad
    res = query(f'[out:json][timeout:170];way["natural"="coastline"]({s},{w},{n_},{e_});out geom;')
    ways = []
    for e in res['elements']:
        pts = [[round(p['lat'], 5), round(p['lon'], 5)] for p in e.get('geometry', [])]
        keep = [p for p in pts if s <= p[0] <= n_ and w <= p[1] <= e_]
        if len(keep) >= 2:
            ways.append(pts)
    json.dump(ways, open(os.path.join(HERE, 'osm_coast.json'), 'w'), separators=(',', ':'))
    print('coast ways', len(ways), 'vertices', sum(len(x) for x in ways))



if __name__ == '__main__':
    main()
