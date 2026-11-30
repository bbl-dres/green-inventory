# Target taxonomy: the BBL standard

What the test is asked to reproduce: the classes of the BBL «Standard Grünflächenunterhalt»
that the field survey gives to every surveyed area. State of 30 November 2026.

**In short.** Every polygon of the inventory carries one **care profile** (Pflegeprofil).
There are 44 profiles for areas, in nine **categories**; 39 are in use. The profile says
what the ground is and, through the BBL standard, how it is maintained. Stage 1 of the test
estimates categories; profiles are the survey's own class and the target of later stages.
Points (trees, planters, small structures) have a second list of 22 profiles and are
secondary for now.

## Sources

| What | Where |
|---|---|
| The surveyed polygons: 3 282, 40.49 ha | [`maintenance_polygons.geojson`](../../prototype-main/data/maintenance_polygons.geojson) |
| The surveyed points: 2 736 | [`maintenance_points.geojson`](../../prototype-main/data/maintenance_points.geojson) |
| The profiles with their category | [`care_profiles.json`](../../prototype-main/data/care_profiles.json) (code lists `idPPy` for areas, `idPP` for points) |
| What each profile is and how it is maintained | BBL, *Standard Grünflächenunterhalt*, 10 February 2025: [Markdown](reference/BBL-Standard-Gruenflaechenunterhalt-2025-02.md), [PDF with the pictures](reference/BBL-Standard-Gruenflaechenunterhalt-2025-02.pdf) |

## Levels

| Level | How many | Example | In the data | Role in the test |
|---|---|---|---|---|
| Category | 9 for areas | Wiesen | `category` of the profile; the legend groups of the main app | what stage 1 estimates |
| Profile | 44 for areas, 39 in use | Blumenwiese kleinflächig | `care_profile_fid` of the polygon | the survey's class; target of later stages |
| Attributes | 5 | effort factor 1.2 | on the polygon | not a target |

## The profiles for areas

Counts and areas are measured on the surveyed polygons. «Chapter» is the profile's chapter
in the standard; «–» means the standard does not describe it. «The standard says» is
shortened from its description. **«Told apart by» is a judgement**, not a measurement: what
separates the profile from its neighbours in the same category, and therefore what a
method would need to know.

### Rasen — 251 polygons, 6.02 ha, 14.9 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 1 | Gebrauchsrasen kleinflächig | 2.1.1 | 94 | 31 568 m² | 124 m² | ordinary garden or park lawn; contiguous area as a rule under 500 m², or no large mower possible; mown 16 times a year | size and mower access; mowing regime |
| 2 | Gebrauchsrasen grossflächig | – | 7 | 5 890 m² | 927 m² | – | size and mower access |
| 3 | Strapazierrasen / Sportrasen kleinflächig | – | – | – | – | – | not in use |
| 4 | Strapazierrasen / Sportrasen grossflächig | – | – | – | – | – | not in use |
| 5 | Blumenrasen | 2.1.2 | 150 | 22 735 m² | 45 m² | low-maintenance lawn with many low-growing herbs; mown 4 to 6 times | mowing regime, share of herbs |

### Wiesen — 297 polygons, 12.77 ha, 31.5 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 6 | Blumenwiese kleinflächig | 2.2.1 | 239 | 67 766 m² | 147 m² | flower-rich meadow, two cuts a year; contiguous area under about 500 m², or no large mower possible | size and mower access; from lawn by the height of growth in summer |
| 7 | Blumenwiese grossflächig | 2.2.2 | 42 | 58 054 m² | 883 m² | the same over about 500 m²; mown with motor mower or tractor | size and mower access |
| 8 | Feuchtwiese | 2.2.3 | 3 | 42 m² | 13 m² | meadow on ground that is moist all year; one cut from 15 September | wetness of the ground; too few examples |
| 43 | Saumvegetation / Säume von Hecken | 2.2.4 | 10 | 722 m² | 47 m² | herbaceous strip, ideally 3 m wide along hedges; one cut a year | position along a hedge |
| 44 | Magerrasen | 2.2.5 | 3 | 1 126 m² | 188 m² | far less vigorous than Blumenrasen, drought-adapted flora on lean substrate; one cut a year | substrate and flora; too few examples |

