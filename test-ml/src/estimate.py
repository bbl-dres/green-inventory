"""Estimate what a field survey would record on a parcel, from public layers alone.
See docs/PLAN.md.

    python src/estimate.py CH808835904619
    python src/estimate.py CH808835904619 --no-preview

Writes to out/<EGRID>/:
    estimate.json   m² per inventory category and number of trees, with the typical
                    error measured on the surveyed Standorte
    draft.geojson   the parcel, its public polygons, shrubs and trees (WGS 84)
    preview.png     the same over the aerial image
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import mapping
from shapely.ops import transform as shp_transform

from common import (CATEGORIES, COLUMNS, GROUND_GROUPS, MODEL, NOT_RECORDED, OUT, PUBLIC_CLASSES, WOODY_STATES,
                    class_areas, ground_group, parcel_by_egrid, public_class_grid, public_layers, public_trees,
                    to_wgs84, woody_state)

GROUP_LABEL = {'building': 'Gebäude', 'green_roof': 'Gründach', 'sealed': 'Versiegelt / Verkehr', 'garden': 'Garten',
               'lawn': 'Rasen', 'grassland': 'Grünland', 'cropland': 'Acker', 'forest': 'Wald',
               'shrub_herb': 'Gebüsch / Krautsaum', 'water': 'Gewässer', 'other': 'Übriges'}
GROUP_COLOUR = {'building': (150, 150, 150), 'green_roof': (255, 80, 80), 'sealed': (255, 255, 255), 'garden': (255, 235, 0),
                'lawn': (120, 255, 0), 'grassland': (190, 255, 120), 'cropland': (230, 180, 90), 'forest': (0, 150, 60),
                'shrub_herb': (255, 140, 0), 'water': (0, 140, 255), 'other': (200, 200, 255)}
TREE_COLOUR = (0, 255, 220)
SOURCES = ['Parcel: Amtliche Vermessung (api3.geo.admin.ch, ch.swisstopo-vd.stand-oerebkataster)',
           'Habitats, trees and shrubs: Habitat Map of Switzerland v1.2, WSL / BAFU',
           'Aerial image: © swisstopo']


def _polygons(g):
    return [g] if g.geom_type == 'Polygon' else list(getattr(g, 'geoms', []))


def _font():
    """A font with umlauts where the system has one; otherwise the built-in font and
    labels written without them."""
    for name in ('segoeui.ttf', 'arial.ttf', 'DejaVuSans.ttf', 'LiberationSans-Regular.ttf'):
        try:
            return ImageFont.truetype(name, 13), (lambda s: s)
        except OSError:
            continue
    table = str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue', '©': '(c)'})
    return ImageFont.load_default(), (lambda s: s.translate(table))


def estimate(egrid: str) -> tuple[dict, dict, list, list]:
    if not (MODEL / 'translation.json').exists():
        sys.exit('model/translation.json is missing: run  python src/calibrate.py  first')
    model = json.loads((MODEL / 'translation.json').read_text(encoding='utf-8'))
    ev_file = MODEL / 'evaluation.json'
    ev = json.loads(ev_file.read_text(encoding='utf-8')) if ev_file.exists() else {'targets': {}, 'trees': {}}

    parcel = parcel_by_egrid(egrid)
    geom = parcel['geometry']
    ground, woody = public_layers(geom)
    cls, mask, _, _ = public_class_grid(geom, ground, woody)
    areas = class_areas(cls)                                   # m² per public class
    est = areas @ np.array(model['shares'])                    # m² per column of COLUMNS

    by_group = areas.reshape(len(GROUND_GROUPS), len(WOODY_STATES))
    trees = public_trees(woody, geom)
    ratio = model['trees']['ratio'] or 0.0

    def measured(name):
        t = ev['targets'].get(name) or {}
        e = t.get('public') or {}
        return {'typical_error': e.get('typical_error'), 'reliable': bool(t.get('passes'))}

    summary = {
        'egrid': egrid,
        'parcel': {'number': parcel['number'], 'municipality': parcel['municipality'], 'canton': parcel['canton'],
                   'area_m2': round(float(mask.sum()) * 0.0625, 1)},
        'public_layers': {
            'ground_m2': {GROUP_LABEL[g]: round(float(by_group[i].sum()), 1) for i, g in enumerate(GROUND_GROUPS) if by_group[i].sum() > 0},
            'under_shrubs_m2': round(float(by_group[:, 1].sum()), 1),
            'under_tree_crowns_m2': round(float(by_group[:, 2].sum()), 1),
            'trees': len(trees),
        },
        'estimate': {
            'inventory_total': {'m2': round(float(est[1:].sum()), 1), **measured('Inventar gesamt')},
            'not_recorded_m2': round(float(est[0]), 1),
            'categories': [{'category': c, 'm2': round(float(est[1 + i]), 1), **measured(c)} for i, c in enumerate(CATEGORIES)],
            'trees': {'count': round(len(trees) * ratio, 1),
                      'typical_error': (ev['trees'].get('public') or {}).get('typical_error'),
                      'reliable': bool(ev['trees'].get('passes'))},
        },
        'method': 'm² of every public class of the parcel, times the share of that class the survey records per '
                  f'category on {model["learned_on"]["parcels"]} surveyed parcels (model of {model["created"]}). '
                  'typical_error: sum of absolute errors over the surveyed sum, per Standort left out in turn. '
                  'reliable: passed the limits of docs/PLAN.md.',
        'sources': SOURCES,
    }
    return summary, parcel, ground, woody


def draft_geojson(summary: dict, parcel: dict, ground: list, woody: list) -> dict:
    """The parcel and its public features, in WGS 84.  These are the public layers'
    outlines with the category the survey most often records on such ground — not
    surveyed polygons."""
    model = json.loads((MODEL / 'translation.json').read_text(encoding='utf-8'))
    shares = np.array(model['shares'])
    wgs = lambda g: mapping(shp_transform(to_wgs84, g))
    feats = [{'type': 'Feature', 'geometry': wgs(parcel['geometry']),
              'properties': {'kind': 'parcel', 'egrid': parcel['egrid'], 'number': parcel['number'],
                             'municipality': parcel['municipality'], 'area_m2': summary['parcel']['area_m2']}}]
    for f in ground:
        group = ground_group(f['props'].get('typoch_de'))
        row = shares[PUBLIC_CLASSES.index(f'{group}/open')]
        top = int(row.argmax())
        feats.append({'type': 'Feature', 'geometry': wgs(f['inside']), 'properties': {
            'kind': 'ground', 'habitat_type': f['props'].get('typoch_de'), 'group': GROUP_LABEL[group],
            'area_m2': round(f['inside'].area, 1),
            'likely': COLUMNS[top] if row[top] >= 0.5 else 'gemischt', 'likely_share': round(float(row[top]), 2),
            'shares': {COLUMNS[i]: round(float(v), 2) for i, v in enumerate(row) if v >= 0.05}}})
    for f in woody:
        p = f['props']
        if woody_state(p.get('typoch_de')) == 'shrub':
            feats.append({'type': 'Feature', 'geometry': wgs(f['inside']), 'properties': {
                'kind': 'shrub', 'area_m2': round(f['inside'].area, 1), 'max_height_m': p.get('max_hght')}})
    for f in public_trees(woody, parcel['geometry']):
        p = f['props']
        feats.append({'type': 'Feature', 'geometry': wgs(f['full'].representative_point()), 'properties': {
            'kind': 'tree', 'crown_area_m2': p.get('crown_area'), 'max_height_m': p.get('max_hght')}})
    return {'type': 'FeatureCollection', 'metadata': {'status': 'draft from public layers, not surveyed', 'sources': SOURCES},
            'features': feats}


def preview(parcel: dict, ground: list, woody: list) -> Image.Image:
    geom = parcel['geometry']
    minx, miny, maxx, maxy = geom.bounds
    pad = max(8.0, 0.06 * max(maxx - minx, maxy - miny))
    minx, miny, maxx, maxy = minx - pad, miny - pad, maxx + pad, maxy + pad
    res = max(0.1, max(maxx - minx, maxy - miny) / 1400)        # m per pixel
    w, h = round((maxx - minx) / res), round((maxy - miny) / res)
    r = requests.get('https://wms.geo.admin.ch/', timeout=(10, 120), params={
        'SERVICE': 'WMS', 'VERSION': '1.1.1', 'REQUEST': 'GetMap', 'LAYERS': 'ch.swisstopo.swissimage', 'STYLES': '',
        'SRS': 'EPSG:2056', 'BBOX': f'{minx},{miny},{maxx},{maxy}', 'WIDTH': w, 'HEIGHT': h, 'FORMAT': 'image/jpeg'})
    r.raise_for_status()
    img = Image.open(io.BytesIO(r.content)).convert('RGB')
    d = ImageDraw.Draw(img)
    font, plain = _font()
    px = lambda c: ((c[0] - minx) / res, (maxy - c[1]) / res)

    def outline(g, colour, width):
        for poly in _polygons(g):
            for ring in [poly.exterior, *poly.interiors]:
                pts = [px(c) for c in ring.coords]
                d.line(pts, fill=(0, 0, 0), width=width + 2)
                d.line(pts, fill=colour, width=width)

    for f in ground:
        outline(f['inside'], GROUP_COLOUR[ground_group(f['props'].get('typoch_de'))], 2)
    for f in woody:
        if woody_state(f['props'].get('typoch_de')) == 'shrub':
            outline(f['inside'], GROUP_COLOUR['shrub_herb'], 1)
    for f in public_trees(woody, geom):
        x, y = px(f['full'].representative_point().coords[0])
        rad = max(3.0, math.sqrt(float(f['props'].get('crown_area') or 12) / math.pi) / res)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=(0, 0, 0), width=4)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=TREE_COLOUR, width=2)
    outline(geom, (255, 0, 160), 3)
    y = 8
    key = [(GROUP_COLOUR[g], GROUP_LABEL[g]) for g in GROUND_GROUPS if any(ground_group(f['props'].get('typoch_de')) == g for f in ground)]
    key += [(TREE_COLOUR, 'Baum (Kreis: Kronenfläche)'), ((255, 0, 160), 'Grundstück')]
    for colour, label in key:
        d.rectangle([8, y, 22, y + 12], fill=colour, outline=(0, 0, 0))
        d.text((28, y - 2), plain(label), font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        y += 18
    d.text((8, y), plain('Luftbild © swisstopo'), font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    return img


def main() -> None:
    ap = argparse.ArgumentParser(description='Estimate the green-space inventory of a parcel from public layers.')
    ap.add_argument('egrid', help='EGRID of the parcel, e.g. CH808835904619')
    ap.add_argument('--no-preview', action='store_true', help='skip the image over the aerial photo')
    args = ap.parse_args()
    egrid = args.egrid.strip().upper()
    try:
        summary, parcel, ground, woody = estimate(egrid)
    except (ValueError, LookupError) as e:
        sys.exit(str(e))

    out = OUT / egrid
    out.mkdir(parents=True, exist_ok=True)
    (out / 'estimate.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'draft.geojson').write_text(json.dumps(draft_geojson(summary, parcel, ground, woody), ensure_ascii=False), encoding='utf-8')
    if not args.no_preview:
        try:
            preview(parcel, ground, woody).save(out / 'preview.png')
        except (requests.RequestException, OSError) as e:
            print(f'(no preview: {type(e).__name__})')

    p, pl, e = summary['parcel'], summary['public_layers'], summary['estimate']
    err = lambda x: '' if x['typical_error'] is None else f'  ± {100 * x["typical_error"]:.0f} %' + ('' if x['reliable'] else '  (unreliable)')
    print(f'\n{egrid}  ·  {p["municipality"]} {p["number"]}  ·  {p["area_m2"]:,.0f} m²'.replace(',', ' '))
    print('\nPublic layers')
    for k, v in sorted(pl['ground_m2'].items(), key=lambda kv: -kv[1]):
        print(f'  {k:24s}{v:10.0f} m²')
    print(f'  {"unter Gebüsch":24s}{pl["under_shrubs_m2"]:10.0f} m²\n  {"unter Baumkronen":24s}{pl["under_tree_crowns_m2"]:10.0f} m²\n  {"Bäume":24s}{pl["trees"]:10d}')
    print('\nEstimate of what a survey would record')
    for c in e['categories']:
        print(f'  {c["category"]:30s}{c["m2"]:9.0f} m²{err(c)}')
    print(f'  {"Inventar gesamt":30s}{e["inventory_total"]["m2"]:9.0f} m²{err(e["inventory_total"])}')
    print(f'  {NOT_RECORDED:30s}{e["not_recorded_m2"]:9.0f} m²')
    print(f'  {"Bäume":30s}{e["trees"]["count"]:9.0f}   {err(e["trees"])}')
    print(f'\nwritten to {out}')


if __name__ == '__main__':
    main()
