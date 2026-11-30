# Examples

Real sites of the BBL, estimated by the tool from public layers alone. Written by
`python -m greeninv.use.examples`; do not edit by hand.

The sites come from the [building documentation](https://www.bbl.admin.ch/de/bautendokumentationen)
the BBL publishes and were chosen to differ: dense inner city, historic garden, country
estate, office campus, research farm, sports grounds, forest; Bern, Zürich, the Jura,
Vaud and Ticino. Each was located by its address through the federal search service; the
parcel under that point is the one shown. A site often lies on several parcels, and
whether the whole parcel is federal ground was not checked.

**How to read it.** A survey records the ground someone is responsible for maintaining.
The **green ground** — garden, lawn — almost always is, so its column needs no further
knowledge: it is what a survey would record there, typically within 14 %. For **paved
ground, roofs, forest and the farmland no farm declares** it differs from parcel to
parcel, and nobody has said for these; the columns «+ if maintained» give what each would
add. Ground a farm declares it works is left out by itself, and the area under a building
right is stated: on surveyed parcels such ground is almost never in the survey.

Six of the parcels are surveyed. For those the tool reads from the survey of the parcel
which kinds are maintained — as a person would say it — and estimates with a table that
has not seen their Standort; «estimated» then stands beside «surveyed». For the others
«estimated» is the green ground alone. Where a parcel holds more of a kind of ground
than any surveyed parcel had maintained, the overview says «beyond what the table has
seen»: there often only a part is maintained, and the figure counts all of it. The
measured errors:
[RESULTS-2.md](../docs/RESULTS-2.md).

**Two vocabularies.** The preview image and the polygons of the draft show the *input*:
outlines and classes of the Habitat Map of Switzerland — «Garten», «Versiegelt /
Verkehr», «Wald». They are not classes of the BBL standard. The *output* is in the BBL's
own classes: `estimate.json` gives m² per category and per care profile, and every
polygon of the draft carries the shares of the BBL categories and profiles a survey
records on such ground. Per parcel the profile figures are not reliable; the file says so.

Each folder holds `estimate.json`, `draft.geojson` and `preview.jpg`; the
[README](../README.md#use) says what is in them.

| Site | Parcel | Area m² | Green ground: inventory m² | + if paved ground is maintained | + if roofs are | + if forest is | + if farmland no farm declares is | Left out or noted | Maintained beside the green ground | Estimated m² | Surveyed m² |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| [Bern, Parlamentsgebäude](CH294676423526/preview.jpg)<br>inner city: building, terrace, paving | Bern 823, Bern<br>[`CH294676423526`](CH294676423526/) | 12 190 | 216 | 3 186 | 3 241 | – | – | – | paved, roofs | 6 643 | 11 866 |
| [Bern, Beatrice-von-Wattenwyl-Haus](CH867646354917/preview.jpg)<br>terraced historic garden in the old town | Bern 202, Bern<br>[`CH867646354917`](CH867646354917/) | 2 171 | 1 070 | 95 | 475 | – | – | – | none | 1 070 | 792 |
| [Bern, Verwaltungszentrum Guisanplatz](CH208835944617/preview.jpg)<br>large office complex, mostly built over and paved | Bern 586, Bern<br>[`CH208835944617`](CH208835944617/) | 41 424 | 1 884 | 13 719 | 11 521 | – | – | 5 029 m² under a building right<br>beyond what the table has seen: paved, roofs | none | 1 884 | 2 468 |
| [Ittigen, Verwaltungszentrum UVEK](CH534698358190/preview.jpg)<br>modern office campus at a forest edge | Ittigen 7290, Bern<br>[`CH534698358190`](CH534698358190/) | 23 608 | 5 726 | 2 846 | 5 587 | 3 565 | – | beyond what the table has seen: roofs | forest | 9 291 | 10 657 |
| [Kehrsatz, Landsitz Lohn](CH853546793520/preview.jpg)<br>country estate: park, old trees, meadows | Kehrsatz 165, Bern<br>[`CH853546793520`](CH853546793520/) | 24 592 | 16 772 | 2 407 | 585 | – | 1 447 | – | paved, farmland | 20 625 | 23 723 |
| [Zürich, Landesmuseum](CH385599917023/preview.jpg)<br>museum between station and city park | Zürich AA8090, Zürich<br>[`CH385599917023`](CH385599917023/) | 18 938 | 2 332 | 6 021 | 4 506 | – | – | – | none | 2 332 | 3 449 |
| [Zürich-Affoltern, Agroscope Reckenholz](CH688999917961/preview.jpg)<br>research station: trial fields, greenhouses | Zürich AF5430, Zürich<br>[`CH688999917961`](CH688999917961/) | 196 857 | 1 337 | 11 164 | 8 873 | – | 24 342 | 137 095 m² declared by a farm<br>beyond what the table has seen: paved, roofs, farmland | not stated | 1 337 | – |
| [Winterthur, Sammlung «Am Römerholz»](CH956420780849/preview.jpg)<br>villa with garden and woodland | Winterthur ST8332, Zürich<br>[`CH956420780849`](CH956420780849/) | 22 177 | 9 851 | 1 525 | 864 | 7 470 | 533 | – | not stated | 9 851 | – |
| [Magglingen, Bundesamt für Sport](CH694619613555/preview.jpg)<br>sports buildings in the Jura forest | Biel/Bienne 5551, Bern<br>[`CH694619613555`](CH694619613555/) | 48 077 | 2 300 | 6 094 | 3 003 | 30 734 | 310 | beyond what the table has seen: forest | not stated | 2 300 | – |
| [Prangins, Château de Prangins](CH838380456807/preview.jpg)<br>castle with kitchen garden and park | Prangins 201, Vaud<br>[`CH838380456807`](CH838380456807/) | 24 517 | 15 856 | 2 264 | 998 | 914 | – | – | not stated | 15 856 | – |
| [Tenero, Centro sportivo nazionale](CH557102990796/preview.jpg)<br>sports fields on the lake | Tenero-Contra 965, Ticino<br>[`CH557102990796`](CH557102990796/) | 53 354 | 26 836 | 10 518 | 3 455 | – | – | beyond what the table has seen: green, paved | not stated | 26 836 | – |

Aerial images © swisstopo. Habitat map: WSL / BAFU. Parcels and building rights: Amtliche Vermessung. Farm use: cantons / BLW.
