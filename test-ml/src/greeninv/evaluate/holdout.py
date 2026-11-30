"""A test on Standorte the table has never seen: those whose elements lie on no parcel
of the data set (today the three in canton Vaud, where the main app has no parcels).

    python -m greeninv.evaluate.holdout

For each such Standort the parcels under its elements are found through the official
survey, estimated by the tool (use/estimate.py) and compared with the survey.  Which kinds
of ground are maintained is read from the survey of each parcel, as in the test of
hypothesis 2.  Nothing here was used for learning, and it is another region: the
nearest thing to an unsurveyed parcel that can still be checked.  Writes
model/holdout.json.
"""

from __future__ import annotations

import json
from collections import defaultdict

import numpy as np
from shapely.geometry import Point

from greeninv.core.config import DATA, MODEL, save_text, utf8_output
from greeninv.core.table import CATEGORIES, COLUMNS, answers_from, crosstab
from greeninv.data.geoadmin import ParcelError, egrid_at, parcel_by_egrid
from greeninv.data.layers import declared_farm_land, on_grid, public_class_grid, public_layers
from greeninv.data.survey import load_survey, surveyed_columns
from greeninv.evaluate.responsibility import PAVED_AND_ROOFS, VEGETATION
from greeninv.use.estimate import TOOL_ASKS, estimate, thousands

MIN_ELEMENTS = 3  # a parcel with fewer elements of the Standort is its neighbour's ground


def unseen_standorte(survey: dict) -> dict:
    """The Standorte that lie wholly outside the data set's parcels: Standort → a point
    (easting, northing) for each of its elements."""
    elements = defaultdict(list)
    for q in survey['polys']:
        if q['parcel'] is None and q['site'] is not None:
            pt = q['geom'].representative_point()
            elements[q['site']].append((pt.x, pt.y))
    for p in survey['points']:
        if p['parcel'] is None and p['site'] is not None:
            elements[p['site']].append((p['x'], p['y']))
    known = {q['site'] for q in survey['polys'] + survey['points'] if q['parcel'] is not None}
    return {s: elements[s] for s in sorted(elements) if s not in known}


def parcels_of(elements: list[tuple]) -> dict:
    """The parcels under a Standort's elements: EGRID → (geometry, number of elements).
    One request per parcel: an element inside a parcel already found needs none."""
    found: dict = {}
    for x, y in elements:
        pt = Point(x, y)
        hit = next((e for e, (geom, _) in found.items() if geom.contains(pt)), None)
        if hit is None:
            hit = egrid_at(x, y)
            if hit is None:
                continue
            if hit not in found:  # an element on the boundary of a parcel already found: it keeps its count
                try:
                    found[hit] = (parcel_by_egrid(hit)['geometry'], 0)
                except ParcelError:
                    continue
        geom, n = found[hit]
        found[hit] = (geom, n + 1)
    return found


def compare_standort(parcels: dict, survey: dict) -> tuple[dict, np.ndarray, np.ndarray] | None:
    """Survey against estimate, summed over the parcels of one Standort (EGRID →
    geometry).  Returns its figures for holdout.json and the unrounded m² per category,
    surveyed and estimated; None where no parcel could be estimated."""
    # The table of every parcel, and what is maintained on it: read from its survey, on
    # the ground no farm declares — as use/estimate.py does for a surveyed parcel.
    tabs, stated = {}, {}
    for egrid, geom in parcels.items():
        grid = public_class_grid(geom, *public_layers(geom))
        surveyed = surveyed_columns(survey, geom, grid.transform, grid.shape)
        tabs[egrid] = crosstab(grid.cls, surveyed, grid.mask)
        answers = answers_from(tabs[egrid] - crosstab(grid.cls, surveyed, on_grid(declared_farm_land(geom), grid)))
        stated[egrid] = [k for k in TOOL_ASKS if answers[k]]

    true = np.zeros(len(COLUMNS))  # m² per column of COLUMNS, surveyed
    est = np.zeros(len(CATEGORIES))  # m² per category, estimated with the answers
    untold = 0.0  # m² of inventory estimated without them: the green ground only
    area, trees_true, trees_est, crowns = 0.0, 0, 0.0, 0
    for egrid, geom in parcels.items():
        try:
            e = estimate(egrid, stated[egrid])
            untold += estimate(egrid).summary['estimate']['inventory_total_m2']['value']
        except ParcelError as err:
            print(f'  skipped {egrid}: {err}')
            continue
        true += tabs[egrid].sum(axis=0)
        est += np.array([e.summary['estimate']['categories_m2'][c]['value'] for c in CATEGORIES])
        area += e.summary['parcel']['area_m2']
        trees_true += sum(p['count'] for p in survey['points'] if p['tree'] and geom.contains(Point(p['x'], p['y'])))
        trees_est += e.summary['estimate']['trees']['value']
        crowns += e.summary['public_layers']['trees']
    if not area:
        return None
    row = {
        'parcels': sorted(parcels),
        'parcel_area_m2': round(area),
        'maintained': stated,  # per parcel
        'inventory_surveyed_m2': round(float(true[1:].sum())),
        'inventory_estimated_m2': round(float(est.sum())),
        'inventory_estimated_untold_m2': round(untold),
        'categories_surveyed_m2': {c: round(float(true[1 + i])) for i, c in enumerate(CATEGORIES)},
        'categories_estimated_m2': {c: round(float(est[i])) for i, c in enumerate(CATEGORIES)},
        'trees_surveyed': int(trees_true),
        'trees_estimated': round(trees_est, 1),
        'public_crowns': crowns,
    }
    return row, true[1:], est


