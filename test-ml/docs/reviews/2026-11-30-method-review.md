# Method review — 30 November 2026

**Verdict.** As a baseline the experiment is sound and its main result stands: for a single
Standort the estimate of the inventory misses the limit on every measure tried. What does
not follow is the plan built on it — the total fails on scope, which a model on the aerial
images cannot see — and several secondary statements (trees, the «frame», the choice of
base, the hold-out, «about half» for any parcel) are firmer than the evidence.

## Scope and method

| | |
|---|---|
| Reviewed state | working copy of `test-ml` as it stood at the start of the review (commit `8859a50` plus uncommitted changes); the example outputs, `estimate.py` and the documents were edited by others meanwhile and those edits are not covered |
| Read | [PLAN.md](../PLAN.md), [README](../../README.md), [BBL-TARGET-TAXONOMY.md](../BBL-TARGET-TAXONOMY.md), [RESULTS.md](../RESULTS.md), `research/FINDINGS.md`, the chapter list of the BBL standard, `prototype-main/docs/DATAMODEL.md` (3.1–3.3, 3.8, 4), all of `src/` and `tests/`, the files in `model/`, the git history |
| Ran | `python -m pytest tests`: 80 passed (83 after tests were added during the review) |
| Recomputed, own code, numpy only | from `model/crosstabs.json`: the leave-out units, the leave-out test and every figure of `model/evaluation.json` (largest difference 0.0005); bootstrap with 20 000 draws, paired against the naive estimate |
| Recomputed from the survey files, own reader | counts, areas per category, the selection of parcels and Standorte, survey years, Pflegeperimeter |
| Recomputed from the cache, network refused | vector overlay against the grid for 14 parcels; the counts of all 79 parcels rebuilt (also with the survey shifted by 1 m, with Wildhecke as Gehölzflächen, and inside the Pflegeperimeter only); every surveyed tree against the public crowns; the comparison of bases per unit; the parcels of the hold-out |
| Not done | no request to the public services; `calibrate.py` not run; scratch scripts kept outside the repository |
| Order | the [code review](2026-11-30-code-review.md) was read after the findings were drafted |

The subgroup and «oracle» figures below are mine and post hoc. An oracle takes its answer
from the survey itself, so it is a best case. They show where to look; they settle nothing.

## Summary

| # | Severity | Topic | Finding | Status | Against the code review |
|---|---|---|---|---|---|
| 1 | high | conclusions, plan | Stage 2 as planned cannot repair what failed: a perfect split of the public garden leaves the total at 52 %, woody ground at 64 %, Beläge at 92 % | open | new |
| 2 | high | trees | «Neighbouring trees share a crown» is not what the data show: 46 % of the surveyed trees lie in no crown, 45 % of the crowns hold no surveyed tree | open | new |
| 3 | medium | selection | The 52 % is 40 % in the Bern agglomeration and 123 % elsewhere; sums are 29 % too high in both tests outside it; the tool prints 52 % for any EGRID | open | confirms 18, extends it |
| 4 | medium | target, assumptions | The survey is not one target over time: the share of public sealed ground it records falls from 70 % (2013–2016) to 17 % (2022–2025) | open | new |
| 5 | medium | hypothesis, target | The total bundles vegetation with paved ground and roofs. Vegetation alone: 42 % typical, 28 % in the median unit; the rest: 111 % | open | new |
| 6 | medium | evaluation | Limit 1 «met» is weaker than stated: for paved ground and trees only through Tänikon; four categories are no better than an estimate of zero; simpler estimates come close | open | confirms 2, extends it |
| 7 | medium | conclusions | «Reliably where inventory classes cannot be» rests on one to eight units per class, and half of the public forest is in the inventory | open | confirms 18 for cropland and grassland; new for forest |
| 8 | medium | evaluation | No difference between the public bases is distinguishable from chance on 54 units; the groups were shaped on the same survey | open | new |
| 9 | medium | evaluation | The hold-out uses another rule of inclusion and reports the favourable figures; per category it is at 70 % to 366 % | open | new |
| 10 | low | hypothesis | That the limits predate the run cannot be checked: plan and first results are one commit. The limits were «to be confirmed», never were, and carry no reason from the use; «typical» was defined in the results | open | new |
| 11 | low | unit | The hypothesis says «parcel», the test scores units of Standorte; the median parcel is off by 55 %, not 44 %, and its middle half is 0.47–1.41, not 0.56–1.40 | open | contradicts 3 in part: its weighted mean for parcels holds (53 %), the median and the range do not |
| 12 | low | reproducibility | The Bern figure (99 %, + 31 %) is that of the ground layer alone and has no code; the tool's table gives 96 % and + 29 % | open | contradicts the figure in 18; the review is right in substance |
| 13 | low | target | Categories are the app's, not the standard's: Wildhecke counts as Hecken (standard: Gehölzflächen, 2.5.4). By the standard Hecken score 98 % instead of 80 %, Gehölzflächen 91 % instead of 104 % | open | new |
| 14 | low | evaluation | «Without Tänikon» removes it from learning and scoring at once; scored without it but learned with it the total is 43 %, not 52 % | open | confirms 2, qualifies it |
| 15 | low | approach | Rivers were set apart from ponds after the run, on one unit with running water | open | contradicts 8 as a plain «fix»: defensible, but a change of method made on the test data, as RESULTS says |
| 16 | low | assumptions | Two rules for ground nobody drew into a plan: on a parcel with an element it counts as «not recorded» (42 % of the learning area), on a parcel without one as «not surveyed» | open | new |
| 17 | low | selection | 57 surveyed parcels are unused (52 without ERP key, 4 rented, 1 other right), not 44; they hold 1.67 ha of polygons | open | contradicts the count in 21; 57 by `land_parcels.geojson` |
| 18 | low | provenance | `translation.json` names the layers and a date, not the version of the habitat map; the cache never expires | open | confirms 20 |

