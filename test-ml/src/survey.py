"""The surveyed inventory of the main app (prototype-main/data), in LV95.

The files are WGS 84; the public layers come in LV95, so the survey is transformed
once here.  Used by calibrate.py, compare_bases.py and holdout.py.
"""

from __future__ import annotations

import json

import numpy as np
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform as shp_transform
from shapely.strtree import STRtree

from config import DATA
from geoadmin import repaired
from layers import burn
from table import CATEGORIES

_to_lv95 = Transformer.from_crs(4326, 2056, always_xy=True).transform


def _read(name: str):
    """A file of the data set, parsed."""
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def load_survey() -> dict:
    """The survey as
        polys       surveyed areas: geom, cat (a category), site, parcel
        points      every point element: x, y, tree (bool), count (pieces it stands for), site, parcel
        parcels     attributes of the parcels of the data set
        sites       attributes of the Standorte, by their id
        poly_index  spatial index over `polys`
    `site` is the id of the Standort an element belongs to, `parcel` the id of the parcel
    it lies on; either can be None.
    """
    profiles = {p['fid']: p for p in _read('care_profiles.json')}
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
        'poly_index': STRtree([q['geom'] for q in polys]),
    }


def surveyed_columns(survey: dict, parcel_geom, transform, grid_shape) -> np.ndarray:
    """The survey on the grid of a parcel (transform and shape as in layers.Grid): per
    cell the number of the column of table.COLUMNS the survey records there — 0 not in
    the inventory, otherwise 1 + the index of the category.  Where surveyed polygons
    overlap, the smaller one lies on top (a bed in a lawn)."""
    near = sorted((survey['polys'][i] for i in survey['poly_index'].query(parcel_geom)), key=lambda q: -q['geom'].area)
    return burn([(q['geom'], 1 + CATEGORIES.index(q['cat'])) for q in near], transform, grid_shape)
