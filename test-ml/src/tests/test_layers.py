"""The grid of public classes (src/greeninv/data/layers.py)."""

import numpy as np
import pytest
from shapely.geometry import box

from greeninv.core.config import CELL
from greeninv.core.table import PUBLIC_CLASSES, class_areas, public_class
from greeninv.data.layers import burn, grid_for, public_class_grid, public_trees


def _ground(geom, group, outline=True):
    return {'inside': geom, 'full': geom, 'group': group, 'outline': outline, 'props': {}}


def _woody(geom, state):
    return {'inside': geom, 'full': geom, 'state': state, 'props': {}}


def test_the_grid_has_one_class_per_cell_and_the_areas_add_up():
    parcel = box(0, 0, 20, 10)
    ground = [_ground(box(0, 0, 12, 10), 'garden'), _ground(box(12, 0, 20, 10), 'sealed')]
    woody = [_woody(box(0, 0, 4, 10), 'shrub'), _woody(box(2, 0, 6, 10), 'tree')]  # the tree lies over the shrub
    grid = public_class_grid(parcel, ground, woody)
    a = class_areas(grid.cls)
    assert a.sum() == pytest.approx(200)
    assert a[public_class('sealed') - 1] == pytest.approx(80)
    assert a[public_class('garden', 'tree') - 1] == pytest.approx(40)
    assert a[public_class('garden', 'shrub') - 1] == pytest.approx(20)
    assert a[public_class('garden') - 1] == pytest.approx(60)
    assert grid.covered == pytest.approx(1.0)
    assert grid.cls.dtype == np.uint8 and grid.cls.max() <= len(PUBLIC_CLASSES)


def test_ground_no_polygon_covers_is_other_and_lowers_the_coverage():
    grid = public_class_grid(box(0, 0, 10, 10), [_ground(box(0, 0, 10, 6), 'garden')], [])
    a = class_areas(grid.cls)
    assert a[public_class('other') - 1] == pytest.approx(40)
    assert grid.covered == pytest.approx(0.6)


def test_cells_outside_the_parcel_count_for_nothing():
    l_shape = box(0, 0, 10, 10).difference(box(5, 5, 10, 10))
    grid = public_class_grid(l_shape, [_ground(box(0, 0, 10, 10), 'garden')], [])
    assert class_areas(grid.cls).sum() == pytest.approx(75)
    assert (grid.cls[~grid.mask] == 0).all()


def test_a_parcel_without_any_public_feature_is_all_other_and_not_covered():
    grid = public_class_grid(box(0, 0, 4, 4), [], [])
    assert grid.covered == 0.0
    assert class_areas(grid.cls)[public_class('other') - 1] == pytest.approx(16)


def test_burn_later_shapes_overwrite_earlier_ones():
    tr, shape = grid_for(box(0, 0, 2, 2))
    out = burn([(box(0, 0, 2, 2), 1), (box(0, 0, 1, 2), 2)], tr, shape)
    assert (out == 2).sum() * CELL * CELL == pytest.approx(2) and (out == 1).sum() * CELL * CELL == pytest.approx(2)


def test_a_tree_belongs_to_the_parcel_its_crown_centre_stands_on():
    parcel = box(0, 0, 10, 10)
    inside, astride, shrub = (
        _woody(box(1, 1, 3, 3), 'tree'),
        _woody(box(8, 4, 20, 6), 'tree'),
        _woody(box(4, 4, 5, 5), 'shrub'),
    )
    assert public_trees([inside, astride, shrub], parcel) == [inside]


def test_where_ground_polygons_overlap_the_smaller_one_counts_whatever_their_order():
    parcel = box(0, 0, 10, 10)
    yard = {**_ground(box(0, 0, 10, 10), 'sealed'), 'id': 2}
    bed = {**_ground(box(0, 0, 4, 5), 'garden'), 'id': 1}
    for ground in ([yard, bed], [bed, yard]):  # the service does not return them in a stable order
        a = class_areas(public_class_grid(parcel, ground, []).cls)
        assert a[public_class('garden') - 1] == pytest.approx(20) and a[public_class('sealed') - 1] == pytest.approx(80)


def test_a_building_right_is_not_a_right_on_top_of_itself(monkeypatch):
    from greeninv.data import layers

    right = lambda egrid: {
        'inside': box(0, 0, 5, 5),
        'props': {'realestate_type': 'SelbstRecht.Baurecht', 'egris_egrid': egrid},
    }
    ground = {'inside': box(0, 0, 10, 10), 'props': {'realestate_type': 'Liegenschaft', 'egris_egrid': 'CH1'}}
    monkeypatch.setattr(layers, 'features_in_parcel', lambda layer, geom: [ground, right('CH2'), right('CH3')])
    assert len(layers.building_rights(box(0, 0, 10, 10))) == 2
    assert len(layers.building_rights(box(0, 0, 10, 10), own_egrid='CH2')) == 1  # asked for the right itself
