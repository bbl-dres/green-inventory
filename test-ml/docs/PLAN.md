# Hypothesis and plan

What the tool in this folder is meant to show and how it works. Three hypotheses, each
written on 30 November 2026 before it was tested and not changed since: the first before
the first run, the second after stage 1 and its reviews. «How it works» describes the
tool as it stands, after the test of the second. Terms: [README](../README.md#terms);
background: [research/FINDINGS.md](research/FINDINGS.md); the target classes:
[BBL-TARGET-TAXONOMY.md](BBL-TARGET-TAXONOMY.md); the outcomes: [RESULTS.md](RESULTS.md), [RESULTS-2.md](RESULTS-2.md) and [RESULTS-3.md](RESULTS-3.md).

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

## Hypothesis 2: what the ground is, and who is responsible for it

Written on 30 November 2026 after stage 1 and its two reviews, and committed before any of
it was run. Hypothesis 1 above and its result ([RESULTS.md](RESULTS.md)) stay as they are.

**What stage 1 taught.** The survey does not cover all ground of a parcel. It covers the
ground someone is responsible for maintaining — so the owner of the data reads it, and so
the counts say: on the 79 surveyed parcels 83 % of the public garden and lawn is in the
survey, but 25 % of the sealed ground, 17 % of the buildings, 50 % of the forest, 8 % of
the farm grassland and none of the fields. Hypothesis 1 let the table learn these averages
as if they were a property of the ground. They are not: at one Standort the paved yard is
recorded in full, at the next not at all. That, not the classes, is what failed.

> What a survey records on a parcel is the product of two things: what the ground is, and
> whether someone is responsible for maintaining it. The first can be estimated from the
> public layers. The second has to be given. With a yes or no per Standort to four
> questions — are the paved areas maintained, the roofs, the forest, the farmland — the
> quantities a survey would record can be estimated within the limits of hypothesis 1.

**Kinds of ground.** Every public ground group belongs to one kind:

| Kind | Public ground groups | Responsibility |
|---|---|---|
| green | garden, lawn, shrub and herb, standing water, other | assumed: always maintained |
| paved | sealed | asked |
| roofs | building, green roof | asked |
| forest | forest | asked |
| farmland | cropland, grassland | asked — or read from the declared farm use, see below |
| river | river | never |

**How it is estimated.** As before, `m² of category k = Σ over public classes (m² of the
class × its share of k)` — but only over the kinds that are maintained, and with shares
that say what the survey records on such ground *where it is maintained*: for the four
asked kinds the table is learned only on the Standorte where the answer is yes.

**How it is judged.** The same test as for hypothesis 1: each of the 54 units left out in
turn. The four answers for the left-out unit are taken from its own survey: yes where at
least a quarter of the public ground of that kind on the unit is recorded. This stands in
for the answer a person would give and is the best case for it: a wrong answer, or «partly»,
is not tested.

| | Hypothesis 2 holds if, given the four answers, … |
|---|---|
| 1 | the estimate of the total inventory area is closer to the survey than the table of hypothesis 1, which has no answers; summed over all units it is within ± 20 %; and for a single Standort its typical error is below 40 % |
| 2 | the same three hold for the vegetated ground: Rasen, Wiesen, Rabatten, Hecken, Gehölzflächen |
| 3 | the same three hold for paved ground and roofs: Beläge, Spezielle Bepflanzungsformen |

Reported beside it, without a limit:

- **Vegetated ground with no answer at all**, from public data only.
- **Declared farm use in place of the fourth answer.** Farms declare the ground they work,
  per area and year, in a public layer (`ch.blw.landwirtschaftliche-nutzungsflaechen`).
  Ground inside a declared area counts as not maintained, all other farmland as maintained.
  The tool adopts this if total and vegetated ground then stay within 5 points of the
  scores reached with the answer taken from the survey.
- **Building rights (Baurecht).** A parcel can carry a registered right of someone else to
  build on it. How much of the ground under such a right is in the survey — on the
  learning parcels and on the 17 federal parcels without any element. Reported; the tool
  will state the area under a building right.
- **By region and by period of survey:** the agglomeration of Bern (Bern, Köniz,
  Zollikofen, Ittigen, Kehrsatz) against elsewhere; surveys of 2013–2016, 2017–2021 and
  2022–2025.

Trees are not part of this hypothesis; their estimate stays as it is.

**This is not a blind test.** It is written knowing the result of stage 1 and the method
review's exploratory figures on the same units: with a yes or no for paved ground and
roofs at the same threshold of a quarter, the total came to 26 % and Beläge to 43 %;
vegetated ground without any answer to 42 %. One parcel was looked at for building rights
before this was written: Köniz 9908, a federal parcel without any element, is covered
entirely by four of them. So limit 1 is expected to hold, limits 2 and 3 are open, and
the questions on farm use and building rights are untested. An independent test needs
Standorte that were not used here, or the Bundesgärtnerei's own answers.

**Outcome** ([RESULTS-2.md](RESULTS-2.md)): limits 1 and 2 are met — total 20 %, vegetated
ground 30 % — limit 3 is not, at 45 %. Ground a farm declares is left out; the rest of the
farmland is asked after all, because on three Standorte never used for learning it was not
maintained as the rule assumed. There the result did not hold (55 %): where a parcel
holds far more forest or farmland than any surveyed one, a yes or no does not say which
part is maintained; the tool flags such estimates. The tool works per parcel, so the test
is also reported per parcel.

## Hypothesis 3: the care profile from the image, the height and the shape

Written on 30 November 2026 after the test of hypothesis 2, and committed before any of it
was run. The first two hypotheses and their results stay as they are.

**What the first two taught.** The two public layers give the category of maintained
ground tolerably and the care profile not at all: per parcel 35 of the 39 profiles in use
are estimated worse than by saying nothing ([RESULTS-2.md](RESULTS-2.md#per-care-profile)).
A table can only hand every parcel the average mix. What tells a lawn from a meadow, a
clipped hedge from a border, gravel from asphalt, is in none of the two layers — but it may
be in what they do not use.

> For ground that is in the inventory, its care profile can be told from public data the
> table does not use: the aerial image (SWISSIMAGE, red, green and blue, 10 cm), the height
> above ground (swissSURFACE3D Raster minus swissALTI3D, 0.5 m), and the shape of the area.

**Two tests**, on every surveyed area of the data set — 3 281 polygons, 40.5 ha, 73
Standorte — with the areas of a Standort never split between learning and testing:

| Test | What the classifier is given | What it answers |
|---|---|---|
| A — outline given | the surveyed outline of an area; image, height and public class inside it; its size and shape | whether a profile can be recognised at all: the ceiling |
| B — no outline | one cell of 0.5 m of recorded ground at a time; image and height around it, the public class beneath | how it would work on a parcel nobody has drawn: profile areas summed per parcel |

**Fixed beforehand.** Gradient-boosted trees (scikit-learn, `HistGradientBoostingClassifier`,
200 rounds, learning rate 0.1, otherwise as delivered), no tuning. Six folds of whole
Standorte. Per cell: mean colour, greenness, brightness and its variation within the cell
and within 2.5 m, the height above ground and its highest value and variation within
2.5 m, the public ground group, shrub or tree crown above, the distance to the nearest
building. Per outline: the mean and spread of the same, the area, the mean width and the
compactness. For learning, at most 60 cells per surveyed area. The image is the current
mosaic, whatever the year of the survey.

**How it is judged.** By the share of the recorded area that is given its right profile:
per area in test A; in test B per parcel, as the area-weighted mean over the parcels of
`1 − Σ |estimated − surveyed| / (2 × surveyed)` over the profiles. The yardstick to beat
is the table: the most frequent profile on the public class beneath (A), the average mix
of profiles on it (B).

| | Hypothesis 3 holds if … |
|---|---|
| 1 | in test A at least 60 % of the area is given its right profile, and more than by the table |
| 2 | in test B at least 60 % of the area of a parcel is in its right profile, and more than by the table |

Reported beside it, without a limit: recall and precision per profile; the same shares at
category level and with the variants of size and height merged (klein- and grossflächig,
Formhecke under and over 1.5 m); what each source contributes alone (image, height,
shape); the surveys of 2022 to 2025 apart from the older ones.

**What the outcome means.** If test A fails, the profile cannot be had from public data
even with the outline drawn, and the question is answered: no. If A holds and B fails,
it needs outlines first — a model that draws them. If both hold, it is possible, and B
is how.

**What it does not test.** Who maintains the ground: only recorded ground is classified,
so this is the question of hypothesis 2 left aside, not answered. Drawing outlines. And
it is one model family with fixed settings on 40 ha: a failure is not proof that no
model could do it.

**Addendum, written before its run: a model that reads images.** Test A is repeated with
a vision-language model in place of the forest: Jev of TypeSafe (`jev-latest`), which
answers a question with one of a set of options. It is shown the aerial image of each
surveyed area with the outline drawn in, told its size, mean width, height above ground
and the public ground group, and asked for its care profile; every profile comes with
the description of the standard. It learns nothing from the survey, so every area is a
test. Same measure and limit: at least 60 % of the area in its right profile, and more
than by the table.

**Outcome** ([RESULTS-3.md](RESULTS-3.md)): neither limit is met. With the outline given 34 %
of the area gets its right profile (table 30 %), without it 44 % per parcel (table 43 %).
Forest and green roofs are recognised — by the table as well; the lawns and meadows of the
garden are not told apart. The model named above did not fit the data and was replaced by
a random forest. The addendum is not met either: Jev alone gives 22 % of the area its right
profile; its answers given to the forest as further inputs lift that from 34 to 37 %.

These are the figures after the [expert review](research/EXPERT-REVIEW.md#hypothesis-3-corrected).
The first run gave 37, 43 and 42 %: it had split Standorte that share a parcel between
learning and testing, grown every forest once, and left a fifth of the ground out of the
second test. With the folds of hypotheses 1 and 2 and five seeds the verdict is the same
and the lead over the table smaller.

**Added after the first run**, at the owner's suggestion and outside the committed
hypothesis, with the same measure: the polygons of two public layers in place of the
surveyed outline, each given one profile by the same forest. Habitat map 28 % (the table on
the same polygons 27 %; a classifier without error would reach 72 %), official land cover
29 % (table 19 %, without error 58 %; it is missing under a fifth of the surveyed ground). And a picture per parcel that sets the
survey — the benchmark — beside every method.

## How it works

Input: the EGRID of a parcel and, where someone knows, which kinds of ground are
maintained on it beside the green ground: the paved areas, the roofs, the forest, the
farmland no farm declares. Output:
estimated quantities, and the public polygons of the parcel as a draft. The chart shows the data sources at the top, the learning that is done once on the
surveyed parcels, and the estimate that is made for each EGRID.

```mermaid
flowchart TD
    subgraph SRC["Data sources"]
        direction LR
        S1[("Official survey: parcels and building rights<br/>ch.swisstopo-vd.stand-oerebkataster")]
        S2[("Habitat map: ground layer<br/>ch.bafu.lebensraumkarte-schweiz")]
        S3[("Habitat map: trees and shrubs<br/>ch.bafu.lebensraumkarte-schweiz_gehoelze")]
        S4[("Surveyed inventory<br/>prototype-main/data")]
        S5[("Aerial image SWISSIMAGE<br/>wms.geo.admin.ch")]
        S6[("Declared farm use<br/>ch.blw.landwirtschaftliche-nutzungsflaechen")]
    end

    subgraph LEARN["Learning: once, on the surveyed parcels"]
        L1["Select the surveyed parcels<br/>in federal ownership"]
        L2["Lay public classes and surveyed<br/>categories on the same 0.25 m grid"]
        L3["Count the cells: public class by surveyed category;<br/>the same for declared farm land and building rights"]
        L3b[/"Counts per parcel<br/>model/crosstabs.json"/]
        L4[/"Translation table, per kind of ground<br/>where it is maintained<br/>model/translation.json"/]
        L5["Leave each Standort out in turn, estimate it<br/>with its answers, compare with its survey"]
        L6[/"Errors per category and per kind of ground<br/>model/evaluation_responsibility.json"/]
        L1 --> L2 --> L3 --> L3b
        L3b --> L4
        L3b --> L5 --> L6
    end

    subgraph EST["Estimating: for each EGRID"]
        IN(["Input: EGRID; which of paved ground, roofs,<br/>forest and farmland are maintained"])
        D1{"Parcel found,<br/>not larger than 2.5 km?"}
        X1(["Stop: no such parcel,<br/>or too large"])
        E1["Parcel outline in LV95"]
        E2["Fetch both habitat layers on the parcel:<br/>squares of at most 120 m, split where full, cached"]
        E3["Clip to the parcel; recover the ground<br/>the service delivers without geometry"]
        D3{"Ground layer covers<br/>half of the parcel?"}
        X2(["Stop: no public data"])
        E4["Grid of 0.25 m: ground group<br/>by open, shrub or tree crown"]
        E4b["Leave out the ground a farm declares;<br/>note what lies under a building right"]
        E5["m² per public class,<br/>number of public trees"]
        E6["Translate the kinds that are maintained:<br/>m² by share per category; trees by ratio"]
        E7["Per kind of ground: what it would add<br/>if it is maintained"]
        D2{"Did the figure pass<br/>the evaluation?"}
        O1["Figure marked reliable"]
        O2["Figure marked unreliable:<br/>left to stage 2 or a survey"]
        O5[/"estimate.json"/]
        O3[/"draft.geojson: the parcel's public<br/>polygons, shrubs and trees"/]
        O4[/"preview.jpg"/]
        IN --> D1
        D1 -- no --> X1
        D1 -- yes --> E1 --> E2 --> E3 --> E4 --> D3
        D3 -- no --> X2
        D3 -- yes --> E4b --> E5 --> E6 --> D2
        E5 --> E7 --> O5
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
    S1 --> E4b
    S6 --> E4b
    S6 --> L3
    S2 --> E2
    S3 --> E2
    S5 --> O4
    L4 --> E6
    L4 --> O3
    L6 --> D2
```

Cylinders are data sources, slanted boxes are files the tool writes, diamonds are
decisions. A figure is marked reliable where the test of hypothesis 2 found it within the
limits; the total and the categories carry an error only where it is known which kinds of
ground are maintained. The draft carries the table's shares on each public polygon, and
whether the estimate counts it. Not drawn: a surveyed
parcel is estimated with a table learned again without its Standort, from the counts per
parcel, so that estimate and survey can be compared.

1. **Parcel.** `find` by EGRID returns the outline in Swiss coordinates, also in canton
   Vaud. This parcel of the official survey is the only geometry the tool works on; the
   maintenance perimeter of a Standort is not an input.
2. **Public layers.** `identify` over the parcel's bounding box, in squares of at most
   120 m. The service returns at most 200 features a request and cannot be paged
   reliably, so a square that comes back full is split into four. A busy service is tried
   again after a growing wait; answers are cached on disk. The service delivers the
   largest polygons — the road surface of a whole town, a river — without geometry; what
   they cover on the parcel is the part no other polygon covers, and it is looked up at a
   point inside.
3. **Public classes.** The habitat types are put in twelve groups (building, green roof,
   sealed, garden, lawn, grassland, cropland, forest, shrub and herb, standing water,
   river, other) and crossed with what the tree and shrub layer has above them: 36
   classes. The groups follow what the survey does with the ground, not the typology.
4. **Who is responsible.** Every ground group has a kind (table under hypothesis 2). Green
   ground is counted in any case. Ground a farm declares is left out. Paved ground, roofs,
   forest and the farmland no farm declares are counted where the input says they are
   maintained. The area under a building right is stated, not left out.
5. **Translation.** `m² of category k = Σ over the public classes counted (m² of the class × its share of k)`,
   with the shares the survey shows on such ground where it is maintained. A class seen
   on little ground leans on its group, and the group on the whole, as if 500 m² of that
   average had been added. Beside the total the tool states, per kind of ground, what it
   would add if it is maintained. Trees: public tree crowns × the ratio found on the
   surveyed parcels.

**Learning the table** (`train/calibrate.py`). For every surveyed parcel the same grid is laid
over the public classes and over the surveyed polygons, and the cells are counted: so many
m² of «garden, open» are Rasen, so many Wiesen, so many nothing. Summed over all parcels
this is the table. Used are the parcels the federal government owns (ERP ownership type 1)
that carry at least one surveyed element: 79 of the 96 owned parcels in the data set. A
parcel without any element counts as not surveyed, not as empty.

The table the tool uses is learned per kind of ground: for paved ground, roofs, forest and
farmland only on the parcels where that kind is maintained — read from the survey of each
parcel, yes where at least a quarter of it is recorded — and with the ground a farm
declares left out.

## Implementation

A Python package, `src/greeninv`, one module per job, with its tests in `src/tests`.
[src/README.md](../src/README.md) lists the modules and says where to change what; the
[README](../README.md#use) says how to run them and what each file they write holds. No
training hardware is needed for this stage.

## Stages

| Stage | What |
|---|---|
| 1 | Public layers and translation table, from an EGRID |
| 1b | Which public base — habitat map or official land cover; a hold-out in another region |
| 1d | Hypothesis 2: what the ground is and who is responsible for it — four answers, declared farm use, building rights; the tool and its errors per parcel |
| 2a | Hypothesis 3: the care profile of recorded ground from the aerial image, the height above ground and the shape — with the outline given, and cell by cell |
| 1c | How exact are the edges of the public base? On the surveyed Standorte, by the distance between public and surveyed edges; on unsurveyed parcels, by eye on the aerial image |
| 2 | A model on the aerial images (SWISSIMAGE 10 cm, RGB) that works *inside* the frame of the public layers: it divides the green ground into the categories of the BBL standard and finds the garden paths. Learned on the surveyed polygons and, mapped to the same classes, on the registers of Zürich and Luzern; the public layers may serve as coarse labels to prepare it |
| 3 | Draft polygons in the schema of the main app, by profile where a rule gives it (size, height), for a surveyor to correct |

Where each stage stands: [README](../README.md#status); the outcome so far:
[RESULTS.md](RESULTS.md).

**Stage 2 after hypothesis 2.** The total is no longer its job: that depends on who
maintains what, which no image shows. What is left for it is the mix inside the green
ground — Rasen, Wiesen, Rabatten and Hecken are at 66 to 92 % with or without the answers
([RESULTS-2.md](RESULTS-2.md#per-parcel--as-the-tool-works)). Its labels are the federal survey and the
green-space registers of Zürich and Luzern, in care profiles of the same family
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
- **Who maintains the paved areas, the roofs, the forest and the farmland** of a parcel.
  No public layer says; the tool has to be told, and untold it leaves them out of the
  total.
- **Which part of a parcel is maintained**, where it is only a part. A yes or no per kind
  of ground does not say. The parcel of the cadastre stays the only geometry; the tool
  flags an estimate that counts more of a kind than any surveyed parcel had maintained.
- **The care profile of a parcel.** The tool states the profiles, by the average mix the
  survey shows on such ground; per parcel that is worse than no estimate
  ([RESULTS-2.md](RESULTS-2.md#per-care-profile)). The Pflegeklasse, the maintenance class
  of a Standort, is not estimated at all.
- **Currency.** The habitat map is a state of 2025; the survey dates run from 2013 to 2025.
