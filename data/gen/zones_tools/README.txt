One-time tools used for data/gen/cyprus_zones.json and sources/lib/cyprus_zones.js (MAP-1). Not needed to regenerate the data.
1. python overpass.py '[out:json][timeout:170];(relation(2514541);relation(13562321);relation(3263909););out geom;' zones.json
   (2514541 Northern Cyprus, 3263909 United Nations Buffer Zone; names in OpenStreetMap)
2. python overpass.py '[out:json][timeout:170];way["natural"="coastline"](34.95,32.2,35.95,34.9);out geom;' northcoast.json
3. python build_zones.py  -> zones_simpl.json: the sea part of the Northern Cyprus boundary is replaced by the OSM coastline, rings are
   simplified to 0.0004 deg (about 45 m). Then rounded to 5 decimals into the two output files.
Data (c) OpenStreetMap contributors, ODbL. Natural Earth 10m (public domain) was compared: its Northern Cyprus polygon has only 193 vertices, too coarse at city zoom.
