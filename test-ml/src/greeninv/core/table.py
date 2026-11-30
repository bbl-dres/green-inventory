"""The vocabulary of the method and the arithmetic of the translation table.
numpy only: no network, no geometry, so it can be tested on its own.  See docs/PLAN.md.

    public class  = ground group × woody state     (what the public layers say: 12 × 3 = 36)
    column        = "not in the inventory" or one of the inventory's nine categories
    table         = m² of every public class (row) recorded as every column: 36 × 10
    shares        = the table's rows as shares; what use/estimate.py multiplies by
    kind          = who is responsible for a ground group: green ground is always maintained,
                    a river never, the rest has to be asked (hypothesis 2)
    answers       = per asked kind, whether it is maintained on a parcel: {'paved': True, …}

On a grid, a public class is its number 1 … 36 (0: outside the parcel) and a column its
index in COLUMNS (0: not in the inventory).
"""

from __future__ import annotations

import re

import numpy as np

from greeninv.core.config import ANSWER_THRESHOLD, CELL, PRIOR_M2

# The inventory's categories for areas (docs/BBL-TARGET-TAXONOMY.md).  Column 0 of every table
# is "not in the inventory".
CATEGORIES = [
    'Rasen',
    'Wiesen',
    'Rabatten',
    'Hecken',
    'Gehölzflächen',
    'Beläge',
    'Spezielle Bepflanzungsformen',
    'Wasserflächen',
    'Anderes',
]
NOT_RECORDED = 'nicht im Inventar'
COLUMNS = [NOT_RECORDED] + CATEGORIES

# The ground layer's habitat types in twelve groups, crossed with what the tree and
# shrub layer has above them.  The groups follow what the survey does with the ground:
# a river is never in the inventory, a pond or fountain almost always, so they are apart.
GROUND_GROUPS = [
    'building',
    'green_roof',
    'sealed',
    'garden',
    'lawn',
    'grassland',
    'cropland',
    'forest',
    'shrub_herb',
    'water',
    'river',
    'other',
]
WOODY_STATES = ['open', 'shrub', 'tree']
PUBLIC_CLASSES = [f'{g}/{w}' for g in GROUND_GROUPS for w in WOODY_STATES]

# Kinds of ground by who is responsible for them (docs/PLAN.md, hypothesis 2).  The survey
# covers the ground someone maintains: green ground almost always, a river never, and for
# the four ASKED kinds it differs from parcel to parcel.
KIND_OF_GROUP = {
    'garden': 'green',
    'lawn': 'green',
    'shrub_herb': 'green',
    'water': 'green',
    'other': 'green',
    'sealed': 'paved',
    'building': 'roofs',
    'green_roof': 'roofs',
    'forest': 'forest',
    'cropland': 'farmland',
    'grassland': 'farmland',
    'river': 'river',
}
KINDS = ['green', 'paved', 'roofs', 'forest', 'farmland', 'river']
ASKED = ['paved', 'roofs', 'forest', 'farmland']
_KIND_OF_CLASS = np.array([KIND_OF_GROUP[g] for g in GROUND_GROUPS for _ in WOODY_STATES])

_CODE = re.compile(r'[\d.]+')


def ground_group(label: str | None) -> str:
    """Group of a habitat type, from its label in the ground layer.

    Labels as the service delivers them: '9.2 Bauten', '8.2.3 Hackfruchtacker
    (Sommerkultur), Garten', '4.0.0.0.2 Rasen, mittel dynamisch', '9221 Gründach'.
    src/tests/test_table.py lists every label met on the surveyed parcels.
    """
    label = (label or '').strip()
    m = _CODE.match(label)
    code = m.group(0).rstrip('.') if m else ''
    if code == '9221' or 'Gründach' in label:
        return 'green_roof'
    if code.startswith('9.2'):
        return 'building'
    if code.startswith('9'):
        return 'sealed'  # 9.0 sealed without use, 9.3 traffic, 9.4 sports and parking
    if code.startswith('8.2.3'):
        return 'garden'  # the official survey's «Gartenanlage»
    if code.startswith('4.0.0.0'):
        return 'lawn'  # Rasen, dynamisch / mittel dynamisch / nicht dynamisch
    if code.startswith('4'):
        return 'grassland'
    if code.startswith('8'):
        return 'cropland'  # fields, orchards, vineyards, nurseries
    if code.startswith('6'):
        return 'forest'
    if code.startswith(('5', '7')):
        return 'shrub_herb'  # shrubs, tall herbs, trampled and ruderal ground
    if code.startswith('1.2'):
        return 'river'  # running water
    if code.startswith('1'):
        return 'water'  # ponds, basins, fountains
    return 'other'  # wetlands (2), rock and scree (3), anything unknown


