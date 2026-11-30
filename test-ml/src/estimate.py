"""Estimate what a field survey would record on a parcel, from public layers alone.
See docs/PLAN.md.

    python src/estimate.py CH838380456807
    python src/estimate.py CH838380456807 --no-preview

Reads the table and its evaluation from model/ (written by calibrate.py and
evaluate.py).  Needs the network for a parcel it has not seen before, and for the
preview.  Writes to out/<EGRID>/:
    estimate.json   m² per inventory category and number of trees, each with the error
                    measured on the surveyed Standorte
    draft.geojson   the parcel, its public polygons, shrubs and trees (WGS 84)
    preview.jpg     the same over the aerial image, with a legend
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
from rasterio import features as rio_features
from rasterio.transform import from_origin
from shapely.geometry import mapping
from shapely.geometry.polygon import orient
from shapely.ops import transform as shp_transform

from calibrate import build_model
from config import CELL, IMAGE_LAYER, IMAGE_WMS, MIN_COVERAGE, MODEL, OUT, utf8_output
from evaluate import leave_out_units
from geoadmin import ParcelError, ServiceError, parcel_by_egrid, parts_of
from layers import public_class_grid, public_layers, public_trees
from table import (CATEGORIES, COLUMNS, GROUND_GROUPS, NOT_RECORDED, WOODY_STATES, VocabularyError, check_vocabulary,
                   class_areas, public_class)

# The ground groups of table.py as they are named in the output, and drawn in the preview (RGB).
GROUP_LABEL = {'building': 'Gebäude', 'green_roof': 'Gründach', 'sealed': 'Versiegelt / Verkehr', 'garden': 'Garten',
               'lawn': 'Rasen', 'grassland': 'Grünland', 'cropland': 'Acker / Kulturen', 'forest': 'Wald',
               'shrub_herb': 'Gebüsch / Krautsaum', 'water': 'Stehendes Gewässer', 'river': 'Fliessgewässer', 'other': 'Übriges'}
GROUP_COLOUR = {'building': (150, 150, 150), 'green_roof': (255, 80, 80), 'sealed': (255, 255, 255), 'garden': (255, 235, 0),
                'lawn': (120, 255, 0), 'grassland': (190, 255, 120), 'cropland': (240, 200, 120), 'forest': (0, 150, 60),
                'shrub_herb': (170, 110, 60), 'water': (0, 140, 255), 'river': (0, 70, 200), 'other': (200, 200, 255)}
SHRUB_COLOUR = (255, 140, 0)        # shrubs of the tree and shrub layer
TREE_COLOUR = (0, 255, 220)
PARCEL_COLOUR = (255, 0, 160)
FILL_OPACITY = 0.4                  # of the polygon fills in the preview
PREVIEW = 'preview.jpg'
PREVIEW_SIDE = 1400                 # pixels, longest side of the map in the preview …
IMAGE_RESOLUTION = 0.1              # … but no finer than the aerial image: m per pixel
SOURCES = ['Parcel: Amtliche Vermessung (api3.geo.admin.ch, ch.swisstopo-vd.stand-oerebkataster)',
           'Habitats, trees and shrubs: Habitat Map of Switzerland v1.2, WSL / BAFU',
           'Aerial image: © swisstopo']
# Written into every estimate.json: how to read the keys of a figure.
READING = ('typical_error: sum of the absolute errors over the surveyed sum when each Standort is left out in turn '
           '— an area-weighted mean, not a bound. range: in half of the left-out Standorte the surveyed value '
           'lay in this range around such an estimate; range_80: in four fifths of them. '
           'reliable: passed the limits of docs/PLAN.md.')

_to_wgs84 = Transformer.from_crs(2056, 4326, always_xy=True).transform


class MissingModel(RuntimeError):
    """The learned table is not there."""


@dataclass
class Estimate:
    """The estimate of one parcel and what it was made from: all that the three files
    of out/<EGRID>/ are written from."""
    summary: dict           # what is written to estimate.json
    parcel: dict            # as from geoadmin.parcel_by_egrid
    ground: list            # features of the ground layer on the parcel (layers.public_layers)
    woody: list             # features of the tree and shrub layer on the parcel
    shares: np.ndarray      # the translation table: share of every column (10) per public class (36)


def thousands(v: float) -> str:
    """A whole number with a space between the thousands: 24517.2 → '24 517'."""
    return f'{v:,.0f}'.replace(',', ' ')


def load_model() -> tuple[dict, dict, dict]:
    """The translation table (model/translation.json), its evaluation (evaluation.json)
    and the records of the parcels it was learned on, by EGRID (crosstabs.json)."""
    f = MODEL / 'translation.json'
    if not f.exists():
        raise MissingModel('model/translation.json is missing: run  python src/calibrate.py  first')
    model = json.loads(f.read_text(encoding='utf-8'))
    check_vocabulary(model, 'model/translation.json')
    ev = MODEL / 'evaluation.json'
    evaluation = json.loads(ev.read_text(encoding='utf-8')) if ev.exists() else {'targets': {}, 'trees': {}}
    ct = MODEL / 'crosstabs.json'
    learned = {r['egrid']: r for r in json.loads(ct.read_text(encoding='utf-8'))['parcels']} if ct.exists() else {}
    return model, evaluation, learned


def _figure(value: float, measured: dict | None, digits: int = 1) -> dict:
    """An estimated figure with what the evaluation measured for it: `measured` is the
    entry of its target in evaluation.json.  READING explains the keys."""
    measured = measured or {}
    public, rng = measured.get('public') or {}, measured.get('range')
    return {'value': round(float(value), digits), 'typical_error': public.get('typical_error'),
            # where the surveyed value lay around such an estimate: middle half, and four fifths
            'range': [round(float(value) * rng['p25'], digits), round(float(value) * rng['p75'], digits)] if rng else None,
            'range_80': [round(float(value) * rng['p10'], digits), round(float(value) * rng['p90'], digits)] if rng else None,
            'reliable': bool(measured.get('passes'))}


def without_its_standort(egrid: str, learned: dict) -> dict:
    """The table as it would be had the Standort of this surveyed parcel not been
    surveyed: learned without its parcels, and without those of every Standort that
    shares a parcel with it — the same rule as in evaluate.py."""
    unit = next(u for u in leave_out_units(list(learned.values())) if any(r['egrid'] == egrid for r in u))
    left_out = {r['egrid'] for r in unit}
    return build_model([r for r in learned.values() if r['egrid'] not in left_out])


def estimate(egrid: str) -> Estimate:
    """Estimate one parcel.  Raises ParcelError (no such EGRID, too large, no public
    data), ServiceError (no usable answer), MissingModel or VocabularyError."""
    model, evaluation, learned = load_model()
    if egrid in learned:            # a surveyed parcel is estimated as if nobody had surveyed it
        model = {**without_its_standort(egrid, learned), 'created': model['created']}
    shares = np.array(model['shares'])
    parcel = parcel_by_egrid(egrid)
    geom = parcel['geometry']
    ground, woody = public_layers(geom)
    grid = public_class_grid(geom, ground, woody)
    if grid.covered < MIN_COVERAGE:
        raise ParcelError(f'the habitat map covers only {100 * grid.covered:.0f} % of parcel {egrid}: no estimate')

    areas = class_areas(grid.cls)                               # m² per public class
    est = areas @ shares                                        # m² per column of COLUMNS
    by_group = areas.reshape(len(GROUND_GROUPS), len(WOODY_STATES))     # the same: ground group × (open, shrub, tree)
    trees = public_trees(woody, geom)
    targets = evaluation['targets']                             # the measured errors, by category

    summary = {
        'egrid': egrid,
        'parcel': {'number': parcel['number'], 'municipality': parcel['municipality'], 'canton': parcel['canton'],
                   'area_m2': round(float(grid.mask.sum()) * CELL * CELL, 1)},
        'public_layers': {                                      # what the habitat map says about the parcel
            'ground_m2': {GROUP_LABEL[g]: round(float(by_group[i].sum()), 1) for i, g in enumerate(GROUND_GROUPS) if by_group[i].sum() > 0},
            'under_shrubs_m2': round(float(by_group[:, WOODY_STATES.index('shrub')].sum()), 1),
            'under_tree_crowns_m2': round(float(by_group[:, WOODY_STATES.index('tree')].sum()), 1),
            'trees': len(trees),
            'ground_layer_coverage': round(grid.covered, 4),
            'without_outline_m2': round(sum(f['inside'].area for f in ground if not f['outline']), 1),
        },
        'estimate': {                                           # what a survey would record
            'inventory_total_m2': _figure(est[1:].sum(), targets.get('Inventar gesamt')),
            'not_recorded_m2': round(float(est[0]), 1),
            'categories_m2': {c: _figure(est[1 + i], targets.get(c)) for i, c in enumerate(CATEGORIES)},
            'trees': _figure(len(trees) * (model['trees']['ratio'] or 0.0), evaluation['trees']),
        },
        'reading': READING,
        'model': {'created': model['created'], 'learned_on': model['learned_on']},
        'sources': SOURCES,
    }
    if egrid in learned:                                        # the survey itself is the better answer
        tab = np.array(learned[egrid]['crosstab']).sum(axis=0)
        summary['surveyed'] = {
            'note': 'This parcel is surveyed. The estimate was made with a table learned without its Standort, '
                    'so the two can be compared.',
            'inventory_total_m2': round(float(tab[1:].sum()), 1),
            'categories_m2': {c: round(float(tab[1 + i]), 1) for i, c in enumerate(CATEGORIES)},
            'trees': learned[egrid]['surveyed_trees']}
    return Estimate(summary, parcel, ground, woody, shares)


# ── draft.geojson ───────────────────────────────────────────────────────────
def _geojson_geometry(geom) -> dict:
    """LV95 geometry as GeoJSON in WGS 84 (RFC 7946: outer rings counter-clockwise,
    seven decimals — about a centimetre)."""
    if geom.geom_type in ('Polygon', 'MultiPolygon'):
        polys = [orient(p, 1.0) for p in parts_of(geom)]
        geom = polys[0] if len(polys) == 1 else type(geom)(polys)
    def rounded(c):
        return [round(v, 7) for v in c] if isinstance(c[0], (int, float)) else [rounded(x) for x in c]
    g = mapping(shp_transform(_to_wgs84, geom))
    return {'type': g['type'], 'coordinates': rounded(g['coordinates'])}


def draft_geojson(e: Estimate) -> dict:
    """The parcel and its public features.  These are the outlines of the public layers
    with the shares the survey records on such ground — not surveyed polygons."""
    parcel, summary = e.parcel, e.summary
    feats = [{'type': 'Feature', 'geometry': _geojson_geometry(parcel['geometry']),
              'properties': {'kind': 'parcel', 'egrid': parcel['egrid'], 'number': parcel['number'],
                             'municipality': parcel['municipality'], 'area_m2': summary['parcel']['area_m2']}}]
    for f in e.ground:
        row = e.shares[public_class(f['group']) - 1]
        top = int(row.argmax())
        feats.append({'type': 'Feature', 'geometry': _geojson_geometry(f['inside']), 'properties': {
            'kind': 'ground', 'egrid': parcel['egrid'], 'source_id': f['id'],
            'habitat_type': f['props'].get('typoch_de'), 'group': GROUP_LABEL[f['group']],
            'area_m2': round(f['inside'].area, 1),
            # False: the service delivered this feature without geometry; the shape is
            # the part of the parcel no other polygon covers.
            'outline_from_service': f['outline'],
            # One category only where the survey records it on at least half of such ground.
            'likely': COLUMNS[top] if row[top] >= 0.5 else 'gemischt', 'likely_share': round(float(row[top]), 2),
            'shares': {COLUMNS[i]: round(float(v), 2) for i, v in enumerate(row) if v >= 0.05}}})
    for f in e.woody:
        if f['state'] == 'shrub':
            feats.append({'type': 'Feature', 'geometry': _geojson_geometry(f['inside']), 'properties': {
                'kind': 'shrub', 'egrid': parcel['egrid'], 'source_id': f['id'], 'area_m2': round(f['inside'].area, 1),
                'max_height_m': _rounded(f['props'].get('max_hght'))}})
    for f in public_trees(e.woody, parcel['geometry']):
        feats.append({'type': 'Feature', 'geometry': _geojson_geometry(f['full'].representative_point()), 'properties': {
            'kind': 'tree', 'egrid': parcel['egrid'], 'source_id': f['id'],
            'crown_area_m2': _rounded(f['props'].get('crown_area')), 'max_height_m': _rounded(f['props'].get('max_hght'))}})
    return {'type': 'FeatureCollection', 'metadata': {'status': 'draft from public layers, not surveyed', 'sources': SOURCES},
            'features': feats}


def _rounded(v, digits: int = 1):
    """A number rounded; anything else (a missing attribute) as it is."""
    return round(float(v), digits) if isinstance(v, (int, float)) else v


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
    from swisstopo's WMS; width and height in pixels.  Not cached."""
    r = requests.get(IMAGE_WMS, timeout=(10, 120), params={
        'SERVICE': 'WMS', 'VERSION': '1.1.1', 'REQUEST': 'GetMap', 'LAYERS': IMAGE_LAYER, 'STYLES': '',
        'SRS': 'EPSG:2056', 'BBOX': ','.join(f'{v}' for v in bounds), 'WIDTH': width, 'HEIGHT': height, 'FORMAT': 'image/jpeg'})
    r.raise_for_status()
    img = Image.open(io.BytesIO(r.content)).convert('RGBA')
    return img if img.size == (width, height) else img.resize((width, height))


