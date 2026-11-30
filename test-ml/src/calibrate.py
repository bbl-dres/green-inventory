"""Learn the translation table: on every surveyed parcel, count how many m² of each
public class the survey records as each category.  See docs/PLAN.md.

    python src/calibrate.py

Reads the surveyed inventory (prototype-main/data) and the public layers (federal API;
answers are cached in cache/, a first run takes a few minutes).  Writes
    model/crosstabs.json     one table per parcel — the input of evaluate.py
    model/translation.json   the table estimate.py uses
"""

from __future__ import annotations

import json
from collections import Counter

import numpy as np
from shapely.geometry import Point

from config import CELL, GROUND_LAYER, LEAVE_OUT_DECLARED_FARM_LAND, MODEL, PRIOR_M2, WOODY_LAYER, utf8_output
from geoadmin import ParcelError, parcel_by_egrid
from layers import building_rights, declared_farm_land, on_grid, public_class_grid, public_layers, public_trees
from survey import load_survey, surveyed_columns, surveyed_profiles
from table import (
    ASKED,
    COLUMNS,
    KINDS,
    PUBLIC_CLASSES,
    answers_from,
    class_areas,
    crosstab,
    kind_rows,
    shares_from,
    CATEGORIES,
    largest_maintained,
    profile_shares,
    profile_table,
    shares_where_maintained,
    sum_tables,
)


def learning_parcels(survey: dict) -> tuple[list[dict], dict]:
    """The parcels the table is learned on, and for each (by its fid) the Standorte
    with elements on it, as a Counter Standort → number of elements.

    Parcels in federal ownership (ERP ownership type 1) that carry at least one
    surveyed element, area or point.  A parcel without any element counts as not
    surveyed, not as empty.
    """
    sites: dict[int, Counter] = {}
    for e in survey['polys'] + survey['points']:
        if e['parcel'] is not None and e['site'] is not None:
            sites.setdefault(e['parcel'], Counter())[e['site']] += 1
    chosen = sorted(
        (p for p in survey['parcels'] if str(p.get('erp_ownership_type')) == '1' and p['fid'] in sites),
        key=lambda p: p['egrid'],
    )
    return chosen, sites


def count_parcel(egrid: str, sites: Counter, survey: dict, trees: tuple) -> dict:
    """One surveyed parcel: public classes against surveyed categories, counted cell
    by cell.  The record returned is what model/crosstabs.json keeps per parcel."""
    parcel = parcel_by_egrid(egrid)
    geom = parcel['geometry']
    ground, woody = public_layers(geom)
    grid = public_class_grid(geom, ground, woody)
    surveyed = surveyed_columns(survey, geom, grid.transform, grid.shape)

    def table(cells) -> list | None:
        """The crosstab of a part of the parcel; None where the part is empty."""
        return np.round(crosstab(grid.cls, surveyed, cells), 2).tolist() if cells.any() else None

    main_site = sites.most_common(1)[0][0]  # the Standort with most elements here
    surveyed_at = (survey['sites'].get(main_site) or {}).get('surveyed_at')
    tx, ty, tn = trees  # easting, northing and number of trees of every surveyed tree point
    minx, miny, maxx, maxy = geom.bounds
    in_bounds = np.flatnonzero((tx >= minx) & (tx <= maxx) & (ty >= miny) & (ty <= maxy))
    return {
        'egrid': egrid,
        'site': main_site,
        'sites': sorted(sites),  # every Standort with elements here
        'municipality': parcel['municipality'],
        'year': int(surveyed_at[:4]) if surveyed_at else None,  # of the survey of the main Standort
        'area_m2': round(float(grid.mask.sum()) * CELL * CELL, 1),
        'ground_coverage': round(grid.covered, 4),  # share of the parcel the ground layer covers
        # ground the service delivers without geometry, recovered as the uncovered rest
        'without_outline_m2': round(sum(f['inside'].area for f in ground if not f['outline']), 1),
        'surveyed_trees': int(sum(tn[i] for i in in_bounds if geom.contains(Point(tx[i], ty[i])))),
        'public_trees': len(public_trees(woody, geom)),
        # m² of every public class (36 rows) recorded as every column of COLUMNS (10)
        'crosstab': table(grid.mask),
        # the same table for two parts of the parcel that bear on who maintains it (hypothesis 2)
        'farmed': table(on_grid(declared_farm_land(geom), grid)),  # declared by a farm
        'building_right': table(on_grid(building_rights(geom), grid)),  # under a Baurecht
        # the same per care profile, only the cells that hold ground: [public class, profile, m²]
        'profiles': profile_triples(
            grid, surveyed_profiles(survey, geom, grid.transform, grid.shape), len(survey['profiles'])
        ),
    }


