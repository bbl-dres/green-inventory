"""Estimate what a field survey would record on a parcel, from public layers alone: the
figures of estimate.json.  See docs/PLAN.md; the command line is cli.py.

    estimate(egrid, stated=None)   →  Estimate: the summary and what it was made from

A survey records the ground someone is responsible for maintaining.  Green ground —
garden, lawn — almost always is.  For paved ground, roofs and forest the tool has to be
told (--maintained); untold, it leaves them out of the total and states what each would
add.  Ground a farm declares it works is left out by itself; farmland nobody declares
is asked like the rest.

Reads the table and its evaluations from model/ (written by train/calibrate.py,
evaluate/leave_out.py and evaluate/responsibility.py).  Needs the network for a parcel it
has not seen before.
"""

from __future__ import annotations

import functools
import json
from dataclasses import dataclass, field

import numpy as np

from greeninv.core.config import (
    ANSWER_THRESHOLD,
    CELL,
    LEAVE_OUT_DECLARED_FARM_LAND,
    MIN_COVERAGE,
    MODEL,
)
from greeninv.core.model import LIMIT_SUM, LIMIT_TYPICAL, build_model, leave_out_units
from greeninv.core.table import (
    ASKED,
    CATEGORIES,
    GROUND_GROUPS,
    KINDS,
    WOODY_STATES,
    answers_from,
    check_vocabulary,
    class_areas,
    kind_rows,
    maintained,
    profile_table,
    sum_tables,
)
from greeninv.data.geoadmin import ParcelError, parcel_by_egrid
from greeninv.data.layers import (
    building_rights,
    declared_farm_land,
    on_grid,
    public_class_grid,
    public_layers,
    public_trees,
)

# The ground groups of core/table.py as they are named in the output.
GROUP_LABEL = {
    'building': 'Gebäude',
    'green_roof': 'Gründach',
    'sealed': 'Versiegelt / Verkehr',
    'garden': 'Garten',
    'lawn': 'Rasen',
    'grassland': 'Grünland',
    'cropland': 'Acker / Kulturen',
    'forest': 'Wald',
    'shrub_herb': 'Gebüsch / Krautsaum',
    'water': 'Stehendes Gewässer',
    'river': 'Fliessgewässer',
    'other': 'Übriges',
}
# The kinds of ground (table.KINDS) the tool has to be told about, and their names in the output.
TOOL_ASKS = ASKED
KIND_LABEL = {
    'green': 'green ground',
    'paved': 'paved ground',
    'roofs': 'roofs',
    'forest': 'forest',
    'farmland': 'farmland no farm declares' if LEAVE_OUT_DECLARED_FARM_LAND else 'farmland',
}
# A parcel with buildings, this much grassland no farm declares and hardly any garden or lawn: the habitat
# map has treated it as open land, and what is garden there is under «farmland» (the warning below).
NO_GARDEN_SHARE = 0.05  # garden and lawn, of the ground without buildings
NO_GARDEN_GRASSLAND_M2 = 500.0
SOURCES = [
    'Parcel and building rights: Amtliche Vermessung (api3.geo.admin.ch, ch.swisstopo-vd.stand-oerebkataster)',
    'Habitats, trees and shrubs: Habitat Map of Switzerland v1.2, WSL / BAFU',
    'Declared farm use: cantons / BLW (ch.blw.landwirtschaftliche-nutzungsflaechen)',
    'Aerial image: © swisstopo',
]
# Written into every estimate.json: how to read the keys of a figure.
READING = (
    'typical_error: sum of the absolute errors over the surveyed sum when every surveyed parcel is estimated '
    'with a table that has not seen it — an area-weighted mean, not a bound. range: for half of those parcels the surveyed value '
    'lay in this range around such an estimate; range_80: in four fifths of them. '
    'reliable: passed the limits of docs/PLAN.md, and the parcel holds no more of the ground counted than the '
    'table has seen (see warnings). The total and the categories carry these only where it '
    'is known which kinds of ground are maintained; the test took that from the survey, so they are a best '
    'case. if_maintained: per kind of ground, what a survey records on it where someone maintains it.'
)


class MissingModel(RuntimeError):
    """The learned table is not there."""


@dataclass
class Estimate:
    """The estimate of one parcel and what it was made from: all that the three files
    of out/<EGRID>/ are written from."""

    summary: dict  # what is written to estimate.json
    parcel: dict  # as from geoadmin.parcel_by_egrid
    ground: list  # features of the ground layer on the parcel (layers.public_layers)
    woody: list  # features of the tree and shrub layer on the parcel
    shares: np.ndarray  # the table where ground is maintained: share of every column (10) per public class (36)
    in_scope: np.ndarray  # per public class (36), whether it counts as maintained in this estimate
    farm: list  # the parts of the parcel a farm declares (geometries)
    rights: list  # the parts of the parcel under a building right (geometries)
    profiles: list = field(default_factory=list)  # the care profiles for areas: (name, category)
    within: np.ndarray | None = None  # per public class (36) and profile: its share within its category


