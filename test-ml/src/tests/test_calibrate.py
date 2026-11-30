"""Learning the table (src/greeninv/train/calibrate.py): which parcels, and what is stored.  `record`
makes the record of a parcel: see conftest.py."""

import numpy as np

from greeninv.core.model import build_model
from greeninv.core.table import COLUMNS, PUBLIC_CLASSES
from greeninv.train import calibrate


def test_the_table_is_learned_on_federal_parcels_that_carry_an_element():
    survey = {
        'polys': [
            {'parcel': 1, 'site': 10},
            {'parcel': 1, 'site': 10},
            {'parcel': 2, 'site': 10},
            {'parcel': None, 'site': 11},
        ],
        'points': [{'parcel': 1, 'site': 12}],
        'parcels': [
            {'fid': 1, 'egrid': 'CH000000000002', 'erp_ownership_type': 1},  # federal, with elements
            {'fid': 2, 'egrid': 'CH000000000001', 'erp_ownership_type': None},  # an element, not federal
            {'fid': 3, 'egrid': 'CH000000000000', 'erp_ownership_type': '1'},
        ],
    }  # federal, no element
    chosen, sites = calibrate.learning_parcels(survey)
    assert [p['fid'] for p in chosen] == [1]
    assert sites[1] == {10: 2, 12: 1}  # Standort → number of its elements on the parcel


def test_the_model_adds_up_the_parcels_and_counts_surveyed_trees_per_public_crown(record):
    model = build_model([record(1, 100, 100, 1.0, trees=(6, 4)), record(2, 300, 0, 0.0, sites=[2, 3], trees=(8, 6))])
    assert model['learned_on'] == {'parcels': 2, 'standorte': 3, 'parcel_area_m2': 500, 'recorded_m2': 100}
    assert model['trees'] == {'surveyed': 14, 'public': 10, 'ratio': 1.4}
    assert (model['public_classes'], model['columns']) == (PUBLIC_CLASSES, COLUMNS)
    assert np.shape(model['area_m2']) == np.shape(model['shares']) == (len(PUBLIC_CLASSES), len(COLUMNS))
    assert np.allclose(np.sum(model['shares'], axis=1), 1, atol=1e-4)
