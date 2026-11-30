# First findings — 30 November 2026

> Written before any code existed, and left as it was. What was built since:
> [PLAN.md](../PLAN.md). What it showed, including where this document expected too much:
> [RESULTS.md](../RESULTS.md).

A first investigation for the test described in the [README](../../README.md): can the
maintenance polygons of the unsurveyed parcels be estimated from public data? It looked at
the surveyed polygons as training data, at the public data that could stand in for a
survey, and at earlier projects. Nothing was trained.

**In short.** A draft is within reach, a finished inventory is not. Public layers already
give the parcel, the buildings, the sealed ground, the green ground as a whole and most
trees. What they do not give is the split of the green ground into lawn, meadow, beds and
hedges; that is the job left for a model on aerial images. The surveyed polygons are well
placed for training such a model, but they are few, and they record maintenance decisions
that no image shows.

## Method

- **Measured** on the delivered files of the main app
  ([`prototype-main/data`](../../../prototype-main/data)): counts, areas, sizes, survey years,
  overlaps and the share of each Standort that is labelled (polygons rasterised at 0.5 m in
  LV95).
- **Queried** from the public services: both parcel layers, the download catalogue of the
  aerial images (flight years at every Standort, band count from the file headers), the
  land-cover service, and the two layers of the habitat map at a sample of surveyed
  polygons.
- **Looked at**: the surveyed polygons drawn over two aerial-image crops at 10 cm.
- **Read**: product pages of swisstopo, the data description of the habitat map, project
  pages of the Swiss Territorial Data Lab and of WSL.

The measurements were made with short diagnostic scripts that are not part of the
repository; each figure below names what was counted.

## Summary

| # | Topic | Finding | Consequence |
|---|---|---|---|
| 1 | Labels: position | Polygon edges follow the visible edges within a few decimetres (survey of 2025), about a metre (survey of 2013) | Usable as training labels at 10 cm |
| 2 | Labels: volume | 3 282 polygons, 40.5 ha, about 40 million pixels at 10 cm — some 4 % of the ground truth of the closest Swiss project | Adapt a model that is already trained on aerial images; do not train one from nothing |
| 3 | Labels: completeness | Only 33 % of the perimeter area is labelled; the rest is buildings and ground outside the Bundesgärtnerei's scope | Unlabelled ground is "unknown", not "nothing"; buildings and roads come from the official land cover |
| 4 | Labels: classes | 39 care profiles in use, 13 of them with less than 0.1 ha; several differ by management, size or height, not by appearance | About six merged classes; some profiles follow by rule afterwards |
| 5 | Labels: small objects | 26 % of the polygons are smaller than 5 m²; 268 are survey circles | Circles are symbols, not visible extents: leave them out of image training |
| 6 | Labels: age | 83 % of the labelled area has a flight within one year of its survey | Pair each Standort with the nearest flight; set the 2013–2016 surveys aside at first |
| 7 | Labels: geography | 64 of 72 Standorte lie in canton Bern | Validate by whole Standorte; report Bern and elsewhere separately |
| 8 | Images | SWISSIMAGE 10 cm is public and RGB for all flights 2017–2025; near-infrared and true orthophotos only from the 2026 flights | RGB only, as the README sets out |
| 9 | Parcels | `stand-oerebkataster` returns the same parcels as the layer the main app uses, and also covers canton Vaud | Use it; it would also close the Vaud gap of the main app |
| 10 | Public layers | In towns the habitat map repeats the official land cover: half of the sampled surveyed polygons fall in one class, «Garten» | Public layers give the frame, not the split of the green ground |
| 11 | Public layers: trees | The habitat map's tree and shrub layer has a feature at 74 % of the sampled surveyed trees, with crown area and height | Trees and their crowns can be taken from it; the survey has no crown sizes |
| 12 | Earlier work | Swiss projects segment SWISSIMAGE with RGB alone; near-infrared added little where it was tested | The RGB-only rule costs little |

Details of 8–11: [DATA-SOURCES.md](DATA-SOURCES.md). Details of 12: [RELATED-PROJECTS.md](RELATED-PROJECTS.md).

## The surveyed polygons as training data

