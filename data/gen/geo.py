"""Coarse geography of Cyprus for the data generators (MAP-1).

The system models the EAC network of the areas controlled by the Republic of Cyprus. No grid asset
(geofence, transformer, premise, meter) may lie in the areas under Turkish occupation or in the sea.
Both polygons are deliberately coarse (about 2-5 km accuracy): they are only a safety net so that a
generator cannot place a point where there is no EAC network. Points are (lat, lon).
"""

# North of the Green Line (Kokkina - Kato Pyrgos in the west, north of Nicosia, Famagusta area in the east),
# closed with a rectangle over the north of the island. Dhekelia, Pyla and Deryneia are NOT inside it.
OCCUPIED = [
    (35.80, 32.20), (35.17, 32.62), (35.13, 32.75), (35.10, 32.85), (35.09, 33.05), (35.12, 33.15),
    (35.185, 33.28), (35.18, 33.37), (35.175, 33.46), (35.08, 33.49), (35.065, 33.58), (35.03, 33.64),
    (35.05, 33.72), (35.075, 33.88), (35.08, 33.97), (35.10, 34.05), (35.80, 34.70),
]

# Land south of / around the occupied polygon: a coarse coast line (west coast, south coast, east coast).
LAND = [
    (35.40, 32.15), (35.12, 32.27), (34.95, 32.32), (34.86, 32.34), (34.80, 32.36), (34.76, 32.385),
    (34.735, 32.42), (34.71, 32.49), (34.665, 32.62), (34.64, 32.75), (34.65, 32.90), (34.62, 32.96),
    (34.64, 33.00), (34.655, 33.04), (34.665, 33.07), (34.69, 33.095), (34.71, 33.14), (34.72, 33.20),
    (34.725, 33.30), (34.73, 33.35), (34.78, 33.45), (34.82, 33.60), (34.90, 33.64), (34.95, 33.72),
    (34.95, 33.85), (34.96, 34.00), (34.94, 34.07), (35.05, 34.075), (35.40, 34.20),
]


def _inside(poly, lat, lon):
    """Ray casting; poly is a list of (lat, lon)."""
    c = False
    n = len(poly)
    for i in range(n):
        la1, lo1 = poly[i]
        la2, lo2 = poly[(i + 1) % n]
        if (lo1 > lon) != (lo2 > lon):
            if lat < la1 + (la2 - la1) * (lon - lo1) / (lo2 - lo1):
                c = not c
    return c


import json as _json
import os as _os
_Z = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'cyprus_zones.json')))   # OSM, see fetch_zones note in docs/13


def occupied(lat, lon):
    """True in the occupied area or in the UN buffer zone (accurate OSM polygons, simplified to about 45 m)."""
    return any(_inside(r, lat, lon) for r in _Z['occupied'] + _Z['buffer'])


def occupied_coarse(lat, lon):
    return _inside(OCCUPIED, lat, lon)


def on_land(lat, lon):
    return _inside(LAND, lat, lon)


def free_land(lat, lon):
    """True if the point is on land and in the Republic-controlled area."""
    return on_land(lat, lon) and not occupied(lat, lon)


def box_corners(b):
    return [(b[0], b[1]), (b[0], b[3]), (b[2], b[1]), (b[2], b[3])]


def check_point(what, lat, lon):
    assert free_land(lat, lon), f'{what} ({lat}, {lon}) is in the occupied area or in the sea'


def check_box_centre(what, b):
    """District/substation boxes are bounding rectangles of non-rectangular areas: only the centre is checked (their leaves are checked fully)."""
    la, lo = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    assert not occupied(la, lo), f'{what}: box centre ({la}, {lo}) is in the occupied area or the buffer zone'


def check_box(what, b, land=True):
    """All four corners and the centre outside the occupied area; with land=True also on land."""
    pts = box_corners(b) + [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)]
    for la, lo in pts:
        assert not occupied(la, lo), f'{what}: box corner/centre ({la}, {lo}) is in the occupied area'
        if land:
            assert on_land(la, lo), f'{what}: box corner/centre ({la}, {lo}) is in the sea'