def profile_triples(grid, surveyed: np.ndarray, n_profiles: int) -> list:
    """The table of a parcel per care profile, without its empty cells and without the
    ground that is not in the inventory: [number of the public class, number of the
    profile, m²], both numbers from 0."""
    tab = crosstab(grid.cls, surveyed, grid.mask, columns=1 + n_profiles)[:, 1:]
    return [[int(c), int(p), round(float(tab[c, p]), 2)] for c, p in zip(*np.nonzero(tab))]


def describe_parcel(egrid: str) -> dict:
    """A federal parcel without any surveyed element: what kinds of ground it holds, and
    how much of it a farm declares or lies under a building right."""
    parcel = parcel_by_egrid(egrid)
    geom = parcel['geometry']
    grid = public_class_grid(geom, *public_layers(geom))
    areas = class_areas(grid.cls)
    m2 = lambda cells: round(float(cells.sum()) * CELL * CELL, 1)
    return {
        'egrid': egrid,
        'municipality': parcel['municipality'],
        'area_m2': m2(grid.mask),
        'kinds_m2': {k: round(float(areas[kind_rows(k)].sum()), 1) for k in KINDS},
        'farmed_m2': m2(on_grid(declared_farm_land(geom), grid)),
        'building_right_m2': m2(on_grid(building_rights(geom), grid)),
    }


def build_model(records: list[dict], profiles: list | None = None) -> dict:
    """The translation table learned on the given parcels (records of count_parcel) —
    what model/translation.json holds.  `area_m2` is the sum of their crosstabs,
    `shares` the same as shares per public class, every kind of ground at its average
    (hypothesis 1), `shares_where_maintained` the shares on ground someone maintains
    (hypothesis 2; what estimate.py multiplies by), `trees.ratio` the surveyed trees
    per tree crown of the public layer."""
    total = np.sum([r['crosstab'] for r in records], axis=0)
    # `profiles` lists the care profiles for areas as (name, category); with it the table
    # also says how a category divides into its profiles on every public class.
    profiles = [list(p) for p in profiles or []]
    category_of = [CATEGORIES.index(c) for _, c in profiles]
    # Whether a kind of ground is maintained is read per parcel: the parcel is the unit of the tool.
    tabs = [sum_tables([r]) for r in records]
    if LEAVE_OUT_DECLARED_FARM_LAND:  # what a farm declares is nobody's to maintain: not counted at all
        tabs = [t - sum_tables([r], 'farmed') for t, r in zip(tabs, records)]
    surveyed = sum(r['surveyed_trees'] for r in records)
    public = sum(r['public_trees'] for r in records)
    return {
        'layers': {'ground': GROUND_LAYER, 'trees_and_shrubs': WOODY_LAYER},
        'cell_m': CELL,
        'prior_m2': PRIOR_M2,
        'learned_on': {
            'parcels': len(records),
            'standorte': len({s for r in records for s in r['sites']}),
            'parcel_area_m2': round(float(total.sum())),
            'recorded_m2': round(float(total[:, 1:].sum())),
        },
        'public_classes': PUBLIC_CLASSES,
        'columns': COLUMNS,
        'area_m2': np.round(total, 1).tolist(),
        'shares': np.round(shares_from(total, PRIOR_M2), 5).tolist(),
        'shares_where_maintained': np.round(shares_where_maintained(tabs), 5).tolist(),
        'declared_farm_land_left_out': LEAVE_OUT_DECLARED_FARM_LAND,
        # the limits of what the table has seen: an estimate beyond them is flagged
        'largest_maintained_m2': largest_maintained(tabs),
        'largest_parcel_m2': round(max(float(t.sum()) for t in tabs), 1),
        'parcels_where_maintained': {k: sum(answers_from(t)[k] for t in tabs) for k in ASKED},
        'trees': {'surveyed': surveyed, 'public': public, 'ratio': round(surveyed / public, 4) if public else None},
        'profiles': profiles,
        # per public class (36) and profile: its share within its category
        'profile_shares': np.round(profile_shares(profile_table(records, len(profiles)), category_of), 4).tolist()
        if profiles
        else [],
    }


