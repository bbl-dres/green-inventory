# Results of stage 1 — 30 November 2026

The first run of the tool described in [PLAN.md](PLAN.md): an estimate of the inventory of
a parcel from two public layers and a translation table learned on the surveyed parcels.

**In short.** The hypothesis does not hold for a single Standort. The public layers halve
the error of a naive estimate and get the sum over many Standorte right, but for one
Standort the estimate of the inventory area is typically off by half. Two things cause
it: no public layer says which ground is in the inventory at all — that decides the total
— and within that ground the mix of categories differs from place to place. The tool works from
an EGRID and marks every figure with its measured error; today it marks all of them
unreliable.

## What was run

- **Learned on** 77 parcels in federal ownership with at least one surveyed element, on 58
  Standorte: 101.8 ha of parcel, of which 30.6 ha are in the inventory. All in the
  cantons that have parcels in the data set (Vaud is not among them).
- **Public layers** read from the federal API on 30 November 2026: Habitat Map of
  Switzerland v1.2, ground layer and trees and shrubs.
- **Test:** each Standort left out in turn, the table learned on the other 57, the
  left-out Standort estimated and compared with its survey.

## Against the limits of the plan

| | Limit | Result | |
|---|---|---|---|
| 1 | closer than the naive estimate | inventory total 53 % against 94 %; grass 51 % against 94 %; woody 87 % against 126 %; paved 101 % against 123 % | met |
| 2 | sum over all Standorte within ± 20 % | + 3 % | met, but see below |
| 3 | typical error for one Standort below 40 % | 53 % | **not met** |
| 4 | the same for the number of trees | sum + 1 %, typical 54 % | **not met** |

Limit 2 turned out to be a weak test: the naive estimate meets it too (+ 11 %). A table
learned on 57 Standorte reproduces the sum of all 58 almost by construction. It says that
the table is not biased *for parcels like the surveyed ones* — nothing more.

## The figures

«Typical» is the sum of the absolute errors per Standort over the surveyed sum; «sum» is
the error of the total over all Standorte. «Mix only» gives every Standort its surveyed
total and lets the estimate decide only the mix within it.

| | Surveyed | Naive: typical | Ground layer: typical | With trees and shrubs: typical | sum | Mix only |
|---|---|---|---|---|---|---|
| Inventory total | 30.61 ha | 94 % | 54 % | **53 %** | + 3 % | – |
| Grass (Rasen + Wiesen) | 13.47 ha | 94 % | 53 % | 51 % | + 1 % | 45 % |
| Woody (Hecken + Gehölzflächen) | 5.38 ha | 126 % | 92 % | 87 % | + 3 % | 66 % |
| Rasen | 3.41 ha | 126 % | 93 % | 91 % | 0 % | 89 % |
| Wiesen | 10.06 ha | 105 % | 77 % | 75 % | + 2 % | 68 % |
| Rabatten | 1.67 ha | 131 % | 88 % | 88 % | + 1 % | 86 % |
| Hecken | 1.31 ha | 112 % | 82 % | 80 % | + 2 % | 82 % |
| Gehölzflächen | 4.07 ha | 143 % | 108 % | 104 % | + 4 % | 82 % |
| Beläge | 6.68 ha | 123 % | 102 % | 101 % | + 4 % | 51 % |
| Roofs (Spezielle Bepflanzungsformen) | 2.53 ha | 185 % | 157 % | 157 % | + 3 % | 113 % |
| Wasserflächen | 0.11 ha | 181 % | 200 % | 214 % | + 52 % | 130 % |
| Anderes | 0.77 ha | 208 % | 219 % | 221 % | + 23 % | 199 % |
| Trees (number) | 1 568 | 93 % | – | 54 % | + 1 % | – |

Per Standort, the inventory total is off by 49 % in the median; 15 of 58 Standorte are
within ± 25 %, 30 within ± 50 %, and 13 are overestimated by more than double.

## Why

**Scope.** The share of a parcel that is in the inventory runs from 7 % (lowest tenth of
the Standorte) over 35 % (median) to 83 % (highest tenth). On some Standorte the survey
records every roof and every paved yard, on others the planted ground only, and large
parcels of farmland or grassland carry a small maintained corner. The public layers
describe the ground, not the mandate.

