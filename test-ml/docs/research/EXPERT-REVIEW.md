# Expert review — 30 November 2026

A review of everything in `test-ml` after the test of hypothesis 3: bugs and errors,
the method of the evaluations, performance, and what the geodata mean. Asked for by the
owner; the two earlier reviews ([code](../reviews/2026-11-30-code-review.md),
[method](../reviews/2026-11-30-method-review.md)) covered stage 1 only. Terms:
[README](../../README.md#terms).

**How it was done.** Four reviewers worked apart, each on one question and without
changing anything: a senior developer (the tool path), a machine-learning expert (the
evaluations), a performance engineer, and an expert in Swiss geodata and green-space
inventories. Each had to reproduce what it reported — a finding names what was run and
what it gave, or says «by reading». A fifth pass took the linter, the tests and the two
scripts of hypothesis 3 nobody else had. Reviewed state: commit `87375fe`. File names
below are those of that commit; the code has since moved into folders — `estimate.py` is
now `use/estimate.py`, `draft.py`, `preview.py` and `cli.py`, `evaluate_profiles.py` is
`profiles/evaluate.py`, and so on ([src/README.md](../../src/README.md)).

## In short

- **Hypotheses 1 and 2: nothing wrong.** Every stored figure was recomputed with
  independent code and came out the same; after all fixes both evaluations give the
  same result files, value for value.
- **Hypothesis 3: the verdict stands, several figures were too favourable.** Standorte
  that share a parcel sat in different folds; every forest was grown once, and two
  published figures were the luckiest of ten seeds; test B left out a fifth of the
  ground; three comparisons had no yardstick beside them. Corrected and run again:
  [below](#hypothesis-3-corrected).
- **The tool: no wrong number, wrong flags.** `reliable: true` stood on figures the same
  file flagged as beyond what the table has seen; the draft counted polygons a farm
  declares; 7 of its polygons were invalid. Fixed, with eight smaller faults of the
  requests and the cache.
- **What the data mean: one finding changes how the main result should be read.** The
  class «Garten», on which the 14 % for green ground rests, exists only where the
  habitat map treats a site as settlement. Elsewhere the same lawns are «Grünland» and
  the tool calls them farmland. This is the larger part of why the hold-out failed. Not
  fixed — it needs a decision — but the tool now says so on such a parcel.
- **Performance: the tool is fast, three things were not.** Test B held two forests of
  6.5 GB at once; requests were asked in squares four times finer than any answer
  needed; a repair step cost up to a second on a parcel of 44 m². All three changed:
  84 parcels now take 7.5 s where they took 12.7 s. A batch over 1 500 parcels is
  estimated at about 9 000 requests and 1¼ hours.

| | Findings | Fixed | Documented, open |
|---|---:|---:|---:|
| Method of the evaluations | 14 | 13 | 1 |
| Bugs and robustness | 21 | 18 | 3 |
| Geodata and domain | 12 | 4 | 8 |
| Performance | 12 | 9 | 3 |

«Open» is never «forgotten»: each open finding says why below. Most are changes of the
method that would move results committed under a hypothesis; they belong in a next
hypothesis, not in a fix.

## Method of the evaluations

Scope: `evaluate_profiles.py`, `profile_features.py`, `evaluate_profiles_jev.py`,
`evaluate.py`, `evaluate_responsibility.py`, `table.py`.

| # | Severity | Finding | Consequence, as measured by the reviewer | Status |
|---|---|---|---|---|
| M1 | high | **Standorte that share a parcel were in different folds.** Hypotheses 1 and 2 leave such Standorte out together; hypothesis 3 grouped by Standort only. The six Standorte of the Bundeshaus lay in four folds | on those Standorte the forest falls from 42 to 18 %, the table from 39 to 19 %; overall forest − 2 points, table − 1.5, forest with Jev − 3.3 | **fixed**: `units_of`, folds of whole units |
| M2 | high | **One seed.** «Forest also given Jev's answers: 42 %» was the highest of ten seeds (40.3 % ± 1.2); the lift from Jev is about 3 points, not 5 | two published figures | **fixed**: every forest once per seed of five; mean, lowest and highest stored and printed |
| M3 | high | **Test B «per parcel» left out 19 % of the surveyed ground** — the three Vaud Standorte, whose areas name no parcel — without saying so | with that ground counted the forest is at 42.9 %, the table at 43.7 %: the published order turns | **fixed**: ground without a parcel counts per Standort; the m² covered is stored |
| M4 | medium | **Cell by cell the table beats the forest**, and the document showed no table beside the 24 % | the most frequent profile of the public class: 28.9 % | **fixed**: `table_per_cell` stored and printed. Cause — the sample of 60 cells per area is not area-representative — left as it was committed, see R1 |
| M5 | medium | **The public-polygon figures were one seed each**, their order undetermined, and without a table | habitat map 31.5 % ± 1.2, land cover 30.1 % ± 1.4; table on the same polygons 29.7 and 23.9 % | **fixed**: seeds, and a table per source |
| M6 | medium | **Parts of one public polygon were learned on and tested**: 31 and 29 polygons lie in more than one fold | land cover − 2.2 points without them | **fixed**: the learning units of a tested polygon are left out |
| M7 | medium | **«More than the table» was not checked against the choice of Standorte** | drawn again, forest − table lies between − 1.6 and + 11.6 points; not above in 8 % of the draws | **fixed**: the interval is computed and stored (`more_than_the_table`) |
| M8 | low | «On the older surveys the image adds nothing» rested on the lowest seed; test B says the opposite | one sentence | **fixed**: the sentence is gone, both tests are shown |
| M9 | low | The per-profile table was one seed: «Naturstein found 81 %» ranges from 38 to 81 %; «recognised by every method» did not hold for natural stone (Jev: 0 %) | one table, one sentence | **fixed**: range over seeds per profile; the sentence corrected |
| M10 | low | The ceiling was per polygon × Standort, not per polygon | 73 % → 72 % | **fixed**: per whole polygon |
| M11 | low | The yardstick of test A is the main ground group (12); the plan says public class (36). The coded one is the stronger | 32 % against 30 % | **fixed**: both stored; the stronger one stays the yardstick, said in the results |
| M12 | low | RESULTS-2: the table «profiles of at least half a hectare» lacked Anderes (0.78 ha, + 45 %) and Steildach (0.70 ha) | two rows | **fixed** |
| M13 | low | «73 Standorte» are 72 and a group of 32 areas without one; the cost of Jev counts input tokens only (1.7 million output tokens beside) | wording | **fixed** |
| M14 | low | The figures of the planned model are typed-in constants (rerun: 10.7 %, as documented) | none | open: recorded as measured on the day |

Recommendations for a next hypothesis — measured by the reviewer, **not applied**: the
hypothesis fixed «no tuning», and none of them moves the verdict.

| | Recommendation | Measured |
|---|---|---|
| R1 | Test B: weight each sampled cell by the cells its area stands for | per cell 23.5 → 27.0 %, per parcel 43.0 → 44.8 %; with leaves of at least 20 cells 30.9 and 45.5 % |
| R2 | Public polygons: weight a unit by its cells | + 2 to 3 points, half the noise between seeds |
| R3 | Test A: nothing cheap helps | class weights 38.4 %, extra trees 37.4 %, variants merged before learning 51.8 % (51.4 % merged afterwards) |

### Hypothesis 3, corrected

Run again with M1 to M11 fixed, and with the building distance of G5. Share of the
recorded area in its right care profile; in brackets the lowest and highest of five seeds.

| | First published | Corrected | The table, corrected |
|---|---:|---:|---:|
| Test A, outline given: random forest | 37 % | **34 %** (33 – 35) | 30 % |
| … with the variants of size and height merged | 51 % | 45 % | 44 % |
| … right category | 64 % | 60 % | 58 % |
| Test A: forest − table | + 5 points | + 3.6; Standorte drawn again − 1.2 to + 9.2 | |
| Test A: forest also given Jev's answers | 42 % | **37 %** (36 – 38) | 30 % |
| … lift from Jev's answers | + 5 points | + 2.7 (1.9 – 3.2) | |
| Test A: Jev alone | 22 % | 22 % | 30 % |
| Test B, no outline, per parcel | 43 % | **44 %** (43 – 44) | 43 % |
| … on how much of the surveyed ground | 81 % | 100 % | |
| … per cell | 24 % | 24 % | 29 % |
| One profile per polygon of the habitat map | 30 % | 28 % (25 – 30) | 27 % |
| … ceiling | 73 % | 72 % | |
| One profile per polygon of the land cover | 32 % | 29 % (27 – 31) | 19 % |
| Naturstein-Pflästerung, found | 81 % | 0 % | 0 % |

Both limits of the plan stay «not met». Three statements of the first write-up do not
survive and are gone from [RESULTS-3.md](../RESULTS-3.md): that natural stone is
recognised (all of it lies at the Bundeshaus, whose Standorte were split over the folds);
that Jev's answers lift the forest by five points; and that the land cover's polygons do
better than the habitat map's. One is new: with the variants merged, and cell by cell,
the forest is not ahead of the table at all.

## Bugs and robustness

Scope: `config.py`, `table.py`, `geoadmin.py`, `layers.py`, `survey.py`, `calibrate.py`,
`estimate.py`, `examples.py`, `landcover.py`, `holdout.py`, `compare_bases.py`,
`imagery.py`; the lead added the scripts of hypothesis 3 and the tests.

| # | Severity | Finding | Status |
|---|---|---|---|
| B1 | high | **`reliable: true` on figures beyond what the table has seen.** Published: Magglingen, forest 30 734 m², typical error 1 %, `reliable: true`, `beyond_what_the_table_has_seen: true`. On the hold-out parcels at Nyon the total was `reliable` where it was 73 % too high | **fixed**: a figure that counts more ground than the table has seen is not reliable — per kind, and the total, categories and profiles with it |
| B2 | medium | **The tree estimate ignores what is counted as maintained** and sits under «estimate … on the ground counted as maintained». At Reckenholz 115 of 122 crowns stand on ground the tool does not count | **documented**: the figure says its scope; README corrected. Counting crowns on counted ground only needs the ratio learned the same way: open, a method change |
| B3 | medium | **`counted_as_maintained` in the draft ignored declared farm land**: at Reckenholz 165 442 m² flagged against 28 911 m² counted | **fixed**: the share a farm declares is in the draft; from one half the polygon is not counted |
| B4 | medium | **An error of the download catalogue became height 0, kept for good**: no status check, an error answer read as «no tile here», the empty array saved | **fixed**: status checked, tried again, nothing kept that is not an answer. The cache in use was clean (282 tiles, none empty) |
| B5 | medium | **Image and height files written in place**: a cut-off file crashed every later run | **fixed**: every file is written whole or not at all (`config.save_bytes`), an unreadable one is fetched again; an image of another size is not kept; waits between tries |
| B6 | medium | **`crosstabs.json` used without the vocabulary check** — the table of a surveyed parcel is built from it: with its classes in another order the total went from 12 294 to 8 315 m², silently | **fixed** |
| B7 | medium | **Kept files went stale silently** (lead). The features per tile and Jev's answers are kept by the number of an area in the survey: with another survey file they describe other areas | **fixed**: every kept file carries a stamp of the survey and of the version of the features; another stamp is computed again, and Jev's paid answers are refused, not overwritten |
| B8 | medium | **A tile left out would have shifted every cell after it** (lead): the features skip a tile that cannot be fetched, the public polygons and the pictures counted all tiles. No tile failed in the published run | **fixed**: all three go by the same list of tiles |
| B9 | low | Rounding to 7 decimals corner by corner made 27 of 1 940 draft polygons invalid (7 in the published drafts) | **fixed**: brought to that precision as a shape; 0 of 1 147 invalid |
| B10 | low | A cache file damaged in the middle (`zlib.error`) crashed; a kept file that is not an answer was returned | **fixed** |
| B11 | low | A cache file that cannot be written (two runs at once, a scanner) ended the run though the answer was in hand | **fixed** |
| B12 | low | The paging of the land cover had no end if a service fills every page | **fixed**: bounded |
| B13 | low | `holdout.py`: an element on a parcel's boundary reset that parcel's count | **fixed** (no effect on the published hold-out: 0 resets) |
| B14 | low | A feature without an id was listed once per request square | **fixed** (no effect today: all 39 665 kept features have one) |
| B15 | low | A parcel whose outline cannot be repaired, or too narrow for the grid, failed with a wrong reason; a Liegenschaft without EGRID hid a right that has one | **fixed** |
| B16 | low | A preview of an earlier run stayed beside a new estimate where none could be drawn; result files written in place | **fixed** |
| B17 | low | Where habitat polygons overlap, the class of a cell depended on the order the service returns them, which is not stable | **fixed**: the smaller polygon counts, as with surveyed areas. One parcel moved by 0.06 m² |
| B18 | low | Two assertions of `test_survey.py` stood behind a `return` and never ran (lead) | **fixed**; found by the linter, which now runs clean and is part of the routine |
| B19 | low | The Jev script kept any answer with status 200, usable or not; a refusal ended a worker thread with `sys.exit` | **fixed** |
| B20 | low | Still open from the first code review, #19: `likely` of a ground polygon ignores the trees and shrubs above it | open |
| B21 | low | Still open, #20: the cache never expires — that includes «no such parcel» | open: by design for a reproducible experiment; before a batch, delete `cache/api` |

## Geodata and domain

Measured first, because everything else stands on it: image, height model and public
layers lie on each other to a tenth of a cell (0.05 m over all 282 tiles); the rasterising
has no area bias (− 0.001 % at 0.25 m); the requests leave 64 m² of 167.5 ha uncovered
(0.004 %) and count 0.56 m² twice; every coordinate transform is right. **No published
figure is wrong on account of geometry.**

| # | Severity | Finding | Status |
|---|---|---|---|
| G1 | high | **«Garten» exists only where the habitat map uses its settlement classes.** On a site it treats as open land the institute's lawns are «4 Grünland» or «4.5 Fettwiese», which the tool puts under farmland. Nyon (hold-out): 0 m² of garden; 38 % of the surveyed inventory lies on what the tool calls farmland. Giffers: 8 094 m² of surveyed vegetation, none on green ground. Reckenholz: the official land cover has 7 340 m² Gartenanlage, the habitat map none. Over 44 Standorte 77 % of the vegetation outside forest lies on green ground; 5 Standorte are under 50 % | **the tool now warns** on such a parcel. Open: letting the land cover name the garden where it exists — a new hypothesis. «Green ground to 14 %» holds where the map has its settlement classes; the README says so |
| G2 | medium | **Wetland, rock, lakes, basins and unknown ground count as green, always maintained.** The assumption rests on 3 630 m² (1.6 % of the green learning ground): wetlands 0 % recorded, «Gebüsche» 0 %. At Reckenholz the published green figure of 1 337 m² is 920 m² of water (754 m² of it basins) | open: needs kinds of their own («natural», «unknown»), which changes the table of hypothesis 2 |
| G3 | medium | **The category «Anderes» is one sheep pasture** (7 273 of 7 989 m², one Standort), and the table hands 18 % of every public lawn to it: Winterthur 1 406 m² «Anderes» of 9 851 m²; the hold-out 9 788 m² estimated, 46 m² surveyed | open: either the two polygons are recorded as Wiesen in the main app, or a catch-all is not estimated. Totals are not affected. Said in RESULTS-2 |
| G4 | medium | **The EGRID of a building right was taken for a parcel** and reported as 100 % «under a building right» | **fixed**: the tool says what kind of object it was given, and a right is not a right on top of itself |
| G5 | medium | **The distance to the nearest building stopped at the tile edge**: too large by more than 5 m for 6.3 % of the cells | **fixed**: buildings are looked for 50 m beyond the tile; the features were computed again |
| G6 | medium | **«5.3 Gebüsche» is not «vegetation between 0.5 and 3 m»**: 73 % of these polygons reach 3 m or more, and 12 % of the surveyed trees stand in one and not in a crown. Trees per crown run from 0.42 (under 10 m²) to 1.91 (over 200 m²) | **documented** in DATA-SOURCES. Open: a tree count that uses the crown's size and the tall shrub patches |
| G7 | low | Surface and terrain are paired by «newest of each»: at Penthaz and Giffers the surface lies 0.18 and 0.09 m below the terrain on open paved ground | open: 2 of 72 Standorte; a correction per tile can go wrong where little paved ground is. Documented |
| G8 | low | Declared farm land is left out whatever its code; codes from 900 («ohne landwirtschaftliche Hauptzweckbestimmung») are untested: 36 m² on learning parcels, 4 202 m² left out at Reckenholz | open, documented |
| G9 | low | The survey is offset by about 0.9 m at four Standorte (Zürich, Tänikon, Kreuzlingen, Penthaz; 9 % of the area): 7 to 12 % of the cells of hypothesis 3 there carry another label | open: it is in the source data — finding 17 of the first code review, now measured |
| G10 | low | A few degenerate parts in the drafts | **fixed** with B9 |
| G11 | low | DATA-SOURCES and the README still said farm use and heights were «not used yet» | **fixed** |
| G12 | low | «4.0.2 Kunstrasen auf Sportplätzen» falls under farmland by its number; «7.1 Trittrasen» under shrubs though 67 % of it is recorded, mostly as Rasen | open: changes the table |

## Performance

Measured on 16 cores and 32 GB, every public answer in the cache, minimum of 3 to 7 runs.

| What | Before | After | |
|---|---:|---:|---|
| The tool, 84 parcels (the 79 learned and the examples) | 12.7 s | 7.5 s | measured, best of five |
| … a small parcel (CH343546870682, 3 800 m²) | 75 ms | 46 ms | measured |
| … a parcel beside a forest (CH694619613555) | 1.59 s | 0.20 s | measured |
| … the largest example (CH688999917961, 20 ha) | 0.60 s | 0.61 s | measured |
| Requests to learn the table from an empty cache, squares only | 1 028 | 160 | counted |
| Requests for a parcel never seen | 12.4 | about 6 | the reviewer's count on the kept answers |
| Test B of hypothesis 3, memory | about 13 GB | about 7 GB | the reviewer's estimate from 60 trees; one forest is 6.5 GB |
| The features of a tile of 100 m | 125 ms | 71 ms | the reviewer's prototype of P9 |
| The tests | 119 in 5 s | 149 in 7 s | measured |

| # | Finding | Status |
|---|---|---|
| P1 | **Two forests of 6.5 GB alive at once in test B**; a laptop with 16 GB cannot run it | **fixed**: the last forest is let go before the next is grown, and cells are predicted in pieces. Same predictions |
| P2 | **Request squares of 120 m were four times finer than any answer needed** — the fullest held 83 of 200 features, none was ever split — and every large polygon came once per square | **fixed**: 480 m. The learned table is identical; 160 new answers replaced 1 028 |
| P3 | **Whole neighbouring polygons were repaired before they were cut to the parcel**: 1.0 of 1.34 s on a parcel beside a forest, 330 of 352 ms on one of 44 m² | **fixed**: a large invalid polygon is cut to the parcel's rectangle first. `estimate.json` identical on 101 of 101 parcels |
| P4 | Reading a height file cost 13 requests, 9 of them for side files that do not exist | **fixed**: 4 |
| P5 | A new connection per image request; the preview fetched again on every run | **fixed**: one connection, the preview image kept |
| P6 | One process per EGRID: a second of imports each time | **fixed**: `estimate.py` takes several EGRIDs, reads the table once, and goes on after a parcel that fails |
| P7 | Four threads to read answers that are all in the cache are slower than one | **fixed** |
| P8 | Building a polygon from JSON coordinate by coordinate: 6 % | open: little gain for the code it takes |
| P9 | `cell_features`: highest and lowest band on three float arrays; one rasterising per surveyed area | **fixed**: same result |
| P10 | The answers per kind recomputed in every leave-out round: 0.6 s a run | open |
| P11 | `np.add.at` where a count does; gzip at level 9 | **fixed** |
| P12 | The Jev script fetched 2.4 GB of images for ground the tile images already hold | open: the run is done and paid |

**A batch over 1 500 parcels**, if they are like the 96 federal parcels in the cache
(mean 1.2 ha): about 5.8 requests a parcel — some 8 750 in all, with the previews 10 250
— about 3 s a parcel, 1¼ hours in one process; 84 MB of answers, 1.1 GB of results. Before
it: check the service's fair-use limits. At 20 requests a minute it takes 7 hours.
`python -m greeninv EGRID EGRID …` runs it.

## Tests and upkeep

- The linter (`ruff check`) had never been run: 21 findings, one of them a real fault
  (B18). It runs clean now and belongs to the routine like the formatter.
- 149 tests, 30 of them new: each fixed fault has one that fails on the old code.
  `imagery.py` had none.
- The versions the forests were grown with are stored in the result
  (`made_with` in `model/evaluation_profiles.json`): a forest is not the same from one
  version of scikit-learn to the next.
- Not covered by a test: the drawing of the previews and pictures, and the scripts'
  `main()`.

## Checked and found sound

- **Arithmetic of the tool.** Three estimates recomputed from the vector areas by
  independent code agree within 0.01 %. For all 79 learned parcels and two sets of
  answers the categories add up to the total, the profiles to their categories, the
  kinds to the total.
- **`--maintained`.** All 16 combinations, in both orders, on two parcels.
- **Requests.** Retry, wait, `Retry-After`, refused against failing, timeouts and
  truncated files behave as documented. The split of a full square returns every feature
  exactly once — against a simulated service with 5 000 features a square, and live.
- **Leave-out tests of hypotheses 1 and 2.** None of the 54 units has a Standort among
  its learners. Beyond the four answers only public class areas of the test unit enter.
  The documents say clearly that the answers come from the test unit's own survey.
- **Scoring of hypothesis 3.** `right`, found and pure, the per-parcel measure, the
  levels and the ceiling compute what the documents define. Both tables are learned on
  the other folds only. Nothing of the truth is in what Jev is sent.
- **Taxonomy.** 44 area and 22 point profiles spelled as in the standard's table; the
  four merged pairs of variants are the right ones; 1 917 tree points stand for 1 935
  trees.
- **Product statements** in DATA-SOURCES on SWISSIMAGE, swissALTI3D, swissSURFACE3D and
  the cantons' land cover match the official pages.

## What it leaves to decide

1. **The garden** (G1, G2, G12). The largest lever on the main result. Where geodienste
   delivers the land cover, «Gartenanlage» could name the garden the habitat map misses;
   wetland, rock and lakes should not count as green unasked. Both change the table and
   want a hypothesis of their own.
2. **«Anderes»** (G3): recorded as what it is, or not estimated.
3. **The trees** (B2, G6): counted on the ground counted, with the crown's size.
4. **Hypothesis 3, next round** (R1, R2): the cheap gains are in how the cells are
   weighted, not in the model.
5. **Before the batch**: the fair-use limits, an empty `cache/api`, and the list of
   EGRIDs.
