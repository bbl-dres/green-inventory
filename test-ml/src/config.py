"""Folders, addresses of the public services and the fixed sizes of the method: what a
run depends on, in one place; and how every script writes a file.  Standard library only.

Geometry in the code is LV95 (EPSG:2056): Swiss coordinates in metres, easting before
northing.  The survey files and draft.geojson are WGS 84 and are transformed where they
are read or written.
"""

import os
import sys
import threading
from pathlib import Path

# ── Folders ─────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[1]  # test-ml/
DATA = ROOT.parent / 'prototype-main' / 'data'  # the surveyed inventory (read only)
CACHE = ROOT / 'cache'  # answers of the public services (not in git)
MODEL = ROOT / 'model'  # the learned table and its evaluation
OUT = ROOT / 'out'  # results per EGRID

# ── Public services ─────────────────────────────────────────────────────────
API = 'https://api3.geo.admin.ch/rest/services'  # federal geodata API
PARCEL_LAYER = 'ch.swisstopo-vd.stand-oerebkataster'  # parcels of the official survey
GROUND_LAYER = 'ch.bafu.lebensraumkarte-schweiz'  # habitat map, ground layer
WOODY_LAYER = 'ch.bafu.lebensraumkarte-schweiz_gehoelze'  # habitat map, trees and shrubs
FARM_LAYER = 'ch.blw.landwirtschaftliche-nutzungsflaechen'  # ground a farm declares it works, per year
LAND_COVER_WFS = 'https://geodienste.ch/db/av_0/deu'  # official survey, the cantons' joint WFS
LAND_COVER_TYPE = 'ms:LCSF'  # its land-cover surfaces
IMAGE_WMS = 'https://wms.geo.admin.ch/'  # swisstopo's WMS
IMAGE_LAYER = 'ch.swisstopo.swissimage'  # current SWISSIMAGE mosaic
STAC = 'https://data.geo.admin.ch/api/stac/v1/collections'  # swisstopo's download catalogue

# ── The method ──────────────────────────────────────────────────────────────
CELL = 0.25  # m, edge of a grid cell
PRIOR_M2 = 500.0  # weight of the average in the shares of a class (table.shares_from)
MIN_COVERAGE = 0.5  # share of a parcel the ground layer must cover for an estimate
ANSWER_THRESHOLD = 0.25  # a kind of ground counts as maintained where the survey records this share of it
FARM_USE_WITHIN = 0.05  # the plan's rule: declared farm use replaces the farmland answer if it costs no more
# Ground a farm declares is left out of every estimate: 1.3 % of it is in the survey.  The rule of the plan
# also counted all other farmland as maintained; the hold-out showed that this does not hold on large
# parcels, so the rest of the farmland is asked like the other kinds (docs/RESULTS-2.md).
LEAVE_OUT_DECLARED_FARM_LAND = True
AGGLOMERATION = {'Bern', 'Köniz', 'Zollikofen', 'Ittigen', 'Kehrsatz'}  # municipalities reported as one region
PERIODS = [(2013, 2016), (2017, 2021), (2022, 2025)]  # years of survey reported together

# ── Requests ────────────────────────────────────────────────────────────────
MAX_EXTENT = 2500.0  # m, longest side of a parcel the tool accepts
# Edge of an identify request, m.  No square of 120 m ever held more than 83 of the 200 features a request
# may return, so squares four times as wide ask half as often; one that does come back full is split in four.
TILE = 480.0
PAGE = 200  # features per identify page (the service's maximum)
MAX_SPLITS = 8  # times a square that comes back full is split into four: down to 2 m, never reached
TRIES = 5  # requests before a service counts as failing
MAX_WAIT = 30.0  # s, longest wait between two tries
LAND_COVER_PAGE = 1000  # features per page of the land-cover WFS
MIN_PART_M2 = 0.01  # a smaller part of a feature on a parcel is a sliver of the clipping
MIN_GAP_M2 = 1.0  # uncovered parts of a parcel smaller than this are ignored
MAX_GAP_PARTS = 60  # uncovered parts of a parcel that are looked up, largest first


def save_bytes(path: Path, data: bytes) -> None:
    """Write a file whole or not at all: to a temporary name beside it, then renamed.
    An interrupted run leaves the old file or none, never half of one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f'{path.name}.{os.getpid()}.{threading.get_ident()}.tmp')
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)  # still there only where the writing failed


def save_text(path: Path, text: str) -> None:
    """The same for a generated text file: UTF-8, and the line ends as they are in
    `text` — bytes are written, so no machine turns LF into CR LF."""
    save_bytes(path, text.encode('utf-8'))


def utf8_output() -> None:
    """Print in UTF-8 whatever the console's code page: the output has m², ± and
    umlauts, which some code pages cannot encode."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
