# Examples

Real sites of the BBL, estimated by the tool from public layers alone. Written by
`python src/examples.py`; do not edit by hand.

The sites come from the [building documentation](https://www.bbl.admin.ch/de/bautendokumentationen)
the BBL publishes and were chosen to differ: dense inner city, historic garden, country
estate, office campus, research farm, sports grounds, forest; Bern, Zürich, the Jura,
Vaud and Ticino. Each was located by its address through the federal search service; the
parcel under that point is the one shown. A site often lies on several parcels, and
whether the whole parcel is federal ground was not checked.

**How to read it.** «Estimated» is what the tool expects a field survey to record;
«surveyed» is what the survey did record, where there is one. A surveyed parcel is
estimated with a table learned without its own Standort, so the two columns are a fair
comparison. No figure passed the limits of [PLAN.md](../docs/PLAN.md): for a single
parcel the typical error is about half ([RESULTS.md](../docs/RESULTS.md)). The gaps
below show why — the public layers do not know how much of a parcel the Bundesgärtnerei
looks after.

Each folder holds `estimate.json`, `draft.geojson` and `preview.jpg`; the
[README](../README.md#use) says what is in them.

| Site | Ground | Parcel | Area m² | Public layers | Inventory m², estimated | surveyed | Trees, estimated | surveyed |
|---|---|---|---:|---|---:|---:|---:|---:|
| [Bern, Parlamentsgebäude](CH294676423526/preview.jpg) | inner city: building, terrace, paving | Bern 823, Bern<br>[`CH294676423526`](CH294676423526/) | 12 190 | Gebäude 52 %, Versiegelt / Verkehr 46 % | 1 982 | 11 866 | 0 | 12 |
| [Bern, Beatrice-von-Wattenwyl-Haus](CH867646354917/preview.jpg) | terraced historic garden in the old town | Bern 202, Bern<br>[`CH867646354917`](CH867646354917/) | 2 171 | Garten 59 %, Gebäude 35 %, Versiegelt / Verkehr 7 % | 1 227 | 792 | 7 | 51 |
| [Bern, Verwaltungszentrum Guisanplatz](CH208835944617/preview.jpg) | large office complex, mostly built over and paved | Bern 586, Bern<br>[`CH208835944617`](CH208835944617/) | 41 424 | Versiegelt / Verkehr 51 %, Gebäude 44 %, Garten 5 % | 10 587 | 2 468 | 16 | 72 |
| [Ittigen, Verwaltungszentrum UVEK](CH534698358190/preview.jpg) | modern office campus at a forest edge | Ittigen 7290, Bern<br>[`CH534698358190`](CH534698358190/) | 23 608 | Gebäude 37 %, Garten 28 %, Versiegelt / Verkehr 18 % | 9 901 | 10 657 | 33 | 69 |
| [Kehrsatz, Landsitz Lohn](CH853546793520/preview.jpg) | country estate: park, old trees, meadows | Kehrsatz 165, Bern<br>[`CH853546793520`](CH853546793520/) | 24 592 | Garten 39 %, Rasen 36 %, Versiegelt / Verkehr 15 % | 16 241 | 23 723 | 132 | 129 |
| [Zürich, Landesmuseum](CH385599917023/preview.jpg) | museum between station and city park | Zürich AA8090, Zürich<br>[`CH385599917023`](CH385599917023/) | 18 938 | Versiegelt / Verkehr 48 %, Gebäude 38 %, Garten 14 % | 5 843 | 3 449 | 27 | 26 |
| [Zürich-Affoltern, Agroscope Reckenholz](CH688999917961/preview.jpg) | research station: trial fields, greenhouses | Zürich AF5430, Zürich<br>[`CH688999917961`](CH688999917961/) | 196 857 | Grünland 76 %, Versiegelt / Verkehr 9 %, Gebäude 7 % | 21 122 | — | 172 | — |
| [Winterthur, Sammlung «Am Römerholz»](CH956420780849/preview.jpg) | villa with garden and woodland | Winterthur ST8332, Zürich<br>[`CH956420780849`](CH956420780849/) | 22 177 | Rasen 36 %, Wald 34 %, Garten 10 % | 13 295 | — | 73 | — |
| [Magglingen, Bundesamt für Sport](CH694619613555/preview.jpg) | sports buildings in the Jura forest | Biel/Bienne 5551, Bern<br>[`CH694619613555`](CH694619613555/) | 48 077 | Wald 65 %, Versiegelt / Verkehr 19 %, Gebäude 10 % | 21 319 | — | 44 | — |
| [Prangins, Château de Prangins](CH838380456807/preview.jpg) | castle with kitchen garden and park | Prangins 201, Vaud<br>[`CH838380456807`](CH838380456807/) | 24 517 | Garten 76 %, Versiegelt / Verkehr 13 %, Gebäude 6 % | 17 537 | — | 128 | — |
| [Tenero, Centro sportivo nazionale](CH557102990796/preview.jpg) | sports fields on the lake | Tenero-Contra 965, Ticino<br>[`CH557102990796`](CH557102990796/) | 53 354 | Garten 60 %, Versiegelt / Verkehr 30 %, Gebäude 10 % | 31 752 | — | 135 | — |

Aerial images © swisstopo. Habitat map: WSL / BAFU. Parcels: Amtliche Vermessung.