### Rabatten — 586 polygons, 1.98 ha, 4.9 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 9 | Wechselflor | – | 12 | 294 m² | 27 m² | – | planting |
| 10 | Grab | – | – | – | – | – | not in use |
| 11 | Beetrosen | 2.3.1 | 29 | 258 m² | 1 m² | bedding roses; care-intensive | planting |
| 12 | Moorbeet | 2.3.2 | 6 | 472 m² | 64 m² | long-lived woody plants such as rhododendron, on acid substrate | planting; too few examples |
| 13 | Staudenmischpflanzung, extensiv | 2.3.3 | 284 | 7 935 m² | 11 m² | mixed perennials, mainly easy-care plants; weeded 3 times | planting and intensity of care |
| 14 | Staudenmischpflanzung, intensiv | 2.3.4 | 250 | 10 121 m² | 5 m² | mixed perennials of high aesthetic quality, in the style of English borders; weeded 5 times | planting and intensity of care |
| 15 | Ruderalfläche | 2.3.5 | 5 | 689 m² | 89 m² | native perennials on nutrient-poor substrate (gravel), sparse at first | substrate; too few examples |

### Hecken — 441 polygons, 1.50 ha, 3.7 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 16 | Formhecke, Höhe unter 1.5 m | 2.4.1 | 267 | 3 192 m² | 8 m² | clipped hedge or single topiary, about 1.5 m or lower; maintained without ladders | height |
| 17 | Formhecke, Höhe über 1.5 m | 2.4.2 | 95 | 2 365 m² | 10 m² | the same, about 1.5 m or higher; ladders needed | height |
| 18 | Wildhecke | 2.5.4 | 79 | 9 489 m² | 81 m² | native shrubs and small to medium trees in natural form | natural form, width |

### Gehölzflächen — 830 polygons, 6.18 ha, 15.3 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 19 | Gehölzrabatte | 2.5.1 | 513 | 6 255 m² | 2 m² | single shrub or bed of woody plants, mainly shrubs, without ground cover | appearance; mostly single shrubs |
| 20 | Bodendecker | 2.5.2 | 93 | 3 446 m² | 18 m² | planting of low ground-covering woody plants or perennials | appearance |
| 21 | Gehölzrabatte mit Bodendecker | 2.5.3 | 198 | 15 215 m² | 22 m² | woody bed with ground cover planted beneath | the planting beneath, hidden from above |
| 22 | Parkwald | – | 6 | 3 315 m² | 360 m² | – | too few examples |
| 23 | Wald | – | 20 | 33 602 m² | 937 m² | – | appearance |

### Spezielle Bepflanzungsformen (roofs) — 129 polygons, 3.12 ha, 7.7 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 24 | Dachbegrünung, extensive Staudenmischsaat | 2.6.2 | 96 | 20 591 m² | 97 m² | greening on flat or slightly sloping roofs, on extensive substrate | position on a roof |
| 38 | Dach, intensiv begrünt | – | 3 | 354 m² | 64 m² | – | position on a roof; too few examples |
| 39 | Flachdach ohne Bewuchs | – | 8 | 2 663 m² | 154 m² | – | position on a roof; too few examples |
| 40 | Steildach | – | 17 | 6 972 m² | 102 m² | – | position on a roof, slope |
| 41 | Dachterrasse | – | 5 | 650 m² | 139 m² | – | position on a roof; too few examples |

