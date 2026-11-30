"""Which public layer is the better base for the inventory?  The same leave-out test as
evaluate/leave_out.py, run with different public classes on the same parcels:

    naive                   no public layer: every m² of parcel is alike
    habitat groups          the habitat map's ground layer in the groups of core/table.py
    habitat types           the same layer, every habitat type on its own
    land cover              the official survey's land cover (Bodenbedeckung), value by value
    … + trees and shrubs    each of them crossed with the habitat map's tree and shrub layer

    python -m greeninv.evaluate.compare_bases

Needs model/crosstabs.json (for the parcels and their Standorte) and the network for
what is not cached.  Writes model/base_comparison.json and prints the tables.
"""

from __future__ import annotations

import json
from collections import defaultdict

import numpy as np

from greeninv.core.config import CELL, MODEL, PRIOR_M2, save_text, utf8_output
from greeninv.core.model import LIMIT_TYPICAL, leave_out_units
from greeninv.core.table import CATEGORIES, COLUMNS, WOODY_STATES
from greeninv.data.geoadmin import parcel_by_egrid
from greeninv.data.landcover import land_cover_in_parcel
from greeninv.data.layers import burn, grid_for, public_layers
from greeninv.data.survey import load_survey, surveyed_columns
from greeninv.evaluate import leave_out as evaluate

BASES = ['habitat groups', 'habitat types', 'land cover']
# What is scored: six of the targets of evaluate/leave_out.py, under the same names.
TARGETS = {
    name: evaluate.TARGETS[name]
    for name in (
        'Inventar gesamt',
        'Gras (Rasen + Wiesen)',
        'Gehölz (Hecken + Gehölzflächen)',
        'Beläge',
        'Rabatten',
        'Spezielle Bepflanzungsformen',
    )
}
GREEN = ['Rasen', 'Wiesen', 'Rabatten', 'Hecken', 'Gehölzflächen']
LAST_COLUMN = len(COLUMNS) - 1  # highest column number on a grid of the survey


def _codes(names: list, lookup: dict) -> list[int]:
    """Number every name as it is first met (1 …); 0 stays «nothing there»."""
    return [lookup.setdefault(n, len(lookup) + 1) for n in names]


def parcel_grids(egrid: str, survey: dict, lookups: dict) -> dict:
    """One parcel as grids of the same shape:
    mask        True inside the parcel
    surveyed    the column of COLUMNS the survey records (0: not in the inventory)
    <base>      for each of BASES the number of its class (0: nothing there); the
                numbers are given out in `lookups[base]`, name → number
    woody       0 open, 1 under a shrub, 2 under a tree crown
    """
    geom = parcel_by_egrid(egrid)['geometry']
    ground, woody = public_layers(geom)
    cover = land_cover_in_parcel(geom)
    tr, shape = grid_for(geom)

    def layer(feats, names, lookup):
        return burn(list(zip((f['inside'] for f in feats), _codes(names, lookup))), tr, shape)

    order = sorted(woody, key=lambda f: WOODY_STATES.index(f['state']))  # trees over shrubs
    return {
        'mask': burn([(geom, 1)], tr, shape).astype(bool),
        'surveyed': surveyed_columns(survey, geom, tr, shape),
        'habitat groups': layer(ground, [f['group'] for f in ground], lookups['habitat groups']),
        'habitat types': layer(ground, [f['props'].get('typoch_de') for f in ground], lookups['habitat types']),
        'land cover': layer(cover, [f['art'] for f in cover], lookups['land cover']),
        'woody': burn([(f['inside'], WOODY_STATES.index(f['state'])) for f in order], tr, shape),
    }


def tabulate(a: np.ndarray, b: np.ndarray, mask: np.ndarray, na: int, nb: int) -> np.ndarray:
    """m² of every value of `a` (rows, 0 … na) against every value of `b` (0 … nb)."""
    flat = a[mask].astype(np.int64) * (nb + 1) + b[mask]
    return np.bincount(flat, minlength=(na + 1) * (nb + 1)).reshape(na + 1, nb + 1) * CELL * CELL


