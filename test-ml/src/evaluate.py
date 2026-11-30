"""Test the hypothesis: leave each Standort out in turn, learn the translation table
on the others, estimate the one left out and compare with its survey.  See docs/PLAN.md.

    python src/evaluate.py

Reads model/crosstabs.json (written by calibrate.py; no network needed) and writes
model/evaluation.json.  Three estimates are compared:
    naive    every parcel gets the same m² per category per m² of parcel
    ground   the habitat map's ground layer alone
    public   ground layer crossed with the tree and shrub layer (what estimate.py uses)

`recs` are the records of the parcels as calibrate.count_parcel writes them.  A unit is
the list of records that are left out together.
"""

from __future__ import annotations

import json

import numpy as np

from config import MODEL, utf8_output
from table import CATEGORIES, COLUMNS, check_vocabulary, collapse_woody, shares_from

# Limits from docs/PLAN.md, set before the first run.
LIMIT_SUM = 0.20  # error of the sum over everything left out
LIMIT_TYPICAL = 0.40  # typical error for a single Standort

# What is scored: a name and the categories whose m² are added up for it.
TARGETS = {
    'Inventar gesamt': CATEGORIES,
    'Gras (Rasen + Wiesen)': ['Rasen', 'Wiesen'],
    'Gehölz (Hecken + Gehölzflächen)': ['Hecken', 'Gehölzflächen'],
    **{c: [c] for c in CATEGORIES},
}
ESTIMATES = ['naive', 'ground', 'public']


def leave_out_units(recs: list[dict]) -> list[list[dict]]:
    """The parcels to leave out together: those of one Standort — and of every
    Standort that shares a parcel with it, so that no element of a left-out Standort
    stays among the parcels the table is learned on."""
    parent: dict = {}  # Standort → another Standort of its unit; the root points to itself

    def find(s):
        """The root of the unit a Standort belongs to (union-find)."""
        parent.setdefault(s, s)
        while parent[s] != s:
            parent[s] = parent[parent[s]]
            s = parent[s]
        return s

    for r in recs:
        root = find(r['sites'][0])
        for s in r['sites'][1:]:
            parent[find(s)] = root
    units: dict = {}
    for r in recs:
        units.setdefault(find(r['site']), []).append(r)
    return list(units.values())


def errors(true: np.ndarray, est: np.ndarray) -> dict:
    """typical_error: sum of the absolute errors per unit over the surveyed sum — an
    area-weighted mean, not a bound.  sum_error: error of the total over all units."""
    total = float(true.sum())
    if total <= 0:
        return {'typical_error': None, 'sum_error': None}
    return {
        'typical_error': round(float(np.abs(est - true).sum()) / total, 4),
        'sum_error': round(float(est.sum() - total) / total, 4),
    }


def ratios(true: np.ndarray, est: np.ndarray) -> dict | None:
    """Percentiles of surveyed / estimated over the units: in half of them the surveyed
    value lay between p25 and p75 times the estimate, in four fifths between p10 and p90."""
    ok = est > 0
    if ok.sum() < 8:
        return None
    q = np.percentile(true[ok] / est[ok], [10, 25, 50, 75, 90])
    return {f'p{k}': round(float(v), 3) for k, v in zip((10, 25, 50, 75, 90), q)}


def bootstrap_95(true: np.ndarray, est: np.ndarray, n: int = 2000, seed: int = 1) -> list | None:
    """How firmly the typical error is known from this many units: its 95 % interval
    when the units are drawn again with replacement.  The estimates are not relearned
    for each draw, so this is the uncertainty of the score, not of the method."""
    if true.sum() <= 0:
        return None
    idx = np.random.default_rng(seed).integers(0, len(true), size=(n, len(true)))
    t, e = true[idx], est[idx]
    w = np.abs(e - t).sum(axis=1) / np.maximum(t.sum(axis=1), 1e-9)
    return [round(float(v), 3) for v in np.percentile(w, [2.5, 97.5])]


def passes(scores: dict, naive: dict) -> bool:
    """The limits of docs/PLAN.md, for the scores of an estimate (as from `errors`):
    better than naive, the sum within LIMIT_SUM, the typical error below LIMIT_TYPICAL."""
    return (
        scores['typical_error'] is not None
        and scores['typical_error'] < naive['typical_error']
        and abs(scores['sum_error']) <= LIMIT_SUM
        and scores['typical_error'] < LIMIT_TYPICAL
    )


