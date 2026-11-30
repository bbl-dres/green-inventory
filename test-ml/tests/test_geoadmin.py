"""The API client (src/geoadmin.py), without the network: the service is replaced by
functions that answer from a dict."""

import gzip
import json

import pytest
from shapely.geometry import Polygon, box, mapping

import geoadmin
from config import PAGE


class Answer:
    def __init__(self, data, status=200):
        self._data, self.status_code = data, status

    def json(self):
        if isinstance(self._data, Exception):
            raise self._data
        return self._data


class Session:
    """Answers every GET with the next item of a list (the last one repeats)."""

    def __init__(self, answers):
        self.answers, self.calls = list(answers), 0

    def get(self, url, timeout=None):
        self.calls += 1
        return self.answers[min(self.calls, len(self.answers)) - 1]


@pytest.fixture
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(geoadmin, 'CACHE', tmp_path)
    monkeypatch.setattr(geoadmin.time, 'sleep', lambda s: None)

    def use(*answers):
        session = Session(answers)
        monkeypatch.setattr(geoadmin, '_session', session)
        return session

    return use


# ── cache ───────────────────────────────────────────────────────────────────
def test_an_answer_is_fetched_once_and_then_read_from_the_cache(offline, tmp_path):
    session = offline(Answer({'results': [1, 2]}))
    assert geoadmin.get_json('http://x/a') == {'results': [1, 2]}
    assert geoadmin.get_json('http://x/a') == {'results': [1, 2]}
    assert session.calls == 1
    files = list((tmp_path / 'api').iterdir())
    assert len(files) == 1 and files[0].suffix == '.gz'  # and no temporary file left behind


def test_a_damaged_cache_file_is_fetched_again(offline):
    session = offline(Answer({'results': ['fresh']}))
    f = geoadmin._cache_file('http://x/b')
    f.parent.mkdir(parents=True)
    f.write_bytes(gzip.compress(json.dumps({'results': ['old']}).encode())[:10])  # cut off mid-write
    assert geoadmin.get_json('http://x/b') == {'results': ['fresh']}
    assert session.calls == 1
    assert geoadmin.get_json('http://x/b') == {'results': ['fresh']}  # now from the repaired cache
    assert session.calls == 1


def test_an_empty_cache_file_is_fetched_again(offline):
    offline(Answer({'results': []}))
    f = geoadmin._cache_file('http://x/c')
    f.parent.mkdir(parents=True)
    f.write_bytes(b'')
    assert geoadmin.get_json('http://x/c') == {'results': []}


def test_an_error_message_with_status_200_is_not_kept(offline, tmp_path):
    session = offline(Answer({'error': 'bad layer'}))
    with pytest.raises(geoadmin.ServiceError):
        geoadmin.get_json('http://x/d', tries=2)
    assert session.calls == 2
    assert not (tmp_path / 'api').exists() or not list((tmp_path / 'api').iterdir())


def test_a_failing_service_ends_in_a_service_error(offline):
    offline(Answer(None, status=503))
    with pytest.raises(geoadmin.ServiceError, match='HTTP 503'):
        geoadmin.get_json('http://x/e', tries=2)


def test_a_later_try_can_succeed(offline):
    session = offline(Answer(None, status=500), Answer({'results': ['ok']}))
    assert geoadmin.get_json('http://x/f') == {'results': ['ok']}
    assert session.calls == 2


# ── geometry ────────────────────────────────────────────────────────────────
def test_a_bow_tie_is_repaired_to_polygons():
    bow = Polygon([(0, 0), (2, 2), (2, 0), (0, 2)])
    assert not bow.is_valid
    fixed = geoadmin.repaired(bow)
    assert fixed.is_valid and fixed.area == pytest.approx(2.0)
    assert fixed.geom_type in ('Polygon', 'MultiPolygon')


