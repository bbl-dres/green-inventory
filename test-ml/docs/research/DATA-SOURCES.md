# Public data sources

The public data the test can draw on, how to get it, and — where it was measured — how it
compares with the surveyed inventory. State of 30 November 2026. Companion to
[FINDINGS.md](FINDINGS.md).

## Overview

| Source | What it gives | Geometry | Access | Role in the test |
|---|---|---|---|---|
| SWISSIMAGE 10 cm (swisstopo) | aerial images, RGB | raster, 0.1 m | download (STAC), WMS, WMTS | input of the model |
| Amtliche Vermessung, parcels | parcel outline, EGRID | polygons | federal API | the frame of every estimate |
| Amtliche Vermessung, Bodenbedeckung | buildings, roads, paved, garden, forest, water | polygons | WFS (geodienste.ch) | estimate without a model; buildings and roads for training |
| Habitat Map of Switzerland v1.2, ground layer (WSL / BAFU) | habitat type per area | polygons | download per canton, API | adds lawn classes and forest types; in towns mostly the land cover again |
| Habitat Map v1.2, trees and shrubs | tree crowns and shrubs outside forest, with height | polygons | download, API | trees, crowns, hedges |
| swissSURFACE3D Raster, swissALTI3D (swisstopo) | surface and terrain height | raster, 0.5 m | download (STAC) | height above ground, for hedges and woody areas |
| SWISSIMAGE RS (swisstopo) | aerial image strips with near-infrared | raster, 0.1 m | on order only | **not used** |

The swisstopo products are free to use, also commercially, with the source named. The
habitat map's catalogue entry points to the open terms of opendata.swiss. The land cover
is published by the cantons under their own terms.

## SWISSIMAGE 10 cm

| | Flights 2017–2025 | Flights from 2026 |
|---|---|---|
| Bands | red, green, blue (3 × 8 bit) | red, green, blue, near-infrared (4 × 8 bit) |
| Geometry | orthophoto on the terrain model: buildings and trees lean, roofs are displaced from their footprints | true orthophoto on the surface model |
| Ground resolution | 0.1 m in the lowlands and main Alpine valleys, 0.25 m in the Alps | 0.1 m, 0.2 m in the Alps |
| Positional accuracy | ± 0.15 m (standard deviation) at 0.1 m | the same |
| Tile | 1 km × 1 km, 10 000 × 10 000 pixels, LV95 | the same |
| File | cloud-optimised GeoTIFF, JPEG, 57–70 MB (headers read) | DEFLATE, 394 MB (header read) |

- **Update:** every three years. The year of a tile is the flight year of the image that
  covers at least 70 % of it; the day is not published per tile.
- **Download:** `https://data.geo.admin.ch/api/stac/v1/collections/ch.swisstopo.swissimage-dop10`,
  one item per tile and year (`swissimage-dop10_<year>_<east km>-<north km>`), each with a
  0.1 m and a 2 m file. The files answer range requests, so a window around a Standort can
  be read without downloading the tile.
- **Services:** WMS `https://wms.geo.admin.ch/`, layer `ch.swisstopo.swissimage` (current
  mosaic; the crops in the findings come from it). Earlier years: WMTS layer
  `ch.swisstopo.swissimage-product`, one timestamp per year.
- **Terms:** free geodata of swisstopo; «© swisstopo» has to be named.

**Flight years at the surveyed Standorte** (catalogue queried at each of the 72 Standorte
with polygons):

| Flight years at 10 cm | Standorte | Labelled area | Where |
|---|---|---|---|
| 2018, 2021, 2024 | 64 | 28.2 ha | canton Bern |
| 2019, 2022, 2025 | 4 | 3.0 ha | Thurgau, Schaffhausen, Zürich |
| 2020, 2023 | 3 | 4.6 ha | Vaud (Penthaz, Payerne), Fribourg |
| 2020, 2023, 2026 | 1 | 4.7 ha | Vaud (Nyon) |

Every Standort has two or three flights at 10 cm. Only Nyon has a 2026 tile, the first
with near-infrared and without displaced roofs; if the cycle holds, Bern follows in 2027.

### Why not SWISSIMAGE RS

