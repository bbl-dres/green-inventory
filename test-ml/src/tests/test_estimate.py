"""The tool (src/greeninv/use), without the network: the figures of estimate.json and
the features of draft.geojson.  `record` makes the record of a parcel: see conftest.py."""

import numpy as np
import pytest
from shapely.geometry import box

from greeninv.core.table import COLUMNS, PUBLIC_CLASSES, maintained, public_class
from greeninv.use import draft, estimate


def test_a_surveyed_parcel_is_estimated_without_its_standort_and_those_sharing_a_parcel(record):
    recs = [
        record(1, 100, 0, 1.0),
        record(2, 100, 0, 0.0, sites=[2, 3]),
        record(3, 100, 0, 0.0),
        record(4, 100, 0, 0.5),
    ]
    learned = {f'CH{i}': {**r, 'egrid': f'CH{i}'} for i, r in enumerate(recs)}
    model = estimate.without_its_standort('CH2', learned)  # Standort 3, which shares a parcel with 2
    assert model['learned_on']['parcels'] == 2  # left: Standorte 1 and 4
    garden = public_class('garden') - 1
    assert model['shares'][garden][COLUMNS.index('Wiesen')] == pytest.approx(0.75, abs=0.02)


def test_a_figure_carries_the_error_and_the_ranges_measured_for_it():
    scores = {
        'typical_error': 0.5,
        'sum_error': 0.0,
        'passes': False,  # as measured for a target
        'range': {'p10': 0.2, 'p25': 0.5, 'p50': 1.0, 'p75': 1.5, 'p90': 3.0},
    }
    assert estimate._figure(200.04, scores) == {
        'value': 200.0,
        'typical_error': 0.5,
        'range': [100.0, 300.1],
        'range_80': [40.0, 600.1],
        'reliable': False,
    }


def test_a_figure_without_a_verdict_is_reliable_where_its_scores_are_within_the_limits():
    assert estimate._figure(100, {'typical_error': 0.14, 'sum_error': -0.01})['reliable']  # a kind of ground
    assert not estimate._figure(100, {'typical_error': 0.44, 'sum_error': -0.03})['reliable']
    assert not estimate._figure(100, {'typical_error': 0.30, 'sum_error': 0.25})['reliable']


def test_a_figure_nothing_was_measured_for_has_no_range_and_is_not_reliable():
    assert estimate._figure(12.34, None) == {
        'value': 12.3,
        'typical_error': None,
        'range': None,
        'range_80': None,
        'reliable': False,
    }


def test_the_draft_is_in_wgs84_and_names_a_category_only_from_a_share_of_one_half():
    def feature(geom, **more):
        return {'id': 1, 'props': {}, 'inside': geom, 'full': geom, 'outline': True, **more}

    shares = np.zeros((len(PUBLIC_CLASSES), len(COLUMNS)))  # column 0: not in the inventory
    shares[public_class('sealed') - 1, [0, COLUMNS.index('Beläge')]] = 0.4, 0.6
    shares[public_class('garden') - 1, [0, COLUMNS.index('Rasen'), COLUMNS.index('Wiesen')]] = 0.2, 0.4, 0.4
    parcel = box(2600000, 1200000, 2600020, 1200010)  # LV95: the old observatory of Bern
    e = estimate.Estimate(
        summary={'parcel': {'area_m2': 200.0}},
        parcel={'egrid': 'CH000000000001', 'number': '7', 'municipality': 'Bern', 'geometry': parcel},
        ground=[
            feature(box(2600000, 1200000, 2600010, 1200010), group='sealed'),
            feature(box(2600010, 1200000, 2600020, 1200010), group='garden'),
        ],
        woody=[
            feature(box(2600001, 1200001, 2600003, 1200003), state='shrub'),
            feature(box(2600011, 1200001, 2600015, 1200005), state='tree'),
        ],
        shares=shares,
        in_scope=maintained({}),  # nobody said the yard is maintained
        farm=[],
        rights=[box(2600000, 1200000, 2600005, 1200005)],
    )
    features = draft.draft_geojson(e)['features']
    assert [f['properties']['kind'] for f in features] == [
        'parcel',
        'building_right',
        'ground',
        'ground',
        'shrub',
        'tree',
    ]
    sealed, garden = features[2]['properties'], features[3]['properties']
    assert (sealed['responsibility'], sealed['counted_as_maintained']) == ('paved', False)
    assert (garden['responsibility'], garden['counted_as_maintained']) == ('green', True)
    assert (sealed['likely'], sealed['likely_share']) == ('Beläge', 0.6)
    assert garden['likely'] == 'gemischt' and garden['bbl_categories'] == {
        'nicht im Inventar': 0.2,
        'Rasen': 0.4,
        'Wiesen': 0.4,
    }
    lon, lat = features[0]['geometry']['coordinates'][0][0]
    assert 7.43 < lon < 7.45 and 46.94 < lat < 46.96
    assert features[5]['geometry']['type'] == 'Point'  # a tree is the centre of its crown