def test_tiles_cover_the_parcel_and_stay_within_the_tile_size():
    parcel = box(0, 0, 300, 130)
    tiles = list(geoadmin._tiles(parcel))
    assert len(tiles) == 3 * 2
    assert all(t[2] - t[0] <= geoadmin.TILE and t[3] - t[1] <= geoadmin.TILE for t in tiles)
    covered = sum(box(*t).intersection(parcel).area for t in tiles)
    assert covered == pytest.approx(parcel.area)


def test_tiles_that_do_not_touch_the_parcel_are_left_out():
    l_shape = Polygon([(0, 0), (300, 0), (300, 100), (100, 100), (100, 300), (0, 300)])
    tiles = list(geoadmin._tiles(l_shape))
    assert len(tiles) < 9
    assert all(box(*t).intersects(l_shape) for t in tiles)


# ── parcel ──────────────────────────────────────────────────────────────────
def test_what_is_not_an_egrid_is_refused_before_any_request(offline):
    session = offline(Answer({'results': []}))
    with pytest.raises(geoadmin.ParcelError):
        geoadmin.parcel_by_egrid('CH123')
    assert session.calls == 0


def test_an_unknown_egrid_is_a_parcel_error(offline):
    offline(Answer({'results': []}))
    with pytest.raises(geoadmin.ParcelError, match='no parcel'):
        geoadmin.parcel_by_egrid('CH000000000000')


def test_a_parcel_larger_than_the_limit_is_refused(offline):
    huge = box(2600000, 1200000, 2600000 + geoadmin.MAX_EXTENT + 1, 1200010)
    offline(Answer({'results': [{'geometry': mapping(huge), 'properties': {'number': '1'}}]}))
    with pytest.raises(geoadmin.ParcelError, match='accepts up to'):
        geoadmin.parcel_by_egrid('CH111111111111')


# ── features of a layer ─────────────────────────────────────────────────────
def _feature(fid, geom, label):
    return {
        'featureId': fid,
        'geometry': mapping(geom) if geom is not None else None,
        'properties': {'typoch_de': label},
    }


def test_at_a_point_the_ground_is_preferred_to_a_right_registered_on_it(monkeypatch):
    baurecht = {'attributes': {'egris_egrid': 'CH000000000002', 'realestate_type': 'SelbstRecht.Baurecht'}}
    ground = {'attributes': {'egris_egrid': 'CH000000000001', 'realestate_type': 'Liegenschaft'}}
    monkeypatch.setattr(geoadmin, '_identify_point', lambda layer, x, y: [baurecht, ground])
    assert geoadmin.egrid_at(0, 0) == 'CH000000000001'
    monkeypatch.setattr(geoadmin, '_identify_point', lambda layer, x, y: [baurecht])  # a right alone is still an answer
    assert geoadmin.egrid_at(0, 0) == 'CH000000000002'
    monkeypatch.setattr(geoadmin, '_identify_point', lambda layer, x, y: [])
    assert geoadmin.egrid_at(0, 0) is None


def test_an_address_gives_easting_before_northing_and_the_official_spelling(offline):
    # The search service calls the easting «y» and the northing «x».
    offline(
        Answer({'results': [{'attrs': {'x': 1199500.0, 'y': 2600300.0, 'label': 'Bundesplatz 3 <b>3011 Bern</b>'}}]})
    )
    assert geoadmin.address_point('Bundesplatz 3, Bern') == (2600300.0, 1199500.0, 'Bundesplatz 3 3011 Bern')


def test_an_address_the_service_does_not_know_gives_none(offline):
    offline(Answer({'results': []}))
    assert geoadmin.address_point('Nirgendwo 1') is None


def test_paging_stops_when_the_service_keeps_sending_the_same_page(monkeypatch):
    page = [_feature(i, box(0, 0, 1, 1), 'x') for i in range(PAGE)]
    calls = []
    monkeypatch.setattr(geoadmin, 'get_json', lambda url: calls.append(url) or {'results': page})
    got = geoadmin._identify_tile('layer', (0, 0, 10, 10))
    assert len(got) == PAGE and len(calls) == 2  # the second page added nothing new


