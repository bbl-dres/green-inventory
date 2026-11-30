"""Pictures of the test of hypothesis 3, for docs/RESULTS-3.md: parcel by parcel, the
surveyed care profiles — the benchmark — beside what each method made of the same ground.

    python -m greeninv.profiles.figures     # after profiles/evaluate.py; writes docs/images/profiles-<EGRID>.jpg

Eight panels per parcel: the aerial image; the benchmark; then six methods, each named
by its model and by where its polygons come from — the table and the forest on the
surveyed outlines, the forest on the polygons of the habitat map and of the official
land cover, the forest cell by cell without polygons, and Jev on the surveyed outlines
(profiles/evaluate_jev.py).  The same profile has the same colour in every panel.  The parcel is drawn on top of each, with its EGRID at the point inside
it that lies farthest from its edge.
"""

from __future__ import annotations

import colorsys
import io
import json
import sys

import numpy as np
from PIL import Image, ImageDraw
from rasterio.transform import from_origin
from shapely.ops import polylabel

from greeninv.core.config import CACHE, MODEL, ROOT, save_bytes, utf8_output
from greeninv.core.table import CATEGORIES
from greeninv.data.geoadmin import parcel_by_egrid, parts_of
from greeninv.data.imagery import aerial
from greeninv.data.layers import burn
from greeninv.data.survey import load_survey
from greeninv.profiles import features as pf
from greeninv.use.preview import PARCEL_COLOUR, _font, _with_legend

PARCELS = 9  # pictures drawn: spread evenly from the best to the worst parcel
ZOOM = 1.6  # how much larger than a screen needs: the pictures are opened and zoomed into
PANEL = round(440 * ZOOM)  # pixels, longest side of a panel
MARGIN = 5.0  # m shown around the parcel
LARGEST = 220.0  # m: a wider parcel does not fit a legible panel
SMALLEST = 1500.0  # m² surveyed: below this a parcel says little
OPACITY = 0.72  # of the profile colours over the aerial image
IN_LEGEND = 16  # profiles named in the legend, by area
BENCHMARK_COLOUR = (255, 200, 0)  # of the label and the frame of the benchmark panel
SURVEY = 'Nateco'  # who surveyed the inventory for the BBL: the name its readers know the benchmark by
# One hue per category (0 … 1); the profiles of a category differ in lightness.
HUE = {'Rasen': 0.24, 'Wiesen': 0.16, 'Rabatten': 0.88, 'Hecken': 0.50, 'Gehölzflächen': 0.36,
       'Beläge': 0.08, 'Spezielle Bepflanzungsformen': 0.0, 'Wasserflächen': 0.60, 'Anderes': 0.75}  # fmt: skip


def palette(profiles: list) -> np.ndarray:
    """A colour (red, green, blue) per care profile: the hue of its category, lighter or
    darker by its place among the profiles of that category.  Paving is greyish."""
    colours = np.zeros((len(profiles), 3), 'uint8')
    for cat in CATEGORIES:
        members = [i for i, (_, c) in enumerate(profiles) if c == cat]
        for k, i in enumerate(members):
            light = 0.78 - 0.5 * k / max(1, len(members) - 1) if len(members) > 1 else 0.55
            saturation = 0.35 if cat == 'Beläge' else 0.85
            colours[i] = [round(255 * v) for v in colorsys.hls_to_rgb(HUE[cat], light, saturation)]
    return colours


def offsets(survey: dict, corners: list) -> dict:
    """Where the cells of every tile start in the arrays of pf.load: {corner: (start, raster)},
    with the raster of surveyed areas of that tile (pf.surveyed_areas).  `corners` are the
    tiles pf.load returned, in its order: a tile it left out has no cells in the arrays."""
    out, start = {}, 0
    for corner in corners:
        raster = pf.surveyed_areas(corner, survey)
        out[corner] = (start, raster)
        start += int((raster > 0).sum())
    return out


