"""Test hypothesis 3 (docs/PLAN.md): can the care profile of recorded ground be told from
the aerial image, the height above ground and the shape?

    python src/evaluate_profiles.py

Reads the surveyed cells with their features (profile_features.py; from cache/features)
and writes model/evaluation_profiles.json.  Two tests, both with the areas of a Standort
never split between learning and testing:
    A  outline given   the profile of every surveyed area, from what lies inside its outline
    B  no outline      the profile of every cell of 0.5 m on its own; summed per parcel
The yardstick is the table: the profiles the survey records on the public class beneath.
"""

from __future__ import annotations

import json

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold

import profile_features as pf
from config import CACHE, MODEL, utf8_output
from survey import load_survey
from table import CATEGORIES, WOODY_STATES

LIMIT = 0.60  # share of the area that has to be given its right profile
FOLDS = 6  # groups of Standorte
TREES = 300  # of the random forest; everything else as scikit-learn delivers it
# What the model of the plan gave before it was replaced (see `classifier`): shares of the area in its right profile.
PLANNED_MODEL = {
    'model': 'HistGradientBoostingClassifier, 200 rounds, learning rate 0.1',
    'outline_given': 0.11,
    'no_outline_per_parcel': 0.43,
    'fits_its_learning_areas': 0.17,
}
CELLS_PER_AREA = 60  # cells of one surveyed area used for learning, at most
SEED = 1
RECENT = 2022  # surveys from this year on are reported apart
QUANTITIES = [n for n in pf.FEATURES if n not in pf.CLASSES]  # the features that are numbers
VARIANTS = (
    ' kleinflächig',
    ' grossflächig',
    ', Höhe unter 1.5 m',
    ', Höhe über 1.5 m',
)  # of one profile by size or height


def classifier() -> RandomForestClassifier:
    """A random forest, as scikit-learn delivers it but for the number of trees.

    The plan named gradient-boosted trees (HistGradientBoostingClassifier, 200 rounds,
    learning rate 0.1).  That model does not fit this data: with 39 profiles, several of
    them on one to three areas, its scores run away (to 46 000 on the first fold) and it
    gets 17 % of its own learning areas right.  PLANNED_MODEL records what it gave.
    """
    return RandomForestClassifier(n_estimators=TREES, random_state=SEED, n_jobs=-1)


def without_variant(name: str) -> str:
    """A profile without its variant of size or height: «Blumenwiese kleinflächig» → «Blumenwiese»."""
    for v in VARIANTS:
        name = name.replace(v, '')
    return name


def right(true: np.ndarray, said: np.ndarray, weight: np.ndarray, level: np.ndarray | None = None) -> float:
    """The share of the area that is given its right class.  With `level`, a lookup
    from profile number to a coarser class, the two are compared at that level."""
    if level is not None:
        true, said = level[true], level[said]
    return round(float(weight[true == said].sum() / weight.sum()), 4)


def per_profile(true: np.ndarray, said: np.ndarray, weight: np.ndarray, profiles: list) -> dict:
    """Per profile: its surveyed area, the share of it found (recall) and the share of
    what is called so that is so (precision)."""
    out = {}
    for p, (name, cat) in enumerate(profiles):
        is_p, called_p = true == p, said == p
        if not is_p.any():
            continue
        hit = float(weight[is_p & called_p].sum())
        out[name] = {
            'category': cat,
            'surveyed_m2': round(float(weight[is_p].sum())),
            'found': round(hit / float(weight[is_p].sum()), 3),
            'pure': round(hit / float(weight[called_p].sum()), 3) if called_p.any() else None,
        }
    return out


