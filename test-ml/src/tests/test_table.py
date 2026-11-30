"""The vocabulary and the arithmetic of the translation table (src/greeninv/core/table.py)."""

import numpy as np
import pytest

from greeninv.core.config import CELL
from greeninv.core.table import (
    COLUMNS,
    GROUND_GROUPS,
    PUBLIC_CLASSES,
    WOODY_STATES,
    VocabularyError,
    check_vocabulary,
    class_areas,
    collapse_woody,
    crosstab,
    ground_group,
    public_class,
    shares_from,
    woody_state,
)

# Every label the ground layer returned on the surveyed parcels (30 November 2026).
LABELS = {
    '9.2 Bauten': 'building',
    '9221 Gründach': 'green_roof',
    '9.0.2 Versiegelte vegetationslose Fläche ohne erkennbare Nutzung': 'sealed',
    '9.3.2 Asphalt- und Betonstrasse': 'sealed',
    '9.3.3 Naturstrasse, Weg': 'sealed',
    '9.3.4 Bahngleis': 'sealed',
    '9.4 Versiegeleter Sportplatz, Parkplatz etc.': 'sealed',
    '8.2.3 Hackfruchtacker (Sommerkultur), Garten': 'garden',
    '4.0.0.0.1 Rasen, dynamisch': 'lawn',
    '4.0.0.0.2 Rasen, mittel dynamisch': 'lawn',
    '4.0.0.0.3 Rasen, nicht dynamisch': 'lawn',
    '4 Grünland (Naturrasen, Wiesen und Weiden)': 'grassland',
    '4.0 Kunstrasen': 'grassland',
    '4.0.1 Kunstwiese auf Fruchtfolgefläche': 'grassland',
    '4.5.1 Talfettwiesen (Fromentalwiese)': 'grassland',
    '4.5.2 Bergfettwiese (Goldhaferwiese)': 'grassland',
    '4.5.3 Talfettweide (Kammgrasweide)': 'grassland',
    '8.1 Baumschulen, Obstgärten, Rebberge': 'cropland',
    '8.1.5 Niederstammobstgarten': 'cropland',
    '8.1.6 Rebberg': 'cropland',
    '8.2 Feldkulturen (Äcker)': 'cropland',
    '6 Wälder': 'forest',
    '6.2 Buchenwälder': 'forest',
    '6.2.3 Waldmeister-Buchenwald': 'forest',
    '6.2.4 Zahnwurz-Buchenwald': 'forest',
    '6.3.3 Eichen- Hainbuchenwald': 'forest',
    '6.4 Wärmeliebende Föhrenwälder': 'forest',
    '5.3 Gebüsche': 'shrub_herb',
    '7.1 Trittrasen und Ruderalfluren': 'shrub_herb',
    '1.1 Stehende Gewässer': 'water',
    '1.1.1.2 Brunnen': 'water',
    '1.1.X Stehendes Gewässer mit Vegetation': 'water',
    '1.2 Fliessgewässer': 'river',
    '2.1 Ufer mit Vegetation': 'other',
    '2.1.2.1 Stillwasser-Röhricht': 'other',
    '2.1.2.2 Flussufer- und Landröhricht': 'other',
    '2.2.1 Grossseggenried': 'other',
    '2.3.2 Nährstoffreiche Feuchtwiesen (Sumpfdotterblumenwiese)/Feuchte Hochstaudenflur (Spierstaudenflur)': 'other',
    '3 Gletscher, Fels, Schutt und Geröll': 'other',
}


@pytest.mark.parametrize('label, group', LABELS.items())
def test_every_label_met_has_its_group(label, group):
    assert ground_group(label) == group


def test_labels_that_are_missing_or_unknown_are_other():
    assert ground_group(None) == 'other'
    assert ground_group('') == 'other'
    assert ground_group('STR111X Wasserbecken') == 'other'


def test_garden_is_not_confused_with_the_other_crops():
    assert ground_group('8.2.3 Hackfruchtacker (Sommerkultur), Garten') == 'garden'
    assert ground_group('8.2.1 Wintergetreide') == 'cropland'


def test_woody_state():
    assert woody_state('6000 Einzelbaum') == 'tree'
    assert woody_state('5.3 Gebüsche') == 'shrub'
    assert woody_state(None) == 'shrub'


def test_public_class_numbers_match_the_list():
    for g in GROUND_GROUPS:
        for w in WOODY_STATES:
            assert PUBLIC_CLASSES[public_class(g, w) - 1] == f'{g}/{w}'
    assert public_class('building') == 1
    assert public_class('other', 'tree') == len(PUBLIC_CLASSES)


