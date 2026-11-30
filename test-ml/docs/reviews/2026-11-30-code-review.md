# Code review — 30 November 2026

Review of `test-ml` from four angles: Python (bugs, robustness, maintainability), GIS
(retrieval from the federal API, geometry, coordinates), statistics and domain (the
method, its test, how the result is presented) and documentation (against code and
results). Findings marked **fixed** were implemented with this review; **open** ones need
a decision, or belong to another part of the repository.

## Scope and method

| | |
|---|---|
| Reviewed state | commit `8859a50` plus the reworked preview: `src/common.py`, `calibrate.py`, `evaluate.py`, `estimate.py`, the files in `model/` and `out/`, all documents |
| Reviewers | the author's own pass, and three independent reviews with separate briefs — Python, GIS and statistics, documentation — none of which saw the author's conclusions |
| Rule | read-only; every finding backed by an experiment or a recomputation; every finding verified again before it was acted on |

What was run besides reading:

- every figure of `RESULTS.md` recomputed from `model/crosstabs.json` with independent
  code, and `crosstabs.json` and the three results in `out/` reproduced from the cache;
- 43 live requests to the federal API to test paging, tile edges and the missing
  geometries; all 41 class labels of the cached answers checked against the grouping;
- fault injection: truncated and empty cache files, an error message with status 200, a
  service that repeats a page for ever, the network cut, a parcel without any feature,
  other console code pages, a model file whose classes are in another order;
- the survey points' stored coordinates compared with their geometry, per Standort;
- the test repeated without the largest Standort, and with the Standorte drawn again
  2 000 times.

## Summary

| # | Severity | Area | Finding | Status |
|---|---|---|---|---|
| 1 | high | retrieval | Public polygons the service delivers without geometry were dropped: road surface on a parcel was counted as «other» | fixed |
| 2 | medium | statistics | The headline rested on one Standort, and the scores are known only roughly | fixed in the report |
| 3 | medium | presentation | «± 53 %» reads as a bound; it is an area-weighted mean | fixed |
| 4 | medium | robustness | Cache written non-atomically, read unchecked, error messages kept for good | fixed |
| 5 | medium | robustness | A parcel with no public data got a confident estimate | fixed |
| 6 | medium | robustness | The stored table was not checked against the classes of the code | fixed |
| 7 | medium | command line | Network and image errors ended in tracebacks; a library function ended the process | fixed |
| 8 | medium | domain | One class «water» for rivers (never in the inventory) and ponds (almost always) | fixed |
| 9 | medium | test design | Parcels with elements of two Standorte let the left-out one leak into the learning | fixed |
| 10 | low | limits | 64-bit temporaries, no limit on parcel size | fixed |
| 11 | low | retrieval | Paging without a bound; features without an id counted as one | fixed |
| 12 | low | domain | Overlapping survey polygons in arbitrary order; trees per point ignored; learning set narrower than stated | fixed |
| 13 | low | output | `draft.geojson` against RFC 7946: ring direction, 15 decimals; no source ids | fixed |
| 14 | low | output | Printing fails on some console code pages | fixed |
| 15 | low | maintainability | One module for everything, a magic number, dead code, repeated work, no tests | fixed |
| 16 | low | documentation | Twelve statements wrong, stale or inconsistent | fixed |
| 17 | medium | data of the main app | The survey's coordinates disagree with themselves at seven Standorte, by 0.5 to 1.0 m | open |
| 18 | medium | statistics | The table is learned in and around Bern | open |
| 19 | low | method | The draft's «likely» category ignores trees and shrubs above the polygon | open |
| 20 | low | design | The cache never expires; folders are not parameters | open |
| 21 | low | domain | 44 surveyed parcels are unused for lack of an ERP ownership | open, by design |
| 22 | low | function | One EGRID per call | open |

## Fixed

### 1. Polygons without geometry