def woody_state(label: str | None) -> str:
    """State of a feature of the tree and shrub layer: 'tree' for «6000 Einzelbaum»,
    'shrub' for «5.3 Gebüsche»."""
    return 'tree' if (label or '').strip().startswith('6') else 'shrub'


def public_class(group: str, state: str = 'open') -> int:
    """Number of a public class, 1 … len(PUBLIC_CLASSES).  0 means outside the parcel."""
    return 1 + GROUND_GROUPS.index(group) * len(WOODY_STATES) + WOODY_STATES.index(state)


def class_areas(cls: np.ndarray) -> np.ndarray:
    """m² per public class on a grid of class numbers."""
    return np.bincount(cls.ravel(), minlength=len(PUBLIC_CLASSES) + 1)[1:] * CELL * CELL


def crosstab(cls: np.ndarray, surveyed: np.ndarray, mask: np.ndarray, columns: int = len(COLUMNS)) -> np.ndarray:
    """m² of every public class (rows) recorded as every column, counted on two grids of
    the same shape: public class numbers and surveyed column numbers.  The columns are
    those of COLUMNS, or — with `columns` — «not in the inventory» and so many profiles."""
    nk = columns
    flat = cls[mask].astype(np.int64) * nk + surveyed[mask]  # one number per pair (class, column)
    tab = np.bincount(flat, minlength=(len(PUBLIC_CLASSES) + 1) * nk).reshape(-1, nk)
    return tab[1:] * CELL * CELL  # without row 0, outside the parcel


def collapse_woody(tab: np.ndarray) -> np.ndarray:
    """The same table without the tree and shrub layer: one row per ground group."""
    return tab.reshape(len(GROUND_GROUPS), len(WOODY_STATES), -1).sum(axis=1)


def shares_from(tab: np.ndarray, prior_m2: float = PRIOR_M2) -> np.ndarray:
    """Share of every column within every row of a table.

    Raw shares are unstable for a class seen on little ground.  So every class leans
    on its ground group, and every group on the whole, as if `prior_m2` of that
    average ground had been added to it.  Rows sum to 1.  Accepts the full table
    (one row per public class) or a collapsed one (one row per ground group).
    """
    tab = np.asarray(tab, float)
    overall = tab.sum(axis=0) / max(tab.sum(), 1e-9)  # shares of all ground together
    full = tab.shape[0] == len(PUBLIC_CLASSES)
    groups = collapse_woody(tab) if full else tab
    group_shares = (groups + prior_m2 * overall) / (groups.sum(axis=1, keepdims=True) + prior_m2)
    if not full:
        return group_shares
    parent = np.repeat(group_shares, len(WOODY_STATES), axis=0)  # for every class, the shares of its group
    return (tab + prior_m2 * parent) / (tab.sum(axis=1, keepdims=True) + prior_m2)


def sum_tables(records: list[dict], key: str = 'crosstab') -> np.ndarray:
    """The tables of several parcels added up (records of model/crosstabs.json).  `key`
    names the table: 'crosstab' for all ground, 'farmed' or 'building_right' for a part
    of the parcel, which is None where the parcel has no such part."""
    empty = np.zeros((len(PUBLIC_CLASSES), len(COLUMNS)))
    return np.sum([np.asarray(r[key], float) if r.get(key) else empty for r in records], axis=0)


def kind_rows(kind: str) -> np.ndarray:
    """Which of the 36 public classes belong to a kind of ground: a boolean mask."""
    return _KIND_OF_CLASS == kind


def answers_from(tab: np.ndarray, threshold: float = ANSWER_THRESHOLD) -> dict:
    """Whether each asked kind is maintained, read from the table of surveyed ground — of a
    parcel, or of the parcels of a Standort together:
    yes where at least `threshold` of the public ground of that kind is recorded.  In the
    test this stands in for the answer a person would give."""
    tab = np.asarray(tab, float)
    out = {}
    for kind in ASKED:
        rows = tab[kind_rows(kind)]
        out[kind] = bool(rows.sum() > 0 and rows[:, 1:].sum() >= threshold * rows.sum())
    return out