### Beläge — 667 polygons, 8.00 ha, 19.8 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 25 | Asphaltbelag | – | 44 | 22 665 m² | 198 m² | – | surface material |
| 26 | Betonplatten, Verbund-, Natursteine | 2.7.1 | 192 | 22 793 m² | 34 m² | surface of concrete slabs, interlocking pavers or natural stone slabs | surface material |
| 27 | Chaussierung | 2.7.2 | 154 | 19 099 m² | 46 m² | gravel surface bound by lime; spontaneous growth is tolerated and mown | surface material |
| 28 | Sand | 2.7.5 | 2 | 32 m² | 16 m² | sandbox | too few examples |
| 29 | Rasengittersteine | 2.7.3 | 61 | 6 930 m² | 84 m² | concrete grid elements, cavities filled and sown with lawn | surface material |
| 30 | Holzhäckselbelag | – | 2 | 126 m² | 63 m² | – | too few examples |
| 31 | Fallschutzplatten / -beläge | – | 1 | 196 m² | 196 m² | – | too few examples |
| 32 | Kunststoff- / Sportbelag | – | – | – | – | – | not in use |
| 33 | Kunstrasen | – | – | – | – | – | not in use |
| 37 | Geröllstreifen und Bollensteine | 2.7.4 | 200 | 5 910 m² | 15 m² | cobbles or coarse gravel, as a rule as protection along façades | position along façades |
| 42 | Naturstein-Pflästerung | – | 11 | 2 238 m² | 69 m² | – | surface material |

### Wasserflächen — 27 polygons, 0.12 ha, 0.3 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 34 | Gewässer, ruhend, naturnah | 2.8.5 | 3 | 971 m² | 136 m² | pond with permanent water, including its vegetated area | too few examples |
| 35 | Brunnen | 2.8.6 | 24 | 195 m² | 1 m² | structure for collecting water | small objects |

### Anderes — 52 polygons, 0.79 ha, 2.0 %

| Code | Profile | Chapter | Polygons | Area | Median | The standard says | Told apart by |
|---|---|---|---|---|---|---|---|
| 36 | Anderes | – | 52 | 7 949 m² | 1 m² | – | nothing: a catch-all |

Two polygons carry no profile.

## What the figures show

- **Few profiles carry the area.** The eight largest hold 69 % of it: Blumenwiese klein- and
  grossflächig, Wald, Gebrauchsrasen kleinflächig, Betonplatten, Blumenrasen, Asphaltbelag,
  Dachbegrünung. Thirteen profiles have less than 0.1 ha, thirteen fewer than ten polygons.
- **The standard covers four fifths.** 26 of the 44 profiles have a chapter; they hold
  3 092 polygons and 31.80 ha (78.5 %). The other 18 hold 188 polygons and 8.69 ha — among
  them Wald, Asphaltbelag and all roofs but one.
- **Each category asks a different question.**

| Within | Profiles differ by | Needs |
|---|---|---|
| Rasen, Wiesen | size of the contiguous area, mower access, mowing regime | a rule on the area, and knowledge of the regime |
| Rabatten | what is planted and how intensively it is cared for | a person |
| Hecken | height (1.5 m), clipped or natural form | height data |
| Gehölzflächen | shrubs, ground cover, woodland | appearance, in part |
| Roofs | greened or not, flat or steep | the building and its roof |
| Beläge | surface material | appearance, in part |

- **The 1.5 m line holds.** Where the survey recorded a height (35 of the 362 Formhecken),
  every «unter 1.5 m» is at most 1.5 m and every «über 1.5 m» at least 1.8 m.
- **The 500 m² line does not, by itself.** 13 of the 94 polygons of Gebrauchsrasen
  kleinflächig are larger than 500 m², and they hold 66 % of its area; for Blumenwiese
  kleinflächig it is 34 of 239 polygons and 53 % of the area. The standard lets mower
  access decide as well, so a size rule alone would relabel most of the large lawns.

## Classes of the test