def area_features(d: dict, survey: dict) -> tuple[np.ndarray, list[str]]:
    """Test A: one row per surveyed area — the mean and the spread of every quantity over
    its cells, the share of its cells on each ground group and under each woody state,
    and its size, mean width and compactness.  An area too small to hold the centre of a
    cell has only its shape."""
    n, order = len(survey['polys']), np.argsort(d['area'], kind='stable')
    area_sorted = d['area'][order]
    starts = np.searchsorted(area_sorted, np.arange(n))
    ends = np.searchsorted(area_sorted, np.arange(n), side='right')
    q = [pf.FEATURES.index(name) for name in QUANTITIES]
    group, woody = pf.FEATURES.index('ground_group'), pf.FEATURES.index('woody_state')
    n_groups, n_woody = 12, len(WOODY_STATES)
    rows = np.full((n, 2 * len(q) + n_groups + n_woody + 3), np.nan, 'float32')
    for i in range(n):
        cells = d['x'][order[starts[i] : ends[i]]]
        if len(cells):
            rows[i, : len(q)] = cells[:, q].mean(axis=0)
            rows[i, len(q) : 2 * len(q)] = cells[:, q].std(axis=0)
            rows[i, 2 * len(q) : 2 * len(q) + n_groups] = np.bincount(
                cells[:, group].astype(int), minlength=n_groups
            ) / len(cells)
            rows[i, 2 * len(q) + n_groups : -3] = np.bincount(cells[:, woody].astype(int), minlength=n_woody) / len(
                cells
            )
        g = survey['polys'][i]['geom']
        rows[i, -3:] = [
            np.log10(max(g.area, 0.01)),
            2 * g.area / max(g.length, 0.01),
            4 * np.pi * g.area / max(g.length, 0.01) ** 2,
        ]
    names = (
        [f'{name}_mean' for name in QUANTITIES]
        + [f'{name}_spread' for name in QUANTITIES]
        + [f'on_group_{k}' for k in range(n_groups)]
        + [f'under_{w}' for w in WOODY_STATES]
        + ['size', 'width', 'compactness']
    )
    return rows, names


def sources_of(names: list[str]) -> dict:
    """The columns of test A by where they come from."""
    of = lambda keep: [i for i, name in enumerate(names) if keep(name)]
    base = lambda name: name.rsplit('_', 1)[0]
    return {
        'image': of(lambda name: base(name) in pf.IMAGE_FEATURES),
        'height': of(lambda name: base(name) in pf.HEIGHT_FEATURES),
        'public layers': of(lambda name: name.startswith(('on_group_', 'under_', 'building_distance'))),
        'shape': of(lambda name: name in ('size', 'width', 'compactness')),
        'all': list(range(len(names))),
    }


def folds_of(site: np.ndarray) -> np.ndarray:
    """The fold of every surveyed area: FOLDS groups of whole Standorte."""
    fold = np.empty(len(site), int)
    for k, (_, test) in enumerate(GroupKFold(FOLDS).split(site, groups=site)):
        fold[test] = k
    return fold


def main_group_of(rows: np.ndarray, names: list[str]) -> np.ndarray:
    """The public ground group most of an area lies on (its number), −1 for an area
    without a cell.  `rows` and `names` as from area_features, missing values as −1."""
    shares = rows[:, [i for i, name in enumerate(names) if name.startswith('on_group_')]]
    return np.where((shares < 0).all(axis=1), -1, shares.argmax(axis=1))


def table_per_area(
    truth: np.ndarray, size: np.ndarray, main_group: np.ndarray, fold: np.ndarray, n_prof: int
) -> np.ndarray:
    """The yardstick of test A: for every area the profile with the most area on the
    ground group it mainly lies on, learned on the other folds."""
    said = np.empty(len(truth), int)
    for k in range(FOLDS):
        learn, test = fold != k, fold == k
        most = {
            g: np.bincount(
                truth[learn & (main_group == g)], weights=size[learn & (main_group == g)], minlength=n_prof
            ).argmax()
            for g in np.unique(main_group[learn])
        }
        overall = np.bincount(truth[learn], weights=size[learn], minlength=n_prof).argmax()
        said[test] = [most.get(g, overall) for g in main_group[test]]
    return said


def unit_features(x: np.ndarray, unit: np.ndarray) -> np.ndarray:
    """One row per unit — a group of cells numbered from 0 in `unit`: the mean and the
    spread of every quantity over its cells, the share of its cells on each ground group
    and under each woody state, and its size (log10 of its m²)."""
    n = int(unit.max()) + 1
    count = np.bincount(unit, minlength=n).astype(float)
    q = [pf.FEATURES.index(name) for name in QUANTITIES]
    mean = np.column_stack([np.bincount(unit, weights=x[:, i], minlength=n) for i in q]) / count[:, None]
    square = (
        np.column_stack([np.bincount(unit, weights=x[:, i].astype(float) ** 2, minlength=n) for i in q])
        / count[:, None]
    )
    shares = []
    for name, size in (('ground_group', 12), ('woody_state', len(WOODY_STATES))):
        k = np.zeros((n, size))
        np.add.at(k, (unit, x[:, pf.FEATURES.index(name)].astype(int)), 1)
        shares.append(k / count[:, None])
    return np.column_stack(
        [mean, np.sqrt(np.maximum(square - mean**2, 0)), *shares, np.log10(count * pf.CELL**2)]
    ).astype('float32')


