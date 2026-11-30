"""Test hypothesis 3 (docs/PLAN.md): can the care profile of recorded ground be told from
the aerial image, the height above ground and the shape?

    python -m greeninv.profiles.evaluate

Reads the surveyed cells with their features (profiles/features.py; from cache/features)
and writes model/evaluation_profiles.json.  Two tests:
    A  outline given   the profile of every surveyed area, from what lies inside its outline
    B  no outline      the profile of every cell of 0.5 m on its own; summed per parcel
and test A again with the polygons of two public layers in place of the surveyed outline.
The yardstick is the table: the profiles the survey records on the public class beneath.

Three rules hold for every figure:
- What is learned on and what is tested never share a Standort — nor a parcel: Standorte
  that share one are left out together (`units_of`), as in evaluate/leave_out.py.
- A forest is grown once per seed of SEEDS; a figure is the mean, with the lowest and the
  highest beside it.  One seed is one draw.
- Beside every figure of the forest stands the table's on the same ground.
"""

from __future__ import annotations

import io
import json
import platform
import warnings

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold

from greeninv.core.config import CACHE, MODEL, save_bytes, save_text, utf8_output
from greeninv.core.table import CATEGORIES, GROUND_GROUPS, WOODY_STATES
from greeninv.data.survey import load_survey
from greeninv.profiles import features as pf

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
SEEDS = (1, 2, 3, 4, 5)  # every forest is grown once per seed
PREDICT_AT_ONCE = 20_000  # cells a forest is asked about at a time: keeps the memory of test B near one forest
RECENT = 2022  # surveys from this year on are reported apart
QUANTITIES = [n for n in pf.FEATURES if n not in pf.CLASSES]  # the features that are numbers
VARIANTS = (
    ' kleinflächig',
    ' grossflächig',
    ', Höhe unter 1.5 m',
    ', Höhe über 1.5 m',
)  # of one profile by size or height


def classifier(seed: int = SEEDS[0]) -> RandomForestClassifier:
    """A random forest, as scikit-learn delivers it but for the number of trees.

    The plan named gradient-boosted trees (HistGradientBoostingClassifier, 200 rounds,
    learning rate 0.1).  That model does not fit this data: with 39 profiles, several of
    them on one to three areas, its scores run away (to 46 000 on the first fold) and it
    gets 17 % of its own learning areas right.  PLANNED_MODEL records what it gave.
    """
    return RandomForestClassifier(n_estimators=TREES, random_state=seed, n_jobs=-1)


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
    n_groups, n_woody = len(GROUND_GROUPS), len(WOODY_STATES)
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


def units_of(site: np.ndarray, parcel: np.ndarray) -> np.ndarray:
    """What is left out together, numbered from 0, for every surveyed area: its Standort —
    and every Standort that shares a parcel with it, as in core.model.leave_out_units.  The
    grounds of the Bundeshaus are six Standorte on shared parcels: split between learning
    and testing, each would be tested on a table that has seen its neighbours on the
    same parcel.  −1 stands for «none»; an area with neither Standort nor parcel is a
    unit of its own."""
    parent: dict = {}

    def find(s):
        """The root of the unit a node belongs to (union-find)."""
        parent.setdefault(s, s)
        while parent[s] != s:
            parent[s] = parent[parent[s]]
            s = parent[s]
        return s

    # a node per Standort and per parcel; an area ties its Standort to its parcel
    nodes = []
    for i, (s, p) in enumerate(zip(site.tolist(), parcel.tolist())):
        a = ('site', s) if s >= 0 else None
        b = ('parcel', p) if p >= 0 else None
        if a and b:
            parent[find(a)] = find(b)
        nodes.append(a or b or ('area', i))
    return np.unique([str(find(node)) for node in nodes], return_inverse=True)[1]


def folds_of(unit: np.ndarray) -> np.ndarray:
    """The fold of every surveyed area: FOLDS groups of whole units (`units_of`)."""
    fold = np.empty(len(unit), int)
    for k, (_, test) in enumerate(GroupKFold(FOLDS).split(unit, groups=unit)):
        fold[test] = k
    return fold


