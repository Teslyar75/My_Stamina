"""Тесты для модуля фразовых глаголов."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from stamina.english import phrasal


def test_phrasal_db_load() -> None:
    """База фразовых глаголов загружается без ошибок."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    entries = db.get_all()
    assert len(entries) > 0
    assert db._data is not None
    assert db._data['version'] == 1
    # Проверяем структуру первой записи
    first = entries[0]
    assert 'phrase' in first
    assert 'meaning_ru' in first
    assert 'level' in first
    assert 'examples' in first


def test_phrasal_db_search_by_phrase() -> None:
    """Поиск по фразе работает."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    # Поиск по части фразы
    results = db.search("give")
    assert len(results) > 0
    for r in results:
        assert "give" in r['phrase'].lower()


def test_phrasal_db_search_by_meaning() -> None:
    """Поиск по значению (на русском) работает."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    # Поиск по русскому значению
    results = db.search("давать")
    assert len(results) > 0
    for r in results:
        assert "давать" in r['meaning_ru'].lower()


def test_phrasal_db_search_case_insensitive() -> None:
    """Поиск нечувствителен к регистру."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    results_lower = db.search("give up")
    results_upper = db.search("GIVE UP")
    results_mixed = db.search("Give Up")
    
    assert len(results_lower) == len(results_upper) == len(results_mixed)
    assert len(results_lower) > 0


def test_phrasal_db_search_empty() -> None:
    """Пустой запрос возвращает все записи."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    results = db.search("")
    all_entries = db.get_all()
    assert len(results) == len(all_entries)


def test_phrasal_db_search_no_results() -> None:
    """Несуществующий запрос возвращает пустой список."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    results = db.search("xyznonexistent")
    assert results == []


def test_phrasal_entry_structure() -> None:
    """Проверка структуры записи Entry."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    entries = db.get_all()
    for entry in entries:
        assert isinstance(entry['phrase'], str)
        assert isinstance(entry['meaning_ru'], str)
        assert isinstance(entry['level'], str)
        assert entry['level'] in ('A1', 'A2', 'B1', 'B2', 'C1', 'C2')
        assert isinstance(entry['examples'], list)
        assert 'particles' in entry
        assert isinstance(entry['particles'], list)
        for ex in entry['examples']:
            assert 'en' in ex
            assert 'ru' in ex
            assert isinstance(ex['en'], str)
            assert isinstance(ex['ru'], str)
            assert len(ex['en']) > 0
            assert len(ex['ru']) > 0


def test_phrasal_db_search_by_particles() -> None:
    """Поиск по частицам работает."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    # Поиск по частице "up"
    results = db.search("up")
    assert len(results) > 0
    for r in results:
        # Минимум одна запись должна содержать "up" в фразе или частицах
        has_up = "up" in r['phrase'].lower() or any("up" in p.lower() for p in r.get('particles', []))
        assert has_up, f"Expected 'up' in {r['phrase']} or particles {r.get('particles', [])}"


def test_phrasal_db_search_by_example_en() -> None:
    """Поиск по английскому примеру работает."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    # Ищем в примерах
    results = db.search("traffic")
    assert len(results) > 0
    found_in_example = False
    for r in results:
        for ex in r.get('examples', []):
            if 'traffic' in ex['en'].lower():
                found_in_example = True
                break
    assert found_in_example, "Expected to find 'traffic' in example"


def test_phrasal_db_search_by_example_ru() -> None:
    """Поиск по русскому примеру работает."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    # Ищем в русских примерах: "онлайн" существует в примере для "look up"
    results = db.search("онлайн")
    assert len(results) > 0


def test_phrasal_by_verb() -> None:
    """Фильтрация по базовому глаголу работает."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    # Получаем все связки для глагола "give"
    entries = db.by_verb("give")
    assert len(entries) > 0
    for e in entries:
        assert "give" in e['phrase'].lower()


def test_phrasal_by_verb_no_entries() -> None:
    """Фильтрация по несуществующему глаголу возвращает пустой список."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    entries = db.by_verb("nonexistentverb")
    assert entries == []


def test_phrasal_total_entries() -> None:
    """Проверка общего количества записей и базовых глаголов."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    db = phrasal.PhrasalDB(data_path)
    
    all_entries = db.get_all()
    verbs = db.verbs()
    
    # Данные содержат 20 базовых глаголов и 152 записи
    assert len(verbs) == 20, f"Expected 20 verbs, got {len(verbs)}"
    assert len(all_entries) == 152, f"Expected 152 entries, got {len(all_entries)}"


