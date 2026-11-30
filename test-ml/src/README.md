# The code

One package, `greeninv`, in six folders, and its tests. What the experiment is and what
came of it: [the README one level up](../README.md). The words used here — parcel,
Standort, public class, kind of ground — are explained [there](../README.md#terms).

```
src/
├── greeninv/
│   ├── core/        the vocabulary and the arithmetic — no network, no files
│   │   ├── config.py     folders, addresses of the services, every size of the method; how a file is written
│   │   ├── table.py      categories, public classes, kinds of ground; the translation table as arithmetic
│   │   └── model.py      the learned table as a whole; which parcels are left out together; the limits
│   ├── data/        everything that fetches or reads
│   │   ├── geoadmin.py   federal API: a parcel by EGRID or address, the features of a layer on it; the cache
│   │   ├── layers.py     the public layers of a parcel on the grid: habitat map, farm land, building rights
│   │   ├── landcover.py  the official survey's land cover (WFS)
│   │   ├── imagery.py    aerial image and height above ground for a rectangle
│   │   └── survey.py     the surveyed inventory, in Swiss coordinates and on the grid
│   ├── train/
│   │   └── calibrate.py  1. learns the table on the surveyed parcels      → model/crosstabs.json, translation.json
│   ├── evaluate/
│   │   ├── leave_out.py       2. hypothesis 1: each Standort left out in turn   → model/evaluation.json
│   │   ├── responsibility.py  2. hypothesis 2: told what is maintained          → model/evaluation_responsibility.json
│   │   ├── compare_bases.py   side analysis: other public classes as the base   → model/base_comparison.json
│   │   └── holdout.py         side analysis: Standorte never seen               → model/holdout.json
│   ├── use/         3. the tool
│   │   ├── estimate.py   EGRID → the figures of estimate.json
│   │   ├── draft.py      → draft.geojson
│   │   ├── preview.py    → preview.jpg; the legend, also used by the pictures
│   │   ├── cli.py        the command line, one or many EGRIDs; writes the three files
│   │   └── examples.py   the eleven examples in out/
│   └── profiles/    hypothesis 3, an experiment beside the tool
│       ├── features.py      image, height and public layers per cell of surveyed ground   → cache/
│       ├── evaluate.py      the care profile from them                                    → model/evaluation_profiles.json
│       ├── evaluate_jev.py  the same areas asked of a vision-language model (needs a key) → model/evaluation_profiles_jev.json
│       └── figures.py       the survey as benchmark beside every method                   → docs/images/
└── tests/           offline, one file per module; test_docs.py checks every link of the documents
```

**Which way the imports go:** `core` knows nothing of the others; `data` uses `core`;
`train`, `evaluate` and `use` use both; `profiles` uses all of them and nothing uses
`profiles`. A function two of the upper folders need belongs in `core/model.py`.

## Set up and run

From `test-ml/`, once:

```bash
pip install -e ".[dev]"     # the libraries, and this package by reference: edits take effect at once
```

Then, in this order — each step reads what the one before wrote:

```bash
python -m greeninv.train.calibrate          # surveyed parcels × public layers   (a minute, kept answers)
python -m greeninv.evaluate.leave_out       # hypothesis 1
python -m greeninv.evaluate.responsibility  # hypothesis 2
python -m greeninv.evaluate.compare_bases   # side analysis
python -m greeninv.evaluate.holdout         # side analysis
python -m greeninv CH838380456807           # the tool: any EGRID, or several
python -m greeninv.use.examples             # the examples in out/

python -m greeninv.profiles.features        # hypothesis 3: fetch and compute (long at first, then kept)
python -m greeninv.profiles.evaluate        # 25 minutes, 7 GB
python -m greeninv.profiles.evaluate_jev    # needs TYPESAFE_API_KEY unless every answer is kept
python -m greeninv.profiles.figures

python -m pytest                            # 149 tests, seven seconds, no network
```

Without the install, `PYTHONPATH=src` in front of a command does the same.

## Where to change what

| To change | Edit |
|---|---|
| a size of the method (grid cell, weight of the average), a limit of the requests (square, tries, longest wait), a service or layer | `core/config.py` |
| how the habitat types are grouped | `ground_group` in `core/table.py`, and the list of labels in `tests/test_table.py`; then run `train.calibrate` and both evaluations again. A stored table whose classes differ from the code is refused |
| which ground group is which kind of ground; from what share recorded a kind counts as maintained | `KIND_OF_GROUP` in `core/table.py`; `ANSWER_THRESHOLD` in `core/config.py`; then learn and evaluate again |
| the limits of hypotheses 1 and 2 | `LIMIT_SUM`, `LIMIT_TYPICAL` in `core/model.py`; they are set in [PLAN.md](../docs/PLAN.md#hypothesis) |
| what `estimate.json` holds; the warnings | `use/estimate.py` |
| what `draft.geojson` or the preview hold | `use/draft.py`, `use/preview.py` |
| the example sites, the text of `out/README.md` | `SITES`, `INTRO` in `use/examples.py` |
| the features of hypothesis 3 | `FEATURES` and `cell_features` in `profiles/features.py` — and raise `VERSION` there, so that what is kept is computed again |
| the model, the seeds, the folds of hypothesis 3 | `classifier`, `SEEDS`, `units_of` in `profiles/evaluate.py` |

## Rules of the house

- **A generated file is never edited.** `model/`, `out/` and `docs/images/` are written by
  scripts: change the script and run it again.
- **A change that is not meant to alter the method** leaves `python -m pytest` green and
  `git diff model out` empty after the scripts above.
- **A hypothesis is written into [PLAN.md](../docs/PLAN.md) and committed before its
  run**, with its limits; what was committed is not reworded afterwards.
- **Before a commit:** `python -m ruff format src` and `python -m ruff check src`. The
  second must find nothing — it has found tests that never ran.
- **Every file is written through `config.save_text` or `save_bytes`**: whole or not at
  all. What is kept by the number of a surveyed area carries the stamp of the survey it
  was made for (`profiles/features.py`).
- **Nothing internal in this repository:** the survey in `prototype-main/data` is public;
  the portfolio list is not and stays outside. A key lives in the environment only.