SWISSIMAGE RS carries four bands at 16 bit, as orthorectified image strips, not as a
mosaic. Swisstopo's product page says it cannot be downloaded; it is ordered by e-mail
and, according to the help line, delivered on a hard drive. The test should be repeatable
by anyone with a browser, so it does without. What is lost: the near-infrared band, the
usual means of telling living vegetation from everything else. Earlier Swiss projects
found the loss small (see [RELATED-PROJECTS.md](RELATED-PROJECTS.md)).

## Parcels

Both layers were queried at the same points through
`https://api3.geo.admin.ch/rest/services/all/MapServer/identify`.

| | `ch.swisstopo-vd.amtliche-vermessung` | `ch.swisstopo-vd.stand-oerebkataster` |
|---|---|---|
| What it is | OpenData-AV; the layer [`fetch_parcels.mjs`](../../../prototype-main/scripts/fetch_parcels.mjs) uses | availability of the ÖREB cadastre, per parcel |
| Test point (Lützelflüh BE) | polygon, 119 vertices, EGRID CH280546351669 | polygon, 119 vertices, the same EGRID |
| Control in Bern | parcel 236 | the same parcel |
| Nyon, Penthaz, Payerne (Vaud) | **no result** | **parcel returned**, with EGRID |
| Parcel number, EGRID | yes | yes |
| Municipality | BFS number only | name and BFS number |
| Canton | abbreviation | name |
| Further | numbering area, link to the cantonal geoportal | link to the ÖREB extract |

The ÖREB layer is the better source for the test, and it would give the three Vaud
Standorte of the main app the parcels they lack today
([DATAMODEL.md](../../../prototype-main/docs/DATAMODEL.md), Section 4.1). Whether the two
layers agree everywhere was not checked beyond these five points.

## Official land cover (Bodenbedeckung)

The cantons publish the official survey through a joint service:
`https://geodienste.ch/db/av_0/deu` (WFS), feature type `ms:LCSF`, with the attributes
`Art`, `Qualitaet`, `BFSNr`, `GWR_EGID`, `Kanton`. A window of 150 m × 150 m in central Bern
returned 47 polygons without a login:

| `Art` | Polygons |
|---|---|
| Gebaeude | 29 |
| uebrige_befestigte | 7 |
| Trottoir | 6 |
| Strasse_Weg | 3 |
| Gartenanlage | 2 |