def test_paging_collects_every_page(monkeypatch):
    pages = {
        0: [_feature(i, box(0, 0, 1, 1), 'x') for i in range(PAGE)],
        PAGE: [_feature(PAGE + i, box(0, 0, 1, 1), 'x') for i in range(7)],
    }
    monkeypatch.setattr(geoadmin, 'get_json', lambda url: {'results': pages[int(url.rsplit('offset=', 1)[1])]})
    assert len(geoadmin._identify_tile('layer', (0, 0, 10, 10))) == PAGE + 7


def _service(monkeypatch, tile_results, point_results=()):
    monkeypatch.setattr(geoadmin, '_identify_tile', lambda layer, tile: list(tile_results))
    monkeypatch.setattr(geoadmin, '_identify_point', lambda layer, x, y: list(point_results))


def test_features_are_clipped_to_the_parcel_and_listed_once(monkeypatch):
    parcel = box(0, 0, 100, 100)
    garden = _feature(1, box(-50, 0, 60, 100), '8.2.3 Garten')
    house = _feature(2, box(60, 0, 100, 100), '9.2 Bauten')
    far = _feature(3, box(500, 500, 600, 600), '9.2 Bauten')
    _service(monkeypatch, [garden, house, garden, far])
    feats = geoadmin.features_in_parcel('layer', parcel)
    assert [f['id'] for f in feats] == [1, 2]
    assert feats[0]['inside'].area == pytest.approx(6000)
    assert feats[0]['full'].area == pytest.approx(11000)
    assert all(f['outline'] for f in feats)


def test_ground_delivered_without_geometry_is_recovered_as_the_rest_of_the_parcel(monkeypatch):
    parcel = box(0, 0, 100, 100)
    garden = _feature(1, box(0, 0, 70, 100), '8.2.3 Garten')
    road = _feature(9, None, '9.3.2 Asphalt- und Betonstrasse')  # a town-wide polygon: no geometry
    _service(monkeypatch, [garden, road], point_results=[road])
    feats = geoadmin.features_in_parcel('layer', parcel, fill_gaps=True)
    rest = [f for f in feats if not f['outline']]
    assert len(rest) == 1
    assert rest[0]['props']['typoch_de'] == '9.3.2 Asphalt- und Betonstrasse'
    assert rest[0]['inside'].area == pytest.approx(3000)
    assert sum(f['inside'].area for f in feats) == pytest.approx(parcel.area)


def test_without_fill_gaps_such_ground_stays_uncovered(monkeypatch):
    parcel = box(0, 0, 100, 100)
    _service(
        monkeypatch,
        [_feature(1, box(0, 0, 70, 100), 'x'), _feature(9, None, 'road')],
        point_results=[_feature(9, None, 'road')],
    )
    feats = geoadmin.features_in_parcel('layer', parcel)
    assert sum(f['inside'].area for f in feats) == pytest.approx(7000)


def test_a_sliver_between_two_outlined_polygons_is_not_taken_for_missing_ground(monkeypatch):
    parcel = box(0, 0, 100, 100)
    left, right = _feature(1, box(0, 0, 49, 100), 'a'), _feature(2, box(51, 0, 100, 100), 'b')
    _service(monkeypatch, [left, right], point_results=[left])  # the point query hits a neighbour
    feats = geoadmin.features_in_parcel('layer', parcel, fill_gaps=True)
    assert all(f['outline'] for f in feats) and len(feats) == 2


def test_true_gaps_stay_gaps(monkeypatch):
    _service(monkeypatch, [_feature(1, box(0, 0, 70, 100), 'a')], point_results=[])
    feats = geoadmin.features_in_parcel('layer', box(0, 0, 100, 100), fill_gaps=True)
    assert len(feats) == 1
