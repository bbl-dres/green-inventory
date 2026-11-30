"""What the aerial image, the height above ground and the public layers say about every
cell of surveyed ground — the input of the test of hypothesis 3 (docs/PLAN.md).

    python -m greeninv.profiles.features      # fetches and computes; a first run takes a while

The surveyed areas are cut into tiles of 100 m.  For each tile the image (10 cm), the
height above ground (0.5 m) and the habitat map are fetched with a margin, turned into
FEATURES per cell of 0.5 m, and the cells inside a surveyed area are kept with their
care profile.  Tiles are kept under cache/features, so a second run only reads them.

What is kept is valid for one survey and one way of computing the features: every file
carries a stamp of both (`stamp`), and a file with another stamp is computed again.  The
cells are numbered by their area's place in the survey, so a file from another survey
would silently describe other areas.
"""

from __future__ import annotations

import io
import zipfile
import zlib

import numpy as np
from rasterio import features as rio_features
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import box

from greeninv.core.config import CACHE, GROUND_LAYER, WOODY_LAYER, save_bytes, utf8_output
from greeninv.core.table import GROUND_GROUPS, WOODY_STATES, ground_group, woody_state
from greeninv.data.geoadmin import ServiceError, features_in_parcel
from greeninv.data.imagery import HEIGHT_CELL, IMAGE_CELL, aerial, height_above_ground
from greeninv.data.landcover import land_cover_in_parcel
from greeninv.data.layers import burn
from greeninv.data.survey import load_survey

TILE = 100.0  # m, edge of a tile
CELL = HEIGHT_CELL  # m, edge of a cell: that of the height models
MARGIN = 2.5  # m fetched around a tile, so that a cell at its edge has its surroundings
AROUND = 5  # cells: the surroundings of a cell are AROUND × AROUND cells, 2.5 m across
FAR = 50.0  # m: beyond this the distance to a building makes no difference
PX = round(CELL / IMAGE_CELL)  # pixels of the image along the edge of a cell
VERSION = 2  # of what is kept under cache/: raise it whenever FEATURES or the way they are computed change

# One value per cell.  The last two are classes, not quantities.
FEATURES = [
    'red', 'green', 'blue', 'brightness', 'greenness', 'colourfulness',  # means over the cell
    'roughness',  # how much the brightness varies inside the cell: smooth lawn against rough meadow
    'edges',  # mean strength of the edges inside the cell
    'brightness_around', 'brightness_spread', 'greenness_around', 'greenness_spread',  # within 2.5 m
    'height', 'height_highest', 'height_spread',  # above ground: the cell, and within 2.5 m
    'building_distance',  # m to the nearest building of the habitat map, at most FAR
    'ground_group', 'woody_state',  # numbers of table.GROUND_GROUPS and table.WOODY_STATES
]  # fmt: skip
CLASSES = ['ground_group', 'woody_state']
IMAGE_FEATURES = FEATURES[:12]
HEIGHT_FEATURES = FEATURES[12:15]
PUBLIC_FEATURES = FEATURES[15:]


def stamp(survey: dict) -> str:
    """What a kept file is valid for: this VERSION of the features and this survey — the
    number of its areas and a checksum of their outlines and profiles, in their order."""
    return f'v{VERSION}-{survey_stamp(survey)}'


def survey_stamp(survey: dict) -> str:
    """The survey alone: the number of its areas and a checksum of their outlines and
    profiles.  Whatever is kept by the number of an area — Jev's answers, too — holds
    for the survey with this stamp only."""
    if '_stamp' not in survey:
        check = 0
        for q in survey['polys']:
            check = zlib.crc32(q['geom'].wkb + int(q['profile']).to_bytes(2, 'little'), check)
        survey['_stamp'] = f'{len(survey["polys"])}-{check:08x}'
    return survey['_stamp']


def _kept(f, keys: tuple, survey: dict) -> dict | None:
    """The arrays of a kept file, or None where there is none, it cannot be read, or it
    was made for another survey or another version of the features."""
    if not f.exists():
        return None
    try:
        with np.load(f) as d:
            if 'stamp' in d and str(d['stamp']) == stamp(survey):
                return {k: d[k] for k in keys}
    except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
        pass
    return None