def thousands(v: float) -> str:
    """A whole number with a space between the thousands: 24517.2 → '24 517'."""
    return f'{v:,.0f}'.replace(',', ' ')


@functools.lru_cache(maxsize=1)
def load_model() -> tuple[dict, dict, dict, dict]:
    """The translation table (model/translation.json), the scores of the tree estimate
    (evaluation.json), the scores of the estimate by kind of ground
    (evaluation_responsibility.json) and the records of the parcels the table was
    learned on, by EGRID (crosstabs.json).  Read once per run: nothing changes them."""
    f = MODEL / 'translation.json'
    if not f.exists():
        raise MissingModel('model/translation.json is missing: run  python -m greeninv.train.calibrate  first')
    model = json.loads(f.read_text(encoding='utf-8'))
    check_vocabulary(model, 'model/translation.json')
    ev = MODEL / 'evaluation.json'
    trees = json.loads(ev.read_text(encoding='utf-8'))['trees'] if ev.exists() else {}
    er = MODEL / 'evaluation_responsibility.json'
    # the scores per parcel: the tool estimates parcels
    measured = json.loads(er.read_text(encoding='utf-8'))['by_parcel'] if er.exists() else {'targets': {}, 'kinds': {}}
    learned = {}
    ct = MODEL / 'crosstabs.json'
    if ct.exists():  # a surveyed parcel is estimated with a table built from these counts: the same check
        stored = json.loads(ct.read_text(encoding='utf-8'))
        check_vocabulary(stored, 'model/crosstabs.json')
        learned = {r['egrid']: r for r in stored['parcels']}
    return model, trees, measured, learned


def _figure(value: float, scores: dict | None = None, digits: int = 1, seen: bool = True) -> dict:
    """An estimated figure with what an evaluation measured for it.  `scores` holds
    typical_error, sum_error and range (percentiles of surveyed / estimated) and may say
    `passes`; without it the figure carries no error.  `seen` is False where the figure
    counts more ground than the table was learned on: the measured scores then say
    nothing about it, and it is not reliable.  READING explains the keys."""
    scores = scores or {}
    rng, typical, total = scores.get('range'), scores.get('typical_error'), scores.get('sum_error')
    within = typical is not None and typical < LIMIT_TYPICAL and abs(total or 0) <= LIMIT_SUM
    return {
        'value': round(float(value), digits),
        'typical_error': typical,
        # where the surveyed value lay around such an estimate: middle half, and four fifths
        'range': [round(float(value) * rng['p25'], digits), round(float(value) * rng['p75'], digits)] if rng else None,
        'range_80': [round(float(value) * rng['p10'], digits), round(float(value) * rng['p90'], digits)]
        if rng
        else None,
        'reliable': bool(scores.get('passes', within)) and seen,
    }


def without_its_standort(egrid: str, learned: dict, profiles: list | None = None) -> dict:
    """The table as it would be had the Standort of this surveyed parcel not been
    surveyed: learned without its parcels, and without those of every Standort that
    shares a parcel with it — the same rule as in evaluate/leave_out.py."""
    unit = next(u for u in leave_out_units(list(learned.values())) if any(r['egrid'] == egrid for r in u))
    left_out = {r['egrid'] for r in unit}
    return build_model([r for r in learned.values() if r['egrid'] not in left_out], profiles)


