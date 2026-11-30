"""The aerial image and the height above ground (src/greeninv/data/imagery.py), without the network:
what is kept under cache/ is an answer, whole, and of the size asked for."""

import io

import numpy as np
import pytest
from PIL import Image

from greeninv.data import imagery
from greeninv.data.geoadmin import ServiceError


class Answer:
    def __init__(self, content=b'', status=200, content_type='image/png', data=None):
        self.content, self.status_code, self.headers, self._data = content, status, {'Content-Type': content_type}, data

    def json(self):
        if self._data is None:
            raise ValueError('not JSON')
        return self._data


class Session:
    """Answers every GET with the next item of a list (the last one repeats)."""

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        return self.answers[min(self.calls, len(self.answers)) - 1]


def png(width, height, colour=(10, 200, 30)):
    buffer = io.BytesIO()
    Image.new('RGB', (width, height), colour).save(buffer, 'PNG')
    return buffer.getvalue()


@pytest.fixture
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(imagery, 'CACHE', tmp_path)
    monkeypatch.setattr(imagery.time, 'sleep', lambda s: None)
    monkeypatch.setattr(imagery, '_tile_urls', {})

    def use(*answers):
        session = Session(*answers)
        monkeypatch.setattr(imagery, '_session', session)
        return session

    return use


BOUNDS = (2600000.0, 1200000.0, 2600005.0, 1200003.0)  # 50 × 30 pixels of 10 cm


def test_an_image_is_fetched_once_and_has_its_first_row_in_the_north(offline):
    session = offline(Answer(png(50, 30)))
    image = imagery.aerial(BOUNDS)
    assert image.shape == (30, 50, 3) and tuple(image[0, 0]) == (10, 200, 30)
    assert imagery.aerial(BOUNDS).shape == (30, 50, 3) and session.calls == 1


def test_a_cut_off_image_in_the_cache_is_fetched_again(offline, tmp_path):
    session = offline(Answer(png(50, 30)))
    imagery.aerial(BOUNDS)
    f = next((tmp_path / 'img').iterdir())
    f.write_bytes(f.read_bytes()[:60])
    assert imagery.aerial(BOUNDS).shape == (30, 50, 3) and session.calls == 2


def test_an_image_of_another_size_or_an_error_page_is_not_kept(offline, tmp_path):
    session = offline(Answer(png(25, 15)), Answer(b'<ServiceException/>', content_type='text/xml'), Answer(png(50, 30)))
    assert imagery.aerial(BOUNDS).shape == (30, 50, 3) and session.calls == 3
    assert len(list((tmp_path / 'img').iterdir())) == 1


def test_no_image_after_every_try_is_a_service_error_and_nothing_is_kept(offline, tmp_path):
    session = offline(Answer(status=503, content_type='text/html'))
    with pytest.raises(ServiceError, match='HTTP 503'):
        imagery.aerial(BOUNDS)
    assert session.calls == imagery.TRIES and not (tmp_path / 'img').exists()


def test_an_error_of_the_catalogue_is_not_taken_for_no_tile_here(offline, tmp_path):
    # the catalogue answers a busy moment in JSON, without `features`: that is not «no height model here»
    offline(Answer(status=429, content_type='application/json', data={'code': 429}))
    with pytest.raises(ServiceError, match='HTTP 429'):
        imagery.height_above_ground((2600000.0, 1200000.0, 2600010.0, 1200010.0))
    assert not (tmp_path / 'height').exists()  # nothing kept that would be read as 0 m for good


def test_where_the_catalogue_has_no_tile_the_height_is_unknown_not_zero(offline):
    offline(Answer(content_type='application/json', data={'features': []}))
    h = imagery.height_above_ground((2600000.0, 1200000.0, 2600010.0, 1200010.0))
    assert h.shape == (20, 20) and np.isnan(h).all()


def test_a_cut_off_height_file_is_computed_again(offline, tmp_path):
    offline(Answer(content_type='application/json', data={'features': []}))
    bounds = (2600000.0, 1200000.0, 2600010.0, 1200010.0)
    imagery.height_above_ground(bounds)
    f = next((tmp_path / 'height').iterdir())
    f.write_bytes(f.read_bytes()[:90])
    assert imagery.height_above_ground(bounds).shape == (20, 20)
