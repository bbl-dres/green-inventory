"""The API client (src/greeninv/data/geoadmin.py), without the network: the service is replaced by
functions that answer from a dict."""

import gzip
import json

import pytest
from shapely.geometry import Polygon, box, mapping

from greeninv.core.config import PAGE
from greeninv.data import geoadmin


class Answer:
    def __init__(self, data, status=200, headers=None):
        self._data, self.status_code, self.headers = data, status, headers or {}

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
    waits = []
    monkeypatch.setattr(geoadmin.time, 'sleep', waits.append)

    def use(*answers):
        session = Session(answers)
        monkeypatch.setattr(geoadmin, '_session', session)
        session.waits = waits  # the seconds waited between tries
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


def test_the_wait_between_tries_grows_and_follows_what_the_server_asks_for(offline):
    session = offline(
        Answer(None, 503), Answer(None, 503), Answer(None, 429, {'Retry-After': '7'}), Answer({'results': []})
    )
    geoadmin.get_json('http://x/g')
    assert session.waits == [1.0, 2.0, 7.0]
    assert geoadmin._wait(9, None) == geoadmin.MAX_WAIT and geoadmin._wait(1, '600') == geoadmin.MAX_WAIT


def test_a_refused_request_is_not_tried_again(offline):
    session = offline(Answer(None, status=400))
    with pytest.raises(geoadmin.ServiceError, match='HTTP 400'):
        geoadmin.get_json('http://x/h')
    assert session.calls == 1


# ── geometry ────────────────────────────────────────────────────────────────
def test_a_bow_tie_is_repaired_to_polygons():
    bow = Polygon([(0, 0), (2, 2), (2, 0), (0, 2)])
    assert not bow.is_valid
    fixed = geoadmin.repaired(bow)
    assert fixed.is_valid and fixed.area == pytest.approx(2.0)
    assert fixed.geom_type in ('Polygon', 'MultiPolygon')


def test_tiles_cover_the_parcel_and_stay_within_the_tile_size(monkeypatch):
    monkeypatch.setattr(geoadmin, 'TILE', 120.0)
    parcel = box(0, 0, 300, 130)
    tiles = list(geoadmin._tiles(parcel))
    assert len(tiles) == 3 * 2
    assert all(t[2] - t[0] <= geoadmin.TILE and t[3] - t[1] <= geoadmin.TILE for t in tiles)
    covered = sum(box(*t).intersection(parcel).area for t in tiles)
    assert covered == pytest.approx(parcel.area)


def test_tiles_that_do_not_touch_the_parcel_are_left_out(monkeypatch):
    monkeypatch.setattr(geoadmin, 'TILE', 120.0)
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


def _square_of(url):
    """The square a request asks for: (minx, miny, maxx, maxy)."""
    return tuple(float(v) for v in url.split('geometry=')[1].split('&')[0].split(','))


def test_a_square_that_comes_back_full_is_split_into_four_and_never_paged(monkeypatch):
    calls = []

    def answer(url):
        calls.append(url)
        x0, y0, x1, y1 = _square_of(url)
        if x1 - x0 > 5:  # the whole square: a full page, of which nothing can be trusted to be complete
            return {'results': [_feature(i, box(0, 0, 1, 1), 'x') for i in range(PAGE)]}
        # every quarter: its own feature, and one that lies on the seam of all four
        return {'results': [_feature(f'{x0}/{y0}', box(x0, y0, x1, y1), 'x'), _feature('seam', box(4, 4, 6, 6), 'x')]}

    monkeypatch.setattr(geoadmin, 'get_json', answer)
    got = geoadmin._identify_tile('layer', (0, 0, 10, 10))
    assert len(calls) == 5 and all(url.endswith('offset=0') for url in calls)
    assert sorted(geoadmin._fid(r) for r in got) == ['0.0/0.0', '0.0/5.0', '5.0/0.0', '5.0/5.0', 'seam']


def test_a_square_that_stays_full_however_small_is_an_error(monkeypatch):
    full = {'results': [_feature(i, box(0, 0, 1, 1), 'x') for i in range(PAGE)]}
    monkeypatch.setattr(geoadmin, 'get_json', lambda url: full)
    monkeypatch.setattr(geoadmin, 'MAX_SPLITS', 2)
    with pytest.raises(geoadmin.ServiceError, match='or more features'):
        geoadmin._identify_tile('layer', (0, 0, 10, 10))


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


