# Results of stage 1 — 30 November 2026

The first run of the tool described in [PLAN.md](PLAN.md): an estimate of the inventory of
a parcel from two public layers and a translation table learned on the surveyed parcels.
The figures are those after the [code review](reviews/2026-11-30-code-review.md), which
corrected the retrieval of the public layers and made the test stricter. A
[method review](reviews/2026-11-30-method-review.md) has examined them since: what it
corrected here and what it leaves open is [at the end](#after-the-method-review). What
this test showed to be missing — who maintains which ground — is the subject of a second
hypothesis: [RESULTS-2.md](RESULTS-2.md). Terms: [README](../README.md#terms).

**In short.** The hypothesis does not hold for a single Standort: the estimate of the
inventory area is typically off by half. Two things cause it. No public layer says which
ground is in the inventory at all — that decides the total — and within that ground the
mix of categories differs from place to place. The public layers do help: they explain
the farmland and forest that carry no inventory. But on
ordinary built-up parcels they improve on a naive estimate only a little. The tool works
from an EGRID and marks every figure with the error measured here; today it marks all of
them unreliable.

## What was run

- **Learned on** 79 parcels in federal ownership with at least one surveyed element, on 60
  Standorte: 101.9 ha of parcel, of which 30.6 ha are in the inventory. None of them in
  canton Vaud, which has no parcels in the data set.
- **Public layers** read from the federal API on 30 November 2026: Habitat Map of
  Switzerland v1.2, ground layer and trees and shrubs.
- **Test:** each Standort left out in turn, the table learned on the others, the left-out
  one estimated and compared with its survey. Standorte that share a parcel are left out
  together, which gives 54 units (`python -m greeninv.evaluate.leave_out`, stored in
  `model/evaluation.json`).

## Against the limits of the plan

| | Limit | Result | |
|---|---|---|---|
| 1 | closer than the naive estimate | inventory total 52 % against 93 %; grass 50 % against 91 %; woody 87 % against 124 %; paved 100 % against 122 % | met, but see «How firm» |
| 2 | sum over everything within ± 20 % | + 3 % | met, but a weak test |
| 3 | typical error for one Standort below 40 % | 52 % | **not met** |
| 4 | the same for the number of trees | sum + 1 %, typical 54 % | **not met** |

Limit 2 turned out to be a weak test: the naive estimate meets it too (+ 11 %). A table
learned on all but one unit reproduces the sum of all almost by construction. It says
that the table is not biased *for parcels like the surveyed ones* — nothing more.

## The figures

«Typical» is the sum of the absolute errors per unit over the surveyed sum: an
area-weighted mean, not a bound. «Sum» is the error of the total. «Mix only» gives every
unit its surveyed total and lets the estimate decide only the mix within it. «Range» is
where the surveyed value lay, as a multiple of the estimate, in the middle half of the
units.

| | Surveyed | Naive: typical | Ground layer: typical | With trees and shrubs: typical | sum | Mix only | Range |
|---|---|---|---|---|---|---|---|
| Inventory total | 30.61 ha | 93 % | 54 % | **52 %** | + 3 % | – | 0.56–1.40 |
| Grass (Rasen + Wiesen) | 13.47 ha | 91 % | 52 % | 50 % | + 2 % | 48 % | 0.00–1.20 |
| Woody (Hecken + Gehölzflächen) | 5.39 ha | 124 % | 93 % | 87 % | + 3 % | 67 % | 0.41–2.47 |
| Rasen | 3.41 ha | 125 % | 93 % | 90 % | + 1 % | 93 % | 0.00–0.95 |
| Wiesen | 10.06 ha | 101 % | 76 % | 74 % | + 2 % | 69 % | 0.00–1.07 |
| Rabatten | 1.67 ha | 128 % | 87 % | 86 % | + 1 % | 87 % | 0.04–2.10 |
| Hecken | 1.31 ha | 112 % | 82 % | 80 % | + 2 % | 79 % | 0.00–1.05 |
| Gehölzflächen | 4.08 ha | 143 % | 109 % | 104 % | + 4 % | 84 % | 0.11–2.42 |
| Beläge | 6.62 ha | 122 % | 101 % | 100 % | + 4 % | 54 % | 0.24–2.18 |
| Roofs (Spezielle Bepflanzungsformen) | 2.58 ha | 184 % | 158 % | 158 % | + 1 % | 123 % | 0.00–0.32 |
| Wasserflächen | 0.11 ha | 176 % | 111 % | 97 % | − 15 % | 92 % | 0.00–0.00 |
| Anderes | 0.78 ha | 207 % | 219 % | 221 % | + 23 % | 198 % | 0.00–0.00 |
| Trees (number) | 1 582 | 92 % | – | 54 % | + 1 % | – | 0.71–1.68 |

A range that starts at 0.00 means the category is absent from at least a quarter of the
units while the table still expects some of it.

Per unit, the inventory total is off by 44 % in the median; 14 of 54 are within ± 25 %,
29 within ± 50 %, and 12 are overestimated by more than double.

## How firm

**The scores are loose.** With 54 units, drawn again with replacement, the typical error
of the inventory total lies between 34 % and 78 % (95 %), that of the trees between 36 %
and 78 %. The limit of 40 % is therefore probably missed, not certainly.

**One Standort carries the gain over the naive estimate.** Agroscope Tänikon is 31 % of
the learning area, most of it farmland of which the survey records almost nothing.

| Typical error | Naive | Public layers |
|---|---|---|
| Inventory total, all units | 93 % | 52 % |
| Inventory total, without Tänikon | 63 % | 52 % |
| Trees, all units | 92 % | 54 % |
| Trees, without Tänikon | 51 % | 52 % |

So the public layers are worth a great deal where a parcel is mostly farmland or forest,
a sixth on areas elsewhere, and nothing on trees elsewhere: there, a count per m² of
parcel does as well as the mapped crowns.

**Bern.** 85 % of the inventory's area lies in the Bern agglomeration. Learned there and
applied to the six units elsewhere, the typical error is 96 %, the sum 29 % too high. In
the leave-out test itself the 48 units of the agglomeration are at 40 %, the six elsewhere
at 123 %: «about half» is the mean of two very different figures.

## Why

**Scope.** The share of a parcel that is in the inventory runs from 8 % (lowest tenth of
the units) over 33 % (median) to 79 % (highest tenth). On some Standorte the survey
records every roof and every paved yard, on others the planted ground only, and large
parcels of farmland or grassland carry a small maintained corner. The public layers
describe the ground, not the mandate.

**Mix.** With the total given, grass is still off by 48 %, paved ground by 54 %, woody
ground by 67 %, and Rasen, Wiesen, Rabatten, Hecken and Gehölzflächen each by 69 % to
93 %. One public class, «garden», stands for lawn, meadow, beds and hedges alike.

**What the tree and shrub layer adds.** Little for areas (52 % instead of 54 %).

## What the table learned

A result in its own right: what the survey records on each kind of public ground, over the
79 parcels (`model/translation.json`). Per ground group, trees and shrubs above it included.

| Public ground | Area | Not in the inventory | Recorded as |
|---|---|---|---|
| Sealed, traffic | 21.1 ha | 75 % | Beläge 20 % |
| Building | 20.7 ha | 83 % | roofs 12 % |
| Cropland | 18.0 ha | 100 % | – |
| Garden | 18.0 ha | 16 % | Wiesen 36 %, Rasen 17 %, Gehölzflächen 10 %, Beläge 9 %, Rabatten 6 %, Hecken 5 % |
| Grassland | 15.3 ha | 92 % | Wiesen 5 % |
| Forest | 4.2 ha | 50 % | Gehölzflächen 41 % |
| Lawn (habitat map) | 4.1 ha | 22 % | Wiesen 53 %, Anderes 14 % |
| River | 0.3 ha | 100 % | – |
| Pond, fountain | 0.2 ha | 6 % | Wasserflächen 47 %, Wiesen 26 %, Rabatten 11 % |

What trees and shrubs above the garden change:

| Garden | Area | Not in the inventory | Recorded as |
|---|---|---|---|
| under open sky | 12.6 ha | 17 % | Wiesen 40 %, Rasen 16 %, Beläge 11 %, Rabatten 6 %, Gehölzflächen 5 %, Hecken 3 % |
| under a tree crown | 4.3 ha | 12 % | Wiesen 28 %, Gehölzflächen 22 %, Rasen 20 %, Hecken 7 %, Rabatten 6 % |
| under shrubs | 1.1 ha | 12 % | Wiesen 24 %, Gehölzflächen 18 %, Hecken 17 %, Rasen 12 %, Rabatten 11 % |

- The public «garden» is the heart of the inventory: 84 % of it is recorded.
- What the habitat map calls lawn, the survey mostly records as meadow.
- The survey has 1 582 trees on these parcels, the public layer 1 125 crowns. They are
  largely not the same trees: 45 % of the crowns hold no surveyed tree, about half of the
  surveyed trees stand in no crown, and only 116 crowns hold two or more
  ([method review, finding 2](reviews/2026-11-30-method-review.md#2-trees)). The ratio, 1.41,
  is what the tool multiplies by: the net of two errors, not a count of shared crowns.

The same per habitat type of the map: [DATA-SOURCES.md](research/DATA-SOURCES.md#mapping-to-the-bbl-standard).

## Standorte the table has never seen

> The figures of this section are those of the tool of hypothesis 1. `evaluate/holdout.py` now
> runs the tool as it stands; its present result is in
> [RESULTS-2.md](RESULTS-2.md#standorte-the-table-has-never-seen).

The three Standorte in canton Vaud were not used for learning: the data set holds no
parcels for them. Their parcels were found through the official survey
(`python -m greeninv.evaluate.holdout`) and estimated with the stored table. Another region, never
seen: the nearest thing to an unsurveyed parcel that can still be checked.

| Standort | Parcels | Inventory surveyed | Estimated | | Trees surveyed | Estimated |
|---|---|---|---|---|---|---|
| Agroscope, Nyon | 3, 51.2 ha | 46 680 m² | 65 231 m² | + 40 % | 188 | 215 |
| Cinémathèque, Penthaz | 2, 1.1 ha | 9 019 m² | 5 575 m² | − 38 % | 14 | 3 |
| MétéoSuisse, Payerne | 1, 13.2 ha | 21 484 m² | 28 905 m² | + 35 % | 33 | 60 |

Over the three: typical error 38 % for the inventory total (sum + 29 %), 45 % for grass,
28 % for trees. That is within the range measured in the leave-out test; three Standorte
cannot narrow it. The misses are of the kinds seen before: at Nyon forest and farm
grassland the survey records only in part; at Payerne 10 697 m² of Rasen against an
estimate of 3 010 m², with Wiesen the other way round.

## Which public base

The same leave-out test with other public classes on the same 79 parcels
(`python -m greeninv.evaluate.compare_bases`; the shares lean on the average at one level here, so the
figures differ by a point from the table above).

| Typical error | Classes met | Inventory total | Grass | Woody | Beläge | Rabatten | Roofs |
|---|---|---|---|---|---|---|---|
| No public layer | 1 | 93 % | 91 % | 124 % | 122 % | 128 % | 184 % |
| Official land cover | 16 | 70 % | 64 % | 98 % | 97 % | 94 % | 159 % |
| Official land cover, with trees and shrubs | 42 | 67 % | 62 % | 88 % | 97 % | 92 % | 160 % |
| Habitat map, every type on its own | 32 | 62 % | 62 % | 98 % | 105 % | 89 % | 160 % |
| Habitat map in groups | 13 | 54 % | 52 % | 93 % | 101 % | 87 % | 158 % |
| **Habitat map in groups, with trees and shrubs** | 36 | **53 %** | 50 % | 87 % | 100 % | 86 % | 159 % |

- **In settlements the two are one.** 97 % of the land cover's Gebäude is «building» in
  the habitat map, 93 % of its Gartenanlage «garden», 98 % of its übrige befestigte
  «sealed». The map takes them over, as its data description says.
- **The habitat map wins in the open land.** The land cover has one value, «Acker, Wiese,
  Weide», for 36 ha, of which 9 % is in the inventory. The habitat map divides it into
  fields (never in the inventory), farm grassland (rarely) and lawn (mostly).
- **Finer is not better.** Every habitat type on its own does worse than the groups: too
  many classes for 54 units.
- **Neither divides the garden,** and neither knows the scope. Beläge, Rabatten and roofs
  are as badly estimated on one base as on the other.
- **Footprints hold.** 95 % of the surveyed roof area lies on a building of the land
  cover. But 27 % of the surveyed Beläge lie inside a Gartenanlage: garden paths the
  survey of the ground does not separate.

What the survey records on each value of the land cover:
[DATA-SOURCES.md](research/DATA-SOURCES.md#mapping-to-the-bbl-standard).

## What the tool delivers today

```
python -m greeninv CH838380456807
```

For the parcel of the Château de Prangins (24 517 m², not surveyed) it reports 18 635 m²
of public garden, 3 301 m² of sealed ground, 1 575 m² of buildings, 925 m² of forest and
91 tree crowns. It estimates 17 537 m² of inventory (typical error 52 %; middle half
9 873 to 24 552 m²), of which 6 741 m² Wiesen and 3 305 m² Rasen, and 128 trees (middle
half 91 to 214). It writes the figures (`estimate.json`), the parcel's public polygons,
shrubs and trees (`draft.geojson`) and an image of them over the aerial photo
(`preview.jpg`). The image shows the limit at a glance: the castle's kitchen garden, its
lawns and its park are one yellow «Garten».

**Eleven real sites** of the BBL are in [`out/`](../out/README.md), located by their
address and chosen to differ. Six are surveyed; the tool estimates those with a table
learned without their own Standort:

| Site | Estimated | Surveyed | |
|---|---:|---:|---|
| Ittigen, Verwaltungszentrum UVEK | 9 901 m² | 10 657 m² | within 7 % |
| Kehrsatz, Landsitz Lohn | 16 241 m² | 23 723 m² | the survey records nearly the whole parcel |
| Bern, Beatrice-von-Wattenwyl-Haus | 1 227 m² | 792 m² | |
| Zürich, Landesmuseum | 5 843 m² | 3 449 m² | |
| Bern, Verwaltungszentrum Guisanplatz | 10 587 m² | 2 468 m² | four times too much: beds and some paving only are recorded |
| Bern, Parlamentsgebäude | 1 982 m² | 11 866 m² | a sixth: roofs and paving are recorded in full |

The two ends are the same kind of ground — building and paving, 95 to 98 % of the parcel
— recorded almost in full at one site and hardly at all at the other. That is scope, and
no public layer holds it.

## What follows

1. **For a single parcel, the estimate is a first indication, not a quantity to tender
   on.**
2. **For sums over many parcels it is usable only with a caveat:** the unsurveyed parcels
   must resemble the surveyed ones. The surveyed Standorte were chosen because they are
   maintained, and lie mostly in Bern; the rest of the portfolio may hold far more ground
   that nobody maintains.
3. **Scope needs an answer no public layer has.** One statement per parcel — is all ground
   maintained, the planted ground only, or none — should go a long way towards the total;
   how far is untested. The «mix only» column is the best case, the total known exactly:
   paved ground improves from 100 % to 54 %, grass only from 50 % to 48 %. A second best
   case, with the answer taken from the survey: knowing which share of the sealed ground
   and of the buildings is recorded brings the total from 52 % to 29 %.
4. **The public layers are the frame, not the answer.** They say reliably where
   inventory classes cannot be (fields, rivers, most of the forest), where the buildings
   stand, and where the garden is. The classes of the BBL standard inside the garden — and
   the garden paths — are in no public layer; they have to come from the aerial image,
   learned on the surveyed polygons. That is stage 2: a model that works *inside* the
   frame. What it can reach is limited: a split of the garden without any error leaves
   the total at 52 %, and brings grass from 50 % to 38 % and woody ground from 87 % to
   67 % ([method review, finding 1](reviews/2026-11-30-method-review.md#1-stage-2-does-not-follow-from-the-result)).
   Stage 2 improves the mix, not the total; the total needs point 3 first. Labels beyond
   the federal survey exist: the green-space registers of Zürich and Luzern, in profiles
   of the same family ([DATA-SOURCES.md](research/DATA-SOURCES.md#city-registers-zürich-and-luzern)).
5. **Keep the habitat map as the base, in groups.** The land cover is the same thing in
   settlements and coarser outside; it stays the fallback and the more current source for
   buildings.
6. **Trees.** The mapped crowns undercount by a factor that varies (middle half 0.71 to
   1.68 times the estimate). Splitting crowns is not the next step — few crowns hold more
   than one surveyed tree. First look at a sample of the misses on the aerial image:
   surveyed trees without a crown, crowns without a surveyed tree.
7. **The survey's coordinates need a check before any work on images:** at seven
   Standorte outside the Bern area they are off by 0.5 to 1.0 m
   ([review, finding 17](reviews/2026-11-30-code-review.md#17-the-surveys-coordinates-at-seven-standorte)).

## Limits of this result

- One way of grouping the public classes, no tuning; the limits were set before the first
  run and are a proposal. The grouping was changed once after it, on the review's
  evidence: rivers apart from ponds.
- The survey dates run from 2013 to 2025, the habitat map is a state of 2025.
- Parcels without any element were treated as not surveyed and left out. If some of them
  are surveyed and empty, the table overestimates.
- Counted on a grid of 0.25 m; areas agree with the exact ones to within 0.7 %.
- The hold-out is three Standorte.

## After the method review

An independent [method review](reviews/2026-11-30-method-review.md) recomputed every figure
of the evaluation and tested the conclusions; its main findings were then recomputed once
more with separate code.

**Confirmed.** The verdict: limit 3 is missed as weighted mean (52 %), in the median unit
(44 %) and without Tänikon. The arithmetic, the grid and the retrieval.

**Corrected in this document.** The explanation of the tree count; the figure for «learned
in Bern, applied elsewhere» (96 % and + 29 %, not 99 % and + 31 %); what stage 2 can reach.

**Taken up by hypothesis 2** ([RESULTS-2.md](RESULTS-2.md)):

| Finding | What it says | Now |
|---|---|---|
| Scope before stage 2 | the total fails on what is recorded, not on what the ground is; no image shows that | told what is maintained, the total is at 20 % |
| Two targets in one total | vegetation alone is at 42 %, paved ground and roofs at 111 %: the hypothesis would be better stated in two parts | judged apart: 30 % and 45 % |
| Region | 40 % in the Bern agglomeration, 123 % on six units elsewhere; the tool prints one error for any parcel | with the answers 22 % and 14 % |

**Open** — findings that change how the result should be read, not yet worked in:

| Finding | What it says |
|---|---|
| Year of survey | the older surveys record far more of the paved ground and roofs (about half to two thirds in 2013–2016, a sixth in 2022–2025): a change of rule or another kind of site, the data cannot tell |
| Evidence for the «frame» | fields rest on two Standorte, and half of the public forest is in the inventory |
| Public base | on 54 units no base is distinguishable from another beyond chance |
| Hold-out | another rule of inclusion than the learning set; per category it is far worse than in total |
- More surveyed ground would not sharpen the figures; more Standorte would. The test
  already uses every surveyed polygon on a federal parcel.
