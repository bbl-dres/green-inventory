"""Hypothesis 2: kinds of ground, the answers on who maintains them, and the table and the
test built on them (src/greeninv/core/table.py, src/greeninv/evaluate/responsibility.py).  No network."""

import numpy as np
import pytest

from greeninv.core.table import (
    ASKED,
    COLUMNS,
    GROUND_GROUPS,
    KIND_OF_GROUP,
    KINDS,
    PUBLIC_CLASSES,
    answers_from,
    kind_rows,
    largest_maintained,
    maintained,
    profile_shares,
    profile_table,
    public_class,
    shares_where_maintained,
    sum_tables,
    table_where_maintained,
)
from greeninv.evaluate import responsibility as er

BELAEGE, WIESEN = COLUMNS.index('Beläge'), COLUMNS.index('Wiesen')


def table(garden_wiesen=0.0, sealed=0.0, sealed_recorded=0.0, cropland=0.0):
    """The table of a Standort: garden recorded as Wiesen in full, sealed ground of which
    a share is recorded as Beläge, and a field nobody records."""
    tab = np.zeros((len(PUBLIC_CLASSES), len(COLUMNS)))
    tab[public_class('garden') - 1, WIESEN] = garden_wiesen
    tab[public_class('sealed') - 1, BELAEGE] = sealed * sealed_recorded
    tab[public_class('sealed') - 1, 0] = sealed * (1 - sealed_recorded)
    tab[public_class('cropland') - 1, 0] = cropland
    return tab


def test_every_ground_group_has_a_kind_and_the_kinds_cover_all_classes():
    assert set(KIND_OF_GROUP) == set(GROUND_GROUPS) and set(KIND_OF_GROUP.values()) == set(KINDS)
    assert sum(kind_rows(k).sum() for k in KINDS) == len(PUBLIC_CLASSES)
    assert set(ASKED) == set(KINDS) - {'green', 'river'}


def test_a_kind_counts_as_maintained_from_a_quarter_recorded():
    assert answers_from(table(sealed=100, sealed_recorded=0.25))['paved'] is True
    assert answers_from(table(sealed=100, sealed_recorded=0.24))['paved'] is False
    assert answers_from(table(garden_wiesen=100)) == {k: False for k in ASKED}  # a kind that is not there: no


def test_green_ground_is_always_maintained_and_a_river_never():
    none, all_ = maintained({}), maintained({k: True for k in ASKED})
    assert none[public_class('garden') - 1] and not none[public_class('sealed') - 1]
    assert all_[public_class('sealed') - 1] and all_[public_class('forest') - 1]
    assert not all_[public_class('river') - 1]


def test_the_table_counts_an_asked_kind_only_where_it_is_maintained():
    yes, no = table(garden_wiesen=100, sealed=100, sealed_recorded=0.8), table(garden_wiesen=100, sealed=100)
    total = table_where_maintained([yes, no], [answers_from(yes), answers_from(no)])
    sealed = total[public_class('sealed') - 1]
    assert sealed.sum() == pytest.approx(100) and sealed[BELAEGE] == pytest.approx(
        80
    )  # the second Standort's yard is left out
    assert total[public_class('garden') - 1, WIESEN] == pytest.approx(200)  # green ground from both
    shares = shares_where_maintained([yes, no], prior_m2=1e-6)
    assert shares[public_class('sealed') - 1, BELAEGE] == pytest.approx(0.8)  # not the average 0.4


def test_without_the_ground_a_farm_declares_the_rest_of_the_farmland_is_judged_on_its_own():
    tab = table(garden_wiesen=100, cropland=1000)
    tab[public_class('cropland') - 1, WIESEN] = 50  # a strip beside the field that is in the survey
    farmed = table(cropland=1000)  # the field itself is declared by a farm
    rest = tab - farmed  # what no farm declares
    assert answers_from(tab)['farmland'] is False  # 5 % of all the farmland is recorded …
    assert answers_from(rest)['farmland'] is True  # … but all of what no farm declares
    shares = shares_where_maintained([rest], prior_m2=1e-6)
    assert shares[public_class('cropland') - 1, WIESEN] == pytest.approx(1.0)
    # A kind named in `always` counts as maintained whatever the table says.
    untended = table(garden_wiesen=100, sealed=100)
    assert shares_where_maintained([untended], always=('paved',), prior_m2=1e-6)[
        public_class('sealed') - 1, 0
    ] == pytest.approx(1.0)


