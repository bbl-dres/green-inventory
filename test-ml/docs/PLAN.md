# Hypothesis and plan

What the tool in this folder is meant to show, how it works, and how it is built. Written
on 30 November 2026, before the first run. Background: [research/FINDINGS.md](research/FINDINGS.md).

## Hypothesis

> For a parcel of the federal portfolio, the quantities a field survey would record — m²
> per category and the number of trees — can be estimated from two public layers alone,
> with a translation table learned on the parcels that have been surveyed.

The two layers are the ground layer and the tree and shrub layer of the Habitat Map of
Switzerland v1.2. The table says, for each kind of public ground («garden under no crown»,
«sealed», «building» …), which share of it the survey records as Rasen, Wiesen, Beläge and
so on — and which share it does not record at all.

**Why it might hold.** The public layers already separate buildings, sealed ground, garden
and forest, and they find three quarters of the surveyed trees.

**Why it might not.** Half of the surveyed polygons lie in one public class, «Garten». The
table can only give that class the average mix of the surveyed parcels, so a parcel that
is all meadow and one that is all beds get the same estimate. And no public layer says
what the Bundesgärtnerei looks after: only a third of a surveyed parcel is in the
inventory.

**How it is judged.** Every surveyed Standort is left out in turn, the table is learned on
the others, and the estimate for the left-out Standort is compared with its survey.
Proposed before the run, to be confirmed:

| | The hypothesis holds if … |
|---|---|
| 1 | the estimate is closer to the survey than a naive one that ignores the public layers and gives every parcel the same share per m², for the inventory area in total and for grass, paved and woody ground |
| 2 | summed over all left-out Standorte, the total inventory area is within ± 20 % |
| 3 | for a single Standort the typical error of the total is below 40 % |
| 4 | the same two limits hold for the number of trees |

A category that fails is a category the public layers cannot fill; that is where a model
on the aerial images has to take over (stage 2).

## How it works

Input: an EGRID. Output: estimated quantities, and the public polygons of the parcel as a
draft. The chart shows the data sources at the top, the learning that is done once on the
surveyed parcels, and the estimate that is made for each EGRID.

```mermaid
flowchart TD
    subgraph SRC["Data sources"]
        direction LR
        S1[("Official survey: parcels<br/>ch.swisstopo-vd.stand-oerebkataster")]
        S2[("Habitat map: ground layer<br/>ch.bafu.lebensraumkarte-schweiz")]
        S3[("Habitat map: trees and shrubs<br/>ch.bafu.lebensraumkarte-schweiz_gehoelze")]
        S4[("Surveyed inventory<br/>prototype-main/data")]
        S5[("Aerial image SWISSIMAGE<br/>wms.geo.admin.ch")]
    end

    subgraph LEARN["Learning: once, on the surveyed parcels"]
        L1["Select the surveyed parcels<br/>in federal ownership"]
        L2["Lay public classes and surveyed<br/>categories on the same 0.25 m grid"]
        L3["Count the cells:<br/>public class by surveyed category"]
        L4[/"Translation table<br/>model/translation.json"/]
        L5["Leave each Standort out in turn,<br/>estimate it, compare with its survey"]
        L6[/"Typical error per category<br/>model/evaluation.json"/]
        L1 --> L2 --> L3 --> L4
        L3 --> L5 --> L6
    end

    subgraph EST["Estimating: for each EGRID"]
        IN(["Input: EGRID"])
        D1{"Parcel found?"}
        X1(["Stop: no such parcel"])
        E1["Parcel outline in LV95"]
        E2["Fetch both habitat layers in the bounding box:<br/>tiles of 120 m, pages of 200, cached"]
        E3["Clip the features to the parcel"]
        E4["Grid of 0.25 m: ground group<br/>by open, shrub or tree crown"]
        E5["m² per public class,<br/>number of public trees"]
        E6["Translate: m² by share per category,<br/>trees by ratio"]
        D2{"Did the category pass<br/>the evaluation?"}
        O1[/"Estimate with its typical error"/]
        O2[/"Estimate marked unreliable:<br/>left to stage 2 or a survey"/]
        O3[/"draft.geojson: the parcel's public<br/>polygons, shrubs and trees"/]
        O4[/"preview.png"/]
        IN --> D1
        D1 -- no --> X1
        D1 -- yes --> E1 --> E2 --> E3 --> E4 --> E5 --> E6 --> D2
        D2 -- yes --> O1
        D2 -- no --> O2
        E3 --> O3 --> O4
    end

    S1 --> L1
    S4 --> L1
    S2 --> L2
    S3 --> L2
    S1 --> D1
    S2 --> E2
    S3 --> E2
    S5 --> O4
    L4 --> E6
    L6 --> D2
```

Cylinders are data sources, slanted boxes are files the tool writes, diamonds are
decisions. A category passes the evaluation when it meets the limits set under «How it is
judged»: better than the naive estimate, within ± 20 % in sum, typical error below 40 %.

1. **Parcel.** `find` by EGRID returns the outline in Swiss coordinates, also in canton
   Vaud.
2. **Public layers.** `identify` over the parcel's bounding box, in tiles of 120 m and
   pages of 200 features; answers are cached on disk.
3. **Public classes.** The habitat types are grouped (building, green roof, sealed,
   garden, lawn, grassland, cropland, forest, shrub and herb, water, other) and crossed
   with what the tree and shrub layer has above them.
4. **Translation.** `m² of category k = Σ over public classes (m² of the class × its share of k)`.
   Trees: public trees × the ratio found on the surveyed parcels.

**Learning the table** (`calibrate.py`). For every surveyed parcel the same grid is laid
over the public classes and over the surveyed polygons, and the cells are counted: so many
m² of «garden, open» are Rasen, so many Wiesen, so many nothing. Summed over all parcels
this is the table. Used are the parcels the federal government owns (ERP ownership type 1)
that carry at least one element — 96 owned parcels are in the data set, 76 of them with
polygons. A parcel without any element counts as not surveyed, not as empty.

## Implementation

| File | Job |
|---|---|
| `src/common.py` | paths, categories, grouping of the public classes, API client with cache, public layers of a parcel, the grid |
| `src/calibrate.py` | counts public class against surveyed category on every surveyed parcel; writes `model/crosstabs.json` and `model/translation.json` |
| `src/evaluate.py` | leaves each Standort out in turn; compares naive, ground layer only, ground layer with trees and shrubs; writes `model/evaluation.json` |
| `src/estimate.py` | the tool: `python src/estimate.py <EGRID>` writes `out/<EGRID>/estimate.json`, `draft.geojson`, `preview.png` |

Python 3 with `requests`, `shapely`, `pyproj`, `numpy`, `rasterio` and `Pillow`. No
training hardware is needed for this stage.

## Stages

| Stage | What | State |
|---|---|---|
| 1 | Public layers and translation table, from an EGRID | built and tested on 30 November 2026: [RESULTS.md](RESULTS.md) |
| 2 | A model on the aerial images (SWISSIMAGE 10 cm, RGB) that divides the public «garden» into the inventory's categories; replaces the average mix of step 4 inside that class | not started |
| 3 | Draft polygons in the schema of the main app, for a surveyor to correct | not started |

## What stage 1 leaves out

- **Polygons inside the garden.** The draft carries the public polygons with their likely
  category; it does not draw lawn against bed.
- **Scope.** The estimate is what a survey would *typically* record on such ground, not
  what the Bundesgärtnerei maintains on this parcel.
- **Profiles and Pflegeklasse.** Categories only.
- **Currency.** The habitat map is a state of 2025; the survey dates run from 2013 to 2025.
