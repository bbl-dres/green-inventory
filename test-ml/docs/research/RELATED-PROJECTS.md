# Related projects

Earlier work that bears on the test: the survey behind the inventory, the projects of the
Swiss Territorial Data Lab (STDL), work at WSL, and the French reference data set for
aerial land cover. State of 30 November 2026. Companion to [FINDINGS.md](FINDINGS.md).

**How this was read.** Project pages were fetched and read automatically. Several STDL
pages are long, and their second halves came through an automatic summary instead of the
page text; figures marked *as reported* are of that kind, and a few pages contradict
themselves between abstract and tables. Check a figure at its source before quoting it
further.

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

## Swiss Territorial Data Lab

[tech.stdl.ch](https://tech.stdl.ch/) lists 23 projects and two tools. The table holds the
ones that concern the test. The others (manholes in street-view images, sinkholes,
quarries from satellites, historical cadastral plans, building ages, land-register
differences) do not; four were not read (PROJ-DQRY, PROJ-TPNL, PROJ-TGLN, PROJ-QALIDAR).

| Project | Task | Images | Method | Result | For the test |
|---|---|---|---|---|---|
| [PROJ-SOILS](https://tech.stdl.ch/PROJ-SOILS/) (2024) | soil against non-soil, through 12 to 17 land classes | SWISSIMAGE RS 10 cm; the model uses RGB only | segmentation model trained on the French FLAIR-1 data (HEIG-VD), adapted with about 9.6 km² of ground truth from canton Fribourg, later more and Vaud | 0.96–0.98 (Matthews correlation) in the canton trained on, 0.77–0.78 in the other, *as reported* | the closest precedent |
| [PROJ-VEGROOFS](https://tech.stdl.ch/PROJ-VEGROOFS/) (2025) | green roofs, six kinds | SWISSIMAGE RS, RGB and near-infrared, vegetation index, canopy heights | own network; 3 784 labelled roofs in Zürich and Geneva | recall from 0.50 (intensive) to 0.91 (bare) | built on near-infrared; not usable as it is |
| [PROJ-VIT](https://tech.stdl.ch/PROJ-VIT/) (2025) | a general model pretrained on unlabelled Swiss aerial data | SWISSIMAGE RS with near-infrared and heights (five layers) | self-supervised pretraining, then the PROJ-SOILS task | mean IoU 77.4 with five layers against 76.9 for the earlier three-band model; pretraining on aerial instead of everyday images: 60.5 against 60.5 (three bands) | extra layers and special pretraining gained little |
| [PROJ-ROADSURF](https://tech.stdl.ch/PROJ-ROADSURF/) (2023) | natural or artificial road surface | SWISSIMAGE RS 2018 | object detector on swissTLM3D labels | F1 0.80 (natural roads 0.62); lower in a new region | the same question as the kinds of Beläge: gravel looks like asphalt |
| [PROJ-ROOFTOPS](https://tech.stdl.ch/PROJ-ROOFTOPS/) (2024) | free and occupied roof surface | Geneva true orthophotos 6.8 cm, laser scanning | Segment Anything, not adapted; rules on the laser data | F1 0.75 (image), 0.78 (laser) | a general outlining model works unadapted but is sensitive to shadows |
| [PROJ-TGPOOL](https://tech.stdl.ch/PROJ-TGPOOL/) (2021), PROJ-GEPOOL | swimming pools | SWISSIMAGE 10 cm RGB, the public mosaic | detector trained in Geneva and Neuchâtel, applied in Thurgau | F1 83 % on its test data; 75 % of Thurgau's registered pools found | the public mosaic carries across cantons for a distinct object |
| [PROJ-DQRY-TM](https://tech.stdl.ch/PROJ-DQRY-TM/) (2024) | extraction sites, 1999–2021 | SWISSIMAGE of all years, RGB at 1.6 m | object detector, 266 labels | F1 0.82; images with another colour stretch failed | colour differences between flights matter |
| [PROJ-SDA](https://tech.stdl.ch/PROJ-SDA/) (2024) | traces of human activity on farmland | SWISSIMAGE of all years, RGB at 1.6 m | object detector, 449 labels | F1 about 0.4–0.5, *as reported* | the authors call their ground truth too small |
| [PROJ-TREEDET](https://tech.stdl.ch/PROJ-TREEDET/) (2022) | urban trees | dense laser scanning, no images | rule-based tools | F1 57–64 %, between 36 % and 90 % by district | trees from laser data are uneven in dense planting |
| [PROJ-HETRES](https://tech.stdl.ch/PROJ-HETRES/) (2023) | health of beech trees | 3 cm orthophoto with near-infrared, laser scanning | random forest on 226 trees | overall 0.76–0.84 | depends on near-infrared |
| [PROJ-LANDSTATS](https://tech.stdl.ch/PROJ-LANDSTATS/) (2023) | change of land use for the land-use statistics | survey tables, no images | several classifiers | — | not transferable |
| [TASK-IDET](https://tech.stdl.ch/TASK-IDET/) | tool: object detector | any georeferenced image service | tiles, Detectron2, predictions as vector polygons | — | a ready pipeline, open code |

**What follows for the test.**

1. **RGB is enough to begin with.** Where near-infrared was compared, it added little: in
   PROJ-SOILS near-infrared and a height model gave no significant gain; in PROJ-ROADSURF
   the bands with near-infrared «gave very similar results and an equal F1 score»; in
   PROJ-VEGROOFS the classical classifiers lost «only 1% of decrease in recall and 3% in
   F1-score» without it. These comparisons were made on SWISSIMAGE RS reduced to its
   colour bands. Whether the public mosaic, with its JPEG compression and colour
   balancing, behaves the same is not established — though PROJ-TGPOOL and PROJ-DQRY-TM
   worked on the public images directly.
2. **Start from a trained model.** PROJ-SOILS adapted a model trained on the French
   FLAIR-1 data; PROJ-TGPOOL one trained on everyday photographs.
3. **Expect a drop away from home.** A model trained in one canton lost about a fifth of
   its score in the other; the authors point to seasons and territory. With 64 of 72
   Standorte in Bern, the test has the same weakness.
4. **Too little ground truth is the usual limit** — PROJ-SDA says so of 449 labels,
   PROJ-HETRES of 226 trees.
5. **A person checks the result.** PROJ-ROOFTOPS, PROJ-SDA and PROJ-DQRY-TM all state that
   detections need review.
6. **Weights.** STDL received the weights of the FLAIR-trained model from HEIG-VD; no
   public download is named. Code is on
   [GitHub](https://github.com/swiss-territorial-data-lab) (PROJ-SOILS under MIT).

## WSL

| Project | What | For the test |
|---|---|---|
| [Development of the Habitat Map of Switzerland](https://www.wsl.ch/en/projects/development-of-the-habitat-map-of-switzerland/) (2019–2021) | method for mapping the habitat types from 1 m aerial images, 3D data from the same images, satellite time series and distribution models | the public layer examined in [DATA-SOURCES.md](DATA-SOURCES.md) |
| [The Habitat Map of Switzerland: continual improvement](https://www.wsl.ch/en/projects/habitat-map-switzerland/) (2022–2025) | improvements, «primarily … urban areas, agriculture (especially cropland), and shrublands and hedgerows»; led to version 1.2 with the separate tree and shrub layer | towns are the declared weak point; a later version may divide them further — none is announced |
| [From post-war aerial photographs to a historical map](https://www.wsl.ch/en/news/from-post-war-aerial-photographs-to-a-historical-map/) (2025) | habitats from the black-and-white images of 1946, eight test regions, the whole country planned | a model on aerial images without colour or near-infrared; fewer classes than the current map |
| [Switzerland in 3D](https://www.wsl.ch/en/landscape/landscape-development-and-monitoring/switzerland-in-3d/) | surface model from swisstopo's stereo images; vegetation height on map.geo.admin.ch | a second source of heights, also in towns |
| [Sentinel-2 vegetation height models](https://www.wsl.ch/en/projects/sentinel-2-vegetation-height-models/) (2021–2025) | yearly vegetation height at 10 m from satellite images | too coarse for a parcel |
| [Tree species composition of Switzerland](https://arxiv.org/abs/2611.08095) (preprint, November 2026) | shares of ten tree species at 30 m from 0.1 m aerial RGB, laser scanning and satellite data | forest stands, not single trees on a property |

The [project list of WSL](https://www.wsl.ch/en/about-wsl/projects/) is filled in by a
script and could not be read automatically; the projects above were found by search. The
list is therefore not complete, and a look through it by hand is still due — for work on
green space, trees and gardens in settlements in particular.

## IGN FLAIR (France)

[FLAIR-HUB](https://ignf.github.io/FLAIR/FLAIR-HUB/flairhub) is the land-cover data set of
the French mapping agency: aerial images at 20 cm with up to 19 classes, annotated over
2 528 km², with trained models published alongside. It is the nearest thing to a ready
model for aerial land cover in a neighbouring country, and the model behind PROJ-SOILS was
trained on its first edition. Which of its classes map to the inventory's categories, and
under which licence the trained models may be used, was not checked.

## Sources

- [nateco AG, reference Bundesgärtnerei](https://www.nateco.ch/referenzen/bundesgartnerei-ausschreibungsunterlagen)
- [Swiss Territorial Data Lab, technical documentation](https://tech.stdl.ch/); swisstopo's
  pages on [soil and non-soil](https://www.swisstopo.admin.ch/en/segment-soil-and-non-soil)
  and [vegetated rooftops](https://www.swisstopo.admin.ch/de/classify-dachbegruenungen)
- [WSL projects](https://www.wsl.ch/en/about-wsl/projects/) and the pages linked in the table
- [FLAIR-HUB](https://ignf.github.io/FLAIR/FLAIR-HUB/flairhub), [paper](https://arxiv.org/abs/2506.07080)
