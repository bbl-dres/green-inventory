# Results for hypothesis 2 — 30 November 2026

The test of the second hypothesis of [PLAN.md](PLAN.md#hypothesis-2-what-the-ground-is-and-who-is-responsible-for-it):
what a survey records on a parcel is what the ground is, times whether someone is
responsible for maintaining it. The hypothesis, its limits and the rule for the answers
were committed before anything was run. The results of hypothesis 1 stay in
[RESULTS.md](RESULTS.md). Terms: [README](../README.md#terms).

**In short.** Told which kinds of ground are maintained — the paved areas, the roofs, the
forest, the farmland: a yes or no each — the estimate of the inventory area is off by a
fifth instead of by half, and the vegetated ground by under a third. Both are within the
limits. Paved ground and roofs miss theirs, at 45 to 50 %: even where a yard or a roof is
maintained, how much of it varies. The green ground alone — garden, lawn — can be
estimated to 14 % without asking anyone. All this is at the level of the nine categories:
the care profile of the BBL standard, one level down, cannot be had per parcel from the
public layers ([below](#per-care-profile)). Two public layers bear on who maintains what:
ground a farm declares and ground under a building right are almost never in the survey.

**Two cautions.** The answers were read from the survey itself, which is the best case,
and the test was not blind. And on the three Standorte in Vaud that were never used for
learning the result did not hold: 55 %, because on a research station of 51 ha «the
forest is maintained» is true of a quarter of the forest. A yes or no works where a kind
of ground is maintained in full or not at all. That is not a matter of size — in the
learning set the parcels of 2 ha and more are estimated best — but of a parcel holding
far more forest or farmland than any surveyed parcel had maintained. The tool now flags
such estimates.

**The parcel is the unit.** The tool takes an EGRID and estimates that parcel of the
cadastre; its table is learned, its answers are read and its errors are measured per
parcel. The hypothesis was written with the Standort as the unit of the answers and is
judged that way below; the same test per parcel follows it. A Standort — the BBL's
grouping of parcels for a maintenance contract — has one role left: parcels of one
Standort are never split between learning and testing.

## What was run

```
python -m greeninv.train.calibrate                 # as before, plus declared farm land and building rights per parcel
python -m greeninv.evaluate.responsibility   # the test          → model/evaluation_responsibility.json
python -m greeninv.evaluate.holdout                   # Standorte never seen → model/holdout.json
```

The same 79 parcels, grid and habitat layers as for hypothesis 1. Every public ground
group belongs to one **kind**: green (garden, lawn, shrub and herb, standing water,
other), paved (sealed), roofs (building, green roof), forest, farmland (cropland,
grassland), river. Green ground counts as always maintained, a river as never; for the
other four the answer is read from the survey — yes where at least a quarter of the
public ground of that kind is recorded. The table is learned as before, but for each of
the four kinds only where the answer is yes.

## Against the limits of the plan

As committed: answers per Standort, the 54 leave-out units of hypothesis 1.

| | Limit, given the four answers | Result |
|---|---|---|
| 1 | Total inventory area: closer than without answers, sum within ± 20 %, typical error below 40 % | **met**: 20 % against 52 %; sum − 8 % |
| 2 | Vegetated ground: the same | **met**: 30 % against 42 %; sum − 9 % |
| 3 | Paved ground and roofs: the same | **not met**: 45 % against 104 %; sum − 14 % |

Typical error, error of the sum, error of the median unit. «No answers» is the table of
hypothesis 1; «farm use declared» has three answers and takes the fourth from the public
layer, as the plan set out.

| Target | Surveyed | No answers | Four answers | Farm use declared |
|---|---|---|---|---|
| **Inventory total** | 30.6 ha | 52 % · + 3 % · 44 % | **20 % · − 8 % · 25 %** | 20 % · − 9 % · 23 % |
| **Vegetated ground** | 20.5 ha | 42 % · + 2 % · 28 % | **30 % · − 9 % · 26 %** | 28 % · − 8 % · 26 % |
| **Paved ground and roofs** | 9.2 ha | 104 % · + 3 % · 78 % | **45 % · − 14 % · 57 %** | 45 % · − 14 % · 56 % |

## Per parcel — as the tool works

Each of the 79 parcels estimated from its own answers, with a table that has not seen any
parcel of its Standort. These are the errors `use/estimate.py` states.

| Target | No answers | With the answers | Sum | Median parcel | How firm (95 %) | Surveyed / estimated, middle half |
|---|---|---|---|---|---|---|
| **Inventory total** | 53 % | **21 %** | − 7 % | 29 % | 17–28 % | 0.85–1.44 |
| **Vegetated ground** | 43 % | **28 %** | − 8 % | 28 % | 22–37 % | 0.53–1.31 |
| **Paved ground and roofs** | 105 % | **50 %** | − 10 % | 48 % | 33–73 % | 0.56–2.01 |

By category, with the answers: Rasen 92 %, Wiesen 66 %, Rabatten 87 %, Hecken 83 %,
Gehölzflächen 61 %, Beläge 52 %, roofs 77 %. **The single categories stay poor.** The
answers repair how much ground is counted, not what it is: that is the mix inside the
garden, which no public layer divides.

**By size of the parcel**, inventory total with the answers: under 0.5 ha (43 parcels)
33 %; 0.5 to 2 ha (23) 29 %; 2 ha and more (13) 14 %. The error does not grow with the
parcel.

**Per kind of ground, where it is maintained** — the m² the survey records on it against
the estimate; what the tool states as «if maintained».

| Kind | Parcels | Recorded | Typical error | Sum | Median parcel | Surveyed / estimated, middle half |
|---|---|---|---|---|---|---|
| Green | 68 | 18.5 ha | 14 % | 0 % | 10 % | 0.76–1.10 |
| Paved | 32 | 4.2 ha | 39 % | − 1 % | 34 % | 0.82–1.52 |
| Roofs | 16 | 3.0 ha | 50 % | − 3 % | 41 % | 0.64–1.43 |
| Forest | 7 | 1.8 ha | 1 % | 0 % | 1 % | – |
| Farmland no farm declares | 6 | 1.1 ha | 12 % | − 5 % | 10 % | – |

- **Green ground is the firm part:** how much of a parcel's garden and lawn is in the
  inventory is known to about a tenth without asking anyone.
- **Yards and roofs are not:** where they are maintained, 40 to 50 % of error remains —
  the survey records the forecourt but not the car park, one roof but not the next.
- **Forest and farmland look exact here and are not** — seven and six parcels, on which
  the kind happens to be recorded in full. The hold-out below shows the other case.

## Per care profile

The BBL standard's own level: the 44 care profiles, one step below the nine categories.
The tool divides every category it estimates on a public class into its profiles, by the
shares the survey shows on such ground. Measured per parcel, with the answers, on the
profiles of at least half a hectare:

| Profile | Category | Parcels | Surveyed | Typical error | Sum |
|---|---|---:|---:|---:|---:|
| Blumenwiese grossflächig | Wiesen | 12 | 5.06 ha | 120 % | − 14 % |
| Blumenwiese kleinflächig | Wiesen | 36 | 4.82 ha | 77 % | + 2 % |
| Betonplatten, Verbund-, Natursteine | Beläge | 46 | 2.16 ha | 89 % | − 10 % |
| Gebrauchsrasen kleinflächig | Rasen | 16 | 1.94 ha | 137 % | 0 % |
| Asphaltbelag | Beläge | 12 | 1.76 ha | 117 % | − 18 % |
| Wald | Gehölzflächen | 5 | 1.65 ha | 42 % | − 20 % |
| Chaussierung | Beläge | 34 | 1.60 ha | 121 % | − 1 % |
| Dachbegrünung, extensive Staudenmischsaat | Roofs | 25 | 1.56 ha | 95 % | − 2 % |
| Gehölzrabatte mit Bodendecker | Gehölzflächen | 34 | 1.35 ha | 128 % | − 5 % |
| Blumenrasen | Rasen | 26 | 1.06 ha | 119 % | − 9 % |
| Wildhecke | Hecken | 18 | 0.89 ha | 117 % | − 3 % |
| Staudenmischpflanzung, intensiv | Rabatten | 29 | 0.82 ha | 125 % | − 14 % |
| Anderes | Anderes | 10 | 0.78 ha | 242 % | + 45 % |
| Staudenmischpflanzung, extensiv | Rabatten | 47 | 0.70 ha | 112 % | − 24 % |
| Steildach | Roofs | 3 | 0.70 ha | 180 % | − 20 % |
| Gehölzrabatte | Gehölzflächen | 44 | 0.53 ha | 113 % | − 4 % |

All 39 profiles in use: `by_parcel.profiles` in `model/evaluation_responsibility.json`.

- **For a single parcel the profile cannot be had from the public layers.** An estimate of
  nothing scores 100 %; 35 of the 39 profiles are above that. The tool gives every parcel
  the average mix of profiles, and the mix of a parcel is its own: one has a large
  meadow, the next a lawn. Only Wald, which the habitat map shows as forest, is found
  (42 %).
- **Summed over many parcels the profiles come out roughly right:** the twelve largest are
  between − 20 % and + 2 %. As quantities for a whole portfolio they can serve; as the
  inventory of one parcel they cannot. The exception is «Anderes» (+ 45 %): nine tenths
  of it is one sheep pasture at one Standort, recorded on public lawn and grassland, and
  the table hands a share of it to every lawn
  ([review](research/EXPERT-REVIEW.md#geodata-and-domain)).
- **Nothing in the two layers tells the profiles of a category apart.** Small against
  large lawn is a size, Formhecke under or over 1.5 m a height, intensive against
  extensive planting a decision of the gardener
  ([BBL-TARGET-TAXONOMY.md](BBL-TARGET-TAXONOMY.md)). The profile needs the aerial image
  for what can be seen, rules for size and height, and a person for the rest.

The tool states the profiles all the same, each with this error, because the profile is
the level the inventory is kept in.

## Standorte the table has never seen

Three Standorte in Vaud, on six parcels the main app does not hold, were never used for
learning. Answers read from the survey of each parcel, as above.

| Standort | Parcels | Area | Surveyed | Estimated with the answers | Green ground only |
|---|---|---|---:|---:|---:|
| Agroscope, Nyon | 3 | 51.2 ha | 46 680 m² | 80 752 m² (+ 73 %) | 2 025 m² |
| Cinémathèque, Penthaz | 2 | 1.1 ha | 9 019 m² | 8 894 m² (− 1 %) | 5 225 m² |
| Météo Suisse, Payerne | 1 | 13.2 ha | 21 484 m² | 29 724 m² (+ 38 %) | 22 308 m² |

Over the three: typical error 55 %, sum + 55 % (vegetated ground 51 %, paved ground and
roofs 57 %). The tool of hypothesis 1 had 38 % and + 29 % on the same Standorte.

The compact site is hit; the two large ones are not. At Nyon the survey records 27 % of
8.5 ha of forest, 17 % of the green ground and 24 % of the 7.3 ha of farmland no farm
declares: each a «yes» by the rule, each counted in full. Here the maintained ground is a
part of the parcel, and no yes or no says which part.

**What the table has seen.** The most forest any learning parcel has maintained is
0.96 ha, the most farmland no farm declares 0.80 ha, the most green ground 2.7 ha; the
Nyon parcels hold several times that. The tool now states this limit with every estimate
that passes it (`warnings` in `estimate.json`): all three Nyon parcels are flagged, the
other three are not — nor is Payerne's + 38 %, which the flag does not explain. Of the 79
learning parcels 9 are flagged when estimated without their own Standort.

## How much hangs on the answers

- **They come from the survey.** A person would give them without having seen it; a wrong
  or an unsure answer was not tested. Per parcel, yes was read for paved ground on 32 of
  79, for roofs on 16, for forest on 7, for farmland no farm declares on 6.
- **The threshold matters for paved ground and roofs, not for the rest.** Reading yes
  from a tenth recorded instead of a quarter (per Standort): total 29 %, vegetated 29 %,
  paved ground and roofs 75 %. From a half: 19 %, 30 %, 37 %. The cases in between —
  «partly» — are what limit 3 fails on.
- **The sums come out 7 to 14 % low.** By construction: where the answer is no, the
  little that is recorded all the same is dropped.

## Public data in place of an answer

**Declared farm use.** Farms declare the ground they work, per area and year
([DATA-SOURCES.md](research/DATA-SOURCES.md#agricultural-land-use-nutzungsflächen)). On
the learning parcels 33.2 ha are declared; 1.3 % of that is in the survey. On the
hold-out it is 0.3 % of 29.6 ha at Nyon and 0.9 % of 9.1 ha at Payerne. **Declared ground
is left out of every estimate.**

The plan went further: all other farmland was to count as maintained, in place of the
fourth answer. On the learning parcels that holds — 76 % of the 1.5 ha nobody declares is
in the survey, and the scores stay where they were (total 20 %, vegetated ground 28 %),
so the rule adopted it. On the hold-out it does not: 24 % at Nyon, 28 % at Payerne.
**The tool therefore asks for the farmland no farm declares**, like the other kinds. This
departs from the rule of the plan, on the evidence of the hold-out.

**Building rights.** Four learning parcels carry a building right (Baurecht) on 0.88 ha.
2 % of that ground is in the survey, against 26 % of the rest of the same parcels. And of
the 17 federal parcels of the data set that carry no element at all (11.9 ha):

| | Parcels | Area |
|---|---|---|
| lie entirely under building rights | 3 | 2.1 ha |
| are declared by a farm (91 % of the parcel) | 1 | 7.3 ha |
| neither | 13 | 2.5 ha: roofs 0.92, green 0.65, forest 0.58, paved 0.36 |

So public data explain why 9.4 of those 11.9 ha carry no survey. As the plan set out, the
tool states the area under a building right and does not leave it out; the evidence says
it should, which is the next thing to test.

## By region and by period of survey

Typical error of the inventory total, per Standort as committed.

| | Units | No answers | Four answers |
|---|---|---|---|
| Agglomeration of Bern | 48 | 40 % | 22 % |
| Elsewhere | 6 | 123 % | 14 % |
| Surveyed 2013–2016 | 15 | 67 % | 30 % |
| Surveyed 2017–2021 | 17 | 64 % | 30 % |
| Surveyed 2022–2025 | 22 | 47 % | 16 % |

The gap between the regions, which stage 1 could not explain, is a gap in what is
maintained: with the answers it closes. The older surveys stay weaker than the recent
ones.

## What the tool delivers now

```
python -m greeninv CH838380456807                             # Château de Prangins, not surveyed
python -m greeninv CH838380456807 --maintained paved roofs    # if someone says so
```

One EGRID in, the estimate for that parcel out. Untold, the tool counts the green ground
only: 15 856 m² of inventory on 18 716 m² of public garden and pond (typical error 14 %;
middle half 12 098 to 17 506 m²). Beside it, it states what each other kind would add
where it is maintained: 2 264 m² on the paved ground, 998 m² on the roofs, 914 m² in the
forest. With `--maintained` these go into the total, which then carries the errors of the
table per parcel.

On the six surveyed examples of [`out/`](../out/README.md) — answers read from the survey
of the parcel, table learned without its Standort:

| Parcel | Hypothesis 1 | Now | Surveyed |
|---|---:|---:|---:|
| Bern, Parlamentsgebäude | 1 982 m² | 6 643 m² | 11 866 m² |
| Bern, Verwaltungszentrum Guisanplatz | 10 587 m² | 1 884 m² | 2 468 m² |
| Zürich, Landesmuseum | 5 843 m² | 2 332 m² | 3 449 m² |
| Kehrsatz, Landsitz Lohn | 16 241 m² | 20 625 m² | 23 723 m² |
| Bern, Beatrice-von-Wattenwyl-Haus | 1 227 m² | 1 070 m² | 792 m² |
| Ittigen, Verwaltungszentrum UVEK | 9 901 m² | 9 291 m² | 10 657 m² |

Five of six are closer. At the Parlamentsgebäude roofs and paving are recorded in full,
where the table expects about half: the remaining error of limit 3. At Guisanplatz
5 029 m² lie under a building right.

## What follows

1. **The green ground can be estimated now**, per EGRID, without any answer: 14 %
   typically, a tenth in the median. That is the part of the missing inventory this test
   can deliver today — on parcels of which the whole garden is maintained.
2. **For a compact parcel, a few questions replace most of the rest:** are the paved
   areas maintained, the roofs, the forest, the farmland no farm declares? They can be
   answered from a desk and stored per EGRID.
3. **Where a parcel holds more of a kind than the table has seen, a yes or no is not
   enough.** Research stations, airfields, farms: there the maintained ground is a part of
   the parcel. The parcel of the cadastre stays the only geometry of the tool; such
   estimates are flagged. Two ways on, both per EGRID: a share per kind instead of yes or
   no («about a quarter of the forest»), or a rule that finds the maintained part inside
   the parcel from public data, such as the distance to the buildings — to be tested
   against the maintenance perimeters of the surveyed Standorte, which are the truth for
   it and not an input.
4. **Paved ground and roofs need a finer answer than yes or no** — «all», «the paths and
   forecourts only» — or the 50 % is accepted. A model on the aerial images does not help
   here: the image shows the yard, not who sweeps it.
5. **Stage 2 has a narrower and clearer job:** the mix inside the green ground, down to
   the care profile. Rasen, Wiesen, Rabatten and Hecken are at 66 to 92 % with or without
   answers, their profiles above 100 %. Its labels: the
   federal survey, and the registers of Zürich and Luzern
   ([DATA-SOURCES.md](research/DATA-SOURCES.md#city-registers-zürich-and-luzern)).
6. **Leave ground under a building right out** — as a hypothesis of its own, since the
   plan only allowed stating it.
7. **Test it blind.** Real answers from the Bundesgärtnerei for some parcels, given
   without looking at the survey; and more parcels outside Bern.

## Limits of this result

- Not a blind test: the hypothesis was written knowing the result of stage 1 and the
  method review's exploratory figures (total 26 %, Beläge 43 %, vegetated ground 42 %
  without answers), and one parcel had been looked at for building rights.
- The answers were read from the survey they are scored against. That tests whether a
  few answers are enough, not whether they can be had.
- Two things were changed after the first run of this test, both stated above: the
  farmland no farm declares is asked instead of counted, and the tool's table and errors
  are per parcel instead of per Standort. The figures of the committed test are unchanged.
- 79 parcels in 54 units, six units outside the Bern agglomeration; forest on ten units,
  farmland on six, building rights on four parcels; a hold-out of three Standorte.
- The farm declarations are those of 2025; the surveys date from 2013 to 2025.
- Trees are not part of this hypothesis; their estimate is unchanged.