def preview(e: Estimate) -> Image.Image:
    """The public polygons of the parcel, filled, over the aerial image, with a legend."""
    geom, ground = e.parcel['geometry'], e.ground
    shrubs = [f for f in e.woody if f['state'] == 'shrub']
    trees = public_trees(e.woody, geom)
    minx, miny, maxx, maxy = geom.bounds
    pad = max(8.0, 0.06 * max(maxx - minx, maxy - miny))        # m, margin around the parcel
    minx, miny, maxx, maxy = minx - pad, miny - pad, maxx + pad, maxy + pad
    res = max(IMAGE_RESOLUTION, max(maxx - minx, maxy - miny) / PREVIEW_SIDE)        # m per pixel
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
    shapes = [(f['inside'], 1 + GROUND_GROUPS.index(f['group'])) for f in ground] + [(f['inside'], SHRUB) for f in shrubs]
    cells = (rio_features.rasterize(shapes, out_shape=(h * S, w * S), transform=from_origin(minx, maxy, res / S, res / S),
                                    fill=0, dtype='uint8') if shapes else np.zeros((h * S, w * S), 'uint8'))
    over = Image.fromarray(palette[cells])
    d = ImageDraw.Draw(over)
    px = lambda c: ((c[0] - minx) / res * S, (maxy - c[1]) / res * S)        # LV95 → pixel of the overlay

    def outline(g, colour, width):
        for poly in parts_of(g):
            for ring in [poly.exterior, *poly.interiors]:
                d.line([px(c) for c in ring.coords], fill=(*colour, 255), width=width, joint='curve')

    for f in ground:
        outline(f['inside'], GROUP_COLOUR[f['group']], 3)
    for f in shrubs:
        outline(f['inside'], SHRUB_COLOUR, 2)
    for f in trees:                                   # a circle of the crown's area
        x, y = px(f['full'].representative_point().coords[0])
        rad = max(3.0, math.sqrt(float(f['props'].get('crown_area') or 12) / math.pi) / res) * S
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(*TREE_COLOUR, alpha), outline=(0, 60, 50, 255), width=5)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=(*TREE_COLOUR, 255), width=3)
    outline(geom, (0, 0, 0), 10)
    outline(geom, PARCEL_COLOUR, 6)

    img = Image.alpha_composite(photo, over.resize((w, h), Image.LANCZOS)).convert('RGB')
    present = {f['group'] for f in ground}
    items = [('fill', GROUP_COLOUR[g], GROUP_LABEL[g]) for g in GROUND_GROUPS if g in present]
    items += [('fill', SHRUB_COLOUR, 'Gebüsch')] if shrubs else []
    items += [('tree', TREE_COLOUR, 'Baum')] if trees else []
    items += [('line', PARCEL_COLOUR, 'Grundstück')]
    caption = (f'{e.parcel["egrid"]} · {e.parcel["municipality"]} {e.parcel["number"]} · {thousands(geom.area)} m² · '
               'Luftbild © swisstopo · Lebensraumkarte WSL / BAFU')
    return _with_legend(img, items, caption)


