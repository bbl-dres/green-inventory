"""Folders, addresses of the public services and the fixed sizes of the method: what a
run depends on, in one place.  Standard library only.

Geometry in the code is LV95 (EPSG:2056): Swiss coordinates in metres, easting before
northing.  The survey files and draft.geojson are WGS 84 and are transformed where they
are read or written.
"""
import sys
from pathlib import Path

# ── Folders ─────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[1]            # test-ml/
DATA = ROOT.parent / 'prototype-main' / 'data'        # the surveyed inventory (read only)
CACHE = ROOT / 'cache'                                # answers of the public services (not in git)
MODEL = ROOT / 'model'                                # the learned table and its evaluation
OUT = ROOT / 'out'                                    # results per EGRID

# ── Public services ─────────────────────────────────────────────────────────
API = 'https://api3.geo.admin.ch/rest/services'             # federal geodata API
PARCEL_LAYER = 'ch.swisstopo-vd.stand-oerebkataster'        # parcels of the official survey
GROUND_LAYER = 'ch.bafu.lebensraumkarte-schweiz'            # habitat map, ground layer
WOODY_LAYER = 'ch.bafu.lebensraumkarte-schweiz_gehoelze'    # habitat map, trees and shrubs
FARM_LAYER = 'ch.blw.landwirtschaftliche-nutzungsflaechen'  # ground a farm declares it works, per year
LAND_COVER_WFS = 'https://geodienste.ch/db/av_0/deu'        # official survey, the cantons' joint WFS
LAND_COVER_TYPE = 'ms:LCSF'                                 # its land-cover surfaces
IMAGE_WMS = 'https://wms.geo.admin.ch/'                     # swisstopo's WMS
IMAGE_LAYER = 'ch.swisstopo.swissimage'                     # current SWISSIMAGE mosaic

# ── The method ──────────────────────────────────────────────────────────────
CELL = 0.25                # m, edge of a grid cell
PRIOR_M2 = 500.0           # weight of the average in the shares of a class (table.shares_from)
MIN_COVERAGE = 0.5         # share of a parcel the ground layer must cover for an estimate
ANSWER_THRESHOLD = 0.25    # a kind of ground counts as maintained where the survey records this share of it
FARM_USE_WITHIN = 0.05     # the plan's rule: declared farm use replaces the farmland answer if it costs no more
# Ground a farm declares is left out of every estimate: 1.3 % of it is in the survey.  The rule of the plan
# also counted all other farmland as maintained; the hold-out showed that this does not hold on large
# parcels, so the rest of the farmland is asked like the other kinds (docs/RESULTS-2.md).
LEAVE_OUT_DECLARED_FARM_LAND = True
AGGLOMERATION = {'Bern', 'Köniz', 'Zollikofen', 'Ittigen', 'Kehrsatz'}    # municipalities reported as one region
PERIODS = [(2013, 2016), (2017, 2021), (2022, 2025)]                       # years of survey reported together

# ── Requests ────────────────────────────────────────────────────────────────
MAX_EXTENT = 2500.0        # m, longest side of a parcel the tool accepts
TILE = 120.0               # m, edge of an identify request
PAGE = 200                 # features per identify page (the service's maximum)
MAX_PAGES = 50             # per tile; far above anything a 120 m tile returns
LAND_COVER_PAGE = 1000     # features per page of the land-cover WFS
MIN_PART_M2 = 0.01         # a smaller part of a feature on a parcel is a sliver of the clipping
MIN_GAP_M2 = 1.0           # uncovered parts of a parcel smaller than this are ignored
MAX_GAP_PARTS = 60         # uncovered parts of a parcel that are looked up, largest first


def utf8_output() -> None:
    """Print in UTF-8 whatever the console's code page: the output has m², ± and
    umlauts, which some code pages cannot encode."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