The `identify` service returns the largest features without geometry: `"geometry": null`.
In the learning set these are nine features — the road surface of whole towns («9.3.2
Asphalt- und Betonstrasse», seven) and two rivers («1.2 Fliessgewässer»). The code skipped
them and called the hole «other». Found by the author and by two reviewers independently.

- 206 of 3 316 cached results of the ground layer had no geometry; 75 of 80 parcels were
  touched. 1.69 ha, 1.7 % of the learning area, was affected; 13 parcels by more than 5 %,
  the worst by 19 % (500 of 2 593 m²).
- 93 % of what the table knew as «other» was road.
- The effect on the estimate was small, because learning and estimating had the same
  hole; the effect on what the tool *reported* was not: the README's example listed
  254 m² of street as «Übriges», with no polygon for it in the draft.

The ground layer tiles the ground, so what such a feature covers on a parcel is the part
no other polygon covers. `geoadmin.features_in_parcel(…, fill_gaps=True)` now takes that
remainder, asks the service at a point inside each part which feature lies there, and
adds it with those attributes, marked `outline: False`. A hit on a polygon that *has* an
outline is a sliver between neighbours and is left alone. After the fix the 1.69 ha are
sealed ground or river, and «other» fell from 1.66 ha to 0.14 ha. `estimate.json` reports
the share of the parcel the layer covers and the m² recovered this way.

### 2. One Standort carried the headline

Standort 138 (Agroscope Tänikon) is 31 % of the learning area. It is mostly farmland, of
which the survey records almost nothing, so an estimate that ignores the public layers
fails badly there and one that knows «cropland» does not.

| Inventory total, typical error | Naive | Public layers |
|---|---|---|
| all Standorte | 93 % | 52 % |
| without Standort 138 | 63 % | 52 % |

| Trees, typical error | Naive | Public layers |
|---|---|---|
| all Standorte | 92 % | 54 % |
| without Standort 138 | 51 % | 52 % |

«The public layers halve the error» was true of the sum and misleading as a statement
about a typical Standort: without that one, they improve areas by a sixth and trees not
at all. And with 54 units the scores are loose: drawn again with replacement, the typical
error of the inventory total lies between 34 % and 78 % (95 %), that of the trees between
36 % and 78 %. The limit of 40 % is therefore *probably* missed, not certainly.
`evaluate.py` now reports both checks, and `RESULTS.md` is rewritten around them.

### 3. «± 53 %»

The figure is the sum of the absolute errors over the surveyed sum: an area-weighted
mean. Printed as «±» beside one parcel's estimate it reads as a bound, which it is not —
34 of 58 Standorte had their surveyed total within it. The tool now prints «typical
error» and, as the range, where the surveyed value actually lay around such an estimate
in the test: the middle half (0.56 to 1.40 times the estimate for the inventory total) in
the report, and four fifths in `estimate.json`.

A suspicion of the author did not confirm here: the error for a single parcel is the same
as for a Standort (53 % both), and depends little on parcel size (60 % under 1 000 m²,
52 % over 2 ha).

### 4. Cache

`_get` wrote the cache file in place and trusted whatever it read. Reproduced: a file cut
off by an interrupted run made every later run fail with `EOFError`; an empty file ended
in «Expecting value»; an answer `{"error": …}` with status 200 was stored and served for
good. Now a file is written beside its place and moved (`os.replace`), an unreadable file
is deleted and fetched again, and only answers that carry `results` are kept.

### 5–7. Refusing instead of guessing

- **No public data.** With both layers empty the tool estimated 2 570 m² of Beläge for the
  example parcel, from the «other» class alone. It now stops when the ground layer covers
  less than half of the parcel, and says how much it covers otherwise.
- **Table and code out of step.** With the class list reordered in memory the inventory
  total of the example went from 10 698 to 4 321 m² without a word. The table's classes
  and categories are now compared with the code's on loading.
- **Errors.** No network on a new EGRID, and an aerial image of another size, ended in
  tracebacks; `estimate()` called `sys.exit`. There are now two error types for what the
  user can act on — `ParcelError` (no such EGRID, too large, no data) and `ServiceError`
  (no usable answer) — and `main` alone ends the process.