def _with_legend(img: Image.Image, items: list, caption: str) -> Image.Image:
    """The image with a strip below it: one line of swatches (wrapping where the
    image is narrow) and a caption.  Below the map, so it never hides the parcel.
    `items` are (kind, colour, label) with kind 'fill', 'tree' or 'line'."""
    font, plain = _font(13)
    small, _ = _font(11)
    pad, row, sw, gap = 10, 20, 14, 16
    measure = ImageDraw.Draw(img)
    pos, x, y = [], pad, 7
    for _, _, label in items:
        width = sw + 6 + measure.textlength(plain(label), font=font) + gap
        if x + width > img.width - pad and x > pad:
            x, y = pad, y + row
        pos.append((x, y))
        x += width
    strip = y + row + 18
    out = Image.new('RGB', (img.width, img.height + strip), (255, 255, 255))
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    for (kind, colour, label), (x, y) in zip(items, pos):
        y += img.height
        if kind == 'fill':
            d.rectangle([x, y, x + sw, y + sw], fill=colour, outline=(110, 110, 110))
        elif kind == 'tree':
            d.ellipse([x, y, x + sw, y + sw], fill=colour, outline=(0, 60, 50))
        else:
            d.line([x, y + sw // 2, x + sw, y + sw // 2], fill=colour, width=3)
        d.text((x + sw + 6, y - 3), plain(label), font=font, fill=(40, 40, 40))
    d.text((pad, img.height + strip - 17), plain(caption), font=small, fill=(110, 110, 110))
    return out


# ── Files and command line ──────────────────────────────────────────────────
def write(e: Estimate, with_preview: bool = True) -> Path:
    """The three files of an estimate in out/<EGRID>/; returns the folder."""
    out = OUT / e.summary['egrid']
    out.mkdir(parents=True, exist_ok=True)
    (out / 'estimate.json').write_text(json.dumps(e.summary, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'draft.geojson').write_text(json.dumps(draft_geojson(e), ensure_ascii=False), encoding='utf-8')
    if with_preview:
        try:                                          # JPEG: a tenth of the size of a PNG of an aerial image
            preview(e).save(out / PREVIEW, quality=88, subsampling=0, optimize=True)
        except (requests.RequestException, OSError, ValueError) as err:
            print(f'(no preview: {type(err).__name__})')
    return out


def report(summary: dict) -> None:
    """Print an estimate: the public layers of the parcel, then every figure with its
    typical error, its range and — for a surveyed parcel — what the survey recorded."""
    p, pl, est = summary['parcel'], summary['public_layers'], summary['estimate']
    surveyed = summary.get('surveyed')
    m2 = thousands                  # a short name: it formats every figure below

    def line(label, fig, unit, was=None):
        """One figure (a dict as from _figure); `was` is the surveyed value, if any."""
        s = f'  {label:30s}{m2(fig["value"]):>9s} {unit:2s}'
        if fig['typical_error'] is not None:
            s += f'  typical error {100 * fig["typical_error"]:3.0f} %'
        if fig['range']:
            s += f'  middle half {m2(fig["range"][0])}–{m2(fig["range"][1])}'
        if was is not None:
            s += f'  | surveyed {m2(was)}'
        print(s)

    print(f'\n{summary["egrid"]}  ·  {p["municipality"]} {p["number"]}  ·  {m2(p["area_m2"])} m²')
    print('\nPublic layers')
    for k, v in sorted(pl['ground_m2'].items(), key=lambda kv: -kv[1]):
        if v >= 0.5:
            print(f'  {k:24s}{m2(v):>10s} m²')
    print(f'  {"unter Gebüsch":24s}{m2(pl["under_shrubs_m2"]):>10s} m²\n  {"unter Baumkronen":24s}{m2(pl["under_tree_crowns_m2"]):>10s} m²'
          f'\n  {"Bäume":24s}{pl["trees"]:>10d}')
    if pl['ground_layer_coverage'] < 0.98:
        print(f'  (the habitat map covers {100 * pl["ground_layer_coverage"]:.0f} % of the parcel; the rest counts as «Übriges»)')
    print('\nEstimate of what a survey would record')
    for c, fig in est['categories_m2'].items():
        line(c, fig, 'm²', surveyed and surveyed['categories_m2'][c])
    line('Inventar gesamt', est['inventory_total_m2'], 'm²', surveyed and surveyed['inventory_total_m2'])
    print(f'  {NOT_RECORDED:30s}{m2(est["not_recorded_m2"]):>9s} m²')
    line('Bäume', est['trees'], '', surveyed and surveyed['trees'])
    if not est['inventory_total_m2']['reliable']:
        print('\n  None of these figures passed the limits of docs/PLAN.md: a first indication, not a quantity.')
    if surveyed:
        print(f'  {surveyed["note"]}')


def main() -> None:
    utf8_output()
    ap = argparse.ArgumentParser(description='Estimate the green-space inventory of a parcel from public layers.')
    ap.add_argument('egrid', help='EGRID of the parcel, e.g. CH838380456807')
    ap.add_argument('--no-preview', action='store_true', help=f'do not fetch the aerial image and draw {PREVIEW}')
    args = ap.parse_args()
    egrid = args.egrid.strip().upper()
    try:
        e = estimate(egrid)
    except (ParcelError, ServiceError, MissingModel, VocabularyError) as err:
        sys.exit(str(err))

    out = write(e, with_preview=not args.no_preview)
    report(e.summary)
    print(f'\nwritten to {out}')


if __name__ == '__main__':
    main()