def evaluate(recs: list[dict], robustness: bool = True) -> dict:
    """Leave every unit out in turn and score the three estimates: the content of
    model/evaluation.json.  With `robustness`, also how firmly the scores are known and
    how much they rest on the largest unit."""
    tabs = {id(r): np.array(r['crosstab']) for r in recs}  # by identity: a record is a dict
    units = leave_out_units(recs)
    # Collected with one entry per unit: m² per column of COLUMNS, surveyed (true) and
    # by each estimate (est); the same for the number of trees.
    true, est = [], {m: [] for m in ESTIMATES}
    trees_true, trees_est = [], {'naive': [], 'public': []}
    per_unit = []
    for test in units:
        out = {id(r) for r in test}
        train = [r for r in recs if id(r) not in out]
        tot = np.sum([tabs[id(r)] for r in train], axis=0)  # the table without this unit
        classes = np.sum([tabs[id(r)].sum(axis=1) for r in test], axis=0)  # m² per public class
        t = np.sum([tabs[id(r)].sum(axis=0) for r in test], axis=0)  # m² per column, surveyed
        e = {
            'naive': classes.sum() * tot.sum(axis=0) / tot.sum(),
            'ground': collapse_woody(classes[:, None])[:, 0] @ shares_from(collapse_woody(tot)),
            'public': classes @ shares_from(tot),
        }
        true.append(t)
        for m in ESTIMATES:
            est[m].append(e[m])
        # Trees: per m² of parcel (naive), or per tree crown of the public layer.
        surveyed = sum(r['surveyed_trees'] for r in train)
        trees_true.append(sum(r['surveyed_trees'] for r in test))
        trees_est['naive'].append(surveyed / sum(r['area_m2'] for r in train) * sum(r['area_m2'] for r in test))
        trees_est['public'].append(
            surveyed / max(1, sum(r['public_trees'] for r in train)) * sum(r['public_trees'] for r in test)
        )
        per_unit.append(
            {
                'standorte': sorted({s for r in test for s in r['sites']}),
                'parcels': len(test),
                'parcel_area_m2': round(float(classes.sum())),
                'inventory_surveyed_m2': round(float(t[1:].sum())),
                'inventory_estimated_m2': round(float(e['public'][1:].sum())),
                'trees_surveyed': trees_true[-1],
                'trees_estimated': round(trees_est['public'][-1], 1),
            }
        )

    true = np.array(true)  # units × columns
    est = {m: np.array(v) for m, v in est.items()}
    inv_true, inv_est = true[:, 1:], est['public'][:, 1:]  # units × categories: without «not in the inventory»
    # How much of the miss is scope?  Give every unit its surveyed total and let the
    # estimate decide only the mix within it.
    scaled = inv_est * (inv_true.sum(axis=1) / np.maximum(inv_est.sum(axis=1), 1e-9))[:, None]

    result = {
        'limits': {'sum_error': LIMIT_SUM, 'typical_error': LIMIT_TYPICAL},
        'left_out_units': len(units),
        'standorte': len({s for r in recs for s in r['sites']}),
        'parcels': len(recs),
        'targets': {},
    }
    for name, cats in TARGETS.items():
        cols = [COLUMNS.index(c) for c in cats]
        t = true[:, cols].sum(axis=1)  # surveyed m² of the target, per unit
        row = {'surveyed_m2': round(float(t.sum()))}
        for m in ESTIMATES:
            row[m] = errors(t, est[m][:, cols].sum(axis=1))
        row['public']['typical_error_95'] = bootstrap_95(t, est['public'][:, cols].sum(axis=1)) if robustness else None
        row['range'] = ratios(t, est['public'][:, cols].sum(axis=1))
        k = [c - 1 for c in cols]  # the same columns in inv_true and scaled
        row['mix_only'] = (
            None
            if name == 'Inventar gesamt'
            else errors(inv_true[:, k].sum(axis=1), scaled[:, k].sum(axis=1))['typical_error']
        )
        row['passes'] = passes(row['public'], row['naive'])
        result['targets'][name] = row

    tt = np.array(trees_true, float)
    trees = {'surveyed': int(tt.sum())}
    for m in ('naive', 'public'):
        trees[m] = errors(tt, np.array(trees_est[m]))
    trees['public']['typical_error_95'] = bootstrap_95(tt, np.array(trees_est['public'])) if robustness else None
    trees['range'] = ratios(tt, np.array(trees_est['public']))
    trees['passes'] = passes(trees['public'], trees['naive'])
    result['trees'] = trees

    # Per unit: the relative error of the inventory total, and the share of the parcel area in the inventory.
    rel = (inv_est.sum(axis=1) - inv_true.sum(axis=1)) / np.maximum(inv_true.sum(axis=1), 1.0)
    share = inv_true.sum(axis=1) / np.array([u['parcel_area_m2'] for u in per_unit])
    result['per_unit_total'] = {
        'median_abs_error': round(float(np.median(np.abs(rel))), 4),
        'within_25_pct': int((np.abs(rel) <= 0.25).sum()),
        'within_50_pct': int((np.abs(rel) <= 0.5).sum()),
        'over_by_more_than_100_pct': int((rel > 1).sum()),
        'share_of_parcel_in_inventory': {f'p{q}': round(float(np.percentile(share, q)), 4) for q in (10, 50, 90)},
    }
    result['per_unit'] = per_unit
    if robustness:
        # One unit can carry the result: the same scores without the largest one.
        largest = max(units, key=lambda u: sum(r['area_m2'] for r in u))
        out = {id(r) for r in largest}
        rest = evaluate([r for r in recs if id(r) not in out], robustness=False)
        result['without_largest_unit'] = {
            'standorte': sorted({s for r in largest for s in r['sites']}),
            'share_of_parcel_area': round(sum(r['area_m2'] for r in largest) / sum(r['area_m2'] for r in recs), 4),
            'inventory_total': {m: rest['targets']['Inventar gesamt'][m]['typical_error'] for m in ESTIMATES},
            'trees': {m: rest['trees'][m]['typical_error'] for m in ('naive', 'public')},
        }
    return result


