"""Estimate what a field survey would record on a parcel, from public layers alone.
See docs/PLAN.md.

    python src/estimate.py CH838380456807                             # green ground only
    python src/estimate.py CH838380456807 --maintained paved roofs    # and what else is maintained
    python src/estimate.py CH838380456807 --no-preview
    python src/estimate.py CH838380456807 CH385599917023 --out /tmp/run1   # several parcels, into another folder

A survey records the ground someone is responsible for maintaining.  Green ground —
garden, lawn — almost always is.  For paved ground, roofs and forest the tool has to be
told (--maintained); untold, it leaves them out of the total and states what each would
add.  Ground a farm declares it works is left out by itself; farmland nobody declares
is asked like the rest.

Reads the table and its evaluations from model/ (written by calibrate.py, evaluate.py
and evaluate_responsibility.py).  Needs the network for a parcel it has not seen
before, and for the preview.  Writes to out/<EGRID>/:
    estimate.json   m² per inventory category and number of trees, each with the error
                    measured on the surveyed Standorte; the same per kind of ground
    draft.geojson   the parcel, its public polygons, shrubs and trees (WGS 84)
    preview.jpg     the same over the aerial image, with a legend
"""

from __future__ import annotations

import argparse
import functools
import io
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import requests
import shapely
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
from rasterio import features as rio_features
from rasterio.transform import from_origin
from shapely.errors import GEOSException
from shapely.geometry import MultiPolygon, mapping
from shapely.geometry.polygon import orient
from shapely.ops import transform as shp_transform
from shapely.ops import unary_union

from calibrate import build_model
from config import (
    ANSWER_THRESHOLD,
    CACHE,
    CELL,
    IMAGE_LAYER,
    IMAGE_WMS,
    LEAVE_OUT_DECLARED_FARM_LAND,
    MIN_COVERAGE,
    MODEL,
    OUT,
    save_bytes,
    save_text,
    utf8_output,
)
from evaluate import LIMIT_SUM, LIMIT_TYPICAL, leave_out_units
from geoadmin import ParcelError, ServiceError, parcel_by_egrid, parts_of, polygonal, repaired
from layers import building_rights, declared_farm_land, on_grid, public_class_grid, public_layers, public_trees
from table import (
    ASKED,
    CATEGORIES,
    COLUMNS,
    GROUND_GROUPS,
    KIND_OF_GROUP,
    KINDS,
    WOODY_STATES,
    VocabularyError,
    answers_from,
    check_vocabulary,
    class_areas,
    kind_rows,
    maintained,
    profile_table,
    public_class,
    sum_tables,
)

# The ground groups of table.py as they are named in the output, and drawn in the preview (RGB).
GROUP_LABEL = {
    'building': 'Gebäude',
    'green_roof': 'Gründach',
    'sealed': 'Versiegelt / Verkehr',
    'garden': 'Garten',
    'lawn': 'Rasen',
    'grassland': 'Grünland',
    'cropland': 'Acker / Kulturen',
    'forest': 'Wald',
    'shrub_herb': 'Gebüsch / Krautsaum',
    'water': 'Stehendes Gewässer',
    'river': 'Fliessgewässer',
    'other': 'Übriges',
}
GROUP_COLOUR = {
    'building': (150, 150, 150),
    'green_roof': (255, 80, 80),
    'sealed': (255, 255, 255),
    'garden': (255, 235, 0),
    'lawn': (120, 255, 0),
    'grassland': (190, 255, 120),
    'cropland': (240, 200, 120),
    'forest': (0, 150, 60),
    'shrub_herb': (170, 110, 60),
    'water': (0, 140, 255),
    'river': (0, 70, 200),
    'other': (200, 200, 255),
}
# The kinds of ground (table.KINDS) the tool has to be told about, and their names in the output.
TOOL_ASKS = ASKED
KIND_LABEL = {
    'green': 'green ground',
    'paved': 'paved ground',
    'roofs': 'roofs',
    'forest': 'forest',
    'farmland': 'farmland no farm declares' if LEAVE_OUT_DECLARED_FARM_LAND else 'farmland',
}
SHRUB_COLOUR = (255, 140, 0)  # shrubs of the tree and shrub layer
TREE_COLOUR = (0, 255, 220)
PARCEL_COLOUR = (255, 0, 160)
RIGHT_COLOUR = (255, 40, 40)  # outline of ground under a building right
FARM_COLOUR = (150, 90, 20)  # outline of ground a farm declares
FILL_OPACITY = 0.4  # of the polygon fills in the preview
PREVIEW = 'preview.jpg'
PREVIEW_SIDE = 1400  # pixels, longest side of the map in the preview …
IMAGE_RESOLUTION = 0.1  # … but no finer than the aerial image: m per pixel
# A parcel with buildings, this much grassland no farm declares and hardly any garden or lawn: the habitat
# map has treated it as open land, and what is garden there is under «farmland» (the warning below).
NO_GARDEN_SHARE = 0.05  # garden and lawn, of the ground without buildings
NO_GARDEN_GRASSLAND_M2 = 500.0
DECLARED_SHARE = 0.5  # a ground polygon a farm declares at least this share of is not counted in the draft
SOURCES = [
    'Parcel and building rights: Amtliche Vermessung (api3.geo.admin.ch, ch.swisstopo-vd.stand-oerebkataster)',
    'Habitats, trees and shrubs: Habitat Map of Switzerland v1.2, WSL / BAFU',
    'Declared farm use: cantons / BLW (ch.blw.landwirtschaftliche-nutzungsflaechen)',
    'Aerial image: © swisstopo',
]
# Written into every estimate.json: how to read the keys of a figure.
READING = (
    'typical_error: sum of the absolute errors over the surveyed sum when every surveyed parcel is estimated '
    'with a table that has not seen it — an area-weighted mean, not a bound. range: for half of those parcels the surveyed value '
    'lay in this range around such an estimate; range_80: in four fifths of them. '
    'reliable: passed the limits of docs/PLAN.md, and the parcel holds no more of the ground counted than the '
    'table has seen (see warnings). The total and the categories carry these only where it '
    'is known which kinds of ground are maintained; the test took that from the survey, so they are a best '
    'case. if_maintained: per kind of ground, what a survey records on it where someone maintains it.'
)

