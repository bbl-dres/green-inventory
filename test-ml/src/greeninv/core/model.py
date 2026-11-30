"""The learned table as a whole, and the two rules every test of it shares: which parcels
are left out together, and the limits of the plan.  Used by the learning, by every
evaluation and by the tool — which is why it lives here and not with one of them."""

from __future__ import annotations

import numpy as np

from greeninv.core.config import (
    CELL,
    GROUND_LAYER,
    LEAVE_OUT_DECLARED_FARM_LAND,
    PRIOR_M2,
    WOODY_LAYER,
)
from greeninv.core.table import (
    ASKED,
    CATEGORIES,
    COLUMNS,
    PUBLIC_CLASSES,
    answers_from,
    largest_maintained,
    profile_shares,
    profile_table,
    shares_from,
    shares_where_maintained,
    sum_tables,
)

# The limits of hypothesis 1 (docs/PLAN.md), which hypothesis 2 kept.
LIMIT_SUM = 0.20  # error of the sum over everything left out
LIMIT_TYPICAL = 0.40  # typical error for a single Standort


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


def build_model(records: list[dict], profiles: list | None = None) -> dict:
    """The translation table learned on the given parcels (records of count_parcel) —
    what model/translation.json holds.  `area_m2` is the sum of their crosstabs,
    `shares` the same as shares per public class, every kind of ground at its average
    (hypothesis 1), `shares_where_maintained` the shares on ground someone maintains
    (hypothesis 2; what use/estimate.py multiplies by), `trees.ratio` the surveyed trees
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