# ── after the review of 30 November 2026 ────────────────────────────────────
def test_a_cache_file_damaged_in_the_middle_is_fetched_again(offline, tmp_path):
    session = offline(Answer({'results': [1]}))
    geoadmin.get_json('https://x/y')
    f = next((tmp_path / 'api').iterdir())
    data = bytearray(gzip.compress(json.dumps({'results': list(range(4000))}).encode()))
    data[len(data) // 2 : len(data) // 2 + 20] = bytes(20)  # zlib fails on this, not gzip
    f.write_bytes(bytes(data))
    assert geoadmin.get_json('https://x/y') == {'results': [1]} and session.calls == 2


def test_a_kept_file_that_is_not_an_answer_is_fetched_again(offline, tmp_path):
    session = offline(Answer({'results': [1]}))
    geoadmin.get_json('https://x/y')
    f = next((tmp_path / 'api').iterdir())
    f.write_bytes(gzip.compress(json.dumps({'error': 'busy'}).encode()))
    assert geoadmin.get_json('https://x/y') == {'results': [1]} and session.calls == 2


def test_an_answer_is_returned_even_where_the_cache_cannot_be_written(offline, monkeypatch):
    offline(Answer({'results': [1]}))

    def locked(path, data):
        raise PermissionError('another run holds the file')

    monkeypatch.setattr(geoadmin, 'save_bytes', locked)
    assert geoadmin.get_json('https://x/y') == {'results': [1]}


def test_a_feature_without_an_id_on_the_seam_of_two_squares_is_listed_once(monkeypatch):
    crown = _feature(None, box(10, 10, 20, 20), '6 Baum')
    del crown['featureId']
    other = {**_feature(None, box(30, 30, 40, 40), '6 Baum')}
    del other['featureId']
    _service(monkeypatch, [crown, dict(crown), other])
    assert len(geoadmin.features_in_parcel('layer', box(0, 0, 100, 100))) == 2


def test_a_parcel_says_what_kind_of_object_it_is(offline):
    hit = {
        'geometry': mapping(box(0, 0, 10, 10)),
        'attributes': {'number': '586', 'realestate_type': 'SelbstRecht.Baurecht'},
    }
    offline(Answer({'results': [hit]}))
    assert geoadmin.parcel_by_egrid('CH111111111111')['type'] == 'SelbstRecht.Baurecht'


def test_a_parcel_whose_outline_is_nothing_is_refused(offline):
    offline(Answer({'results': [{'geometry': mapping(box(0, 0, 0, 0)), 'attributes': {}}]}))
    with pytest.raises(geoadmin.ParcelError, match='no usable outline'):
        geoadmin.parcel_by_egrid('CH111111111111')


def test_at_a_point_an_object_without_an_egrid_is_no_answer(monkeypatch):
    nameless = {'attributes': {'realestate_type': 'Liegenschaft'}}
    baurecht = {'attributes': {'egris_egrid': 'CH000000000002', 'realestate_type': 'SelbstRecht.Baurecht'}}
    monkeypatch.setattr(geoadmin, '_identify_point', lambda layer, x, y: [nameless, baurecht])
    assert geoadmin.egrid_at(0, 0) == 'CH000000000002'


def test_a_large_invalid_polygon_is_cut_to_the_parcel_before_it_is_repaired(monkeypatch):
    # a bow tie with many corners along one edge: invalid, and far larger than the parcel
    ring = [(0, 0), *[(x, 1000) for x in range(1000, 0, -2)], (1000, 0), (0, 1000), (0, 0)]
    big = {'featureId': 1, 'geometry': {'type': 'Polygon', 'coordinates': [ring]}, 'properties': {}}
    _service(monkeypatch, [big])
    parcel = box(100, 400, 110, 410)
    (f,) = geoadmin.features_in_parcel('layer', parcel)
    assert f['inside'].is_valid and f['inside'].area == pytest.approx(100)
    assert f['full'].area < 200  # the part at the parcel, not the square kilometre
