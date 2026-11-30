"""The surveyed inventory (src/greeninv/data/survey.py), read from a data set of a few elements."""

import json

import pytest
from shapely.geometry import box
from shapely.strtree import STRtree

from greeninv.core.config import CELL
from greeninv.core.table import COLUMNS
from greeninv.data import survey
from greeninv.data.layers import grid_for


def test_the_survey_is_read_in_lv95_with_its_categories_and_trees(tmp_path, monkeypatch):
    def write(name, data):
        (tmp_path / name).write_text(json.dumps(data), encoding='utf-8')

    lawn = {
        'type': 'Polygon',
        'coordinates': [[[7.4386, 46.9511], [7.4387, 46.9511], [7.4387, 46.9512], [7.4386, 46.9511]]],
    }
    here = {'type': 'Point', 'coordinates': [7.4386, 46.9511]}  # WGS 84: longitude, latitude
    write(
        'care_profiles.json',
        [  # two profiles for areas (code list idPPy) and two for points
            {'fid': 1, 'code_list': 'idPPy', 'code': 5, 'label': 'Blumenrasen', 'category': 'Rasen'},
            {'fid': 4, 'code_list': 'idPPy', 'code': 36, 'label': 'Anderes', 'category': 'Anderes'},
            {'fid': 2, 'code_list': 'idPP', 'code': 1, 'label': 'Laubbaum', 'category': 'Bäume'},
            {'fid': 3, 'code_list': 'idPP', 'code': 12, 'label': 'Abfalleimer', 'category': 'Kleinstrukturen'},
        ],
    )
    write(
        'maintenance_polygons.geojson',
        {
            'features': [
                {'geometry': lawn, 'properties': {'care_profile_fid': 1, 'site_fid': 5, 'parcel_fid': 9}},
                {'geometry': lawn, 'properties': {'care_profile_fid': None, 'site_fid': 5, 'parcel_fid': None}},
            ]
        },
    )
    write(
        'maintenance_points.geojson',
        {
            'features': [
                {'geometry': here, 'properties': {'care_profile_fid': 2, 'count': 3, 'site_fid': 5, 'parcel_fid': 9}},
                {'geometry': here, 'properties': {'care_profile_fid': 3, 'site_fid': 5, 'parcel_fid': 9}},
                {
                    'geometry': here,
                    'properties': {'care_profile_fid': None, 'species_text': 'Tilia', 'site_fid': 5, 'parcel_fid': 9},
                },
            ]
        },
    )
    write('land_parcels.geojson', {'features': [{'properties': {'fid': 9, 'egrid': 'CH000000000009'}}]})
    write('sites.geojson', {'features': [{'properties': {'fid': 5, 'surveyed_at': '2024-05-01T00:00:00+00:00'}}]})
    monkeypatch.setattr(survey, 'DATA', tmp_path)

    s = survey.load_survey()
    assert [(q['cat'], q['site'], q['parcel']) for q in s['polys']] == [('Rasen', 5, 9), ('Anderes', 5, None)]
    x, y = s['polys'][0]['geom'].centroid.coords[0]
    assert 2_599_900 < x < 2_600_100 and 1_199_900 < y < 1_200_100  # LV95: easting, northing, in Bern
    # a tree by its profile (standing for three), a pile of branches, a tree by its species
    assert [(p['tree'], p['count']) for p in s['points']] == [(True, 3), (False, 1), (True, 1)]
    assert s['parcels'] == [{'fid': 9, 'egrid': 'CH000000000009'}]
    # every surveyed area keeps its care profile; one without a profile falls to the catch-all
    assert s['profiles'] == [('Blumenrasen', 'Rasen'), ('Anderes', 'Anderes')]
    assert [q['profile'] for q in s['polys']] == [0, 1]


def _survey(polys):
    return {'polys': polys, 'poly_index': STRtree([q['geom'] for q in polys])}


def test_where_surveyed_polygons_overlap_the_smaller_one_lies_on_top():
    parcel = box(0, 0, 10, 10)
    lawn, bed = {'geom': box(0, 0, 10, 8), 'cat': 'Rasen'}, {'geom': box(0, 0, 4, 5), 'cat': 'Rabatten'}
    tr, shape = grid_for(parcel)
    for polys in ([lawn, bed], [bed, lawn]):  # whatever their order in the file
        grid = survey.surveyed_columns(_survey(polys), parcel, tr, shape)
        assert (grid == COLUMNS.index('Rabatten')).sum() * CELL * CELL == pytest.approx(20)
        assert (grid == COLUMNS.index('Rasen')).sum() * CELL * CELL == pytest.approx(60)
        assert (grid == 0).sum() * CELL * CELL == pytest.approx(20)  # not in the inventory