### 8. Rivers and ponds

What the survey does with the ground decides the grouping. On the learning parcels,
running water (0.26 ha) is never in the inventory; standing water and fountains (0.20 ha)
are, at 94 %. They are two groups now. The typical error of Wasserflächen fell from 214 %
to 97 %; the category is still too small to estimate.

### 9. Leave-out units

Five parcels carry elements of two Standorte; each went whole to one of them, so part of
a left-out Standort stayed in the learning. Standorte that share a parcel are now left
out together: 60 Standorte in 54 units. The headline did not move — the leak was real and
small.

### 10–14. Smaller fixes

- **Limits.** The class grid stays in 8 bits (peak memory for a 2 km square was 1.2 GB);
  parcels longer than 2 500 m are refused.
- **Paging.** At most 50 pages per tile, and a page that brings no new feature ends the
  loop. Features without an id are no longer merged into one.
- **Survey.** Where surveyed polygons overlap (0.2 ha) the smaller now lies on top; a
  tree point counts for as many trees as the survey says (1 582 instead of 1 568); and
  the learning set is what the plan says — federal parcels with *any* element, 79 instead
  of 77.
- **GeoJSON.** Outer rings counter-clockwise, holes clockwise, seven decimals; every
  feature carries the EGRID and the id of its source feature.
- **Printing.** Output is UTF-8 whatever the console's code page.

### 15. Structure and tests

| Before | After |
|---|---|
| `common.py`: paths, API client, geometry, survey, grid, statistics | `config.py` (paths, sizes) · `table.py` (classes and table arithmetic, numpy only) · `geoadmin.py` (API client and cache) · `layers.py` (public layers on the grid) · `survey.py` (the surveyed inventory) |
| `evaluate.py` imported the whole geo stack | needs numpy only |
| computing and printing in one function | `evaluate()` / `report()`, `estimate()` / `draft_geojson()` / `preview()` / `report()`, `aerial_image()` apart from drawing |
| group and state of a feature worked out six times | once, when the layers are read |
| `0.0625`, an unused parameter, an unreachable branch | gone |
| no tests | 80 tests in `tests/`, offline, about a second: every class label, the table arithmetic, cache faults, paging, the recovery of finding 1, the grid, the leave-out test |

### 16. Documentation

Corrected in the documents: inputs listed as used that stage 1 does not use; «73
Standorte on 153 parcels, surveyed» (136 carry elements); the number of learning parcels;
«the category the survey most often records» (one is named only from a share of one
half); a range given for «the single categories» that held for five of them; six table
cells rounded the wrong way; table rows that silently meant the open classes only;
«2 736 trees» (points; 1 917 are trees); proposed steps that are built by now; what needs
the network; where the cache lives; and that the plan was written before the first run
and updated after it.

## Open

### 17. The survey's coordinates at seven Standorte

The survey points carry their position twice: as geometry (WGS 84) and as stored Swiss
coordinates. Transformed with the standard operation the two agree to centimetres in
Bern, and differ by a constant per Standort elsewhere:

| Standort | Offset | Points |
|---|---|---|
| Kloster St. Georgen, Stein am Rhein | 1.03 m | 54 |
| Empfangsstelle, Kreuzlingen | 1.01 m | 11 |
| Agroscope Tänikon, Ettenhausen | 0.91 m | 71 |
| Landesmuseum, Zürich | 0.91 m | 30 |
| Agroscope, Nyon | 0.88 m | 210 |
| Cinémathèque, Penthaz | 0.70 m | 15 |
| BAKOM, Biel | 0.54 m | 38 |