def _keep(f, arrays: dict, survey: dict) -> None:
    """Keep arrays under cache/ with the stamp of the survey: whole or not at all."""
    buffer = io.BytesIO()
    np.savez_compressed(buffer, stamp=np.array(stamp(survey)), **arrays)
    save_bytes(f, buffer.getvalue())


def survey_tiles(survey: dict) -> list[tuple]:
    """The south-west corners of the tiles that hold any surveyed area."""
    corners = set()
    for q in survey['polys']:
        minx, miny, maxx, maxy = q['geom'].bounds
        for e in np.arange(np.floor(minx / TILE) * TILE, maxx, TILE):
            for n in np.arange(np.floor(miny / TILE) * TILE, maxy, TILE):
                if q['geom'].intersects(box(e, n, e + TILE, n + TILE)):
                    corners.add((float(e), float(n)))
    return sorted(corners)


def _per_cell(pixels: np.ndarray, how) -> np.ndarray:
    """A value per cell from the PX × PX pixels of the image inside it."""
    rows, cols = pixels.shape[0] // PX, pixels.shape[1] // PX
    return how(pixels[: rows * PX, : cols * PX].reshape(rows, PX, cols, PX), axis=(1, 3))


def cell_features(
    rgb: np.ndarray, height: np.ndarray, ground: np.ndarray, woody: np.ndarray, distance: np.ndarray | None = None
) -> np.ndarray:
    """FEATURES for every cell: rows × columns × len(FEATURES).  `rgb` is the image at
    IMAGE_CELL (bytes), the others are on the cells: height above ground, number of the
    ground group, number of the woody state, and the distance to the nearest building
    in metres — where that is not given, it is taken to the buildings among the cells."""
    # Highest and lowest band per pixel, on the bytes: half the time of the same on three float bands.
    highest = np.maximum(np.maximum(rgb[..., 0], rgb[..., 1]), rgb[..., 2]).astype('float32')
    lowest = np.minimum(np.minimum(rgb[..., 0], rgb[..., 1]), rgb[..., 2]).astype('float32')
    rgb = rgb.astype('float32')
    r, g, b = (_per_cell(rgb[..., i], np.mean) for i in range(3))
    bright_px = rgb.mean(axis=2)
    brightness, greenness = (r + g + b) / 3, 2 * g - r - b
    edges_px = np.hypot(ndimage.sobel(bright_px, axis=0), ndimage.sobel(bright_px, axis=1))
    around = lambda a: ndimage.uniform_filter(a, AROUND, mode='nearest')  # the mean within 2.5 m
    spread = lambda a: np.sqrt(np.maximum(around(a * a) - around(a) ** 2, 0))  # the standard deviation there
    height = np.nan_to_num(height, nan=0.0)
    if distance is None:
        distance = _distance_to(ground == GROUND_GROUPS.index('building'))
    layers = [
        r, g, b, brightness, greenness, _per_cell(highest, np.mean) - _per_cell(lowest, np.mean),
        _per_cell(bright_px, np.std), _per_cell(edges_px, np.mean),
        around(brightness), spread(brightness), around(greenness), spread(greenness),
        height, ndimage.maximum_filter(height, AROUND, mode='nearest'), spread(height),
        np.minimum(distance, FAR), ground, woody,
    ]  # fmt: skip
    return np.stack([np.asarray(a, 'float32') for a in layers], axis=-1)


def _distance_to(buildings: np.ndarray) -> np.ndarray:
    """Metres from every cell to the nearest cell that is a building; FAR where there is none."""
    return ndimage.distance_transform_edt(~buildings) * CELL if buildings.any() else np.full(buildings.shape, FAR)