def test_tables_of_parcels_add_up_and_a_missing_part_is_empty():
    recs = [
        {'crosstab': table(garden_wiesen=10).tolist(), 'farmed': None},
        {'crosstab': table(garden_wiesen=5).tolist(), 'farmed': table(cropland=7).tolist()},
    ]
    assert sum_tables(recs)[public_class('garden') - 1, WIESEN] == 15
    assert sum_tables(recs, 'farmed').sum() == 7


def record(site, tab, municipality='Bern', year=2024):
    return {
        'site': site,
        'sites': [site],
        'municipality': municipality,
        'year': year,
        'area_m2': float(tab.sum()),
        'crosstab': tab.tolist(),
        'farmed': None,
        'building_right': None,
    }


def test_where_the_yard_is_maintained_at_some_standorte_only_the_answers_repair_the_estimate():
    # Ten Standorte with the same garden and yard; at every other one the yard is recorded in full.
    recs = [record(i, table(garden_wiesen=1000, sealed=1000, sealed_recorded=1.0 if i % 2 else 0.0)) for i in range(10)]
    result = er.evaluate(recs)
    total = result['targets']['Inventar gesamt']
    # Without answers every yard gets the share of the nine others: 4/9 or 5/9 of 1000 m², so 556 m² off on a mean of 1500.
    assert total['no answers']['typical_error'] == pytest.approx(0.37, abs=0.01)
    assert total['answers']['typical_error'] < 0.02 and total['passes']
    assert result['units_answering_yes']['paved'] == 5
    assert result['kinds']['paved']['units_maintained'] == 5


def test_the_units_are_filed_by_region_and_by_year_of_survey():
    recs = [record(1, table(garden_wiesen=100)), record(2, table(garden_wiesen=100), municipality='Aadorf', year=2014)]
    units = er.unit_tables(recs)
    assert [u['in_agglomeration'] for u in units] == [True, False] and [u['year'] for u in units] == [2024, 2014]


def test_the_most_ground_of_a_kind_any_parcel_has_maintained_is_the_limit_of_what_the_table_has_seen():
    tabs = [table(garden_wiesen=100, sealed=300, sealed_recorded=1.0), table(garden_wiesen=250, sealed=900)]
    seen = largest_maintained(tabs)
    assert seen['green'] == 250  # green ground counts on every parcel
    assert seen['paved'] == 300  # the larger yard is not maintained, so it sets no limit
    assert seen['forest'] == 0  # a kind no parcel has maintained: any of it is beyond the table


def test_a_category_divides_into_its_profiles_and_a_class_without_examples_leans_on_its_group():
    # Three profiles: two of one category (0), one of another (1).  Garden under open sky records them 30 : 10, and 5 m².
    tab = np.zeros((len(PUBLIC_CLASSES), 3))
    garden, under_trees = public_class('garden') - 1, public_class('garden', 'tree') - 1
    sealed = public_class('sealed') - 1
    tab[garden] = [30, 10, 5]
    tab[under_trees] = [0, 0, 20]  # nothing of category 0 here
    shares = profile_shares(tab, [0, 0, 1], prior_m2=1e-9)
    assert shares[garden] == pytest.approx([0.75, 0.25, 1.0])  # within a category the shares sum to 1
    assert shares[under_trees, :2] == pytest.approx([0.75, 0.25])  # from its ground group
    assert shares[sealed, :2] == pytest.approx([0.75, 0.25])  # from all ground


def test_the_profile_tables_of_parcels_add_up_from_their_sparse_form():
    recs = [{'profiles': [[0, 1, 10.0], [3, 2, 5.0]]}, {'profiles': [[0, 1, 2.5]]}, {'profiles': None}]
    tab = profile_table(recs, 3)
    assert tab.shape == (len(PUBLIC_CLASSES), 3) and tab[0, 1] == 12.5 and tab[3, 2] == 5.0 and tab.sum() == 17.5
