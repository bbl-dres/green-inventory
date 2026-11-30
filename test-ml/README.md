# Green Inventory — test: filling the unsurveyed parcels from public data

> [!CAUTION]
> **Experiment.** A tool exists and has been tested against the survey. Without further
> knowledge it estimates the green ground of a parcel — garden, lawn — typically to 14 %.
> That holds where the public map treats a site as settlement and so has the class
> «Garten»; where it treats one as open land — research stations, sites out of town — the
> same lawns are «Grünland», and the tool says so instead of counting them
> ([review](docs/research/EXPERT-REVIEW.md#geodata-and-domain)).
> The whole inventory comes to within a fifth once someone says whether the paved areas,
> the roofs, the forest and the farmland are maintained; that was tested with answers read
> from the survey itself, a best case, and it did not hold on parcels with far more forest
> or farmland than any surveyed one, which the tool flags ([results](docs/RESULTS-2.md)).
> Not for tendering or budgeting. Part of the [`green-inventory`](../README.md) repo.

## Goal

The green-space inventory of the main app covers **73 Standorte**, surveyed in the field;
136 parcels carry their elements. The federal real-estate portfolio holds about **1 500
parcels**. This test asks how much of the missing inventory can be **estimated from public
data alone**, without a field survey, along two routes:

1. **Existing public layers**, translated into the inventory's categories: the Habitat Map
   of Switzerland with its tree and shrub layer — which in settlements carries the
   official survey's land cover. Built and tested: stage 1.
2. **A model on public aerial images** (SWISSIMAGE 10 cm) that learns the inventory's
   categories from the surveyed polygons and draws them inside the frame the public layers
   give. Not started: stage 2.

The surveyed Standorte serve twice: as training data and as the yardstick. Every estimate
is made for them first and compared with the survey, so each route comes with a measured
error before it is applied to a parcel nobody has surveyed.

The expected result is an estimate of quantities and draft polygons per parcel for a
surveyor to check — not a finished inventory.

## Terms

| Term | Meaning |
|---|---|
| BBL, Bundesgärtnerei | The Federal Office for Buildings and Logistics manages the federal real estate; its nursery service, the Bundesgärtnerei, looks after the green spaces. The inventory records what it maintains. |
| Parcel, EGRID | **The unit of this test.** A parcel (Grundstück) of the Swiss cadastre (Amtliche Vermessung), which is its master system: one identifier everywhere — the EGRID, `CH` and twelve digits — and one outline. The tool takes an EGRID and estimates that parcel; its table is learned, its answers are read and its errors are measured per parcel. |
| Standort | The BBL's own grouping: the ground of one maintenance contract, defined by the Bundesgärtnerei. It can span several parcels or parts of them and has no identifier or outline outside the BBL. Here it has one role: the parcels of a Standort were surveyed together, so they are never split between learning and testing. In the data and the code: `site`. |
| Inventory, survey, element | The inventory holds what was surveyed in the field: areas (polygons) and points (trees, planters …). Each is an element; it belongs to a Standort and lies on a parcel. |
| Care profile (Pflegeprofil), category | Every surveyed area carries one of 44 care profiles; the BBL standard says how each is maintained. They fall in nine categories: Rasen, Wiesen, Rabatten, Hecken, Gehölzflächen, Beläge, Spezielle Bepflanzungsformen (roofs), Wasserflächen, Anderes. Stage 1 estimates categories ([taxonomy](docs/BBL-TARGET-TAXONOMY.md)). |
| Habitat map | The Habitat Map of Switzerland (Lebensraumkarte, WSL / BAFU), the public base. Two layers: the ground layer, one habitat type per polygon, and trees and shrubs (`woody` in the code). |
| Public class | What the two layers say about a spot: one of twelve ground groups (building, sealed, garden …) under open sky, a shrub or a tree crown. 36 classes. They are the **input** and speak the habitat map's language: «Garten» or «Versiegelt / Verkehr» in an output are such groups, never classes of the BBL standard. The **output** is in the BBL's categories and care profiles only. |
| Translation table | For every public class, the share of its ground the survey records as each category, or not at all. Learned on the surveyed parcels. |
| Kind of ground, answers | The survey covers the ground someone is responsible for maintaining. So every ground group has a kind: green (garden, lawn …) is always maintained, a river never; for paved ground, roofs, forest and farmland it differs from parcel to parcel and has to be said — a yes or no each, the answers. In the test they are read from the survey; the tool takes them on the command line, per EGRID. |
| Declared farm land, building right | Two public layers that bear on who maintains ground: what a farm declares it works (left out of the estimate; the farmland nobody declares is asked), and a registered right of someone else to build on a parcel (Baurecht; stated). |
| Leave-out test, unit | The parcels of each Standort are left out in turn, the table learned on the others, and the left-out ones estimated and compared with their survey. Standorte that share a parcel are left out together, as one unit: 79 parcels in 54 units. Hypothesis 1 is scored per unit, hypothesis 2 per unit and per parcel. |
| Naive estimate | What an estimate has to beat: no public layer, every parcel gets the same m² per category per m² of parcel. |
| Typical error | The sum of the absolute errors per unit over the surveyed sum: an area-weighted mean, not a bound. |
| LV95 | The Swiss coordinate system (EPSG:2056), in metres. All geometry in the code; the survey files and `draft.geojson` are WGS 84. |
| ERP | The federal real-estate system. Its export lists the parcels of the portfolio; ownership type 1 is federal ownership. |

The entities in full: the main app's [data model](../prototype-main/docs/DATAMODEL.md).
The terms of Swiss geodata, its coordinate systems, identifiers and services: the primer
in [DATA-SOURCES.md](docs/research/DATA-SOURCES.md).

## Ground rules

- **The target is the BBL standard.** Its categories and care profiles
  ([BBL-TARGET-TAXONOMY.md](docs/BBL-TARGET-TAXONOMY.md)) are what the test has to produce; a public class is
  worth what it maps to there.
- **Public data only.** Everything the test uses can be downloaded or queried by anyone.
- **Plain orthophotos, three colour bands.** SWISSIMAGE RS, the product with a
  near-infrared band, is not used: it is no public download, has to be ordered from
  swisstopo and is delivered on a hard drive. From the 2026 flights the public product
  carries the near-infrared band itself, but only where that flight has taken place
  (today 1 of the 72 surveyed Standorte), so the test uses red, green and blue everywhere.
- **Parcels from the official survey**, through the federal API
  (`ch.swisstopo-vd.stand-oerebkataster`).
- **Nothing internal in the repository.** The list of portfolio parcels comes from the ERP
  export, which stays outside the repository as it does for the main app.

## Inputs

| Input | Source | Access | In stage 1 |
|---|---|---|---|
| Surveyed polygons and trees (training and yardstick) | [`prototype-main/data`](../prototype-main/data): 3 282 polygons, 40.5 ha; points; parcels; care profiles | this repository | used |
| Parcels | Amtliche Vermessung | free API | used |
| Habitats, trees and shrubs | Habitat Map of Switzerland v1.2 (WSL / BAFU) | free API, download | used: the base |
| Land cover | Amtliche Vermessung, Bodenbedeckung | free WFS, not for every canton | compared as a base |
| Declared farm use | Landwirtschaftliche Nutzungsflächen (cantons / BLW) | free API | used since hypothesis 2: left out |
| Building rights | Amtliche Vermessung, objects of the parcel layer | free API | stated per parcel |
| Aerial images | SWISSIMAGE 10 cm, RGB, 0.1 m | free download (STAC), WMS / WMTS | backdrop of the preview; an input of hypothesis 3 |
| Heights | swissSURFACE3D Raster, swissALTI3D, 0.5 m | free download (STAC) | an input of hypothesis 3 |

Details, access paths, class lists and how each class maps to the BBL standard:
[data sources](docs/research/DATA-SOURCES.md).

## Requirements

**Python** 3.10 or newer; developed and run with 3.14.

**Libraries**, all from PyPI (`pip install -r requirements.txt`). No system packages are
needed: the wheels of shapely, rasterio and pyproj bring GEOS, GDAL and PROJ with them.

| Library | What it is used for | Run with |
|---|---|---|
| numpy | all arithmetic: the table, the grids | 2.4 |
| shapely (2.0 or newer) | geometry: parcels, public polygons, clipping | 2.1 |
| rasterio (1.3 or newer) | burning polygons into the grid; reading the height models | 1.5 |
| pyproj (3.4 or newer) | Swiss coordinates (LV95) to and from WGS 84 | 3.7 |
| requests | the public services | 2.34 |
| Pillow | the previews and pictures | 12.2 |
| scipy | hypothesis 3 only: the features per cell | 1.17 |
| scikit-learn | hypothesis 3 only: the random forest. Its forests differ from version to version: the one used is stored with the result | 1.9 |
| pytest | the tests | 9.1 |
| ruff | formatter and linter | 0.17 |

**Public services** — the network, but no key and no account. Every answer is kept in
`cache/`, so each is asked once.

| Service | What comes from it | Needed by |
|---|---|---|
| `api3.geo.admin.ch` | parcels, the habitat map's two layers, declared farm use, building rights, addresses | everything |
| `wms.geo.admin.ch` | the aerial image (SWISSIMAGE) | previews, hypothesis 3 |
| `data.geo.admin.ch` | surface and terrain heights | hypothesis 3 |
| `geodienste.ch` | the official land cover | `compare_bases.py`, hypothesis 3 |

**The survey** in [`../prototype-main/data`](../prototype-main/data) of this repository:
for learning and testing. Estimating a parcel needs only the files in `model/`.

**Optional:** a key of TypeSafe in the environment variable `TYPESAFE_API_KEY`, for
`evaluate_profiles_jev.py` alone — a paid service, about half a dollar for the survey.

**Machine:** any laptop for the tool (a parcel takes 0.1 s once its answers are kept). The
second test of hypothesis 3 grows forests of 6.5 GB: about 7 GB of memory, and 25 minutes
on 16 cores.

## Use

Run everything from this folder:

```bash
pip install -r requirements.txt
python src/estimate.py CH838380456807                            # any EGRID; this one: Château de Prangins
python src/estimate.py CH838380456807 --maintained paved roofs   # … where paved areas and roofs are maintained too
python src/estimate.py CH838380456807 --no-preview               # without the aerial image
python src/estimate.py CH838380456807 CH385599917023 --out runs  # several parcels in one go, into another folder
```

The tool looks the parcel up in the official survey, reads the habitat map's two layers
on it, and translates them into the inventory's categories. A survey records the ground
someone maintains: the green ground is counted in any case, ground a farm declares is
left out, and paved ground, roofs, forest and the farmland no farm declares are counted
where `--maintained` names them (any of `paved`, `roofs`, `forest`, `farmland`). Untold,
the tool leaves them out of the total and states what each would add. One EGRID in, the
estimate of that parcel out. The parcel of the cadastre is the only geometry it works on;
the maintenance perimeter of a Standort is not an input. Where a parcel holds more of a
kind of ground than any surveyed parcel had maintained, the estimate says so and is not
marked reliable. It needs the network for a parcel it has not seen. It prints the
estimate and writes three files to `out/<EGRID>/` — or to `<DIR>/<EGRID>/` with `--out
DIR`, which leaves the examples of this repository as they are. Given several EGRIDs it
estimates one after the other, goes on after one that fails, and lists those at the end:

| File | Content |
|---|---|
| `estimate.json` | m² per category and per care profile for the ground counted as maintained, and the number of trees of the whole parcel; per kind of ground what a survey records on it where it is maintained; with each the typical error measured on the surveyed Standorte, the range the surveyed value lay in, and whether it passed the limits. For a surveyed parcel also what the survey recorded; its estimate is then made with a table learned without its Standort, the answers read from its survey |
| `draft.geojson` | the parcel, its public polygons with the shares the survey records on such ground where it is maintained as shares per category and per care profile (one category is named only from a share of one half) and whether the estimate counts them (not where a farm declares most of the polygon), declared farm land, building rights, shrubs, trees — WGS 84, every polygon valid |
| `preview.jpg` | the same, filled, over the aerial image, with a legend |

**Examples.** [`out/`](out/README.md) holds the results for eleven real sites of the BBL —
parliament building, historic gardens, office campuses, a research farm, sports grounds;
Bern, Zürich, the Jura, Vaud, Ticino — six of them surveyed, so that estimate and survey
stand side by side.

The other scripts repeat the learning and the tests, in this order:

```bash
python src/calibrate.py        # surveyed parcels × public layers  → model/crosstabs.json, translation.json
python src/evaluate.py         # each Standort left out in turn    → model/evaluation.json
python src/evaluate_responsibility.py   # the same, told what is maintained → model/evaluation_responsibility.json
python src/compare_bases.py    # habitat map against land cover    → model/base_comparison.json
python src/holdout.py          # Standorte never seen (Vaud)       → model/holdout.json
python src/examples.py         # the example sites, by address     → out/
python src/profile_features.py   # image, height, public layers and public polygons per cell of surveyed ground → cache/
python src/evaluate_profiles.py  # hypothesis 3: the care profile from them → model/evaluation_profiles.json
python src/evaluate_profiles_jev.py   # the same asked of a vision-language model → model/evaluation_profiles_jev.json
python src/profile_figures.py   # benchmark and every method, one picture per parcel → docs/images/
python -m pytest tests         # the tests: offline, some seconds
```

| Generated file | Content |
|---|---|
| `model/crosstabs.json` | for each learning parcel — a surveyed federal parcel the table is learned on — the m² of every public class recorded as every category, its Standorte, its trees, the year of its survey; the same counts for the part a farm declares and the part under a building right. Also the federal parcels without any element. The input of both evaluations |
| `model/translation.json` | the translation table: those counts summed, as m² and as shares — every kind of ground at its average (hypothesis 1), and where it is maintained (hypothesis 2: what `estimate.py` multiplies by) — and the surveyed trees per public tree crown |
| `model/evaluation.json` | the leave-out test of hypothesis 1: errors per category and for trees, the figures per unit, how firm the scores are. `estimate.py` takes the errors of the tree count from it |
| `model/evaluation_responsibility.json` | the leave-out test of hypothesis 2: the errors with and without the answers, per kind of ground, by region and period, declared farm use, building rights. `estimate.py` copies its errors into every estimate |
| `model/base_comparison.json`, `model/holdout.json` | the two side analyses |
| `model/evaluation_profiles.json` | the test of hypothesis 3: the share of the area in its right care profile with the surveyed outline, with the polygons of the habitat map and of the land cover, and cell by cell; per profile, per source of information, per year of survey |
| `model/evaluation_profiles_jev.json` | the same areas asked of Jev: its scores, per profile, the tokens and the cost |
| `docs/images/profiles-<EGRID>.jpg` | nine surveyed parcels: aerial image, the survey as benchmark, and what each method makes of the ground |
| `out/` | the examples; `examples.py` also writes `out/README.md` |

Never edit a generated file: change the script and run it again.

The two evaluations and the tests need neither network nor survey. `calibrate.py`,
`compare_bases.py` and `holdout.py` read the survey from `../prototype-main/data` and the
public services. Their answers are kept in `cache/` and never expire: with a filled cache
`calibrate.py` runs in under a minute, from nothing it takes a few minutes. Delete the
folder to fetch everything again, for instance after a new version of the habitat map —
or before a batch: «no such parcel» is kept like any other answer. Every file is written
whole or not at all, so an interrupted run leaves nothing half-written behind.

The scripts of hypothesis 3 need the survey, the network on their first run and
scikit-learn. `profile_features.py` fetches image and height for 282 tiles of 100 m and
keeps them and what it derives in `cache/`; `evaluate_profiles.py` then runs offline in
some minutes. `evaluate_profiles_jev.py` asks a paid service once per surveyed area and
keeps every answer in `cache/jev`: it reads its key from the environment variable
`TYPESAFE_API_KEY` and nowhere else, stops at a budget set in the script, and sends the
image of the area, four figures and the list of profiles — no parcel, address or name.
Once every answer is in the cache it runs without a key. What these scripts keep is valid
for one survey: a kept file made for another version of the survey is computed again, and
the paid answers are refused rather than set beside other areas.

## Status

| Step | State |
|---|---|
| Investigation: labels, public data, earlier projects | done, 30 November 2026 |
| Stage 1: estimate from public layers, from an EGRID | built, tested, reviewed. The hypothesis does not hold for a single Standort: typical error 52 % for the inventory area, 54 % for trees ([results](docs/RESULTS.md)) |
| Stage 1b: which public base | habitat map in groups (53 %) before official land cover (67 %); neither divides the garden ([results](docs/RESULTS.md#which-public-base)) |
| Stage 1d: hypothesis 2 — what the ground is, and who is responsible for it | built and tested. Told whether paved areas, roofs, forest and farmland are maintained, the inventory area comes to 20 % and the vegetated ground to 30 %, both within the limits; paved ground and roofs miss theirs at 45 % (per parcel: 21 %, 28 %, 50 %). The green ground alone, without any answer: 14 %. Ground a farm declares or under a building right is almost never in the survey. On three Standorte never used the result did not hold: 55 %, from parcels with far more forest and farmland than any surveyed one; the tool flags such estimates ([results](docs/RESULTS-2.md)) |
| Profile level: the 44 care profiles of the BBL standard | in the output, with the measured error. Per parcel it does not work: 35 of 39 profiles are worse than estimating nothing; only Wald is found. Summed over many parcels the large profiles are within − 20 to + 2 % ([results](docs/RESULTS-2.md#per-care-profile)) |
| Stage 2a: hypothesis 3 — the care profile from the aerial image, the height and the shape | tested, not met. With the surveyed outline given, 34 % of the area gets its right profile (table 30 %, limit 60 %); cell by cell 44 % per parcel (table 43 %). With the polygons of the habitat map 28 %, of the official land cover 29 %. A vision-language model shown each area, untrained (Jev): 22 %; its answers given to the forest: 37 %. Forest and green roofs are recognised, as the table recognises them; lawns and meadows are not told apart by any method. Figures after the expert review, which found the first ones too favourable ([results](docs/RESULTS-3.md), [pictures](docs/RESULTS-3.md#nine-parcels-as-pictures)) |
| Reviews | code: findings fixed or listed as open ([review](docs/reviews/2026-11-30-code-review.md)); method: the main result confirmed, two statements corrected; its main point — scope before stage 2 — taken up by hypothesis 2, other findings open ([review](docs/reviews/2026-11-30-method-review.md), [summary](docs/RESULTS.md#after-the-method-review)); expert review of everything after hypothesis 3 — bugs, method, performance, geodata: hypotheses 1 and 2 confirmed value for value, hypothesis 3 corrected, the tool's flags and caches fixed, and one finding that changes how the main result reads: the class «Garten» exists only where the habitat map treats a site as settlement ([review](docs/research/EXPERT-REVIEW.md)) |
| More labels: green-space registers of Zürich and Luzern | investigated, not used: 1 086 ha in care profiles of the same family, 97 % and 99.5 % of it within the BBL categories, outlines that fit the aerial image ([data sources](docs/research/DATA-SOURCES.md#city-registers-zürich-and-luzern)) |
| Stage 1c: how exact the edges of the public base are | not started |
| Stage 2: model on the aerial images, for the mix inside the green ground | not started |
| Stage 3: draft polygons in the schema of the main app | not started |
| Decisions: how to get the answers per EGRID, shares or a rule for parcels beyond what the table has seen, a blind test, building rights left out | open, see [results](docs/RESULTS-2.md#what-follows) |

What each stage is: [plan](docs/PLAN.md#stages).

## Layout

```
test-ml/
├── src/
│   ├── config.py          # folders, addresses of the public services, sizes of the method
│   ├── table.py           # the vocabulary: categories, public classes, kinds of ground; the arithmetic of the table (numpy only)
│   ├── geoadmin.py        # federal API: parcel by EGRID or at an address, features of a layer on a parcel; the cache
│   ├── layers.py          # the public layers of a parcel on the grid: habitat map, declared farm land, building rights
│   ├── survey.py          # the surveyed inventory, in Swiss coordinates and on the grid
│   ├── calibrate.py       # 1. learns the translation table on the surveyed parcels
│   ├── evaluate.py        # 2. tests it: each Standort left out in turn (hypothesis 1)
│   ├── evaluate_responsibility.py   # 2. the same, told which kinds of ground are maintained (hypothesis 2)
│   ├── estimate.py        # 3. the tool: EGRID → estimate, draft polygons, preview
│   ├── examples.py        # the examples in out/: real BBL sites, located by address
│   ├── imagery.py         # aerial image (10 cm) and height above ground (0.5 m) for a rectangle
│   ├── profile_features.py   # hypothesis 3: what image, height and public layers say per cell of surveyed ground
│   ├── evaluate_profiles.py  # hypothesis 3: the care profile from them — surveyed outline, public polygons, cell by cell
│   ├── evaluate_profiles_jev.py   # hypothesis 3: the same areas asked of a vision-language model (needs a key)
│   ├── profile_figures.py    # hypothesis 3: per parcel, the survey as benchmark beside every method
│   ├── compare_bases.py   # side analysis: the same test with other public classes
│   ├── landcover.py       # the official survey's land cover (WFS), for compare_bases.py
│   └── holdout.py         # side analysis: the test on Standorte the table has never seen
├── tests/                 # offline: by module (the side analyses share a file), and the links of the documents
├── model/                 # generated: translation table, counts per parcel, evaluations
├── out/                   # generated: the examples, one folder per EGRID
├── docs/                  # see Documentation
└── cache/                 # answers of the public services (not in git)
```

To read the code, start with the docstring of `table.py`, then follow the three numbered
scripts. Where to change what:

| To change | Edit |
|---|---|
| a size of the method (grid cell, weight of the average), a limit of the requests (tile, tries, longest wait), a service or layer | `src/config.py` |
| how the habitat types are grouped | `ground_group` in `src/table.py`, and the list of labels in `tests/test_table.py`; then run `calibrate.py` and `evaluate.py` again. A stored table whose classes differ from the code is refused |
| the limits of the hypotheses | `LIMIT_SUM`, `LIMIT_TYPICAL` in `src/evaluate.py`; they are set in [PLAN.md](docs/PLAN.md#hypothesis) |
| which ground group is which kind of ground; from what share recorded a kind counts as maintained | `KIND_OF_GROUP` in `src/table.py`; `ANSWER_THRESHOLD` in `src/config.py`; then run `calibrate.py` and both evaluations again |
| what `estimate.json`, `draft.geojson` or the preview hold | `src/estimate.py`; then `examples.py` |
| the example sites, the text of `out/README.md` | `SITES`, `INTRO` in `src/examples.py` |

After a change that is not meant to alter the method, `python -m pytest tests` must pass
— it also checks every link between the documents — and `python src/evaluate.py` and
`python src/evaluate_responsibility.py` must write the same files as before
(`git diff model`). Before a commit: `python -m ruff format src tests` (120 characters a
line, set in `pyproject.toml`) and `python -m ruff check src tests`, which must find
nothing — it has found tests that never ran.

## Documentation

In reading order:

1. [docs/PLAN.md](docs/PLAN.md) — the two hypotheses and their limits, how the tool works
   (flow chart), the stages.
2. [docs/RESULTS.md](docs/RESULTS.md) — hypothesis 1: the tests against the survey, which
   public base, what follows. [docs/RESULTS-2.md](docs/RESULTS-2.md) — hypothesis 2: the
   same test, told which kinds of ground are maintained. [docs/RESULTS-3.md](docs/RESULTS-3.md)
   — hypothesis 3: the care profile from the aerial image.
3. [docs/reviews/](docs/reviews/) — the
   [code review](docs/reviews/2026-11-30-code-review.md): findings, fixed and open; the
   [method review](docs/reviews/2026-11-30-method-review.md): what the results allow to
   conclude.
4. [docs/BBL-TARGET-TAXONOMY.md](docs/BBL-TARGET-TAXONOMY.md) — the target taxonomy: nine
   categories, 44 care profiles, what tells them apart.
5. [docs/research/](docs/research/) — [FINDINGS.md](docs/research/FINDINGS.md), the first
   investigation, before any code; [DATA-SOURCES.md](docs/research/DATA-SOURCES.md), the
   public data, how to get it, its classes and their mapping to the BBL standard;
   [RELATED-PROJECTS.md](docs/research/RELATED-PROJECTS.md), earlier work at the Swiss
   Territorial Data Lab, at WSL and elsewhere.
6. [docs/reference/](docs/reference/) — BBL, *Standard Grünflächenunterhalt*, 10 February
   2025: the PDF with its pictures and a Markdown version of the text.

Aerial images © swisstopo. Parcels and land cover: Amtliche Vermessung. Habitat map: WSL / BAFU.

## License

[MIT](../LICENSE)