def test_dataset_integrity_and_screenshot_entries() -> None:
    """Целостность общей базы: id уникальны, поля заполнены, 34 связки со скриншотов."""
    import json
    path = os.path.join(os.path.dirname(__file__), '..', 'stamina', 'english', 'data', 'phrasal_verbs.json')
    data = json.load(open(path, encoding='utf-8'))
    ids = [e['id'] for v in data['verbs'] for e in v['entries']]
    assert len(ids) == len(set(ids)) >= 150
    for v in data['verbs']:
        assert v['verb'] and v['ru']
        for e in v['entries']:
            assert e['phrase'].startswith(v['verb']) and e['meaning_ru'] and e['examples']
    shots = {v['verb']: sum(e['source'] == 'easy_english_academmy' for e in v['entries']) for v in data['verbs']}
    assert {k: n for k, n in shots.items() if n} == {'give': 9, 'look': 7, 'take': 10, 'come': 8}


def test_phrasal_tab_only_for_english() -> None:
    from stamina.english.screen import subpages_for
    assert 'phrasal' in [n for n, _ in subpages_for('en')]
    assert 'phrasal' not in [n for n, _ in subpages_for('de')]


def test_phrasal_page_builds() -> None:
    """Страница строится: слева 20 глаголов, ☰ сворачивает, фильтр уровня работает."""
    import pytest
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('нет дисплея')
    root.withdraw()
    try:
        from stamina.english.pages_phrasal import PhrasalPage
        page = PhrasalPage(root, None)
        assert len(page.verb_buttons) == 20
        assert page.current_verb == 'give' and len(page.visible_entries()) == 9
        page.set_level('B1')
        assert all(e['level'] == 'B1' for e in page.visible_entries())
        page.set_level(None)
        page.var_search.set('dictionary')
        assert any(e['id'] == 'look-up' for e in page.visible_entries())
        page.toggle_menu()
        assert page.menu_open is False
    finally:
        root.destroy()


def test_phrasal_hide_translation_default_and_toggle() -> None:
    """По умолчанию: сверху EN фраза (перевод скрыт), снизу RU пример (EN скрыт); чекбокс открывает всё."""
    import pytest
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('нет дисплея')
    root.withdraw()
    try:
        from stamina.english.pages_phrasal import PhrasalPage
        page = PhrasalPage(root, None)
        first = page.visible_entries()[0]
        eid = first['id']
        w = page._card_widgets[eid]
        assert page.hide_ru.get() is True
        assert w['ru_lbl'].cget('text') == ''
        assert w['ex_ru_labels'][0].cget('text') == first['examples'][0]['ru']
        assert w['ex_en_labels'][0].cget('text') == ''

        page.set_hide_translation(False)
        assert page.hide_ru.get() is False
        assert w['ru_lbl'].cget('text') == first['meaning_ru']
        assert w['ex_en_labels'][0].cget('text') == first['examples'][0]['en']

        page.set_hide_translation(True)
        assert w['ru_lbl'].cget('text') == ''
        assert w['ex_en_labels'][0].cget('text') == ''
    finally:
        root.destroy()


def test_phrasal_hint_hold_reveals_in_place_and_preserves_checkbox() -> None:
    """Удержание 💡 открывает перевод фразы и EN оригинал примера; отпускание скрывает, чекбокс не меняется."""
    import pytest
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('нет дисплея')
    root.withdraw()
    try:
        from stamina.english.pages_phrasal import PhrasalPage
        page = PhrasalPage(root, None)
        entries = page.visible_entries()
        e0, e1 = entries[0], entries[1]
        eid0, eid1 = e0['id'], e1['id']
        w0, w1 = page._card_widgets[eid0], page._card_widgets[eid1]
        assert page.hide_ru.get() is True

        page.hint_down(eid0)
        assert page.hide_ru.get() is True
        assert w0['ru_lbl'].cget('text') == e0['meaning_ru']
        assert w0['ex_en_labels'][0].cget('text') == e0['examples'][0]['en']
        assert w1['ru_lbl'].cget('text') == ''
        assert w1['ex_en_labels'][0].cget('text') == ''

        page.hint_up(eid0)
        assert page.hide_ru.get() is True
        assert w0['ru_lbl'].cget('text') == ''
        assert w0['ex_en_labels'][0].cget('text') == ''
        assert w0['ex_ru_labels'][0].cget('text') == e0['examples'][0]['ru']
    finally:
        root.destroy()