def building_distance(corner: tuple) -> np.ndarray:
    """Metres to the nearest building of the habitat map for the cells of a tile and its
    margin.  Buildings are looked for FAR beyond the tile: one that stands in the next
    tile counts like one in this."""
    e, n = corner
    side = round((TILE + 2 * FAR) / CELL)
    reach = box(e - FAR, n - FAR, e + TILE + FAR, n + TILE + FAR)
    buildings = burn(
        [
            (g['inside'], 1)
            for g in features_in_parcel(GROUND_LAYER, reach)
            if ground_group(g['props'].get('typoch_de')) == 'building'
        ],
        from_origin(e - FAR, n + TILE + FAR, CELL, CELL),
        (side, side),
    ).astype(bool)
    cut = round((FAR - MARGIN) / CELL)
    return _distance_to(buildings)[cut : side - cut, cut : side - cut]


def surveyed_areas(corner: tuple, survey: dict) -> np.ndarray:
    """The surveyed areas on the cells of a tile: per cell 1 + the number of the area in
    survey['polys'], 0 where nothing is surveyed.  Row 0 is the northern edge.  Where
    areas overlap the smaller one lies on top.  The cells `tile` keeps are those above 0,
    row by row."""
    e, n = corner
    side = round(TILE / CELL)
    transform, shape = from_origin(e, n + TILE, CELL, CELL), (side, side)
    near = sorted(
        survey['poly_index'].query(box(e, n, e + TILE, n + TILE)), key=lambda i: -survey['polys'][i]['geom'].area
    )
    shapes = [(survey['polys'][i]['geom'], int(i) + 1) for i in near if not survey['polys'][i]['geom'].is_empty]
    if not shapes:
        return np.zeros(shape, 'int32')
    # one pass, later shapes over earlier ones; int32, as there are more areas than a byte can number
    return rio_features.rasterize(shapes, out_shape=shape, transform=transform, fill=0, dtype='int32')


def tile(corner: tuple, survey: dict) -> dict:
    """The surveyed cells of one tile: their FEATURES (`x`), the number of their care
    profile in survey['profiles'] (`profile`) and the number of the surveyed area they
    lie in, in survey['polys'] (`area`).  Read from cache/features where it is there."""
    e, n = corner
    f = CACHE / 'features' / f'{e:.0f}_{n:.0f}.npz'
    kept = _kept(f, ('x', 'profile', 'area'), survey)
    if kept is not None:
        return kept
    bounds = (e - MARGIN, n - MARGIN, e + TILE + MARGIN, n + TILE + MARGIN)
    side = round((TILE + 2 * MARGIN) / CELL)
    transform, shape = from_origin(bounds[0], bounds[3], CELL, CELL), (side, side)
    here = box(*bounds)
    ground_features = features_in_parcel(GROUND_LAYER, here, fill_gaps=True)
    ground = burn(
        [(g['inside'], 1 + GROUND_GROUPS.index(ground_group(g['props'].get('typoch_de')))) for g in ground_features],
        transform,
        shape,
    )
    ground = np.where(ground == 0, GROUND_GROUPS.index('other'), ground.astype(int) - 1)
    woody_features = sorted(
        features_in_parcel(WOODY_LAYER, here),
        key=lambda w: WOODY_STATES.index(woody_state(w['props'].get('typoch_de'))),
    )
    woody = burn(
        [(w['inside'], WOODY_STATES.index(woody_state(w['props'].get('typoch_de')))) for w in woody_features],
        transform,
        shape,
    )
    x = cell_features(aerial(bounds), height_above_ground(bounds), ground, woody, building_distance(corner))

    edge = round(MARGIN / CELL)
    x = x[edge : side - edge, edge : side - edge]  # the tile without its margin
    area = surveyed_areas(corner, survey)
    kept = area > 0
    profile = np.array([q['profile'] for q in survey['polys']])[area[kept] - 1]
    out = {'x': x[kept], 'profile': profile.astype('int16'), 'area': (area[kept] - 1).astype('int32')}
    _keep(f, out, survey)
    return out


def _number(key) -> int:
    """A number for a public polygon that is the same in every tile and every run."""
    return zlib.crc32(repr(key).encode()) & 0x7FFFFFFF