_to_wgs84 = Transformer.from_crs(2056, 4326, always_xy=True).transform
_session = requests.Session()  # one connection for the previews of a run


class MissingModel(RuntimeError):
    """The learned table is not there."""


@dataclass
class Estimate:
    """The estimate of one parcel and what it was made from: all that the three files
    of out/<EGRID>/ are written from."""

    summary: dict  # what is written to estimate.json
    parcel: dict  # as from geoadmin.parcel_by_egrid
    ground: list  # features of the ground layer on the parcel (layers.public_layers)
    woody: list  # features of the tree and shrub layer on the parcel
    shares: np.ndarray  # the table where ground is maintained: share of every column (10) per public class (36)
    in_scope: np.ndarray  # per public class (36), whether it counts as maintained in this estimate
    farm: list  # the parts of the parcel a farm declares (geometries)
    rights: list  # the parts of the parcel under a building right (geometries)
    profiles: list = field(default_factory=list)  # the care profiles for areas: (name, category)
    within: np.ndarray | None = None  # per public class (36) and profile: its share within its category


def thousands(v: float) -> str:
    """A whole number with a space between the thousands: 24517.2 → '24 517'."""
    return f'{v:,.0f}'.replace(',', ' ')


@functools.lru_cache(maxsize=1)
def load_model() -> tuple[dict, dict, dict, dict]:
    """The translation table (model/translation.json), the scores of the tree estimate
    (evaluation.json), the scores of the estimate by kind of ground
    (evaluation_responsibility.json) and the records of the parcels the table was
    learned on, by EGRID (crosstabs.json).  Read once per run: nothing changes them."""
    f = MODEL / 'translation.json'
    if not f.exists():
        raise MissingModel('model/translation.json is missing: run  python src/calibrate.py  first')
    model = json.loads(f.read_text(encoding='utf-8'))
    check_vocabulary(model, 'model/translation.json')
    ev = MODEL / 'evaluation.json'
    trees = json.loads(ev.read_text(encoding='utf-8'))['trees'] if ev.exists() else {}
    er = MODEL / 'evaluation_responsibility.json'
    # the scores per parcel: the tool estimates parcels
    measured = json.loads(er.read_text(encoding='utf-8'))['by_parcel'] if er.exists() else {'targets': {}, 'kinds': {}}
    learned = {}
    ct = MODEL / 'crosstabs.json'
    if ct.exists():  # a surveyed parcel is estimated with a table built from these counts: the same check
        stored = json.loads(ct.read_text(encoding='utf-8'))
        check_vocabulary(stored, 'model/crosstabs.json')
        learned = {r['egrid']: r for r in stored['parcels']}
    return model, trees, measured, learned


def _figure(value: float, scores: dict | None = None, digits: int = 1, seen: bool = True) -> dict:
    """An estimated figure with what an evaluation measured for it.  `scores` holds
    typical_error, sum_error and range (percentiles of surveyed / estimated) and may say
    `passes`; without it the figure carries no error.  `seen` is False where the figure
    counts more ground than the table was learned on: the measured scores then say
    nothing about it, and it is not reliable.  READING explains the keys."""
    scores = scores or {}
    rng, typical, total = scores.get('range'), scores.get('typical_error'), scores.get('sum_error')
    within = typical is not None and typical < LIMIT_TYPICAL and abs(total or 0) <= LIMIT_SUM
    return {
        'value': round(float(value), digits),
        'typical_error': typical,
        # where the surveyed value lay around such an estimate: middle half, and four fifths
        'range': [round(float(value) * rng['p25'], digits), round(float(value) * rng['p75'], digits)] if rng else None,
        'range_80': [round(float(value) * rng['p10'], digits), round(float(value) * rng['p90'], digits)]
        if rng
        else None,
        'reliable': bool(scores.get('passes', within)) and seen,
    }


def without_its_standort(egrid: str, learned: dict, profiles: list | None = None) -> dict:
    """The table as it would be had the Standort of this surveyed parcel not been
    surveyed: learned without its parcels, and without those of every Standort that
    shares a parcel with it — the same rule as in evaluate.py."""
    unit = next(u for u in leave_out_units(list(learned.values())) if any(r['egrid'] == egrid for r in u))
    left_out = {r['egrid'] for r in unit}
    return build_model([r for r in learned.values() if r['egrid'] not in left_out], profiles)