## Findings of high and medium severity

### 1. Stage 2 does not follow from the result

**Claim.** «A category that fails is a category the public layers cannot fill; that is where
a model on the aerial images has to take over» (PLAN). The classes inside the garden «have
to come from the aerial image … Its target is the mix only column» (RESULTS, 4).
**Evidence.** Half of the inventory lies in the public garden, 17 % on sealed ground, 11 %
on buildings. Leave-out test, typical error, with part of the answer given to the estimate:

| Given | Total | Grass | Woody | Gehölzflächen | Beläge |
|---|---|---|---|---|---|
| nothing (the table as it is) | 52 % | 50 % | 87 % | 104 % | 100 % |
| the true mix inside the public garden — a perfect stage 2 | 52 % | 38 % | 67 % | 79 % | 92 % |
| the same inside garden and lawn | 52 % | 32 % | 64 % | 77 % | 92 % |
| what is recorded on sealed ground and buildings, nothing else | 29 % | 49 % | 80 % | 97 % | 25 % |
| two answers per unit: is paved ground recorded, are roofs (threshold 25 %) | 26 % | 51 % | – | – | 43 % |
| only the ground inside the Pflegeperimeter | 30 % | 39 % | 45 % | 55 % | 91 % |

**Consequence and recommendation.** A model that divides the garden without error meets
the 40 % limit for grass only. The total, Beläge and roofs fail on what is recorded, not on
what the ground is; RESULTS says so under «Scope» and then plans the image model. Put scope
before stage 2, and state per category what stage 2 can reach at best before building it.

### 2. Trees

**Claim.** The public layers «find most trees»; 1 582 trees stand against 1 125 crowns
because «neighbouring trees share a crown»; splitting crowns «is the obvious next test».
**Evidence.** All 1 568 surveyed tree points on the 79 parcels against the cached crowns:

| | |
|---|---|
| Surveyed trees inside a public crown | 847 (54 %); within 2 m of one: 63 % |
| Surveyed trees inside a public shrub polygon instead | 185 (12 %) |
| Public crowns holding no surveyed tree | 507 of 1 125 (45 %) |
| Crowns holding one tree / two or more | 502 / 116 |
| Typical error: crowns × ratio / trees per m² of parcel | 54 % / 92 % |
| Typical error: trees per m² of parcel without cropland and farm grassland | 47 % |

**Consequence and recommendation.** The ratio 1.41 is the net of two errors of about 45 %
each, not a count of shared crowns. Splitting the 116 shared crowns addresses the smallest
part, and an estimate that only leaves out farmland beats the crowns. Offsets of 1 m do
not explain it (63 % within 2 m). Strike the explanation; before any work on crowns, look
at a sample of misses of each kind on the aerial image.

