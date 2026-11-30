"""Learn the translation table: on every surveyed parcel, count how many m² of each
public class the survey records as each category.  See docs/PLAN.md.

    python src/calibrate.py

Reads the surveyed inventory (prototype-main/data) and the public layers (federal
API, cached in cache/).  Writes model/crosstabs.json (one table per parcel, the
input of evaluate.py) and model/translation.json (the table estimate.py uses).
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import date

import numpy as np
from shapely.geometry import Point

from common import (CATEGORIES, CELL, COLUMNS, MODEL, PUBLIC_CLASSES, burn, crosstab, load_survey,
                    parcel_by_egrid, public_class_grid, public_layers, public_trees, shares_from)


def main() -> None:
    survey = load_survey()
    polys, trees, index = survey['polys'], survey['trees'], survey['poly_index']
    tx = np.array([t['x'] for t in trees])
    ty = np.array([t['y'] for t in trees])

    # The Standort a parcel mostly serves, from the elements located on it.
    sites: dict[int, Counter] = {}
    for e in polys + trees:
        if e['parcel'] is not None and e['site'] is not None:
            sites.setdefault(e['parcel'], Counter())[e['site']] += 1

    # Parcels the federal government owns (ERP ownership type 1) with at least
    # one element.  A parcel without elements counts as not surveyed.
    chosen = sorted((p for p in survey['parcels']
                     if str(p.get('erp_ownership_type')) == '1' and p['fid'] in sites), key=lambda p: p['egrid'])
    print(f'{len(chosen)} surveyed parcels in federal ownership')

    records = []
    for n, p in enumerate(chosen, 1):
        try:
            parcel = parcel_by_egrid(p['egrid'])
        except LookupError as e:
            print(f'  skipped: {e}')
            continue
        geom = parcel['geometry']
        ground, woody = public_layers(geom)
        cls, mask, tr, hw = public_class_grid(geom, ground, woody)
        near = [polys[i] for i in index.query(geom)]
        sur = burn([(q['geom'], 1 + CATEGORIES.index(q['cat'])) for q in near], tr, hw)
        tab = crosstab(cls, sur, mask)

        minx, miny, maxx, maxy = geom.bounds
        cand = np.flatnonzero((tx >= minx) & (tx <= maxx) & (ty >= miny) & (ty <= maxy))
        surveyed_trees = sum(1 for i in cand if geom.contains(Point(tx[i], ty[i])))

        records.append({
            'egrid': p['egrid'], 'site': sites[p['fid']].most_common(1)[0][0],
            'municipality': parcel['municipality'], 'area_m2': round(float(mask.sum()) * CELL * CELL, 1),
            'surveyed_trees': surveyed_trees, 'public_trees': len(public_trees(woody, geom)),
            'crosstab': np.round(tab, 2).tolist(),
        })
        print(f'  {n:3d}/{len(chosen)} {p["egrid"]} {str(parcel["municipality"])[:18]:18s} '
              f'{records[-1]["area_m2"]:9.0f} m²  recorded {tab[:, 1:].sum():8.0f} m²  '
              f'{len(ground):4d} ground / {len(woody):4d} woody features  '
              f'trees {surveyed_trees}/{records[-1]["public_trees"]}', flush=True)

    MODEL.mkdir(parents=True, exist_ok=True)
    (MODEL / 'crosstabs.json').write_text(json.dumps({
        'public_classes': PUBLIC_CLASSES, 'columns': COLUMNS, 'cell_m': CELL, 'parcels': records}), encoding='utf-8')

    total = np.sum([r['crosstab'] for r in records], axis=0)
    surveyed = sum(r['surveyed_trees'] for r in records)
    public = sum(r['public_trees'] for r in records)
    model = {
        'created': date.today().isoformat(),
        'learned_on': {'parcels': len(records), 'standorte': len({r['site'] for r in records}),
                       'parcel_area_m2': round(float(total.sum()), 0), 'recorded_m2': round(float(total[:, 1:].sum()), 0)},
        'public_classes': PUBLIC_CLASSES, 'columns': COLUMNS,
        'area_m2': np.round(total, 1).tolist(),
        'shares': np.round(shares_from(total), 5).tolist(),
        'trees': {'surveyed': surveyed, 'public': public, 'ratio': round(surveyed / public, 4) if public else None},
    }
    (MODEL / 'translation.json').write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding='utf-8')

    print(f'\nlearned on {len(records)} parcels of {model["learned_on"]["standorte"]} Standorte: '
          f'{total.sum() / 1e4:.1f} ha, of which {total[:, 1:].sum() / 1e4:.1f} ha in the inventory')
    print(f'trees: {surveyed} surveyed, {public} in the public layer (ratio {model["trees"]["ratio"]})')
    print('\npublic class                 ha   ' + '  '.join(f'{c[:9]:>9s}' for c in COLUMNS))
    for name, row in sorted(zip(PUBLIC_CLASSES, total), key=lambda x: -x[1].sum()):
        if row.sum() >= 500:
            print(f'{name:24s} {row.sum() / 1e4:6.2f}   ' + '  '.join(f'{100 * v / row.sum():8.0f}%' for v in row))


if __name__ == '__main__':
    main()
