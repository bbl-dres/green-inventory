"""draft.geojson: the parcel and its public polygons with what a survey records on such ground
— outlines of the public layers, not surveyed polygons.  WGS 84."""

from __future__ import annotations

import shapely
from pyproj import Transformer
from shapely.errors import GEOSException
from shapely.geometry import MultiPolygon, mapping
from shapely.geometry.polygon import orient
from shapely.ops import transform as shp_transform
from shapely.ops import unary_union

from greeninv.core.table import (
    CATEGORIES,
    COLUMNS,
    KIND_OF_GROUP,
    public_class,
)
from greeninv.data.geoadmin import parts_of, polygonal, repaired
from greeninv.data.layers import (
    public_trees,
)
from greeninv.use.estimate import GROUP_LABEL, SOURCES, Estimate

DECLARED_SHARE = 0.5  # a ground polygon a farm declares at least this share of is not counted in the draft

_to_wgs84 = Transformer.from_crs(2056, 4326, always_xy=True).transform


# ── draft.geojson ───────────────────────────────────────────────────────────
def _geojson_geometry(geom) -> dict | None:
    """LV95 geometry as GeoJSON in WGS 84 (RFC 7946: outer rings counter-clockwise,
    seven decimals — about a centimetre).  A polygon is brought to that precision as a
    shape, not corner by corner: rounding each corner on its own makes thin parts cross
    themselves.  None where nothing is left of a sliver."""
    g = shp_transform(_to_wgs84, geom)
    if geom.geom_type in ('Polygon', 'MultiPolygon'):
        g = polygonal(shapely.set_precision(repaired(g), 1e-7))
        polys = [orient(p, 1.0) for p in parts_of(g) if not p.is_empty]
        if not polys:
            return None
        g = polys[0] if len(polys) == 1 else MultiPolygon(polys)

    def rounded(c):  # the numbers lie on the grid already: this only trims how they are written
        return [round(v, 7) for v in c] if isinstance(c[0], (int, float)) else [rounded(x) for x in c]

    m = mapping(g)
    return {'type': m['type'], 'coordinates': rounded(m['coordinates'])}


def _declared_share(inside, declared) -> float:
    """The share of a polygon that lies on ground a farm declares (`declared`: one geometry, or None)."""
    if declared is None or inside.area <= 0:
        return 0.0
    try:
        return float(inside.intersection(declared).area / inside.area)
    except GEOSException:
        return 0.0


def _profile_shares_of(e: Estimate, c: int) -> dict:
    """For public class number `c`: the share of its area a survey records as each care
    profile, where the ground is maintained — the profiles of at least 5 %."""
    if e.within is None:
        return {}
    shares = {name: e.shares[c, 1 + CATEGORIES.index(cat)] * e.within[c, p] for p, (name, cat) in enumerate(e.profiles)}
    return {name: round(float(v), 2) for name, v in sorted(shares.items(), key=lambda kv: -kv[1]) if v >= 0.05}


def draft_geojson(e: Estimate) -> dict:
    """The parcel and its public features.  These are the outlines of the public layers
    with the shares the survey records on such ground where it is maintained — not
    surveyed polygons."""
    parcel, summary = e.parcel, e.summary
    feats = [
        {
            'type': 'Feature',
            'geometry': _geojson_geometry(parcel['geometry']),
            'properties': {
                'kind': 'parcel',
                'egrid': parcel['egrid'],
                'number': parcel['number'],
                'municipality': parcel['municipality'],
                'area_m2': summary['parcel']['area_m2'],
            },
        }
    ]
    for kind, geoms in (('declared_farm_land', e.farm), ('building_right', e.rights)):
        for g in geoms:
            feats.append(
                {
                    'type': 'Feature',
                    'geometry': _geojson_geometry(g),
                    'properties': {'kind': kind, 'egrid': parcel['egrid'], 'area_m2': round(g.area, 1)},
                }
            )
    declared = unary_union(e.farm) if e.farm else None  # left out of the estimate, so not counted here either
    for f in e.ground:
        c = public_class(f['group']) - 1
        row = e.shares[c]
        top = int(row.argmax())
        on_farm = _declared_share(f['inside'], declared)
        feats.append(
            {
                'type': 'Feature',
                'geometry': _geojson_geometry(f['inside']),
                'properties': {
                    'kind': 'ground',
                    'egrid': parcel['egrid'],
                    'source_id': f['id'],
                    # In the words of the habitat map — the input, not classes of the BBL standard:
                    'habitat_type': f['props'].get('typoch_de'),
                    'habitat_map_group': GROUP_LABEL[f['group']],
                    'area_m2': round(f['inside'].area, 1),
                    # False: the service delivered this feature without geometry; the shape is
                    # the part of the parcel no other polygon covers.
                    'outline_from_service': f['outline'],
                    # Who is responsible: the kind of ground, and whether this estimate counts it as maintained.
                    # Ground a farm declares is never counted: a polygon mostly on such ground says so.
                    'responsibility': KIND_OF_GROUP[f['group']],
                    'declared_by_a_farm_share': round(on_farm, 2),
                    'counted_as_maintained': bool(e.in_scope[c]) and on_farm < DECLARED_SHARE,
                    # In the classes of the BBL standard: what the survey records on such ground
                    # where it is maintained.  One category only where that is at least half of it;
                    # `bbl_categories` and `bbl_profiles` give the shares of its area.
                    'likely': COLUMNS[top] if row[top] >= 0.5 else 'gemischt',
                    'likely_share': round(float(row[top]), 2),
                    'bbl_categories': {COLUMNS[i]: round(float(v), 2) for i, v in enumerate(row) if v >= 0.05},
                    'bbl_profiles': _profile_shares_of(e, c),
                },
            }
        )
    for f in e.woody:
        if f['state'] == 'shrub':
            feats.append(
                {
                    'type': 'Feature',
                    'geometry': _geojson_geometry(f['inside']),
                    'properties': {
                        'kind': 'shrub',
                        'egrid': parcel['egrid'],
                        'source_id': f['id'],
                        'area_m2': round(f['inside'].area, 1),
                        'max_height_m': _rounded(f['props'].get('max_hght')),
                    },
                }
            )
    for f in public_trees(e.woody, parcel['geometry']):
        feats.append(
            {
                'type': 'Feature',
                'geometry': _geojson_geometry(f['full'].representative_point()),
                'properties': {
                    'kind': 'tree',
                    'egrid': parcel['egrid'],
                    'source_id': f['id'],
                    'crown_area_m2': _rounded(f['props'].get('crown_area')),
                    'max_height_m': _rounded(f['props'].get('max_hght')),
                },
            }
        )
    feats = [f for f in feats if f['geometry'] is not None]  # a sliver below a centimetre has no shape in WGS 84
    return {
        'type': 'FeatureCollection',
        'metadata': {
            'status': 'draft from public layers, not surveyed',
            'vocabulary': 'Each ground polygon is an outline of the Habitat Map of Switzerland. habitat_type and '
            'habitat_map_group name it in the words of that map (the input). bbl_categories and bbl_profiles say '
            'which classes of the BBL standard a survey records on such ground, as shares of its area.',
            'sources': SOURCES,
        },
        'features': feats,
    }


def _rounded(v, digits: int = 1):
    """A number rounded; anything else (a missing attribute) as it is."""
    return round(float(v), digits) if isinstance(v, (int, float)) else v
