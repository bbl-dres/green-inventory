"""The side analyses, without the network: the land cover (src/landcover.py), the
comparison of bases (src/compare_bases.py) and the hold-out (src/holdout.py).  `record`
makes the record of a parcel: see conftest.py."""

import numpy as np
import pytest
from shapely.geometry import box, mapping

import compare_bases
import holdout
import landcover
from config import CELL


def test_a_land_cover_surface_delivered_twice_is_listed_once_and_clipped_to_the_parcel(monkeypatch):
    garden = {'geometry': mapping(box(-50, 0, 60, 100)), 'properties': {'Art': 'Gartenanlage'}}
    house = {'geometry': mapping(box(60, 0, 100, 100)), 'properties': {'Art': 'Gebaeude'}}
    monkeypatch.setattr(landcover, 'get_json', lambda url, key: {key: [garden, house, garden]})
    feats = landcover.land_cover_in_parcel(box(0, 0, 100, 100))
    assert [f['art'] for f in feats] == ['Gartenanlage', 'Gebaeude']
    assert feats[0]['inside'].area == pytest.approx(6000) and feats[0]['full'].area == pytest.approx(11000)


def test_tabulate_counts_the_m2_of_every_pair_of_values():
    a, b = np.array([[0, 1], [1, 2]]), np.array([[0, 0], [3, 3]])
    tab = compare_bases.tabulate(a, b, np.ones((2, 2), bool), 2, 3)
    assert tab.shape == (3, 4) and tab.sum() == 4 * CELL * CELL
    assert tab[0, 0] == tab[1, 0] == tab[1, 3] == tab[2, 3] == CELL * CELL


@pytest.mark.filterwarnings('ignore:invalid value')  # a target without any surveyed m² scores nan
def test_a_base_whose_classes_explain_the_survey_scores_a_small_error(record):
    # Every garden is 80 % meadow; parcels differ only in how much garden they have.
    recs = [
        record(i, garden, 1000 - garden, 0.8) for i, garden in enumerate([100, 900, 300, 700, 500, 200, 800, 400], 1)
    ]
    by_class = [np.array(r['crosstab']) for r in recs]
    as_one_class = [t.sum(axis=0, keepdims=True) for t in by_class]  # the naive base
    assert compare_bases.score(by_class, recs)['Inventar gesamt'] < 0.1
    assert compare_bases.score(as_one_class, recs)['Inventar gesamt'] > 0.4


def test_only_standorte_wholly_outside_the_data_sets_parcels_are_held_out():
    square = box(0, 0, 2, 2)
    survey = {
        'polys': [
            {'geom': square, 'site': 1, 'parcel': None},
            {'geom': square, 'site': 2, 'parcel': None},
            {'geom': square, 'site': 2, 'parcel': 7},
        ],
        'points': [{'x': 5.0, 'y': 6.0, 'site': 1, 'parcel': None}],
    }
    assert holdout.unseen_standorte(survey) == {1: [(1.0, 1.0), (5.0, 6.0)]}


def test_the_typical_error_of_the_hold_out_is_that_of_the_evaluation():
    assert holdout.typical_error(np.array([100.0, 300.0]), np.array([150.0, 250.0])) == 0.25
    assert holdout.typical_error(np.zeros(2), np.ones(2)) is None