def estimate(egrid: str, stated: list[str] | None = None) -> Estimate:
    """Estimate one parcel.  `stated` lists the kinds of ground of TOOL_ASKS that are
    maintained there; None means nobody said.  Then only what is always maintained goes
    into the total — or, for a surveyed parcel, the answers are read from its survey.
    Raises ParcelError (no such EGRID, too large, no public data), ServiceError (no usable
    answer), MissingModel or VocabularyError."""
    model, tree_scores, measured, learned = load_model()
    answers, source = None, 'not stated'
    if egrid in learned:  # a surveyed parcel is estimated as if nobody had surveyed it
        model = without_its_standort(egrid, learned, model.get('profiles'))
        own = sum_tables([learned[egrid]])  # what its own survey says, as a person would
        answers = answers_from(own - sum_tables([learned[egrid]], 'farmed') if LEAVE_OUT_DECLARED_FARM_LAND else own)
        source = f'read from the survey of this parcel (yes from {100 * ANSWER_THRESHOLD:.0f} % recorded)'
    if stated is not None:
        answers, source = {k: k in stated for k in TOOL_ASKS}, 'stated'
    known = answers is not None
    answers = {k: bool((answers or {}).get(k)) for k in TOOL_ASKS}
    in_scope = maintained(answers)
    shares = np.array(model['shares_where_maintained'])

    parcel = parcel_by_egrid(egrid)
    geom = parcel['geometry']
    ground, woody = public_layers(geom)
    grid = public_class_grid(geom, ground, woody)
    if not grid.mask.any():
        raise ParcelError(f'parcel {egrid} is too small or too narrow for the grid of {CELL} m: no estimate')
    if grid.covered < MIN_COVERAGE:
        raise ParcelError(f'the habitat map covers only {100 * grid.covered:.0f} % of parcel {egrid}: no estimate')
    farm = declared_farm_land(geom) if LEAVE_OUT_DECLARED_FARM_LAND else []  # left out of the estimate below
    rights = building_rights(geom, egrid)
    farmed, under_right = on_grid(farm, grid), on_grid(rights, grid)

    areas = class_areas(grid.cls)  # m² per public class, all ground
    # the same without what a farm declares
    workable = class_areas(np.where(farmed, 0, grid.cls)) if farmed.any() else areas
    est = (workable * in_scope) @ shares  # m² per column of COLUMNS
    # Per care profile: every category estimated on a public class, divided there into its profiles.
    profiles = model.get('profiles') or []
    category_of = [CATEGORIES.index(c) for _, c in profiles]
    counted = (workable * in_scope)[:, None] * shares[:, 1:]  # classes × categories, m²
    by_profile = (counted[:, category_of] * np.array(model['profile_shares'])).sum(axis=0) if profiles else []
    by_group = areas.reshape(len(GROUND_GROUPS), len(WOODY_STATES))  # ground group × (open, shrub, tree)
    trees = public_trees(woody, geom)
    targets = measured['targets']

    def scored_profile(name: str) -> dict | None:
        """The same for a care profile."""
        row = measured.get('profiles', {}).get(name)
        return row if known and row else None

    def scored(name: str) -> dict | None:
        """The scores measured for a target — which hold only where the answers are known."""
        row = targets.get(name)
        return {**row['answers'], 'range': row['range'], 'passes': row['passes']} if known and row else None

    # Where the estimate leaves what the table was learned on, it says so.
    warnings = []
    if workable.sum() > model['largest_parcel_m2']:
        warnings.append(
            f'The parcel holds {thousands(workable.sum())} m² of ground no farm declares, more than any parcel the '
            f'table was learned on ({thousands(model["largest_parcel_m2"])} m²).'
        )
    if parcel.get('type') and parcel['type'] != 'Liegenschaft':
        warnings.append(
            f'{egrid} is not a piece of ground but a right registered on one ({parcel["type"]}). The estimate is '
            'for the ground the right lies on.'
        )
    per_group = workable.reshape(len(GROUND_GROUPS), len(WOODY_STATES)).sum(axis=1)
    of_group = lambda *names: float(sum(per_group[GROUND_GROUPS.index(n)] for n in names))
    unbuilt = float(per_group.sum()) - of_group('building', 'green_roof')
    if (
        of_group('building', 'green_roof') > 0
        and of_group('grassland') >= NO_GARDEN_GRASSLAND_M2
        and of_group('garden', 'lawn') < NO_GARDEN_SHARE * unbuilt
    ):
        warnings.append(
            f'The habitat map has hardly any garden or lawn on this parcel ({thousands(of_group("garden", "lawn"))} m²) '
            f'but {thousands(of_group("grassland"))} m² of grassland no farm declares: it has treated the site as open '
            'land. Lawns and meadows around the buildings are then under «farmland no farm declares» and are counted '
            'only where farmland is stated as maintained.'
        )
    if_maintained = {}  # per kind of ground on the parcel: what a survey records there where it is maintained
    for kind in KINDS[:-1]:
        rows = kind_rows(kind)
        if workable[rows].sum() < 0.5:
            continue
        cols = workable[rows] @ shares[rows]
        seen = model['largest_maintained_m2'][kind]  # the most of this kind any learned parcel has maintained
        if workable[rows].sum() > seen:
            warnings.append(
                f'{KIND_LABEL[kind]}: {thousands(workable[rows].sum())} m², more than on any surveyed parcel where it is '
                f'maintained ({thousands(seen)} m²). Where there is this much of it, often only a part is maintained; '
                'the figure counts all of it.'
            )
        beyond = bool(workable[rows].sum() > seen)
        if_maintained[kind] = {
            'public_m2': round(float(workable[rows].sum()), 1),
            'counted_as_maintained': bool(in_scope[rows].all()),
            'beyond_what_the_table_has_seen': beyond,
            'inventory_m2': _figure(cols[1:].sum(), measured['kinds'].get(kind), seen=not beyond),
            'measured_on_parcels': (measured['kinds'].get(kind) or {}).get('parcels_maintained'),
            'categories_m2': {c: round(float(cols[1 + i]), 1) for i, c in enumerate(CATEGORIES) if cols[1 + i] >= 0.5},
        }

    # The total and its parts are within what the table has seen only if the parcel is, and every kind counted.
    seen = workable.sum() <= model['largest_parcel_m2'] and not any(
        v['beyond_what_the_table_has_seen'] and v['counted_as_maintained'] for v in if_maintained.values()
    )
    tree_figure = _figure(
        len(trees) * (model['trees']['ratio'] or 0.0),
        {
            **tree_scores.get('public', {}),
            'range': tree_scores.get('range'),
            'passes': tree_scores.get('passes', False),
        },
    )
    # Not the ground counted as maintained: the ratio was learned on whole parcels, and a crown is not asked about.
    tree_figure['scope'] = 'every public tree crown on the parcel, whatever ground is counted as maintained'

    m2 = lambda cells: round(float(cells.sum()) * CELL * CELL, 1)
    summary = {
        'egrid': egrid,
        'parcel': {
            'number': parcel['number'],
            'municipality': parcel['municipality'],
            'canton': parcel['canton'],
            'area_m2': m2(grid.mask),
        },
        'public_layers': {  # what the public layers say about the parcel
            'vocabulary': 'The input of the estimate, in the words of the Habitat Map of Switzerland: «Garten», '
            '«Versiegelt / Verkehr» … are groups of its habitat types, not classes of the BBL standard. The BBL '
            'classes are under estimate.',
            'ground_m2': {
                GROUP_LABEL[g]: round(float(by_group[i].sum()), 1)
                for i, g in enumerate(GROUND_GROUPS)
                if by_group[i].sum() > 0
            },
            'under_shrubs_m2': round(float(by_group[:, WOODY_STATES.index('shrub')].sum()), 1),
            'under_tree_crowns_m2': round(float(by_group[:, WOODY_STATES.index('tree')].sum()), 1),
            'trees': len(trees),
            'ground_layer_coverage': round(grid.covered, 4),
            'without_outline_m2': round(sum(f['inside'].area for f in ground if not f['outline']), 1),
            'declared_by_a_farm_m2': m2(farmed),  # left out of the estimate
            'under_a_building_right_m2': m2(under_right),  # stated only: the estimate does not leave it out
        },
        'responsibility': {  # which kinds of ground count as maintained, and who says so
            'source': source,
            'maintained': {k: answers[k] for k in TOOL_ASKS},
            'always': ['green'],
        },
        'estimate': {  # what a survey would record: the areas on the ground counted as maintained, the trees of the parcel
            'inventory_total_m2': _figure(est[1:].sum(), scored('Inventar gesamt'), seen=seen),
            'not_recorded_m2': round(float(est[0]), 1),
            'categories_m2': {c: _figure(est[1 + i], scored(c), seen=seen) for i, c in enumerate(CATEGORIES)},
            # the same one level down: the care profiles of the BBL standard, by category
            'profiles_m2': {
                c: {
                    name: _figure(v, scored_profile(name), seen=seen)
                    for (name, cat), v in zip(profiles, by_profile)
                    if cat == c and v >= 0.5
                }
                for c in CATEGORIES
            },
            'trees': tree_figure,
            'if_maintained': if_maintained,
        },
        'warnings': warnings,  # where the estimate goes beyond what the table has seen
        'reading': READING,
        'model': {'learned_on': model['learned_on']},
        'sources': SOURCES,
    }
    if egrid in learned:  # the survey itself is the better answer
        tab = np.array(learned[egrid]['crosstab']).sum(axis=0)
        summary['surveyed'] = {
            'note': 'This parcel is surveyed. The estimate was made with a table learned without its Standort, '
            'so the two can be compared.',
            'inventory_total_m2': round(float(tab[1:].sum()), 1),
            'categories_m2': {c: round(float(tab[1 + i]), 1) for i, c in enumerate(CATEGORIES)},
            'profiles_m2': {
                name: round(float(v), 1)
                for (name, _), v in zip(profiles, profile_table([learned[egrid]], len(profiles)).sum(axis=0))
                if v >= 0.05
            },
            'trees': learned[egrid]['surveyed_trees'],
        }
    within = np.array(model['profile_shares']) if profiles else None
    return Estimate(summary, parcel, ground, woody, shares, in_scope, farm, rights, profiles, within)


