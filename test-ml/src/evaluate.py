"""Test the hypothesis: leave each Standort out in turn, learn the translation table
on the others, estimate the one left out and compare with its survey.  See docs/PLAN.md.

    python src/evaluate.py

Reads model/crosstabs.json (written by calibrate.py; no network needed).  Compares
three estimates and writes model/evaluation.json:
    naive    every parcel gets the same m² per category per m² of parcel
    ground   the habitat map's ground layer alone
    public   ground layer crossed with the tree and shrub layer (what estimate.py uses)
"""
from __future__ import annotations

import json

import numpy as np

from common import CATEGORIES, COLUMNS, MODEL, collapse_woody, shares_from

# Limits from docs/PLAN.md, set before the first run.
LIMIT_SUM = 0.20        # error of the sum over all left-out Standorte
LIMIT_TYPICAL = 0.40    # typical error for a single Standort

TARGETS = {
    'Inventar gesamt': CATEGORIES,
    'Gras (Rasen + Wiesen)': ['Rasen', 'Wiesen'],
    'Gehölz (Hecken + Gehölzflächen)': ['Hecken', 'Gehölzflächen'],
    **{c: [c] for c in CATEGORIES},
}
MODELS = ['naive', 'ground', 'public']


def errors(true: np.ndarray, est: np.ndarray) -> dict:
    """Typical error for one Standort (sum of absolute errors over the surveyed sum)
    and error of the sum over all Standorte."""
    total = float(true.sum())
    if total <= 0:
        return {'typical_error': None, 'sum_error': None}
    return {'typical_error': round(float(np.abs(est - true).sum()) / total, 3),
            'sum_error': round(float(est.sum() - total) / total, 3)}


def passes(e: dict, naive: dict) -> bool:
    return (e['typical_error'] is not None and e['typical_error'] < naive['typical_error']
            and abs(e['sum_error']) <= LIMIT_SUM and e['typical_error'] <= LIMIT_TYPICAL)