The land cover tiles the ground without gaps and tells buildings, traffic surfaces, other
paved ground, garden, forest and water apart. A garden is one polygon: lawn, beds and
hedges inside it are not distinguished. Tested for Bern only. The related project
[landcover-survey](https://github.com/bbl-dres/landcover-survey) works with this data per
parcel.

## Habitat Map of Switzerland v1.2

Produced by WSL for the BAFU; version 1.2 was completed in December 2025. It maps the
habitats of the TypoCH classification (Delarze et al. 2015) without gaps, 84 types or
groups, and consists of two data sets:

| | Ground layer | Trees and shrubs outside forest (v1.0) |
|---|---|---|
| Map layer | `ch.bafu.lebensraumkarte-schweiz` | `ch.bafu.lebensraumkarte-schweiz_gehoelze` |
| Content | one habitat type per polygon | tree crowns (over 3 m) and shrubs or hedges (0.5–3 m) |
| Attributes | TypoCH code and name, method, probability (low, medium, high; set for modelled types only), cover (share of the polygon the type takes) | crown area, maximum and mean height, volume above 3 m, complexity index, centre |
| Made from | 1 m aerial images in four bands, segmented; rules, distribution models and existing maps | laser scanning (swissSURFACE3D), crowns by watershed segmentation |

- **Download:** `https://data.geo.admin.ch/api/stac/v1/collections/ch.bafu.lebensraumkarte-schweiz`,
  one file geodatabase per canton (Bern 1.3 GB, Basel-Stadt 20 MB). Both layers also answer
  the identify request of the federal API.
- **Scale:** valid from 1:25 000 according to the layer's metadata.
- **Citation:** Price, B., Kolecka, N., Ginzler, C., Rüetschi, M., Allemann, R., Bubula, E.,
  Joseph, C. (2025). The Habitat Map of Switzerland v1_2 2025. EnviDat.
  doi:10.16904/envidat.723.

**How towns are mapped.** The data description says that settlement areas (places of 100
inhabitants or more) are not modelled like the open land: there the map is «largely based
on a combination of TLM, AV (new in V1.2), and LN data», adjusted with vegetation indices.
The official land cover is translated class by class — Gebäude to «9.2 Bauten», Strasse,
Weg and Trottoir to «9.3 Verkehrswege», Gartenanlage to «8.2.3 Hackfruchtacker
(Sommerkultur), Garten». On top of that the map adds:

- three lawn classes, «Rasen, dynamisch / mittel dynamisch / nicht dynamisch», by how much
  the greenness changes between April, July and October (satellite images at 3 m, 2021);
- a class «Gründach»: a roof segment with more than 20 flat pixels and a mean vegetation
  index above 0.2;
- the trees and shrubs of the second data set.

### Measured against the survey

**Ground layer.** A point inside each of 331 surveyed polygons (at least 25 m², circles
left out, up to 45 per category) was looked up.

| Habitat type at the surveyed polygon | Share of the 331 |
|---|---|
| 8.2.3 Hackfruchtacker (Sommerkultur), Garten | 51 % |
| 9.2 Bauten | 18 % |
| 9.0.2 Versiegelte vegetationslose Fläche | 12 % |
| Grassland other than lawn (4, 4.0, 4.5.x) | 6 % |
| Forest (6.x) | 5 % |
| Lawn classes (Rasen, dynamisch …) | 4 % |
| Other | 4 % |

| Surveyed category | Most frequent habitat types |
|---|---|
| Rasen | 71 % Garten |
| Wiesen | 62 % Garten |
| Rabatten | 71 % Garten |
| Hecken | 58 % Garten |
| Gehölzflächen | 53 % Garten, 16 % sealed, 7 % forest |
| Beläge | 40 % Garten, 36 % sealed, 16 % Bauten |
| Roofs | 93 % Bauten; none of the 45 as Gründach |

The 192 habitat polygons that were hit have a median area of 1 398 m² (a tenth under
149 m², a tenth over 8 438 m²); the surveyed polygons have a median of 17.6 m². In the
open land the habitat map is finely divided; on these properties it is as coarse as the
land cover it takes over, and it follows a different logic — what grows, not how it is
maintained.

**Trees and shrubs.** The same look-up in the second data set:

| Surveyed | Sample | With a tree or shrub feature at the point | Of which |
|---|---|---|---|
| Trees (points with a species) | 120 | 74 % | 71 Einzelbaum, 18 Gebüsche |
| Hecken, polygons of at least 25 m² | 60 | 58 % | 27 Einzelbaum, 8 Gebüsche |
| Gehölzflächen, at least 25 m² | 60 | 55 % | 22 Einzelbaum, 11 Gebüsche |
| Rasen and Wiesen, as a check | 60 | 20 % | 12 Einzelbaum |
| Beläge, as a check | 40 | 13 % | 4 Einzelbaum, 1 Gebüsche |

Three quarters of the surveyed trees are found, each with a crown area and a height the
survey does not have. Hedges are met less well, and mostly as «Einzelbaum» — tall hedges,
or hedges under tree crowns. The checks show the other side: a fifth of the lawn and
meadow points lie under a mapped crown.

Both look-ups convert the stored coordinates with the approximate formulas of the main
app (about a metre), which is why small polygons were left out; they count polygons, not
area.

## Heights

`ch.swisstopo.swisssurface3d-raster` (surface, 0.5 m) and `ch.swisstopo.swissalti3d`
(terrain, 0.5 m and 2 m) are in the same download catalogue as the images. Their
difference is the height above ground: near zero for lawn and paving, 0.5 to 3 m for
hedges, more for trees and buildings. The habitat map's tree and shrub layer is built from
the same laser data and delivers the result as objects. Not downloaded or tested yet.

## Sources

- [SWISSIMAGE 10 cm](https://www.swisstopo.admin.ch/de/orthobilder-swissimage-10-cm) and
  [SWISSIMAGE RS](https://www.swisstopo.admin.ch/de/orthobilder-swissimage-rs), swisstopo
- [Terms of use for free geodata](https://www.swisstopo.admin.ch/de/nutzungsbedingungen-kostenlose-geodaten-und-geodienste), swisstopo
- [geo.admin.ch API documentation](https://docs.geo.admin.ch/)
- [Habitat Map of Switzerland v1.2](https://www.envidat.ch/metadata/the-habitat-map-of-switzerland-v1_2-2025),
  EnviDat, with the data description of December 2025
- [The Habitat Map of Switzerland: continual improvement](https://www.wsl.ch/en/projects/habitat-map-switzerland/), WSL