def public_outlines(x: np.ndarray, polygon: np.ndarray, cell_truth: np.ndarray, cell_site: np.ndarray, cell_fold: np.ndarray,
                    n_prof: int, levels: dict) -> tuple[dict, np.ndarray]:  # fmt: skip
    """Test A with outlines anyone can have: every polygon of a public layer gets one
    profile.  `polygon` numbers the public polygon of every surveyed cell (−1: none).

    A unit is the part of a public polygon on the surveyed ground of one Standort.  The
    forest learns the profile that covers most of a unit, on the units of the other
    folds.  Returns the scores and the profile said per cell (−1 where no polygon).
    `ceiling` is what a classifier without error would reach with these outlines: every
    unit given the profile that covers most of it.
    """
    has = polygon >= 0
    _, unit = np.unique(polygon[has].astype(np.int64) * 1_000_000 + (cell_site[has] + 1), return_inverse=True)
    n = int(unit.max()) + 1
    rows = unit_features(x[has], unit)
    counts = np.zeros((n, n_prof))
    np.add.at(counts, (unit, cell_truth[has]), 1)
    most = counts.argmax(axis=1)  # the profile that covers most of a unit
    unit_fold = np.zeros(n, int)
    unit_fold[unit] = cell_fold[has]
    guess = np.empty(n, int)
    for k in range(FOLDS):
        learn, test = unit_fold != k, unit_fold == k
        if test.any():
            guess[test] = classifier().fit(rows[learn], most[learn]).predict(rows[test])
    said, best = np.full(len(polygon), -1), np.full(len(polygon), -1)
    said[has], best[has] = guess[unit], most[unit]
    ones = np.ones(len(polygon))
    wrong_where_none = lambda g: np.where(g < 0, n_prof, g)  # a cell without a polygon counts as wrong
    padded = {name: np.r_[level, level.max() + 1] for name, level in levels.items()}
    scores = {
        'polygons': int(len(np.unique(polygon[has]))),
        'units': n,
        'cells_with_a_polygon': round(float(has.mean()), 4),
        'right': right(cell_truth, wrong_where_none(said), ones),
        'ceiling': right(cell_truth, wrong_where_none(best), ones),
        'right_where_there_is_a_polygon': right(cell_truth[has], said[has], ones[has]),
        'ceiling_where_there_is_a_polygon': right(cell_truth[has], best[has], ones[has]),
        **{f'right_{name}': right(cell_truth, wrong_where_none(said), ones, level) for name, level in padded.items()},
    }
    return scores, said


def jev_probabilities(profiles: list, n_areas: int) -> np.ndarray | None:
    """What Jev answered for every surveyed area (evaluate_profiles_jev.py): the
    probability it gave each profile, areas × profiles.  None unless every area was asked."""
    number = {name: i for i, (name, _) in enumerate(profiles)}
    out = np.zeros((n_areas, len(profiles)), 'float32')
    for i in range(n_areas):
        f = CACHE / 'jev' / f'{i}.json'
        if not f.exists():
            return None
        for name, value in json.loads(f.read_text(encoding='utf-8'))['answers']['profile']['probabilities'].items():
            out[i, number[name]] = value
    return out


