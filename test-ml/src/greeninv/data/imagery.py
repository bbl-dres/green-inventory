"""The aerial image and the height above ground for a rectangle in LV95, from swisstopo's
public services.  What is fetched is kept under cache/ (images as PNG, heights as .npy)
and never fetched twice.  A file is written whole or not at all; one that cannot be read
is fetched again.  A service that fails is tried again after a growing wait and then
raises ServiceError: nothing is kept that is not an answer.

    aerial(bounds)                 red, green, blue at 10 cm: the current SWISSIMAGE mosaic
    height_above_ground(bounds)    metres above the terrain at 0.5 m: surface minus terrain
"""

from __future__ import annotations

import io
import math
import threading
import time

import numpy as np
import rasterio
import requests
from PIL import Image
from pyproj import Transformer

from greeninv.core.config import CACHE, IMAGE_LAYER, IMAGE_WMS, MAX_WAIT, STAC, TRIES, save_bytes
from greeninv.data.geoadmin import ServiceError

IMAGE_CELL = 0.1  # m per pixel of the aerial image
HEIGHT_CELL = 0.5  # m per cell of the height models
SURFACE = 'ch.swisstopo.swisssurface3d-raster'  # surface with buildings and vegetation
TERRAIN = 'ch.swisstopo.swissalti3d'  # bare terrain
KM = 1000.0  # the height models come in tiles of one kilometre

_to_wgs84 = Transformer.from_crs(2056, 4326, always_xy=True).transform
_tile_urls: dict = {}  # (collection, km east, km north) → address of its GeoTIFF, or None
_session = requests.Session()  # one connection for all requests: a new one each time costs a third more
_lock = threading.Lock()


def aerial(bounds: tuple) -> np.ndarray:
    """The aerial image of a rectangle (minx, miny, maxx, maxy): rows × columns × 3,
    0 … 255, row 0 at its northern edge, IMAGE_CELL per pixel."""
    minx, miny, maxx, maxy = bounds
    w, h = round((maxx - minx) / IMAGE_CELL), round((maxy - miny) / IMAGE_CELL)
    f = CACHE / 'img' / f'{minx:.1f}_{miny:.1f}_{w}x{h}.png'
    if f.exists():
        try:
            return _decoded(f.read_bytes(), w, h)
        except (OSError, ValueError):
            f.unlink(missing_ok=True)  # cut off or damaged: fetch it again
    params = {
        'SERVICE': 'WMS',
        'VERSION': '1.1.1',
        'REQUEST': 'GetMap',
        'LAYERS': IMAGE_LAYER,
        'STYLES': '',
        'SRS': 'EPSG:2056',
        'BBOX': ','.join(f'{v}' for v in bounds),
        'WIDTH': w,
        'HEIGHT': h,
        'FORMAT': 'image/png',  # lossless: the texture is what is wanted
    }
    why = ''
    for attempt in range(TRIES):
        if attempt:
            time.sleep(min(MAX_WAIT, 2.0 ** (attempt - 1)))
        try:
            r = _session.get(IMAGE_WMS, params=params, timeout=(10, 120))
            if r.status_code == 200 and r.headers.get('Content-Type', '').startswith('image'):
                image = _decoded(r.content, w, h)  # an image of another size, or half of one, is no answer
                save_bytes(f, r.content)
                return image
            why = f'HTTP {r.status_code}, {r.headers.get("Content-Type", "no type")}'
            if r.status_code != 429 and 400 <= r.status_code < 500:
                break  # a refused request stays refused
        except (requests.RequestException, OSError, ValueError) as e:
            why = type(e).__name__
    raise ServiceError(f'no aerial image for {bounds} ({why})')


def _decoded(data: bytes, w: int, h: int) -> np.ndarray:
    """An image file as rows × columns × 3; ValueError where it is not w × h pixels."""
    image = np.asarray(Image.open(io.BytesIO(data)).convert('RGB'))
    if image.shape[:2] != (h, w):
        raise ValueError(f'an image of {image.shape[1]} × {image.shape[0]} pixels, not {w} × {h}')
    return image


