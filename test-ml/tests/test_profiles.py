"""Hypothesis 3: the features per cell (src/profile_features.py) and the scoring of the
two tests (src/evaluate_profiles.py).  No network, no survey."""

import numpy as np
import pytest

import evaluate_profiles as ep
import profile_features as pf
from table import GROUND_GROUPS


def test_every_cell_gets_every_feature_and_a_plain_image_has_no_texture():
    cells = 12
    rgb = np.zeros((cells * pf.PX, cells * pf.PX, 3), 'uint8')
    rgb[...] = (60, 140, 40)  # one green everywhere
    height = np.zeros((cells, cells), 'float32')
    height[5, 5] = 3.0  # one high cell
    ground = np.full((cells, cells), GROUND_GROUPS.index('garden'))
    ground[0, 0] = GROUND_GROUPS.index('building')
    x = pf.cell_features(rgb, height, ground, np.zeros((cells, cells), int))
    assert x.shape == (cells, cells, len(pf.FEATURES))
    value = lambda name: x[..., pf.FEATURES.index(name)]
    assert value('greenness')[3, 3] == pytest.approx(2 * 140 - 60 - 40)
    assert value('roughness').max() == 0 and value('edges').max() == 0 and value('brightness_spread').max() < 1e-3
    assert value('height')[5, 5] == 3.0 and value('height_highest')[4, 4] == 3.0 and value('height_highest')[9, 9] == 0
    assert value('building_distance')[0, 0] == 0 and value('building_distance')[0, 4] == pytest.approx(4 * pf.CELL)
    assert value('ground_group')[0, 0] == GROUND_GROUPS.index('building')


def test_the_features_are_named_once_and_split_by_source():
    assert len(set(pf.FEATURES)) == len(pf.FEATURES)
    assert pf.IMAGE_FEATURES + pf.HEIGHT_FEATURES + pf.PUBLIC_FEATURES == pf.FEATURES
    assert set(pf.CLASSES) <= set(pf.PUBLIC_FEATURES)


def test_a_profile_without_its_variant_of_size_or_height():
    assert (
        ep.without_variant('Blumenwiese kleinflächig')
        == ep.without_variant('Blumenwiese grossflächig')
        == 'Blumenwiese'
    )
    assert ep.without_variant('Formhecke, Höhe über 1.5 m') == 'Formhecke'
    assert ep.without_variant('Wildhecke') == 'Wildhecke'


def test_the_share_in_the_right_class_is_by_area_and_can_be_taken_at_a_coarser_level():
    true, said, m2 = np.array([0, 1, 2]), np.array([0, 2, 2]), np.array([100.0, 300.0, 600.0])
    assert ep.right(true, said, m2) == 0.7  # the second area is called by a wrong profile
    assert ep.right(true, said, m2, level=np.array([0, 1, 1])) == 1.0  # … of the same category


def test_per_profile_found_is_of_what_there_is_and_pure_of_what_is_called_so():
    profiles = [('Rasen A', 'Rasen'), ('Wiese B', 'Wiesen'), ('Belag C', 'Beläge')]
    true, said, m2 = np.array([0, 0, 1]), np.array([0, 1, 1]), np.array([100.0, 100.0, 300.0])
    got = ep.per_profile(true, said, m2, profiles)
    assert got['Rasen A'] == {'category': 'Rasen', 'surveyed_m2': 200, 'found': 0.5, 'pure': 1.0}
    assert got['Wiese B']['found'] == 1.0 and got['Wiese B']['pure'] == 0.75
    assert 'Belag C' not in got  # not surveyed anywhere


def test_the_columns_of_test_a_are_split_by_where_they_come_from():
    names = [
        'red_mean',
        'red_spread',
        'height_mean',
        'building_distance_mean',
        'on_group_3',
        'under_tree',
        'size',
        'width',
    ]
    s = ep.sources_of(names)
    assert s['image'] == [0, 1] and s['height'] == [2] and s['public layers'] == [3, 4, 5] and s['shape'] == [6, 7]
    assert s['all'] == list(range(len(names)))


def _cells(n: int, **values) -> np.ndarray:
    """n cells with every feature at 0, but for the named ones."""
    x = np.zeros((n, len(pf.FEATURES)), 'float32')
    for name, column in values.items():
        x[:, pf.FEATURES.index(name)] = column
    return x


def test_a_group_of_cells_is_described_by_mean_spread_shares_and_size():
    x = _cells(4, height=[1, 3, 10, 10], ground_group=[0, 2, 2, 2])
    rows = ep.unit_features(x, np.array([0, 0, 1, 1]))
    q, n_q = ep.QUANTITIES.index('height'), len(ep.QUANTITIES)
    assert rows.shape == (2, 2 * n_q + 12 + len(ep.WOODY_STATES) + 1)
    assert rows[0, q] == 2 and rows[1, q] == 10  # the mean …
    assert rows[0, n_q + q] == 1 and rows[1, n_q + q] == 0  # … and the spread
    assert (
        rows[0, 2 * n_q + 0] == 0.5 and rows[0, 2 * n_q + 2] == 0.5 and rows[1, 2 * n_q + 2] == 1
    )  # shares per ground group
    assert rows[0, -1] == pytest.approx(np.log10(2 * pf.CELL**2))  # two cells, as log10 of m²


def test_one_profile_per_public_polygon_is_scored_per_cell_with_a_ceiling(monkeypatch):
    monkeypatch.setattr(ep, 'TREES', 10)
    # Twelve Standorte, two public polygons each: a high one that is all profile 0, a low
    # one that is three cells of profile 1 and one of profile 2.  One cell has no polygon.
    sites = np.repeat(np.arange(12), 8)
    polygon = np.tile(np.r_[np.zeros(4, int), np.ones(4, int)], 12) + 2 * sites
    truth = np.tile(np.array([0, 0, 0, 0, 1, 1, 1, 2]), 12)
    x = _cells(96, height=np.tile(np.r_[np.full(4, 10.0), np.zeros(4)], 12))
    polygon[0] = -1
    scores, said = ep.public_outlines(x, polygon, truth, sites, sites % ep.FOLDS, 3, {'coarse': np.array([0, 1, 1])})
    assert scores['polygons'] == 24 and scores['cells_with_a_polygon'] == pytest.approx(95 / 96, abs=1e-4)
    assert said[0] == -1  # no polygon: nothing said, counted as wrong
    assert scores['ceiling'] == pytest.approx(
        83 / 96, abs=1e-4
    )  # 12 mixed cells and the one without a polygon are out of reach
    assert scores['ceiling_where_there_is_a_polygon'] == pytest.approx(83 / 95, abs=1e-4)
    assert scores['right'] == scores['ceiling']  # the height tells the two kinds of polygon apart
    assert scores['right_coarse'] == pytest.approx(
        95 / 96, abs=1e-4
    )  # profiles 1 and 2 are one class at the coarser level