# ── draft.geojson ───────────────────────────────────────────────────────────
def _geojson_geometry(geom) -> dict | None:
    """LV95 geometry as GeoJSON in WGS 84 (RFC 7946: outer rings counter-clockwise,
    seven decimals — about a centimetre).  A polygon is brought to that precision as a
    shape, not corner by corner: rounding each corner on its own makes thin parts cross
    themselves.  None where nothing is left of a sliver."""
    g = shp_transform(_to_wgs84, geom)
    if geom.geom_type in ('Polygon', 'MultiPolygon'):
        g = polygonal(shapely.set_precision(repaired(g), 1e-7))
        polys = [orient(p, 1.0) for p in parts_of(g) if not p.is_empty]
        if not polys:
            return None
        g = polys[0] if len(polys) == 1 else MultiPolygon(polys)

    def rounded(c):  # the numbers lie on the grid already: this only trims how they are written
        return [round(v, 7) for v in c] if isinstance(c[0], (int, float)) else [rounded(x) for x in c]

    m = mapping(g)
    return {'type': m['type'], 'coordinates': rounded(m['coordinates'])}


def _declared_share(inside, declared) -> float:
    """The share of a polygon that lies on ground a farm declares (`declared`: one geometry, or None)."""
    if declared is None or inside.area <= 0:
        return 0.0
    try:
        return float(inside.intersection(declared).area / inside.area)
    except GEOSException:
        return 0.0


