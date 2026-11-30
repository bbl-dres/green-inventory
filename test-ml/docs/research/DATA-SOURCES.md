# Public data sources

The public data the test can draw on: who publishes it, how to get it, how it is
classified, and — where it was measured — how it compares with the surveyed inventory.
First written on 30 November 2026 before any code; the taxonomies and the mapping to the
inventory were added the same day, after stage 1; then restructured for developers new to
Swiss geodata and extended by the sources that bear on the open problems. Companion to
[FINDINGS.md](FINDINGS.md); the inventory's own classes are in
[BBL-TARGET-TAXONOMY.md](../BBL-TARGET-TAXONOMY.md).

Every request quoted here was made on 30 November 2026 and answered as stated. Where a
statement rests on a description instead of data, or could not be checked, the text says so.

## Contents

- [Primer](#primer): [who publishes what](#who-publishes-what) · [coordinates](#coordinates) · [identifiers](#identifiers) · [services](#services) · [glossary](#glossary)
- [Recipes and pitfalls](#recipes-and-pitfalls): four requests to copy · [pitfalls](#pitfalls)
- [Overview](#overview) of all sources · [open problems and what bears on them](#open-problems-and-what-bears-on-them)
- [Sources used or compared](#sources-used-or-compared): [SWISSIMAGE 10 cm](#swissimage-10-cm) · [parcels](#amtliche-vermessung-parcels) · [land cover and single objects](#amtliche-vermessung-land-cover-and-single-objects) · [Habitat Map](#habitat-map-of-switzerland-v12)
- [Sources not used yet](#sources-not-used-yet): [heights](#heights-swisssurface3d-swisssurface3d-raster-swissalti3d) · [vegetation height model](#vegetation-height-model-nfi) · [swissTLM3D](#swisstlm3d) · [swissBUILDINGS3D](#swissbuildings3d) · [solar roofs](#solar-roof-data-sonnendachch) · [GWR](#register-of-buildings-and-dwellings-gwr) · [farm land use](#agricultural-land-use-nutzungsflächen) · [planning](#planning-nutzungsplanung-öreb-cadastre-forest-boundaries) · [tree cadastres](#tree-cadastres-of-the-towns) · [city green-space registers](#green-space-registers-of-zürich-and-luzern) · [OpenStreetMap](#openstreetmap)
- [Considered and rejected](#considered-and-rejected)
- [Mapping to the BBL standard](#mapping-to-the-bbl-standard): land cover · habitat map · [city registers](#city-registers-zürich-and-luzern)
- [How good are the public layers as a base?](#how-good-are-the-public-layers-as-a-base)
- [References](#references)

## Primer

### Who publishes what

| Publisher | What | Where |
|---|---|---|
| swisstopo (Bundesamt für Landestopografie) | aerial images, height models, the topographic model, 3D buildings; runs the federal geodata infrastructure for all federal offices | map `map.geo.admin.ch` · API `api3.geo.admin.ch` · downloads `data.geo.admin.ch` · documentation `docs.geo.admin.ch` |
| Other federal offices (BAFU, BFE, BLW, ARE, BFS) | thematic layers on the same infrastructure; the layer name tells the office: `ch.bafu.…`, `ch.bfe.…`, `ch.swisstopo-vd.…` (the survey directorate) | the same API and download catalogue |
| Cantons and municipalities | the official survey (Amtliche Vermessung), zoning, farm data; each canton also has a geoportal of its own | joint portal `geodienste.ch`: one WFS and WMS per topic for the cantons that take part, and a list of who publishes what: `https://www.geodienste.ch/info/services.json?base_topics=av&language=de` |
| opendata.swiss | a catalogue, not a store: links to the data of offices, cantons and towns, with the terms of use | `https://ckan.opendata.swiss/api/3/action/package_search?q=baumkataster` |
| EnviDat (WSL) | research data of WSL with a DOI: the habitat map, the vegetation height model | `https://www.envidat.ch/api/action/package_show?id=the-habitat-map-of-switzerland-v1_2-2025` |
| BFS (Bundesamt für Statistik) | registers and statistics: buildings (GWR), municipality numbers, Arealstatistik | the federal API; `https://public.madd.bfs.admin.ch/` for the GWR |

### Coordinates

| System | Code | Looks like | Met where |
|---|---|---|---|
| LV95 | EPSG:2056 | metres, seven digits: 2 598 700 / 1 197 480 (east / north) | every Swiss service; ask for it with `sr=2056` or `SRSNAME=urn:ogc:def:crs:EPSG::2056` |
| WGS 84 | EPSG:4326 | degrees: 7.4217 / 46.9285 (longitude / latitude) | GeoJSON by default, the STAC search box, OpenStreetMap, the files of the main app |
| LV03 | EPSG:21781 | metres, six digits: 598 700 / 197 480 | old data; the survey's stored coordinates at seven Standorte ([review, finding 17](../reviews/2026-11-30-code-review.md#17-the-surveys-coordinates-at-seven-standorte)) |
| LN02 | EPSG:5728 | heights above sea level | height models (`…_2056_5728.tif`) |

LV03 is **not** LV95 minus 2 000 000 / 1 000 000. The official transformation
(`https://geodesy.geo.admin.ch/reframe/lv03tolv95?easting=730000&northing=278000&format=json`)
differs from that shift by 0.98 m at Kreuzlingen, 0.91 m in Zürich, 0.89 m at Nyon, 1.03 m
at Stein am Rhein and nothing in Bern — close to the offsets the review found there — and
pyproj makes the plain shift unless swisstopo's grid file is installed. From WGS 84,
pyproj's `Transformer.from_crs(4326, 2056, always_xy=True)` agrees with the service to a
centimetre.

### Identifiers

| Identifier | Names | Form | Found as |
|---|---|---|---|
| EGRID | a Grundstück of the land register, country-wide: a parcel or a right on one | `CH` and 12 digits: `CH509835704608` | `egris_egrid`, `EGRIS_EGRID` |
| Parcel number | the same within a municipality or numbering area only | `9908` | `number`, `Nummer` |
| EGID | a building of the federal register (GWR) | up to nine digits: `160012795` | `egid`; `GWR_EGID` in the land cover, `gwr_egid` in the solar-roof data |
| BFS number | a municipality | up to four digits: 355 Köniz, 351 Bern | `bfs_nr`, `BFSNr`, `ggdenr` |
| Layer id | a data set of the federal infrastructure | `ch.bafu.lebensraumkarte-schweiz` | the same, or nearly, in API, WMS, WMTS and download catalogue |

### Services

| Service | What it does | Used here for |
|---|---|---|
| `find` (api3.geo.admin.ch) | the features of one layer with a given attribute value | parcel by EGRID, building by EGID |
| `identify` (api3.geo.admin.ch) | the features of a layer at a point or in a box | habitat map, roofs, farm use, flight years |
| `SearchServer` (api3.geo.admin.ch) | address to coordinate (`type=locations&origins=address`); it calls the easting «y» | `geoadmin.address_point` |
| STAC (`data.geo.admin.ch/api/stac/v1`) | catalogue of files to download, searched by place: collection → item (tile, year) → asset (file) | images, heights, country-wide vector files |
| COG | not a service but a format: a GeoTIFF that can be read in parts over HTTP | a window of a tile |
| WMS, WMTS | a picture of a layer for any box and size; the same as fixed tiles, for the aerial images one set per year | the preview image; earlier flights |
| WFS | vector features in a box, as GML or GeoJSON | the cantons' data on geodienste.ch, the towns' registers |
| ArcGIS REST, Opendatasoft, Overpass | feature services of single publishers | Geneva, Basel, OpenStreetMap |

### Glossary

| German | Meaning here |
|---|---|
| Amtliche Vermessung (AV) | the official cadastral survey: parcels, land cover, single objects. Made by the cantons to one federal data model |
| Grundstück, Liegenschaft | Grundstück is the legal object with an EGRID and includes rights; Liegenschaft is the piece of ground, the parcel |
| Baurecht | building right: a registered right to build on someone else's parcel, with an EGRID of its own |
| Bodenbedeckung | the land cover of the official survey: 26 kinds of surface (`Art`) that tile the ground |
| Gartenanlage | the land cover's one kind for gardens, parks, lawns and shrubs around buildings |
| Einzelobjekt | single object of the survey: wall, stairs, fountain, narrow path, underground building |
| Lebensraumkarte | the Habitat Map of Switzerland; TypoCH is its classification; Gehölze, Einzelbaum, Gebüsch are woody plants, single tree, shrub |
| Standort, Pflegeprofil, Kategorie | terms of the inventory, not of the public data: defined in the [README](../../README.md#terms) |
| Nutzungsfläche, Nutzungsplanung | an area a farm declares with its use; land-use planning, whose Grundnutzung is the zone of a parcel |
| ÖREB-Kataster | cadastre of the public-law restrictions on landownership |
| Gemeinde, Kanton, Bund | municipality, canton, Confederation |
| BAFU, BFE, BLW, ARE, BFS, BBL, WSL | federal offices for the environment, energy, agriculture, spatial development, statistics, buildings and logistics; the research institute for forest, snow and landscape |

## Recipes and pitfalls

The working code is the reference: [`src/greeninv/data/geoadmin.py`](../../src/greeninv/data/geoadmin.py) (parcel,
`identify` in tiles and pages, cache, recovery of missing geometries) and
[`src/greeninv/data/landcover.py`](../../src/greeninv/data/landcover.py) (WFS). The recipes are the same requests
without the safety net. **Test box** throughout: the bounding box of parcel
`CH509835704608`, a federal parcel in Köniz —
`2598608,1197396,2598808,1197565` in LV95, about `7.420,46.927,7.424,46.930` in WGS 84.

| Recipe | Request | Notes |
|---|---|---|
| 1 — a parcel by its EGRID (`find`) | `https://api3.geo.admin.ch/rest/services/api/MapServer/find?layer=ch.swisstopo-vd.stand-oerebkataster&searchField=egris_egrid&searchText=CH509835704608&contains=false&returnGeometry=true&geometryFormat=geojson&sr=2056` | the outline comes in LV95; in the code `geoadmin.parcel_by_egrid` |
| 2 — the features of a federal layer in a box (`identify`) | `https://api3.geo.admin.ch/rest/services/all/MapServer/identify?layers=all:ch.bafu.lebensraumkarte-schweiz_gehoelze&geometry=2598608,1197396,2598808,1197565&geometryType=esriGeometryEnvelope&mapExtent=2598608,1197396,2598808,1197565&imageDisplay=1000,1000,96&tolerance=0&sr=2056&returnGeometry=true&geometryFormat=geojson&limit=200&offset=0` | 109 crowns and shrubs. Any other layer: change the name after `all:`. Next page: `offset=200`, and so on until a page is short; in the code `geoadmin.features_in_parcel` |
| 3 — the features of a WFS of geodienste.ch in a box | `https://geodienste.ch/db/av_0/deu?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ms:LCSF&BBOX=2598608,1197396,2598808,1197565,urn:ogc:def:crs:EPSG::2056&SRSNAME=urn:ogc:def:crs:EPSG::2056&OUTPUTFORMAT=application/json;%20subtype=geojson&COUNT=1000&STARTINDEX=0` | 67 polygons. Another topic: change the service path and `TYPENAMES`. Next page: `STARTINDEX=1000`; in the code `landcover.land_cover_in_parcel` |

**Recipe 4 — a window of a raster tile without downloading the tile** (the STAC search, then
range requests; `requests` and `rasterio`):

```python
import requests
import rasterio
from rasterio.windows import from_bounds

STAC = 'https://data.geo.admin.ch/api/stac/v1/collections'
box, where = (2598608, 1197396, 2598808, 1197565), '7.420,46.927,7.424,46.930'     # LV95; WGS 84 for the search

def tile_url(collection, gsd):               # the newest tile at the place
    items = requests.get(f'{STAC}/{collection}/items', params={'bbox': where}, timeout=90).json()['features']
    newest = max(items, key=lambda f: f['properties']['datetime'])
    return next(a['href'] for a in newest['assets'].values() if a['gsd'] == gsd and a['href'].endswith('.tif'))

def window(url):
    with rasterio.open('/vsicurl/' + url) as src:
        return src.read(window=from_bounds(*box, transform=src.transform))

rgb = window(tile_url('ch.swisstopo.swissimage-dop10', 0.1))                        # 3 × 1690 × 2000 cells
height = (window(tile_url('ch.swisstopo.swisssurface3d-raster', 0.5))
          - window(tile_url('ch.swisstopo.swissalti3d', 0.5)))                      # metres above ground
```

### Pitfalls

| Where | Pitfall | What to do |
|---|---|---|
| `identify` | The largest polygons — the road surface of a whole town, a river — come back with `"geometry": null` (one of the 46 ground features in the test box). A tool that skips them leaves holes: 1.7 % of the learning area, up to 19 % of a parcel ([review, finding 1](../reviews/2026-11-30-code-review.md#1-polygons-without-geometry)) | In a layer that tiles the ground they cover what no other polygon covers: `geoadmin.features_in_parcel(…, fill_gaps=True)` asks at a point inside each uncovered part |
| `identify` | About 200 features per request at most, whatever `limit` asks for (a request for 500 returned 201). Paging on with `offset` is not reliable: the order is not stable, so pages overlap and leave features out (475 of 556 in one case of the sister project landcover-survey) | Small boxes (the tool uses tiles of 120 m), and split a box that comes back full into four until every request is a single page: `geoadmin._identify_tile` |
| `identify` | `mapExtent` and `imageDisplay` are required even with `tolerance=0`. Attributes arrive as `attributes`, or as `properties` with `geometryFormat=geojson` | Send both; read both keys |
| `identify`, `find` | An error message can arrive with HTTP 200 ([review, finding 4](../reviews/2026-11-30-code-review.md#4-cache)) | Use or cache an answer only if it carries `results` |
| Parcels | A point can lie in two objects, the Liegenschaft and a Baurecht on it: both parcel layers return two at the centre of the test parcel. A parcel can come in several parts | Filter on `realestate_type`; unite the parts |
| Public polygons | Some intersect themselves: 90 of 1 889 ground geometries were invalid (review) | Repair before intersecting: `geoadmin.repaired` |
| WFS of geodienste.ch | Features carry no ids | Recognise duplicates by their geometry; page with `COUNT` and `STARTINDEX` (the answer states `numberMatched`) |
| WFS of geodienste.ch | A canton that withholds a topic answers HTTP 200 with no features. Official survey: JU, LU, NE, NW, OW and VD. Free cantons have gaps too: boxes in Sion and Brig came back empty, Visp and Martigny did not | Ask the list of services first; read «no features» as «unknown», never as «empty ground» |
| OGC API Features of geodienste.ch | `…/db/av_0/deu/ogcapi` does deliver ids, but in one test its `bbox` returned 14 392 features for the test box, which holds 67; `crs=` is mandatory | Stay with the WFS |
| STAC | The search box is in WGS 84 (`bbox=lon,lat,lon,lat`); everything else is in LV95 | Convert the box, or build the tile name from the kilometre coordinates |
| Yearly rasters | A yearly file of the vegetation height model holds only what was flown that year; elsewhere it reads as no-data, without an error | Look the flight year up first |
| Aerial images | Before the 2026 flights SWISSIMAGE is no true orthophoto: roofs are displaced from their footprints, trees lean. One of the 72 surveyed Standorte has a 2026 tile | Take footprints from the land cover, not from the image |
| Coordinates | LV03 against LV95, see [Coordinates](#coordinates) | The REFRAME service, or PROJ with swisstopo's grid |
| swissBUILDINGS3D | pyogrio 0.12 refuses the multipatch geometry of the file geodatabase | GDAL's `ogr2ogr`, or the CityGML files |
| Cache of this repository | `cache/api` never expires: a new version of the habitat map goes unnoticed ([review, findings 19–22](../reviews/2026-11-30-code-review.md)) | Delete the folder to fetch everything again |

## Overview

| Source | Publisher | What it gives | Geometry | Access | Role in the test |
|---|---|---|---|---|---|
| [SWISSIMAGE 10 cm](#swissimage-10-cm) | swisstopo | aerial images, RGB | raster, 0.1 m | download (STAC), WMS, WMTS | **used**: backdrop of the preview in stage 1; input of a later model |
| [Amtliche Vermessung, parcels](#amtliche-vermessung-parcels) | cantons, swisstopo | parcel outline, EGRID | polygons | federal API | **used**: the frame of every estimate |
| [Amtliche Vermessung, Bodenbedeckung](#amtliche-vermessung-land-cover-and-single-objects) | cantons | buildings, roads, paved, garden, forest, water | polygons | WFS (geodienste.ch) | **compared** as a base (`evaluate/compare_bases.py`); in towns it reaches stage 1 through the habitat map |
| Amtliche Vermessung, single objects | cantons | walls, stairs, narrow paths, underground buildings | polygons, lines | WFS (geodienste.ch) | not used yet |
| Amtliche Vermessung, building rights (Baurecht) | cantons, swisstopo | ground under someone else's registered right to build | polygons | federal API, the parcel layer | **used**: stated by the tool; on surveyed parcels 2 % of such ground is in the survey ([RESULTS-2.md](../RESULTS-2.md#public-data-in-place-of-an-answer)) |
| [Habitat Map of Switzerland v1.2](#habitat-map-of-switzerland-v12), ground layer | WSL / BAFU | habitat type per area | polygons | download per canton, API | **used**: the base of stage 1 |
| Habitat Map v1.2, trees and shrubs | WSL / BAFU | tree crowns and shrubs outside forest, with height | polygons | download, API | **used**: trees, and what stands above the ground, in stage 1 |
| [swissSURFACE3D Raster, swissALTI3D](#heights-swisssurface3d-swisssurface3d-raster-swissalti3d) | swisstopo | surface and terrain height | raster, 0.5 m | download (STAC) | **used** in hypothesis 3: the height above ground |
| swissSURFACE3D | swisstopo | classified laser points | about 12 points per m² | download (STAC) | not used yet |
| [Vegetation height model NFI](#vegetation-height-model-nfi), two series | WSL / BAFU | height of the vegetation: from laser scanning (0.5 m) and from stereo images (1 m) | raster | download (STAC), federal map | not used yet: the base for tree polygons and hedge heights |
| [swissTLM3D](#swisstlm3d) | swisstopo | roads and paths with their surface, single trees, footprints, areas of use | 3D vectors | download (whole country); roads by API | not used yet |
| [swissBUILDINGS3D 3.0 Beta](#swissbuildings3d) | swisstopo | buildings with roof shapes | 3D surfaces | download (STAC) | not used yet |
| [Solar-roof data](#solar-roof-data-sonnendachch) | BFE | roof surfaces with slope and orientation | polygons | API, download | not used yet |
| [GWR](#register-of-buildings-and-dwellings-gwr) | BFS | status, age and category of every building, EGID | points | API, download | not used yet |
| [Nutzungsflächen](#agricultural-land-use-nutzungsflächen) | cantons, BLW | farmed ground with its use per year | polygons | API, WFS | **used**: declared ground is left out of the estimate; 1.3 % of it is in the survey ([RESULTS-2.md](../RESULTS-2.md#public-data-in-place-of-an-answer)) |
| [Nutzungsplanung, ÖREB-Kataster, Waldgrenzen](#planning-nutzungsplanung-öreb-cadastre-forest-boundaries) | municipalities, cantons | zones, restrictions, legal forest boundary | polygons, lines | WFS, one ÖREB service per canton | not used yet |
| [Tree cadastres of the towns](#tree-cadastres-of-the-towns) | Bern, Zürich, Basel, Geneva and others | the towns' own trees with species | points | WFS and other services | **rejected** for trees on federal ground |
| [Green-space registers of Zürich and Luzern](#green-space-registers-of-zürich-and-luzern) | Stadt Zürich, Stadt Luzern | what the city's parks department maintains, polygon by polygon, with a care profile | polygons | WFS, download | **candidate**: labels for a model on the aerial images; [mapped to the BBL standard](#city-registers-zürich-and-luzern) |
| [OpenStreetMap](#openstreetmap) | volunteers | footways, hedges, walls, trees, lawns | points, lines, polygons | Overpass API | not used yet |
| SWISSIMAGE RS | swisstopo | aerial image strips with near-infrared | raster, 0.1 m | on order only | **not used**, see [Considered and rejected](#considered-and-rejected) |

The swisstopo products are free to use, also commercially, with the source named. The
habitat map's catalogue entry points to the open terms of opendata.swiss. The land cover
is published by the cantons under their own terms. Licences are stated per source as far
as they were read; opendata.swiss knows four terms: `terms_open` (free use), `terms_by`
(source must be named), `terms_ask` (commercial use needs permission), `terms_by_ask` (both).

### Open problems and what bears on them

Left open by stage 1 ([RESULTS.md](../RESULTS.md#what-follows)). Set against the survey
since: the farm declarations and the building rights
([RESULTS-2.md](../RESULTS-2.md#public-data-in-place-of-an-answer)) and the city registers
([below](#city-registers-zürich-and-luzern)).

| Open problem | Candidates | What they would add |
|---|---|---|
| Scope: which ground is maintained | Nutzungsflächen; Baurechte of the official survey; Nutzungsplanung; areas of use in swissTLM3D | ground a farm declares is farmed, not gardened; ground under a building right is built on by someone else — that it is also maintained by someone else is an assumption to test; zone and kind of site are weak hints |
| Division of the garden | green-space registers of Zürich and Luzern; single objects of the official survey; OpenStreetMap; vegetation height model | 1 086 ha of ground labelled in care profiles of the BBL's family, to train and test a model on the aerial images; walls, stairs, narrow paths and hedges as edges inside a Gartenanlage; woody ground (above 0.5 m) against lawn, meadow and beds |
| Trees: number and profile | the habitat map's `evergreen`; single trees of swissTLM3D; height model or point cloud | conifer against deciduous; a second set of tree points — about half of the surveyed trees stand in no public crown |
| Hedges: the 1.5 m line | vegetation height model | a height per cell of 0.5 m — coarse for hedges with a median of 8 m² |
| Roofs: flat or steep | solar-roof data | the slope of every roof surface; greening stays with the image |
| Kind of paving | roads of swissTLM3D; OpenStreetMap | hard or natural surface of paths |
| Currency of buildings | GWR; projected buildings of the official survey; flight-year layers | status and year of a building; the year each tile was flown |

## Sources used or compared

Every source is described under the same eight heads.

### SWISSIMAGE 10 cm

- **What:** the orthophoto mosaic of Switzerland.
- **Publisher:** swisstopo.
- **Coverage, currency:** whole country; flown again every three years. The year of a tile is the flight year of the image that covers at least 70 % of it; the day is not published per tile. The layer `ch.swisstopo.images-swissimage-dop10.metadata` gives the year by `identify` (2024 at the test parcel).
- **Geometry, CRS:** raster of 0.1 m in tiles of 1 km, LV95; details in the table below.
- **Access:** Download: `https://data.geo.admin.ch/api/stac/v1/collections/ch.swisstopo.swissimage-dop10`, one item per tile and year (`swissimage-dop10_<year>_<east km>-<north km>`), each with a 0.1 m and a 2 m file; `…/items?bbox=7.420,46.927,7.424,46.930` returned the items of 2018, 2021 and 2024. The files answer range requests, so a window around a Standort can be read without downloading the tile (recipe 4). Services: WMS `https://wms.geo.admin.ch/`, layer `ch.swisstopo.swissimage` (current mosaic; the crops in the findings and the tool's preview come from it): `https://wms.geo.admin.ch/?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=ch.swisstopo.swissimage&STYLES=&SRS=EPSG:2056&BBOX=2598608,1197396,2598808,1197565&WIDTH=1000&HEIGHT=845&FORMAT=image/jpeg`. Earlier years: WMTS layer `ch.swisstopo.swissimage-product`, one timestamp per year: `https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.swissimage-product/default/2021/2056/28/6980/5957.jpeg` — at level 28 a tile is 25.6 m wide, column = ⌊(E − 2 420 000) / 25.6⌋, row = ⌊(1 350 000 − N) / 25.6⌋.
- **Licence:** free geodata of swisstopo; «© swisstopo» has to be named.
- **Pitfalls:** no true orthophoto before 2026; near-infrared only from the 2026 flights; flights in early spring, with bare trees and long shadows (two crops, see findings); a WMTS year without a flight answers HTTP 400.
- **Role here:** **used** as the backdrop of the preview (`estimate.aerial_image`); the input of a later model.

| | Flights 2017–2025 | Flights from 2026 |
|---|---|---|
| Bands | red, green, blue (3 × 8 bit) | red, green, blue, near-infrared (4 × 8 bit) |
| Geometry | orthophoto on the terrain model: buildings and trees lean, roofs are displaced from their footprints | true orthophoto on the surface model |
| Ground resolution | 0.1 m in the lowlands and main Alpine valleys, 0.25 m in the Alps | 0.1 m, 0.2 m in the Alps |
| Positional accuracy | ± 0.15 m (standard deviation) at 0.1 m | the same |
| Tile | 1 km × 1 km, 10 000 × 10 000 pixels, LV95 | the same |
| File | cloud-optimised GeoTIFF, JPEG, 57–70 MB (headers read) | DEFLATE, 394 MB (header read) |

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

### Amtliche Vermessung: parcels

- **What:** the parcels of the official survey with number and EGRID, as two layers of the federal API (compared below).
- **Publisher:** the cantons' survey offices; brought together by swisstopo's survey directorate.
- **Coverage, currency:** `stand-oerebkataster` answered at every point tried, also in Vaud; `amtliche-vermessung` did not answer in Vaud. Both gave the day of the check as their data status.
- **Geometry, CRS:** polygons, LV95 when asked with `sr=2056`.
- **Access:** By EGRID: `find`, recipe 1. At a point: `https://api3.geo.admin.ch/rest/services/all/MapServer/identify?geometry=2598700,1197480&geometryType=esriGeometryPoint&layers=all:ch.swisstopo-vd.stand-oerebkataster&sr=2056&tolerance=0&returnGeometry=false&mapExtent=2598680,1197460,2598720,1197500&imageDisplay=1000,1000,96`.
- **Licence:** not read for these two layers.
- **Pitfalls:** two objects at one point where a Baurecht lies on a parcel; `contains=false` for an exact match in `find`; neither layer names an owner.
- **Role here:** **used**: the frame of every estimate (`geoadmin.parcel_by_egrid`, layer `ch.swisstopo-vd.stand-oerebkataster`).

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
([DATAMODEL.md](../../../prototype-main/docs/DATAMODEL.md), Section 4.1). The tool looks a
parcel up by its EGRID through the `find` service of the same API. Whether the two layers
agree everywhere was not checked beyond these five points.

### Amtliche Vermessung: land cover and single objects

- **What:** the land cover (Bodenbedeckung) of the official survey: 26 kinds of surface that tile the ground without gaps. The same service holds the single objects, the projected buildings and the building rights (second table below).
- **Publisher:** the cantons, through their joint portal geodienste.ch.
- **Coverage, currency:** free in 20 cantons and Liechtenstein; approval required in JU, LU, NE, NW, OW and VD (list of services, 30 November 2026). Kept up to date by the survey offices: the entries were last updated between 30 October and 30 November 2026.
- **Geometry, CRS:** polygons of survey accuracy, LV95; single objects also as lines and points.
- **Access:** WFS `https://geodienste.ch/db/av_0/deu`, feature type `ms:LCSF`, with the attributes `Art`, `Qualitaet`, `BFSNr`, `GWR_EGID`, `Kanton`; it also delivers GeoJSON (recipe 3: 67 polygons in the test box). Who publishes: `https://www.geodienste.ch/info/services.json?base_topics=av&language=de`. Whole canton as INTERLIS: `https://www.geodienste.ch/downloads/interlis/av/BE/av_BE_lv95.zip` (518 MB).
- **Licence:** set by each canton. The list of services gives «Freie Nutzung. Quellenangabe ist Pflicht.» for 14 of its 27 entries, «Freie Nutzung» for 5 and nothing for 8; the WFS itself says that fees may apply and points to `https://geodienste.ch/terms-of-use`.
- **Pitfalls:** no feature ids; an empty answer where a canton withholds the data; values in ASCII (`Gebaeude`, `uebrige_befestigte`); the garden is one undivided kind.
- **Role here:** **compared** as a base ([`src/greeninv/data/landcover.py`](../../src/greeninv/data/landcover.py), `src/greeninv/evaluate/compare_bases.py`); in towns it reaches stage 1 through the habitat map. Single objects, projected buildings and building rights: not used yet.

A window of 150 m × 150 m in central Bern returned 47 polygons without a login:

| `Art` | Polygons |
|---|---|
| Gebaeude | 29 |
| uebrige_befestigte | 7 |
| Trottoir | 6 |
| Strasse_Weg | 3 |
| Gartenanlage | 2 |

The land cover tiles the ground without gaps. Windows in Zürich, Thurgau, Schaffhausen,
Fribourg, Geneva and Basel-Stadt answered the same way; one in Nyon (Vaud) returned
nothing. The related project
[landcover-survey](https://github.com/bbl-dres/landcover-survey) works with this data per
parcel.

Its classes — 26 values of one attribute — are listed with their counterparts in
[Mapping to the BBL standard](#mapping-to-the-bbl-standard). One of them matters above
all: **Gartenanlage**. By definition it holds «Freizeitgärten, Parkanlagen,
Kinderspielplätze, Gebüsche, Gartenbestockung, Rasen, Hausumschwung» in one polygon —
everything the inventory tells apart.

The other feature types of the same WFS, counted in a window of 3 km south-west of Bern
(E 2 597 000–2 600 000, N 1 196 000–1 199 000):

| Feature type | Content | Found | Bears on |
|---|---|---|---|
| `ms:SOSF`, `ms:SOLI`, `ms:SOPT` | single objects as surfaces, lines and points | 4 063 surfaces (Mauer 1 844, unterirdisches_Gebaeude 540, wichtige_Treppe 361, Brunnen 9, schmale_bestockte_Flaeche 7 …); 6 914 lines (wichtige_Treppe 4 823, schmaler_Weg 167, Mauer 125 …); 1 point | division of the garden: walls, stairs and narrow paths are edges, and an underground building lies below a garden or a paved yard |
| `ms:LCSFPROJ` | projected land cover | 20, all Gebaeude | currency of buildings |
| `ms:DPRSF` | selbständige und dauernde Rechte | 201, all Baurecht; four of them touch the test box | scope |
| `ms:RESF` | Liegenschaften with `EGRIS_EGRID` | 21 in the test box | parcels, where the canton is free |

### Habitat Map of Switzerland v1.2

- **What:** a map of the habitats of the TypoCH classification (Delarze et al. 2015) without gaps, 84 types or groups, in two data sets: a ground layer, and tree crowns and shrubs outside forest.
- **Publisher:** produced by WSL for the BAFU; version 1.2 was completed in December 2025.
- **Coverage, currency:** whole country; a state of 2025 (the API gives 1 January 2026 as data status).
- **Geometry, CRS:** polygons, LV95; valid from 1:25 000 according to the layer's metadata; crowns and shrubs are outlined on a 1 m grid.
- **Access:** API: both layers answer `identify` (recipe 2: 46 ground polygons, 109 crowns and shrubs in the test box). Download: `https://data.geo.admin.ch/api/stac/v1/collections/ch.bafu.lebensraumkarte-schweiz`, one file geodatabase per canton (Bern 1.3 GB, Basel-Stadt 20 MB). Whole country, data description and class tables on EnviDat (7.2 GB and 2.5 GB).
- **Licence:** the federal catalogue links to opendata.swiss `terms_open`; the EnviDat entry says CC BY 4.0. Citation: Price, B., Kolecka, N., Ginzler, C., Rüetschi, M., Allemann, R., Bubula, E., Joseph, C. (2025). The Habitat Map of Switzerland v1_2 2025. EnviDat. doi:10.16904/envidat.723.
- **Pitfalls:** the largest polygons — the road surface of a whole town as one feature, a river — come back *without geometry* (see [Pitfalls](#pitfalls)); names mislead in settlements («8.2.3 Hackfruchtacker (Sommerkultur), Garten» is the garden); one crown often stands for several trees.
- **Role here:** **used**: the base of stage 1, both data sets ([`src/greeninv/data/layers.py`](../../src/greeninv/data/layers.py)).

| | Ground layer | Trees and shrubs outside forest (v1.0) |
|---|---|---|
| Map layer | `ch.bafu.lebensraumkarte-schweiz` | `ch.bafu.lebensraumkarte-schweiz_gehoelze` |
| Content | one habitat type per polygon | tree crowns (over 3 m) and shrubs or hedges (0.5–3 m) |
| Attributes | TypoCH code and name, method, probability (low, medium, high; set for modelled types only), cover (share of the polygon the type takes) | crown area, maximum and mean height, volume above 3 m, complexity index, centre |
| Made from | 1 m aerial images in four bands, segmented; rules, distribution models and existing maps | laser scanning (swissSURFACE3D), crowns by watershed segmentation |

Through the API the attributes are `typoch_de`, `prob_de`, `cover` (ground) and `crown_area`,
`max_hght`, `vol_abv3m`, `evergreen_de` (trees and shrubs). `evergreen` is Ja or Nein for
crowns — 105 and 837 in a window of 600 m around the test parcel — and Unbekannt for
shrubs: a public hint at conifer against deciduous that the tool does not use and that has
not been compared with the surveyed tree profiles. The API titles the second layer «v1.1»,
the EnviDat file is named v1_0; which of the two the API serves was not established.

#### Its classes

TypoCH is a hierarchy: 9 classes, 41 groups, 177 types and further sub-types, 324 entries
in all (full list: [DATAMODEL.md](../../../prototype-main/docs/DATAMODEL.md), Section
5.4). The map goes to the second level everywhere and to the third where it can. How each
class is mapped, from the data description, and how much of it lies on the 79 learning
parcels:

| Class | Groups mapped | How | On the learning parcels |
|---|---|---|---|
| 1 Gewässer | 1.1 standing, 1.2 running | from existing maps | 0.5 ha |
| 2 Ufer und Feuchtgebiete | 2.1 banks with vegetation, 2.2 fens, 2.3 wet meadows, 2.4 raised bogs | existing maps; fens, meadows and bogs modelled | 0.1 ha |
| 3 Gletscher, Fels, Schutt und Geröll | 3.1 to 3.4 | existing maps | under 0.1 ha |
| 4 Grünland | 4.0 sown grassland, 4.1 to 4.6 | modelled; rules for 4.0 and 4.1 | 19.3 ha |
| 5 Krautsäume, Hochstaudenfluren und Gebüsche | 5.2 tall herbs, 5.3 shrubs, 5.4 dwarf-shrub heath | rules on vegetation height; heath modelled | under 0.1 ha |
| 6 Wälder | 6.0 plantations, 6.1 to 6.6 forest types | forest from existing maps; the type from combined distribution models | 4.2 ha |
| 7 Pioniervegetation gestörter Plätze | 7.1 trampled and ruderal ground | rules | under 0.1 ha |
| 8 Pflanzungen, Äcker und Kulturen | 8.1 orchards, vineyards, nurseries; 8.2 fields | existing maps | 36.0 ha |
| 9 Bauten, Anlagen | 9.1 depots, 9.2 buildings, 9.3 traffic routes, 9.4 sealed sports grounds and car parks | existing maps | 41.8 ha |

Not mapped at all: springs, underground water, artificial banks, caves, herb fringes
(5.1), stone structures made by man (7.2).

**How towns are mapped.** The data description says that settlement areas (places of 100
inhabitants or more) are not modelled like the open land: there the map is «largely based
on a combination of TLM, AV (new in V1.2), and LN data», adjusted with vegetation indices.
The official land cover is translated value by value; the pairs are in the column «In the
other layer» of the [mapping tables](#mapping-to-the-bbl-standard). On top of that the map
adds classes of its own:

| Class | Rule |
|---|---|
| 4.0.0.0.1 to 3 «Rasen, dynamisch / mittel dynamisch / nicht dynamisch» | green ground, by how much the greenness changes between April, July and October (satellite images at 3 m, 2021) |
| 9221 «Gründach» | a roof segment with more than 20 flat pixels and a mean vegetation index above 0.2 |
| «6000 Einzelbaum» (second data set) | vegetation of 3 m or more in the laser data |
| «5.3 Gebüsche» (second data set) | woody patches that are mostly below 3 m — not a height class: of the 4 642 polygons on the surveyed sites 73 % reach 3 m or more (median highest point 3.7 m, up to 22.6 m) |

## Sources not used yet

Checked at the source on 30 November 2026; none but the city registers has been compared
with the survey.

### Heights: swissSURFACE3D, swissSURFACE3D Raster, swissALTI3D

- **What:** three products of the national laser scanning: the classified point cloud (swissSURFACE3D), the surface as a raster (swissSURFACE3D Raster) and the terrain without vegetation and buildings (swissALTI3D). Surface minus terrain is the height above ground: near zero for lawn and paving, 0.5 to 3 m for hedges, more for trees and buildings.
- **Publisher:** swisstopo.
- **Coverage, currency:** whole country. The flight year of a tile is in the layers `ch.swisstopo.swisssurface3d.metadata` and `ch.swisstopo.swisssurface3d-raster.metadata` (`identify`: 2023 at the test parcel). swissALTI3D is renewed every six years according to its catalogue entry; the test parcel has tiles of 2019 and 2025.
- **Geometry, CRS:** tiles of 1 km, LV95 with heights in LN02. Rasters: 0.5 m (swissALTI3D also 2 m), cloud-optimised GeoTIFF of 13 to 16 MB. Point cloud: LAS 1.2 in a zip of 125 MB; 12.3 million points on the test tile, about 12 per m²; classes 1, 2, 3 and 6 (unclassified, ground, vegetation, building) among the first 428 563 points.
- **Access:** `https://data.geo.admin.ch/api/stac/v1/collections/<id>/items?bbox=7.420,46.927,7.424,46.930` with `ch.swisstopo.swisssurface3d-raster`, `ch.swisstopo.swissalti3d` or `ch.swisstopo.swisssurface3d`; a window by range requests (recipe 4).
- **Licence:** free geodata of swisstopo; the raster's catalogue entry links to `https://www.swisstopo.admin.ch/ogd-conditions`.
- **Pitfalls:** surface minus terrain also holds buildings, walls and cars, so it has to be masked with the land cover; the flights are leaf-off (said of the height model derived from them), so deciduous hedges are thin; the three products of one place can carry different years; the catalogue entry of the point cloud bears the title of the raster.
- **Role here:** **not used yet**. The habitat map's trees and shrubs are built from the same laser data and deliver the result as objects. Read for this document, not tested against the survey: in the test box 67 % of the cells lie below 0.5 m, 8 % between 0.5 and 3 m, 25 % above, buildings included.

### Vegetation height model NFI

- **What:** the height of the vegetation above ground as a raster, made for the national forest inventory (Landesforstinventar, NFI). Two series: from the laser scanning at 0.5 m, and from stereo aerial images at 1 m.
- **Publisher:** WSL for the BAFU.
- **Coverage, currency:** whole country, over several years: a yearly file holds only the area flown in that year, about a sixth of the country for the laser series (layer description). The test parcel is in the laser file of 2023 and in the stereo file of 2021; the files of 2022 and 2024 are empty there.
- **Geometry, CRS:** one cloud-optimised GeoTIFF for the whole country per year, LV95: 720 000 × 460 000 cells of 0.5 m (laser), 360 000 × 230 000 of 1 m (stereo). Laser series: vegetation points only, every other cell 0 (layer description).
- **Access:** STAC collections `ch.bafu.landesforstinventar-vegetationshoehenmodell_lidar` (nine files, 2017 to 2025) and `ch.bafu.landesforstinventar-vegetationshoehenmodell` (19 files, 2007 to 2025). A window by range requests: `https://data.geo.admin.ch/ch.bafu.landesforstinventar-vegetationshoehenmodell_lidar/landesforstinventar-vegetationshoehenmodell_lidar_2023/landesforstinventar-vegetationshoehenmodell_lidar_2023_2056.tif` with `window()` of recipe 4. Also on EnviDat.
- **Licence:** federal catalogue: opendata.swiss `terms_by`; the EnviDat entry of the stereo series says ODbL.
- **Pitfalls:** the wrong year reads as no-data; leaf-off flights; the files are compressed with LERC and ZSTD (rasterio 1.5 read them).
- **Role here:** **not used yet** as such. Hypothesis 3 took the height above ground from swissSURFACE3D Raster minus swissALTI3D — laser data too, but with buildings, walls and cars in it, and the newest file of each, which are not always of the same flight: at two of the surveyed Standorte (Penthaz, Giffers) the surface lies 0.1 to 0.2 m below the terrain on open paved ground ([RESULTS-3.md](../RESULTS-3.md), [review](EXPERT-REVIEW.md#geodata-and-domain)). Where only vegetation counts the laser series is the better base:
  - **tree polygons.** A crown is a hump in this raster. The habitat map's tree layer is cut from the same laser data and delivered ready-made; cutting the crowns anew from the height model is the way to test the tree count, which stage 1 left weak — 45 % of the habitat map's crowns hold no surveyed tree ([method review, finding 2](../reviews/2026-11-30-method-review.md#2-trees));
  - **hedges:** the 1.5 m line of Formhecken, and woody ground inside the garden.
  Test box, laser file of 2023: 93 % of the cells below 0.5 m, 3 % between 0.5 and 3 m, 4 % above, highest 29.8 m.

The two series are two layers on the federal map, easily taken for one:

| | From laser scanning | From stereo aerial images |
|---|---|---|
| Layer and STAC collection | `ch.bafu.landesforstinventar-vegetationshoehenmodell_lidar` | `ch.bafu.landesforstinventar-vegetationshoehenmodell` |
| On the map | [open](https://map.geo.admin.ch/#/map?lang=de&topic=ech&layers=ch.bafu.landesforstinventar-vegetationshoehenmodell_lidar@year=current&bgLayer=void) | [open](https://map.geo.admin.ch/#/map?lang=de&topic=ech&layers=ch.bafu.landesforstinventar-vegetationshoehenmodell@year=current&bgLayer=void) |
| Made from | the laser points of swissSURFACE3D classified as vegetation | matching of swisstopo's stereo aerial images |
| Cell | 0.5 m | 1 m |
| Season | flown without leaves | in leaf |
| What is not vegetation | 0: only vegetation points are kept | buildings masked |
| Files | one a year, 2017 to 2025; a sixth of the country renewed each year | one a year, 2007 to 2025 |
| Good for | outlines and heights of single trees, hedges and shrubs, also in towns | crowns of deciduous trees in leaf; coarser |

### swissTLM3D

- **What:** the topographic landscape model: every road and path with its surface, land cover outside settlements, single trees, building footprints, areas of use.
- **Publisher:** swisstopo.
- **Coverage, currency:** whole country and Liechtenstein; one release a year, the last of February 2026. The counts below are from the release of March 2025.
- **Geometry, CRS:** points, lines and polygons with heights, LV95.
- **Access:** Download as a whole only: STAC collection `ch.swisstopo.swisstlm3d`, one item per release, as GeoPackage (4.7 GB zipped), Shapefile (3.5 GB), file geodatabase or INTERLIS. The zip answers range requests, so one feature class can be listed and read without the rest. Through the API only roads, railways and waters: `ch.swisstopo.swisstlm3d-strassen` (recipe 2: 18 segments in the test box, twelve of them «2m Weg»).
- **Licence:** free geodata of swisstopo (not read on this entry).
- **Pitfalls:** no garden: the land cover holds forest, woody patches, rock, water and wetland, and settlement ground is simply absent. Single trees are points without attributes. The API delivers codes (`objektart` 15 is «2m Weg», `belagsart` 100 «Hart», 200 «Natur»); the words are in the `htmlPopup` of a feature.
- **Role here:** **not used yet** directly; the habitat map is built on it. Candidates: the surface of paths, single-tree points as a second count beside the crowns, areas of use as a hint at the kind of site.

| Feature class | Records | Kinds (`OBJEKTART`) | Bears on |
|---|---|---|---|
| `TLM_BODENBEDECKUNG` | 842 825 polygons | Gehoelzflaeche, Wald, Wald offen, Gebueschwald, Fels, Lockergestein, Feuchtgebiet, Stehende Gewaesser, Gletscher … (15 values in the western half) | woody patches outside forest |
| `TLM_EINZELBAUM_GEBUESCH` | 11 050 552 points | Einzelbaum (first 400 000 records read) | number of trees |
| `TLM_STRASSE` | 2 077 573 lines | from Autobahn to «2m Weg»; attribute `BELAGSART` | paths and their surface |
| `TLM_GEBAEUDE_FOOTPRINT` | 4 061 343 polygons | Gebaeude, Offenes Gebaeude, Treibhaus, Flugdach, Unterirdisches Gebaeude, Im Bau … | currency of buildings |
| `TLM_NUTZUNGSAREAL` | 36 103 polygons | Reben, Schul- und Hochschulareal, Obstanlage, Friedhof, Baumschule, Historisches Areal, Schrebergartenareal, Oeffentliches Parkareal … (21 values) | scope, weakly |

### swissBUILDINGS3D

- **What:** buildings as 3D bodies with roof shapes and overhangs. Version 3.0 Beta comes in two variants: closed solids, and separate roofs, walls and floors.
- **Publisher:** swisstopo.
- **Coverage, currency:** whole country; country-wide files of 2023 to 2026, the last of 16 November 2026; at the test parcel also tiles per map sheet of 2018 and 2021.
- **Geometry, CRS:** 3D surfaces (multipatch), LV95. Tile 1166-42 of 2021: 11 731 buildings, 21 018 roofs.
- **Access:** `https://data.geo.admin.ch/api/stac/v1/collections/ch.swisstopo.swissbuildings3d_3_0/items?bbox=7.420,46.927,7.424,46.930`: per map sheet as file geodatabase (80 MB), CityGML or DWG; the whole country as one file geodatabase of 14 GB.
- **Licence:** free geodata of swisstopo (not read on this entry).
- **Pitfalls:** the tile read carries geometry only: no attribute for roof shape, height or EGID. Whether the country-wide file has attributes was not checked. pyogrio does not read the geometry.
- **Role here:** **not used yet**, and not the first choice: flat against steep would have to be computed from the roof surfaces, which the solar-roof data have done already.

### Solar-roof data (sonnendach.ch)

- **What:** every roof surface of the country with its slope, orientation, area and solar yield; the data behind sonnendach.ch.
- **Publisher:** Bundesamt für Energie (BFE).
- **Coverage, currency:** whole country; the catalogue gives 21 February 2023 as data status, and the layer description says that a part of the country is renewed each year since 2023. The first roof read in the test box rests on a building model made in 2012 and changed in 2014.
- **Geometry, CRS:** one polygon per roof surface, LV95; attributes `neigung` (degrees), `ausrichtung`, `flaeche` (m²), `klasse`, `gwr_egid`, `building_id`.
- **Access:** API: `identify` on `ch.bfe.solarenergie-eignung-daecher` (recipe 2: 23 roof surfaces in the test box, 14 of them with a slope of 10° or less). Download: STAC collection of the same name, GeoPackage of 1.5 GB zipped.
- **Licence:** opendata.swiss `terms_by` (link in the federal catalogue).
- **Pitfalls:** as current as the building model behind it, not as the survey; says nothing about greening.
- **Role here:** **not used yet**. The cheapest public answer to Steildach against flat roof. Not compared with the 129 surveyed roof polygons.

### Register of buildings and dwellings (GWR)

- **What:** the federal register of buildings: EGID, status, category and class, year or period of construction, footprint area, floors, address.
- **Publisher:** Bundesamt für Statistik (BFS).
- **Coverage, currency:** whole country; updated daily (API data status 29 November 2026, download files of 30 November 2026).
- **Geometry, CRS:** points, LV95 (`gkode`, `gkodn`); no footprint.
- **Access:** API: `identify` on `ch.bfs.gebaeude_wohnungs_register` (recipe 2: 29 entries in the test box), or by EGID: `https://api3.geo.admin.ch/rest/services/api/MapServer/find?layer=ch.bfs.gebaeude_wohnungs_register&searchField=egid&searchText=160012795&contains=false&returnGeometry=false`. Download per canton: `https://public.madd.bfs.admin.ch/be.zip` (124 MB); whole country `ch.zip` (950 MB).
- **Licence:** «Level A data are public and can be used without restriction» (layer description).
- **Pitfalls:** values are codes (`gstat` 1004 on all 29 entries of the test box; the code lists were not read here); `gbauj` can be empty where `gbaup`, the period, is set.
- **Role here:** **not used yet**. Joins the land cover (`GWR_EGID`) and the solar-roof data (`gwr_egid`) to the status and age of a building: a check on the currency of buildings.

### Agricultural land use (Nutzungsflächen)

- **What:** every area a farm declares, with its use in the reference year (`nutzung_de`, `lnf_code`): Kunstwiesen, Dauerwiesen, extensiv genutzte Wiesen, crops, and also «Hecken-, Feld- und Ufergehölze».
- **Publisher:** the cantons (basic geodata no. 153), brought together by the Bundesamt für Landwirtschaft (BLW).
- **Coverage, currency:** the federal layer answered in all 26 cantons, one window each; reference year 2025, renewed every year. On geodienste.ch the same topic is free in 20 cantons; NE and TI ask for registration, NW, OW and VD for approval, SG is being set up.
- **Geometry, CRS:** polygons, LV95; `flaeche_m2`, `bewirtschaftungsgrad`.
- **Access:** API: `identify` on `ch.blw.landwirtschaftliche-nutzungsflaechen` (recipe 2 with the box `2597200,1193200,2597800,1193800` south of Köniz: 63 areas). WFS: `https://geodienste.ch/db/lwb_nutzungsflaechen_v3_0_0/deu`, feature type `ms:nutzungsflaechen` (recipe 3), with further attributes (`programm`, `beitragsberechtigt`, `schnittzeitpunkt`). Sister topics there, not requested: `lwb_bewirtschaftungseinheit`, `lwb_perimeter_ln_sf`.
- **Licence:** «Die Verfügbarkeit der Daten beruht auf den kantonalen Nutzungsbedingungen» (layer description).
- **Pitfalls:** declared for one year; holds farmed ground only, so its absence says nothing about a garden; not in the federal download catalogue.
- **Role here:** **used** since hypothesis 2: ground a farm declares is left out of every estimate (33.2 ha on the surveyed parcels, 1.3 % of it recorded; [RESULTS-2.md](../RESULTS-2.md)). The most direct public statement on scope: stage 1 found fields and farm grassland almost never in the inventory (36.0 ha of «Acker, Wiese, Weide», 9 % recorded) and had to take that from habitat classes; this layer says who farms, per area and year. Not tested: its codes from 900 on («Flächen ohne landwirtschaftliche Hauptzweckbestimmung»), which the tool leaves out like the rest.

### Planning: Nutzungsplanung, ÖREB cadastre, forest boundaries

- **What:** what the law says about a parcel: its zone (Grundnutzung) and overlays, the forest boundary fixed against the building zone, and — one document per parcel — every public-law restriction (ÖREB-Kataster).
- **Publisher:** municipalities and cantons; the ARE publishes harmonised building zones.
- **Coverage, currency:** on geodienste.ch the Nutzungsplanung is free in 20 cantons (being set up in GL, TI and ZH; approval in NW, OW, VD), the Waldgrenzen in 23. Harmonised building zones: whole country, state of 1 January 2022. ÖREB: one service per canton; tried for Bern only.
- **Geometry, CRS:** polygons, lines and points, LV95.
- **Access:** WFS (recipe 3): `https://geodienste.ch/db/npl_nutzungsplanung_v1_2_0/deu`, feature type `ms:grundnutzung` (12 zones in the test box); `https://geodienste.ch/db/npl_waldgrenzen_v1_2_0/deu`, feature type `ms:waldgrenzen`. API: `identify` on `ch.are.bauzonen` (nine zones in the test box). ÖREB extract: `https://www.oereb2.apps.be.ch/extract/json/?EGRID=CH509835704608` — the address of the service is the attribute `oereb_webservice` of the parcel layer.
- **Licence:** per canton (list of services); not read for the ÖREB services.
- **Pitfalls:** zone names are municipal (`typ_kommunal_bezeichnung`); only `hauptnutzung_code` is the same everywhere. The ÖREB extract is a document for people: 70 kB of JSON for one parcel.
- **Role here:** **not used yet**. A weak hint at scope (a zone for public use against a farm zone) and at protected objects («Geschützte Baumreihe Allee» in the test box). The forest boundary matters where the survey records Wald.

### Tree cadastres of the towns

- **What:** the towns' inventories of the trees they look after themselves, with species, year of planting, in places crown diameter and height.
- **Publisher:** towns and cantons; catalogued on opendata.swiss.
- **Coverage, currency:** one town each. opendata.swiss lists twelve data sets under «Baumkataster», among them Zürich, Bern, Winterthur, Biel, Basel, Zug, Köniz and canton Uri. They hold the town's trees, not those on federal ground: of the 685 surveyed tree points inside the city of Bern (42 Standorte), 3 have a tree of the city's cadastre within 3 m and 55 within 10 m.
- **Geometry, CRS:** points; LV95 or WGS 84, depending on the service.
- **Access:** a different service per town, table below.
- **Licence:** opendata.swiss `terms_open` for Zürich, Bern and Geneva, `terms_by` for Basel.
- **Pitfalls:** attributes, service type and default coordinate system differ from town to town.
- **Role here:** **rejected** as a source of trees on federal parcels (measured for Bern). Of possible use as outside examples of species and crown size.

| Data set | Request that worked | Answer |
|---|---|---|
| Baumkataster Stadt Bern | `https://map.bern.ch/arcgis/services/Geoportal/Baumkataster/MapServer/WFSServer?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=Geoportal_Baumkataster:Baumkataster&OUTPUTFORMAT=GEOJSON&COUNT=3` | 24 103 trees; genus, species, type (Laubbaum …), year of planting |
| Baumkataster Stadt Zürich | `https://www.ogd.stadt-zuerich.ch/wfs/geoportal/Baumkataster?SERVICE=WFS&VERSION=1.1.0&REQUEST=GetFeature&TYPENAME=baumkataster_baumstandorte&OUTPUTFORMAT=GeoJSON&MAXFEATURES=3` | 81 440 trees; species, category (Parkbaum …), crown diameter, year of planting |
| Baumkataster Basel-Stadt | `https://data.bs.ch/api/explore/v2.1/catalog/datasets/100052/records?limit=2` | 32 633 trees; species, age, protection |
| Inventaire cantonal des arbres isolés, Geneva | `https://vector.sitg.ge.ch/arcgis/rest/services/SIPV_ICA_ARBRE_ISOLE/FeatureServer/0/query?where=1=1&outFields=*&resultRecordCount=2&f=geojson&outSR=2056` | 241 007 trees; species, height, crown diameter, class (Feuillus …), surface below |

### Green-space registers of Zürich and Luzern

- **What:** the register of the ground a city's parks department looks after, polygon by polygon, each with a care profile — the same kind of record as the federal inventory, in profiles of the same family (the BBL standard says its descriptions go back in part to those of the VSSG, the association of the city parks departments).
- **Publisher:** Grün Stadt Zürich (an extract of its Flächenmanagementsystem, FMS); Stadtgärtnerei Luzern. Both catalogued on opendata.swiss.
- **Coverage, currency:** one city each, and only the ground the department maintains: parks, schools, cemeteries, sports grounds, housing estates, street greenery. Zürich is updated weekly (catalogue: state of 4 June 2026), Luzern was last changed on 18 November 2026. Neither carries a survey date per polygon.
- **Geometry, CRS:** polygons. Zürich: WGS 84 or Web Mercator from the WFS. Luzern: LV95.
- **Access:** table below. Downloaded and counted on 30 November 2026.
- **Licence:** opendata.swiss `terms_open` for both: free use.
- **Pitfalls:** Zürich's file links on the catalogue lead to an order form, not to a file: use the WFS, which returns the whole set in one request (99 MB of GeoJSON). Zürich's care profile has no field of its own: it is the text after the number in `pflegeeinheit` («2864 Blumenwiese»). 683 of Zürich's and 44 of Luzern's outlines intersect themselves and need repairing. Luzern's GeoPackage holds curved outlines that not every reader accepts; its GeoJSON does not. 64 of Luzern's 22 019 records have no geometry. Both hold symbols instead of outlines for small things: Zürich 15 110 tree pits of its street-tree unit (median 5.3 m²), Luzern 4 469 graves (median 1.9 m²).
- **Role here:** **candidate** for training and test data of stage 2 — labels for the classes inside the public «garden», some twenty times the area of the federal survey. Not a source for federal parcels, and no help with scope: like the federal inventory they record what their owner maintains. Class lists and their mapping to the BBL standard: [below](#city-registers-zürich-and-luzern).

| | Stadt Zürich | Stadt Luzern | Federal survey, for comparison |
|---|---|---|---|
| Catalogue | [Grünflächen](https://opendata.swiss/de/dataset/grunflachen1) | [Grünflächen](https://opendata.swiss/de/dataset/grunflachen) | – |
| Request that worked | `https://www.ogd.stadt-zuerich.ch/wfs/geoportal/Gruenflaechen?SERVICE=WFS&VERSION=1.1.0&REQUEST=GetFeature&TYPENAME=gruenflaechen&OUTPUTFORMAT=application/vnd.geo%2Bjson&SRSNAME=EPSG:4326` | `https://map.stadtluzern.ch/ogd/ogddownload/gis/gruenraum/gruenraum/gruenflaeche_json.zip` (GeoJSON and the code list as xlsx) | [`prototype-main/data`](../../../prototype-main/data) |
| Polygons | 61 247 | 21 955 | 3 282 |
| Area | 879.5 ha | 206.1 ha | 40.5 ha |
| Sites | 2 630 (`pflegeareal`) | 541 (`Anlagename`) | 73 Standorte |
| Classes | 46 care profiles | 21 types (`Grünflächentyp`) | 44 profiles, 39 in use |
| Median polygon | 14 m² | 6 m² | 18 m² |
| Other attributes | `pflegestufe` 1–3; kind of site (`erfassungseinheit`: 18 values, among them 652 Verwaltungsbauten with 10.3 ha, 643 Schulbauten with 158 ha, 611 Parkanlagen with 246 ha) | name of the site | effort factor, irrigation, height of hedges |
| Polygons overlapping | 0.03 % of the area | 0.17 % | 0.5 % |

### OpenStreetMap

- **What:** the volunteers' map: footways and paths with their `surface`, hedges (`barrier=hedge`), walls, single trees (`natural=tree`), lawns and parks (`landuse=grass`, `leisure=park`).
- **Publisher:** the OpenStreetMap contributors.
- **Coverage, currency:** worldwide and uneven: dense where someone mapped. Test box: 309 objects, among them 106 trees, 28 footways, 6 hedges, 4 lawns and 88 buildings.
- **Geometry, CRS:** points, lines and polygons, WGS 84; position not measured here.
- **Access:** Overpass API: POST to `https://overpass-api.de/api/interpreter` with `data=[out:json][timeout:25];(way(46.9270,7.4195,46.9300,7.4240);node(46.9270,7.4195,46.9300,7.4240)[natural=tree];);out geom;` — the box is south, west, north, east.
- **Licence:** ODbL, as the answer of the service states.
- **Pitfalls:** the public server answered 502 on two of five tries; what is not mapped is not thereby absent; tags are free text; whether the ODbL binds an inventory derived from it has to be settled before use.
- **Role here:** **not used yet**. The only public source that draws garden paths and hedges as objects inside a Gartenanlage — where someone mapped them. Completeness against the survey not measured.

## Considered and rejected

| Source | What it is | Checked | Why not |
|---|---|---|---|
| SWISSIMAGE RS (swisstopo) | four bands at 16 bit, as orthorectified image strips, not as a mosaic | product page | Swisstopo's product page says it cannot be downloaded; it is ordered by e-mail and, according to the help line, delivered on a hard drive. The test should be repeatable by anyone with a browser, so it does without. What is lost: the near-infrared band, the usual means of telling living vegetation from everything else. Earlier Swiss projects found the loss small (see [RELATED-PROJECTS.md](RELATED-PROJECTS.md)) |
| Sentinel-2 (swissEO S2-SR, swisstopo) | surface reflectance of every overpass since 2015, 10 m | STAC collection `ch.swisstopo.swisseo_s2-sr_v200`, files up to 29 November 2026 | one cell is 100 m², the median surveyed polygon 17.6 m². Could show the mowing of large meadows; untested |
| Vegetation height from Sentinel (WSL / BAFU) | the third series of the height model, 10 m | file header | too coarse |
| Arealstatistik (BFS) | land use and cover in 72 categories at sample points | `identify` on `ch.bfs.arealstatistik`: four points in the test box | one point per hectare: a statistic, not a map |
| VECTOR25 Hecken und Bäume (swisstopo) | hedges and rows of trees as lines | `identify` on `ch.swisstopo.vec25-heckenbaeume`: a line with its length, nothing else | data of 1998 to 2006, taken from the printed map |
| Cantonal aerial images (geodienste.ch, topic `luftbild`) | the cantons' own flights | list of services | no data for Bern and 18 other entries; a free WMS in AG, JU, LU, ZG and ZH only |
| Ownership | who owns a parcel | attributes of both parcel layers; names of the 880 layers of the federal API | not public as data: neither parcel layer names an owner, and no layer of federal real estate was found |

## Mapping to the BBL standard

The target of the test is the BBL standard: its categories and profiles
([BBL-TARGET-TAXONOMY.md](../BBL-TARGET-TAXONOMY.md)). The tables below take every class of the two public
layers and say what it is in the other layer, what the survey records on it, and how it
maps to the standard. The measured columns are counted cell by cell on the 79 learning
parcels (101.9 ha; `python -m greeninv.evaluate.compare_bases`, stored in `model/base_comparison.json`).

The columns are the same in all three tables:

| Column | Meaning |
|---|---|
| Class | the value as the layer delivers it |
| In the other layer | the class the same ground carries in the other public layer, with the share measured; an asterisk marks pairs taken from the habitat map's data description because the class was not met |
| Area | on the learning parcels; «–» where the class was not met |
| In the inventory | the share of that area the survey records at all |
| BBL standard | the categories the survey records there, with their share of the class's area; a profile is named where the class points to one |
| Mapping | **1 : 1** one class, one category · **1 : n** one class, several categories: it has to be divided · **n : 1** several classes, one category · **none** nothing in the standard |
| Comment | the problem, and the conclusion for the test |

### Official land cover (Bodenbedeckung)

All 26 values, in the groups of the official survey's data model. Verbatim definitions:
[DATAMODEL.md](../../../prototype-main/docs/DATAMODEL.md), Section 5.3.

| Class | In the other layer | Area | In the inventory | BBL standard | Mapping | Comment |
|---|---|---|---|---|---|---|
| **Gebäude** | 9.2 Bauten 97 % | 21.3 ha | 16 % | Spezielle Bepflanzungsformen 12 % (the roof profiles) | 1 : n | Says where a roof is: 95 % of the surveyed roof area lies on one. Says nothing about what is on it, and 84 % of the building area has no roof in the inventory. **Use as the frame for roofs**; the profile has to come from the image. |
| *Befestigt:* Strasse, Weg | 9.3.2 Asphalt- und Betonstrasse 84 %, 9.3.3 Naturstrasse, Weg 15 % | 1.8 ha | 19 % | Beläge 17 % | n : 1 | Mostly public road outside the mandate. The kind of surface is not given. **Beläge where in scope**; the scope is not in the data. |
| Trottoir | 9.3.2 Asphalt- und Betonstrasse 97 % | 0.3 ha | 38 % | Beläge 35 % | n : 1 | As Strasse, Weg. |
| Verkehrsinsel · Flugplatz | 9.3 Verkehrswege * | – | – | – | – | Not met. A planted traffic island would be a Rabatte. |
| Bahn | 9.3.4 Bahngleis 95 % | 0.05 ha | 90 % | Rabatten 90 % | none | One place, where a track bed is planted. No rule follows. |
| Wasserbecken | 1.1.1.2 Brunnen 92 % | 0.03 ha | 69 % | Wasserflächen 46 % (Brunnen) | 1 : 1 | A clean pair, on very little ground. |
| Übrige befestigte | 9.0.2 Versiegelte Fläche ohne erkennbare Nutzung 98 % | 18.7 ha | 26 % | Beläge 21 % | n : 1 | Yards, car parks, forecourts: 59 % of all surveyed Beläge lie here. Three quarters of it are not in the inventory, and the kind of surface is not given. **Beläge where in scope.** |
| *Humusiert:* Acker, Wiese, Weide | 8.2 Feldkulturen 50 %, 4.5.1 Talfettwiesen 18 %, 4.0.1 Kunstwiese 12 % | 36.0 ha | 9 % | Wiesen 6 % | none | Fields and meadows in one value. The habitat map divides it, which is why it is the better base outside settlements. **Not inventory**, but for a maintained edge. |
| Reben · Übrige Intensivkultur | 8.1.6 Rebberg, 8.2 Feldkulturen * | – | – | – | none | Not met. The inventory records fruit trees as points. |
| **Gartenanlage** | 8.2.3 … Garten 93 % | 18.8 ha | 86 % | Wiesen 39 %, Rasen 17 %, Gehölzflächen 10 %, Beläge, Rabatten, Hecken | 1 : n | The heart of the inventory in one polygon: 70 % of all surveyed green lies here, and 27 % of the surveyed Beläge — the garden paths. **The frame for the green**; its division is what no public layer has. |
| Hoch-, Flachmoor | 2.4 Hochmoore * | – | – | – | none | Not met. |
| Übrige humusierte | 4.0.0.0.2 Rasen, mittel dynamisch 43 %, 4.5.1 Talfettwiesen 25 %, 4.0.0.0.3 Rasen, nicht dynamisch 22 % | 0.5 ha | 72 % | Wiesen 39 %, Rabatten 10 %, Rasen 9 % | 1 : n | Green strips along roads: small, mostly maintained. As Gartenanlage. |
| *Gewässer:* Stehendes Gewässer | 1.1 Stehende Gewässer 99 % | 0.2 ha | 100 % | Wasserflächen 46 % (Gewässer, ruhend, naturnah), Wiesen 33 %, Rabatten 12 % | 1 : 1 | The profile includes the planted edge; the survey records that edge as meadow or bed. **Maps to the profile**; the edge is the garden's problem again. |
| Fliessendes Gewässer | 1.2 Fliessgewässer 56 %, 6 Wälder 31 % | 0.4 ha | 0 % | – | none | The standard has no profile for running water. **Exclude.** |
| Schilfgürtel | 2.1 Ufer mit Vegetation * | – | – | – | – | Not met. |
| *Bestockt:* Geschlossener Wald | 6 Wälder 33 %, 6.2 Buchenwälder 20 %, 6.2.4 Zahnwurz-Buchenwald 20 % | 3.6 ha | 45 % | Gehölzflächen 40 % (Wald, Parkwald) | n : 1 | Clean as a category. In scope on some Standorte and not at all on others. **Gehölzflächen where in scope.** |
| Wytweide dicht · Wytweide offen | – | – | – | – | none | Not met. |
| Übrige bestockte | 6 Wälder 83 % | 0.3 ha | 100 % | Gehölzflächen 85 %, Wiesen 13 % | n : 1 | Small woods and stream banks, all maintained here. |
| *Vegetationslos:* Fels · Gletscher, Firn · Geröll, Sand · Abbau, Deponie · Übrige vegetationslose | 3.x, bare ground or 7.1 * | – | – | – | none | Not met. |

### Habitat map, ground layer

Every habitat type met on at least 300 m². Full list of the typology:
[DATAMODEL.md](../../../prototype-main/docs/DATAMODEL.md), Section 5.4.

| Class | In the other layer | Area | In the inventory | BBL standard | Mapping | Comment |
|---|---|---|---|---|---|---|
| **9.2 Bauten** | Gebäude 100 % | 20.7 ha | 17 % | Spezielle Bepflanzungsformen 12 % (the roof profiles) | 1 : n | The same polygons as Gebäude. **Frame for roofs.** |
| 9221 Gründach | Gebäude | 63 m² | – | by its name, Dachbegrünung | – | The one class that names a BBL profile — and it is all but absent, where the survey records 2.6 ha of roofs. **Not usable.** |
| 9.0.2 Versiegelte vegetationslose Fläche ohne erkennbare Nutzung | Übrige befestigte 97 % | 18.8 ha | 25 % | Beläge 20 % | n : 1 | The same polygons as Übrige befestigte. **Beläge where in scope.** |
| 9.3.2 Asphalt- und Betonstrasse | Strasse, Weg 82 %, Trottoir 15 % | 1.9 ha | 25 % | Beläge 22 % | n : 1 | By its name Asphaltbelag or Betonplatten. The road network of a town is one feature, which the API delivers without geometry. |
| 9.3.3 Naturstrasse, Weg | Strasse, Weg 81 % | 0.3 ha | 9 % | Beläge 7 % | n : 1 | By its name Chaussierung; rarely in the inventory. |
| 9.3.4 Bahngleis | Bahn 99 % | 0.05 ha | 90 % | Rabatten 90 % | none | One place. |
| **8.2.3 Hackfruchtacker (Sommerkultur), Garten** | Gartenanlage 97 % | 18.0 ha | 84 % | Wiesen 36 %, Rasen 17 %, Gehölzflächen 10 %, Beläge 9 %, Rabatten 6 %, Hecken 5 % | 1 : n | The same polygons as Gartenanlage; the name misleads, in a settlement this class is the garden. **The frame for the green.** |
| 8.2 Feldkulturen (Äcker) | Acker, Wiese, Weide 100 % | 18.0 ha | 0 % | – | none | Never in the inventory. **Exclude** — the most useful single statement a public layer makes. |
| 4.5.1 Talfettwiesen | Acker, Wiese, Weide 93 % | 7.1 ha | 6 % | – | none | Farm meadow. **Exclude**, at a small cost. |
| 4.0.1 Kunstwiese auf Fruchtfolgefläche | Acker, Wiese, Weide 100 % | 4.3 ha | 0 % | – | none | **Exclude.** |
| 4.5.3 Talfettweide | Acker, Wiese, Weide 79 %, Gartenanlage 19 % | 3.8 ha | 21 % | Wiesen 15 % | none | Pasture; the fifth that is recorded lies where the land cover says garden. |
| 4.0.0.0.3 Rasen, nicht dynamisch | Acker, Wiese, Weide 95 % | 2.1 ha | 81 % | Wiesen 41 %, Anderes 28 %, Gehölzflächen 7 % | 1 : n | The map's own lawn classes. By name Rasen, in the survey mostly Wiesen — but they do mark *maintained* grass inside what the land cover calls farmland. **Grass in scope; lawn or meadow stays open.** |
| 4.0.0.0.2 Rasen, mittel dynamisch | Acker, Wiese, Weide 84 %, Übrige humusierte 15 % | 1.3 ha | 84 % | Wiesen 74 % | 1 : n | As above. |
| 4.0.0.0.1 Rasen, dynamisch | Acker, Wiese, Weide 95 % | 0.7 ha | 60 % | Wiesen 48 % | 1 : n | As above. |
| 6 Wälder | Geschlossener Wald 69 %, Übrige bestockte 16 % | 1.8 ha | 57 % | Gehölzflächen 41 % (Wald, Parkwald) | n : 1 | Forest without a named type. |
| 6.2 Buchenwälder | Geschlossener Wald 90 % | 0.8 ha | 98 % | Gehölzflächen 93 % | n : 1 | |
| 6.2.3 Waldmeister-Buchenwald | Geschlossener Wald 62 %, Acker, Wiese, Weide 34 % | 0.8 ha | 31 % | Gehölzflächen 27 % | n : 1 | |
| 6.2.4 Zahnwurz-Buchenwald | Geschlossener Wald 93 % | 0.8 ha | 0 % | – | none | The forest type says nothing about the mandate: one type is recorded in full, another not at all, each on one or two Standorte. **Gehölzflächen where in scope.** |
| 1.1 Stehende Gewässer | Stehendes Gewässer 98 % | 0.2 ha | 98 % | Wasserflächen 46 % (Gewässer, ruhend, naturnah), Wiesen 33 %, Rabatten 12 % | 1 : 1 | As Stehendes Gewässer. |
| 1.1.1.2 Brunnen | Wasserbecken 63 %, Übrige befestigte 30 % | 0.05 ha | 79 % | Wasserflächen 52 % (Brunnen), Beläge 18 % | 1 : 1 | A clean pair by name, on very little ground. |
| 1.2 Fliessgewässer | Fliessendes Gewässer 84 % | 0.3 ha | 0 % | – | none | **Exclude.** Delivered without geometry by the API. |
| Wetlands (2.x), 4 Grünland, 5.3 Gebüsche, 7.1 Trittrasen und Ruderalfluren, 9.4 sealed sports grounds | various | under 0.15 ha each | – | – | – | Too little to say. |

### Habitat map, trees and shrubs

The land cover has no counterpart: it does not record single trees or shrubs as surfaces.

| Class | In the other layer | Area | In the inventory | BBL standard | Mapping | Comment |
|---|---|---|---|---|---|---|
| **6000 Einzelbaum** | – | 7.6 ha of crown, 1 125 crowns | 72 % of the ground below | the tree profiles (points); below the crown Wiesen 22 %, Gehölzflächen 16 %, Rasen 13 % | n : 1 | 1 582 trees are surveyed against 1 125 crowns, but they are largely not the same trees: 45 % of the crowns hold no surveyed tree, about half of the surveyed trees stand in no crown, and only 116 crowns hold two or more ([method review, finding 2](../reviews/2026-11-30-method-review.md#2-trees)). Crown area, height and evergreen or not are given; species and profile (large or small crown, fruit) are not. A crown hides the ground below it. **The only public source for trees, and a weak one**: the count is right in sum by two errors that cancel. |
| 5.3 Gebüsche | – | 1.5 ha | 77 % of the ground below | Wiesen 20 %, Hecken 14 %, Gehölzflächen 14 %, Rabatten 10 % | 1 : n | Woody patches mostly below 3 m, outlined on a 1 m grid — but 73 % of them reach 3 m or more, and 12 % of the surveyed trees stand in one and not in a tree crown. **A hint for woody ground, not an outline — and not free of trees.** |

A point inside each surveyed element was also looked up in this data set (a sample, taken
before stage 1):

| Surveyed | Sample | With a tree or shrub feature at the point | Of which |
|---|---|---|---|
| Trees (points with a species) | 120 | 74 % | 71 Einzelbaum, 18 Gebüsche |
| Hecken, polygons of at least 25 m² | 60 | 58 % | 27 Einzelbaum, 8 Gebüsche |
| Gehölzflächen, at least 25 m² | 60 | 55 % | 22 Einzelbaum, 11 Gebüsche |
| Rasen and Wiesen, as a check | 60 | 20 % | 12 Einzelbaum |
| Beläge, as a check | 40 | 13 % | 4 Einzelbaum, 1 Gebüsche |

### What the mappings say

- **Only water maps 1 : 1**, on 0.2 ha.
- **«none» is the most valuable answer.** Fields, farm grassland and rivers are never in
  the inventory: 37 ha of the 102 can be excluded without looking.
- **n : 1 gives the category and withholds the scope.** Buildings, sealed ground, roads and
  forest are roofs, Beläge and Gehölzflächen where they are surveyed at all — between a
  sixth and a half of their area.
- **1 : n is the garden.** 86 % of it is in the inventory, as six categories, and the
  standard's profiles lie one level below that. No public class reaches them.
- **The two layers are one in settlements** — the habitat map takes the land cover's
  polygons over — and differ in the open land, where the habitat map is finer and, for
  this purpose, better ([RESULTS.md](../RESULTS.md#which-public-base)).

So the public layers are a frame for the BBL standard, not a source of it: they say where
its classes cannot be, where the buildings stand and where the garden is. The classes
themselves have to come from elsewhere.

### City registers: Zürich and Luzern

The two city registers ([access and pitfalls](#green-space-registers-of-zürich-and-luzern))
are not public layers to translate, but surveys of the same kind as the federal one: the
question is whether their classes are the BBL's classes. Counted on the files downloaded
on 30 November 2026; the columns «BBL standard», «Mapping» and «Comment» are a judgement
from the names and from the standard's descriptions, not a measurement.

| Column | Meaning |
|---|---|
| Class | the care profile or type as the register names it |
| Polygons, Area | in the whole register |
| BBL standard | category · profile of the BBL list; «no profile» where only the category fits |
| Mapping | **1 : 1** the same profile (a split by size or height that a rule can make counts as one) · **1 : n** one class, several BBL profiles · **n : 1** several classes, one profile · **category only**, **nearest** or **none** where the BBL list has no counterpart · **area ↔ point** an area here, a point in the BBL list |

**Stadt Zürich** — 46 care profiles, 879.5 ha.

| Class | Polygons | Area | BBL standard | Mapping | Comment |
|---|---:|---:|---|---|---|
| Blumenwiese | 19 246 | 218.60 ha | Wiesen · Blumenwiese klein- / grossflächig | 1 : 1, size by rule | 13 031 of the polygons are tree pits of the street-tree unit (median 5.3 m², 7.8 ha in all): symbols, to be left out |
| Gebrauchsrasen | 3 624 | 131.64 ha | Rasen · Gebrauchsrasen klein- / grossflächig | 1 : 1, size by rule | the same profile |
| Asphalt und Ortbeton | 2 588 | 104.06 ha | Beläge · Asphaltbelag | n : 1 | cast concrete has no profile of its own in the BBL list |
| Strauchbepflanzung | 6 516 | 95.07 ha | Gehölzflächen · Gehölzrabatte; Gehölzrabatte mit Bodendecker | 1 : n | whether ground cover grows beneath is not recorded |
| Chaussierung | 4 135 | 65.57 ha | Beläge · Chaussierung | 1 : 1 | the same profile |
| Sportrasen - Bodennah, DIN, Hybrid | 156 | 56.99 ha | Rasen · Strapazierrasen / Sportrasen | 1 : 1 | a profile the federal survey does not use; pitches of 3 000 m² |
| Pflasterung und Plattenbeläge (inkl. Rasengitter) | 4 811 | 35.04 ha | Beläge · Betonplatten, Verbund-, Natursteine; Naturstein-Pflästerung; Rasengittersteine | 1 : n | three BBL profiles in one class |
| Grabpflege | 1 115 | 23.01 ha | Rabatten · Grab | 1 : 1 | cemeteries: a profile the federal survey does not use |
| Blumenrasen | 952 | 19.99 ha | Rasen · Blumenrasen | 1 : 1 | the same profile |
| Kunststoffrasen unverfüllt | 64 | 17.53 ha | Beläge · Kunstrasen | n : 1 | not in use in the federal survey |
| Formhecke | 3 796 | 12.58 ha | Hecken · Formhecke unter / über 1.5 m | 1 : 1, height by rule | no height recorded: needs height data |
| Mietergarten | 1 091 | 12.46 ha | – | none | tenants' gardens |
| Ruderalvegetation | 398 | 10.80 ha | Rabatten · Ruderalfläche | 1 : 1 | the same profile |
| Wildhecke | 320 | 10.44 ha | Hecken · Wildhecke | 1 : 1 | the same profile |
| Fallschutz fest | 691 | 8.64 ha | Beläge · Fallschutzplatten / -beläge | 1 : 1 | playgrounds |
| Verpachtet | 14 | 7.08 ha | – | none | leased ground: no statement on what grows there |
| Staudenbepflanzung | 1 864 | 7.06 ha | Rabatten · Staudenmischpflanzung extensiv / intensiv | 1 : n | intensity is not in the class; the Pflegestufe may stand in for it |
| Fallschutz lose | 419 | 4.07 ha | Beläge · Holzhäckselbelag; Sand | 1 : n | loose fall protection of any material |
| Tennenbelag | 62 | 3.90 ha | Beläge · Kunststoff- / Sportbelag | nearest | clay sports surface; the BBL list has no such profile |
| Bodendecker | 693 | 3.78 ha | Gehölzflächen · Bodendecker | 1 : 1 | the same profile |
| Treppe, Sitzstufe | 2 303 | 3.01 ha | Beläge · no profile | category only | built elements; no BBL profile |
| Sandfläche (Spiel / Sport) | 614 | 2.98 ha | Beläge · Sand | 1 : 1 | the same profile |
| Mauer | 2 558 | 2.88 ha | Anderes · no profile | category only | built elements; no BBL profile |
| Schotterrasen | 246 | 2.71 ha | Beläge · no profile | nearest: Rasengittersteine | gravel lawn; no BBL profile |
| Kontrolle GSZ | 58 | 2.63 ha | – | none | by its name, ground the department only inspects |
| Sonstige | 962 | 2.55 ha | Anderes · Anderes | 1 : 1 | catch-all in both lists |
| Parkwald | 31 | 2.18 ha | Gehölzflächen · Parkwald | 1 : 1 | the same profile |
| Kunststoffrasen verfüllt | 7 | 2.12 ha | Beläge · Kunstrasen | n : 1 |  |
| Dachbegrünung extensiv | 58 | 1.88 ha | Spezielle Bepflanzungsformen · Dachbegrünung, extensive Staudenmischsaat | 1 : 1 | only 58 polygons: roofs are mostly outside this register |
| Schulgarten | 105 | 1.57 ha | – | none | kitchen gardens of schools |
| Brunnen, Wasserbecken, Planschbecken | 327 | 1.14 ha | Wasserflächen · Brunnen | 1 : 1 |  |
| Gewässer ruhend | 87 | 0.89 ha | Wasserflächen · Gewässer, ruhend, naturnah | 1 : 1 | the same profile |
| Schülergarten | 29 | 0.89 ha | – | none |  |
| Holzbelag | 119 | 0.77 ha | Beläge · no profile | category only | no BBL profile |
| Hochstaudenflur | 49 | 0.53 ha | Wiesen · Saumvegetation; Feuchtwiese | nearest | tall-herb vegetation |
| Vertikalbegrünung | 398 | 0.51 ha | point profile: Schling- und Kletterpflanze | area ↔ point | an area here, a point in the BBL list |
| Holz- und Rindenschnitzelbelag (Finnenbahn) | 32 | 0.47 ha | Beläge · Holzhäckselbelag | 1 : 1 |  |
| Uferverbauung | 39 | 0.29 ha | Anderes · no profile | category only |  |
| Wechselflor | 124 | 0.26 ha | Rabatten · Wechselflor | 1 : 1 | the same profile |
| Gefäss- und Trogbegrünung im Aussenbereich | 340 | 0.25 ha | point profile: Mobiles Pflanzgefäss | area ↔ point |  |
| Beetrosen | 113 | 0.24 ha | Rabatten · Beetrosen | 1 : 1 | the same profile |
| Gebäude | 7 | 0.11 ha | – | none |  |
| Moorbeet | 11 | 0.09 ha | Rabatten · Moorbeet | 1 : 1 | the same profile |
| Nutzgarten | 6 | 0.07 ha | – | none |  |
| Trockenmauer | 43 | 0.06 ha | Anderes · no profile | category only |  |
| Gewässer fliessend | 26 | 0.06 ha | Wasserflächen · no profile | category only | the BBL list has standing water and fountains only |

**Stadt Luzern** — 21 types and records without one, 206.1 ha.

| Class | Polygons | Area | BBL standard | Mapping | Comment |
|---|---:|---:|---|---|---|
| Wiesen | 1 901 | 68.25 ha | Wiesen · Blumenwiese klein- / grossflächig; Feuchtwiese; Saumvegetation; Magerrasen | 1 : n | one class for every meadow |
| Gebrauchsrasen | 4 124 | 32.54 ha | Rasen · Gebrauchsrasen klein- / grossflächig | 1 : 1, size by rule | 3 311 of the polygons lie in cemeteries, with a median of 2 m²; elsewhere the median is 51 m² |
| Hartbeläge | 4 682 | 23.06 ha | Beläge · Asphaltbelag; Betonplatten, Verbund-, Natursteine; Naturstein-Pflästerung | 1 : n | the surface material is not recorded |
| Gehölze naturnah | 1 140 | 22.38 ha | Gehölzflächen · Wildhecke (Hecken); Parkwald; Wald | 1 : n, across categories | no class for hedges: a natural hedge and a wood are one |
| Chaussierung | 1 166 | 15.80 ha | Beläge · Chaussierung | 1 : 1 | the same profile |
| Sportrasen | 16 | 8.28 ha | Rasen · Strapazierrasen / Sportrasen | 1 : 1 | not in use in the federal survey |
| Kunstrasen | 20 | 7.08 ha | Beläge · Kunstrasen | 1 : 1 | not in use in the federal survey |
| Gehölze gärtnerisch | 2 342 | 6.91 ha | Gehölzflächen · Gehölzrabatte; Bodendecker; Gehölzrabatte mit Bodendecker; Formhecke (Hecken) | 1 : n, across categories | clipped hedges are in here |
| Bauwerksbegrünung | 199 | 3.63 ha | Spezielle Bepflanzungsformen · Dachbegrünung extensiv / intensiv | 1 : n | greening of any structure, roofs and walls |
| Kunststoffbeläge | 302 | 3.62 ha | Beläge · Kunststoff- / Sportbelag; Fallschutzplatten / -beläge | 1 : n |  |
| Schotterrasen | 364 | 3.49 ha | Beläge · no profile | nearest: Rasengittersteine | no BBL profile |
| Weichgruben | 259 | 3.27 ha | Beläge · Sand; Holzhäckselbelag | 1 : n | soft pits under play equipment |
| Grab | 4 469 | 1.69 ha | Rabatten · Grab | 1 : 1 | 4 469 graves, median 1.9 m² |
| Blumenrasen | 141 | 1.61 ha | Rasen · Blumenrasen | 1 : 1 | the same profile |
| Wasser | 216 | 1.50 ha | Wasserflächen · Gewässer, ruhend, naturnah; Brunnen | 1 : n |  |
| Stauden naturnah | 210 | 0.85 ha | Rabatten · Staudenmischpflanzung, extensiv | 1 : 1 | the split the BBL makes |
| (empty) | 63 | 0.73 ha | – | none | no type entered |
| Ruderalfläche | 36 | 0.57 ha | Rabatten · Ruderalfläche | 1 : 1 | the same profile |
| Stauden gärtnerisch | 119 | 0.41 ha | Rabatten · Staudenmischpflanzung, intensiv | 1 : 1 | the split the BBL makes |
| unbekannt | 33 | 0.24 ha | – | none |  |
| Wechselflor/Rosen | 95 | 0.22 ha | Rabatten · Wechselflor; Beetrosen | 1 : n |  |
| Pflanzgefässe | 58 | 0.01 ha | point profile: Mobiles Pflanzgefäss | area ↔ point |  |

**What the two lists say.**

- **The categories carry over almost completely:** 97 % of Zürich's area and 99.5 % of
  Luzern's fall into one of the nine BBL categories. What does not is ground the city
  does not plant itself (tenants' and school gardens, leased land).
- **At profile level Zürich is close, Luzern is coarse.** 65 % of Zürich's area lies in a
  class that is one BBL profile, another 14 % in classes that merge into one; in Luzern
  33 % does. Luzern has one class for all hard surfaces, one for all meadows and none for
  hedges: a clipped hedge is «Gehölze gärtnerisch», a natural one «Gehölze naturnah».
- **The mix is another one.** By category, as shares of the mapped area:

  | | Rasen | Wiesen | Rabatten | Hecken | Gehölzflächen | Beläge | Roofs | Water | Anderes |
  |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
  | Federal survey | 14.9 % | 31.5 % | 4.9 % | 3.7 % | 15.3 % | 19.8 % | 7.7 % | 0.3 % | 2.0 % |
  | Zürich | 24.4 % | 25.7 % | 4.9 % | 2.7 % | 11.8 % | 29.4 % | 0.2 % | 0.2 % | 0.7 % |
  | Luzern | 20.7 % | 33.3 % | 1.8 % | – | 14.3 % | 27.4 % | 1.8 % | 0.7 % | – |

  Roofs are all but absent from the city registers; sports turf and cemeteries, absent
  from the federal survey, hold 9 % and 15 % of Zürich's area.

**Against the habitat map.** A random sample of sites was crossed with the habitat map in
the same way as the federal parcels: 28 sites of Zürich's administrative, social and
cultural buildings, 25 of its schools, 30 sites in Luzern without cemeteries (41 ha in
all; sites of at least 1 000 m² within 300 m).

| Of the recorded ground … | Federal survey | Zürich: administrative, social, cultural | Zürich: schools | Luzern |
|---|---:|---:|---:|---:|
| Recorded ground crossed | 30.6 ha | 8.1 ha | 17.2 ha | 15.8 ha |
| … lies in the public «garden» | 50 % | 45 % | 52 % | 47 % |
| Rasen lies in the public «garden» | 89 % | 89 % | 90 % | 96 % |
| Beläge lie on public sealed ground | 65 % | 85 % | 87 % | 76 % |
| Beläge lie in the public «garden» (paths) | 26 % | 10 % | 13 % | 22 % |
| Roofs lie on a public building | 95 % | 99 % | – | 97 % |
| **Inside the public «garden»:** Rasen | 20 % | 45 % | 55 % | 35 % |
| Wiesen | 43 % | 18 % | 18 % | 26 % |
| Gehölzflächen | 12 % | 20 % | 12 % | 21 % |
| Beläge | 11 % | 8 % | 11 % | 16 % |
| Rabatten | 7 % | 3 % | 1 % | 2 % |
| Hecken | 6 % | 6 % | 2 % | – |

The frame is the same everywhere: the survey's classes lie where the public layers put
garden, sealed ground and buildings, in the cities as on federal ground. The split of the
garden is not: federal gardens are two parts meadow to one part lawn, the cities' the
other way round. Shares learned on one owner do not hold for another — which is one more
reason why the split has to come from the image and not from a table.

**Fit to the aerial image.** Five crops of 110 m at 10 cm per pixel were drawn, three
looked at: outlines of paths, courts, beds and roofs lie within a few decimetres of the
visible edges, as in the federal survey of 2025.

![Polygons of Zürich's register over the aerial image](images/register-zurich-overlay.jpg)

*A school in Zürich. White: paved; yellow: Blumenwiese (the circles are tree pits, drawn
as symbols); green: woody areas; pink: beds; cyan: hedges. Image © swisstopo, polygons
Stadt Zürich.*

![Polygons of Luzern's register over the aerial image](images/register-luzern-overlay.jpg)

*A school in Luzern. Yellow: Wiesen; light green: Gebrauchsrasen; dark green: Gehölze;
white: paved. Image © swisstopo, polygons Stadt Luzern.*

**Conclusion for the test.**

1. **Usable as labels for an image model**, for the classes the federal survey has too
   few of: lawn against meadow (132 ha Gebrauchsrasen, 20 ha Blumenrasen, 219 ha
   Blumenwiese in Zürich), hedges (3 796 Formhecken, 320 Wildhecken), the kinds of
   paving, beds. Zürich first; Luzern as a second city with coarser classes.
2. **Through a mapping to merged classes, not profile by profile.** The names agree, the
   definitions were not compared line by line, and one class here is often several there.
3. **Not as a table and not for scope.** The mix differs by owner, and the registers
   record what a city maintains, as the federal one records what the Bundesgärtnerei does.
4. **The yardstick stays the federal survey.** The target is the BBL standard; a model
   trained with city labels is tested on federal Standorte.
5. **Before use:** leave out the symbols (tree pits, graves), pair each site with the
   flight nearest in time — there is no survey date, so recent flights only — and check
   more than five crops.

## How good are the public layers as a base?

The idea: take the public polygons as the base, translate their classes into the BBL
standard, and refine only where needed. What is known so far, and what is not.

**Known, against the survey** (which sits on the aerial image to within decimetres, see
the findings):

- *Classes.* The tables above. Good for what is out of scope, good for buildings, roads
  and forest as classes, silent on scope, undivided in the garden.
- *Which base.* With the habitat map in groups the inventory total of a Standort is off
  by 54 %, with the land cover by 70 %, with neither by 93 %
  ([RESULTS.md](../RESULTS.md#which-public-base)). In settlements the two are the same
  polygons; the land cover's building footprints hold (95 % of the surveyed roof area lies
  on one).
- *Size.* The public polygons that surveyed areas lie in have a median of 1 398 m²; the
  surveyed polygons have a median of 17.6 m². The base is two orders coarser than the
  target.
- *Outlines of trees and shrubs* come from a 1 m grid of laser data and show its steps.

**Not known:**

- *Edges.* How far a public garden or road edge lies from the edge visible in the image
  and from the surveyed edge. Not measured.
- *Currency.* The habitat map is a state of 2025, with the official survey of that time;
  the images are of 2024 in Bern. Where a site was rebuilt, they differ.
- *Buildings on images before 2026.* The footprint is right on the ground; the roof in
  the image is displaced.

**What a sample would settle.** On the surveyed Standorte, automatically: for every
public edge the distance to the nearest surveyed edge, and for every public polygon how
much of it one surveyed category fills. On unsurveyed parcels, by eye on the image: a few
hundred points drawn at random per public class, each judged right or wrong, and the
edges nearest to them measured. Both would say where the base can be taken as it is, and
where it has to be redrawn.

## References

- swisstopo: [SWISSIMAGE 10 cm](https://www.swisstopo.admin.ch/de/orthobilder-swissimage-10-cm), [SWISSIMAGE RS](https://www.swisstopo.admin.ch/de/orthobilder-swissimage-rs), [swissTLM3D](https://www.swisstopo.admin.ch/de/landschaftsmodell-swisstlm3d), [swissSURFACE3D](https://www.swisstopo.admin.ch/de/hoehenmodell-swisssurface3d), [swissSURFACE3D Raster](https://www.swisstopo.admin.ch/de/hoehenmodell-swisssurface3d-raster), [swissALTI3D](https://www.swisstopo.admin.ch/de/hoehenmodell-swissalti3d); [Terms of use for free geodata](https://www.swisstopo.admin.ch/de/nutzungsbedingungen-kostenlose-geodaten-und-geodienste)
- [geo.admin.ch API documentation](https://docs.geo.admin.ch/): [identify](https://docs.geo.admin.ch/access-data/identify-features.html), [find](https://docs.geo.admin.ch/access-data/find-features.html), [STAC](https://docs.geo.admin.ch/download-data/stac-api/overview.html)
- geodienste.ch: [Amtliche Vermessung](https://www.geodienste.ch/services/av), [Nutzungsflächen](https://www.geodienste.ch/services/lwb_nutzungsflaechen), [Nutzungsplanung](https://www.geodienste.ch/services/npl_nutzungsplanung); [terms of use of opendata.swiss](https://opendata.swiss/en/terms-of-use)
- Official survey, minimal geodata model «Bodenbedeckung» (DMAV 1.0), as documented in the
  main app's [DATAMODEL.md](../../../prototype-main/docs/DATAMODEL.md), Section 5.3
- [Habitat Map of Switzerland v1.2](https://www.envidat.ch/metadata/the-habitat-map-of-switzerland-v1_2-2025),
  EnviDat, with the data description of December 2025 (class table, rules for settlements,
  translation of the land cover)
- [The Habitat Map of Switzerland: continual improvement](https://www.wsl.ch/en/projects/habitat-map-switzerland/), WSL; [Vegetation Height Model NFI](https://www.envidat.ch/metadata/vegetation-height-model-nfi), EnviDat
- [GWR, public data](https://www.housing-stat.ch/de/madd/public.html), BFS; [sonnendach.ch](https://www.sonnendach.ch/), BFE; [ÖREB-Kataster](https://www.cadastre.ch/de/oereb-kataster), swisstopo; [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API), OpenStreetMap