def estimate(egrid: str, stated: list[str] | None = None) -> Estimate:
    """Estimate one parcel.  `stated` lists the kinds of ground of TOOL_ASKS that are
    maintained there; None means nobody said.  Then only what is always maintained goes
    into the total — or, for a surveyed parcel, the answers are read from its survey.
    Raises ParcelError (no such EGRID, too large, no public data), ServiceError (no usable
    answer), MissingModel or VocabularyError."""
    model, tree_scores, measured, learned = load_model()
    answers, source = None, 'not stated'
    if egrid in learned:  # a surveyed parcel is estimated as if nobody had surveyed it
        model = without_its_standort(egrid, learned, model.get('profiles'))
        own = sum_tables([learned[egrid]])  # what its own survey says, as a person would
        answers = answers_from(own - sum_tables([learned[egrid]], 'farmed') if LEAVE_OUT_DECLARED_FARM_LAND else own)
        source = f'read from the survey of this parcel (yes from {100 * ANSWER_THRESHOLD:.0f} % recorded)'
    if stated is not None:
        answers, source = {k: k in stated for k in TOOL_ASKS}, 'stated'
    known = answers is not None
    answers = {k: bool((answers or {}).get(k)) for k in TOOL_ASKS}
    in_scope = maintained(answers)
    shares = np.array(model['shares_where_maintained'])

    parcel = parcel_by_egrid(egrid)
    geom = parcel['geometry']
    ground, woody = public_layers(geom)
    grid = public_class_grid(geom, ground, woody)
    if not grid.mask.any():
        raise ParcelError(f'parcel {egrid} is too small or too narrow for the grid of {CELL} m: no estimate')
    if grid.covered < MIN_COVERAGE:
        raise ParcelError(f'the habitat map covers only {100 * grid.covered:.0f} % of parcel {egrid}: no estimate')
    farm = declared_farm_land(geom) if LEAVE_OUT_DECLARED_FARM_LAND else []  # left out of the estimate below
    rights = building_rights(geom, egrid)
    farmed, under_right = on_grid(farm, grid), on_grid(rights, grid)

    areas = class_areas(grid.cls)  # m² per public class, all ground
    # the same without what a farm declares
    workable = class_areas(np.where(farmed, 0, grid.cls)) if farmed.any() else areas
    est = (workable * in_scope) @ shares  # m² per column of COLUMNS
    # Per care profile: every category estimated on a public class, divided there into its profiles.
    profiles = model.get('profiles') or []
    category_of = [CATEGORIES.index(c) for _, c in profiles]
    counted = (workable * in_scope)[:, None] * shares[:, 1:]  # classes × categories, m²
    by_profile = (counted[:, category_of] * np.array(model['profile_shares'])).sum(axis=0) if profiles else []
    by_group = areas.reshape(len(GROUND_GROUPS), len(WOODY_STATES))  # ground group × (open, shrub, tree)
    trees = public_trees(woody, geom)
    targets = measured['targets']

    def scored_profile(name: str) -> dict | None:
        """The same for a care profile."""
        row = measured.get('profiles', {}).get(name)
        return row if known and row else None

    def scored(name: str) -> dict | None:
        """The scores measured for a target — which hold only where the answers are known."""
        row = targets.get(name)
        return {**row['answers'], 'range': row['range'], 'passes': row['passes']} if known and row else None

    # Where the estimate leaves what the table was learned on, it says so.
    warnings = []
    if workable.sum() > model['largest_parcel_m2']:
        warnings.append(
            f'The parcel holds {thousands(workable.sum())} m² of ground no farm declares, more than any parcel the '
            f'table was learned on ({thousands(model["largest_parcel_m2"])} m²).'
        )
    if parcel.get('type') and parcel['type'] != 'Liegenschaft':
        warnings.append(
            f'{egrid} is not a piece of ground but a right registered on one ({parcel["type"]}). The estimate is '
            'for the ground the right lies on.'
        )
    per_group = workable.reshape(len(GROUND_GROUPS), len(WOODY_STATES)).sum(axis=1)
    of_group = lambda *names: float(sum(per_group[GROUND_GROUPS.index(n)] for n in names))
    unbuilt = float(per_group.sum()) - of_group('building', 'green_roof')
    if (
        of_group('building', 'green_roof') > 0
        and of_group('grassland') >= NO_GARDEN_GRASSLAND_M2
        and of_group('garden', 'lawn') < NO_GARDEN_SHARE * unbuilt
    ):
        warnings.append(
            f'The habitat map has hardly any garden or lawn on this parcel ({thousands(of_group("garden", "lawn"))} m²) '
            f'but {thousands(of_group("grassland"))} m² of grassland no farm declares: it has treated the site as open '
            'land. Lawns and meadows around the buildings are then under «farmland no farm declares» and are counted '
            'only where farmland is stated as maintained.'
        )
    if_maintained = {}  # per kind of ground on the parcel: what a survey records there where it is maintained
    for kind in KINDS[:-1]:
        rows = kind_rows(kind)
        if workable[rows].sum() < 0.5:
            continue
        cols = workable[rows] @ shares[rows]
        seen = model['largest_maintained_m2'][kind]  # the most of this kind any learned parcel has maintained
        if workable[rows].sum() > seen:
            warnings.append(
                f'{KIND_LABEL[kind]}: {thousands(workable[rows].sum())} m², more than on any surveyed parcel where it is '
                f'maintained ({thousands(seen)} m²). Where there is this much of it, often only a part is maintained; '
                'the figure counts all of it.'
            )
        beyond = bool(workable[rows].sum() > seen)
        if_maintained[kind] = {
            'public_m2': round(float(workable[rows].sum()), 1),
            'counted_as_maintained': bool(in_scope[rows].all()),
            'beyond_what_the_table_has_seen': beyond,
            'inventory_m2': _figure(cols[1:].sum(), measured['kinds'].get(kind), seen=not beyond),
            'measured_on_parcels': (measured['kinds'].get(kind) or {}).get('parcels_maintained'),
            'categories_m2': {c: round(float(cols[1 + i]), 1) for i, c in enumerate(CATEGORIES) if cols[1 + i] >= 0.5},
        }

    # The total and its parts are within what the table has seen only if the parcel is, and every kind counted.
    seen = workable.sum() <= model['largest_parcel_m2'] and not any(
        v['beyond_what_the_table_has_seen'] and v['counted_as_maintained'] for v in if_maintained.values()
    )
    tree_figure = _figure(
        len(trees) * (model['trees']['ratio'] or 0.0),
        {
            **tree_scores.get('public', {}),
            'range': tree_scores.get('range'),
            'passes': tree_scores.get('passes', False),
        },
    )
    # Not the ground counted as maintained: the ratio was learned on whole parcels, and a crown is not asked about.
    tree_figure['scope'] = 'every public tree crown on the parcel, whatever ground is counted as maintained'

    m2 = lambda cells: round(float(cells.sum()) * CELL * CELL, 1)
    summary = {
        'egrid': egrid,
        'parcel': {
            'number': parcel['number'],
            'municipality': parcel['municipality'],
            'canton': parcel['canton'],
            'area_m2': m2(grid.mask),
        },
        'public_layers': {  # what the public layers say about the parcel
            'vocabulary': 'The input of the estimate, in the words of the Habitat Map of Switzerland: «Garten», '
            '«Versiegelt / Verkehr» … are groups of its habitat types, not classes of the BBL standard. The BBL '
            'classes are under estimate.',
            'ground_m2': {
                GROUP_LABEL[g]: round(float(by_group[i].sum()), 1)
                for i, g in enumerate(GROUND_GROUPS)
                if by_group[i].sum() > 0
            },
            'under_shrubs_m2': round(float(by_group[:, WOODY_STATES.index('shrub')].sum()), 1),
            'under_tree_crowns_m2': round(float(by_group[:, WOODY_STATES.index('tree')].sum()), 1),
            'trees': len(trees),
            'ground_layer_coverage': round(grid.covered, 4),
            'without_outline_m2': round(sum(f['inside'].area for f in ground if not f['outline']), 1),
            'declared_by_a_farm_m2': m2(farmed),  # left out of the estimate
            'under_a_building_right_m2': m2(under_right),  # stated only: the estimate does not leave it out
        },
        'responsibility': {  # which kinds of ground count as maintained, and who says so
            'source': source,
            'maintained': {k: answers[k] for k in TOOL_ASKS},
            'always': ['green'],
        },
        'estimate': {  # what a survey would record: the areas on the ground counted as maintained, the trees of the parcel
            'inventory_total_m2': _figure(est[1:].sum(), scored('Inventar gesamt'), seen=seen),
            'not_recorded_m2': round(float(est[0]), 1),
            'categories_m2': {c: _figure(est[1 + i], scored(c), seen=seen) for i, c in enumerate(CATEGORIES)},
            # the same one level down: the care profiles of the BBL standard, by category
            'profiles_m2': {
                c: {
                    name: _figure(v, scored_profile(name), seen=seen)
                    for (name, cat), v in zip(profiles, by_profile)
                    if cat == c and v >= 0.5
                }
                for c in CATEGORIES
            },
            'trees': tree_figure,
            'if_maintained': if_maintained,
        },
        'warnings': warnings,  # where the estimate goes beyond what the table has seen
        'reading': READING,
        'model': {'learned_on': model['learned_on']},
        'sources': SOURCES,
    }
    if egrid in learned:  # the survey itself is the better answer
        tab = np.array(learned[egrid]['crosstab']).sum(axis=0)
        summary['surveyed'] = {
            'note': 'This parcel is surveyed. The estimate was made with a table learned without its Standort, '
            'so the two can be compared.',
            'inventory_total_m2': round(float(tab[1:].sum()), 1),
            'categories_m2': {c: round(float(tab[1 + i]), 1) for i, c in enumerate(CATEGORIES)},
            'profiles_m2': {
                name: round(float(v), 1)
                for (name, _), v in zip(profiles, profile_table([learned[egrid]], len(profiles)).sum(axis=0))
                if v >= 0.05
            },
            'trees': learned[egrid]['surveyed_trees'],
        }
    within = np.array(model['profile_shares']) if profiles else None
    return Estimate(summary, parcel, ground, woody, shares, in_scope, farm, rights, profiles, within)