**Origin.** The inventory is recorded in the field by nateco AG for the BBL, since 2013 and
with regular updates; it feeds the object plans and the tender documents, which are issued
every four years. The polygons therefore describe *what is maintained and how*, not land
cover.

**Volume and concentration.**

| | |
|---|---|
| Polygons | 3 282, on 72 of the 73 Standorte |
| Labelled area | 40.5 ha |
| Size of a polygon | median 17.6 m²; quarter under 4.4 m²; largest 9 102 m² |
| Small polygons | 303 under 1 m², 862 under 5 m², 1 864 under 25 m² |
| Survey circles (radius set) | 268 |
| Largest Standorte | the five largest hold 38 % of the labelled area, the ten largest 60 % |
| By canton | BE 64 Standorte / 28.2 ha · VD 3 / 7.8 · TG 2 / 2.4 · FR 1 / 1.5 · ZH 1 / 0.5 · SH 1 / 0.2 |

**Completeness.** The drawn perimeters cover 120.7 ha, of which 39.8 ha (33 %) are
labelled; per Standort the share runs from 9 % (lowest tenth) over 40 % (median) to 84 %
(highest tenth). Polygons hardly overlap (0.2 ha, 0.5 %). In the crop of the 2025 survey a
large paved forecourt inside the perimeter carries no label, while paved ground elsewhere
does: whether a surface is recorded depends on who maintains it.

**Classes.** The right column is a judgement from the images and the earlier projects, not
a measurement.

| Category | Polygons | Area | Share | Median size | Expected from RGB images |
|---|---|---|---|---|---|
| Wiesen | 297 | 12.8 ha | 31.5 % | 178 m² | as one grass class with Rasen; lawn against meadow doubtful |
| Beläge | 667 | 8.0 ha | 19.8 % | 32 m² | as «paved»; the kind of surface only in part |
| Gehölzflächen | 830 | 6.2 ha | 15.3 % | 6 m² | woodland yes; 393 polygons under 5 m², mostly circles, no |
| Rasen | 251 | 6.0 ha | 14.9 % | 65 m² | see Wiesen |
| Roofs (Spezielle Bepflanzungsformen) | 129 | 3.1 ha | 7.7 % | 102 m² | visible, but displaced from the footprint on images before 2026 |
| Rabatten | 586 | 2.0 ha | 4.9 % | 9 m² | weak: small, and the kinds are a management choice |
| Hecken | 441 | 1.5 ha | 3.7 % | 8 m² | plausible; a height model should help |
| Anderes | 52 | 0.8 ha | 2.0 % | 0.6 m² | no |
| Wasserflächen | 27 | 0.1 ha | 0.3 % | 1.6 m² | too few |

Some distinctions between profiles are rules, not pixels: klein- and grossflächig is a
size threshold, Formhecke under and over 1.5 m a height. Others are management and stay
with a person: Blumenrasen against Gebrauchsrasen, Staudenmischpflanzung extensiv against
intensiv, the Pflegeklasse.

**Age.** Flight years were read from the download catalogue at every Standort.

| Survey to nearest flight | Standorte | Labelled area | Share |
|---|---|---|---|
| 0–1 years | 47 | 33.8 ha | 83 % |
| 2 years | 2 | 0.7 ha | 2 % |
| 3–4 years | 7 | 3.6 ha | 9 % |
| 5 years or more | 16 | 2.4 ha | 6 % |

**Position.** Two crops of 110 m at 10 cm per pixel, current mosaic:

![Polygons of a Standort surveyed in 2025 over the aerial image](images/overlay-2025-survey.jpg)

*Surveyed in 2025. Edges of lawn, meadow and paving are met within a few decimetres. Also
visible: long building shadows, a tree still bare (early-spring flight), the façade of the
large building (the roof is displaced from its footprint), and the unlabelled forecourt.
Image © swisstopo.*

![Polygons of a Standort surveyed in 2013 over the aerial image](images/overlay-2013-survey.jpg)

*Surveyed in 2013, a terraced garden in the old town of Bern. The layout fits to about a
metre; what grows in the beds can no longer be matched. Image © swisstopo.*

**Points.** 2 736 point elements; 1 917 are trees by their profile, 1 620 of them with a
species. No crown size is recorded, so the survey cannot say which ground a crown hides in
the image.