| Used | Classes | Built from |
|---|---|---|
| Stage 1 ([RESULTS.md](RESULTS.md), [RESULTS-2.md](RESULTS-2.md)) | the nine categories as they are; the profiles within them by the average mix, which per parcel is no estimate ([measured](RESULTS-2.md#per-care-profile)) | – |
| Proposed for a model on the aerial images | grass (18.79 ha, 46.4 %), paved (8.00 ha), woody (6.18 ha), roofs (3.12 ha), beds (1.98 ha), hedges (1.50 ha) | Rasen + Wiesen; Beläge; Gehölzflächen; Spezielle Bepflanzungsformen; Rabatten; Hecken |
| Afterwards, by rule or by a person | profile within the class | height for Formhecken; size and mower access, planting and regime for the rest |

## Attributes beside the profile

Recorded per polygon; they change the work on a profile, not the profile.

| Attribute | Values on the 3 282 polygons |
|---|---|
| `effort_factor` | 1 on 2 877; another value between 0.3 and 2 on 282; empty on 123 |
| `irrigation` | automatisch 98, von Hand 55, nicht erforderlich 260; empty on 2 869 |
| `leaf_clearing` (Lauben) | 1 on 2 679, 2 on 230, 0 on 1; empty on 372. The standard says leaf clearing is stated per profile; what the codes mean is not written down in the data set |
| `winter_service` | Schwarzräumung 18, Gehweg ca. 2 m breit 12; empty on 3 252 |
| `max_height` | on 47 polygons, 35 of them Formhecken |

The Pflegeklasse is recorded per Standort, not per polygon.

## The profiles for points

Secondary for now. 2 736 points in 22 profiles; the unit is the piece.

| Code | Profile | Group | Chapter | Points |
|---|---|---|---|---|
| 1 | Laubbaum, natürlicher Wuchs, grosskronig | Bäume | – | 1 204 |
| 2 | Laubbaum, natürlicher Wuchs, kleinkronig | Bäume | 2.9.5 | 223 |
| 3 | Laubbaum, Kopf- / Formschnitt | Bäume | – | 12 |
| 4 | Strassenbaum, Laub, natürlicher Wuchs, grosskronig | Bäume | – | 81 |
| 5 | Strassenbaum, Laub, natürlicher Wuchs, kleinkronig | Bäume | – | – |
| 6 | Strassenbaum, Laub, Kopf- / Formschnitt | Bäume | – | – |
| 7 | Nadelbaum, natürlicher Wuchs | Bäume | 2.9.6 | 282 |
| 8 | Hochstamm-Obstbaum | Bäume | – | 115 |
| 9 | Schling- und Kletterpflanze | Spezielle Bepflanzungsformen | 2.6.1 | 375 |
| 10 | Mobiles Pflanzgefäss, Dauerbepflanzung | Spezielle Bepflanzungsformen | 2.6.3 | 62 |
| 11 | Mobiles Pflanzgefäss, Wechselflor | Spezielle Bepflanzungsformen | – | 130 |
| 23 | Solitärstrauch | Spezielle Bepflanzungsformen | – | 27 |
| 12 | Abfalleimer | Möbel / Ausstattung | – | 21 |
| 13 | Sitzbank | Möbel / Ausstattung | – | 13 |
| 15 | Spielgerät | Möbel / Ausstattung | – | 1 |
| 16 | Ausstattung | Möbel / Ausstattung | – | 63 |
| 17 | Anderes | Anderes | – | 20 |
| 18 | Asthaufen | Kleinstrukturen | 2.10.1 | 44 |
| 19 | Liegende Baumstämme | Kleinstrukturen | 2.10.2 | 30 |
| 20 | Steinhaufen / Steinlinsen | Kleinstrukturen | 2.10.3 | 22 |
| 21 | Wildbienenhotel | Kleinstrukturen | 2.10.4 | 3 |
| 22 | Nistkasten | Kleinstrukturen | – | 8 |

Trees are 1 917 of the points. The standard describes two of the eight tree profiles; the
most frequent, the large-crowned deciduous tree, has no chapter.

## Where the sources differ

- **Code list and standard.** The code list has 44 profiles for areas and 22 for points;
  the standard has 34 chapters, 26 for areas and 8 for points.
- **Wildhecke** is a hedge in the main app's categories and stands under Gehölzflächen
  (2.5.4) in the standard.
- **Names.** «Staudenmischpflanzung, extensiv / intensiv» is «Extensiv- /
  Intensivstaudenpflanzung» in the standard; «Dachbegrünung, extensive Staudenmischsaat» is
  «Dach, extensiv bepflanzt».
- **Ruderalfläche** has a chapter (2.3.5) with tasks in this edition; the main app's care
  catalogue holds no tasks for it.
- **Chapter numbers** skip in the standard itself (2.8.5, 2.8.6, 2.9.5, 2.9.6).
- **Hedges are measured by their ground area**, not by length or surface.
