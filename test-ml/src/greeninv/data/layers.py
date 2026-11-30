"""The public layers of a parcel — habitat map, ground layer and trees and shrubs —
and the grid of public classes they are counted on.  See docs/PLAN.md.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
from rasterio import features
from rasterio.transform import from_origin

from greeninv.core.config import CELL, FARM_LAYER, GROUND_LAYER, PARCEL_LAYER, WOODY_LAYER
from greeninv.core.table import GROUND_GROUPS, WOODY_STATES, ground_group, woody_state
from greeninv.data.geoadmin import features_in_parcel


def public_layers(parcel_geom) -> tuple[list[dict], list[dict]]:
    """Ground features (each with its `group`) and tree and shrub features (each with
    its `state`) on the parcel; the other keys as in geoadmin.features_in_parcel."""
    ground = features_in_parcel(GROUND_LAYER, parcel_geom, fill_gaps=True)
    woody = features_in_parcel(WOODY_LAYER, parcel_geom)
    for f in ground:
        f['group'] = ground_group(f['props'].get('typoch_de'))
    for f in woody:
        f['state'] = woody_state(f['props'].get('typoch_de'))
    return ground, woody


def public_trees(woody: list[dict], parcel_geom) -> list[dict]:
    """Tree crowns of the public layer that stand on the parcel: crown centre inside."""
    return [f for f in woody if f['state'] == 'tree' and parcel_geom.contains(f['full'].representative_point())]


def declared_farm_land(parcel_geom) -> list:
    """The parts of the parcel a farm declares it works (one geometry per declared
    area, clipped to the parcel): ground a farmer looks after, not a gardener."""
    return [f['inside'] for f in features_in_parcel(FARM_LAYER, parcel_geom)]


def building_rights(parcel_geom, own_egrid: str | None = None) -> list:
    """The parts of the parcel under a registered building right (Baurecht): someone
    else's right to build there.  They are objects of the parcel layer with an EGRID of
    their own, lying on top of the parcel.  `own_egrid` is left out: where the object
    asked for is itself a building right, it is not a right on top of itself."""
    return [
        f['inside']
        for f in features_in_parcel(PARCEL_LAYER, parcel_geom)
        if str(f['props'].get('realestate_type')).startswith('SelbstRecht.Baurecht')
        and f['props'].get('egris_egrid') != own_egrid
    ]


class Grid(NamedTuple):
    """A parcel on the grid.  Row 0 is its northern edge, column 0 its western one."""

    cls: np.ndarray  # public class number per cell (table.public_class), 0 outside the parcel
    mask: np.ndarray  # True inside the parcel
    transform: object  # affine transform from a cell (column, row) to LV95 (easting, northing)
    shape: tuple  # (rows, columns)
    covered: float  # share of the parcel the ground layer covers, 0 … 1


def grid_for(geom):
    """Transform and shape (rows, columns) of a grid of CELL over the bounds of a geometry."""
    minx, miny, maxx, maxy = geom.bounds
    w = max(1, math.ceil((maxx - minx) / CELL))
    h = max(1, math.ceil((maxy - miny) / CELL))
    return from_origin(minx, maxy, CELL, CELL), (h, w)


def burn(shapes, transform, shape) -> np.ndarray:
    """Rasterise (geometry, value) pairs: a cell takes the value of the geometry its
    centre lies in; later pairs overwrite earlier ones; 0 where nothing lies."""
    shapes = [(g, int(v)) for g, v in shapes if g is not None and not g.is_empty]
    if not shapes:
        return np.zeros(shape, 'uint8')
    return features.rasterize(shapes, out_shape=shape, transform=transform, fill=0, dtype='uint8')


def smaller_on_top(feats: list[dict]) -> list[dict]:
    """Features in the order they are burned.  Where two polygons of the ground layer
    overlap, the smaller one counts — as with surveyed areas — and not whichever the
    service happened to return last: its order is not stable.  Ties go by id."""
    return sorted(feats, key=lambda f: (-f['inside'].area, str(f.get('id'))))


def on_grid(geoms: list, grid: Grid) -> np.ndarray:
    """True in the cells of the parcel that lie in any of the geometries."""
    return burn([(g, 1) for g in geoms], grid.transform, grid.shape).astype(bool) & grid.mask


def public_class_grid(parcel_geom, ground: list[dict], woody: list[dict]) -> Grid:
    """The parcel as a grid of public classes: ground group × (open | shrub | tree)."""
    tr, shape = grid_for(parcel_geom)
    mask = burn([(parcel_geom, 1)], tr, shape).astype(bool)
    # g: number of the ground group per cell, 1 …; w: index of the woody state, 0 = open
    g = burn([(f['inside'], 1 + GROUND_GROUPS.index(f['group'])) for f in smaller_on_top(ground)], tr, shape)
    covered = float((g[mask] > 0).mean()) if mask.any() else 0.0
    g[g == 0] = 1 + GROUND_GROUPS.index('other')  # ground no public polygon covers
    order = sorted(woody, key=lambda f: WOODY_STATES.index(f['state']))  # trees over shrubs
    w = burn([(f['inside'], WOODY_STATES.index(f['state'])) for f in order], tr, shape)
    cls = (g - 1) * len(WOODY_STATES) + w + 1  # as table.public_class; stays uint8: at most 36
    cls[~mask] = 0
    return Grid(cls, mask, tr, shape, covered)