def _profile_shares_of(e: Estimate, c: int) -> dict:
    """For public class number `c`: the share of its area a survey records as each care
    profile, where the ground is maintained — the profiles of at least 5 %."""
    if e.within is None:
        return {}
    shares = {name: e.shares[c, 1 + CATEGORIES.index(cat)] * e.within[c, p] for p, (name, cat) in enumerate(e.profiles)}
    return {name: round(float(v), 2) for name, v in sorted(shares.items(), key=lambda kv: -kv[1]) if v >= 0.05}


def draft_geojson(e: Estimate) -> dict:
    """The parcel and its public features.  These are the outlines of the public layers
    with the shares the survey records on such ground where it is maintained — not
    surveyed polygons."""
    parcel, summary = e.parcel, e.summary
    feats = [
        {
            'type': 'Feature',
            'geometry': _geojson_geometry(parcel['geometry']),
            'properties': {
                'kind': 'parcel',
                'egrid': parcel['egrid'],
                'number': parcel['number'],
                'municipality': parcel['municipality'],
                'area_m2': summary['parcel']['area_m2'],
            },
        }
    ]
    for kind, geoms in (('declared_farm_land', e.farm), ('building_right', e.rights)):
        for g in geoms:
            feats.append(
                {
                    'type': 'Feature',
                    'geometry': _geojson_geometry(g),
                    'properties': {'kind': kind, 'egrid': parcel['egrid'], 'area_m2': round(g.area, 1)},
                }
            )
    declared = unary_union(e.farm) if e.farm else None  # left out of the estimate, so not counted here either
    for f in e.ground:
        c = public_class(f['group']) - 1
        row = e.shares[c]
        top = int(row.argmax())
        on_farm = _declared_share(f['inside'], declared)
        feats.append(
            {
                'type': 'Feature',
                'geometry': _geojson_geometry(f['inside']),
                'properties': {
                    'kind': 'ground',
                    'egrid': parcel['egrid'],
                    'source_id': f['id'],
                    # In the words of the habitat map — the input, not classes of the BBL standard:
                    'habitat_type': f['props'].get('typoch_de'),
                    'habitat_map_group': GROUP_LABEL[f['group']],
                    'area_m2': round(f['inside'].area, 1),
                    # False: the service delivered this feature without geometry; the shape is
                    # the part of the parcel no other polygon covers.
                    'outline_from_service': f['outline'],
                    # Who is responsible: the kind of ground, and whether this estimate counts it as maintained.
                    # Ground a farm declares is never counted: a polygon mostly on such ground says so.
                    'responsibility': KIND_OF_GROUP[f['group']],
                    'declared_by_a_farm_share': round(on_farm, 2),
                    'counted_as_maintained': bool(e.in_scope[c]) and on_farm < DECLARED_SHARE,
                    # In the classes of the BBL standard: what the survey records on such ground
                    # where it is maintained.  One category only where that is at least half of it;
                    # `bbl_categories` and `bbl_profiles` give the shares of its area.
                    'likely': COLUMNS[top] if row[top] >= 0.5 else 'gemischt',
                    'likely_share': round(float(row[top]), 2),
                    'bbl_categories': {COLUMNS[i]: round(float(v), 2) for i, v in enumerate(row) if v >= 0.05},
                    'bbl_profiles': _profile_shares_of(e, c),
                },
            }
        )
    for f in e.woody:
        if f['state'] == 'shrub':
            feats.append(
                {
                    'type': 'Feature',
                    'geometry': _geojson_geometry(f['inside']),
                    'properties': {
                        'kind': 'shrub',
                        'egrid': parcel['egrid'],
                        'source_id': f['id'],
                        'area_m2': round(f['inside'].area, 1),
                        'max_height_m': _rounded(f['props'].get('max_hght')),
                    },
                }
            )
    for f in public_trees(e.woody, parcel['geometry']):
        feats.append(
            {
                'type': 'Feature',
                'geometry': _geojson_geometry(f['full'].representative_point()),
                'properties': {
                    'kind': 'tree',
                    'egrid': parcel['egrid'],
                    'source_id': f['id'],
                    'crown_area_m2': _rounded(f['props'].get('crown_area')),
                    'max_height_m': _rounded(f['props'].get('max_hght')),
                },
            }
        )
    feats = [f for f in feats if f['geometry'] is not None]  # a sliver below a centimetre has no shape in WGS 84
    return {
        'type': 'FeatureCollection',
        'metadata': {
            'status': 'draft from public layers, not surveyed',
            'vocabulary': 'Each ground polygon is an outline of the Habitat Map of Switzerland. habitat_type and '
            'habitat_map_group name it in the words of that map (the input). bbl_categories and bbl_profiles say '
            'which classes of the BBL standard a survey records on such ground, as shares of its area.',
            'sources': SOURCES,
        },
        'features': feats,
    }


def _rounded(v, digits: int = 1):
    """A number rounded; anything else (a missing attribute) as it is."""
    return round(float(v), digits) if isinstance(v, (int, float)) else v


