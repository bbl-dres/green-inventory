"""Shared pieces of the test: paths, categories, the geo.admin.ch client, the public
layers of a parcel and the grid they are counted on.  See docs/PLAN.md.

All geometry is in LV95 (EPSG:2056); the federal API delivers it that way (sr=2056).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests
from pyproj import Transformer
from rasterio import features
from rasterio.transform import from_origin
from shapely.geometry import Polygon, box, shape
from shapely.ops import transform as shp_transform, unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[1]            # test-ml/
DATA = ROOT.parent / 'prototype-main' / 'data'        # the surveyed inventory
CACHE = ROOT / 'cache'                                # API answers (not in git)
MODEL = ROOT / 'model'
OUT = ROOT / 'out'                                    # results per EGRID

API = 'https://api3.geo.admin.ch/rest/services'
PARCEL_LAYER = 'ch.swisstopo-vd.stand-oerebkataster'
GROUND_LAYER = 'ch.bafu.lebensraumkarte-schweiz'            # habitat map, ground layer
WOODY_LAYER = 'ch.bafu.lebensraumkarte-schweiz_gehoelze'    # habitat map, trees and shrubs

CELL = 0.25      # m, edge of a grid cell
TILE = 120.0     # m, edge of an identify request
PAGE = 200       # features per identify page (the service's maximum)

# The inventory's categories (legend groups of the main app).  Index 0 of every
# table is "not in the inventory".
CATEGORIES = ['Rasen', 'Wiesen', 'Rabatten', 'Hecken', 'Gehölzflächen', 'Beläge',
              'Spezielle Bepflanzungsformen', 'Wasserflächen', 'Anderes']
NOT_RECORDED = 'nicht im Inventar'
COLUMNS = [NOT_RECORDED] + CATEGORIES

# Public classes: the ground layer's habitat types in eleven groups, crossed with
# what the tree and shrub layer has above them.
GROUND_GROUPS = ['building', 'green_roof', 'sealed', 'garden', 'lawn', 'grassland',
                 'cropland', 'forest', 'shrub_herb', 'water', 'other']
WOODY_STATES = ['open', 'shrub', 'tree']
PUBLIC_CLASSES = [f'{g}/{w}' for g in GROUND_GROUPS for w in WOODY_STATES]

EGRID_RE = re.compile(r'^CH\d{12}$')


def ground_group(typoch: str | None) -> str:
    """Group of a habitat type, from its TypoCH label ('8.2.3 Hackfruchtacker …, Garten')."""
    label = (typoch or '').strip()
    m = re.match(r'([\d.]+)', label)
    code = m.group(1).rstrip('.') if m else ''
    if code.startswith('9.2.2.1') or 'Gründach' in label:
        return 'green_roof'
    if code.startswith('9.2'):
        return 'building'
    if code.startswith('9'):
        return 'sealed'                      # 9.0 sealed without use, 9.3 traffic, 9.4 sports and parking
    if code.startswith('8.2.3'):
        return 'garden'                      # the official survey's «Gartenanlage»
    if code.startswith('4.0.0.0'):
        return 'lawn'                        # Rasen, dynamisch / mittel dynamisch / nicht dynamisch
    if code.startswith('4'):
        return 'grassland'
    if code.startswith('8'):
        return 'cropland'
    if code.startswith('6'):
        return 'forest'
    if code.startswith('5') or code.startswith('7'):
        return 'shrub_herb'
    if code.startswith('1'):
        return 'water'
    return 'other'


def woody_state(typoch: str | None) -> str:
    """'tree' for «6000 Einzelbaum», 'shrub' for «5.3 Gebüsche»."""
    label = (typoch or '').strip()
    return 'tree' if label.startswith('6') else 'shrub'


# ── geo.admin.ch client ─────────────────────────────────────────────────────
_session = requests.Session()


def _get(url: str, tries: int = 4) -> dict:
    """GET a JSON answer; answers are kept on disk, so a second run needs no network."""
    f = CACHE / 'api' / (hashlib.sha1(url.encode()).hexdigest() + '.json.gz')
    if f.exists():
        return json.loads(gzip.decompress(f.read_bytes()))
    why = ''
    for t in range(tries):
        try:
            r = _session.get(url, timeout=(10, 90))       # 10 s to connect, 90 s to answer
            if r.status_code == 200:
                data = r.json()
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(gzip.compress(json.dumps(data).encode()))
                return data
            why = f'HTTP {r.status_code}'
        except (requests.RequestException, ValueError) as e:
            why = type(e).__name__
        time.sleep(1.5 * (t + 1))
    raise RuntimeError(f'no answer ({why}) from {url[:160]} — is the network up?')


def polygonal(g):
    """The polygon parts of a geometry (make_valid and intersection may return a mix)."""
    if g.is_empty or g.geom_type in ('Polygon', 'MultiPolygon'):
        return g
    if g.geom_type == 'GeometryCollection':
        parts = [p for p in g.geoms if p.geom_type in ('Polygon', 'MultiPolygon')]
        return unary_union(parts) if parts else Polygon()
    return Polygon()


def repaired(g):
    """A valid polygon geometry, or an empty one where the outline cannot be repaired
    (some public polygons are self-intersecting in ways GEOS refuses)."""
    if g.is_valid:
        return g
    for fix in (make_valid, lambda x: x.buffer(0)):
        try:
            v = polygonal(fix(g))
            if not v.is_empty:
                return v
        except Exception:                      # GEOSException and its kin
            continue
    return Polygon()


def _valid(geojson_geom):
    return repaired(shape(geojson_geom))


def parcel_by_egrid(egrid: str) -> dict:
    """Outline and attributes of a parcel of the official survey."""
    if not EGRID_RE.match(egrid):
        raise ValueError(f'not an EGRID (CH + 12 digits): {egrid}')
    d = _get(f'{API}/api/MapServer/find?layer={PARCEL_LAYER}&searchText={egrid}&searchField=egris_egrid'
             '&returnGeometry=true&geometryFormat=geojson&sr=2056&contains=false')
    hits = [r for r in d.get('results') or [] if r.get('geometry')]
    if not hits:
        raise LookupError(f'no parcel with EGRID {egrid} in {PARCEL_LAYER}')
    a = hits[0].get('properties') or hits[0].get('attributes') or {}
    geom = polygonal(unary_union([_valid(r['geometry']) for r in hits]))
    return {'egrid': egrid, 'number': a.get('number'), 'municipality': a.get('gemeindename'),
            'canton': a.get('kanton'), 'bfs': a.get('bfs_nr'), 'area_m2': geom.area, 'geometry': geom}


def _tiles(geom):
    minx, miny, maxx, maxy = geom.bounds
    nx = max(1, math.ceil((maxx - minx) / TILE))
    ny = max(1, math.ceil((maxy - miny) / TILE))
    dx, dy = (maxx - minx) / nx, (maxy - miny) / ny
    for i in range(nx):
        for j in range(ny):
            t = (minx + i * dx, miny + j * dy, minx + (i + 1) * dx, miny + (j + 1) * dy)
            if box(*t).intersects(geom):
                yield t


def _identify_tile(layer: str, tile) -> list[dict]:
    env = ','.join(f'{v:.2f}' for v in tile)
    out, offset = [], 0
    while True:
        d = _get(f'{API}/all/MapServer/identify?geometry={env}&geometryType=esriGeometryEnvelope'
                 f'&layers=all:{layer}&sr=2056&tolerance=0&returnGeometry=true&geometryFormat=geojson'
                 f'&mapExtent={env}&imageDisplay=1000,1000,96&lang=de&limit={PAGE}&offset={offset}')
        page = d.get('results') or []
        out.extend(page)
        if len(page) < PAGE:
            return out
        offset += PAGE


def features_in_parcel(layer: str, parcel_geom) -> list[dict]:
    """Every feature of a layer that touches the parcel: its attributes, its full
    geometry and the part inside the parcel."""
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = list(pool.map(lambda t: _identify_tile(layer, t), list(_tiles(parcel_geom))))
    seen, out = set(), []
    for r in (r for page in pages for r in page):
        fid = r.get('featureId', r.get('id'))
        if fid in seen or not r.get('geometry'):
            continue
        seen.add(fid)
        full = _valid(r['geometry'])
        try:
            inside = polygonal(full.intersection(parcel_geom)) if full.intersects(parcel_geom) else Polygon()
        except Exception:
            continue
        if inside.is_empty or inside.area < 0.01:
            continue
        out.append({'id': fid, 'props': r.get('properties') or r.get('attributes') or {},
                    'full': full, 'inside': inside})
    return out


def public_layers(parcel_geom) -> tuple[list[dict], list[dict]]:
    return features_in_parcel(GROUND_LAYER, parcel_geom), features_in_parcel(WOODY_LAYER, parcel_geom)


def public_trees(woody: list[dict], parcel_geom) -> list[dict]:
    """Tree crowns of the public layer that stand on the parcel (crown centre inside)."""
    return [f for f in woody
            if woody_state(f['props'].get('typoch_de')) == 'tree' and parcel_geom.contains(f['full'].representative_point())]


# ── Grid ────────────────────────────────────────────────────────────────────
def grid_for(geom):
    minx, miny, maxx, maxy = geom.bounds
    w = max(1, math.ceil((maxx - minx) / CELL))
    h = max(1, math.ceil((maxy - miny) / CELL))
    return from_origin(minx, maxy, CELL, CELL), (h, w)


def burn(shapes, transform, hw) -> np.ndarray:
    """Rasterise (geometry, value) pairs; later pairs overwrite earlier ones."""
    shapes = [(g, int(v)) for g, v in shapes if g is not None and not g.is_empty]
    if not shapes:
        return np.zeros(hw, 'uint8')
    return features.rasterize(shapes, out_shape=hw, transform=transform, fill=0, dtype='uint8')


def public_class_grid(parcel_geom, ground, woody, with_woody: bool = True):
    """Grid of public class numbers (1 … len(PUBLIC_CLASSES); 0 outside the parcel)."""
    tr, hw = grid_for(parcel_geom)
    mask = burn([(parcel_geom, 1)], tr, hw).astype(bool)
    g = burn([(f['inside'], 1 + GROUND_GROUPS.index(ground_group(f['props'].get('typoch_de')))) for f in ground], tr, hw)
    g[g == 0] = 1 + GROUND_GROUPS.index('other')          # gaps of the ground layer
    w = np.zeros(hw, 'uint8')
    if with_woody:
        order = sorted(woody, key=lambda f: WOODY_STATES.index(woody_state(f['props'].get('typoch_de'))))
        w = burn([(f['inside'], WOODY_STATES.index(woody_state(f['props'].get('typoch_de')))) for f in order], tr, hw)
    cls = ((g.astype(int) - 1) * len(WOODY_STATES) + w + 1).astype('uint8')
    cls[~mask] = 0
    return cls, mask, tr, hw


def class_areas(cls: np.ndarray) -> np.ndarray:
    """m² per public class."""
    return np.bincount(cls.ravel(), minlength=len(PUBLIC_CLASSES) + 1)[1:] * CELL * CELL


# ── The surveyed inventory ──────────────────────────────────────────────────
_to_lv95 = Transformer.from_crs(4326, 2056, always_xy=True).transform
to_wgs84 = Transformer.from_crs(2056, 4326, always_xy=True).transform


def _read(name: str):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def load_survey() -> dict:
    """Surveyed polygons and trees in LV95, and the parcels of the data set."""
    profiles = {p['fid']: p for p in _read('care_profiles.json')}
    polys = []
    for f in _read('maintenance_polygons.geojson')['features']:
        p = f['properties']
        cat = (profiles.get(p.get('care_profile_fid')) or {}).get('category')
        g = repaired(shape(f['geometry']))
        if g.is_empty:
            continue
        g = shp_transform(_to_lv95, g)
        polys.append({'geom': g, 'cat': cat if cat in CATEGORIES else 'Anderes',
                      'site': p.get('site_fid'), 'parcel': p.get('parcel_fid')})
    trees = []
    for f in _read('maintenance_points.geojson')['features']:
        p = f['properties']
        prof = profiles.get(p.get('care_profile_fid'))
        is_tree = (prof.get('category') == 'Bäume') if prof else bool(p.get('species_text') or p.get('species_code') is not None)
        if is_tree:
            x, y = _to_lv95(*f['geometry']['coordinates'][:2])
            trees.append({'x': x, 'y': y, 'site': p.get('site_fid'), 'parcel': p.get('parcel_fid')})
    parcels = [f['properties'] | {'geometry_wgs84': f['geometry']} for f in _read('land_parcels.geojson')['features']]
    return {'polys': polys, 'trees': trees, 'parcels': parcels,
            'poly_index': STRtree([g['geom'] for g in polys])}


# ── Translation table ───────────────────────────────────────────────────────
def crosstab(cls: np.ndarray, sur: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """m² of every public class (rows) recorded as every column of COLUMNS."""
    nk = len(COLUMNS)
    flat = cls[mask].astype(np.int64) * nk + sur[mask]
    tab = np.bincount(flat, minlength=(len(PUBLIC_CLASSES) + 1) * nk).reshape(-1, nk)
    return tab[1:] * CELL * CELL


def collapse_woody(tab: np.ndarray) -> np.ndarray:
    """The same table without the tree and shrub layer: one row per ground group."""
    return tab.reshape(len(GROUND_GROUPS), len(WOODY_STATES), -1).sum(axis=1)


def shares_from(tab: np.ndarray, prior_m2: float = 500.0) -> np.ndarray:
    """Share of every column within every public class.  A class seen on little
    ground leans on its ground group, and the group on the whole — as if
    `prior_m2` of average ground had been added to it."""
    overall = tab.sum(axis=0) / max(tab.sum(), 1e-9)
    groups = collapse_woody(tab) if tab.shape[0] == len(PUBLIC_CLASSES) else tab
    group_shares = (groups + prior_m2 * overall) / (groups.sum(axis=1, keepdims=True) + prior_m2)
    if tab.shape[0] != len(PUBLIC_CLASSES):
        return group_shares
    parent = np.repeat(group_shares, len(WOODY_STATES), axis=0)
    return (tab + prior_m2 * parent) / (tab.sum(axis=1, keepdims=True) + prior_m2)
