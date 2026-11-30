"""The leave-out test (src/greeninv/evaluate/leave_out.py).  `record` makes the record of a parcel: see
conftest.py."""

import numpy as np
import pytest

from greeninv.core import model
from greeninv.evaluate import leave_out as evaluate


def test_standorte_that_share_a_parcel_are_left_out_together(record):
    recs = [record(1, 100, 0, 1), record(2, 100, 0, 1, sites=[2, 3]), record(3, 100, 0, 1), record(4, 100, 0, 1)]
    units = model.leave_out_units(recs)
    assert sorted(sorted(r['site'] for r in u) for u in units) == [[1], [2, 3], [4]]


def test_errors_are_relative_to_the_surveyed_sum():
    e = evaluate.errors(np.array([100.0, 300.0]), np.array([150.0, 250.0]))
    assert e == {'typical_error': 0.25, 'sum_error': 0.0}
    assert evaluate.errors(np.zeros(2), np.ones(2)) == {'typical_error': None, 'sum_error': None}


def test_passing_needs_all_three_limits():
    naive = {'typical_error': 0.9, 'sum_error': 0.1}
    assert evaluate.passes({'typical_error': 0.3, 'sum_error': 0.1}, naive)
    assert not evaluate.passes({'typical_error': 0.45, 'sum_error': 0.0}, naive)  # typical error too large
    assert not evaluate.passes({'typical_error': 0.3, 'sum_error': -0.25}, naive)  # sum too far off
    assert not evaluate.passes(
        {'typical_error': 0.3, 'sum_error': 0.0}, {'typical_error': 0.2, 'sum_error': 0}
    )  # no better than naive
    assert not evaluate.passes({'typical_error': None, 'sum_error': None}, naive)


def test_where_the_public_classes_explain_the_survey_the_estimate_beats_the_naive_one(record):
    # Every garden is 80 % meadow; parcels differ only in how much garden they have.
    recs = [
        record(i, garden, 1000 - garden, 0.8, trees=(garden // 50, garden // 100))
        for i, garden in enumerate([100, 900, 300, 700, 500, 200, 800, 400, 600, 1000], start=1)
    ]
    result = evaluate.evaluate(recs)
    total = result['targets']['Inventar gesamt']
    assert total['public']['typical_error'] < 0.1 < total['naive']['typical_error']
    assert total['passes']
    assert result['trees']['public']['typical_error'] == pytest.approx(0, abs=1e-6)
    assert result['left_out_units'] == 10 and result['parcels'] == 10
    lo, hi = total['public']['typical_error_95']
    assert lo <= total['public']['typical_error'] <= hi
    assert set(result['without_largest_unit']) >= {'standorte', 'inventory_total', 'trees'}
