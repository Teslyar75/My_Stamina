"""Ctrl+10, Ctrl+11… — двухзначные номера зон и раскладка на нажатия."""
from __future__ import annotations

from stamina import nav


def _rows():
    return nav.zone_hotkeys(list(nav.ZONE_ORDER))


def test_every_zone_has_a_key():
    """Без клавиши не остаётся ни одна зона, включая терраформер."""
    rows = _rows()
    zones = {zone for _key, zone in rows}
    assert zones == set(nav.ZONE_ORDER)
    assert all(key for key, _zone in rows)


def test_first_eight_are_sequential():
    """Первые позиции идут подряд: 1,2,3… без прыжков."""
    keys = [int(k) for k, _z in _rows() if k.isdigit() and k not in ("0", "9")]
    assert keys[:8] == list(range(1, 9))


def test_terraformer_gets_two_digit_key():
    rows = dict((zone, key) for key, zone in _rows())
    assert rows["terraformer"] == "10"
    assert rows["shop"] == "11", "новый отсек не сдвигает прежние номера"


def test_fixed_keys_kept():
    rows = dict((zone, key) for key, zone in _rows())
    assert rows["lab"] == "0"
    assert rows["settings"] == "9"
    assert rows["bridge"] == "1"


def test_hotkey_codes_split():
    """Номер раскладывается на отдельные нажатия: 10 → 1, 0."""
    assert nav.hotkey_codes("1") == ["1"]
    assert nav.hotkey_codes("10") == ["1", "0"]
    assert nav.hotkey_codes("12") == ["1", "2"]


def test_digit_for_zone():
    assert nav.digit_for("terraformer") == "10"
    assert nav.digit_for("bridge") == "1"


def test_no_duplicates():
    keys = [k for k, _ in _rows()]
    assert len(keys) == len(set(keys)), keys
