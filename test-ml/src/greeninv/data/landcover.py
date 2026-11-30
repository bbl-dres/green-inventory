"""The official survey's land cover (Amtliche Vermessung, Bodenbedeckung) on a parcel,
from the cantons' joint WFS at geodienste.ch.  Geometry in LV95.  Used by
evaluate/compare_bases.py only: the tool itself works on the habitat map.

Not every canton publishes it there: a parcel in such a canton gets no features.  The
service gives its features no ids, so duplicates are recognised by their geometry.
"""

from __future__ import annotations

from urllib.parse import urlencode

from shapely.geometry import shape

from greeninv.core.config import LAND_COVER_PAGE, LAND_COVER_TYPE, LAND_COVER_WFS
from greeninv.data.geoadmin import ServiceError, get_json, part_inside, repaired

MAX_PAGES = 50  # of LAND_COVER_PAGE surfaces: more in one rectangle is a service gone wrong, not a parcel


def _page(bounds, start: int) -> list[dict]:
    """One page of the surfaces that touch a rectangle (minx, miny, maxx, maxy)."""
    query = urlencode(
        {
            'SERVICE': 'WFS',
            'VERSION': '2.0.0',
            'REQUEST': 'GetFeature',
            'TYPENAMES': LAND_COVER_TYPE,
            'BBOX': ','.join(f'{v:.2f}' for v in bounds) + ',urn:ogc:def:crs:EPSG::2056',
            'SRSNAME': 'urn:ogc:def:crs:EPSG::2056',
            'OUTPUTFORMAT': 'application/json; subtype=geojson',
            'COUNT': LAND_COVER_PAGE,
            'STARTINDEX': start,
        }
    )
    return get_json(f'{LAND_COVER_WFS}?{query}', key='features')['features']


def land_cover_in_parcel(parcel_geom) -> list[dict]:
    """Every land-cover surface on the parcel, as dicts with
    art      the value of `Art` ('Gebaeude', 'Gartenanlage', 'uebrige_befestigte' …)
    props    the attributes as delivered
    full     its whole geometry
    inside   the part inside the parcel
    """
    feats = []
    for start in range(0, MAX_PAGES * LAND_COVER_PAGE, LAND_COVER_PAGE):
        page = _page(parcel_geom.bounds, start)
        feats += page
        if len(page) < LAND_COVER_PAGE:
            break
    else:  # a service that fills every page would otherwise be asked without end
        raise ServiceError(f'more than {MAX_PAGES * LAND_COVER_PAGE} land-cover surfaces in one rectangle')
    seen, out = set(), []
    for f in feats:
        if not f.get('geometry'):
            continue
        full = repaired(shape(f['geometry']))
        if full.is_empty or full.wkb in seen:
            continue
        seen.add(full.wkb)
        inside = part_inside(full, parcel_geom)
        if inside is None:
            continue
        props = f.get('properties') or {}
        out.append({'art': props.get('Art'), 'props': props, 'full': full, 'inside': inside})
    return out