def report(result: dict) -> None:
    """Print the result of `evaluate` as a table: one line per target, then the checks."""
    pct = lambda v: '   –' if v is None else f'{100 * v:+.0f} %'  # a signed error of the sum
    typ = lambda v: '   –' if v is None else f'{100 * v:.0f} %'  # a typical error
    rng = lambda r: '      –' if r is None else f'{r["p25"]:.2f}–{r["p75"]:.2f}'
    print(
        f'{result["standorte"]} Standorte on {result["parcels"]} parcels; left out in turn in {result["left_out_units"]} units '
        '(Standorte that share a parcel go together)'
    )
    print('typical = sum of absolute errors per unit over the surveyed sum; sum = error of the total')
    print(
        'mix only = typical error when every unit is given its surveyed total; range = surveyed / estimated, middle half\n'
    )
    print(
        f'{"":34s}{"surveyed":>10s} | {"naive":^15s} | {"ground layer":^15s} | {"+ trees, shrubs":^15s} | holds | mix only | range'
    )
    print(
        f'{"":34s}{"":>10s} | {"typical":>7s} {"sum":>7s} | {"typical":>7s} {"sum":>7s} | {"typical":>7s} {"sum":>7s} |'
    )
    for name, row in result['targets'].items():
        print(
            f'{name:34s}{row["surveyed_m2"] / 1e4:8.2f} ha | '
            + ' | '.join(f'{typ(row[m]["typical_error"]):>7s} {pct(row[m]["sum_error"]):>7s}' for m in ESTIMATES)
            + f' | {"yes" if row["passes"] else "no":5s} | {typ(row["mix_only"]):>8s} | {rng(row["range"])}'
        )
    t = result['trees']
    print(
        f'{"Bäume (Anzahl)":34s}{t["surveyed"]:10d} | {typ(t["naive"]["typical_error"]):>7s} {pct(t["naive"]["sum_error"]):>7s} | '
        f'{"":15s} | {typ(t["public"]["typical_error"]):>7s} {pct(t["public"]["sum_error"]):>7s} | {"yes" if t["passes"] else "no":5s} | {"":8s} | {rng(t["range"])}'
    )
    u = result['per_unit_total']
    sh = u['share_of_parcel_in_inventory']
    print(
        f'\ninventory total per unit: median error {100 * u["median_abs_error"]:.0f} %; within ± 25 %: {u["within_25_pct"]} of '
        f'{result["left_out_units"]}; within ± 50 %: {u["within_50_pct"]}; over by more than 100 %: {u["over_by_more_than_100_pct"]}'
    )
    print(
        f'share of the parcel area that is in the inventory: {100 * sh["p10"]:.0f} % (lowest tenth), '
        f'{100 * sh["p50"]:.0f} % (median), {100 * sh["p90"]:.0f} % (highest tenth)'
    )
    tot, w = result['targets']['Inventar gesamt'], result.get('without_largest_unit')
    if tot['public'].get('typical_error_95'):
        lo, hi = tot['public']['typical_error_95']
        tl, th = t['public']['typical_error_95']
        print(
            f'how firmly known (95 %, units drawn again): inventory total {100 * lo:.0f}–{100 * hi:.0f} %, trees {100 * tl:.0f}–{100 * th:.0f} %'
        )
    if w:
        print(
            f'without the largest unit (Standort {", ".join(map(str, w["standorte"]))}, {100 * w["share_of_parcel_area"]:.0f} % of the parcel area): '
            f'inventory total naive {typ(w["inventory_total"]["naive"])}, public {typ(w["inventory_total"]["public"])}; '
            f'trees naive {typ(w["trees"]["naive"])}, public {typ(w["trees"]["public"])}'
        )


def main() -> None:
    utf8_output()
    stored = json.loads((MODEL / 'crosstabs.json').read_text(encoding='utf-8'))
    check_vocabulary(stored, 'model/crosstabs.json')
    result = evaluate(stored['parcels'])
    (MODEL / 'evaluation.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'
    )
    report(result)


if __name__ == '__main__':
    main()