def typical_error(true: np.ndarray, est: np.ndarray) -> float | None:
    """As in evaluate.errors: the sum of the absolute errors over the surveyed sum."""
    return round(float(np.abs(est - true).sum() / true.sum()), 4) if true.sum() else None


def report(summary: dict, rows: list[dict]) -> None:
    """Print survey against estimate per Standort, then the errors over all of them."""
    m2 = thousands
    print(f'{len(rows)} Standorte the table has never seen\n')
    for r in rows:
        dev = (
            100 * (r['inventory_estimated_m2'] / r['inventory_surveyed_m2'] - 1)
            if r['inventory_surveyed_m2']
            else float('nan')
        )
        print(
            f'Standort {r["standort"]}  {r["name"][:44]}, {r["locality"]}  —  {len(r["parcels"])} parcel(s), {m2(r["parcel_area_m2"])} m²'
        )
        print(
            f'  inventory total  surveyed {m2(r["inventory_surveyed_m2"]):>8s}   estimated {m2(r["inventory_estimated_m2"]):>8s}   ({dev:+.0f} %)'
        )
        for c in CATEGORIES:
            a, b = r['categories_surveyed_m2'][c], r['categories_estimated_m2'][c]
            if a >= 100 or b >= 100:
                print(f'  {c:30s}{m2(a):>8s} {m2(b):>10s}')
        print(
            f'  trees            surveyed {r["trees_surveyed"]:>8d}   estimated {r["trees_estimated"]:>8.0f}   (public crowns {r["public_crowns"]})\n'
        )
    it = summary['inventory_total']
    print(
        f'over the {len(rows)}: inventory total typical error {100 * it["typical_error"]:.0f} %, sum {100 * it["sum_error"]:+.0f} %; '
        f'grass {100 * summary["grass"]["typical_error"]:.0f} %; trees {100 * summary["trees"]["typical_error"]:.0f} %'
    )


def main() -> None:
    utf8_output()
    survey = load_survey()
    names = {
        f['properties']['fid']: f['properties']
        for f in json.loads((DATA / 'sites.geojson').read_text(encoding='utf-8'))['features']
    }

    rows, true_all, est_all = [], [], []  # one entry per Standort
    for s, elements in unseen_standorte(survey).items():
        parcels = {egrid: geom for egrid, (geom, n) in parcels_of(elements).items() if n >= MIN_ELEMENTS}
        compared = compare_standort(parcels, survey)
        if compared is None:
            continue
        row, true, est = compared
        rows.append(
            {
                'standort': s,
                'name': str(names[s].get('name')).strip(),
                'locality': names[s].get('address_locality'),
                **row,
            }
        )
        true_all.append(true)
        est_all.append(est)

    true, est = np.array(true_all), np.array(est_all)  # Standorte × categories, m²
    cols = lambda cats: [CATEGORIES.index(c) for c in cats]
    grass, veg, hard = cols(['Rasen', 'Wiesen']), cols(VEGETATION), cols(PAVED_AND_ROOFS)
    untold = np.array([r['inventory_estimated_untold_m2'] for r in rows], float)
    summary = {
        'standorte': len(rows),
        'inventory_total': {
            'typical_error': typical_error(true.sum(axis=1), est.sum(axis=1)),
            'sum_error': round(float(est.sum() / true.sum() - 1), 4),
        },
        'inventory_total_untold': {
            'typical_error': typical_error(true.sum(axis=1), untold),
            'sum_error': round(float(untold.sum() / true.sum() - 1), 4),
        },
        'vegetation': {'typical_error': typical_error(true[:, veg].sum(axis=1), est[:, veg].sum(axis=1))},
        'paved_and_roofs': {'typical_error': typical_error(true[:, hard].sum(axis=1), est[:, hard].sum(axis=1))},
        'grass': {'typical_error': typical_error(true[:, grass].sum(axis=1), est[:, grass].sum(axis=1))},
        'trees': {
            'typical_error': typical_error(
                np.array([r['trees_surveyed'] for r in rows], float), np.array([r['trees_estimated'] for r in rows])
            )
        },
    }
    save_text(MODEL / 'holdout.json', json.dumps({'summary': summary, 'standorte': rows}, ensure_ascii=False, indent=1))
    report(summary, rows)


if __name__ == '__main__':
    main()
