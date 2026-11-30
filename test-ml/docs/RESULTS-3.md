# Results for hypothesis 3 — 30 November 2026

The test of the third hypothesis of [PLAN.md](PLAN.md#hypothesis-3-the-care-profile-from-the-image-the-height-and-the-shape):
for ground that is in the inventory, its care profile can be told from the aerial image,
the height above ground and the shape of the area. The hypothesis, the two tests and the
limit were committed before anything was run. Terms: [README](../README.md#terms).

**In short.** No — not with the models tried here. Given the surveyed outline of an area, a
random forest on image, height, shape and public class gives 34 % of the area its right
care profile; the table gives 30 %, the limit was 60 %. Without outlines, cell by cell,
44 % of a parcel's area ends up in its right profile, against 43 % by the table. With the
polygons anyone can have — the habitat map's or the official land cover's — it is 28 and
29 %. A vision-language model shown each area, Jev, gets 22 % on its own. Forest and
extensive green roofs are recognised, by the table as well as by the forest: the public
layer names them. What the forest adds is in the paving. The large profiles of the garden
— the meadows, the lawns, Blumenrasen — are not told apart by any method.

| Method | Polygons from | Area in its right profile | The table on the same | Right category |
|---|---|---:|---:|---:|
| Random forest | survey (Nateco) | **34 %** (33 – 35) | 30 % | 60 % |
| Random forest, also given Jev's answers | survey | **37 %** (36 – 38) | 30 % | 60 % |
| Jev, a vision-language model, untrained | survey | 22 % | 30 % | 39 % |
| Random forest | habitat map (BAFU Lebensräume) | 28 % (25 – 30) | 27 % | 54 % |
| Random forest | land cover (AV Bodenbedeckung) | 29 % (27 – 31) | 19 % | 45 % |
| Random forest | none: every cell of 0.5 m on its own | 24 % per cell | 29 % | – |
| | … summed per parcel | 44 % (43 – 44) | 43 % | 69 % |

In brackets: the lowest and the highest of five forests grown with different seeds; the
figure is their mean.

**Corrected after the review.** The figures first published here (37 % against 32 %; 43 %
against 42 %; 42 % with Jev; 30 and 32 % with public polygons) were too favourable in four
ways, found by the [expert review](research/EXPERT-REVIEW.md#method-of-the-evaluations) and
put right before this version:

- Standorte that share a parcel sat in different folds. The six Standorte of the
  Bundeshaus lay in four: each was tested by a forest that had seen its neighbours on the
  same parcel. Now they are left out together, as in hypotheses 1 and 2 (71 units).
- Every forest was grown once. «42 % with Jev's answers» was the highest of ten seeds. Now
  five seeds, the mean, and the range beside it.
- Test B left out the three Vaud Standorte — a fifth of the ground — because their areas
  name no parcel. Now each of them counts as one piece of ground.
- Three comparisons had no table beside them. Now every figure of the forest has.

The verdict is the same. What does not survive: natural stone paving «found to 81 %» (it
lies at the Bundeshaus: left out together, 0 %), and a lift of five points from Jev (2.7).

**Two departures from the plan.** The plan named gradient-boosted trees. That model did not
fit the data at all: with 39 profiles, several of them on one to three areas, its scores
ran away and it got 17 % of its own learning areas right (11 % in test A). It was replaced
by a random forest of 300 trees, otherwise as delivered. And three things were added after
the first run, at the owner's suggestion, with the same measure: the polygons of the two
public layers as outlines, Jev's answers as an input of the forest, and the pictures.
Features, sampling and the limit are as committed.

## What was run

```
python -m greeninv.profiles.features        # image, height, public layers and public polygons per cell → cache/
python -m greeninv.profiles.evaluate       # the tests                       → model/evaluation_profiles.json
python -m greeninv.profiles.evaluate_jev   # test A with Jev (needs a key)   → model/evaluation_profiles_jev.json
python -m greeninv.profiles.figures         # the pictures                    → docs/images/
```

All 3 281 surveyed areas (40.5 ha, 72 Standorte and 32 small areas that name none) in 282
tiles of 100 m. Per cell of 0.5 m, 18 values: colour, greenness and texture from SWISSIMAGE
at 10 cm, the height above ground from swissSURFACE3D Raster minus swissALTI3D, the public
ground group, shrub or tree crown, and the distance to the nearest building. 1.61 million
surveyed cells. Six folds of 71 units — a Standort, with every Standort that shares a
parcel with it: nothing is learned on and tested. Five seeds.

## Against the limit of the plan

| | Limit | Result |
|---|---|---|
| 1 | Test A, outline given: at least 60 % of the area in its right profile, and more than by the table | **not met**: 34 %; table 30 % |
| 2 | Test B, no outline: at least 60 % of the area of a parcel in its right profile, and more than by the table | **not met**: 44 %; table 43 % |
| Addendum | Test A with Jev: the same limit | **not met**: 22 %; table 30 % |

## The figures

Share of the recorded area in its right class.

| | Outline given (A) | The table | No outline, per parcel (B) | The table |
|---|---:|---:|---:|---:|
| Care profile | 34 % | 30 % | 44 % | 43 % |
| … with the variants of size and height merged | 45 % | 44 % | 50 % | 50 % |
| Category | 60 % | 58 % | 69 % | 67 % |
| Median parcel, care profile | – | – | 35 % | 24 % |
| Care profile, per cell | – | – | 24 % | 29 % |

By number, 30 % of the areas get their profile in test A (table: 10 %): the forest is far
better on the many small areas than on the few large ones.

- **The lead over the table is small and not secured.** In test A it is 3.6 points. Drawn
  again from the 71 units, it lies between − 1.2 and + 9.2 points, and in 9 % of the draws
  the forest is not ahead: it depends on which Standorte were surveyed. With the variants
  merged, forest and table are level.
- **Cell by cell the table is better than the forest** (29 against 24 %). The forest learns
  on at most 60 cells of every area, so a bed of 15 m² weighs as much as a meadow of a
  hectare; the measure is by area. Summed per parcel, wrong cells of one profile and wrong
  cells of another cancel, and the two are level.
- **The yardstick** in test A is the profile with the most area on the ground group an area
  mainly lies on (12 groups). The plan says public class (36: ground group × open, shrub,
  tree); that table reaches 28 %. The stronger one is used.

**What each source gives alone** (test A, one seed): image 21 %, public layers 21 %, height
15 %, shape 13 %; all together 33 %. No single source carries the profile — and a forest
on the public layers alone does worse than the table on them (30 %).

**By year of survey:** on areas surveyed from 2022 on the forest is ahead of the table in
both tests (A: 32 against 26 %; B: 44 against 42 %); on older ones it is level (A: 37
against 38 %; B: 43 against 44 %). The image is the current mosaic.

## Polygons anyone can have

The surveyed outline does not exist for a parcel nobody has surveyed. Two public layers
have polygons there. Each of their polygons is given one profile by the same forest, and
scored on the surveyed ground beneath it. The **table** gives a polygon the most frequent
profile on the ground group it mainly lies on. The **ceiling** is what a classifier without
error would reach with these polygons: every polygon given the profile that covers most
of it.

| Polygons from | Polygons | Surveyed ground they cover | Right profile | The table | Ceiling | Right category |
|---|---:|---:|---:|---:|---:|---:|
| Survey (test A) | 3 281 | 100 % | 34 % | 30 % | 100 % | 60 % |
| Habitat map (BAFU Lebensräume) | 715 | 100 % | 28 % (25 – 30) | 27 % | 72 % | 54 % |
| Land cover (AV Bodenbedeckung) | 574 | 81 % | 29 % (27 – 31); 36 % where it exists | 19 % | 58 %; 72 % where it exists | 45 % |

- **The public polygons are too coarse, but less than expected.** One «Garten» holds lawn,
  meadow and beds, and still the profile that covers most of each polygon covers 72 % of
  it. The outlines are not what limits the result: the classifier reaches 28 % under a
  ceiling of 72 %.
- **With the habitat map's polygons the forest adds one point to a table lookup.** With the
  land cover's it adds ten — the land cover's own classes say less about the profile.
- **The two sources cannot be ranked:** their ranges over the seeds overlap. The land cover
  is missing under a fifth of the surveyed ground; it is not published for canton Vaud.

## A model that reads images: Jev

Test A was repeated with Jev of TypeSafe (`jev-1.14.0`), a vision-language model that
answers a question by choosing among options. For each of the 3 281 areas it was sent the
aerial image around the area with the outline drawn in magenta, the area's size, mean
width, height above ground and public ground group, and the 39 profiles in use, each with
the description of the BBL standard — the same information the forest has, plus the image
as an image. It learned nothing from the survey. Nothing else was sent: no parcel, address
or name. 10.4 million tokens read and 1.7 million written; 0.44 dollars for the reading at
the list price.

| | Care profile | Variants merged | Category |
|---|---:|---:|---:|
| Jev alone | 22 % | 26 % | 39 % |
| Random forest | 34 % | 45 % | 60 % |
| Table | 30 % | 44 % | 58 % |
| Random forest, also given Jev's answers | 37 % (36 – 38) | – | 60 % |

- **Untrained, it is below the table.** It finds what has a look of its own — pitched roofs
  94 % of the area, Wald 83 %, green roofs 73 %, asphalt 56 % — and calls nearly all grass
  «Gebrauchsrasen grossflächig»: of the 12.6 ha of Blumenwiese it finds 1 %. The meadow of
  the standard is not something it knows from a picture.
- **It knows something the forest does not.** Given Jev's probabilities as 39 further
  inputs, the forest gains 2.7 points — between 1.9 and 3.2 with every one of the five
  seeds. The two read the image differently: Jev finds the pitched roofs, the asphalt and
  a third of the wild hedges, which the forest misses.
- **Its confidence is no guide here.** Where it is sure (confidence from 0.5: 38 % of the
  areas, 53 % of the ground) 33 % is right.
- **The comparison is not like for like.** The forest has learned from 2 700 surveyed
  areas what this survey calls a meadow; Jev has seen none. A model of this kind with
  examples of each profile, or trained on the survey, was not tried.

## Per care profile

«Found»: the share of a profile's area that is given that profile; in brackets the lowest
and highest of the five seeds. «Pure»: the share of the area given that profile that
really is it. Test A; beside the forest what the table and Jev find.

| Profile | Surveyed | Forest, found | Pure | Table, found | Jev, found |
|---|---:|---:|---:|---:|---:|
| Wald | 3.36 ha | 96 % (95 – 96) | 96 % | 100 % | 83 % |
| Dachbegrünung, extensive Staudenmischsaat | 2.06 ha | 85 % (84 – 86) | 52 % | 96 % | 73 % |
| Blumenwiese kleinflächig | 6.78 ha | 65 % (61 – 69) | 31 % | 73 % | 0 % |
| Geröllstreifen und Bollensteine | 0.59 ha | 47 % (47 – 48) | 54 % | 0 % | 0 % |
| Chaussierung | 1.91 ha | 46 % (44 – 49) | 29 % | 0 % | 2 % |
| Betonplatten, Verbund-, Natursteine | 2.28 ha | 25 % (20 – 28) | 19 % | 13 % | 2 % |
| Gehölzrabatte | 0.63 ha | 25 % (24 – 27) | 20 % | 0 % | 1 % |
| Gehölzrabatte mit Bodendecker | 1.52 ha | 23 % (21 – 26) | 18 % | 0 % | 0 % |
| Rasengittersteine | 0.69 ha | 20 % (17 – 26) | 33 % | 0 % | 28 % |
| Blumenwiese grossflächig | 5.81 ha | 19 % (5 – 28) | 28 % | 25 % | 2 % |
| Asphaltbelag | 2.27 ha | 17 % (0 – 23) | 34 % | 13 % | 56 % |
| Formhecke, Höhe unter 1.5 m | 0.32 ha | 17 % (15 – 18) | 17 % | 0 % | 1 % |
| Staudenmischpflanzung, intensiv | 1.01 ha | 10 % (8 – 13) | 22 % | 4 % | 0 % |
| Blumenrasen | 2.27 ha | 8 % (8 – 9) | 19 % | 0 % | 0 % |
| Staudenmischpflanzung, extensiv | 0.79 ha | 8 % (7 – 9) | 12 % | 0 % | 0 % |
| Gebrauchsrasen kleinflächig | 3.16 ha | 2 % (1 – 2) | 3 % | 0 % | 24 % |
| Wildhecke | 0.95 ha | 2 % (1 – 3) | 5 % | 0 % | 37 % |
| Anderes | 0.80 ha | 0 % | – | 0 % | 1 % |
| Steildach | 0.70 ha | 0 % | – | 0 % | 94 % |
| Naturstein-Pflästerung | 0.22 ha | 0 % | – | 0 % | 0 % |

All profiles and all tests: `model/evaluation_profiles.json`, `model/evaluation_profiles_jev.json`.

- **Forest and green roofs are found — by the table too.** The habitat map has a class for
  each, so no image is needed for them.
- **What the forest adds is in the paving and the borders:** gravel strips, Chaussierung,
  slabs, grass pavers, shrub beds — found by a fifth to a half where the table finds none,
  and mixed up among each other.
- **The garden is not divided.** Lawn, Blumenrasen and the two meadows cover 18 ha, 44 % of
  the inventory. Forest and table call most of it «Blumenwiese kleinflächig», Jev most of
  it «Gebrauchsrasen grossflächig». What separates them is how often the grass is cut — a
  regime, not a look — and whether an area is small or large, which the survey does not
  decide at 500 m² ([BBL-TARGET-TAXONOMY.md](BBL-TARGET-TAXONOMY.md)).
- **Asphalt and the large meadow swing with the seed** (0 to 23 %, 5 to 28 %): a profile
  that sits on a few large areas is found or missed as a whole.
- **Beds and hedges are not recognised** at 0.5 m.

## Nine parcels as pictures

Of the 23 surveyed federal parcels that fit a legible picture, nine from the best to the
worst by the forest with the surveyed outlines. Eight panels each: the aerial image; the
**benchmark**, framed — the care profiles as surveyed by Nateco; then six methods, each
labelled with its model, the source of its polygons and the share of the parcel's
surveyed ground it gives the benchmark's profile. The same profile has the same colour in
every panel. The parcel is drawn on top with its EGRID. The pictures show the first of the
five seeds. Written by `python -m greeninv.profiles.figures`.

| Parcel | Municipality | Surveyed | Table | Forest, survey polygons | Forest, habitat-map polygons | Forest, land-cover polygons | Forest, cell by cell | Jev, survey polygons |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [`CH894687953549`](images/profiles-CH894687953549.jpg) | Bern | 1 753 m² | 73 % | 78 % | 73 % | 73 % | 60 % | 9 % |
| [`CH654946973544`](images/profiles-CH654946973544.jpg) | Köniz | 1 929 m² | 51 % | 61 % | 63 % | 46 % | 46 % | 57 % |
| [`CH708735114626`](images/profiles-CH708735114626.jpg) | Bern | 6 027 m² | 51 % | 54 % | 40 % | 66 % | 36 % | 11 % |
| [`CH834682352690`](images/profiles-CH834682352690.jpg) | Zollikofen | 12 870 m² | 25 % | 50 % | 27 % | 27 % | 39 % | 6 % |
| [`CH655908715478`](images/profiles-CH655908715478.jpg) | Stein am Rhein | 1 819 m² | 0 % | 37 % | 20 % | 12 % | 21 % | 27 % |
| [`CH385599917023`](images/profiles-CH385599917023.jpg) | Zürich | 3 453 m² | 39 % | 27 % | 27 % | 27 % | 30 % | 6 % |
| [`CH557046803547`](images/profiles-CH557046803547.jpg) | Bern | 4 070 m² | 17 % | 22 % | 9 % | 9 % | 16 % | 3 % |
| [`CH134676352097`](images/profiles-CH134676352097.jpg) | Bern | 2 684 m² | 23 % | 9 % | 9 % | 23 % | 13 % | 47 % |
| [`CH594698703530`](images/profiles-CH594698703530.jpg) | Köniz | 6 484 m² | 0 % | 3 % | 0 % | 96 % | 25 % | 0 % |

![Parcel CH894687953549, Bern: aerial image, benchmark and six methods](images/profiles-CH894687953549.jpg)

*The best of the nine. Three quarters of the ground is one large meadow, and every method
but Jev finds it.*

![Parcel CH834682352690, Zollikofen: aerial image, benchmark and six methods](images/profiles-CH834682352690.jpg)

*The middle. The meadows are found by the forest; Jev calls them lawn, and finds the pond
the forest misses. With the public polygons the whole parcel is one or two profiles. Cell
by cell the ground breaks up into single cells.*

![Parcel CH594698703530, Köniz: aerial image, benchmark and six methods](images/profiles-CH594698703530.jpg)

*The worst — and the limit of the taxonomy in one picture. The parcel is one meadow of
6 300 m², surveyed as «Blumenwiese grossflächig». The forest calls it «Blumenwiese
kleinflächig»: the right meadow, the wrong size, 3 % correct. On the land cover's polygon
it happens to say «grossflächig»: 96 %.*

What the pictures show beyond the figures: the methods have the *kind* of ground mostly
right and the *profile* within it mostly wrong; a public polygon carries one profile where
the survey has several; and cell by cell the result is speckled, not a set of areas — to
become polygons it would have to be smoothed or drawn by a model that sees areas.

## What the outcome means

By the rule set beforehand: test A fails, so with these methods the profile cannot be had
even with the outline drawn. Three things qualify that, and none reverses it:

1. **Two kinds of model were tried, neither built for this.** A random forest on mean
   colour, texture and height per cell, which sees no pattern larger than 2.5 m; and a
   general vision-language model that was shown no example. A network trained on aerial
   images and adapted with the survey — the route of the STDL projects in
   [RELATED-PROJECTS.md](research/RELATED-PROJECTS.md) — was not tried, and Jev's answers
   lifting the forest by three points say there is more in the image than the forest
   takes. Any classifier can be scored on the same areas and folds.
2. **Part of the taxonomy is not visible at all.** Blumenrasen against Gebrauchsrasen, the
   two Staudenmischpflanzungen, small against large: these are decisions of the gardener
   and a size the survey applies loosely. No image model reaches them; they need a rule or
   a person.
3. **The merged level is the realistic target, and there the image has added nothing
   yet.** With the variants of size and height merged 45 % is right, at category level
   60 % — and the table reaches 44 and 58 %.

So the answer to «is profile level possible?» is: for forest and green roofs yes, and the
public layers give those already; for the garden's own profiles not from one aerial image;
and for the whole list not with the models tried. A proof of concept at profile level
would have to (a) merge what cannot be seen, (b) use a model trained to read aerial
images, and (c) leave the rest to a rule or a person. The polygons are the smaller
problem: the habitat map's would allow 72 %.

## Limits of this result

- One trained model family, replaced once after the planned one failed to fit, and one
  untrained general model; no tuning. The review measured what cheap changes would give
  ([recommendations](research/EXPERT-REVIEW.md#method-of-the-evaluations)): nothing that
  moves the verdict.
- The public polygons, Jev as an input and the pictures were added after the first run;
  the folds, the seeds and the ground of test B were corrected after the review.
- Only recorded ground is classified: who maintains what is the question of hypothesis 2
  and is left aside here. A public polygon is judged on its surveyed part only.
- The image is the current mosaic; the surveys date from 2013 to 2025. 28 areas are too
  small to hold the centre of a cell and are classified by their shape alone.
- At four Standorte (9 % of the area) the survey lies about 0.9 m beside the image; at two
  the height is 0.1 to 0.2 m too low ([review](research/EXPERT-REVIEW.md#geodata-and-domain)).
- 39 profiles on 40 ha: 20 of them have fewer than 30 areas.
- Jev was asked once per area, with one wording of the question.