def rasters(bounds: tuple, tiles: dict, per_cell: dict) -> tuple[np.ndarray, dict]:
    """On the cells of a rectangle: the surveyed area of every cell (1 + its number, 0
    none), and for every array of `per_cell` — one value per surveyed cell, in the order
    of pf.load — its values there (−1 where nothing is surveyed)."""
    minx, miny, maxx, maxy = bounds
    cols, rows = round((maxx - minx) / pf.CELL), round((maxy - miny) / pf.CELL)
    area = np.zeros((rows, cols), 'int32')
    out = {name: np.full((rows, cols), -1, 'int32') for name in per_cell}
    side = round(pf.TILE / pf.CELL)
    for (e, n), (start, raster) in tiles.items():
        if e >= maxx or e + pf.TILE <= minx or n >= maxy or n + pf.TILE <= miny:
            continue
        c0, r0 = (
            round((e - minx) / pf.CELL),
            round((maxy - (n + pf.TILE)) / pf.CELL),
        )  # the tile in the rectangle's cells
        rs, cs = slice(max(0, r0), min(rows, r0 + side)), slice(max(0, c0), min(cols, c0 + side))
        part = (slice(rs.start - r0, rs.stop - r0), slice(cs.start - c0, cs.stop - c0))
        area[rs, cs] = raster[part]
        stop = start + int((raster > 0).sum())
        for name, values in per_cell.items():
            cells = np.full(raster.shape, -1, 'int32')
            cells[raster > 0] = values[start:stop]
            out[name][rs, cs] = cells[part]
    return area, out


def jev_per_area(survey: dict) -> np.ndarray:
    """The profile Jev chose for every surveyed area, −1 where it was not asked — or
    where its answers were given for another version of the survey."""
    number = {name: i for i, (name, _) in enumerate(survey['profiles'])}
    said = np.full(len(survey['polys']), -1, int)
    made_for = CACHE / 'jev' / 'survey.txt'
    if made_for.exists() and made_for.read_text(encoding='utf-8').strip() != pf.survey_stamp(survey):
        return said
    for f in (CACHE / 'jev').glob('*.json'):
        said[int(f.stem)] = number[json.loads(f.read_text(encoding='utf-8'))['answers']['profile']['choice']]
    return said


def draw_parcel(img: Image.Image, geom, bounds: tuple, egrid: str) -> None:
    """The parcel on top of a panel: a thick border, and its EGRID in black on white at
    the pole of inaccessibility — the point inside the parcel farthest from its edge,
    which lies well inside it whatever its shape."""
    d = ImageDraw.Draw(img)
    scale = img.width / (bounds[2] - bounds[0])
    px = lambda c: ((c[0] - bounds[0]) * scale, (bounds[3] - c[1]) * scale)
    for poly in parts_of(geom):
        for ring in [poly.exterior, *poly.interiors]:
            pts = [px(c) for c in ring.coords]
            d.line(pts, fill=(0, 0, 0), width=px_of(9), joint='curve')
            d.line(pts, fill=PARCEL_COLOUR, width=px_of(5), joint='curve')
    largest = max(parts_of(geom), key=lambda p: p.area)
    x, y = px(polylabel(largest, tolerance=0.5).coords[0])
    font, _ = _font(px_of(15))
    w = d.textlength(egrid, font=font)
    box = [x - w / 2 - px_of(7), y - px_of(12), x + w / 2 + px_of(7), y + px_of(12)]
    d.rectangle(box, fill=(255, 255, 255), outline=(0, 0, 0), width=px_of(2))
    d.text((x - w / 2, y - px_of(9)), egrid, font=font, fill=(0, 0, 0))


def px_of(v: float) -> int:
    """A size given for a panel of 440 pixels, in the pixels of this drawing."""
    return round(v * ZOOM)


def panel(photo: Image.Image, profile: np.ndarray | None, colours: np.ndarray, grey: bool = True) -> Image.Image:
    """The aerial image with the cells of `profile` (−1: none) in their colours.  The
    image is drawn in grey beneath them, so that every colour in a panel is a care
    profile and none is a roof or a lawn of the photograph."""
    out = (photo.convert('L') if grey else photo).convert('RGBA')
    if profile is not None:
        rgba = np.zeros((*profile.shape, 4), 'uint8')
        rgba[profile >= 0, :3] = colours[profile[profile >= 0]]
        rgba[profile >= 0, 3] = round(255 * OPACITY)
        out = Image.alpha_composite(out, Image.fromarray(rgba).resize(photo.size, Image.NEAREST))
    return out.convert('RGB')