# ── preview.jpg ─────────────────────────────────────────────────────────────
def _font(size: int = 13):
    """A font with umlauts where the system has one; otherwise the built-in font and
    labels written without them."""
    for name in ('segoeui.ttf', 'arial.ttf', 'DejaVuSans.ttf', 'LiberationSans-Regular.ttf'):
        try:
            return ImageFont.truetype(name, size), (lambda s: s)
        except OSError:
            continue
    table = str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue', '©': '(c)'})
    return ImageFont.load_default(), (lambda s: s.translate(table))


def aerial_image(bounds, width: int, height: int) -> Image.Image:
    """The current SWISSIMAGE mosaic for a rectangle in LV95 (minx, miny, maxx, maxy),
    from swisstopo's WMS; width and height in pixels.  Kept under cache/preview: a second
    run of the same parcel draws its preview without the network."""
    f = CACHE / 'preview' / ('_'.join(f'{v:.1f}' for v in bounds) + f'_{width}x{height}.jpg')
    data = f.read_bytes() if f.exists() else None
    if data is None:
        r = _session.get(
            IMAGE_WMS,
            timeout=(10, 120),
            params={
                'SERVICE': 'WMS',
                'VERSION': '1.1.1',
                'REQUEST': 'GetMap',
                'LAYERS': IMAGE_LAYER,
                'STYLES': '',
                'SRS': 'EPSG:2056',
                'BBOX': ','.join(f'{v}' for v in bounds),
                'WIDTH': width,
                'HEIGHT': height,
                'FORMAT': 'image/jpeg',
            },
        )
        r.raise_for_status()
        data = r.content
    try:
        img = Image.open(io.BytesIO(data)).convert('RGBA')  # reads all of it: a cut-off file fails here
    except (OSError, ValueError):
        f.unlink(missing_ok=True)
        raise
    if not f.exists():
        save_bytes(f, data)
    return img if img.size == (width, height) else img.resize((width, height))


def preview(e: Estimate) -> Image.Image:
    """The public polygons of the parcel, filled, over the aerial image, with a legend."""
    geom, ground = e.parcel['geometry'], e.ground
    shrubs = [f for f in e.woody if f['state'] == 'shrub']
    trees = public_trees(e.woody, geom)
    minx, miny, maxx, maxy = geom.bounds
    pad = max(8.0, 0.06 * max(maxx - minx, maxy - miny))  # m, margin around the parcel
    minx, miny, maxx, maxy = minx - pad, miny - pad, maxx + pad, maxy + pad
    res = max(IMAGE_RESOLUTION, max(maxx - minx, maxy - miny) / PREVIEW_SIDE)  # m per pixel
    w, h = round((maxx - minx) / res), round((maxy - miny) / res)
    photo = aerial_image((minx, miny, maxx, maxy), w, h)

    # The overlay is drawn at twice the size and scaled down, for smooth edges.
    S = 2
    alpha = round(255 * FILL_OPACITY)
    # Fills: rasterised, so that holes stay holes.  Shrubs lie over the ground.
    # Cell values: 0 nothing, 1 … 12 the ground groups, 13 a shrub; the palette gives each its RGBA.
    SHRUB = len(GROUND_GROUPS) + 1
    palette = np.zeros((SHRUB + 1, 4), 'uint8')
    for i, g in enumerate(GROUND_GROUPS):
        palette[1 + i] = (*GROUP_COLOUR[g], alpha)
    palette[SHRUB] = (*SHRUB_COLOUR, alpha)
    shapes = [(f['inside'], 1 + GROUND_GROUPS.index(f['group'])) for f in ground] + [
        (f['inside'], SHRUB) for f in shrubs
    ]
    cells = (
        rio_features.rasterize(
            shapes, out_shape=(h * S, w * S), transform=from_origin(minx, maxy, res / S, res / S), fill=0, dtype='uint8'
        )
        if shapes
        else np.zeros((h * S, w * S), 'uint8')
    )
    over = Image.fromarray(palette[cells])
    d = ImageDraw.Draw(over)
    px = lambda c: ((c[0] - minx) / res * S, (maxy - c[1]) / res * S)  # LV95 → pixel of the overlay

    def outline(g, colour, width):
        for poly in parts_of(g):
            for ring in [poly.exterior, *poly.interiors]:
                d.line([px(c) for c in ring.coords], fill=(*colour, 255), width=width, joint='curve')

    for f in ground:
        outline(f['inside'], GROUP_COLOUR[f['group']], 3)
    for f in shrubs:
        outline(f['inside'], SHRUB_COLOUR, 2)
    for f in trees:  # a circle of the crown's area
        x, y = px(f['full'].representative_point().coords[0])
        rad = max(3.0, math.sqrt(float(f['props'].get('crown_area') or 12) / math.pi) / res) * S
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(*TREE_COLOUR, alpha), outline=(0, 60, 50, 255), width=5)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=(*TREE_COLOUR, 255), width=3)
    for g in e.farm:
        outline(g, FARM_COLOUR, 5)
    for g in e.rights:
        outline(g, RIGHT_COLOUR, 5)
    outline(geom, (0, 0, 0), 10)
    outline(geom, PARCEL_COLOUR, 6)

    img = Image.alpha_composite(photo, over.resize((w, h), Image.LANCZOS)).convert('RGB')
    present = {f['group'] for f in ground}
    items = [('fill', GROUP_COLOUR[g], GROUP_LABEL[g]) for g in GROUND_GROUPS if g in present]
    items += [('fill', SHRUB_COLOUR, 'Gebüsch')] if shrubs else []
    items += [('tree', TREE_COLOUR, 'Baum')] if trees else []
    items += [('line', FARM_COLOUR, 'von Betrieb deklariert')] if e.farm else []
    items += [('line', RIGHT_COLOUR, 'Baurecht')] if e.rights else []
    items += [('line', PARCEL_COLOUR, 'Grundstück')]
    caption = (
        f'{e.parcel["egrid"]} · {e.parcel["municipality"]} {e.parcel["number"]} · {thousands(geom.area)} m² · '
        'Luftbild © swisstopo · Lebensraumkarte WSL / BAFU'
    )
    # The colours show the input, in the words of the habitat map: say so above them.
    title = 'Eingangsdaten: Klassen der Lebensraumkarte · keine Klassen des BBL-Standards'
    return _with_legend(img, items, caption, title)