**Mix.** With the total given, grass is still off by 45 %, paved ground by 51 %, woody
ground by 66 %, and the single categories by 68 % to 89 %. One public class, «garden»,
stands for lawn, meadow, beds and hedges alike.

**What the tree and shrub layer adds.** Little for areas (53 % instead of 54 %), a lot
for trees (54 % instead of 93 %).

## What the table learned

A result in its own right: what the survey records on each kind of public ground, over the
77 parcels.

| Public class | Area | Not in the inventory | Recorded as |
|---|---|---|---|
| Building | 20.4 ha | 83 % | roofs 12 %, Beläge 2 % |
| Cropland | 18.0 ha | 100 % | – |
| Sealed, traffic | 17.5 ha | 77 % | Beläge 20 % |
| Grassland | 14.8 ha | 93 % | Wiesen 4 % |
| Garden, open | 12.6 ha | 17 % | Wiesen 40 %, Rasen 16 %, Beläge 11 %, Rabatten 6 %, Gehölzflächen 5 %, Hecken 3 % |
| Garden under a tree crown | 4.3 ha | 12 % | Wiesen 28 %, Gehölzflächen 22 %, Rasen 20 %, Hecken 7 %, Rabatten 6 % |
| Forest | 3.9 ha | 49 % | Gehölzflächen 43 % |
| Lawn (habitat map) | 3.5 ha | 24 % | Wiesen 56 %, Anderes 14 % |
| Garden under shrubs | 1.1 ha | 12 % | Wiesen 24 %, Gehölzflächen 18 %, Hecken 17 %, Rabatten 11 % |

- The public «garden» is the heart of the inventory: 83 % of it is recorded.
- The survey has 1 568 trees on these parcels, the public layer 1 125 crowns: neighbouring
  trees share a crown. The ratio, 1.39, is what the tool multiplies by.

## A check outside the learning set

Nyon, parcel 905 (15.7 ha, canton Vaud): surveyed, but not used for learning because the
data set holds no Vaud parcels.

| | Surveyed | Estimated |
|---|---|---|
| Inventory total | 25 331 m² | 15 257 m² (− 40 %) |
| Rasen | 12 446 m² | 775 m² |
| Wiesen | 6 556 m² | 3 492 m² |
| Gehölzflächen | 3 127 m² | 3 971 m² |
| Beläge | 2 575 m² | 4 088 m² |
| Trees | 118 | 123 |

Trees fit; the total is within the typical error; the lawn is missed because the public
layer calls it grassland, which the surveyed parcels almost never have in the inventory.

## What the tool delivers today

```
python src/estimate.py CH509835704608
```

For an unsurveyed federal parcel in Köniz (17 010 m²) it reports 11 663 m² of public
garden, 4 302 m² of buildings, 21 tree crowns — and estimates 10 698 m² of inventory
(± 53 %), of which 4 534 m² Wiesen and 1 884 m² Rasen, and 29 trees (± 54 %). It writes
the figures (`estimate.json`), the parcel's public polygons, shrubs and trees
(`draft.geojson`) and an image of them over the aerial photo (`preview.png`).

## What follows

1. **For a single parcel, the estimate is a first figure, not a quantity to tender on.**
2. **For sums over many parcels it is usable only with a caveat:** the unsurveyed parcels
   must resemble the surveyed ones. The surveyed Standorte were chosen because they are
   maintained; the rest of the portfolio may hold far more ground that nobody maintains.
3. **Scope needs an answer no public layer has.** One statement per parcel — is all ground
   maintained, the planted ground only, or none — should go a long way towards the total;
   how far is untested. The «mix only» column is the best case, the total known exactly:
   paved ground improves from 101 % to 51 %, grass only from 51 % to 45 %.
4. **The mix is the job of stage 2:** a model on the aerial images that divides the public
   «garden» (and tells lawn from meadow where it can). Its target is the «mix only»
   column: 45 % for grass, 66 % for woody ground.
5. **Trees are the nearest to usable.** The public crowns could be split into single
   trees with the height data before stage 2.

## Limits of this result

- One run, one way of grouping the public classes, no tuning; the limits were set before
  the run and are a proposal.
- The survey dates run from 2013 to 2025, the habitat map is a state of 2025.
- Parcels without any element were treated as not surveyed and left out. If some of them
  are surveyed and empty, the table overestimates.
- Counted on a grid of 0.25 m; a polygon thinner than that can fall between cells.
- The check at Nyon is one parcel.