def test_a_figure_beyond_what_the_table_has_seen_is_not_reliable_whatever_was_measured():
    scores = {'typical_error': 0.01, 'sum_error': 0.0}
    assert estimate._figure(30000, scores)['reliable']
    assert not estimate._figure(30000, scores, seen=False)['reliable']
    assert not estimate._figure(30000, {**scores, 'passes': True}, seen=False)['reliable']


def _draft_of(ground, farm=(), in_scope=None):
    shares = np.zeros((len(PUBLIC_CLASSES), len(COLUMNS)))
    shares[:, 0] = 1.0
    parcel = box(2600000, 1200000, 2600020, 1200010)
    e = estimate.Estimate(
        summary={'parcel': {'area_m2': 200.0}},
        parcel={'egrid': 'CH000000000001', 'number': '7', 'municipality': 'Bern', 'geometry': parcel},
        ground=[
            {'id': i, 'props': {}, 'inside': g, 'full': g, 'outline': True, 'group': group}
            for i, (g, group) in enumerate(ground)
        ],
        woody=[],
        shares=shares,
        in_scope=maintained({'farmland': True}) if in_scope is None else in_scope,
        farm=list(farm),
        rights=[],
    )
    return draft.draft_geojson(e)['features']


def test_a_polygon_a_farm_declares_is_not_counted_in_the_draft_either():
    field = box(2600000, 1200000, 2600010, 1200010)
    meadow = box(2600010, 1200000, 2600020, 1200010)
    declared = box(2600000, 1200000, 2600012, 1200010)  # all of the field, a fifth of the meadow
    feats = _draft_of([(field, 'grassland'), (meadow, 'grassland')], farm=[declared])
    of_field, of_meadow = (f['properties'] for f in feats if f['properties']['kind'] == 'ground')
    assert (of_field['declared_by_a_farm_share'], of_field['counted_as_maintained']) == (1.0, False)
    assert (of_meadow['declared_by_a_farm_share'], of_meadow['counted_as_maintained']) == (0.2, True)


def test_every_polygon_of_the_draft_is_valid_and_a_sliver_below_a_centimetre_is_left_out():
    from shapely.geometry import Polygon, shape

    # a wedge 20 m long that is 3 mm wide at its open end: its corners round onto each other
    wedge = Polygon([(2600000, 1200000), (2600020, 1200000.003), (2600020, 1200000)])
    hair = Polygon([(2600005, 1200005), (2600005.0004, 1200005), (2600005, 1200005.0004)])  # under a square millimetre
    lawn = box(2600000, 1200001, 2600020, 1200010)
    feats = _draft_of([(wedge, 'garden'), (hair, 'garden'), (lawn, 'garden')])
    shapes = [shape(f['geometry']) for f in feats]
    assert all(s.is_valid and not s.is_empty for s in shapes)
    assert sum(f['properties']['kind'] == 'ground' for f in feats) < 3  # the hair has no shape at this precision
    assert all(f['geometry']['coordinates'][0][0] != f['geometry']['coordinates'][0][1] for f in feats)