**A later check on position.** The survey's stored coordinates and its geometry lie 0.5 to
1.0 m apart at seven Standorte outside the Bern area
([review, finding 17](../reviews/2026-11-30-code-review.md)). Both crops above are in the
Bern area, where the two agree.

## What each route can deliver

A judgement that the first step of the test is meant to replace with measurements.

| Wanted | From public layers | From a model on aerial images |
|---|---|---|
| Parcel | yes, exact | — |
| Buildings | yes | not needed |
| Paved ground | area yes; kind of surface no | kind of surface in part |
| Green ground in total | yes | yes |
| Lawn, meadow, beds, hedges within it | no: one class «Garten» | the reason for the model; lawn against meadow and the kinds of beds stay doubtful |
| Woodland | yes | yes |
| Trees | most, with crown area and height | not needed |
| Green roofs | not found in the sample | visible; needs care with displaced roofs |
| Whether the Bundesgärtnerei maintains it, Pflegeklasse, profile by management | no | no |

Stage 1 has since measured the left column. The classes hold; the quantities do not,
because no layer says which ground is in the inventory: «area yes» for paved ground and
«yes» for the green ground in total were too hopeful ([RESULTS.md](../RESULTS.md)).

## Proposed steps

Steps 1, 2 and 4 were carried out the same day, on the habitat map instead of the land
cover; the land cover was compared afterwards.

1. **Public-layer estimate for the surveyed Standorte.** Per parcel: buildings, paved,
   green, woodland and water from the land cover; trees and shrubs from the habitat map's
   woody layer. Compare with the survey per category (m², number of trees). This needs no
   training and shows how far the public layers go on their own.
2. **Translate by measured shares.** Where the public layers lump (the green ground),
   apply the shares the survey shows — how much of «Garten» is lawn, meadow, bed, hedge —
   and state the error found when each Standort is left out in turn. This yields quantities
   for a parcel, without polygons inside the green ground.
3. **Model on the aerial images** for the split of the green ground: about six merged
   classes; a model already trained on aerial land cover, adapted with the surveyed
   polygons; unlabelled ground ignored; buildings and roads from the land cover; each
   Standort paired with its nearest flight. Test whether a height layer helps for hedges
   and woody areas.
4. **Compare** all three against the survey by whole Standorte, Bern and elsewhere
   separately: m² per category per Standort, and how well drawn edges fit.
5. **Pilot** on the 17 parcels in the data set that carry an ERP key and no element
   (11.9 ha), then the portfolio.

## Open decisions

1. **Quantities or polygons?** For some 1 500 parcels an estimate of m² per category may
   serve planning and budgeting; drawn polygons are what a tender plan needs. Step 2
   delivers the first, step 3 the second.
2. **Which parcels?** The portfolio list (about 1 500 parcels with an EGRID in the ERP
   export of October 2026) is internal and not in the repository. The pilot can run on the
   17 parcels already here.
3. **Are coarse classes enough?** About six classes for a surveyor to refine, or does the
   test count only at profile level?
4. **What is in scope on an unsurveyed parcel?** All green ground of the parcel, or only
   what the Bundesgärtnerei would maintain — which no public source records.
5. **Means.** A pretrained model with a licence that allows this use, and a graphics card
   to adapt it (the closest Swiss project names 16 GB of memory for training).

## Not verified

- No model was trained; every statement about what a model will recognise is an
  expectation.
- Two crops were looked at, not all Standorte. The flight date within the year is not
  published per tile; «early spring» is read from the two crops.
- The comparison with the habitat map is a sample (331 polygons of at least 25 m², 120
  trees), by a point inside each polygon, not by area.
- The land-cover service was tested for Bern only. Cantons differ in what they publish.
- Availability and licence of pretrained weights were not checked. (Checked since: the
  closest Swiss project publishes its weights, without stating a licence for them —
  [RELATED-PROJECTS.md](RELATED-PROJECTS.md#swiss-territorial-data-lab).)
- Figures from other projects were partly read through automatic summaries of long pages.
  (The pages were read in full since; [RELATED-PROJECTS.md](RELATED-PROJECTS.md) holds the
  checked figures.)