def outlines(corner: tuple, survey: dict) -> dict:
    """For the surveyed cells of a tile, in the order `tile` keeps them: the number of
    the polygon of the habitat map (`habitat`) and of the official land cover
    (`land_cover`) each cell lies in; −1 where there is none — the land cover is not
    published for every canton.  A polygon has the same number in every tile it crosses.
    Read from cache/outlines where it is there."""
    e, n = corner
    f = CACHE / 'outlines' / f'{e:.0f}_{n:.0f}.npz'
    kept = _kept(f, ('habitat', 'land_cover'), survey)
    if kept is not None:
        return kept
    here = box(
        e - MARGIN, n - MARGIN, e + TILE + MARGIN, n + TILE + MARGIN
    )  # as in `tile`: the same requests, from the cache
    side = round(TILE / CELL)
    transform = from_origin(e, n + TILE, CELL, CELL)

    def numbers(shapes: list) -> np.ndarray:
        """Per cell of the tile the number of the polygon it lies in, −1 none."""
        shapes = [(g, v) for g, v in shapes if not g.is_empty]
        if not shapes:
            return np.full((side, side), -1, 'int32')
        return rio_features.rasterize(shapes, out_shape=(side, side), transform=transform, fill=-1, dtype='int32')

    habitat = numbers(
        [(g['inside'], _number(('habitat', g['id']))) for g in features_in_parcel(GROUND_LAYER, here, fill_gaps=True)]
    )
    try:
        land_cover = numbers(
            [(g['inside'], _number(('land cover', g['full'].wkb))) for g in land_cover_in_parcel(here)]
        )
    except ServiceError:
        land_cover = np.full((side, side), -1, 'int32')
    kept = surveyed_areas(corner, survey) > 0
    out = {'habitat': habitat[kept], 'land_cover': land_cover[kept]}
    _keep(f, out, survey)
    return out


def load_outlines(survey: dict, report=None, corners: list | None = None) -> dict:
    """`outlines` for every surveyed cell of the data set, in the order of `load`.  Pass
    the `corners` that `load` returned: a tile it had to leave out must be left out here
    too, or every cell after it would be set beside the wrong polygon."""
    corners = survey_tiles(survey) if corners is None else corners
    parts = []
    for k, corner in enumerate(corners, 1):
        parts.append(outlines(corner, survey))
        if report and k % 25 == 0:
            report(f'  outlines: {k} of {len(corners)} tiles')
    return {k: np.concatenate([p[k] for p in parts]) for k in ('habitat', 'land_cover')}


def load(survey: dict, report=None) -> dict:
    """Every surveyed cell of the data set: `x` (cells × FEATURES), `profile` and `area`
    as in `tile`.  Tiles that cannot be fetched are left out and counted in `failed`;
    `corners` lists the tiles that are in, in the order of their cells — what
    `load_outlines` and the pictures have to go by."""
    parts, kept = [], []
    corners = survey_tiles(survey)
    for k, corner in enumerate(corners, 1):
        try:
            parts.append(tile(corner, survey))
            kept.append(corner)
        except ServiceError as err:
            if report:
                report(f'  tile {corner} left out: {err}')
        if report and k % 25 == 0:
            report(f'  {k} of {len(corners)} tiles')
    return {
        'failed': len(corners) - len(kept),
        'tiles': len(corners),
        'corners': kept,
        **{k: np.concatenate([p[k] for p in parts]) for k in ('x', 'profile', 'area')},
    }


def main() -> None:
    utf8_output()
    survey = load_survey()
    d = load(survey, report=lambda s: print(s, flush=True))
    o = load_outlines(survey, report=lambda s: print(s, flush=True), corners=d['corners'])
    cells = len(d['profile'])
    print(f'{d["tiles"]} tiles, {d["failed"]} left out; {cells} surveyed cells = {cells * CELL * CELL / 1e4:.1f} ha, '
          f'in {len(np.unique(d["area"]))} of {len(survey["polys"])} surveyed areas')  # fmt: skip
    for name, numbers in o.items():
        print(
            f'{name}: {len(np.unique(numbers[numbers >= 0]))} polygons under {100 * (numbers >= 0).mean():.1f} % of the surveyed cells'
        )


if __name__ == '__main__':
    main()
