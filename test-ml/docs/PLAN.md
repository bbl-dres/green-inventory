# Hypothesis and plan

What the tool in this folder is meant to show and how it works. The hypothesis and its
limits were written on 30 November 2026 before the first run and have not been changed
since. The description of the tool was updated after the run and the
[code review](reviews/2026-11-30-code-review.md). Terms: [README](../README.md#terms);
background: [research/FINDINGS.md](research/FINDINGS.md); the target classes:
[BBL-TARGET-TAXONOMY.md](BBL-TARGET-TAXONOMY.md); the outcome: [RESULTS.md](RESULTS.md).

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
        L3b[/"Counts per parcel<br/>model/crosstabs.json"/]
        L4[/"Translation table<br/>model/translation.json"/]
        L5["Leave each Standort out in turn,<br/>estimate it, compare with its survey"]
        L6[/"Error per category<br/>model/evaluation.json"/]
        L1 --> L2 --> L3 --> L3b
        L3b --> L4
        L3b --> L5 --> L6
    end

    subgraph EST["Estimating: for each EGRID"]
        IN(["Input: EGRID"])
        D1{"Parcel found,<br/>not larger than 2.5 km?"}
        X1(["Stop: no such parcel,<br/>or too large"])
        E1["Parcel outline in LV95"]
        E2["Fetch both habitat layers on the parcel:<br/>squares of at most 120 m, pages of 200, cached"]
        E3["Clip to the parcel; recover the ground<br/>the service delivers without geometry"]
        D3{"Ground layer covers<br/>half of the parcel?"}
        X2(["Stop: no public data"])
        E4["Grid of 0.25 m: ground group<br/>by open, shrub or tree crown"]
        E5["m² per public class,<br/>number of public trees"]
        E6["Translate: m² by share per category,<br/>trees by ratio"]
        D2{"Did the category pass<br/>the evaluation?"}
        O1["Figure marked reliable"]
        O2["Figure marked unreliable:<br/>left to stage 2 or a survey"]
        O5[/"estimate.json"/]
        O3[/"draft.geojson: the parcel's public<br/>polygons, shrubs and trees"/]
        O4[/"preview.jpg"/]
        IN --> D1
        D1 -- no --> X1
        D1 -- yes --> E1 --> E2 --> E3 --> E4 --> D3
        D3 -- no --> X2
        D3 -- yes --> E5 --> E6 --> D2
        D2 -- yes --> O1 --> O5
        D2 -- no --> O2 --> O5
        E3 --> O3
        E3 --> O4
    end

    S4 --> L1
    S1 --> L2
    S2 --> L2
    S3 --> L2
    S1 --> D1
    S2 --> E2
    S3 --> E2
    S5 --> O4
    L4 --> E6
    L4 --> O3
    L6 --> D2
```

Cylinders are data sources, slanted boxes are files the tool writes, diamonds are
decisions. A category passes the evaluation when it meets the limits set under «How it is
judged»: better than the naive estimate, within ± 20 % in sum, typical error below 40 %.
The draft carries the table's shares on each public polygon. Not drawn: a surveyed
parcel is estimated with a table learned again without its Standort, from the counts per
parcel, so that estimate and survey can be compared.

1. **Parcel.** `find` by EGRID returns the outline in Swiss coordinates, also in canton
   Vaud.
2. **Public layers.** `identify` over the parcel's bounding box, in squares of at most
   120 m and pages of 200 features; answers are cached on disk. The service delivers the
   largest polygons — the road surface of a whole town, a river — without geometry; what
   they cover on the parcel is the part no other polygon covers, and it is looked up at a
   point inside.
3. **Public classes.** The habitat types are put in twelve groups (building, green roof,
   sealed, garden, lawn, grassland, cropland, forest, shrub and herb, standing water,
   river, other) and crossed with what the tree and shrub layer has above them: 36
   classes. The groups follow what the survey does with the ground, not the typology.
4. **Translation.** `m² of category k = Σ over public classes (m² of the class × its share of k)`.
   A class seen on little ground leans on its group, and the group on the whole, as if
   500 m² of that average had been added. Trees: public tree crowns × the ratio found on
   the surveyed parcels.

**Learning the table** (`calibrate.py`). For every surveyed parcel the same grid is laid
over the public classes and over the surveyed polygons, and the cells are counted: so many
m² of «garden, open» are Rasen, so many Wiesen, so many nothing. Summed over all parcels
this is the table. Used are the parcels the federal government owns (ERP ownership type 1)
that carry at least one surveyed element: 79 of the 96 owned parcels in the data set. A
parcel without any element counts as not surveyed, not as empty.

## Implementation

Python scripts in `src/`, one module per job, with tests in `tests/`. The
[README](../README.md#layout) lists them and says [how to run them](../README.md#use) and
what each file they write holds. No training hardware is needed for this stage.

## Stages

| Stage | What |
|---|---|
| 1 | Public layers and translation table, from an EGRID |
| 1b | Which public base — habitat map or official land cover; a hold-out in another region |
| 1c | How exact are the edges of the public base? On the surveyed Standorte, by the distance between public and surveyed edges; on unsurveyed parcels, by eye on the aerial image |
| 2 | A model on the aerial images (SWISSIMAGE 10 cm, RGB) that works *inside* the frame of the public layers: it divides the public «garden» into the categories of the BBL standard and finds the garden paths. Learned on the surveyed polygons; the public layers may serve as coarse labels to prepare it |
| 3 | Draft polygons in the schema of the main app, by profile where a rule gives it (size, height), for a surveyor to correct |

Where each stage stands: [README](../README.md#status); the outcome so far:
[RESULTS.md](RESULTS.md).

**Two notes on stage 2, added after stage 1.** The method review shows that dividing the
garden cannot repair the total, which fails on scope: what is maintained has to be settled
first ([RESULTS.md](RESULTS.md#after-the-method-review)). And the federal survey is not
the only source of labels: the cities of Zürich and Luzern publish their green-space
registers, in care profiles of the same family
([DATA-SOURCES.md](research/DATA-SOURCES.md#city-registers-zürich-and-luzern)).

**Samples.** The test of stage 1 is not a sample: it uses every surveyed polygon on a
federal parcel. What limits it is the number of independent Standorte — 60, in 54 units —
and that most lie in and around Bern. More surveyed ground on the same Standorte would
not sharpen it; Standorte elsewhere would. For stage 1c, which needs a person looking at
images, the sample should be both: drawn at random within each public class, so that the
rates are unbiased, and a second set chosen for difficulty (shadow, building edges,
garden paths), which is for understanding and must not enter the rates.

## What stage 1 leaves out

- **Polygons inside the garden.** The draft carries the public polygons with the shares
  the survey records on such ground; it does not draw lawn against bed.
- **Scope.** The estimate is what a survey would *typically* record on such ground, not
  what the Bundesgärtnerei maintains on this parcel.
- **Profiles and Pflegeklasse** (the maintenance class of a Standort). Categories only.
- **Currency.** The habitat map is a state of 2025; the survey dates run from 2013 to 2025.