def main() -> None:
    recs = json.loads((MODEL / 'crosstabs.json').read_text(encoding='utf-8'))['parcels']
    for r in recs:
        r['tab'] = np.array(r['crosstab'])
    sites = sorted({r['site'] for r in recs})

    true, est = [], {m: [] for m in MODELS}
    trees_true, trees_est = [], {'naive': [], 'public': []}
    per_site = []
    for s in sites:
        train = [r for r in recs if r['site'] != s]
        test = [r for r in recs if r['site'] == s]
        tot = np.sum([r['tab'] for r in train], axis=0)
        area = sum(r['tab'].sum() for r in test)
        t = np.sum([r['tab'].sum(axis=0) for r in test], axis=0)
        e = {
            'naive': area * tot.sum(axis=0) / tot.sum(),
            'ground': np.sum([collapse_woody(r['tab']).sum(axis=1) @ shares_from(collapse_woody(tot)) for r in test], axis=0),
            'public': np.sum([r['tab'].sum(axis=1) @ shares_from(tot) for r in test], axis=0),
        }
        true.append(t)
        for m in MODELS:
            est[m].append(e[m])
        surveyed = sum(r['surveyed_trees'] for r in train)
        trees_true.append(sum(r['surveyed_trees'] for r in test))
        trees_est['naive'].append(surveyed / sum(r['area_m2'] for r in train) * sum(r['area_m2'] for r in test))
        trees_est['public'].append(surveyed / max(1, sum(r['public_trees'] for r in train)) * sum(r['public_trees'] for r in test))
        per_site.append({'site': s, 'parcels': len(test), 'parcel_area_m2': round(float(area)),
                         'inventory_surveyed_m2': round(float(t[1:].sum())), 'inventory_estimated_m2': round(float(e['public'][1:].sum())),
                         'trees_surveyed': trees_true[-1], 'trees_estimated': round(trees_est['public'][-1], 1)})

    true = np.array(true)
    est = {m: np.array(v) for m, v in est.items()}
    result = {'limits': {'sum_error': LIMIT_SUM, 'typical_error': LIMIT_TYPICAL},
              'standorte': len(sites), 'parcels': len(recs), 'targets': {}, 'per_site': per_site}
    for name, cats in TARGETS.items():
        cols = [COLUMNS.index(c) for c in cats]
        t = true[:, cols].sum(axis=1)
        row = {'surveyed_m2': round(float(t.sum()))}
        for m in MODELS:
            row[m] = errors(t, est[m][:, cols].sum(axis=1))
        row['passes'] = passes(row['public'], row['naive'])
        result['targets'][name] = row
    # How much of the miss is scope?  Give every Standort its surveyed total and
    # let the estimate decide only the mix within it.
    inv_true, inv_est = true[:, 1:], est['public'][:, 1:]
    scaled = inv_est * (inv_true.sum(axis=1) / np.maximum(inv_est.sum(axis=1), 1e-9))[:, None]
    for name, cats in TARGETS.items():
        cols = [CATEGORIES.index(c) for c in cats]
        result['targets'][name]['mix_only'] = None if name == 'Inventar gesamt' else errors(
            inv_true[:, cols].sum(axis=1), scaled[:, cols].sum(axis=1))['typical_error']
    rel = (inv_est.sum(axis=1) - inv_true.sum(axis=1)) / np.maximum(inv_true.sum(axis=1), 1.0)
    share = inv_true.sum(axis=1) / np.array([p['parcel_area_m2'] for p in per_site])
    result['per_standort_total'] = {
        'median_abs_error': round(float(np.median(np.abs(rel))), 3),
        'within_25_pct': int((np.abs(rel) <= 0.25).sum()), 'within_50_pct': int((np.abs(rel) <= 0.5).sum()),
        'over_by_more_than_100_pct': int((rel > 1).sum()),
        'share_of_parcel_in_inventory': {f'p{q}': round(float(np.percentile(share, q)), 3) for q in (10, 50, 90)},
    }

    tt = np.array(trees_true, float)
    trees = {'surveyed': int(tt.sum())}
    for m in ('naive', 'public'):
        trees[m] = errors(tt, np.array(trees_est[m]))
    trees['passes'] = passes(trees['public'], trees['naive'])
    result['trees'] = trees
    (MODEL / 'evaluation.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')

    pct = lambda v: '   –' if v is None else f'{100 * v:+4.0f} %' if v < 0 or v > 0 else '   0 %'
    typ = lambda v: '   –' if v is None else f'{100 * v:4.0f} %'
    print(f'{len(sites)} Standorte, {len(recs)} parcels, each Standort left out in turn')
    print('typical = sum of absolute errors per Standort over the surveyed sum; sum = error of the total\n')
    print(f'{"":34s}{"surveyed":>9s} | {"naive":^15s} | {"ground layer":^15s} | {"+ trees, shrubs":^15s} |       | mix only')
    print(f'{"":34s}{"":>9s} | {"typical":>7s} {"sum":>7s} | {"typical":>7s} {"sum":>7s} | {"typical":>7s} {"sum":>7s} | holds | typical')
    for name, row in result['targets'].items():
        print(f'{name:34s}{row["surveyed_m2"] / 1e4:7.2f} ha | ' + ' | '.join(
            f'{typ(row[m]["typical_error"]):>7s} {pct(row[m]["sum_error"]):>7s}' for m in MODELS)
            + f' | {"yes" if row["passes"] else "no":5s} | {typ(row["mix_only"])}')
    print(f'{"Bäume (Anzahl)":34s}{trees["surveyed"]:9d} | {typ(trees["naive"]["typical_error"]):>7s} {pct(trees["naive"]["sum_error"]):>7s} | '
          f'{"":15s} | {typ(trees["public"]["typical_error"]):>7s} {pct(trees["public"]["sum_error"]):>7s} | {"yes" if trees["passes"] else "no"}')
    ps = result['per_standort_total']
    sh = ps['share_of_parcel_in_inventory']
    print(f'\nmix only = the same estimate when every Standort is given its surveyed total (scope known)')
    print(f'inventory total per Standort: median error {100 * ps["median_abs_error"]:.0f} %; within ± 25 %: {ps["within_25_pct"]} of {len(sites)}; '
          f'within ± 50 %: {ps["within_50_pct"]}; over by more than 100 %: {ps["over_by_more_than_100_pct"]}')
    print(f'share of the parcel area that is in the inventory: {100 * sh["p10"]:.0f} % (lowest tenth), {100 * sh["p50"]:.0f} % (median), {100 * sh["p90"]:.0f} % (highest tenth)')


if __name__ == '__main__':
    main()