def score(tabs: list[np.ndarray], recs: list[dict]) -> dict:
    """Leave every unit out in turn; typical error per target.  `tabs` holds one table
    per parcel (classes of a base × columns), in the order of `recs`.  The shares of a
    class lean on the average of all ground, as in table.shares_from, at one level."""
    where = {id(r): i for i, r in enumerate(recs)}
    true, est = [], []
    for test in leave_out_units(recs):
        out = {where[id(r)] for r in test}
        tot = np.sum([t for i, t in enumerate(tabs) if i not in out], axis=0)
        shares = (tot + PRIOR_M2 * tot.sum(axis=0) / tot.sum()) / (tot.sum(axis=1, keepdims=True) + PRIOR_M2)
        true.append(np.sum([tabs[i].sum(axis=0) for i in out], axis=0))
        est.append(np.sum([tabs[i].sum(axis=1) for i in out], axis=0) @ shares)
    true, est = np.array(true), np.array(est)
    result = {}
    for name, cats in TARGETS.items():
        cols = [COLUMNS.index(c) for c in cats]
        t, e = true[:, cols].sum(axis=1), est[:, cols].sum(axis=1)
        result[name] = round(float(np.abs(e - t).sum() / t.sum()), 4) if t.sum() > 0 else None
    return result


def compare(grids: list[dict], recs: list[dict], lookups: dict) -> dict:
    """The typical errors of every base, alone and crossed with trees and shrubs, and
    how many of its classes were met on the parcels."""
    states = len(WOODY_STATES)
    # name of the base → (its class number per cell of a parcel, its highest class number)
    bases = {'naive': (lambda g: g['mask'].astype('uint8'), 1)}
    for key in BASES:
        n = len(lookups[key])
        bases[key] = (lambda g, key=key: g[key], n)
        bases[key + ' + trees and shrubs'] = (
            lambda g, key=key: g[key].astype(np.int64) * states + g['woody'],
            (n + 1) * states - 1,
        )
    comparison = {}
    for name, (classes, highest) in bases.items():
        tabs = [tabulate(classes(g), g['surveyed'], g['mask'], highest, LAST_COLUMN) for g in grids]
        comparison[name] = {'classes_met': int((np.sum(tabs, axis=0).sum(axis=1) > 0).sum()), **score(tabs, recs)}
    return comparison


def describe(grids: list[dict], lookups: dict, key: str, other: str) -> tuple[dict, np.ndarray, list]:
    """Every class of the base `key`: its m², the share of it in the inventory, what
    the survey records on it, and which class of the base `other` it lies on.  Also
    returns the table behind it (m² of every class × column; row 0 is «no class») and
    the names of the classes in the order of its rows 1 …"""
    names = sorted(lookups[key], key=lookups[key].get)
    others = sorted(lookups[other], key=lookups[other].get)
    by = np.sum([tabulate(g[key], g['surveyed'], g['mask'], len(names), LAST_COLUMN) for g in grids], axis=0)
    to = np.sum([tabulate(g[key], g[other], g['mask'], len(names), len(others)) for g in grids], axis=0)
    out = {}
    for i, name in enumerate(names, 1):
        m2 = by[i].sum()
        if m2 > 0:
            out[str(name)] = {
                'm2': round(float(m2)),
                'in_inventory': round(float(1 - by[i, 0] / m2), 4),
                'recorded_as': {
                    c: round(float(by[i, k + 1] / m2), 4) for k, c in enumerate(CATEGORIES) if by[i, k + 1] / m2 >= 0.03
                },
                'counterpart': {
                    str(others[k]): round(float(to[i, k + 1] / to[i].sum()), 4)
                    for k in range(len(others))
                    if to[i, k + 1] / to[i].sum() >= 0.05
                },
            }
    return out, by, names