def over_seeds(values) -> dict:
    """A figure that depends on the seed of the forest: its mean over SEEDS, and the
    lowest and the highest.  One seed alone is one draw: the published 42 % of the first
    run was the highest of ten."""
    values = [float(v) for v in values]
    return {'mean': round(float(np.mean(values)), 4), 'lowest': round(min(values), 4), 'highest': round(max(values), 4)}


def main_group_of(rows: np.ndarray, names: list[str]) -> np.ndarray:
    """The public ground group most of an area lies on (its number), −1 for an area
    without a cell.  `rows` and `names` as from area_features, missing values as −1."""
    shares = rows[:, [i for i, name in enumerate(names) if name.startswith('on_group_')]]
    return np.where((shares < 0).all(axis=1), -1, shares.argmax(axis=1))


def most_frequent(group: np.ndarray, value: np.ndarray, n_groups: int, n_values: int) -> np.ndarray:
    """Per group the value most of its members have; −1 for a group without a member."""
    counts = np.bincount(group * n_values + value, minlength=n_groups * n_values).reshape(n_groups, n_values)
    return np.where(counts.sum(axis=1) > 0, counts.argmax(axis=1), -1)


def table_per_area(
    truth: np.ndarray, size: np.ndarray, main_group: np.ndarray, fold: np.ndarray, n_prof: int
) -> np.ndarray:
    """The yardstick of test A: for every area the profile with the most area on the
    public ground it mainly lies on (`main_group`: a ground group, or a public class),
    learned on the other folds."""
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


def drawn_again(hit_a: np.ndarray, hit_b: np.ndarray, weight: np.ndarray, unit: np.ndarray, draws: int = 2000) -> dict:
    """How firm «a is more often right than b» is against the choice of Standorte: the
    units are drawn again with replacement, `draws` times.  `hit_a`, `hit_b`: per area the
    share of the runs in which it was given its right profile."""
    n = int(unit.max()) + 1
    w = np.bincount(unit, weights=weight, minlength=n)
    a = np.bincount(unit, weights=weight * hit_a, minlength=n)
    b = np.bincount(unit, weights=weight * hit_b, minlength=n)
    pick = np.random.default_rng(SEEDS[0]).integers(0, n, (draws, n))
    diff = (a[pick].sum(axis=1) - b[pick].sum(axis=1)) / w[pick].sum(axis=1)
    return {
        'difference': round(float((a.sum() - b.sum()) / w.sum()), 4),
        'interval_95': [round(float(v), 4) for v in np.percentile(diff, [2.5, 97.5])],
        'share_of_draws_not_above': round(float((diff <= 0).mean()), 3),
        'units': n,
        'draws': draws,
    }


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
    for name, size in (('ground_group', len(GROUND_GROUPS)), ('woody_state', len(WOODY_STATES))):
        k = np.bincount(unit * size + x[:, pf.FEATURES.index(name)].astype(int), minlength=n * size)
        shares.append(k.reshape(n, size) / count[:, None])
    return np.column_stack(
        [mean, np.sqrt(np.maximum(square - mean**2, 0)), *shares, np.log10(count * pf.CELL**2)]
    ).astype('float32')


