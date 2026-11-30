# Green Inventory — test: filling the unsurveyed parcels from public data

> [!CAUTION]
> **Experiment.** A first tool exists and has been tested against the survey: for a single
> parcel its estimates are typically off by half, and it says so
> ([results](docs/RESULTS.md)). Not for tendering or budgeting.
> Part of the [`green-inventory`](../README.md) repo.

## Goal

The green-space inventory of the main app covers **73 Standorte on 153 parcels**, surveyed
in the field. The federal real-estate portfolio holds about **1 500 parcels**. This test
asks how much of the missing inventory can be **estimated from public data alone**, without
a field survey, along two routes:

1. **Existing public layers** — official survey land cover, the Habitat Map of Switzerland
   and its tree and shrub layer — translated into the inventory's categories.
2. **A model on public aerial images** (SWISSIMAGE 10 cm) that learns the inventory's
   categories from the surveyed polygons and draws them for other parcels.

The surveyed Standorte serve twice: as training data and as the yardstick. Every estimate
is made for them first and compared with the survey, so each route comes with a measured
error before it is applied to a parcel nobody has surveyed.

The expected result is an estimate of quantities and draft polygons per parcel for a
surveyor to check — not a finished inventory. Why: [first findings](docs/research/FINDINGS.md).

## Ground rules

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

| Input | Source | Access |
|---|---|---|
| Surveyed polygons (training and yardstick) | [`maintenance_polygons.geojson`](../prototype-main/data/maintenance_polygons.geojson): 3 282 polygons, 40.5 ha | this repository |
| Aerial images | SWISSIMAGE 10 cm, RGB, 0.1 m | free download (STAC), WMS / WMTS |
| Parcels | Amtliche Vermessung | free API |
| Land cover | Amtliche Vermessung, Bodenbedeckung | free WFS (tested for Bern) |
| Habitats, trees and shrubs | Habitat Map of Switzerland v1.2 (WSL / BAFU) | free download, API |
| Heights | swissSURFACE3D Raster, swissALTI3D, 0.5 m | free download (STAC) |

Details, access paths and what was measured against the survey: [data sources](docs/research/DATA-SOURCES.md).

## Use

```bash
pip install -r requirements.txt
python src/estimate.py CH509835704608     # any EGRID
```

The tool looks the parcel up in the official survey, reads the habitat map's two layers
inside it, and translates them into the inventory's categories. It prints the estimate and
writes three files to `out/<EGRID>/`:

| File | Content |
|---|---|
| `estimate.json` | m² per category and number of trees, each with the typical error measured on the surveyed Standorte and a flag whether it passed the limits |
| `draft.geojson` | the parcel, its public polygons with the category the survey most often records on such ground, shrubs, trees (WGS 84) |
| `preview.png` | the same over the aerial image |

To learn the table again and repeat the test (the first needs the network; answers of the
public services are cached in `cache/`):

```bash
python src/calibrate.py     # surveyed parcels × public layers → model/translation.json
python src/evaluate.py      # each Standort left out in turn  → model/evaluation.json
```

## Status

| Step | State |
|---|---|
| Investigation: labels, public data, earlier projects | done, 30 November 2026 |
| Stage 1: estimate from public layers, from an EGRID | built and tested; the hypothesis does not hold for a single Standort ([results](docs/RESULTS.md)) |
| Stage 2: model on the aerial images for the mix inside the public «garden» | not started |
| Decisions: scope per parcel, classes, estimate or polygons | open, see [results](docs/RESULTS.md#what-follows) and [findings](docs/research/FINDINGS.md#open-decisions) |

## Layout

```
test-ml/
├── src/
│   ├── common.py        # paths, categories, API client with cache, public layers, grid
│   ├── calibrate.py     # learns the translation table on the surveyed parcels
│   ├── evaluate.py      # tests it: each Standort left out in turn
│   └── estimate.py      # the tool: EGRID → estimate, draft polygons, preview
├── model/               # translation table, per-parcel counts, evaluation
├── docs/
│   ├── PLAN.md          # hypothesis, flow chart, implementation
│   ├── RESULTS.md       # what the first run showed
│   └── research/        # findings, data sources, related projects
├── cache/               # answers of the public services (not in git)
└── out/                 # results per EGRID
```

## Documentation

- [docs/PLAN.md](docs/PLAN.md) — the hypothesis, how the tool works (flow chart), how it is built.
- [docs/RESULTS.md](docs/RESULTS.md) — the first run against the survey, and what follows from it.
- [docs/research/FINDINGS.md](docs/research/FINDINGS.md) — what the investigation found and what it proposes.
- [docs/research/DATA-SOURCES.md](docs/research/DATA-SOURCES.md) — the public data, how to get it, how it
  compares with the survey.
- [docs/research/RELATED-PROJECTS.md](docs/research/RELATED-PROJECTS.md) — earlier work at the Swiss
  Territorial Data Lab, at WSL and elsewhere.

Aerial images © swisstopo. Parcels and land cover: Amtliche Vermessung. Habitat map: WSL / BAFU.

## License

[MIT](../LICENSE)