### 3. The headline beyond the selection

**Claim.** «For a single parcel its estimate of the inventory area has a typical error of
about half» (README); limit 2 «met»; sums «usable only with a caveat».

| Test | Units | Typical error | Naive | Sum |
|---|---|---|---|---|
| Leave-out: Bern, Köniz, Zollikofen, Ittigen, Kehrsatz | 48 | 40 % | 59 % | − 5 % |
| Leave-out: elsewhere | 6 | 123 % | 292 % | + 50 % (− 49 % without Tänikon) |
| Learned in the agglomeration, applied elsewhere | 6 | 96 % | 280 % | + 29 % |
| Hold-out, Vaud | 3 | 38 % | 170 % | + 29 % |

**Evidence.** Beside the table: sums over random subsets of the 54 units fall within
± 20 % in 39 % of the draws for 5 units, 49 % for 10, 64 % for 20, 95 % for 40. And the
test is conditional on a parcel carrying an element: 17 federal parcels beside surveyed
Standorte carry none and lie outside every Pflegeperimeter (0.01 of 11.9 ha inside); the
three that were the tool's examples when the review began got 10 703, 2 736 and 236 m².
**Consequence and recommendation.** «About half» describes parcels like the surveyed ones
in and around Bern, where it is nearer 40 %. Outside, nine Standorte say 40 % to 120 %,
with the sum a third too high; of a parcel that may not be maintained at all the test says
nothing. Yet `estimate.json` carries one error for every EGRID. Report both strata, let
the tool say that it assumes a maintained parcel, and replace limit 2 by sums over subsets.

### 4. The target changes with the year of survey

**Claim (unstated).** The surveys of 2013 to 2025 are one target.

| Surveyed | Units | Parcel area | Public sealed recorded | Public building recorded | Typical error (naive) | Learned and tested within |
|---|---|---|---|---|---|---|
| 2013–2016 | 14 | 6.5 ha | 70 % | 49 % | 63 % (61 %) | 73 % |
| 2017–2020 | 18 | 11.8 ha | 32 % | 14 % | 67 % (64 %) | 67 % |
| 2022–2025 | 22 | 83.6 ha | 17 % | 10 % | 47 % (106 %); 33 % without Tänikon | 39 %; 30 % without Tänikon |

**Evidence.** Units by the year of their main Standort, above; rank correlation of survey
year and relative error per unit − 0.36 (n = 54).
**Consequence and recommendation.** Either the rule for recording paved ground and roofs
changed, or the old Standorte are another kind of site (all 14 lie in the city of Bern):
the data cannot tell. If the rule changed, «what a field survey would record» has to be
tested against today's rule, and there the estimate sits at the limit. Report by period.

### 5. One total for two different things

**Claim.** Limits 2 and 3 are set on «the total inventory area».
**Evidence.** Vegetation (Rasen, Wiesen, Rabatten, Hecken, Gehölzflächen; 20.5 ha, 67 %):
typical error 42 % (95 %: 25–67 %), 28 % in the median unit, 23 of 54 units within ± 25 %,
naive 89 %. The rest (10.1 ha): 111 %, naive 133 %. Per unit the survey records 86 % of the
public garden and lawn in the median (lowest tenth 49 %), but 19 % of the sealed ground
(tenths 3 % and 90 %) and 1 % of the buildings (highest tenth 56 %). By the profile table
of the taxonomy 8.69 ha (21.5 %) of the target has no chapter in the standard: Wald and
Parkwald are 60 % of Gehölzflächen, roofs without planting a third of the roof category.
**Consequence and recommendation.** The verdict is right for the question as written. The
question hides that the vegetated part is close to the limit without any knowledge of
scope, and that the part which fails is administrative. Restate the hypothesis in two
parts with their own limits, and say whether profiles outside the standard are targets.

### 6. Limit 1 and «the public layers help»