def public_outlines(
    x: np.ndarray, polygon: np.ndarray, cell_truth: np.ndarray, cell_fold: np.ndarray, n_prof: int, levels: dict
) -> tuple[dict, np.ndarray]:
    """Test A with outlines anyone can have: every polygon of a public layer gets one
    profile.  `polygon` numbers the public polygon of every surveyed cell (−1: none).

    A unit is the part of a public polygon on the surveyed ground of one fold: what is
    tested of a polygon gets one profile.  The forest learns the profile that covers
    most of a unit on the units of the other folds — without those of a polygon that is
    itself tested, so that no polygon is learned on and tested.  Scored per cell; a cell
    without a polygon counts as wrong.

    Beside it, on the same units: `table`, the most frequent profile on the ground group
    a unit mainly lies on; and `ceiling`, what a classifier without error would reach
    with these polygons — every polygon given the profile that covers most of it.
    Returns the scores (means over SEEDS) and the profile said per cell by the first
    seed (−1 where no polygon).
    """
    has = polygon >= 0
    of_polygon, number = np.unique(polygon[has], return_inverse=True)
    _, unit = np.unique(number.astype(np.int64) * FOLDS + cell_fold[has], return_inverse=True)
    n = int(unit.max()) + 1
    rows = unit_features(x[has], unit)
    most = most_frequent(unit, cell_truth[has], n, n_prof)  # the profile that covers most of a unit
    unit_fold, unit_polygon = np.zeros(n, int), np.zeros(n, int)
    unit_fold[unit], unit_polygon[unit] = cell_fold[has], number
    cells = np.bincount(unit, minlength=n)
    group = most_frequent(unit, x[has][:, pf.FEATURES.index('ground_group')].astype(int), n, len(GROUND_GROUPS))
    guess, table = np.empty((len(SEEDS), n), int), np.empty(n, int)
    for k in range(FOLDS):
        test = unit_fold == k
        learn = ~test & ~np.isin(unit_polygon, unit_polygon[test])
        if not test.any():
            continue
        for s, seed in enumerate(SEEDS):
            guess[s, test] = classifier(seed).fit(rows[learn], most[learn]).predict(rows[test])
        on_group = {
            g: np.bincount(most[learn & (group == g)], weights=cells[learn & (group == g)], minlength=n_prof).argmax()
            for g in np.unique(group[learn])
        }
        overall = np.bincount(most[learn], weights=cells[learn], minlength=n_prof).argmax()
        table[test] = [on_group.get(g, overall) for g in group[test]]
    best = most_frequent(number, cell_truth[has], len(of_polygon), n_prof)[number]  # per whole polygon

    ones = np.ones(len(polygon))
    padded = {name: np.r_[level, level.max() + 1] for name, level in levels.items()}

    def per_cell(per_unit_or_cell: np.ndarray, of_units: bool = True) -> np.ndarray:
        """Per surveyed cell; a cell without a polygon gets a profile of its own, which is wrong."""
        out = np.full(len(polygon), n_prof)
        out[has] = per_unit_or_cell[unit] if of_units else per_unit_or_cell
        return out

    said = [per_cell(g) for g in guess]
    scores = {
        'polygons': len(of_polygon),
        'units': n,
        'polygons_in_more_than_one_fold': int((np.bincount(unit_polygon) > 1).sum()),
        'cells_with_a_polygon': round(float(has.mean()), 4),
        'right': over_seeds(right(cell_truth, s, ones) for s in said)['mean'],
        'right_over_seeds': over_seeds(right(cell_truth, s, ones) for s in said),
        'table': right(cell_truth, per_cell(table), ones),
        'ceiling': right(cell_truth, per_cell(best, of_units=False), ones),
        'right_where_there_is_a_polygon': over_seeds(right(cell_truth[has], s[has], ones[has]) for s in said)['mean'],
        'ceiling_where_there_is_a_polygon': right(cell_truth[has], best, ones[has]),
        **{
            f'right_{name}': over_seeds(right(cell_truth, s, ones, level) for s in said)['mean']
            for name, level in padded.items()
        },
    }
    return scores, np.where(has, said[0], -1)


def jev_probabilities(profiles: list, n_areas: int, survey: dict | None = None) -> np.ndarray | None:
    """What Jev answered for every surveyed area (profiles/evaluate_jev.py): the
    probability it gave each profile, areas × profiles.  None unless every area was
    asked — and unless the answers were given for this survey: they are kept by the
    number of the area, which means another area in another survey."""
    made_for = CACHE / 'jev' / 'survey.txt'
    if (
        survey is not None
        and made_for.exists()
        and made_for.read_text(encoding='utf-8').strip() != pf.survey_stamp(survey)
    ):
        return None
    number = {name: i for i, (name, _) in enumerate(profiles)}
    out = np.zeros((n_areas, len(profiles)), 'float32')
    for i in range(n_areas):
        f = CACHE / 'jev' / f'{i}.json'
        if not f.exists():
            return None
        for name, value in json.loads(f.read_text(encoding='utf-8'))['answers']['profile']['probabilities'].items():
            out[i, number[name]] = value
    return out