def evaluate(d: dict, survey: dict, outlines: dict | None = None) -> tuple[dict, dict]:
    """The content of model/evaluation_profiles.json."""
    polys, profiles = survey['polys'], survey['profiles']
    n_prof = len(profiles)
    category = np.array([CATEGORIES.index(c) for _, c in profiles])
    merged_names = sorted({without_variant(name) for name, _ in profiles})
    merged = np.array([merged_names.index(without_variant(name)) for name, _ in profiles])
    site = np.array([q['site'] if q['site'] is not None else -1 for q in polys])
    truth = np.array([q['profile'] for q in polys])
    size = np.array([q['geom'].area for q in polys])  # m², the weight of an area
    year = np.array([int((survey['sites'].get(s) or {}).get('surveyed_at', '0')[:4] or 0) for s in site])
    # The folds: whole Standorte, the same for both tests.
    fold = folds_of(site)

    # ── Test A: the outline given ───────────────────────────────────────────
    rows, names = area_features(d, survey)
    rows = np.nan_to_num(rows, nan=-1.0)  # an area without a cell has only its shape: −1 stands for «no value»
    sources = sources_of(names)
    said_a = {s: np.empty(len(polys), int) for s in sources}
    table_a = table_per_area(truth, size, main_group_of(rows, names), fold, n_prof)
    for k in range(FOLDS):
        learn, test = fold != k, fold == k
        for s, cols in sources.items():
            said_a[s][test] = classifier().fit(rows[learn][:, cols], truth[learn]).predict(rows[test][:, cols])
    a = {
        'areas': len(polys),
        'surveyed_m2': round(float(size.sum())),
        'right': right(truth, said_a['all'], size),
        'right_by_number_of_areas': right(truth, said_a['all'], np.ones(len(polys))),
        'table': right(truth, table_a, size),
        'right_category': right(truth, said_a['all'], size, category),
        'right_without_variants': right(truth, said_a['all'], size, merged),
        'table_category': right(truth, table_a, size, category),
        'by_source': {s: right(truth, said_a[s], size) for s in sources},
        'by_period': {
            label: {
                'areas': int(keep.sum()),
                'right': right(truth[keep], said_a['all'][keep], size[keep]),
                'table': right(truth[keep], table_a[keep], size[keep]),
            }
            for label, keep in (
                (f'surveyed from {RECENT}', year >= RECENT),
                (f'surveyed before {RECENT}', year < RECENT),
            )
        },  # fmt: skip
        'profiles': per_profile(truth, said_a['all'], size, profiles),
    }
    a['holds'] = bool(a['right'] >= LIMIT and a['right'] > a['table'])
    # The same forest, also given what Jev answered for the area: does a model that reads the image add anything?
    kept = {'per_area': said_a['all'], 'table_per_area': table_a}
    jev = jev_probabilities(profiles, len(polys))
    if jev is not None:
        both, with_jev = np.hstack([rows, jev]), np.empty(len(polys), int)
        for k in range(FOLDS):
            learn, test = fold != k, fold == k
            with_jev[test] = classifier().fit(both[learn], truth[learn]).predict(both[test])
        a['jev_alone'] = right(truth, jev.argmax(axis=1), size)
        a['forest_with_the_answers_of_jev'] = right(truth, with_jev, size)
        a['forest_with_the_answers_of_jev_category'] = right(truth, with_jev, size, category)
        kept['per_area_with_jev'] = with_jev

    # ── Test B: no outline, cell by cell ────────────────────────────────────
    x, cell_truth, cell_area = d['x'], d['profile'].astype(int), d['area']
    cell_fold = fold[cell_area]
    classes = [pf.FEATURES.index(name) for name in pf.CLASSES]
    public_class = (x[:, classes[0]] * len(WOODY_STATES) + x[:, classes[1]]).astype(int)  # as in table.py, from 0
    rng = np.random.default_rng(SEED)
    # At most CELLS_PER_AREA cells of an area for learning: a random rank within each area.
    rank = np.empty(len(cell_area), int)
    order = np.lexsort((rng.random(len(cell_area)), cell_area))
    first = np.r_[0, np.flatnonzero(np.diff(cell_area[order])) + 1]
    rank[order] = np.arange(len(order)) - np.repeat(first, np.diff(np.r_[first, len(order)]))
    sampled = rank < CELLS_PER_AREA
    said_b = np.empty(len(cell_truth), int)
    table_mix = np.zeros((len(cell_truth), n_prof), 'float32')  # per cell: the table's shares of the profiles
    for k in range(FOLDS):
        learn, test = cell_fold != k, cell_fold == k
        model = classifier().fit(x[learn & sampled], cell_truth[learn & sampled])
        said_b[test] = model.predict(x[test])
        counts = np.zeros((public_class.max() + 1, n_prof))
        np.add.at(counts, (public_class[learn], cell_truth[learn]), 1)
        overall = counts.sum(axis=0) / counts.sum()
        shares = (counts + 1e-9 * overall) / (
            counts.sum(axis=1, keepdims=True) + 1e-9
        )  # a class never seen: the overall mix
        table_mix[test] = shares[public_class[test]]
    cell_m2 = pf.CELL * pf.CELL
    ones = np.ones(len(cell_truth))
    # Per parcel: m² per profile, surveyed, by the cells called so, and by the table.
    parcel = np.array([q['parcel'] if q['parcel'] is not None else -1 for q in polys])[cell_area]
    ids = np.unique(parcel[parcel >= 0])
    row_of = {p: i for i, p in enumerate(ids)}
    rows_p = np.array([row_of.get(p, -1) for p in parcel])
    on = rows_p >= 0
    surveyed, called, by_table = (np.zeros((len(ids), n_prof)) for _ in range(3))
    np.add.at(surveyed, (rows_p[on], cell_truth[on]), cell_m2)
    np.add.at(called, (rows_p[on], said_b[on]), cell_m2)
    np.add.at(by_table, rows_p[on], table_mix[on] * cell_m2)

    def in_right_profile(estimated: np.ndarray, level: np.ndarray | None = None) -> tuple[float, float]:
        """Over the parcels: 1 − Σ|estimated − surveyed| / (2 × surveyed), as the
        area-weighted mean and for the median parcel; at a coarser `level` if given."""
        t, e = surveyed, estimated
        if level is not None:
            fold_up = np.zeros((n_prof, level.max() + 1))
            fold_up[np.arange(n_prof), level] = 1
            t, e = t @ fold_up, e @ fold_up
        miss, total = np.abs(e - t).sum(axis=1) / 2, t.sum(axis=1)
        return round(float(1 - miss.sum() / total.sum()), 4), round(float(np.median(1 - miss / total)), 4)

    recent_parcel = np.array([np.median(year[cell_area[on][rows_p[on] == i]]) >= RECENT for i in range(len(ids))])
    b = {
        'cells': len(cell_truth),
        'surveyed_m2': round(len(cell_truth) * cell_m2),
        'cells_learned_on_per_fold': int((sampled).sum() * (FOLDS - 1) / FOLDS),
        'parcels': len(ids),
        'right_per_parcel': in_right_profile(called)[0],
        'right_median_parcel': in_right_profile(called)[1],
        'table_per_parcel': in_right_profile(by_table)[0],
        'table_median_parcel': in_right_profile(by_table)[1],
        'right_per_cell': right(cell_truth, said_b, ones),
        'right_category_per_parcel': in_right_profile(called, category)[0],
        'table_category_per_parcel': in_right_profile(by_table, category)[0],
        'right_without_variants_per_parcel': in_right_profile(called, merged)[0],
        'by_period': {},
        'profiles': per_profile(cell_truth, said_b, ones * cell_m2, profiles),
    }
    for label, keep in ((f'surveyed from {RECENT}', recent_parcel), (f'surveyed before {RECENT}', ~recent_parcel)):
        if keep.any():
            miss = lambda e: float(np.abs(e[keep] - surveyed[keep]).sum() / 2)
            total = float(surveyed[keep].sum())
            b['by_period'][label] = {'parcels': int(keep.sum()), 'right_per_parcel': round(1 - miss(called) / total, 4),
                                     'table_per_parcel': round(1 - miss(by_table) / total, 4)}  # fmt: skip
    b['holds'] = bool(b['right_per_parcel'] >= LIMIT and b['right_per_parcel'] > b['table_per_parcel'])

    # ── Outlines anyone can have: one profile per public polygon ─────────────
    c = {}
    for source, label in (('habitat', 'habitat map'), ('land_cover', 'land cover')):
        if outlines is not None:
            c[label], kept[f'per_cell_{source}'] = public_outlines(
                x,
                outlines[source],
                cell_truth,
                site[cell_area],
                cell_fold,
                n_prof,
                {'category': category, 'without_variants': merged},
            )
    kept['per_cell'] = said_b
    result = {
        'hypothesis': 3, 'limit': LIMIT, 'folds': FOLDS, 'model': f'random forest, {TREES} trees', 'planned_model': PLANNED_MODEL,
        'features': pf.FEATURES, 'tiles': d['tiles'], 'tiles_left_out': d['failed'],
        'areas_with_a_cell': int(len(np.unique(d['area']))),
        'outline_given': a, 'no_outline': b, 'public_outlines': c,
    }  # fmt: skip
    return result, kept