def maintained(answers: dict) -> np.ndarray:
    """Which of the 36 public classes are maintained under the given answers: green
    ground always, a river never, an asked kind where its answer is yes."""
    mask = kind_rows('green')
    for kind in ASKED:
        if answers.get(kind):
            mask = mask | kind_rows(kind)
    return mask


def table_where_maintained(tabs: list, answers: list[dict]) -> np.ndarray:
    """The sum of several tables (one per parcel, or per Standort), with every asked kind
    counted only where it is maintained.  Its shares say what the survey records on
    a kind of ground where someone is responsible for it."""
    total = np.zeros((len(PUBLIC_CLASSES), len(COLUMNS)))
    for tab, a in zip(tabs, answers):
        rows = maintained(a)
        total[rows] += np.asarray(tab, float)[rows]
    return total


def shares_where_maintained(
    tabs: list, always: tuple = (), threshold: float = ANSWER_THRESHOLD, prior_m2: float = PRIOR_M2
) -> np.ndarray:
    """The shares of the table learned on several tables (one per parcel, or per Standort), every asked
    kind only where it is maintained — by the answers read from each table.  A kind named
    in `always` counts as maintained everywhere, whatever its table says.

    To leave out the ground a farm declares, pass the tables without it.
    """
    answers = [{**answers_from(t, threshold), **{k: True for k in always}} for t in tabs]
    return shares_from(table_where_maintained(tabs, answers), prior_m2)


def largest_maintained(tabs: list, threshold: float = ANSWER_THRESHOLD) -> dict:
    """Per kind of ground, the most m² of it that any of the given parcels has
    maintained (one table per parcel).  An estimate for more ground of a kind than that
    is beyond what the table has seen."""
    out = {}
    for kind in KINDS[:-1]:
        rows = kind_rows(kind)
        areas = [
            float(np.asarray(t, float)[rows].sum()) for t in tabs if kind == 'green' or answers_from(t, threshold)[kind]
        ]
        out[kind] = round(max(areas, default=0.0), 1)
    return out


def profile_shares(tab: np.ndarray, category_of: list[int], prior_m2: float = PRIOR_M2) -> np.ndarray:
    """The share of every care profile within its category, per public class.

    `tab` holds the m² of every public class (rows) recorded as every profile (columns),
    `category_of` the number of the category of each profile.  Within a category the
    shares of a row sum to 1.  As in shares_from, a class leans on its ground group and
    the group on all ground, as if `prior_m2` of that average had been added.
    """
    tab = np.asarray(tab, float)
    cats = np.asarray(category_of)
    same = cats[:, None] == cats[None, :]  # profiles × profiles: in the same category

    def within(t, parent=None):
        """Shares within the category for every row of `t`, leaning on `parent`."""
        whole = t @ same  # per row and profile: m² of its whole category
        if parent is None:
            return np.divide(t, whole, out=np.zeros_like(t), where=whole > 0)
        return (t + prior_m2 * parent) / (whole + prior_m2)

    overall = within(tab.sum(axis=0, keepdims=True))  # one row: all ground together
    sizes = same.sum(axis=1)
    overall = np.where((tab.sum(axis=0) @ same) > 0, overall, 1.0 / sizes)  # a category nobody recorded: even shares
    groups = within(collapse_woody(tab), overall)
    return within(tab, np.repeat(groups, len(WOODY_STATES), axis=0))


def profile_table(records: list[dict], n_profiles: int) -> np.ndarray:
    """The profile tables of several parcels added up: public classes × profiles, m²."""
    tab = np.zeros((len(PUBLIC_CLASSES), n_profiles))
    for r in records:
        for c, p, m2 in r.get('profiles') or []:
            tab[c, p] += m2
    return tab


class VocabularyError(RuntimeError):
    """A stored table does not fit the classes and categories of this code."""


def check_vocabulary(stored: dict, what: str) -> None:
    """A stored table is only valid for the classes and columns it was learned with."""
    if stored.get('public_classes') != PUBLIC_CLASSES or stored.get('columns') != COLUMNS:
        raise VocabularyError(
            f'{what} was learned with other classes or categories than this code uses: '
            'run  python -m greeninv.train.calibrate  and  python -m greeninv.evaluate.leave_out  again'
        )
