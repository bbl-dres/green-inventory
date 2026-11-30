# Results for hypothesis 3 — 30 November 2026

The test of the third hypothesis of [PLAN.md](PLAN.md#hypothesis-3-the-care-profile-from-the-image-the-height-and-the-shape):
for ground that is in the inventory, its care profile can be told from the aerial image,
the height above ground and the shape of the area. The hypothesis, the two tests and the
limit were committed before anything was run. Terms: [README](../README.md#terms).

**In short.** No — not with the models tried here. Given the surveyed outline of an area, a
random forest on image, height, shape and public class gives 37 % of the area its right
care profile; the table gives 32 %, the limit was 60 %. Without outlines, cell by cell,
43 % of a parcel's area ends up in its right profile, against 42 % by the table. With the
polygons anyone can have — the habitat map's or the official land cover's — it is 30 and
32 %. A vision-language model shown each area, Jev, gets 22 % on its own. Three profiles
are recognised well by every method: Wald, extensive green roofs, pitched roofs or natural
stone. The large profiles of the garden — the meadows, the lawns, Blumenrasen — are not
told apart by any.

| Method | Polygons from | Area in its right profile | Right category |
|---|---|---:|---:|
| Table, no model | field survey | 32 % | 58 % |
| Random forest | field survey | **37 %** | 64 % |
| Random forest, also given Jev's answers | field survey | **42 %** | 64 % |
| Jev, a vision-language model, untrained | field survey | 22 % | 39 % |
| Random forest | habitat map (BAFU Lebensräume) | 30 % | 53 % |
| Random forest | land cover (AV Bodenbedeckung) | 32 % | 48 % |
| Random forest | none: every cell of 0.5 m on its own | 24 % per cell, 43 % per parcel | 67 % per parcel |

**Two departures from the plan.** The plan named gradient-boosted trees. That model did not
fit the data at all: with 39 profiles, several of them on one to three areas, its scores
ran away and it got 17 % of its own learning areas right (11 % in test A). It was replaced
by a random forest of 300 trees, otherwise as delivered. And three things were added after
the first run, at the owner's suggestion, with the same measure: the polygons of the two
public layers as outlines, Jev's answers as an input of the forest, and the pictures.
Features, folds, sampling and the limit are as committed.

## What was run

```
python src/profile_features.py        # image, height, public layers and public polygons per cell → cache/
python src/evaluate_profiles.py       # the tests                       → model/evaluation_profiles.json
python src/evaluate_profiles_jev.py   # test A with Jev (needs a key)   → model/evaluation_profiles_jev.json
python src/profile_figures.py         # the pictures                    → docs/images/
```

All 3 281 surveyed areas (40.5 ha, 73 Standorte) in 282 tiles of 100 m. Per cell of 0.5 m,
18 values: colour, greenness and texture from SWISSIMAGE at 10 cm, the height above ground
from swissSURFACE3D Raster minus swissALTI3D, the public ground group, shrub or tree crown,
and the distance to the nearest building. 1.61 million surveyed cells. Six folds of whole
Standorte: no Standort is learned on and tested.

## Against the limit of the plan

| | Limit | Result |
|---|---|---|
| 1 | Test A, outline given: at least 60 % of the area in its right profile, and more than by the table | **not met**: 37 %; table 32 % |
| 2 | Test B, no outline: at least 60 % of the area of a parcel in its right profile, and more than by the table | **not met**: 43 %; table 42 % |
| Addendum | Test A with Jev: the same limit | **not met**: 22 % |

## The figures

Share of the recorded area in its right class.

| | Outline given (A) | The table | No outline, per parcel (B) | The table |
|---|---:|---:|---:|---:|
| Care profile | 37 % | 32 % | 43 % | 42 % |
| … with the variants of size and height merged | 51 % | – | 48 % | – |
| Category | 64 % | 58 % | 67 % | 66 % |
| Median parcel, care profile | – | – | 35 % | 24 % |

In test A 33 % of the areas by number get their profile; in test B 24 % of the cells do.
The per-parcel figure of test B is higher than the per-cell one because wrong cells of one
profile and wrong cells of another cancel in a sum.

**What each source gives alone** (test A): image 23 %, public layers 23 %, height 15 %,
shape 12 %; all together 37 %. No single source carries the profile.

**By year of survey** (test A): areas surveyed from 2022 on 35 % (table 27 %), older ones
39 % (table 40 %). The image is the current mosaic; on the older surveys it adds nothing
to the table.

## Polygons anyone can have

The surveyed outline does not exist for a parcel nobody has surveyed. Two public layers
have polygons there. Each of their polygons is given one profile by the same forest, and
scored on the surveyed ground beneath it. The **ceiling** is what a classifier without
error would reach with these polygons: every polygon given the profile that covers most
of it.

| Polygons from | Polygons | Surveyed ground they cover | Right profile | Ceiling | Right category |
|---|---:|---:|---:|---:|---:|
| Field survey (test A) | 3 281 | 100 % | 37 % | 100 % | 64 % |
| Habitat map (BAFU Lebensräume) | 715 | 100 % | 30 % | 73 % | 53 % |
| Land cover (AV Bodenbedeckung) | 574 | 81 % | 32 %; 39 % where it exists | 58 %; 72 % where it exists | 48 % |

- **The public polygons are too coarse, but less than expected.** One «Garten» holds lawn,
  meadow and beds, and still the profile that covers most of each polygon covers 73 % of
  it. The outlines are not what limits the result: the classifier reaches 30 % under a
  ceiling of 73 %.
- **The land cover does a little better where it exists** and is missing under a fifth of
  the surveyed ground: it is not published for canton Vaud.
- **With public polygons the forest does no better than the table** does with the surveyed
  outlines (32 %).

## A model that reads images: Jev

Test A was repeated with Jev of TypeSafe (`jev-1.14.0`), a vision-language model that
answers a question by choosing among options. For each of the 3 281 areas it was sent the
aerial image around the area with the outline drawn in magenta, the area's size, mean
width, height above ground and public ground group, and the 39 profiles in use, each with
the description of the BBL standard — the same information the forest has, plus the image
as an image. It learned nothing from the survey. Nothing else was sent: no parcel, address
or name. 10.4 million tokens, 0.44 dollars.

| | Care profile | Variants merged | Category |
|---|---:|---:|---:|
| Jev alone | 22 % | 26 % | 39 % |
| Random forest | 37 % | 51 % | 64 % |
| Table | 32 % | 46 % | 58 % |
| Random forest, also given Jev's answers | 42 % | – | 64 % |

- **Untrained, it is below the table.** It finds what has a look of its own — Wald 83 % of
  the area, pitched roofs 94 %, green roofs 73 %, asphalt 56 % — and calls nearly all grass
  «Gebrauchsrasen grossflächig»: of the 12.6 ha of Blumenwiese it finds 1 %. The meadow of
  the standard is not something it knows from a picture.
- **It does know something the forest does not.** Given Jev's probabilities as 39 further
  inputs, the forest rises from 37 to 42 %. The two read the image differently.
- **Its confidence is no guide here.** Where it is sure (confidence from 0.5: 38 % of the
  areas, 53 % of the ground) 33 % is right.
- **The comparison is not like for like.** The forest has learned from 2 700 surveyed
  areas what this survey calls a meadow; Jev has seen none. A model of this kind with
  examples of each profile, or trained on the survey, was not tried.

## Per care profile

«Found»: the share of a profile's area that is given that profile. «Pure»: the share of
the area given that profile that really is it. Test A, random forest; the last column is
Jev's «found».

| Profile | Surveyed | Found | Pure | Jev, found |
|---|---:|---:|---:|---:|
| Wald | 3.36 ha | 90 % | 96 % | 83 % |
| Dachbegrünung, extensive Staudenmischsaat | 2.06 ha | 85 % | 56 % | 73 % |
| Naturstein-Pflästerung | 0.22 ha | 81 % | 76 % | – |
| Blumenwiese kleinflächig | 6.78 ha | 66 % | 28 % | 0 % |
| Geröllstreifen und Bollensteine | 0.59 ha | 46 % | 49 % | 0 % |
| Chaussierung | 1.91 ha | 45 % | 33 % | 2 % |
| Formhecke, Höhe unter 1.5 m | 0.32 ha | 41 % | 33 % | 1 % |
| Betonplatten, Verbund-, Natursteine | 2.28 ha | 40 % | 30 % | 2 % |
| Asphaltbelag | 2.27 ha | 38 % | 77 % | 56 % |
| Steildach | 0.70 ha | 27 % | 88 % | 94 % |
| Gehölzrabatte mit Bodendecker | 1.52 ha | 19 % | 16 % | 0 % |
| Blumenwiese grossflächig | 5.81 ha | 14 % | 24 % | 2 % |
| Gebrauchsrasen kleinflächig | 3.16 ha | 12 % | 41 % | 24 % |
| Staudenmischpflanzung, extensiv | 0.79 ha | 10 % | 17 % | 0 % |
| Blumenrasen | 2.27 ha | 9 % | 15 % | 0 % |
| Staudenmischpflanzung, intensiv | 1.01 ha | 9 % | 20 % | 0 % |
| Wildhecke | 0.95 ha | 4 % | 9 % | 37 % |

All profiles and all tests: `model/evaluation_profiles.json`, `model/evaluation_profiles_jev.json`.

- **What has a look of its own is found:** forest, a greened flat roof, natural stone.
- **The kinds of paving are found by half:** asphalt, slabs and gravel are mixed up, but
  not at random.
- **The garden is not divided.** Lawn, Blumenrasen and the two meadows cover 18 ha, 44 % of
  the inventory, and the forest calls most of it «Blumenwiese kleinflächig», Jev most of it
  «Gebrauchsrasen grossflächig». What separates them is how often the grass is cut — a
  regime, not a look — and whether an area is small or large, which the survey does not
  decide at 500 m² ([BBL-TARGET-TAXONOMY.md](BBL-TARGET-TAXONOMY.md)).
- **Beds and hedges are not recognised** at 0.5 m: borders, shrub beds and wild hedges are
  under 20 %.

## Nine parcels as pictures

Of the 23 surveyed federal parcels that fit a legible picture, nine from the best to the
worst by the forest with the surveyed outlines. Eight panels each: the aerial image; the
**benchmark**, framed — the care profiles a surveyor recorded; then six methods, each
labelled with its model, the source of its polygons and the share of the parcel's
surveyed ground it gives the benchmark's profile. The same profile has the same colour in
every panel. The parcel is drawn on top with its EGRID. Written by
`python src/profile_figures.py`.

| Parcel | Municipality | Surveyed | Table | Forest, survey polygons | Forest, habitat-map polygons | Forest, land-cover polygons | Forest, cell by cell | Jev, survey polygons |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [`CH343546870682`](images/profiles-CH343546870682.jpg) | Bern | 1 870 m² | 68 % | 79 % | 68 % | 73 % | 70 % | 67 % |
| [`CH708735114626`](images/profiles-CH708735114626.jpg) | Bern | 6 027 m² | 77 % | 72 % | 63 % | 69 % | 41 % | 11 % |
| [`CH728782463526`](images/profiles-CH728782463526.jpg) | Bern | 3 679 m² | 33 % | 55 % | 0 % | 43 % | 26 % | 0 % |
| [`CH127620463518`](images/profiles-CH127620463518.jpg) | Bern | 9 694 m² | 40 % | 46 % | 40 % | 45 % | 45 % | 35 % |
| [`CH834682352690`](images/profiles-CH834682352690.jpg) | Zollikofen | 12 870 m² | 25 % | 40 % | 27 % | 27 % | 38 % | 6 % |
| [`CH628458463566`](images/profiles-CH628458463566.jpg) | Ittigen | 3 138 m² | 28 % | 29 % | 22 % | 22 % | 28 % | 12 % |
| [`CH713582468704`](images/profiles-CH713582468704.jpg) | Bern | 5 597 m² | 35 % | 23 % | 10 % | 19 % | 30 % | 1 % |
| [`CH386746357647`](images/profiles-CH386746357647.jpg) | Bern | 2 635 m² | 0 % | 13 % | 25 % | 3 % | 9 % | 3 % |
| [`CH385599917023`](images/profiles-CH385599917023.jpg) | Zürich | 3 453 m² | 39 % | 0 % | 27 % | 29 % | 28 % | 6 % |

![Parcel CH343546870682, Bern: aerial image, benchmark and six methods](images/profiles-CH343546870682.jpg)

*The best of the nine. Most of the ground is of one kind, and every method finds it.*

![Parcel CH834682352690, Zollikofen: aerial image, benchmark and six methods](images/profiles-CH834682352690.jpg)

*The middle. The meadows are found by the forest; Jev calls them lawn, and finds the pond
the forest misses. With the public polygons the whole parcel is one or two profiles. Cell
by cell the ground breaks up into single cells.*

![Parcel CH385599917023, Zürich: aerial image, benchmark and six methods](images/profiles-CH385599917023.jpg)

*The worst: the Landesmuseum.*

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
   lifting the forest by five points say there is more in the image than the forest takes.
   Any classifier can be scored on the same areas and folds.
2. **Part of the taxonomy is not visible at all.** Blumenrasen against Gebrauchsrasen, the
   two Staudenmischpflanzungen, small against large: these are decisions of the gardener
   and a size the survey applies loosely. No image model reaches them; they need a rule or
   a person.
3. **The merged level is the realistic target.** With the variants of size and height
   merged 51 % is right, at category level 64 % — with a model this simple.

So the answer to «is profile level possible?» is: for a handful of profiles yes, for the
garden's own profiles not from one aerial image, and for the whole list not with the
models tried. A proof of concept at profile level would have to (a) merge what cannot be
seen, (b) use a model trained to read aerial images, and (c) leave the rest to a rule or
a person. The polygons are the smaller problem: the habitat map's would allow 73 %.

## Limits of this result

- One trained model family, replaced once after the planned one failed to fit, and one
  untrained general model; no tuning.
- The public polygons, Jev as an input and the pictures were added after the first run.
- Only recorded ground is classified: who maintains what is the question of hypothesis 2
  and is left aside here. A public polygon is judged on its surveyed part only.
- The image is the current mosaic; the surveys date from 2013 to 2025. 28 areas are too
  small to hold the centre of a cell and are classified by their shape alone.
- 39 profiles on 40 ha: 20 of them have fewer than 30 areas.
- Jev was asked once per area, with one wording of the question.