def test_class_areas_counts_cells_and_ignores_outside():
    cls = np.zeros((4, 4), 'uint8')
    cls[:2, :] = public_class('garden')  # 8 cells
    cls[2, :] = public_class('sealed')  # 4 cells; the last row stays outside (0)
    a = class_areas(cls)
    assert a[public_class('garden') - 1] == 8 * CELL * CELL
    assert a[public_class('sealed') - 1] == 4 * CELL * CELL
    assert a.sum() == 12 * CELL * CELL


def test_crosstab_puts_every_cell_of_the_parcel_in_one_place():
    cls = np.full((2, 3), public_class('garden'), 'uint8')
    cls[1, :] = public_class('garden', 'tree')
    surveyed = np.array([[1, 1, 0], [2, 0, 0]], 'uint8')  # 1 = Rasen, 2 = Wiesen, 0 = not recorded
    mask = np.ones((2, 3), bool)
    mask[1, 2] = False  # one cell outside the parcel
    tab = crosstab(cls, surveyed, mask)
    assert tab.shape == (len(PUBLIC_CLASSES), len(COLUMNS))
    cell = CELL * CELL
    assert tab[public_class('garden') - 1, COLUMNS.index('Rasen')] == 2 * cell
    assert tab[public_class('garden') - 1, 0] == 1 * cell
    assert tab[public_class('garden', 'tree') - 1, COLUMNS.index('Wiesen')] == 1 * cell
    assert tab.sum() == 5 * cell


def test_collapse_woody_adds_the_three_states_of_a_group():
    tab = np.arange(len(PUBLIC_CLASSES) * len(COLUMNS), dtype=float).reshape(len(PUBLIC_CLASSES), -1)
    g = collapse_woody(tab)
    assert g.shape == (len(GROUND_GROUPS), len(COLUMNS))
    assert np.allclose(g[0], tab[0] + tab[1] + tab[2])
    assert np.isclose(g.sum(), tab.sum())


def _table():
    tab = np.zeros((len(PUBLIC_CLASSES), len(COLUMNS)))
    tab[public_class('garden') - 1, COLUMNS.index('Wiesen')] = 80_000
    tab[public_class('garden') - 1, 0] = 20_000
    tab[public_class('garden', 'shrub') - 1, COLUMNS.index('Hecken')] = 10  # seen on 10 m² only
    tab[public_class('sealed') - 1, 0] = 50_000
    return tab


def test_shares_sum_to_one_in_every_row():
    for tab in (_table(), collapse_woody(_table()), np.zeros((len(PUBLIC_CLASSES), len(COLUMNS)))):
        s = shares_from(tab)
        assert np.allclose(s.sum(axis=1), 1) or not tab.any()


def test_a_class_seen_on_much_ground_keeps_its_own_shares():
    s = shares_from(_table())
    assert s[public_class('garden') - 1, COLUMNS.index('Wiesen')] == pytest.approx(0.8, abs=0.01)


def test_a_class_seen_on_little_ground_leans_on_its_group():
    s = shares_from(_table())
    row = s[public_class('garden', 'shrub') - 1]
    assert row[COLUMNS.index('Hecken')] < 0.05  # 10 m² do not make it a hedge class
    assert row[COLUMNS.index('Wiesen')] > 0.7  # it looks like the garden it lies in


def test_a_class_never_seen_takes_the_shares_of_its_group():
    s = shares_from(_table())
    assert np.allclose(s[public_class('garden', 'tree') - 1], collapse_shares()[GROUND_GROUPS.index('garden')])


def collapse_shares():
    return shares_from(collapse_woody(_table()))


def test_a_stored_table_with_other_classes_is_refused():
    check_vocabulary({'public_classes': PUBLIC_CLASSES, 'columns': COLUMNS}, 'x')
    with pytest.raises(VocabularyError):
        check_vocabulary({'public_classes': PUBLIC_CLASSES[::-1], 'columns': COLUMNS}, 'x')
    with pytest.raises(VocabularyError):
        check_vocabulary({'columns': COLUMNS}, 'x')


def test_a_generated_file_is_written_whole_or_not_at_all(tmp_path, monkeypatch):
    from greeninv.core import config

    f = tmp_path / 'model' / 'table.json'
    config.save_text(f, 'first\n')
    assert f.read_bytes() == b'first\n' and [p.name for p in f.parent.iterdir()] == ['table.json']

    def fails(src, dst):
        raise OSError('disk full')

    monkeypatch.setattr(config.os, 'replace', fails)
    with pytest.raises(OSError):
        config.save_text(f, 'second\n')
    assert f.read_bytes() == b'first\n' and [p.name for p in f.parent.iterdir()] == [
        'table.json'
    ]  # the old file, and no rest
