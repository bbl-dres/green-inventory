"""Shared by all tests.  The modules under test live in ../src and import each other by
plain name, so that folder is put on the import path here."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from table import COLUMNS, PUBLIC_CLASSES, public_class  # noqa: E402


@pytest.fixture
def record():
    """Makes the record of a surveyed parcel as calibrate.count_parcel writes it: so
    many m² of public garden, a share of it recorded as Wiesen, and so many m² of
    sealed ground the survey does not record.  `trees` are (surveyed, public crowns)."""

    def make(site, garden_m2, sealed_m2, wiesen_share, sites=None, trees=(0, 0)):
        tab = np.zeros((len(PUBLIC_CLASSES), len(COLUMNS)))
        tab[public_class('garden') - 1, COLUMNS.index('Wiesen')] = garden_m2 * wiesen_share
        tab[public_class('garden') - 1, 0] = garden_m2 * (1 - wiesen_share)
        tab[public_class('sealed') - 1, 0] = sealed_m2
        return {
            'site': site,
            'sites': sites or [site],
            'area_m2': garden_m2 + sealed_m2,
            'crosstab': tab.tolist(),
            'surveyed_trees': trees[0],
            'public_trees': trees[1],
        }

    return make