def test_phrasal_mic_scanner_checks_example_en() -> None:
    """Микрофон 🎤 проверяет английский оригинал нижнего примера (example.en), не русский текст."""
    import pytest
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('нет дисплея')
    root.withdraw()
    try:
        from stamina.english.check import SpeechCheck
        from stamina.english.pages_phrasal import PhrasalPage
        page = PhrasalPage(root, None)
        assert isinstance(page.check, SpeechCheck)
        first = page.visible_entries()[0]
        eid = first['id']
        assert page._card_widgets[eid]['btn_mic'] is not None
        assert page._card_widgets[eid]['btn_hint'] is not None

        target = page._target_text(first)
        assert target == first['examples'][0]['en']
        assert target != first['examples'][0]['ru']
        page.start_mic(first)
        assert page.active_entry_id == eid
        page.on_speech([target], None)
        assert page._scores.get(eid, 0) >= 80
    finally:
        root.destroy()


def test_phrasal_known_checkbox_border_menu_and_persistence() -> None:
    """Чекбокс «Знаю»: зелёная рамка, карточка остаётся на месте, меню ☰ показывает счётчик, сохраняется в progress."""
    import pytest
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('нет дисплея')
    root.withdraw()
    try:
        from stamina.english.pages_phrasal import PhrasalPage
        from stamina.theme import GREEN

        class FakeProgress:
            def __init__(self) -> None:
                self.data: dict = {}
                self.saved = 0

            def save(self) -> None:
                self.saved += 1

        class FakeCtx:
            def __init__(self) -> None:
                self.progress = FakeProgress()

        ctx = FakeCtx()
        page = PhrasalPage(root, ctx)
        entries = page.visible_entries()
        eid = entries[0]['id']
        total = len(entries)

        assert page.is_known(eid) is False
        assert page.verb_known_counts('give') == (0, total)

        page.set_known(eid, True)
        assert page.is_known(eid) is True
        assert len(page.visible_entries()) == total  # карточка НЕ скрывается и НЕ удаляется
        assert page._card_widgets[eid]['card'].cget('highlightbackground') == GREEN
        assert page.verb_known_counts('give') == (1, total)
        assert f'1/{total}' in page.verb_buttons['give'].text
        assert eid in ctx.progress.data['phrasal_known']
        assert ctx.progress.saved >= 1

        # Пересоздание страницы с тем же progress восстанавливает отметку «Знаю»
        page2 = PhrasalPage(root, ctx)
        assert page2.is_known(eid) is True
        assert page2._card_widgets[eid]['card'].cget('highlightbackground') == GREEN
    finally:
        root.destroy()



def test_phrasal_quality_reps_threshold_target_and_persistence() -> None:
    """Повторы >80%: 80 не считается, 81+ считается; цель 5/10/15/20, статус выполнения и сохранение в progress."""
    import pytest
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('нет дисплея')
    root.withdraw()
    try:
        from stamina.english.pages_phrasal import PhrasalPage

        class FakeProgress:
            def __init__(self) -> None:
                self.data: dict = {}
                self.saved = 0

            def save(self) -> None:
                self.saved += 1

        class FakeCtx:
            def __init__(self) -> None:
                self.progress = FakeProgress()

        ctx = FakeCtx()
        page = PhrasalPage(root, ctx)
        first = page.visible_entries()[0]
        eid = first['id']

        assert page.rep_target() == 5
        assert page.rep_count(eid) == 0
        assert page.is_rep_completed(eid) is False
        assert page._card_widgets[eid]['rep_lbl'].cget('text') == '0/5'

        # Строго > 80: 80 НЕ засчитывается, 81 засчитывается
        assert page.record_rep(eid, 80) is False
        assert page.rep_count(eid) == 0
        assert page.record_rep(eid, 81) is True
        assert page.rep_count(eid) == 1
        assert page._card_widgets[eid]['rep_lbl'].cget('text') == '1/5'

        for _ in range(4):
            assert page.record_rep(eid, 90) is True
        assert page.rep_count(eid) == 5
        assert page.is_rep_completed(eid) is True
        assert page._card_widgets[eid]['rep_lbl'].cget('text') == '✓ 5/5'

        # Смена цели на 10 -> снова не завершено, отображается 5/10
        page.set_rep_target(10)
        assert page.rep_target() == 10
        assert page.is_rep_completed(eid) is False
        assert page._card_widgets[eid]['rep_lbl'].cget('text') == '5/10'
        assert ctx.progress.data['phrasal_reps'][eid] == 5
        assert ctx.progress.data['phrasal_rep_target'] == 10

        # Пересоздание страницы восстанавливает счётчик и цель
        page2 = PhrasalPage(root, ctx)
        assert page2.rep_target() == 10
        assert page2.rep_count(eid) == 5
    finally:
        root.destroy()



if __name__ == "__main__":
    test_phrasal_db_load()
    test_phrasal_db_search_by_phrase()
    test_phrasal_db_search_by_meaning()
    test_phrasal_db_search_case_insensitive()
    test_phrasal_db_search_empty()
    test_phrasal_db_search_no_results()
    test_phrasal_entry_structure()
    print("All tests passed!")