def main() -> None:
    utf8_output()
    survey = load_survey()
    tree_points = [p for p in survey['points'] if p['tree']]
    trees = tuple(np.array([t[k] for t in tree_points]) for k in ('x', 'y', 'count'))
    chosen, sites = learning_parcels(survey)
    print(f'{len(chosen)} surveyed parcels in federal ownership')

    records = []
    for n, p in enumerate(chosen, 1):
        try:
            r = count_parcel(p['egrid'], sites[p['fid']], survey, trees)
        except ParcelError as e:
            print(f'  skipped: {e}')
            continue
        records.append(r)
        recorded = float(np.sum(r['crosstab'])) - float(np.sum(r['crosstab'], axis=0)[0])
        print(
            f'  {n:3d}/{len(chosen)} {r["egrid"]} {str(r["municipality"])[:18]:18s} {r["area_m2"]:9.0f} m²  '
            f'recorded {recorded:8.0f} m²  covered {100 * r["ground_coverage"]:5.1f} %  '
            f'without outline {r["without_outline_m2"]:7.0f} m²  trees {r["surveyed_trees"]}/{r["public_trees"]}',
            flush=True,
        )

    # Federal parcels of the data set that carry no element: not surveyed, as far as anyone knows.
    unsurveyed = []
    for p in sorted(
        (p for p in survey['parcels'] if str(p.get('erp_ownership_type')) == '1' and p['fid'] not in sites),
        key=lambda p: p['egrid'],
    ):
        try:
            unsurveyed.append(describe_parcel(p['egrid']))
        except ParcelError as e:
            print(f'  skipped: {e}')
    print(f'{len(unsurveyed)} federal parcels without any element described')

    MODEL.mkdir(parents=True, exist_ok=True)
    (MODEL / 'crosstabs.json').write_text(
        json.dumps(
            {
                'public_classes': PUBLIC_CLASSES,
                'columns': COLUMNS,
                'cell_m': CELL,
                'profiles': survey['profiles'],  # the care profiles for areas: (name, category)
                'parcels': records,
                'parcels_without_elements': unsurveyed,
            }
        ),
        encoding='utf-8',
        newline='\n',
    )
    model = build_model(records, survey['profiles'])
    (MODEL / 'translation.json').write_text(
        json.dumps(model, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'
    )

    total = np.array(model['area_m2'])
    lo = model['learned_on']
    print(
        f'\nlearned on {lo["parcels"]} parcels of {lo["standorte"]} Standorte: '
        f'{lo["parcel_area_m2"] / 1e4:.1f} ha, of which {lo["recorded_m2"] / 1e4:.1f} ha in the inventory'
    )
    print(
        f'trees: {model["trees"]["surveyed"]} surveyed, {model["trees"]["public"]} in the public layer '
        f'(ratio {model["trees"]["ratio"]})'
    )
    print(
        f'ground without an outline in the service, recovered as the uncovered rest: '
        f'{sum(r["without_outline_m2"] for r in records) / 1e4:.2f} ha'
    )
    print('\npublic class                 ha   ' + '  '.join(f'{c[:9]:>9s}' for c in COLUMNS))
    for name, row in sorted(zip(PUBLIC_CLASSES, total), key=lambda x: -x[1].sum()):
        if row.sum() >= 500:
            print(f'{name:24s} {row.sum() / 1e4:6.2f}   ' + '  '.join(f'{100 * v / row.sum():8.0f}%' for v in row))


if __name__ == '__main__':
    main()
