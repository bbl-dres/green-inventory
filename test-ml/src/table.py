"""The vocabulary of the method and the arithmetic of the translation table.
numpy only: no network, no geometry, so it can be tested on its own.  See docs/PLAN.md.

    public class  = ground group × woody state     (what the public layers say: 12 × 3 = 36)
    column        = "not in the inventory" or one of the inventory's nine categories
    table         = m² of every public class (row) recorded as every column: 36 × 10
    shares        = the table's rows as shares; what estimate.py multiplies by

On a grid, a public class is its number 1 … 36 (0: outside the parcel) and a column its
index in COLUMNS (0: not in the inventory).
"""
from __future__ import annotations

import re

import numpy as np

from config import CELL, PRIOR_M2

# The inventory's categories for areas (docs/BBL-TARGET-TAXONOMY.md).  Column 0 of every table
# is "not in the inventory".
CATEGORIES = ['Rasen', 'Wiesen', 'Rabatten', 'Hecken', 'Gehölzflächen', 'Beläge',
              'Spezielle Bepflanzungsformen', 'Wasserflächen', 'Anderes']
NOT_RECORDED = 'nicht im Inventar'
COLUMNS = [NOT_RECORDED] + CATEGORIES

# The ground layer's habitat types in twelve groups, crossed with what the tree and
# shrub layer has above them.  The groups follow what the survey does with the ground:
# a river is never in the inventory, a pond or fountain almost always, so they are apart.
GROUND_GROUPS = ['building', 'green_roof', 'sealed', 'garden', 'lawn', 'grassland',
                 'cropland', 'forest', 'shrub_herb', 'water', 'river', 'other']
WOODY_STATES = ['open', 'shrub', 'tree']
PUBLIC_CLASSES = [f'{g}/{w}' for g in GROUND_GROUPS for w in WOODY_STATES]

_CODE = re.compile(r'[\d.]+')


def ground_group(label: str | None) -> str:
    """Group of a habitat type, from its label in the ground layer.

    Labels as the service delivers them: '9.2 Bauten', '8.2.3 Hackfruchtacker
    (Sommerkultur), Garten', '4.0.0.0.2 Rasen, mittel dynamisch', '9221 Gründach'.
    tests/test_table.py lists every label met on the surveyed parcels.
    """
    label = (label or '').strip()
    m = _CODE.match(label)
    code = m.group(0).rstrip('.') if m else ''
    if code == '9221' or 'Gründach' in label:
        return 'green_roof'
    if code.startswith('9.2'):
        return 'building'
    if code.startswith('9'):
        return 'sealed'            # 9.0 sealed without use, 9.3 traffic, 9.4 sports and parking
    if code.startswith('8.2.3'):
        return 'garden'            # the official survey's «Gartenanlage»
    if code.startswith('4.0.0.0'):
        return 'lawn'              # Rasen, dynamisch / mittel dynamisch / nicht dynamisch
    if code.startswith('4'):
        return 'grassland'
    if code.startswith('8'):
        return 'cropland'          # fields, orchards, vineyards, nurseries
    if code.startswith('6'):
        return 'forest'
    if code.startswith('5') or code.startswith('7'):
        return 'shrub_herb'        # shrubs, tall herbs, trampled and ruderal ground
    if code.startswith('1.2'):
        return 'river'             # running water
    if code.startswith('1'):
        return 'water'             # ponds, basins, fountains
    return 'other'                 # wetlands (2), rock and scree (3), anything unknown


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


def crosstab(cls: np.ndarray, surveyed: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """m² of every public class (rows) recorded as every column of COLUMNS, counted on
    two grids of the same shape: public class numbers and surveyed column numbers."""
    nk = len(COLUMNS)
    flat = cls[mask].astype(np.int64) * nk + surveyed[mask]       # one number per pair (class, column)
    tab = np.bincount(flat, minlength=(len(PUBLIC_CLASSES) + 1) * nk).reshape(-1, nk)
    return tab[1:] * CELL * CELL                                  # without row 0, outside the parcel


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
    overall = tab.sum(axis=0) / max(tab.sum(), 1e-9)              # shares of all ground together
    full = tab.shape[0] == len(PUBLIC_CLASSES)
    groups = collapse_woody(tab) if full else tab
    group_shares = (groups + prior_m2 * overall) / (groups.sum(axis=1, keepdims=True) + prior_m2)
    if not full:
        return group_shares
    parent = np.repeat(group_shares, len(WOODY_STATES), axis=0)   # for every class, the shares of its group
    return (tab + prior_m2 * parent) / (tab.sum(axis=1, keepdims=True) + prior_m2)


class VocabularyError(RuntimeError):
    """A stored table does not fit the classes and categories of this code."""


def check_vocabulary(stored: dict, what: str) -> None:
    """A stored table is only valid for the classes and columns it was learned with."""
    if stored.get('public_classes') != PUBLIC_CLASSES or stored.get('columns') != COLUMNS:
        raise VocabularyError(f'{what} was learned with other classes or categories than this code uses: '
                              'run  python src/calibrate.py  and  python src/evaluate.py  again')