def _wrapped(text: str, font, width: float, measure) -> list[str]:
    """`text` in lines no wider than `width` pixels, broken at its « · » separators."""
    lines, line = [], ''
    for part in text.split(' · '):
        longer = f'{line} · {part}' if line else part
        if line and measure.textlength(longer, font=font) > width:
            lines.append(line)
            line = part
        else:
            line = longer
    return lines + [line]


def _with_legend(img: Image.Image, items: list, caption: str, title: str = '', zoom: float = 1.0) -> Image.Image:
    """The image with a strip below it: a title, the swatches (wrapping where the image
    is narrow) and a caption (wrapping too).  Below the map, so it never hides the
    parcel.  `items` are (kind, colour, label) with kind 'fill', 'tree' or 'line'.
    `zoom` enlarges the writing and the swatches, for an image drawn larger."""
    font, plain = _font(round(13 * zoom))
    small, _ = _font(round(11 * zoom))
    pad, row, sw, gap, small_row = (round(v * zoom) for v in (10, 20, 14, 16, 14))
    measure = ImageDraw.Draw(img)
    titles = _wrapped(plain(title), small, img.width - 2 * pad, measure) if title else []
    top = 6 + small_row * len(titles)
    pos, x, y = [], pad, top + 3
    for _, _, label in items:
        width = sw + 6 + measure.textlength(plain(label), font=font) + gap
        if x + width > img.width - pad and x > pad:
            x, y = pad, y + row
        pos.append((x, y))
        x += width
    captions = _wrapped(plain(caption), small, img.width - 2 * pad, measure)
    below = y + row + 2  # where the caption starts
    strip = below + small_row * len(captions) + 5
    out = Image.new('RGB', (img.width, img.height + strip), (255, 255, 255))
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    for n, line in enumerate(titles):
        d.text((pad, img.height + 5 + small_row * n), line, font=small, fill=(40, 40, 40))
    for (kind, colour, label), (x, y) in zip(items, pos):
        y += img.height
        if kind == 'fill':
            d.rectangle([x, y, x + sw, y + sw], fill=colour, outline=(110, 110, 110))
        elif kind == 'tree':
            d.ellipse([x, y, x + sw, y + sw], fill=colour, outline=(0, 60, 50))
        else:
            d.line([x, y + sw // 2, x + sw, y + sw // 2], fill=colour, width=3)
        d.text((x + sw + 6, y - 3), plain(label), font=font, fill=(40, 40, 40))
    for n, line in enumerate(captions):
        d.text((pad, img.height + below + small_row * n), line, font=small, fill=(110, 110, 110))
    return out


# ── Files and command line ──────────────────────────────────────────────────
def write(e: Estimate, with_preview: bool = True, folder: Path | None = None) -> Path:
    """The three files of an estimate in <folder>/<EGRID>/ (out/ unless another is
    named); returns the folder of the parcel.  Each file is written whole or not at
    all.  A preview of an earlier run does not stay beside a new estimate: where none
    can be drawn, there is none."""
    out = (folder or OUT) / e.summary['egrid']
    save_text(out / 'estimate.json', json.dumps(e.summary, ensure_ascii=False, indent=1))
    save_text(out / 'draft.geojson', json.dumps(draft_geojson(e), ensure_ascii=False))
    (out / PREVIEW).unlink(missing_ok=True)
    if with_preview:
        try:  # JPEG: a tenth of the size of a PNG of an aerial image
            buffer = io.BytesIO()
            preview(e).save(buffer, 'JPEG', quality=88, subsampling=0, optimize=True)
            save_bytes(out / PREVIEW, buffer.getvalue())
        except (requests.RequestException, OSError, ValueError) as err:
            print(f'(no preview: {type(err).__name__})')
    return out


def report(summary: dict) -> None:
    """Print an estimate: the public layers of the parcel, what each kind of ground would
    add if it is maintained, then the figures with their typical error and range and —
    for a surveyed parcel — what the survey recorded."""
    p, pl, est, resp = summary['parcel'], summary['public_layers'], summary['estimate'], summary['responsibility']
    surveyed = summary.get('surveyed')
    m2 = thousands  # a short name: it formats every figure below

    def line(label, fig, unit, was=None):
        """One figure (a dict as from _figure); `was` is the surveyed value, if any."""
        s = f'  {label:30s}{m2(fig["value"]):>9s} {unit:2s}'
        if fig['typical_error'] is not None:
            s += f'  typical error {100 * fig["typical_error"]:3.0f} %'
        if fig['range']:
            s += f'  middle half {m2(fig["range"][0])}–{m2(fig["range"][1])}'
        if was is not None:
            s += f'  | surveyed {m2(was)}'
        print(s)

    print(f'\n{summary["egrid"]}  ·  {p["municipality"]} {p["number"]}  ·  {m2(p["area_m2"])} m²')
    print('\nPublic layers — the input, in the words of the habitat map (not classes of the BBL standard)')
    for k, v in sorted(pl['ground_m2'].items(), key=lambda kv: -kv[1]):
        if v >= 0.5:
            print(f'  {k:24s}{m2(v):>10s} m²')
    print(
        f'  {"unter Gebüsch":24s}{m2(pl["under_shrubs_m2"]):>10s} m²\n  {"unter Baumkronen":24s}{m2(pl["under_tree_crowns_m2"]):>10s} m²'
        f'\n  {"Bäume":24s}{pl["trees"]:>10d}'
    )
    if pl['ground_layer_coverage'] < 0.98:
        print(
            f'  (the habitat map covers {100 * pl["ground_layer_coverage"]:.0f} % of the parcel; the rest counts as «Übriges»)'
        )
    if pl['declared_by_a_farm_m2'] >= 0.5:
        print(f'  {m2(pl["declared_by_a_farm_m2"])} m² are declared by a farm: left out, a farmer works them')
    if pl['under_a_building_right_m2'] >= 0.5:
        print(
            f'  {m2(pl["under_a_building_right_m2"])} m² lie under a building right: on surveyed parcels such ground is hardly ever '
            'in the survey. Not left out here.'
        )

    print('\nWhat a survey records on each kind of ground, where someone maintains it')
    for kind, k in est['if_maintained'].items():
        state = 'counted' if k['counted_as_maintained'] else 'NOT counted'
        line(f'{KIND_LABEL[kind]} ({m2(k["public_m2"])} m²)', k['inventory_m2'], 'm²')
        print(
            f'      {state}; error measured on {k["measured_on_parcels"]} parcels: '
            + ', '.join(f'{c} {m2(v)}' for c, v in sorted(k['categories_m2'].items(), key=lambda cv: -cv[1]))
        )

    asked = ', '.join(KIND_LABEL[k] for k, yes in resp['maintained'].items() if yes) or 'none of them'
    print(f'\nEstimate.  Maintained beside the green ground — {resp["source"]}: {asked}')
    for c, fig in est['categories_m2'].items():
        line(c, fig, 'm²', surveyed and surveyed['categories_m2'][c])
        for name, pfig in sorted(est['profiles_m2'].get(c, {}).items(), key=lambda kv: -kv[1]['value']):
            err = '' if pfig['typical_error'] is None else f'  typical error {100 * pfig["typical_error"]:3.0f} %'
            was = f'  | surveyed {m2(surveyed["profiles_m2"].get(name, 0.0))}' if surveyed else ''
            print(f'      {name[:46]:46s}{m2(pfig["value"]):>9s} m²{err}{was}')
    line('Inventar gesamt', est['inventory_total_m2'], 'm²', surveyed and surveyed['inventory_total_m2'])
    line('Bäume', est['trees'], '', surveyed and surveyed['trees'])
    if resp['source'] == 'not stated':
        left = [KIND_LABEL[k] for k, v in est['if_maintained'].items() if not v['counted_as_maintained']]
        if left:
            print(
                f'\n  Not in this total: {", ".join(left)}. Whether they are maintained has to be said: '
                f'--maintained {" ".join(k for k, v in est["if_maintained"].items() if not v["counted_as_maintained"])}'
            )
    else:
        print('\n  The errors hold where the answers are right; the test took them from the survey itself.')
    if surveyed:
        print(f'  {surveyed["note"]}')
    for w in summary['warnings']:
        print(f'  ! {w}')


def main() -> None:
    utf8_output()
    ap = argparse.ArgumentParser(description='Estimate the green-space inventory of a parcel from public layers.')
    ap.add_argument('egrid', nargs='+', help='EGRID of the parcel, e.g. CH838380456807; several for a batch')
    ap.add_argument(
        '--maintained',
        nargs='*',
        choices=TOOL_ASKS,
        metavar='KIND',
        help=f'the kinds of ground that are maintained on this parcel beside the green ground: any of {", ".join(TOOL_ASKS)}; '
        'alone, for none of them. Without it only the green ground is counted — or, on a surveyed parcel, '
        'the answers are read from the survey',
    )
    ap.add_argument('--no-preview', action='store_true', help=f'do not fetch the aerial image and draw {PREVIEW}')
    ap.add_argument(
        '--out', type=Path, metavar='DIR', help='folder the results go to, one sub-folder per EGRID (default: out/)'
    )
    args = ap.parse_args()
    failed = []  # one process for all parcels: the table is read once, connections are kept
    for egrid in dict.fromkeys(e.strip().upper() for e in args.egrid):
        try:
            e = estimate(egrid, args.maintained)
        except (MissingModel, VocabularyError) as err:
            sys.exit(str(err))  # no parcel can be estimated
        except (ParcelError, ServiceError) as err:
            failed.append(f'{egrid}: {err}')
            print(f'\n{failed[-1]}', file=sys.stderr)
            continue
        out = write(e, with_preview=not args.no_preview, folder=args.out)
        report(e.summary)
        print(f'\nwritten to {out}')
    if failed:
        sys.exit(f'\n{len(failed)} of {len(args.egrid)} parcels without an estimate:\n  ' + '\n  '.join(failed))


if __name__ == '__main__':
    main()