def evaluate(d: dict, survey: dict, outlines: dict | None = None, progress=None) -> tuple[dict, dict]:
    """The content of model/evaluation_profiles.json, and what was said per area and per
    cell by the first seed, for the pictures."""
    say = progress or (lambda s: None)
    polys, profiles = survey['polys'], survey['profiles']
    n_areas, n_prof = len(polys), len(profiles)
    category = np.array([CATEGORIES.index(c) for _, c in profiles])
    merged_names = sorted({without_variant(name) for name, _ in profiles})
    merged = np.array([merged_names.index(without_variant(name)) for name, _ in profiles])
    site = np.array([q['site'] if q['site'] is not None else -1 for q in polys])
    parcel = np.array([q['parcel'] if q['parcel'] is not None else -1 for q in polys])
    truth = np.array([q['profile'] for q in polys])
    size = np.array([q['geom'].area for q in polys])  # m², the weight of an area
    year = np.array([int((survey['sites'].get(s) or {}).get('surveyed_at', '0')[:4] or 0) for s in site])
    # The folds: whole units — Standorte, those that share a parcel together — the same for every test.
    unit = units_of(site, parcel)
    fold = folds_of(unit)
    x, cell_truth, cell_area = d['x'], d['profile'].astype(int), d['area']
    classes = [pf.FEATURES.index(name) for name in pf.CLASSES]
    public_class = (x[:, classes[0]] * len(WOODY_STATES) + x[:, classes[1]]).astype(int)  # as in core/table.py, from 0
    n_classes = len(GROUND_GROUPS) * len(WOODY_STATES)
    mean_of = lambda values: over_seeds(values)['mean']

    # ── Test A: the outline given ───────────────────────────────────────────
    rows, names = area_features(d, survey)
    rows = np.nan_to_num(rows, nan=-1.0)  # an area without a cell has only its shape: −1 stands for «no value»
    sources = sources_of(names)
    # Two yardsticks: the ground group an area mainly lies on (12), and — as the plan words it — its public
    # class (36: ground group × open, shrub, tree).  The first is the stronger one and the one the limit is held to.
    table_a = table_per_area(truth, size, main_group_of(rows, names), fold, n_prof)
    table_by_class = table_per_area(
        truth, size, most_frequent(cell_area, public_class, n_areas, n_classes), fold, n_prof
    )
    said_a = np.empty((len(SEEDS), n_areas), int)
    by_source = {s: np.empty(n_areas, int) for s in sources if s != 'all'}  # one seed: what each source gives alone
    for k in range(FOLDS):
        learn, test = fold != k, fold == k
        for s, seed in enumerate(SEEDS):
            said_a[s, test] = classifier(seed).fit(rows[learn], truth[learn]).predict(rows[test])
        for s, cols in sources.items():
            if s != 'all':
                by_source[s][test] = classifier().fit(rows[learn][:, cols], truth[learn]).predict(rows[test][:, cols])
    say('test A done')
    pooled = lambda runs, values: np.tile(values, len(runs))  # one value per area, for the runs set end to end
    a = {
        'areas': n_areas,
        'surveyed_m2': round(float(size.sum())),
        'right': mean_of(right(truth, s, size) for s in said_a),
        'right_over_seeds': over_seeds(right(truth, s, size) for s in said_a),
        'right_by_number_of_areas': mean_of(right(truth, s, np.ones(n_areas)) for s in said_a),
        'table': right(truth, table_a, size),
        'table_by_public_class': right(truth, table_by_class, size),
        # is «more than the table» more than the choice of Standorte?
        'more_than_the_table': drawn_again(
            (said_a == truth).mean(axis=0), (table_a == truth).astype(float), size, unit
        ),
        'right_category': mean_of(right(truth, s, size, category) for s in said_a),
        'right_without_variants': mean_of(right(truth, s, size, merged) for s in said_a),
        'table_category': right(truth, table_a, size, category),
        'table_without_variants': right(truth, table_a, size, merged),
        'by_source': {
            **{s: right(truth, said, size) for s, said in by_source.items()},
            'all': right(truth, said_a[0], size),
            'the table on the public layers': right(truth, table_a, size),
        },
        'by_period': {
            label: {
                'areas': int(keep.sum()),
                'right': mean_of(right(truth[keep], s[keep], size[keep]) for s in said_a),
                'right_over_seeds': over_seeds(right(truth[keep], s[keep], size[keep]) for s in said_a),
                'table': right(truth[keep], table_a[keep], size[keep]),
            }
            for label, keep in (
                (f'surveyed from {RECENT}', year >= RECENT),
                (f'surveyed before {RECENT}', year < RECENT),
            )
        },
        # found and pure over all seeds together; `found_over_seeds`: how far the first moves from seed to seed
        'profiles': per_profile(pooled(said_a, truth), said_a.ravel(), pooled(said_a, size), profiles),
        'table_profiles': per_profile(truth, table_a, size, profiles),
    }
    number = {name: i for i, (name, _) in enumerate(profiles)}
    for name, row in a['profiles'].items():
        p = number[name]
        row['found_over_seeds'] = over_seeds(right(truth[truth == p], s[truth == p], size[truth == p]) for s in said_a)
    a['holds'] = bool(a['right'] >= LIMIT and a['right'] > a['table'])
    # The same forest, also given what Jev answered for the area: does a model that reads the image add anything?
    kept = {'per_area': said_a[0], 'per_area_seeds': said_a, 'table_per_area': table_a, 'fold_per_area': fold}
    jev = jev_probabilities(profiles, n_areas, survey)
    if jev is not None:
        both, with_jev = np.hstack([rows, jev]), np.empty((len(SEEDS), n_areas), int)
        for k in range(FOLDS):
            learn, test = fold != k, fold == k
            for s, seed in enumerate(SEEDS):
                with_jev[s, test] = classifier(seed).fit(both[learn], truth[learn]).predict(both[test])
        a['jev_alone'] = right(truth, jev.argmax(axis=1), size)
        a['forest_with_the_answers_of_jev'] = mean_of(right(truth, s, size) for s in with_jev)
        a['forest_with_the_answers_of_jev_over_seeds'] = over_seeds(right(truth, s, size) for s in with_jev)
        a['forest_with_the_answers_of_jev_category'] = mean_of(right(truth, s, size, category) for s in with_jev)
        # seed by seed: the same forest with and without the answers
        a['lift_from_the_answers_of_jev'] = over_seeds(
            right(truth, w, size) - right(truth, s, size) for w, s in zip(with_jev, said_a)
        )
        kept['per_area_with_jev'] = with_jev[0]
        say('test A with the answers of Jev done')

    # ── Test B: no outline, cell by cell ────────────────────────────────────
    cell_fold = fold[cell_area]
    cell_m2 = pf.CELL * pf.CELL
    ones = np.ones(len(cell_truth))
    # The table: per public class the shares of the profiles (its mix) and the most frequent one, on the other folds.
    table_mix = np.zeros((len(cell_truth), n_prof), 'float32')
    table_b = np.empty(len(cell_truth), int)
    for k in range(FOLDS):
        learn, test = cell_fold != k, cell_fold == k
        counts = np.bincount(public_class[learn] * n_prof + cell_truth[learn], minlength=n_classes * n_prof)
        counts = counts.reshape(n_classes, n_prof).astype(float)
        overall = counts.sum(axis=0) / counts.sum()
        shares = (counts + 1e-9 * overall) / (counts.sum(axis=1, keepdims=True) + 1e-9)  # never seen: the overall mix
        table_mix[test] = shares[public_class[test]]
        table_b[test] = shares.argmax(axis=1)[public_class[test]]
    # The forest: at most CELLS_PER_AREA cells of an area for learning, a new draw with every seed.
    said_b = np.empty((len(SEEDS), len(cell_truth)), 'int16')
    learned_on = []
    order_by_area = np.argsort(cell_area, kind='stable')
    first = np.r_[0, np.flatnonzero(np.diff(cell_area[order_by_area])) + 1]
    for s, seed in enumerate(SEEDS):
        # a random rank within each area
        order = np.lexsort((np.random.default_rng(seed).random(len(cell_area)), cell_area))
        rank = np.empty(len(cell_area), int)
        rank[order] = np.arange(len(order)) - np.repeat(first, np.diff(np.r_[first, len(order)]))
        sampled = rank < CELLS_PER_AREA
        for k in range(FOLDS):
            learn, test = (cell_fold != k) & sampled, np.flatnonzero(cell_fold == k)
            learned_on.append(int(learn.sum()))
            model = None  # let the last forest go before the next is grown: one is 6.5 GB
            model = classifier(seed).fit(x[learn], cell_truth[learn])
            for start in range(
                0, len(test), PREDICT_AT_ONCE
            ):  # in pieces: all at once needs cells × profiles per thread
                piece = test[start : start + PREDICT_AT_ONCE]
                said_b[s, piece] = model.predict(x[piece])
        model = None
        say(f'test B: seed {seed} done')
    # Per piece of ground — a parcel, or where the survey names none (Vaud) a Standort: m² per profile,
    # surveyed, by the cells called so, and by the table.
    piece_of_area = np.where(parcel >= 0, parcel, np.where(site >= 0, -2 - site, -1))  # −1: neither, 62 m² in all
    ids, rows_p = np.unique(piece_of_area[cell_area], return_inverse=True)
    on = ids[rows_p] != -1

    def m2_per_profile(per_cell: np.ndarray) -> np.ndarray:
        """Pieces of ground × profiles: the m² of the cells of each."""
        return (np.bincount(rows_p[on] * n_prof + per_cell[on], minlength=len(ids) * n_prof) * cell_m2).reshape(
            len(ids), n_prof
        )

    surveyed = m2_per_profile(cell_truth)
    called = [m2_per_profile(s.astype(int)) for s in said_b]
    by_table = np.zeros((len(ids), n_prof))
    for p in range(n_prof):  # a count per profile: a tenth of the time of one np.add.at over all
        by_table[:, p] = np.bincount(rows_p[on], weights=table_mix[on, p], minlength=len(ids)) * cell_m2
    counted = surveyed.sum(axis=1) > 0

    def in_right_profile(estimated: np.ndarray, level: np.ndarray | None = None, keep=None) -> tuple[float, float]:
        """Over the pieces of ground: 1 − Σ|estimated − surveyed| / (2 × surveyed), as the
        area-weighted mean and for the median piece; at a coarser `level` if given."""
        keep = counted if keep is None else keep & counted
        t, e = surveyed[keep], estimated[keep]
        if level is not None:
            fold_up = np.zeros((n_prof, level.max() + 1))
            fold_up[np.arange(n_prof), level] = 1
            t, e = t @ fold_up, e @ fold_up
        miss, total = np.abs(e - t).sum(axis=1) / 2, t.sum(axis=1)
        return round(float(1 - miss.sum() / total.sum()), 4), round(float(np.median(1 - miss / total)), 4)

    recent_piece = np.array([np.median(year[cell_area[rows_p == i]]) >= RECENT for i in range(len(ids))])
    per_parcel = lambda level=None, keep=None: [in_right_profile(c, level, keep)[0] for c in called]
    b = {
        'cells': len(cell_truth),
        'surveyed_m2': round(len(cell_truth) * cell_m2),
        'cells_learned_on_per_fold': round(float(np.mean(learned_on))),
        'parcels': int((ids[counted] >= 0).sum()),
        'standorte_without_a_parcel': int((ids[counted] < -1).sum()),  # each counted as one piece of ground
        'surveyed_m2_on_them': round(float(surveyed.sum())),
        'right_per_parcel': mean_of(per_parcel()),
        'right_per_parcel_over_seeds': over_seeds(per_parcel()),
        'right_median_parcel': mean_of(in_right_profile(c)[1] for c in called),
        'table_per_parcel': in_right_profile(by_table)[0],
        'table_median_parcel': in_right_profile(by_table)[1],
        'right_per_cell': mean_of(right(cell_truth, s, ones) for s in said_b),
        'table_per_cell': right(cell_truth, table_b, ones),  # every cell the most frequent profile of its public class
        'right_category_per_parcel': mean_of(per_parcel(category)),
        'table_category_per_parcel': in_right_profile(by_table, category)[0],
        'right_without_variants_per_parcel': mean_of(per_parcel(merged)),
        'table_without_variants_per_parcel': in_right_profile(by_table, merged)[0],
        'by_period': {
            label: {
                'parcels': int((keep & counted).sum()),
                'right_per_parcel': mean_of(per_parcel(keep=keep)),
                'table_per_parcel': in_right_profile(by_table, keep=keep)[0],
            }
            for label, keep in ((f'surveyed from {RECENT}', recent_piece), (f'surveyed before {RECENT}', ~recent_piece))
            if (keep & counted).any()
        },
        'profiles': per_profile(
            pooled(said_b, cell_truth), said_b.ravel().astype(int), pooled(said_b, ones * cell_m2), profiles
        ),
    }
    for v in b['profiles'].values():
        v['surveyed_m2'] = round(v['surveyed_m2'] / len(SEEDS))  # the runs were set end to end
    for v in a['profiles'].values():
        v['surveyed_m2'] = round(v['surveyed_m2'] / len(SEEDS))
    b['holds'] = bool(b['right_per_parcel'] >= LIMIT and b['right_per_parcel'] > b['table_per_parcel'])
    kept['per_cell'] = said_b[0].astype(int)

    # ── Outlines anyone can have: one profile per public polygon ─────────────
    c = {}
    for source, label in (('habitat', 'habitat map'), ('land_cover', 'land cover')):
        if outlines is not None:
            c[label], kept[f'per_cell_{source}'] = public_outlines(
                x, outlines[source], cell_truth, cell_fold, n_prof, {'category': category, 'without_variants': merged}
            )
            say(f'public polygons of the {label} done')
    result = {
        'hypothesis': 3, 'limit': LIMIT, 'folds': FOLDS, 'units_left_out_together': int(unit.max()) + 1,
        'model': f'random forest, {TREES} trees', 'seeds': list(SEEDS), 'planned_model': PLANNED_MODEL,
        'made_with': {'python': platform.python_version(), 'numpy': np.__version__, 'scikit-learn': sklearn.__version__},
        'features': pf.FEATURES, 'features_version': pf.VERSION, 'tiles': d['tiles'], 'tiles_left_out': d['failed'],
        'areas_with_a_cell': len(np.unique(d['area'])),
        'outline_given': a, 'no_outline': b, 'public_outlines': c,
    }  # fmt: skip
    return result, kept