def report(result: dict) -> None:
    """Print the result of `evaluate`."""
    pc = lambda v: '  –' if v is None else f'{100 * v:.0f} %'
    a, b = result['outline_given'], result['no_outline']
    print(f'{a["areas"]} surveyed areas, {a["surveyed_m2"] / 1e4:.1f} ha; {b["cells"]} cells of 0.5 m; {result["tiles"]} tiles, '
          f'{result["tiles_left_out"]} left out; {result["folds"]} folds of whole Standorte.  Limit: {pc(result["limit"])} of the area '
          'in its right profile, and more than the table.')  # fmt: skip
    print(f'\nA — outline given: {pc(a["right"])} of the area in its right profile (table {pc(a["table"])}; by number of areas '
          f'{pc(a["right_by_number_of_areas"])}).  Holds: {"yes" if a["holds"] else "no"}')  # fmt: skip
    print(f'    without the variants of size and height {pc(a["right_without_variants"])}; right category {pc(a["right_category"])} '
          f'(table {pc(a["table_category"])})')  # fmt: skip
    print('    by source alone: ' + ', '.join(f'{s} {pc(v)}' for s, v in a['by_source'].items()))
    print(
        '    '
        + '; '.join(
            f'{label}: {pc(v["right"])} (table {pc(v["table"])}, {v["areas"]} areas)'
            for label, v in a['by_period'].items()
        )
    )
    print(f'\nB — no outline, per parcel: {pc(b["right_per_parcel"])} of the area in its right profile (table {pc(b["table_per_parcel"])}); '
          f'median parcel {pc(b["right_median_parcel"])} (table {pc(b["table_median_parcel"])}); {b["parcels"]} parcels.  '
          f'Holds: {"yes" if b["holds"] else "no"}')  # fmt: skip
    print(f'    per cell {pc(b["right_per_cell"])}; without the variants {pc(b["right_without_variants_per_parcel"])}; right category '
          f'{pc(b["right_category_per_parcel"])} (table {pc(b["table_category_per_parcel"])})')  # fmt: skip
    print('    ' + '; '.join(f'{label}: {pc(v["right_per_parcel"])} (table {pc(v["table_per_parcel"])}, {v["parcels"]} parcels)'
                             for label, v in b['by_period'].items()))  # fmt: skip
    if 'forest_with_the_answers_of_jev' in a:
        print(
            f'\nA with Jev: Jev alone {pc(a["jev_alone"])}; the forest also given its answers {pc(a["forest_with_the_answers_of_jev"])} '
            f'(category {pc(a["forest_with_the_answers_of_jev_category"])})'
        )
    for label, s in result['public_outlines'].items():
        print(
            f'\nOne profile per polygon of the {label}: {pc(s["right"])} of the surveyed area in its right profile; ceiling with these '
            f'outlines {pc(s["ceiling"])}; category {pc(s["right_category"])}; without the variants {pc(s["right_without_variants"])}; '
            f'{s["polygons"]} polygons, under {pc(s["cells_with_a_polygon"])} of the surveyed cells '
            f'(there: {pc(s["right_where_there_is_a_polygon"])}, ceiling {pc(s["ceiling_where_there_is_a_polygon"])})'
        )
    print(f'\n{"profile":44s}{"surveyed":>10s} | {"A found":>8s} {"A pure":>7s} | {"B found":>8s} {"B pure":>7s}')
    for name, v in sorted(a['profiles'].items(), key=lambda kv: -kv[1]['surveyed_m2']):
        w = b['profiles'].get(name, {})
        print(
            f'{name[:44]:44s}{v["surveyed_m2"] / 1e4:8.2f} ha | {pc(v["found"]):>8s} {pc(v["pure"]):>7s} | {pc(w.get("found")):>8s} {pc(w.get("pure")):>7s}'
        )


def main() -> None:
    utf8_output()
    survey = load_survey()
    result, said = evaluate(pf.load(survey), survey, pf.load_outlines(survey))
    # what was said per surveyed area (test A) and per cell (test B), in the order of pf.load: for profile_figures.py
    np.savez_compressed(CACHE / 'profile_predictions.npz', **said)
    (MODEL / 'evaluation_profiles.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'
    )
    report(result)


if __name__ == '__main__':
    main()
