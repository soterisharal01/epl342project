"""Offline helpers over the OpenStreetMap snapshot (MAP-1): building centroids and the fine coastline.

Data (c) OpenStreetMap contributors, ODbL. Snapshot made once by fetch_osm.py; no network at generation time.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDINGS = json.load(open(os.path.join(HERE, 'osm_buildings.json'), encoding='utf-8'))   # key -> [[lat, lon, type], ...]
COAST = json.load(open(os.path.join(HERE, 'osm_coast.json'), encoding='utf-8'))            # [[ [lat, lon], ... ], ...]
COMMERCIAL = ('commercial', 'retail')

def _join(ways):
    """OSM coastline is split into ways that end where the next one starts: chain them into longer polylines."""
    ways = [list(map(tuple, w)) for w in ways]
    start = {w[0]: i for i, w in enumerate(ways)}
    used, out = set(), []
    for i, w in enumerate(ways):
        if i in used:
            continue
        # walk back to the first way of the chain
        head = i
        seen = {head}
        while True:
            prev = [j for j, v in enumerate(ways) if v[-1] == ways[head][0] and j not in seen]
            if not prev:
                break
            head = prev[0]
            seen.add(head)
        chain, cur = list(ways[head]), head
        used.add(head)
        while chain[-1] in start and start[chain[-1]] not in used:
            cur = start[chain[-1]]
            used.add(cur)
            chain += ways[cur][1:]
        out.append([list(p) for p in chain])
    return out


COAST = _join(COAST)
# coastline segments with a metric local projection (flat earth is fine at this scale)
_KLAT = 111320.0
_SEGS = []
for _w, way in enumerate(COAST):
    for _k, (a, b) in enumerate(zip(way, way[1:])):
        _SEGS.append((a[0], a[1], b[0], b[1], _w, _k))
_CELL = 0.02
_GRID = {}
for _s in _SEGS:
    _n = max(1, int(max(abs(_s[0] - _s[2]), abs(_s[1] - _s[3])) / (_CELL / 2)) + 1)
    for _k in range(_n + 1):
        _la, _lo = _s[0] + (_s[2] - _s[0]) * _k / _n, _s[1] + (_s[3] - _s[1]) * _k / _n
        _GRID.setdefault((int(_la // _CELL), int(_lo // _CELL)), set()).add(_s)


def _cross(dx, dy, px, py):
    return dx * py - dy * px


def _near(lat, lon):
    """(distance m, is_land) for the nearest coastline segment; land is on the LEFT of the way direction.
    At a vertex the side is decided from both adjacent segments (convex corner: left of both; reflex corner: left of either)."""
    kl = _KLAT * math.cos(math.radians(lat))
    ci, cj = int(lat // _CELL), int(lon // _CELL)
    segs = set()
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            segs |= _GRID.get((ci + di, cj + dj), set())
    best = None
    for la, lo, lb, lob, w, k in segs:
        ax, ay, bx, by = (lo - lon) * kl, (la - lat) * _KLAT, (lob - lon) * kl, (lb - lat) * _KLAT
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else -(ax * dx + ay * dy) / L2
        tc = max(0.0, min(1.0, t))
        d = math.hypot(ax + tc * dx, ay + tc * dy)
        if best is None or d < best[0]:
            best = (d, ax, ay, dx, dy, t, w, k)
    if best is None:
        return None
    d, ax, ay, dx, dy, t, w, k = best
    way = COAST[w]

    def seg(i):
        a, b = way[i], way[i + 1]
        return (b[1] - a[1]) * kl, (b[0] - a[0]) * _KLAT

    if 0.0 < t < 1.0:
        return (d, _cross(dx, dy, -ax, -ay) > 0)
    # vertex: previous and next segment around the nearest end point
    if t <= 0.0:
        vx, vy, i_prev, i_next = ax, ay, k - 1, k
    else:
        vx, vy, i_prev, i_next = ax + dx, ay + dy, k, k + 1
    if i_prev < 0 or i_next >= len(way) - 1:
        return (d, _cross(dx, dy, -ax, -ay) > 0)
    d1, d2 = seg(i_prev), seg(i_next)
    c1, c2 = _cross(d1[0], d1[1], -vx, -vy) > 0, _cross(d2[0], d2[1], -vx, -vy) > 0
    left_turn = _cross(d1[0], d1[1], d2[0], d2[1]) > 0
    return (d, (c1 and c2) if left_turn else (c1 or c2))


def coast_dist_m(lat, lon):
    r = _near(lat, lon)
    return 1e9 if r is None else r[0]


def is_land(lat, lon):
    """True if the point is on land per the fine OSM coastline (no coastline within 4 km -> inland, True)."""
    r = _near(lat, lon)
    return True if r is None else r[1]


def dist_m(la1, lo1, la2, lo2):
    return math.hypot((la1 - la2) * _KLAT, (lo1 - lo2) * _KLAT * math.cos(math.radians((la1 + la2) / 2)))


def nearest_building_m(lat, lon, keys=None):
    best = 1e9
    for k, lst in BUILDINGS.items():
        if keys and k not in keys:
            continue
        for b in lst:
            if abs(b[0] - lat) > 0.001 or abs(b[1] - lon) > 0.0013:
                continue
            best = min(best, dist_m(lat, lon, b[0], b[1]))
    return best


def candidates(key, min_coast_m):
    """Buildings of a leaf that are at least min_coast_m from the coast (keeps ports, beaches and sea out)."""
    return [b for b in BUILDINGS[key] if coast_dist_m(b[0], b[1]) >= min_coast_m and is_land(b[0], b[1])]