def _tile_url(collection: str, ke: int, kn: int) -> str | None:
    """The newest GeoTIFF at HEIGHT_CELL of a height model for one kilometre square."""
    key = (collection, ke, kn)
    with _lock:
        if key in _tile_urls:
            return _tile_urls[key]
    lon0, lat0 = _to_wgs84(ke * KM + 100, kn * KM + 100)
    lon1, lat1 = _to_wgs84(ke * KM + 900, kn * KM + 900)
    items, why = None, ''
    for attempt in range(TRIES):
        if attempt:
            time.sleep(min(MAX_WAIT, 2.0 ** (attempt - 1)))
        try:
            r = _session.get(
                f'{STAC}/{collection}/items', params={'bbox': f'{lon0},{lat0},{lon1},{lat1}'}, timeout=(10, 90)
            )
            if r.status_code == 200:
                # only an answer that is a list of items says «no tile here»: an error message must not
                items = [f for f in r.json()['features'] if f['id'].endswith(f'{ke}-{kn}')]
                break
            why = f'HTTP {r.status_code}'
            if r.status_code != 429 and r.status_code < 500:
                break
        except (requests.RequestException, ValueError, KeyError, TypeError) as e:
            why = type(e).__name__
    if items is None:
        raise ServiceError(f'no usable answer from the download catalogue for {collection} ({why})')
    url = None
    if items:
        newest = max(items, key=lambda f: f['properties']['datetime'])
        url = next(
            (
                a['href']
                for a in newest['assets'].values()
                if a.get('gsd') == HEIGHT_CELL and a['href'].endswith('.tif')
            ),
            None,
        )
    with _lock:
        _tile_urls[key] = url
    return url


def _model(collection: str, bounds: tuple) -> np.ndarray:
    """A height model on the cells of a rectangle; NaN where there is none."""
    minx, miny, maxx, maxy = bounds
    w, h = round((maxx - minx) / HEIGHT_CELL), round((maxy - miny) / HEIGHT_CELL)
    out = np.full((h, w), np.nan, 'float32')
    for ke in range(math.floor(minx / KM), math.floor((maxx - 1e-6) / KM) + 1):
        for kn in range(math.floor(miny / KM), math.floor((maxy - 1e-6) / KM) + 1):
            url = _tile_url(collection, ke, kn)
            if not url:
                continue
            # the part of the rectangle inside this kilometre square, in cells of both
            x0, x1 = max(minx, ke * KM), min(maxx, (ke + 1) * KM)
            y0, y1 = max(miny, kn * KM), min(maxy, (kn + 1) * KM)
            # Without these GDAL looks for nine side files beside every GeoTIFF: 13 requests where 4 do.
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif'), \
                    rasterio.open('/vsicurl/' + url) as src:  # fmt: skip
                c0, r0 = round((x0 - src.bounds.left) / HEIGHT_CELL), round((src.bounds.top - y1) / HEIGHT_CELL)
                nc, nr = round((x1 - x0) / HEIGHT_CELL), round((y1 - y0) / HEIGHT_CELL)
                part = src.read(1, window=rasterio.windows.Window(c0, r0, nc, nr)).astype('float32')
                if src.nodata is not None:
                    part[part == src.nodata] = np.nan
            oc, orow = round((x0 - minx) / HEIGHT_CELL), round((maxy - y1) / HEIGHT_CELL)
            out[orow : orow + nr, oc : oc + nc] = part
    return out


def height_above_ground(bounds: tuple) -> np.ndarray:
    """Surface minus terrain on the cells of a rectangle, in metres, row 0 at its
    northern edge: about 0 on lawn and paving, more on hedges, trees and buildings.
    NaN where a model is missing."""
    minx, miny, maxx, maxy = bounds
    f = CACHE / 'height' / f'{minx:.1f}_{miny:.1f}_{maxx:.1f}_{maxy:.1f}.npy'
    if f.exists():
        try:
            return np.load(f)
        except (OSError, ValueError, EOFError):
            f.unlink(missing_ok=True)  # cut off or damaged: fetch it again
    try:
        h = np.clip(_model(SURFACE, bounds) - _model(TERRAIN, bounds), 0.0, 80.0)
    except rasterio.errors.RasterioError as e:
        raise ServiceError(f'no height model for {bounds}: {type(e).__name__}') from e
    buffer = io.BytesIO()
    np.save(buffer, h)
    save_bytes(f, buffer.getvalue())
    return h