def report(result: dict) -> None:
    """Print the result of `evaluate`."""
    pc = lambda v: '  –' if v is None else f'{100 * v:.0f} %'
    spread = lambda s: f'{100 * s["lowest"]:.0f}–{100 * s["highest"]:.0f} %'
    a, b = result['outline_given'], result['no_outline']
    print(f'{a["areas"]} surveyed areas, {a["surveyed_m2"] / 1e4:.1f} ha; {b["cells"]} cells of 0.5 m; {result["tiles"]} tiles, '
          f'{result["tiles_left_out"]} left out; {result["folds"]} folds of {result["units_left_out_together"]} units (Standorte, '
          f'those sharing a parcel together); {len(result["seeds"])} seeds: means, with the lowest and highest.  '
          f'Limit: {pc(result["limit"])} of the area in its right profile, and more than the table.')  # fmt: skip
    m = a['more_than_the_table']
    print(f'\nA — outline given: {pc(a["right"])} of the area in its right profile ({spread(a["right_over_seeds"])}; table '
          f'{pc(a["table"])}, by public class {pc(a["table_by_public_class"])}; by number of areas '
          f'{pc(a["right_by_number_of_areas"])}).  Holds: {"yes" if a["holds"] else "no"}')  # fmt: skip
    print(f'    more than the table by {100 * m["difference"]:+.1f} points; Standorte drawn again: '
          f'{100 * m["interval_95"][0]:+.1f} to {100 * m["interval_95"][1]:+.1f}, not above in {pc(m["share_of_draws_not_above"])} of the draws')  # fmt: skip
    print(f'    without the variants of size and height {pc(a["right_without_variants"])} (table {pc(a["table_without_variants"])}); '
          f'right category {pc(a["right_category"])} (table {pc(a["table_category"])})')  # fmt: skip
    print('    by source alone: ' + ', '.join(f'{s} {pc(v)}' for s, v in a['by_source'].items()))
    print('    ' + '; '.join(f'{label}: {pc(v["right"])} ({spread(v["right_over_seeds"])}; table {pc(v["table"])}, {v["areas"]} areas)'
                             for label, v in a['by_period'].items()))  # fmt: skip
    print(f'\nB — no outline, per parcel: {pc(b["right_per_parcel"])} of the area in its right profile '
          f'({spread(b["right_per_parcel_over_seeds"])}; table {pc(b["table_per_parcel"])}); median parcel '
          f'{pc(b["right_median_parcel"])} (table {pc(b["table_median_parcel"])}); {b["parcels"]} parcels and '
          f'{b["standorte_without_a_parcel"]} Standorte without one.  Holds: {"yes" if b["holds"] else "no"}')  # fmt: skip
    print(f'    per cell {pc(b["right_per_cell"])} (table {pc(b["table_per_cell"])}); without the variants '
          f'{pc(b["right_without_variants_per_parcel"])} (table {pc(b["table_without_variants_per_parcel"])}); right category '
          f'{pc(b["right_category_per_parcel"])} (table {pc(b["table_category_per_parcel"])})')  # fmt: skip
    print('    ' + '; '.join(f'{label}: {pc(v["right_per_parcel"])} (table {pc(v["table_per_parcel"])}, {v["parcels"]} pieces)'
                             for label, v in b['by_period'].items()))  # fmt: skip
    if 'forest_with_the_answers_of_jev' in a:
        lift = a['lift_from_the_answers_of_jev']
        print(f'\nA with Jev: Jev alone {pc(a["jev_alone"])}; the forest also given its answers '
              f'{pc(a["forest_with_the_answers_of_jev"])} ({spread(a["forest_with_the_answers_of_jev_over_seeds"])}; category '
              f'{pc(a["forest_with_the_answers_of_jev_category"])}): {100 * lift["mean"]:+.1f} points '
              f'({100 * lift["lowest"]:+.1f} to {100 * lift["highest"]:+.1f})')  # fmt: skip
    for label, s in result['public_outlines'].items():
        print(f'\nOne profile per polygon of the {label}: {pc(s["right"])} of the surveyed area in its right profile '
              f'({spread(s["right_over_seeds"])}; table on the same polygons {pc(s["table"])}; ceiling {pc(s["ceiling"])}); category '
              f'{pc(s["right_category"])}; without the variants {pc(s["right_without_variants"])}; {s["polygons"]} polygons, under '
              f'{pc(s["cells_with_a_polygon"])} of the surveyed cells (there: {pc(s["right_where_there_is_a_polygon"])}, ceiling '
              f'{pc(s["ceiling_where_there_is_a_polygon"])})')  # fmt: skip
    print(
        f'\n{"profile":44s}{"surveyed":>10s} | {"A found":>8s} {"over seeds":>11s} {"A pure":>7s} {"table":>6s} | {"B found":>8s} {"B pure":>7s}'
    )
    for name, v in sorted(a['profiles'].items(), key=lambda kv: -kv[1]['surveyed_m2']):
        w, t = b['profiles'].get(name, {}), a['table_profiles'].get(name, {})
        print(f'{name[:44]:44s}{v["surveyed_m2"] / 1e4:8.2f} ha | {pc(v["found"]):>8s} {spread(v["found_over_seeds"]):>11s} '
              f'{pc(v["pure"]):>7s} {pc(t.get("found")):>6s} | {pc(w.get("found")):>8s} {pc(w.get("pure")):>7s}')  # fmt: skip


def main() -> None:
    utf8_output()
    # scikit-learn warns about its own use of joblib once per forest and thread: thousands of lines that say nothing
    warnings.filterwarnings('ignore', message='`sklearn.utils.parallel.delayed` should be used')
    survey = load_survey()
    say = lambda s: print(s, flush=True)
    d = pf.load(survey, report=say)
    result, said = evaluate(d, survey, pf.load_outlines(survey, corners=d['corners']), progress=say)
    # What was said per surveyed area (test A) and per cell (test B), in the order of pf.load: for the
    # pictures and for profiles/evaluate_jev.py.  With the stamp of the survey they were made for.
    buffer = io.BytesIO()
    np.savez_compressed(buffer, stamp=np.array(pf.stamp(survey)), **said)
    save_bytes(CACHE / 'profile_predictions.npz', buffer.getvalue())
    save_text(MODEL / 'evaluation_profiles.json', json.dumps(result, ensure_ascii=False, indent=1))
    report(result)


if __name__ == '__main__':
    main()