**Evidence.** Without Tänikon: Beläge 107 % against naive 105 %, trees 52 % against 51 %,
total 52 % against 63 % (paired 95 % interval of the gain: 0.4 to 22 points). Gehölzflächen
(104 %), Beläge (100 %), roofs (158 %) and Anderes (221 %) are no better than an estimate
of zero, which scores 100 % by definition. The estimate is closer than the naive one in 28
of 54 units; the median unit is off by 44 % against 50 %; for the 37 units under 1 ha the
two are level. One coefficient on the m² of public garden and lawn scores 47 % (median
unit 59 %); one share on the parcel without cropland, farm grassland, forest and river
59 % (50 %). The prior changes nothing between 0 and 2 000 m² (52.1 % to 52.4 %).
**Consequence and recommendation.** What the public layers add is the removal of open
land on large parcels; the 36 classes, the tree and shrub layer and the prior are not
carried by the evidence. Add an estimate of zero and the two simple estimates to
`evaluate.py`, report the paired interval, and call limit 1 met for total, grass and woody.

### 7. The «frame»

**Claim.** The layers «say reliably where inventory classes cannot be (fields, rivers,
most of the forest)».

| Public group | Area | Units with more than 200 m² | Largest unit's share | Not in the inventory |
|---|---|---|---|---|
| Cropland | 18.0 ha | 2 | 79 % | 100 % |
| River | 0.26 ha | 1 | 100 % | 100 % |
| Grassland | 15.3 ha | 5 | 58 % | 92 %; 2 of 5 units record more than half |
| Forest | 4.2 ha | 8 | 28 % | 50 %; 5 of 8 units record more than half |
| Lawn | 4.1 ha | 10 | 38 % | 22 % (34 % without the largest unit) |

**Consequence and recommendation.** At Tänikon 2.5 of 31.3 ha lie inside the
Pflegeperimeter: its fields are outside the plan, not looked at and left out. Say «on two
Standorte» for the fields and strike the forest from the sentence.

### 8. Which public base

**Evidence.** Paired bootstrap of the typical error against the chosen base (habitat map
in groups, with trees and shrubs), 95 %: land cover with trees and shrubs − 3 to + 39
points; land cover − 2 to + 47; every habitat type 0 to + 27; groups without trees and
shrubs − 0.5 to + 2.9. Scored without Tänikon the chosen base has 43 %, the land cover
46 % and 47 %, the habitat types 53 %. The base was fixed before the comparison, and its
groups «follow what the survey does with the ground» — the survey it is then tested on.
**Consequence.** The habitat map is a reasonable default. «53 % before 67 %» says more
than 54 units can; most of that gap is one Standort.

### 9. The hold-out

**Evidence.** Typical error per category over the three Standorte: Beläge 70 %, Rasen
77 %, Wiesen 92 %, Gehölzflächen 113 %, roofs 172 %, Hecken 177 %, Rabatten 366 %. RESULTS
gives the total (38 %), grass (45 %) and trees (28 %). The sum is + 29 %, outside limit 2.
`holdout.py` keeps parcels with at least three elements and so drops four at Penthaz
(0.98 ha, 256 m² of polygons). The learning set keeps parcels with one: ten have one or
two elements (9.1 ha, 980 m²), two of them at Tänikon. No ownership is checked in Vaud.
**Consequence and recommendation.** The hold-out leaves out the kind of parcel that
produces the large overestimates, so it is not «the nearest thing to an unsurveyed
parcel». Use one rule for both and print every category — or add the three Standorte to
the leave-out test, which then has 63.

## Checked and found sound

- **The main verdict.** Limit 3 is missed as weighted mean (52 %), in the median unit
  (44 %) and scored without Tänikon (43 %); 13 % of the bootstrap draws lie under 40 %.
- **Arithmetic.** Units, typical errors, sums, «mix only» and ranges reproduce from the
  stored counts, and those from the cache to one cell. No Standort of a left-out unit
  stays in the learning.
- **Grid and retrieval.** 14 parcels by vector overlay: 32 172 m² against 32 173 m²,
  groups and categories within 1 %, tree and crown counts identical. The ground layer
  covers at least 99.8 % of each of the 79 parcels.
- **Counts.** 3 282 polygons, 40.49 ha, 1 917 tree points, 136 parcels with elements, 96
  federal parcels of which 79 with elements, 60 of 73 Standorte; category totals and the
  8.69 ha without a chapter in the standard agree with the taxonomy document.
- **Parcels without elements.** 16 of the 17 lie outside every Pflegeperimeter: «not
  surveyed» is the right reading (but see finding 16).
