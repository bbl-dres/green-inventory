"""The surveyed inventory of the main app (prototype-main/data), in LV95.

The files are WGS 84; the public layers come in LV95, so the survey is transformed
once here.  Used by train/calibrate.py, evaluate/compare_bases.py and evaluate/holdout.py.
"""

from __future__ import annotations

import json

import numpy as np
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform as shp_transform
from shapely.strtree import STRtree

from greeninv.core.config import DATA
from greeninv.core.table import CATEGORIES
from greeninv.data.geoadmin import repaired
from greeninv.data.layers import burn

_to_lv95 = Transformer.from_crs(4326, 2056, always_xy=True).transform


def _read(name: str):
    """A file of the data set, parsed."""
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def load_survey() -> dict:
    """The survey as
        polys       surveyed areas: geom, cat (a category), profile (its number in `profiles`), site, parcel
        profiles    the care profiles for areas, in the order of the categories: (name, category)
        points      every point element: x, y, tree (bool), count (pieces it stands for), site, parcel
        parcels     attributes of the parcels of the data set
        sites       attributes of the Standorte, by their id
        poly_index  spatial index over `polys`
    `site` is the id of the Standort an element belongs to, `parcel` the id of the parcel
    it lies on; either can be None.
    """
    profiles = {p['fid']: p for p in _read('care_profiles.json')}
    # The profiles for areas (code list idPPy), by category and then by their code: the columns of a profile table.
    for_areas = sorted(
        (p for p in profiles.values() if p['code_list'] == 'idPPy' and p['category'] in CATEGORIES),
        key=lambda p: (CATEGORIES.index(p['category']), p['code']),
    )
    number = {p['fid']: i for i, p in enumerate(for_areas)}
    catch_all = next(i for i, p in enumerate(for_areas) if p['label'] == 'Anderes')  # for a polygon without a profile
    polys = []
    for f in _read('maintenance_polygons.geojson')['features']:
        p = f['properties']
        g = repaired(shape(f['geometry']))
        if g.is_empty:
            continue
        cat = (profiles.get(p.get('care_profile_fid')) or {}).get('category')
        polys.append(
            {
                'geom': shp_transform(_to_lv95, g),
                'cat': cat if cat in CATEGORIES else 'Anderes',
                'profile': number.get(p.get('care_profile_fid'), catch_all),
                'site': p.get('site_fid'),
                'parcel': p.get('parcel_fid'),
            }
        )
    points = []
    for f in _read('maintenance_points.geojson')['features']:
        p = f['properties']
        prof = profiles.get(p.get('care_profile_fid'))
        # A tree by its profile; where the survey left the profile open, by its species.
        tree = (
            (prof.get('category') == 'Bäume')
            if prof
            else bool(p.get('species_text') or p.get('species_code') is not None)
        )
        x, y = _to_lv95(*f['geometry']['coordinates'][:2])
        n = p.get('count')
        points.append(
            {
                'x': x,
                'y': y,
                'tree': tree,
                'count': int(n) if isinstance(n, (int, float)) and n >= 1 else 1,
                'site': p.get('site_fid'),
                'parcel': p.get('parcel_fid'),
            }
        )
    return {
        'polys': polys,
        'points': points,
        'parcels': [f['properties'] for f in _read('land_parcels.geojson')['features']],
        'sites': {f['properties']['fid']: f['properties'] for f in _read('sites.geojson')['features']},
        'profiles': [(p['label'], p['category']) for p in for_areas],
        'poly_index': STRtree([q['geom'] for q in polys]),
    }


def surveyed_columns(survey: dict, parcel_geom, transform, grid_shape) -> np.ndarray:
    """The survey on the grid of a parcel (transform and shape as in layers.Grid): per
    cell the number of the column of table.COLUMNS the survey records there — 0 not in
    the inventory, otherwise 1 + the index of the category.  Where surveyed polygons
    overlap, the smaller one lies on top (a bed in a lawn)."""
    near = sorted((survey['polys'][i] for i in survey['poly_index'].query(parcel_geom)), key=lambda q: -q['geom'].area)
    return burn([(q['geom'], 1 + CATEGORIES.index(q['cat'])) for q in near], transform, grid_shape)


def surveyed_profiles(survey: dict, parcel_geom, transform, grid_shape) -> np.ndarray:
    """The same per care profile: 0 not in the inventory, otherwise 1 + the number of the
    profile in survey['profiles']."""
    near = sorted((survey['polys'][i] for i in survey['poly_index'].query(parcel_geom)), key=lambda q: -q['geom'].area)
    return burn([(q['geom'], 1 + q['profile']) for q in near], transform, grid_shape)
