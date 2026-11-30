"""preview.jpg: the draft over the aerial image, with a legend below it.  The legend and the
font are also used by the pictures of hypothesis 3."""

from __future__ import annotations

import io
import math

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont
from rasterio import features as rio_features
from rasterio.transform import from_origin

from greeninv.core.config import (
    CACHE,
    IMAGE_LAYER,
    IMAGE_WMS,
    save_bytes,
)
from greeninv.core.table import (
    GROUND_GROUPS,
)
from greeninv.data.geoadmin import parts_of
from greeninv.data.layers import (
    public_trees,
)
from greeninv.use.estimate import GROUP_LABEL, Estimate, thousands

# The ground groups as they are drawn (red, green, blue).
GROUP_COLOUR = {
    'building': (150, 150, 150),
    'green_roof': (255, 80, 80),
    'sealed': (255, 255, 255),
    'garden': (255, 235, 0),
    'lawn': (120, 255, 0),
    'grassland': (190, 255, 120),
    'cropland': (240, 200, 120),
    'forest': (0, 150, 60),
    'shrub_herb': (170, 110, 60),
    'water': (0, 140, 255),
    'river': (0, 70, 200),
    'other': (200, 200, 255),
}
SHRUB_COLOUR = (255, 140, 0)  # shrubs of the tree and shrub layer
TREE_COLOUR = (0, 255, 220)
PARCEL_COLOUR = (255, 0, 160)
RIGHT_COLOUR = (255, 40, 40)  # outline of ground under a building right
FARM_COLOUR = (150, 90, 20)  # outline of ground a farm declares
FILL_OPACITY = 0.4  # of the polygon fills in the preview
PREVIEW = 'preview.jpg'
PREVIEW_SIDE = 1400  # pixels, longest side of the map in the preview …
IMAGE_RESOLUTION = 0.1  # … but no finer than the aerial image: m per pixel

_session = requests.Session()  # one connection for the previews of a run


# ── preview.jpg ─────────────────────────────────────────────────────────────
def _font(size: int = 13):
    """A font with umlauts where the system has one; otherwise the built-in font and
    labels written without them."""
    for name in ('segoeui.ttf', 'arial.ttf', 'DejaVuSans.ttf', 'LiberationSans-Regular.ttf'):
        try:
            return ImageFont.truetype(name, size), (lambda s: s)
        except OSError:
            continue
    table = str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue', '©': '(c)'})
    return ImageFont.load_default(), (lambda s: s.translate(table))


def aerial_image(bounds, width: int, height: int) -> Image.Image:
    """The current SWISSIMAGE mosaic for a rectangle in LV95 (minx, miny, maxx, maxy),
    from swisstopo's WMS; width and height in pixels.  Kept under cache/preview: a second
    run of the same parcel draws its preview without the network."""
    f = CACHE / 'preview' / ('_'.join(f'{v:.1f}' for v in bounds) + f'_{width}x{height}.jpg')
    data = f.read_bytes() if f.exists() else None
    if data is None:
        r = _session.get(
            IMAGE_WMS,
            timeout=(10, 120),
            params={
                'SERVICE': 'WMS',
                'VERSION': '1.1.1',
                'REQUEST': 'GetMap',
                'LAYERS': IMAGE_LAYER,
                'STYLES': '',
                'SRS': 'EPSG:2056',
                'BBOX': ','.join(f'{v}' for v in bounds),
                'WIDTH': width,
                'HEIGHT': height,
                'FORMAT': 'image/jpeg',
            },
        )
        r.raise_for_status()
        data = r.content
    try:
        img = Image.open(io.BytesIO(data)).convert('RGBA')  # reads all of it: a cut-off file fails here
    except (OSError, ValueError):
        f.unlink(missing_ok=True)
        raise
    if not f.exists():
        save_bytes(f, data)
    return img if img.size == (width, height) else img.resize((width, height))