A constant per place, with a spread of 5 mm, is the mark of the old national grid (LV03)
converted without its distortion model. Which of the two positions is right was not
settled for all seven: one reviewer matched the survey against parcel and building
outlines and found the geometry about 0.9 m off at Tänikon, Zürich and Kreuzlingen, and
right as stored at Stein am Rhein and Biel. For stage 1 this moves 0.16 ha of cells and
no score. For any work on the aerial images it is up to ten pixels of label shift, at
exactly the Standorte that lie outside the Bern area.

Belongs to the main app's conversion ([`gdb_to_geojson.py`](../../../prototype-main/scripts/gdb_to_geojson.py)):
check the source coordinate system per Standort before stage 2.

### 18. Learned in and around Bern

85 % of the inventory's area lies in the Bern agglomeration. Trained there, the table
scores 99 % on the six other Standorte (61 % without Standort 138), with the sum 31 % too
high. The rows for cropland and grassland rest on what amounts to two Standorte. Nothing
to fix in code; the result says so now. It limits what an estimate for a parcel in
another region is worth.

### 19–22. Smaller points

- **«likely» in the draft.** A ground polygon's category comes from its class under open
  sky, also where trees or shrubs cover it. Exact shares per polygon would need the
  polygon's own cells.
- **Cache.** It never expires; a new version of the habitat map goes unnoticed until the
  folder is deleted. The folders are module constants, which the tests have to patch.
- **Learning set.** 44 surveyed parcels have no ERP ownership (streets, neighbours,
  rented ground) and are left out on purpose: the portfolio is federal ground.
- **One EGRID per call.** For 1 500 parcels a list as input, and one table as output,
  would be the next step.

## Checked and found sound

- **Paging.** The order is stable. 613 crowns in four pages matched sixteen small boxes
  exactly; pages of 200, 100, 50 and 25 gave the same set; a page repeated was identical.
- **Tile edges.** Of 6 869 feature-and-tile pairs two were missing from a tile's answer,
  both contacts of zero area.
- **Grouping.** All 41 labels the layers returned (39 of the ground layer, two of the tree and
  shrub layer) land in a sensible group; «Garten» as
  its own group holds (84 % in the inventory, against 0 % for the other crops).
- **Grid.** Area per category against exact vector areas within 0.7 %; parcel area
  within 0.15 %; shares sum to 1; no overflow.
- **Coordinates.** The transformation used is the standard one; parcel outlines match
  the API within 0.12 m.
- **Geometry.** 90 of 1 889 ground geometries were invalid and all were repaired;
  clipping and de-duplication behave.
- **Trees.** 1 125 crowns by the representative point, 1 122 by the centroid.
- **Reproduction.** Every figure of the first `RESULTS.md` reproduced from the stored
  counts; every verdict followed from the limits.
- **Threads.** No two requests write the same cache file; with the network down, waiting
  tiles are cancelled within about 30 seconds.

## What the review changed in the result

| | Before | After |
|---|---|---|
| Learning set | 77 parcels, 58 Standorte | 79 parcels, 60 Standorte, left out in 54 units |
| Public classes | 33 | 36 (rivers apart) |
| «Other» ground | 1.66 ha | 0.14 ha |
| Inventory total, typical error | 53 % (naive 94 %) | 52 % (naive 93 %); 34–78 % at 95 % |
| Trees, typical error | 54 % (naive 93 %) | 54 % (naive 92 %); 36–78 % at 95 % |
| Trees surveyed / public / ratio | 1 568 / 1 125 / 1.39 | 1 582 / 1 125 / 1.41 |
| Wasserflächen, typical error | 214 % | 97 % |
| Example parcel (Köniz 9908) | 10 698 m², «± 53 %» | 10 703 m², typical error 52 %, middle half 6 026–14 984 m² |

The conclusion of stage 1 stands: the hypothesis does not hold for a single Standort.
What changed is how firmly, and why.

## Not verified

- Which of the two positions is the right one at Nyon, Penthaz, Stein am Rhein and Biel
  (finding 17).
- Behaviour with a real service fault other than those injected; the shared HTTP session
  under load.
- The tests replace the service by functions; none of them talks to the real API.
