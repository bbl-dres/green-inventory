"""Client for the federal geodata API (api3.geo.admin.ch): a parcel by its EGRID or at a
point, the point of an address, and every feature of a layer that lies on a parcel.  All
geometry is LV95 (EPSG:2056), as shapely objects.

Answers are kept on disk under cache/api, one gzip file per request, and never expire:
delete the folder to fetch everything again.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import requests
from shapely.errors import GEOSException
from shapely.geometry import Polygon, box, shape
from shapely.ops import unary_union
from shapely.validation import make_valid

from config import (
    API,
    CACHE,
    MAX_EXTENT,
    MAX_GAP_PARTS,
    MAX_SPLITS,
    MAX_WAIT,
    MIN_GAP_M2,
    MIN_PART_M2,
    PAGE,
    PARCEL_LAYER,
    TILE,
    TRIES,
)

EGRID_RE = re.compile(r'^CH\d{12}$')


class ServiceError(RuntimeError):
    """The public service could not be reached, or answered with something unusable."""


class ParcelError(ValueError):
    """The request cannot be met for this parcel: no such EGRID, too large, no public data."""


# ── Requests and cache ──────────────────────────────────────────────────────
_session = requests.Session()


def _cache_file(url: str):
    """Where the answer to a request is kept: a file named by the hash of its URL."""
    return CACHE / 'api' / (hashlib.sha1(url.encode()).hexdigest() + '.json.gz')


def _wait(attempt: int, retry_after: str | None) -> float:
    """Seconds to wait before try number `attempt` + 1: what the server asks for in its
    Retry-After header, else 1, 2, 4 … s; never more than MAX_WAIT."""
    try:
        asked = float(retry_after)
    except (TypeError, ValueError):
        asked = 2.0 ** (attempt - 1)
    return min(MAX_WAIT, max(0.0, asked))


def get_json(url: str, tries: int = TRIES, key: str = 'results') -> dict:
    """GET a JSON answer that carries `key` ("results" for the federal API, "features"
    for a WFS); from the cache where it is there.

    A busy or failing service (HTTP 429, 5xx), a timeout and an unreadable answer are
    tried again, after a growing wait.  Any other status is the request's own fault and
    fails at once.  Raises ServiceError.
    """
    f = _cache_file(url)
    if f.exists():
        try:
            return json.loads(gzip.decompress(f.read_bytes()))
        except (OSError, EOFError, ValueError):  # truncated or damaged: fetch it again
            f.unlink(missing_ok=True)
    why, retry_after = '', None  # what went wrong at the last try, and what the server asked for
    for attempt in range(tries):
        if attempt:
            time.sleep(_wait(attempt, retry_after))
        retry_after = None
        try:
            r = _session.get(url, timeout=(10, 90))  # 10 s to connect, 90 s to answer
            if r.status_code != 200:
                why = f'HTTP {r.status_code}'
                if r.status_code != 429 and r.status_code < 500:
                    break  # a refused request stays refused
                retry_after = getattr(r, 'headers', {}).get('Retry-After')
                continue
            data = r.json()
            if not (isinstance(data, dict) and key in data):
                why = f'an answer without {key}'  # an error message with status 200: not kept
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_name(f'{f.name}.{os.getpid()}.{threading.get_ident()}.tmp')
            tmp.write_bytes(gzip.compress(json.dumps(data).encode()))
            os.replace(tmp, f)  # complete or absent, never half-written
            return data
        except (requests.RequestException, ValueError) as e:
            why = type(e).__name__
    raise ServiceError(f'no usable answer ({why}) from {url[:140]}… — is the network up?')


# ── Geometry ────────────────────────────────────────────────────────────────
def parts_of(g) -> list:
    """The polygons of a polygon or multipolygon."""
    return [g] if g.geom_type == 'Polygon' else list(getattr(g, 'geoms', []))


def polygonal(g):
    """The polygon parts of a geometry (repairs and intersections may return a mix)."""
    if g.is_empty or g.geom_type in ('Polygon', 'MultiPolygon'):
        return g
    if g.geom_type == 'GeometryCollection':
        found = [p for p in g.geoms if p.geom_type in ('Polygon', 'MultiPolygon')]
        return unary_union(found) if found else Polygon()
    return Polygon()


def repaired(g):
    """A valid polygon geometry, or an empty one where the outline cannot be repaired
    (some public polygons intersect themselves in ways GEOS refuses)."""
    if g.is_valid:
        return g
    for fix in (make_valid, lambda x: x.buffer(0)):
        try:
            v = polygonal(fix(g))
            if not v.is_empty:
                return v
        except GEOSException:
            continue
    return Polygon()


def part_inside(g, parcel_geom):
    """The polygon part of a geometry that lies on the parcel; None where that is
    nothing, a sliver under MIN_PART_M2, or where GEOS refuses the two shapes."""
    try:
        inside = polygonal(g.intersection(parcel_geom)) if g.intersects(parcel_geom) else Polygon()
    except GEOSException:
        return None
    return None if inside.is_empty or inside.area < MIN_PART_M2 else inside


# The API names the id and the attributes of a result differently from one kind of
# request and answer format to the next.
def _fid(result: dict):
    return result.get('featureId', result.get('id'))


def _props(result: dict) -> dict:
    return result.get('properties') or result.get('attributes') or {}


# ── Parcel ──────────────────────────────────────────────────────────────────
def parcel_by_egrid(egrid: str) -> dict:
    """A parcel of the official survey, as a dict with egrid, number, municipality,
    canton, bfs (number of the municipality), area_m2 and geometry.  Raises ParcelError
    where the EGRID is malformed or unknown, or the parcel longer than MAX_EXTENT."""
    if not EGRID_RE.match(egrid):
        raise ParcelError(f'not an EGRID (CH + 12 digits): {egrid}')
    d = get_json(
        f'{API}/api/MapServer/find?layer={PARCEL_LAYER}&searchText={egrid}&searchField=egris_egrid'
        '&returnGeometry=true&geometryFormat=geojson&sr=2056&contains=false'
    )
    hits = [r for r in d['results'] if r.get('geometry')]
    if not hits:
        raise ParcelError(f'no parcel with EGRID {egrid} in {PARCEL_LAYER}')
    geom = polygonal(unary_union([repaired(shape(r['geometry'])) for r in hits]))
    minx, miny, maxx, maxy = geom.bounds
    if max(maxx - minx, maxy - miny) > MAX_EXTENT:
        raise ParcelError(
            f'parcel {egrid} measures {maxx - minx:.0f} × {maxy - miny:.0f} m; '
            f'the tool accepts up to {MAX_EXTENT:.0f} m'
        )
    a = _props(hits[0])
    return {
        'egrid': egrid,
        'number': a.get('number'),
        'municipality': a.get('gemeindename'),
        'canton': a.get('kanton'),
        'bfs': a.get('bfs_nr'),
        'area_m2': geom.area,
        'geometry': geom,
    }


def egrid_at(x: float, y: float) -> str | None:
    """EGRID of the parcel at a point (LV95), or None where the survey has none.

    A point can lie in two objects: the piece of ground (Liegenschaft) and a right
    registered on it, such as a building right (Baurecht), each with its own EGRID.
    The ground is what the tool estimates, so it is preferred."""
    hits = [_props(h) for h in _identify_point(PARCEL_LAYER, x, y)]
    ground = [h for h in hits if h.get('realestate_type') == 'Liegenschaft']
    best = (ground or hits)[:1]
    return best[0].get('egris_egrid') if best else None


def address_point(address: str) -> tuple[float, float, str] | None:
    """Easting, northing (LV95) and the official spelling of an address, from the federal
    search service; None where it knows none.  The best hit is taken, whatever it is:
    compare the spelling it returns with the one asked for."""
    d = get_json(f'{API}/api/SearchServer?searchText={quote(address)}&type=locations&origins=address&sr=2056&limit=1')
    if not d['results']:
        return None
    a = d['results'][0]['attrs']
    east, north = max(a['x'], a['y']), min(a['x'], a['y'])  # the service calls the easting «y»
    return east, north, re.sub(r'<[^>]+>', '', a.get('label') or '').strip()


# ── Features of a layer on a parcel ─────────────────────────────────────────
def _tiles(geom):
    """Squares of at most TILE that cover the bounding box and touch the geometry."""
    minx, miny, maxx, maxy = geom.bounds
    nx = max(1, math.ceil((maxx - minx) / TILE))
    ny = max(1, math.ceil((maxy - miny) / TILE))
    dx, dy = (maxx - minx) / nx, (maxy - miny) / ny
    for i in range(nx):
        for j in range(ny):
            t = (minx + i * dx, miny + j * dy, minx + (i + 1) * dx, miny + (j + 1) * dy)
            if box(*t).intersects(geom):
                yield t


def _identify_tile(layer: str, tile, splits: int = 0) -> list[dict]:
    """Every feature of a layer that touches a square, each listed once.

    The service returns at most PAGE features per request.  Paging on with `offset` is
    not reliable — its order is not stable, so pages overlap and leave features out. A
    square that comes back full is therefore split into four, until every request is a
    single page: complete by construction.
    """
    env = ','.join(f'{v:.2f}' for v in tile)
    page = get_json(
        f'{API}/all/MapServer/identify?geometry={env}&geometryType=esriGeometryEnvelope'
        f'&layers=all:{layer}&sr=2056&tolerance=0&returnGeometry=true&geometryFormat=geojson'
        f'&mapExtent={env}&imageDisplay=1000,1000,96&lang=de&limit={PAGE}&offset=0'
    )['results']
    if len(page) < PAGE:
        return page
    if splits >= MAX_SPLITS:
        raise ServiceError(f'{PAGE} or more features of {layer} in a square of {tile[2] - tile[0]:.1f} m')
    x0, y0, x1, y1 = tile
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    out, seen = [], set()
    for quarter in ((x0, y0, xm, ym), (xm, y0, x1, ym), (x0, ym, xm, y1), (xm, ym, x1, y1)):
        for r in _identify_tile(layer, quarter, splits + 1):
            if _fid(r) is None or _fid(r) not in seen:  # a feature on the seam comes back from both sides
                seen.add(_fid(r))
                out.append(r)
    return out


def _identify_point(layer: str, x: float, y: float) -> list[dict]:
    """The features of a layer at a point, without their geometry."""
    env = f'{x - 20:.2f},{y - 20:.2f},{x + 20:.2f},{y + 20:.2f}'
    return get_json(
        f'{API}/all/MapServer/identify?geometry={x:.2f},{y:.2f}&geometryType=esriGeometryPoint'
        f'&layers=all:{layer}&sr=2056&tolerance=0&returnGeometry=false'
        f'&mapExtent={env}&imageDisplay=1000,1000,96&lang=de'
    )['results']


def features_in_parcel(layer: str, parcel_geom, fill_gaps: bool = False) -> list[dict]:
    """Every feature of a layer on the parcel, as dicts with
        id, props      as delivered
        full           its whole geometry
        inside         the part inside the parcel
        outline        False where the shape is the uncovered rest of the parcel (below)

    The service delivers the largest polygons — the road surface of a whole town, a
    river — without geometry.  For a layer that tiles the ground (`fill_gaps`), what
    they cover on the parcel is the part no other polygon covers: each such part is
    looked up at a point inside it and added with the attributes found there.
    """
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = list(pool.map(lambda t: _identify_tile(layer, t), list(_tiles(parcel_geom))))
    seen, out = set(), []
    for r in (r for page in pages for r in page):
        fid = _fid(r)
        if fid is not None:
            if fid in seen:
                continue
            seen.add(fid)
        if not r.get('geometry'):
            continue
        full = repaired(shape(r['geometry']))
        inside = part_inside(full, parcel_geom)
        if inside is None:
            continue
        out.append({'id': fid, 'props': _props(r), 'full': full, 'inside': inside, 'outline': True})
    if fill_gaps:
        out += _rest_features(layer, parcel_geom, out)
    return out


def _rest_features(layer: str, parcel_geom, feats: list[dict]) -> list[dict]:
    """The features that fill what `feats` leave uncovered on the parcel (see above)."""
    rest = parcel_geom
    if feats:
        try:
            rest = polygonal(parcel_geom.difference(unary_union([f['inside'] for f in feats])))
        except GEOSException:
            return []
    parts = sorted((p for p in parts_of(rest) if p.area >= MIN_GAP_M2), key=lambda p: -p.area)[:MAX_GAP_PARTS]
    outlined = {f['id'] for f in feats}

    def look_up(k_part):
        k, part = k_part
        pt = part.representative_point()
        # A hit that has an outline is a sliver between two polygons, not missing ground.
        hit = next((h for h in _identify_point(layer, pt.x, pt.y) if _fid(h) not in outlined), None)
        return hit and {
            'id': f'{_fid(hit)}/rest{k}',
            'props': _props(hit),
            'full': part,
            'inside': part,
            'outline': False,
        }

    with ThreadPoolExecutor(max_workers=4) as pool:
        return [f for f in pool.map(look_up, enumerate(parts)) if f]