- **RESULTS** states the weakness of limit 2, the weight of Tänikon, the width of the
  interval and the Bern split. Categories, not profiles, is the right level for stage 1.

## Suspicions that did not confirm

| Suspicion | Test | Result |
|---|---|---|
| Neighbouring Standorte leak into each other | whole municipalities left out | 51 % against 52 % |
| The prior of 500 m² was tuned | priors from 0 to 2 000 m² | 52.1 % to 52.4 %; present in the first commit |
| The limits were moved after the run | first commit against working copy | same limits and hypothesis text; 53 % then, 52 % now |
| The verdict depends on the error measure | median per unit, per parcel | 44 %, 55 %: both over 40 % |
| Position offsets distort stage 1 | survey shifted by 1 m, three directions | 52.5 % to 52.8 % |
| Pooled shares are the wrong estimator; crown area counts trees better | every unit one vote; trees per m² under a crown | 51 %; 72 %, worse |
| The 17 empty parcels were surveyed and found empty | overlap with the perimeters | 0.01 of 11.9 ha |

## What I would do next

1. **Rewrite the hypothesis in two parts** — vegetation; paved ground with roofs — with
   limits the BBL confirms, a stated measure, and a commit of its own before any run.
2. **Ask the Bundesgärtnerei two questions:** did the rule for paved ground and roofs
   change after 2016, and what decides whether a yard or a roof is recorded. Then test
   real answers per Standort; the oracle says 52 % can become 26 %.
3. **More Standorte outside Bern before more method.** The three in Vaud can join the
   learning set today; six units carry all that is said about the rest of Switzerland.
4. **Re-run stage 1 with one rule of inclusion**, the strata (region, period, vegetation
   and the rest), the simple estimates and paired intervals — in `evaluate.py`, tested.
5. **Trees:** explain the misses on a sample before splitting crowns.
6. **Stage 2 after that, and narrower** — as planned it is not the right next step:
   vegetation inside the garden in three classes, labels from the surveys of 2022–2025,
   unlabelled ground as unknown, coordinates corrected (code review, 17), tested by whole
   Standorte against the ceilings of finding 1. Stage 1c can wait for stage 3.

## Second check

Findings 1 to 5 and 12 were recomputed once more after the review, by a second person with
separate code, from `model/crosstabs.json`, the survey files and the cache.

| Finding | Second check |
|---|---|
| 1 | reproduces: 52 / 50 / 87 / 104 / 100 % as it is; 52 / 38 / 67 / 79 / 92 % with the true mix inside the garden; total 29 % with the true share recorded on sealed ground and buildings |
| 2 | reproduces for the crowns: 507 of 1 125 hold no surveyed tree, 502 hold one, 116 two or more. Surveyed trees inside a crown: 812 of 1 568 (52 %) when only crowns centred on the parcel count, against 847 (54 %) here |
| 3 | reproduces: 40 % and − 5 % in the agglomeration (48 units), 123 % and + 50 % elsewhere (6) |
| 4 | the direction reproduces, the first row depends on how a unit with Standorte of different years is dated: 53 % of the public sealed ground recorded in 2013–2016 (15 units) when the unit takes the year of its largest Standort, against 70 % (14 units) here; 17 % in 2022–2025 either way |
| 5 | reproduces: vegetation 42 %, the rest 111 % (the median unit for vegetation came out at 32 %, against 28 % here) |
| 12 | reproduces: 96 % and + 29 % with the tool's table |

Since corrected in [RESULTS.md](../RESULTS.md): the figure of finding 12 and the explanation
of finding 2. Findings 1, 3 and 5 were taken up by a second hypothesis, written and
committed before its test: what the ground is, and who is responsible for it
([RESULTS-2.md](../RESULTS-2.md)). It reports by region and by period of survey (findings
3 and 4). The other findings are open.

## Not verified

- The date of the habitat map's content («a state of 2025»): the features carry none.
- Whether the difference between survey periods is a change of rule or of sites.
- The estimates for 14 of the 17 parcels without elements and for the four parcels
  dropped at Penthaz: not in the cache.
- The retrieval of the land cover and «in settlements the two are one»: the project's own
  functions and cache were used. No request went to the public services.
- The per-profile figures of the taxonomy, the text of the standard beyond its chapter
  list, `draft.geojson`, the previews, and the two research documents under edit.