def preview(e: Estimate) -> Image.Image:
    """The public polygons of the parcel, filled, over the aerial image, with a legend."""
    geom, ground = e.parcel['geometry'], e.ground
    shrubs = [f for f in e.woody if f['state'] == 'shrub']
    trees = public_trees(e.woody, geom)
    minx, miny, maxx, maxy = geom.bounds
    pad = max(8.0, 0.06 * max(maxx - minx, maxy - miny))  # m, margin around the parcel
    minx, miny, maxx, maxy = minx - pad, miny - pad, maxx + pad, maxy + pad
    res = max(IMAGE_RESOLUTION, max(maxx - minx, maxy - miny) / PREVIEW_SIDE)  # m per pixel
    w, h = round((maxx - minx) / res), round((maxy - miny) / res)
    photo = aerial_image((minx, miny, maxx, maxy), w, h)

    # The overlay is drawn at twice the size and scaled down, for smooth edges.
    S = 2
    alpha = round(255 * FILL_OPACITY)
    # Fills: rasterised, so that holes stay holes.  Shrubs lie over the ground.
    # Cell values: 0 nothing, 1 … 12 the ground groups, 13 a shrub; the palette gives each its RGBA.
    SHRUB = len(GROUND_GROUPS) + 1
    palette = np.zeros((SHRUB + 1, 4), 'uint8')
    for i, g in enumerate(GROUND_GROUPS):
        palette[1 + i] = (*GROUP_COLOUR[g], alpha)
    palette[SHRUB] = (*SHRUB_COLOUR, alpha)
    shapes = [(f['inside'], 1 + GROUND_GROUPS.index(f['group'])) for f in ground] + [
        (f['inside'], SHRUB) for f in shrubs
    ]
    cells = (
        rio_features.rasterize(
            shapes, out_shape=(h * S, w * S), transform=from_origin(minx, maxy, res / S, res / S), fill=0, dtype='uint8'
        )
        if shapes
        else np.zeros((h * S, w * S), 'uint8')
    )
    over = Image.fromarray(palette[cells])
    d = ImageDraw.Draw(over)
    px = lambda c: ((c[0] - minx) / res * S, (maxy - c[1]) / res * S)  # LV95 → pixel of the overlay

    def outline(g, colour, width):
        for poly in parts_of(g):
            for ring in [poly.exterior, *poly.interiors]:
                d.line([px(c) for c in ring.coords], fill=(*colour, 255), width=width, joint='curve')

    for f in ground:
        outline(f['inside'], GROUP_COLOUR[f['group']], 3)
    for f in shrubs:
        outline(f['inside'], SHRUB_COLOUR, 2)
    for f in trees:  # a circle of the crown's area
        x, y = px(f['full'].representative_point().coords[0])
        rad = max(3.0, math.sqrt(float(f['props'].get('crown_area') or 12) / math.pi) / res) * S
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(*TREE_COLOUR, alpha), outline=(0, 60, 50, 255), width=5)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=(*TREE_COLOUR, 255), width=3)
    for g in e.farm:
        outline(g, FARM_COLOUR, 5)
    for g in e.rights:
        outline(g, RIGHT_COLOUR, 5)
    outline(geom, (0, 0, 0), 10)
    outline(geom, PARCEL_COLOUR, 6)

    img = Image.alpha_composite(photo, over.resize((w, h), Image.LANCZOS)).convert('RGB')
    present = {f['group'] for f in ground}
    items = [('fill', GROUP_COLOUR[g], GROUP_LABEL[g]) for g in GROUND_GROUPS if g in present]
    items += [('fill', SHRUB_COLOUR, 'Gebüsch')] if shrubs else []
    items += [('tree', TREE_COLOUR, 'Baum')] if trees else []
    items += [('line', FARM_COLOUR, 'von Betrieb deklariert')] if e.farm else []
    items += [('line', RIGHT_COLOUR, 'Baurecht')] if e.rights else []
    items += [('line', PARCEL_COLOUR, 'Grundstück')]
    caption = (
        f'{e.parcel["egrid"]} · {e.parcel["municipality"]} {e.parcel["number"]} · {thousands(geom.area)} m² · '
        'Luftbild © swisstopo · Lebensraumkarte WSL / BAFU'
    )
    # The colours show the input, in the words of the habitat map: say so above them.
    title = 'Eingangsdaten: Klassen der Lebensraumkarte · keine Klassen des BBL-Standards'
    return _with_legend(img, items, caption, title)


def _wrapped(text: str, font, width: float, measure) -> list[str]:
    """`text` in lines no wider than `width` pixels, broken at its « · » separators."""
    lines, line = [], ''
    for part in text.split(' · '):
        longer = f'{line} · {part}' if line else part
        if line and measure.textlength(longer, font=font) > width:
            lines.append(line)
            line = part
        else:
            line = longer
    return lines + [line]


def _with_legend(img: Image.Image, items: list, caption: str, title: str = '', zoom: float = 1.0) -> Image.Image:
    """The image with a strip below it: a title, the swatches (wrapping where the image
    is narrow) and a caption (wrapping too).  Below the map, so it never hides the
    parcel.  `items` are (kind, colour, label) with kind 'fill', 'tree' or 'line'.
    `zoom` enlarges the writing and the swatches, for an image drawn larger."""
    font, plain = _font(round(13 * zoom))
    small, _ = _font(round(11 * zoom))
    pad, row, sw, gap, small_row = (round(v * zoom) for v in (10, 20, 14, 16, 14))
    measure = ImageDraw.Draw(img)
    titles = _wrapped(plain(title), small, img.width - 2 * pad, measure) if title else []
    top = 6 + small_row * len(titles)
    pos, x, y = [], pad, top + 3
    for _, _, label in items:
        width = sw + 6 + measure.textlength(plain(label), font=font) + gap
        if x + width > img.width - pad and x > pad:
            x, y = pad, y + row
        pos.append((x, y))
        x += width
    captions = _wrapped(plain(caption), small, img.width - 2 * pad, measure)
    below = y + row + 2  # where the caption starts
    strip = below + small_row * len(captions) + 5
    out = Image.new('RGB', (img.width, img.height + strip), (255, 255, 255))
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    for n, line in enumerate(titles):
        d.text((pad, img.height + 5 + small_row * n), line, font=small, fill=(40, 40, 40))
    for (kind, colour, label), (x, y) in zip(items, pos):
        y += img.height
        if kind == 'fill':
            d.rectangle([x, y, x + sw, y + sw], fill=colour, outline=(110, 110, 110))
        elif kind == 'tree':
            d.ellipse([x, y, x + sw, y + sw], fill=colour, outline=(0, 60, 50))
        else:
            d.line([x, y + sw // 2, x + sw, y + sw // 2], fill=colour, width=3)
        d.text((x + sw + 6, y - 3), plain(label), font=font, fill=(40, 40, 40))
    for n, line in enumerate(captions):
        d.text((pad, img.height + below + small_row * n), line, font=small, fill=(110, 110, 110))
    return out
