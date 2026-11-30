# Related projects

Earlier work that bears on the test: the survey behind the inventory, care-profile
catalogues and city registers of the same family, the projects of the Swiss Territorial Data
Lab (STDL), other Swiss work, and work abroad on land cover from aerial images, on
green-space taxonomies and on tools. The last section says what the test should take from
it. State of 30 November 2026. Companion to [FINDINGS.md](FINDINGS.md).

**How this was read.** Reviewed on 30 November 2026. Every page cited was downloaded and
its text read or searched directly, not through a summary; figures were checked in the
source's own tables, and where a source contradicts itself the entry says so. The two city
registers were downloaded and counted. What was not found or not opened is listed
[near the end](#looked-for-not-found-or-not-verified). The columns «For the test» and the
recommendations are judgement, not statements of the sources.

## The survey behind the inventory

[Digitales Grünflächenkataster für die Bundesverwaltung](https://www.nateco.ch/referenzen/bundesgartnerei-ausschreibungsunterlagen)
— nateco AG for the BBL, since 2013.

- A GIS cadastre of all sites and care elements, recorded «mittels Feldaufnahmen» (by
  field surveys) and updated regularly.
- Object plans and data sheets per site; tender documents generated from the cadastre
  every four years; cost figures per object.
- The page names no instruments, software or data format.

For the test this means: the polygons are made for maintenance and tendering. They record
what a party has to look after, classified by how it is to be looked after.

## Care profiles and city registers

The BBL standard says its profile descriptions are based in part on those of the VSSG and
were adapted by nateco. Swiss cities keep registers in the same family of profiles, and
two publish theirs as open data.

| What | Content | Access | For the test |
|---|---|---|---|
| VSSG, *Kennzahlen Pflegekosten öffentliches Grün* (2012) | cited by the Zürich catalogue below as the source of several profile definitions; place of publication there «Gelterkirchen», presumably Gelterkinden, the seat of nateco | not found online, not read | probably the catalogue the BBL standard means — not verified |
| [Mehr als Grün: Profilkatalog naturnahe Pflege](https://doi.org/10.21256/zhaw-19488) (Grün Stadt Zürich and ZHAW, April 2019) | 32 profiles, each with a definition, its delimitation from similar profiles and its care measures: Gebrauchsrasen, Blumenrasen, Blumenwiese, Schotterrasen, Beetrosen, Moorbeet, Ruderalvegetation, Staudenbepflanzung, Wechselflor, Strauchbepflanzung, Bodendecker, Formhecken, Wildhecken, Dachbegrünung extensiv, Chaussierung and others | PDF of 227 pages, free download; no open licence stated | the BBL's names almost one to one; its delimitations are ready class definitions |
| Lists of single cities: [Grün Stadt Zürich](https://www.zhaw.ch/de/forschung/projekt/72412), [Stadtgrün Winterthur](https://www.zhaw.ch/de/forschung/projekt/78727) | Zürich's Flächenmanagement (FMS) had 37 care profiles in 2020; Winterthur is merging its lists into about 70 (project since September 2025) | project pages | every owner has its own list: the test needs a mapping table between lists |
| **[Grünflächen, Stadt Zürich](https://opendata.swiss/de/dataset/grunflachen1)** | extract of the FMS: 61 247 polygons, 880 ha, 2 630 sites; each polygon with a care profile (46 names), a Pflegestufe 1–3 and the kind of site (park, school, cemetery, housing, administrative building). Blumenwiese 219 ha (19 246 polygons, 13 031 of them tree pits), Gebrauchsrasen 132 ha (3 624), Strauchbepflanzung 95 ha (6 516), Chaussierung 66 ha, Pflasterung und Plattenbeläge 35 ha, Blumenrasen 20 ha (952), Formhecke 13 ha (3 796), Wildhecke 10 ha (320), Staudenbepflanzung 7 ha (1 864), Dachbegrünung extensiv 2 ha (58) | open data, free use; files and WFS | some twenty times the federal inventory, labelled in the same profiles: training and test data for the mix inside «garden», for hedges and for the kinds of paving |
| **[Grünflächen, Stadt Luzern](https://opendata.swiss/de/dataset/grunflachen)** | 22 019 polygons, 206 ha, 540 sites, 20 types: Wiesen 68 ha (1 901), Gebrauchsrasen 33 ha (4 124), Hartbeläge 23 ha, Gehölze naturnah 22 ha, Chaussierung 16 ha, Gehölze gärtnerisch 7 ha (2 342), Blumenrasen 1.6 ha (141) | open data, free use; GeoPackage | a second city, with a coarser list and no class for hedges: a test away from Zürich |
| Tree cadastres: [Bern](https://opendata.swiss/de/dataset/baumkataster1), [Köniz](https://opendata.swiss/de/dataset/gemeindegrun-baumkataster-gemeinde-koniz), [Zürich](https://opendata.swiss/de/dataset/baumkataster), [Basel](https://opendata.swiss/de/dataset/baumkataster-baumbestand), [Geneva](https://opendata.swiss/de/dataset/inventaire-cantonal-des-arbres-isoles1) | the trees a city or commune maintains, as points (Geneva: all recorded trees outside forest, more than 237 000 according to PROJ-TREEDET); Bern gives genus, species and planting year | open data | not the trees on federal ground, but counts against which the splitting of public crowns into trees can be tested |

Both registers were counted on the files as downloaded on 30 November 2026 (areas in
LV95), and counted again for [DATA-SOURCES.md](DATA-SOURCES.md#city-registers-zürich-and-luzern),
which maps every class to the BBL standard and sets a sample of sites against the habitat
map; 64 of Luzern's 22 019 records carry no geometry. They carry no survey date per polygon; how well their outlines fit the aerial
images was not checked; Zürich's catalogue entry calls its layer a simplified extract.
Like the federal inventory they record what the owner maintains, not all green ground.

## Swiss Territorial Data Lab

[tech.stdl.ch](https://tech.stdl.ch/) lists 23 projects and two tools. The lab has closed:
«After five successful years, the STDL project has come to an end»
([swisstopo](https://www.swisstopo.admin.ch/en/stdl-en), July 2025). Its last projects
appeared in October 2025; documentation and code stay online. The table holds the projects
that concern the test, among them three of the four pages not read before. The others
(manholes in street-view images, sinkholes, quarries from satellites, historical cadastral
plans, building ages, land-register differences, changes between two laser-scanning
surveys) do not; all but the last were judged by their abstracts.

| Project | Task | Images | Method | Result | For the test |
|---|---|---|---|---|---|
| [PROJ-SOILS](https://tech.stdl.ch/PROJ-SOILS/) (2024, extended September 2025) | soil against non-soil, through 12, later 17 land classes | SWISSIMAGE RS 10 cm of 2020, then the public SWISSIMAGE 10 cm (Fribourg 2020 without leaves, Vaud 2023 in leaf); RGB only | model of HEIG-VD (Mask2Former) trained on the French FLAIR-1 data, adapted with 9.6 km² of ground truth from Fribourg, later 14 km² there and 8.5 km² in Vaud | Matthews correlation 0.55 before adapting, 0.94 after; in the extension 0.96–0.98 in the canton trained on, 0.77–0.78 in the other. Per class (IoU): vegetated soil 0.94, green roof 0.90, asphalt and concrete 0.84, gravel and paving stones 0.77 (0.38 in Fribourg) | the closest precedent, on the test's own images. Lawn, garden and forest are one class. Weights and ground truth are public (point 6) |
| [PROJ-VEGROOFS](https://tech.stdl.ch/PROJ-VEGROOFS/) (2025) | green roofs: bare, terrace, spontaneous, extensive, lawn, intensive | SWISSIMAGE RS, RGB and near-infrared, vegetation index; canopy heights to mask overhanging trees | random forest and logistic regression for green against bare, own network for the kinds; 3 784 labelled roofs in Zürich and Geneva, more later | green against bare: recall 0.87, F1 0.85 (swisstopo's summary page: 0.84 and 0.86); kinds: recall from 0.50 (intensive) to 0.91 (bare) | its kinds are close to the inventory's roof profiles; built on near-infrared and building footprints |
| [PROJ-VIT](https://tech.stdl.ch/PROJ-VIT/) (2025) | a general model pretrained on unlabelled Swiss aerial data | SWISSIMAGE RS with near-infrared and heights (five layers) | self-supervised pretraining, then the FLAIR and PROJ-SOILS tasks | soil task: mean IoU 77.4 with five layers against 76.9 for the earlier three-band model; FLAIR: 62.2 against 62.8. Pretraining on aerial instead of everyday images: 60.5 against 60.5 (three bands) | extra layers and special pretraining gained little |
| [PROJ-ROADSURF](https://tech.stdl.ch/PROJ-ROADSURF/) (2023) | natural or artificial road surface | SWISSIMAGE RS 2018 | object detector on swissTLM3D labels | F1 0.80 on the test data (natural roads 0.62), 0.58 in a zone not trained on (natural roads 0.17); the abstract says 0.74 and 0.56, the discussion 0.86 and 0.60 | the question behind the kinds of Beläge: on roads, gravel looks like asphalt (compare PROJ-SOILS) |
| [PROJ-ROOFTOPS](https://tech.stdl.ch/PROJ-ROOFTOPS/) (2024) | free and occupied roof surface | Geneva true orthophotos 6.8 cm, laser scanning | Segment Anything, not adapted; clustering of the laser data | objects found: F1 0.75 (image), 0.78 (laser); their outlines: median IoU 0.37 and 0.35 | a general outlining model finds objects unadapted; its outlines fit poorly and shadows count as objects |
| [PROJ-TGPOOL](https://tech.stdl.ch/PROJ-TGPOOL/) (2021), PROJ-GEPOOL | swimming pools | SWISSIMAGE 10 cm RGB, the public mosaic, used at 60 cm | detector trained in Geneva and Neuchâtel, applied in Thurgau | F1 83 % on its test data; 75 % of Thurgau's registered pools found | the public mosaic carries across cantons for a distinct object |
| [PROJ-DQRY-TM](https://tech.stdl.ch/PROJ-DQRY-TM/) (2024) | extraction sites, 1999–2021 | SWISSIMAGE of all years, RGB at 1.6 m | object detector, 266 labels | F1 0.82; images with another colour stretch failed | colour differences between flights matter |
| [PROJ-SDA](https://tech.stdl.ch/PROJ-SDA/) (2024) | traces of human activity on farmland | SWISSIMAGE of all years, colour and grey, at 1.6 m | object detector, 449 labels | F1 0.53 at the best threshold, 0.39 at the threshold chosen to miss little | the authors call the number of labels «low for training a deep learning model» |
| [PROJ-DQRY](https://tech.stdl.ch/PROJ-DQRY/), [PROJ-TGLN](https://tech.stdl.ch/PROJ-TGLN/), [PROJ-TPNL](https://tech.stdl.ch/PROJ-TPNL/) (2021–2022) | quarries, silage bales, thermal panels | SWISSIMAGE 10 cm RGB | object detector; a first model, then its detections corrected by an expert and fed back as labels | quarries: F1 0.78, after one round of correction 0.85; silage bales: 92 % from 200 drawn labels and 300 corrected detections | the loop the test needs: draft, correction by a surveyor, retraining |
| [PROJ-TREEDET](https://tech.stdl.ch/PROJ-TREEDET/) (2022) | urban trees | dense laser scanning, no images | rule-based tools | F1 57–64 %, between 36 % and 90 % by sector | trees from laser data are uneven in dense planting |
| [PROJ-HETRES](https://tech.stdl.ch/PROJ-HETRES/) (2023) | health of beech trees | 3 cm orthophoto with near-infrared, laser scanning | random forest on 226 trees | overall 0.76–0.84 | depends on near-infrared |
| [PROJ-LANDSTATS](https://tech.stdl.ch/PROJ-LANDSTATS/) (2023) | change of land use for the land-use statistics | survey tables, no images | several classifiers | — | not transferable |
| [TASK-IDET](https://tech.stdl.ch/TASK-IDET/) | tool: object detector | any georeferenced image service | tiles, Detectron2, predictions as vector polygons | — | a ready pipeline, open code |

**What follows for the test.**

1. **RGB is enough to begin with — on thinner evidence than it seemed.** HEIG-VD «could
   not prove a significant performance increase» from near-infrared or a height model
   (reported by PROJ-SOILS, not tested there). In PROJ-VIT the extra layers gained nothing
   without pretraining and one to two points with it. In PROJ-ROADSURF the bands with
   near-infrared «gave very similar results and an equal F1 score». PROJ-VEGROOFS
   contradicts itself: its logistic regression lost «only 1% of decrease in recall and 3%
   in F1-score» without near-infrared, its random forest fell from 0.69 to 0.60 in recall,
   and the page says there that «a lot of information is in the NIR band». Settled since
   the first reading: the public product will do — the new ground truth of PROJ-SOILS'
   extension was drawn on it, and its training tiles are the public downloads.
2. **Start from a trained model.** PROJ-SOILS adapted a model trained on the French
   FLAIR-1 data and went from 0.55 to 0.94 with 9.6 km² of its own labels; PROJ-TGPOOL
   adapted one trained on everyday photographs.
3. **Expect a drop away from home.** A model trained in one canton lost about a fifth of
   its score in the other; the authors point to seasons and territory. They also warn that
   their test tiles lie next to training tiles, which «hinders the assessment of the
   generalization capability» — a reason to test by whole Standorte. Stage 1 has measured
   the same weakness: learned in Bern, 96 % error elsewhere
   ([RESULTS.md](../RESULTS.md#how-firm)).
4. **Too little ground truth is the usual limit** — PROJ-SDA says so of 449 labels,
   PROJ-HETRES of 226 trees.
5. **A person checks the result, and the corrections are the next training data.**
   PROJ-ROOFTOPS, PROJ-SDA and PROJ-DQRY-TM all state that detections need review;
   PROJ-DQRY, PROJ-TGLN and PROJ-TPNL trained again on the reviewed detections.
6. **The weights are public.** The repository
   [proj-soil](https://github.com/swiss-territorial-data-lab/proj-soil) (MIT) names
   download links for the FLAIR-trained model of HEIG-VD and for the model adapted to
   Fribourg and Vaud (7 GB each; both links answered on 30 November 2026) and holds the
   ground-truth polygons. It asks for a graphics card with 5 GB of memory to apply the
   model and 16 GB to train it. No licence is stated for the weights themselves.

## Other Swiss work

| Project | What | For the test |
|---|---|---|
| [Development of the Habitat Map of Switzerland](https://www.wsl.ch/en/projects/development-of-the-habitat-map-of-switzerland/) (WSL, 2019–2021) | method for mapping the habitat types from 1 m aerial images, 3D data from the same images, satellite time series and distribution models | the public layer examined in [DATA-SOURCES.md](DATA-SOURCES.md) |
| [The Habitat Map of Switzerland: continual improvement](https://www.wsl.ch/en/projects/habitat-map-switzerland/) (WSL, 2022–2025) | improvements, «primarily … urban areas, agriculture (especially cropland), and shrublands and hedgerows»; led to version 1.2 (CC BY 4.0) with the separate tree and shrub layer | towns are the declared weak point; a later version may divide them further — none is announced |
| [Grassland-use intensity maps for Switzerland](https://www.wsl.ch/en/projects/grassland-use-intensity-maps-for-switzerland/) (WSL, 2022–2027) | number and dates of mowing or grazing per year at 10 m, from Sentinel-2 and Landsat 8 series; [maps for 2018–2021](https://www.envidat.ch/dataset/grassland-use-intensity-maps-for-switzerland) (CC BY-SA) for permanent grassland, checked against 82 webcams | lawn against meadow is a difference in mowing, and mowing shows in a series of dates, not in one image. The product itself is too coarse for a garden |
| Vegetation height models of the forest inventory (WSL): [from laser data](https://www.envidat.ch/dataset/vegetation-height-model-lidar-nfi), [from stereo images](https://www.envidat.ch/dataset/vegetation-height-model-nfi) | height of vegetation above ground. From swissSURFACE3D: 0.5 m, leafless, everything but vegetation set to zero, a sixth of the country renewed each year (2025, CC BY 4.0). From swisstopo's stereo images: in leaf, buildings masked, 1 m by the data set's page and 0.5 m by a WSL project page (ODbL); also on map.geo.admin.ch | a ready height layer for hedges (the 1.5 m line) and woody areas, also in towns — in place of subtracting terrain from surface and masking buildings |
| [From post-war aerial photographs to a historical map](https://www.wsl.ch/en/news/from-post-war-aerial-photographs-to-a-historical-map/) (WSL, 2025) | habitats from the black-and-white images of 1946, eight test regions, the whole country planned | a model on aerial images without colour or near-infrared; fewer classes than the current map |
| [Arealstatistik with ADELE](https://dam-api.bfs.admin.ch/hub/api/dam/assets/36277900/master) (BFS, since 2022) | a deep-learning tool classifies part of the 4.1 million sample points, 100 m apart, of the land-use statistics; 46 categories of use and 27 of cover, recorded separately | points, not areas: nothing for a parcel, and PROJ-SOILS found the model tied to this survey. Use and cover as two separate answers is the idea to keep |
| [Green-roof potential in Bern](https://arxiv.org/abs/2607.22342) (preprint of one author, July 2026) | four roof classes (green, could be greened, solar panels, flat but unsuitable) from public data alone: SWISSIMAGE 10 cm RGB, swissSURFACE3D, swissTLM3D footprints; flat roofs by a mean slope under 6.5°; 9 814 buildings labelled by hand. Validation mIoU 0.78, yet 51 % of buildings right; near-infrared changed nothing | roofs from public data in the test's main city. The slope rule for flat against steep is usable as it is; green or not from RGB stays hard |

Also read and set aside:
[Sentinel-2 vegetation height models](https://www.wsl.ch/en/projects/sentinel-2-vegetation-height-models/)
(10 m, too coarse for a parcel), a [preprint](https://arxiv.org/abs/2611.08095) on tree
species shares of forests at 30 m, and WSL's research on
[urban green space](https://www.wsl.ch/de/landschaft/siedlung-und-raum/urbane-gruenraeume/)
(people and gardens; no mapping). The
[project list of WSL](https://www.wsl.ch/en/about-wsl/projects/) is filled in by a script
and was searched through wsl.ch and envidat.ch instead. No WSL project that maps gardens,
urban trees or maintenance from images turned up; the list has still not been read line by
line.

## Abroad

### Land cover from aerial images

| Work | What | Licence | For the test |
|---|---|---|---|
| [FLAIR-HUB](https://ignf.github.io/FLAIR/FLAIR-HUB/flairhub) (IGN, France; journal paper 2026) | training data: aerial images at 20 cm with heights and satellite series, 2 528 km² annotated by hand in 19 land-cover classes, 15 of them used; trained models, also for RGB alone. An [RGB model](https://huggingface.co/IGNF/FLAIR-HUB_LC-A_RGB_swinbase-upernet) reaches mIoU 64 %: building 84 %, impervious 75 %, deciduous 70 %, pervious 57 %, herbaceous vegetation 53 %, brushwood 31 % | data and models: Licence Ouverte 2.0 (Etalab); code: Apache 2.0 | the largest open training set near the test's resolution, and a second starting model beside that of PROJ-SOILS, which was trained on its first edition. One class for all herbaceous ground; shrubs are its weakest class |
| [CoSIA](https://www.data.gouv.fr/datasets/cosia) (IGN) | the national product of such a model: land cover of all France in 15 classes (Bâtiment, Zone imperméable, Zone perméable, Pelouse, Broussaille, Feuillu, Conifère and others), recomputed with each flight; published as predictions with a documented error per class | Licence Ouverte 2.0 | what «land cover by AI» delivers at national scale: one class «Pelouse» for all grass — the public «garden» again |

### Green-space taxonomies tied to a base map

| Standard | How it is built | For the test |
|---|---|---|
| [OS MasterMap Greenspace Layer](https://docs.os.uk/os-downloads/products/land-and-terrain-portfolio/os-mastermap-greenspace-layer) (Great Britain; to be withdrawn on 31 March 2027) | polygons taken unchanged from the topographic base map; each gets a *function* (18 values: Public Park or Garden, Institutional Grounds, Amenity – Residential or Business, Private Garden and others) and a *form* (6 values: Woodland, Open Semi-Natural, Manmade Surface, Multi Surface and others). The function comes from a separate list of sites laid over the polygons. Licensed; free for the public sector | two answers kept apart: what the site is for, and what covers the ground. «Institutional Grounds» (government buildings, military sites) is the federal portfolio's kind. No lawn, meadow or bed |
| [IMGeo 2.2](https://docs.geostandaarden.nl/imgeo/catalogus/imgeo/) on the base map BGT (Netherlands, 2020), with [IMBOR](https://www.crow.nl/imbor) | the mandatory base map has one class «groenvoorziening»; the optional extension IMGeo divides it into smaller areas: gras- en kruidachtigen, planten, struikrozen, heesters, bodembedekkers, bosplantsoen; trees and hedges are objects of their own. How often the grass is mown «valt buiten de scope» and belongs in the manager's system, for which IMBOR is the common vocabulary | the nearest model for the test's own chain: base-map class → kind of planting → care regime. The first two are topography, the third is the manager's record |
| [Objektartenkatalog Freianlagen](https://shop.fll.de/de/catalogsearch/result/?q=Objektartenkatalog) (OK FREI 2025, FLL, Germany) | object catalogue belonging to the FLL's recommendations for the management of open spaces; an Excel file sold by the FLL | not read |

### Hedges, trees and tools

| Work | What | Result or licence | For the test |
|---|---|---|---|
| [Hedgerow map of Bavaria](https://elib.dlr.de/212234/) (DLR, 2025) | all hedgerows from 20 cm orthophotos; labels from the field biotope mapping of five districts | precision 0.43, recall 0.53, F1 0.48; confused with riparian and urban vegetation | the test's own situation — an existing field inventory as labels — gives a mediocre hedge map from images alone |
| [Farmscapes](https://arxiv.org/abs/2506.13993) (England, 2025) | hedgerows, woodland and stone walls from 25 cm aerial images; 942 tiles annotated for the purpose | F1 0.72 for hedgerows, 0.96 for woodland | better with purpose-made labels; hedges stay far behind woodland |
| [DeepForest](https://github.com/weecology/DeepForest) | pretrained detector of tree crowns in airborne RGB images, as boxes | MIT | a second count of trees beside the public crowns, which match the surveyed trees only by half; no outlines |
| [Detectree2](https://github.com/PatBall1/detectree2) | crown outlines (Mask R-CNN), built for dense tropical forest; pretrained models | MIT | outlines of single crowns; untested on Swiss gardens |
| [segment-geospatial](https://github.com/opengeos/segment-geospatial) | Segment Anything, versions 1 to 3, on georeferenced images; prompts by point, box or text; results as vector files; QGIS plug-in | MIT; [SAM 3](https://github.com/facebookresearch/sam3) under Meta's own licence | for drawing draft outlines inside a known class, such as beds inside a garden; PROJ-ROOFTOPS found its outlines poor |
| [DINOv3](https://github.com/facebookresearch/dinov3) | general image backbone, also pretrained on satellite images | Meta's own licence | PROJ-VIT found no gain from pretraining on aerial data: no need for a special backbone |

### The question itself

A search for work that derives maintenance or care types of green space from cadastral
land cover and aerial images found none, neither a paper nor a product. What exists stops
one step short: land cover with one class for grass, trees, hedges, green roofs, the mowing
of farm grassland. The nearest thing is the city registers above; no use of them as
training data was found.

## What the test should take from this

In order of expected value. «Established» is what a source states or what was counted
here; the last column is judgement.

| # | Take | For | Established | Judgement and caveat |
|---|---|---|---|---|
| 1 | **Train and test on the registers of Zürich and Luzern.** A first step is done: a sample of their sites crossed with the habitat map shows that the frame holds and the shares learned in Bern do not ([DATA-SOURCES.md](DATA-SOURCES.md#city-registers-zürich-and-luzern)) | mix inside «garden», hedges, kinds of paving; more sites | the registers are open and hold 880 ha on 2 630 sites and 206 ha on 540 sites in the BBL's family of profiles (counted). More Standorte, not more ground, would sharpen stage 1 ([RESULTS.md](../RESULTS.md#limits-of-this-result)) | untested as image labels: no survey date, fit to the images unchecked. Parks, schools and cemeteries are not federal sites; Zürich's 10 ha at administrative buildings are the nearest kind. The lists differ and need the table of row 3 |
| 2 | **Start stage 2 from a published model:** that of PROJ-SOILS, adapted to SWISSIMAGE 10 cm, or IGN's RGB model; adapt it to the merged classes inside the public frame | mix inside «garden» | adapting with 9.6 km² of labels lifted PROJ-SOILS from 0.55 to 0.94; both models can be downloaded, IGN's under an open licence | both know one class for all green ground; that their features tell lawn, meadow, bed and hedge apart is a hope. IGN's weakest classes are the nearest ones: shrubs 31 %, herbaceous 53 %. No licence on the STDL weights; a 16 GB graphics card |
| 3 | **Keep two answers apart: what covers the ground, and whether and how it is looked after.** Estimate the first; take the second per parcel as an input. Write one mapping table: land cover and habitat map → merged class → BBL profile, with the Zürich and Luzern names beside it | scope, taxonomy | OS and the Arealstatistik record function or use apart from cover; OS takes the function from a list of sites, not from the image; IMGeo leaves the mowing regime to the manager's system. The Zürich catalogue defines the profiles and how neighbours differ | the effect of one scope statement per parcel is still unmeasured ([RESULTS.md](../RESULTS.md#what-follows)). The table is hand work and partly arbitrary (Wildhecke; Strauchbepflanzung against Gehölzrabatte) |
| 4 | **Hedges and woody areas from height, not colour:** the 0.5 m vegetation height raster inside the public garden; the 1.5 m rule for Formhecken | hedges | hedge maps from orthophotos alone reach F1 0.48 (Bavaria) and 0.72 (England); shrubs are the weakest class of FLAIR-HUB; the survey's 1.5 m line holds ([BBL-TARGET-TAXONOMY.md](../BBL-TARGET-TAXONOMY.md)) | 0.5 m is coarse for hedges with a median of 8 m²; leafless laser data see deciduous hedges thinly; renewed every six years |
| 5 | **Roofs by rule first:** building footprint, slope from the surface model for flat against steep, then green or not | roofs | 95 % of the surveyed roof area lies on a building of the land cover (RESULTS); a preprint filters flat roofs in Bern by slope on the public surface model; green roofs reached IoU 0.90 from RGB in PROJ-SOILS; their kinds needed near-infrared in PROJ-VEGROOFS | on images before 2026 roofs are displaced from their footprints; near-infrared is public only from the 2026 flights; whether a roof is recorded at all is scope again |
| 6 | **Lawn against meadow: test before promising.** On Zürich, whether one image separates Gebrauchsrasen, Blumenrasen and Blumenwiese at all; if not, try the two or three flights per site; if not, leave it to the surveyor | mix | WSL detects mowing from series of dates through the year; the Zürich register holds the three classes on 132, 20 and 219 ha | three flights are a short series, and the flight day is not published per tile. What the habitat map calls lawn is mostly Wiesen in the survey (RESULTS) |
| 7 | **Trees: look at the misses before choosing a method.** Splitting the public crowns and checking counts against a city cadastre, as first proposed here, are both set aside | trees | 45 % of the public crowns hold no surveyed tree, about half of the surveyed trees stand in no crown, and only 116 crowns hold two or more ([method review, finding 2](../reviews/2026-11-30-method-review.md#2-trees)). Of 685 surveyed trees in the city of Bern, 3 have a tree of the city's cadastre within 3 m ([DATA-SOURCES.md](DATA-SOURCES.md#tree-cadastres-of-the-towns)). Detection from laser data alone reached F1 57–64 % in Geneva | a detector on the image (DeepForest) is a candidate once the misses are understood; it returns boxes, not outlines |
| 8 | **Build the loop:** draft, correction by a surveyor, retraining; test by whole Standorte | all | one round of correction lifted an STDL detector from 0.78 to 0.85; test tiles beside training tiles overstate a model | — |

## Looked for, not found or not verified

- **swisstopo's own use of deep learning** for swissTLM3D or a land-cover product: no
  public page found; one research entry of 2019 on change detection
  ([ARAMIS](https://www.aramis.admin.ch/Texte/?ProjectID=46781)) without text.
- **The VSSG catalogue of 2012:** not found online; vssg.ch did not answer. That it is the
  catalogue the BBL standard means is an inference.
- **A green-space register of the city or canton of Bern:** none on opendata.swiss, where
  the city publishes its parks and its tree cadastre.
- **The contents of OK FREI and IMBOR, and GALK (Germany):** not read.
- **Canopy maps of cities** (Basel-Stadt lists «Baumkronenbedeckung», Aargau
  «Baumkronenvolumen ab 3 m»): seen in the catalogue only.
- **Other open training sets** (OpenEarthMap, ISPRS Potsdam): not examined.
- **The green-roof layers** PROJ-VEGROOFS delivered for the cantons of Zürich and Geneva:
  whether they are public was not checked.
- **The city registers:** survey dates and fit to the aerial images, see above.

## Sources

- [nateco AG, reference Bundesgärtnerei](https://www.nateco.ch/referenzen/bundesgartnerei-ausschreibungsunterlagen)
- Care profiles: [Mehr als Grün: Profilkatalog](https://doi.org/10.21256/zhaw-19488); ZHAW
  projects [Mehr als Grün](https://www.zhaw.ch/de/forschung/projekt/71007),
  [Pflegeprofile im Grünraum](https://www.zhaw.ch/de/forschung/projekt/72412),
  [Pflegeprofilkatalog Stadtgrün Winterthur](https://www.zhaw.ch/de/forschung/projekt/78727);
  [terms of use of opendata.swiss](https://opendata.swiss/de/terms-of-use)
- [Swiss Territorial Data Lab, technical documentation](https://tech.stdl.ch/) and
  [code](https://github.com/swiss-territorial-data-lab); swisstopo on the
  [STDL](https://www.swisstopo.admin.ch/en/stdl-en), on
  [soil and non-soil](https://www.swisstopo.admin.ch/en/segment-soil-and-non-soil) and on
  [vegetated rooftops](https://www.swisstopo.admin.ch/de/classify-dachbegruenungen)
- WSL: the pages linked in the table,
  [Switzerland in 3D](https://www.wsl.ch/en/landscape/landscape-development-and-monitoring/switzerland-in-3d/);
  EnviDat: [Habitat Map v1.2](https://www.envidat.ch/dataset/the-habitat-map-of-switzerland-v1_2-2025)
- BFS: [factsheet on the land-use statistics](https://dam-api.bfs.admin.ch/hub/api/dam/assets/36277900/master),
  [Arealstatistik der Schweiz, 2024](https://dam-api.bfs.admin.ch/hub/api/dam/assets/30245479/master)
- IGN: [FLAIR-HUB](https://ignf.github.io/FLAIR/FLAIR-HUB/flairhub),
  [paper](https://arxiv.org/abs/2506.07080),
  [data set card](https://huggingface.co/datasets/IGNF/FLAIR-HUB),
  [code](https://github.com/IGNF/FLAIR-HUB)
- Ordnance Survey, Greenspace Layer:
  [function and form](https://docs.os.uk/os-downloads/products/land-and-terrain-portfolio/os-mastermap-greenspace-layer/os-mastermap-greenspace-layer-overview/function-and-form),
  [function code list](https://docs.os.uk/os-downloads/products/land-and-terrain-portfolio/os-mastermap-greenspace-layer/os-mastermap-greenspace-layer-technical-specification/code-lists-and-enumerations/function),
  [data creation](https://docs.os.uk/os-downloads/products/land-and-terrain-portfolio/os-mastermap-greenspace-layer/os-mastermap-greenspace-layer-overview/data-creation)
- Geonovum, [IMGeo 2.2](https://docs.geostandaarden.nl/imgeo/catalogus/imgeo/); CROW,
  [IMBOR](https://www.crow.nl/imbor)