def lies_on(by_art: np.ndarray, arts: list, cats: list) -> dict:
    """Of the surveyed m² of the given categories, the share that lies on each value of
    the land cover (values from 2 %).  `by_art` and `arts` as returned by `describe`."""
    cols = [COLUMNS.index(c) for c in cats]
    return {
        a: round(float(by_art[i + 1][cols].sum() / by_art[:, cols].sum()), 4)
        for i, a in enumerate(arts)
        if by_art[i + 1][cols].sum() / by_art[:, cols].sum() >= 0.02
    }


def report(result: dict) -> None:
    """Print the comparison, the land-cover values and where the survey lies in them."""
    pc = lambda v: f'{100 * v:.0f} %'
    land_cover = result['land_cover']
    print(
        f'{result["parcels"]} parcels, {result["parcel_area_m2"] / 1e4:.1f} ha; '
        f'the land cover covers {pc(result["land_cover_coverage"])} of it\n'
    )
    print(
        f'{"typical error, each unit left out in turn":44s}{"classes":>8s}'
        + ''.join(f'{t.split(" (")[0][:14]:>16s}' for t in TARGETS)
    )
    for name, row in result['typical_error'].items():
        print(f'{name:44s}{row["classes_met"]:8d}' + ''.join(f'{pc(row[t]):>16s}' for t in TARGETS))
    print(
        '\nland cover value                 ha   in inventory   recorded as                                   | in the habitat map'
    )
    for a, v in sorted(land_cover.items(), key=lambda kv: -kv[1]['m2']):
        if v['m2'] >= 300:
            rec = ', '.join(f'{c} {pc(s)}' for c, s in sorted(v['recorded_as'].items(), key=lambda kv: -kv[1])[:3])
            hab = ', '.join(f'{g[:22]} {pc(s)}' for g, s in sorted(v['counterpart'].items(), key=lambda kv: -kv[1])[:3])
            print(f'{a!s:26s}{v["m2"] / 1e4:8.2f} {pc(v["in_inventory"]):>14s}   {rec:45s} | {hab}')
    print('\nwhere the surveyed areas lie in the land cover')
    for k, v in result['where_the_survey_lies'].items():
        print(f'  {k}: ' + ', '.join(f'{a} {pc(s)}' for a, s in sorted(v.items(), key=lambda kv: -kv[1])))


def main() -> None:
    utf8_output()
    recs = json.loads((MODEL / 'crosstabs.json').read_text(encoding='utf-8'))['parcels']
    survey = load_survey()
    lookups: dict = defaultdict(dict)  # base → {name of a class: its number on the grids}
    grids = []
    for n, r in enumerate(recs, 1):
        grids.append(parcel_grids(r['egrid'], survey, lookups))
        print(f'\r  {n}/{len(recs)} parcels', end='', flush=True)
    print()

    # Every class of the two layers: what the survey records on it, and which class of
    # the other layer it lies on.
    land_cover, by_art, arts = describe(grids, lookups, 'land cover', 'habitat types')
    habitat_types, _, _ = describe(grids, lookups, 'habitat types', 'land cover')
    total = float(by_art.sum())  # m² of all parcels
    covered = float(by_art[1:].sum())  # of which the land cover has a value for
    result = {
        'parcels': len(recs),
        'parcel_area_m2': round(total),
        'land_cover_coverage': round(covered / total, 4),
        'limit_typical_error': LIMIT_TYPICAL,
        'typical_error': compare(grids, recs, lookups),
        'land_cover': land_cover,
        'habitat_types': habitat_types,
        'where_the_survey_lies': {
            'green (Rasen, Wiesen, Rabatten, Hecken, Gehölzflächen)': lies_on(by_art, arts, GREEN),
            'Beläge': lies_on(by_art, arts, ['Beläge']),
            'roofs': lies_on(by_art, arts, ['Spezielle Bepflanzungsformen']),
        },
    }
    save_text(MODEL / 'base_comparison.json', json.dumps(result, ensure_ascii=False, indent=1))
    report(result)


if __name__ == '__main__':
    main()
