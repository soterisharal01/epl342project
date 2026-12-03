# Handoff: MAP-1 Realistic network map and geography

Lock: free

Branch: task/MAP-1-realistic-map
Doc: docs/10-tso-transformers.md, docs/13-data-sets.md (Geography of the grid)
Status: finished (in review)

## Next step
Reviewer: rebuild the DB (`drop`, `create`, procs, `indexes`, `00_base.sql`, `import.sql`), open the TSO map page and compare with `docs/img/manual/tso-50_map.png`. Run `sql/tests/test_tso.sql` (the locate tests use leaf 4/5 edge `35.16, 33.37`, still valid).

## Done so far
- 2026-12-03: `data/gen/geo.py` (coarse occupied-area and land polygons); `base.py` and `large.py` assert that every geofence box, transformer, premise and meter is in the free area and on land. Large hierarchy rebuilt on real places (4 substations, 40 leaves, 3 appended districts 100044-100046). Premises: Gaussian cluster around the leaf transformer. Base: geofence 2 narrowed to the free Nicosia part, leaf 5 / transformer 5 / premise 2 / meter 2 moved to Agios Antonios. `00_base.sql`, `data/large/*.dat`, `sql/import.sql` regenerated.
- Map page: JS moved to `sources/lib/netmap.js` (so it can be previewed without the DB), Esri World Street Map tiles, hatched occupied-area overlay, circle markers per level, small meter circles, root not drawn, fit to the data. Screenshot `docs/img/manual/tso-50_map.png` (static preview fed with the generated coordinates).

## Blockers / open questions
- No database was touched; the page was previewed with the generated `.dat` coordinates only.
- Only 3 parishes exist in the base data, so premises outside Nicosia and Limassol use parish 3.
- Esri tiles may still print some occupied-area villages in Turkish at high zoom (documented).

## How to test
- `python data/gen/base.py` then `python data/gen/large.py`: must print `self-checks OK` (a point in the north or in the sea makes it fail).
- `php -l sources/tso/50_map.php`.
- After the DB rebuild: TSO map page shows points only in the south, spread over towns; no pins north of the hatched area.