def label_panel(img: Image.Image, label: tuple, benchmark: bool = False) -> None:
    """The label of a panel in its top left corner, two lines: what the panel shows, and
    how it was made with the share that is correct.  Drawn last, over everything else.
    The benchmark panel has its label and a frame in BENCHMARK_COLOUR."""
    d = ImageDraw.Draw(img)
    bold, plain = _font(px_of(15))
    small, _ = _font(px_of(13))
    lines = [plain(line) for line in label]
    width = max(d.textlength(lines[0], font=bold), d.textlength(lines[1], font=small))
    if benchmark:
        d.rectangle([0, 0, img.width - 1, img.height - 1], outline=BENCHMARK_COLOUR, width=px_of(7))
    d.rectangle([0, 0, width + px_of(16), px_of(46)], fill=BENCHMARK_COLOUR if benchmark else (0, 0, 0))
    ink = (0, 0, 0) if benchmark else (255, 255, 255)
    d.text((px_of(8), px_of(4)), lines[0], font=bold, fill=ink)
    d.text((px_of(8), px_of(25)), lines[1], font=small, fill=ink)


def figure(egrid: str, geom, survey: dict, tiles: dict, said: dict, colours: np.ndarray) -> tuple[Image.Image, dict]:
    """The eight panels of one parcel with a legend, and its figures."""
    polys, profiles = survey['polys'], survey['profiles']
    truth = np.array([q['profile'] for q in polys])
    b = geom.bounds
    snap = lambda v, up: float((np.ceil(v / pf.CELL) if up else np.floor(v / pf.CELL)) * pf.CELL)
    bounds = (
        snap(b[0] - MARGIN, False),
        snap(b[1] - MARGIN, False),
        snap(b[2] + MARGIN, True),
        snap(b[3] + MARGIN, True),
    )
    area, cells = rasters(
        bounds, tiles, {k: said[k] for k in ('per_cell', 'per_cell_habitat', 'per_cell_land_cover') if k in said}
    )
    of_area = lambda per_area: np.where(
        area > 0, per_area[np.maximum(area, 1) - 1], -1
    )  # one profile for a whole surveyed area
    surveyed = of_area(truth)
    inside = burn([(geom, 1)], from_origin(bounds[0], bounds[3], pf.CELL, pf.CELL), area.shape).astype(bool)
    on = (area > 0) & inside  # the surveyed cells of this parcel: what the shares are taken over

    def correct(guess: np.ndarray | None) -> float | None:
        """The share of the parcel's surveyed cells given their right profile; None where
        the method has nothing to say on this parcel."""
        if guess is None or not (guess[on] >= 0).any():
            return None
        return float((guess[on] == surveyed[on]).mean())

    # What each method made of the ground: its key, the model, the source of its polygons, the profile per cell.
    survey_polygons = f'{SURVEY} (outline given)'
    methods = [
        ('table', 'table, no model', survey_polygons, of_area(said['table_per_area'])),
        ('forest', 'random forest', survey_polygons, of_area(said['per_area'])),
        ('habitat', 'random forest', 'habitat map (BAFU Lebensräume)', cells.get('per_cell_habitat')),
        ('land_cover', 'random forest', 'land cover (AV Bodenbedeckung)', cells.get('per_cell_land_cover')),
        ('cells', 'random forest', 'none, every cell of 0.5 m on its own', cells.get('per_cell')),
        ('jev', 'Jev, a vision-language model', survey_polygons, of_area(said['jev'])),
    ]
    info = {'egrid': egrid, 'm2': float(on.sum() * pf.CELL**2), **{key: correct(guess) for key, _, _, guess in methods}}
    scale = PANEL / max(area.shape)
    size = (round(area.shape[1] * scale), round(area.shape[0] * scale))
    photo = Image.fromarray(aerial(bounds)).resize(size, Image.LANCZOS)
    pc = lambda v: 'nothing here' if v is None else f'{100 * v:.0f} % correct'
    panels = [
        (None, ('AERIAL IMAGE', 'SWISSIMAGE, 10 cm · in colour here, grey beneath the profiles'), False),
        (surveyed, (f'BENCHMARK · {SURVEY}', f'Polygons: {SURVEY} · profiles as recorded'), True),
    ] + [(guess if info[key] is not None else None, (f'METHOD · {model}', f'Polygons: {source} · {pc(info[key])}'), False)
         for key, model, source, guess in methods]  # fmt: skip
    gap, across = px_of(6), 4
    down = -(-len(panels) // across)
    sheet = Image.new(
        'RGB', (across * size[0] + (across - 1) * gap, down * size[1] + (down - 1) * gap), (255, 255, 255)
    )
    for k, (profile, label, benchmark) in enumerate(panels):
        img = panel(photo, profile, colours, grey=k > 0)  # the first panel is the photograph itself
        draw_parcel(img, geom, bounds, egrid)  # on top of the colours …
        label_panel(img, label, benchmark)  # … and the label of the panel over everything
        sheet.paste(img, ((k % across) * (size[0] + gap), (k // across) * (size[1] + gap)))
    # The legend: the profiles that cover most cells in the coloured panels.
    shown = np.concatenate(
        [surveyed[on]] + [guess[on][guess[on] >= 0] for _, _, _, guess in methods if guess is not None]
    )
    most = np.argsort(-np.bincount(shown, minlength=len(profiles)))[:IN_LEGEND]
    items = [('fill', tuple(int(v) for v in colours[i]), profiles[i][0]) for i in most if (shown == i).any()]
    items.append(('line', PARCEL_COLOUR, 'Grundstück'))
    caption = (f'{egrid} · {info["m2"]:,.0f} m² surveyed on the parcel · % correct: share of that ground given the profile of the benchmark · '
               f'cells of {pf.CELL} m · Luftbild © swisstopo').replace(',', ' ')  # fmt: skip
    title = (
        'Care profiles of the BBL standard · one hue per category, lighter and darker for its profiles · '
        f'the benchmark is the survey by {SURVEY}'
    )
    return _with_legend(sheet, items, caption, title, zoom=ZOOM), info


def main() -> None:
    utf8_output()
    survey = load_survey()
    polys, profiles = survey['polys'], survey['profiles']
    stored = CACHE / 'profile_predictions.npz'
    said = dict(np.load(stored)) if stored.exists() else {}
    if str(said.get('stamp')) != pf.stamp(survey):
        # the arrays are in the order of this survey's cells: one made for another would colour other ground
        sys.exit('no predictions for this survey and these features: run  python -m greeninv.profiles.evaluate  first')
    truth, size = np.array([q['profile'] for q in polys]), np.array([q['geom'].area for q in polys])
    said['jev'] = jev_per_area(survey)
    # The surveyed federal parcels that fit a panel, by the share of their area the forest got right.
    fid_of = {p['egrid']: p['fid'] for p in survey['parcels'] if p.get('egrid')}
    parcel = np.array([q['parcel'] if q['parcel'] is not None else -1 for q in polys])
    fits = []
    for r in json.loads((MODEL / 'crosstabs.json').read_text(encoding='utf-8'))['parcels']:
        geom = parcel_by_egrid(r['egrid'])['geometry']
        mine = parcel == fid_of.get(r['egrid'], -2)
        b = geom.bounds
        if mine.any() and max(b[2] - b[0], b[3] - b[1]) <= LARGEST and size[mine].sum() >= SMALLEST:
            fits.append(
                (
                    float(size[mine & (said['per_area'] == truth)].sum() / size[mine].sum()),
                    r['egrid'],
                    r['municipality'],
                    geom,
                )
            )
    fits.sort(key=lambda f: -f[0])
    chosen = [fits[round(k * (len(fits) - 1) / (PARCELS - 1))] for k in range(PARCELS)]
    tiles, colours = offsets(survey, pf.load(survey)['corners']), palette(profiles)
    out = ROOT / 'docs' / 'images'
    pc = lambda v: '–' if v is None else f'{100 * v:.0f} %'
    print(
        f'{len(fits)} surveyed federal parcels fit a panel; {PARCELS} drawn, from the best to the worst by the forest with the outline given'
    )
    print(
        '| Parcel | Municipality | Surveyed | Table | Forest, survey polygons | Forest, habitat-map polygons | Forest, land-cover polygons | Forest, cell by cell | Jev, survey polygons |'
    )
    print('|---|---|---:|---:|---:|---:|---:|---:|---:|')
    drawn = {}
    for _, egrid, municipality, geom in chosen:
        img, info = figure(egrid, geom, survey, tiles, said, colours)
        buffer = io.BytesIO()
        img.save(buffer, 'JPEG', quality=82, subsampling=0, optimize=True)
        drawn[f'profiles-{egrid}.jpg'] = buffer.getvalue()
        print(f'| [`{egrid}`](images/profiles-{egrid}.jpg) | {municipality} | {info["m2"]:,.0f} m² | '.replace(',', ' ')
              + ' | '.join(pc(info[k]) for k in ('table', 'forest', 'habitat', 'land_cover', 'cells', 'jev')) + ' |')  # fmt: skip
    for old in out.glob('profiles-*.jpg'):  # all are drawn: now they replace the old ones
        if old.name not in drawn:
            old.unlink()
    for name, data in drawn.items():
        save_bytes(out / name, data)


if __name__ == '__main__':
    main()
