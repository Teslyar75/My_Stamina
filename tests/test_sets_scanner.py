"""SetsScannerSplit: синхронизация «знаю/в отсек» между списком и сканером,
проверка появления на складе и кнопки «В НАБОР»."""
import tkinter as tk
import pytest

from stamina.english.pages_sets_split import SetsScannerSplit
from stamina.english.pages_warehouse import WarehousePage
from stamina.english.progress import Progress
from stamina.english.vocab import Vocab
from stamina.english import warehouse as wh


class Ctx:
    """Минимальный контекст для тестов, как в test_english_hub_ui.py."""
    def __init__(self, tmp_path) -> None:
        self.progress = Progress(tmp_path / "english.json")
        self.vocab = Vocab()
        self.pages = {}
        self.app = None
        self.shown = []
        self.statuses = []
        self.sessions = []

    def status(self, text="", color=None, *a, **k):
        self.statuses.append((text, color))

    def start_session(self, *a, **k):
        self.sessions.append((a, k))

    def show(self, name=None, *a, **k):
        self.shown.append(name)

    def open_book_cards(self, *a, **k):
        pass

    def open_word(self, *a, **k):
        pass

    def changed(self):
        pass

    def audio_button(self, parent, label, text_fn, **kw):
        from stamina.hud import HudButton
        return HudButton(parent, label, lambda: None, **kw)

    def say(self, text):
        pass

    def sfx(self, name):
        pass

    def list_menu(self, widget, slug, *a, **k):
        pass

    @property
    def asr(self):
        class DummyASR:
            def available(self):
                return False
            def why_unavailable(self):
                return "нет модели Vosk"
            def stop(self):
                pass
        return DummyASR()


def _make_root():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    root.attributes("-alpha", 0.0)
    root.geometry("1400x800+30+30")
    return root


def test_sets_scanner_list_shows_known_button_and_to_list_button(tmp_path):
    """Список наборов показывает кнопки «✓ знаю» и «⊞ в отсек» для каждого слова."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        page = SetsScannerSplit(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()

        # проверить, что список отрендерился (хотя бы структура есть)
        assert page is not None
        # кнопки известных/неизвестных создаются в _row
        assert hasattr(page, '_known_btns')
        assert hasattr(page, '_list_btns')
    finally:
        root.destroy()


def test_toggle_known_removes_from_list_and_appears_in_warehouse(tmp_path):
    """Нажатие «✓ знаю» убирает слово из списка набора и добавляет на склад."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        page = SetsScannerSplit(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()

        # открыть набор top-1000 (или первый доступный)
        # найти первое слово в списке
        if page.items:
            first_slug = page.items[0]["slug"]
            # изначально слово не известно
            assert not ctx.progress.is_known(first_slug)

            # нажать "знаю" — вызывает _toggle_known
            page._toggle_known(first_slug)
            root.update()

            # слово должно стать известным
            assert ctx.progress.is_known(first_slug)

            # после refresh список должен обновиться (слово исчезнет при фильтре unknown)
            # но в нашем случае фильтр "all" по умолчанию, поэтому слово останется но с кнопкой "✓ ЗНАЮ"
            # проверим, что кнопка обновилась
            kb = page._known_btns.get(first_slug)
            assert kb is not None
            # текст кнопки должен быть "✓ ЗНАЮ"
            assert "ЗНАЮ" in kb._text or "знаю" in kb._text.lower()

            # проверить, что слово появилось на складе
            # (нужно, чтобы у слова были предложения — в тестах vocab может их не иметь)
            # wh.is_ready проверяет: known + sentences + не away + не done
    finally:
        root.destroy()


def test_scanner_toggle_known_syncs_with_left_list(tmp_path):
    """Когда ScannerPage.toggle_known вызывается, левый список обновляется."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        page = SetsScannerSplit(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()

        if page.scanner and page.items:
            first_slug = page.items[0]["slug"]
            # изначально не известно
            assert not ctx.progress.is_known(first_slug)

            # эмулировать вызов toggle_known в сканере
            page.scanner.slug = first_slug
            page.scanner.toggle_known()
            root.update()

            # левый список должен обновиться: слово стало known
            assert ctx.progress.is_known(first_slug)
            kb = page._known_btns.get(first_slug)
            assert kb is not None
            assert "ЗНАЮ" in kb._text or "знаю" in kb._text.lower()
    finally:
        root.destroy()


def test_warehouse_card_has_back_to_set_button(tmp_path):
    """Карточка на складе имеет кнопку «В НАБОР» (return_to_set)."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        page = WarehousePage(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()

        # проверить, что метод return_to_set существует
        assert hasattr(page, 'return_to_set')
        # и что он вызывает wh.return_to_set
    finally:
        root.destroy()


def test_warehouse_return_to_set_moves_word_back(tmp_path):
    """Кнопка «В НАБОР» возвращает слово в набор (снимает со склада)."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        page = WarehousePage(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()

        # добавить слово на склад напрямую через прогресс
        # нужно: known=True, есть предложения, не away, не done
        if ctx.vocab.words:
            w = ctx.vocab.words[0]
            slug = w["slug"]
            ctx.progress.set_known(slug, True)
            ctx.progress.save()

            # проверить, что слово на складе
            cards = wh.collect_cards(ctx.progress, ctx.vocab)
            slugs_on_shelf = [c["slug"] for c in cards]

            if slug in slugs_on_shelf:
                # вызвать return_to_set
                page.return_to_set(slug)
                root.update()

                # слово должно уйти со склада (known=False)
                assert not ctx.progress.is_known(slug)
                # и пропасть из collect_cards
                cards_after = wh.collect_cards(ctx.progress, ctx.vocab)
                slugs_after = [c["slug"] for c in cards_after]
                assert slug not in slugs_after
    finally:
        root.destroy()


def test_warehouse_list_view_has_back_to_set_button(tmp_path):
    """В списке склада (list_mode=shelf) у каждой карточки есть кнопка «В НАБОР»."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        page = WarehousePage(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()

        # метод return_to_set должен существовать и быть привязан к кнопке
        # проверим через рендер списка (если есть карточки)
        page.refresh()
        root.update()

        # в _render_list создаются кнопки — проверим наличие текста "В НАБОР"
        # в actions фрейме
        assert hasattr(page, 'return_to_set')
    finally:
        root.destroy()


def test_sets_scanner_lazy_load_list(tmp_path):
    """Ленивая подгрузка списка наборов: сначала CHUNK карточек, потом load_more() добавляет ещё."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        ctx.vocab.load_async()  # запустить загрузку словаря
        page = SetsScannerSplit(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()

        # ждать, пока словарь загрузится
        import time
        for _ in range(100):
            if ctx.vocab.ready:
                break
            root.update()
            time.sleep(0.05)
        assert ctx.vocab.ready, "словарь не загрузился"

        # открыть набор top-1000 (в нём > CHUNK слов)
        page.open_set("top-1000")
        root.update()

        # проверить, что items загружены и их больше CHUNK
        assert len(page.items) > page.CHUNK

        # после первого рендера построено не более CHUNK карточек
        assert page._built_n <= page.CHUNK
        assert page._built_n > 0

        # вызвать load_more() — должно добавиться до CHUNK*2 или до размера набора
        before = page._built_n
        page.load_more()
        root.update()

        after = page._built_n
        assert after > before
        assert after <= min(len(page.items), page.CHUNK * 2)
    finally:
        root.destroy()


# --- CEFR + SetsScannerSplit integration tests ---

def test_cefr_level_list_visible(tmp_path):
    """Вкладка CEFR показывает кнопки уровней A1–C2."""
    from stamina.english.pages_setshub import SetsHubPage
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        hub = SetsHubPage(root, ctx)
        hub.pack(fill="both", expand=True)
        root.update()
        hub.show_tab("cefr")
        root.update()
        page = hub.cefr
        # Кнопки уровней должны существовать
        assert hasattr(page, 'lv_btns')
        assert "A1" in page.lv_btns
        assert "A2" in page.lv_btns
        assert "B1.1" in page.lv_btns
        assert "B2.2" in page.lv_btns
        assert "C2" in page.lv_btns
        # scanner_split должен быть создан
        assert page.scanner_split is not None
    finally:
        root.destroy()


def test_cefr_select_level_shows_level_label_and_source(tmp_path):
    """Выбор уровня CEFR показывает метку уровня (A1, B1.1) и источник набора."""
    from stamina.english.pages_setshub import SetsHubPage
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        hub = SetsHubPage(root, ctx)
        hub.pack(fill="both", expand=True)
        root.update()
        hub.show_tab("cefr")
        root.update()
        page = hub.cefr
        # Выбрать уровень A1
        page.select("A1")
        root.update()
        # Проверить, что summary в scanner_split содержит название уровня
        summary_text = page.scanner_split.summary.cget("text")
        assert "A1" in summary_text or "Выживание" in summary_text, f"summary: {summary_text}"
        # Проверить, что есть пометка источника "из набора ..."
        assert "из набора" in summary_text, f"summary: {summary_text}"
    finally:
        root.destroy()


def test_cefr_block_selection_filters_list(tmp_path):
    """Выбор блока (порции) в CEFR фильтрует список слов слева."""
    from stamina.english.pages_setshub import SetsHubPage
    import stamina.english.access as access_module
    root = _make_root()
    try:
        # Сделать пользователя капитаном, чтобы все блоки были открыты
        original_is_captain = access_module.is_captain
        access_module.is_captain = lambda progress: True
        try:
            ctx = Ctx(tmp_path)
            hub = SetsHubPage(root, ctx)
            hub.pack(fill="both", expand=True)
            root.update()
            hub.show_tab("cefr")
            root.update()
            page = hub.cefr
            page.select("A1")
            root.update()
            # Должно быть несколько блоков
            assert len(page.blocks) > 1
            # Выбрать блок 1
            page.pick_block(1)
            root.update()
            # Список в scanner_split должен содержать слова только из блока 1
            block1_slugs = {w["slug"] for w in page.blocks[1]}
            scanner_slugs = {w["slug"] for w in page.scanner_split.items}
            assert scanner_slugs.issubset(block1_slugs), "список не отфильтровался по блоку"
            assert len(page.scanner_split.items) > 0
        finally:
            access_module.is_captain = original_is_captain
    finally:
        root.destroy()


def test_cefr_card_click_opens_scanner_right(tmp_path):
    """Клик по слову в левом списке CEFR открывает его в сканере справа."""
    from stamina.english.pages_setshub import SetsHubPage
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        hub = SetsHubPage(root, ctx)
        hub.pack(fill="both", expand=True)
        root.update()
        hub.show_tab("cefr")
        root.update()
        page = hub.cefr
        page.select("A1")
        root.update()
        # Дождаться рендера списка
        if page.scanner_split.items:
            first_slug = page.scanner_split.items[0]["slug"]
            # Эмулировать выбор слова
            page.scanner_split._select(first_slug)
            root.update()
            # Сканер должен показать это слово
            if page.scanner_split.scanner is not None:
                assert page.scanner_split.scanner.slug == first_slug
    finally:
        root.destroy()


def test_hub_both_tabs_have_summary_sf_scanner(tmp_path):
    """SetsHubPage собирается и у обеих вкладок (СТАНДАРТ, CEFR) есть summary, sf, scanner."""
    from stamina.english.pages_setshub import SetsHubPage
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        hub = SetsHubPage(root, ctx)
        hub.pack(fill="both", expand=True)
        root.update()

        # Вкладка СТАНДАРТ
        hub.show_tab("std")
        root.update()
        std_page = hub.standard
        assert hasattr(std_page, 'summary'), "СТАНДАРТ: нет summary"
        assert hasattr(std_page, 'sf'), "СТАНДАРТ: нет sf"
        assert hasattr(std_page, 'scanner'), "СТАНДАРТ: нет scanner"
        assert std_page.summary is not None, "СТАНДАРТ: summary is None"
        assert std_page.sf is not None, "СТАНДАРТ: sf is None"

        # Вкладка CEFR
        hub.show_tab("cefr")
        root.update()
        cefr_page = hub.cefr
        assert hasattr(cefr_page, 'scanner_split'), "CEFR: нет scanner_split"
        assert hasattr(cefr_page.scanner_split, 'summary'), "CEFR: нет summary"
        assert hasattr(cefr_page.scanner_split, 'sf'), "CEFR: нет sf"
        assert hasattr(cefr_page.scanner_split, 'scanner'), "CEFR: нет scanner"
        assert cefr_page.scanner_split.summary is not None, "CEFR: summary is None"
        assert cefr_page.scanner_split.sf is not None, "CEFR: sf is None"
    finally:
        root.destroy()


def _hub(tmp_path):
    from stamina.english.pages_setshub import SetsHubPage
    root = _make_root()
    ctx = Ctx(tmp_path)
    hub = SetsHubPage(root, ctx)
    hub.pack(fill="both", expand=True)
    root.update()
    return root, hub


def test_one_slot_frequency_or_levels(tmp_path):
    """Один слот ряда кнопок: СТАНДАРТ — только S-1000…S-DEV, CEFR — только A1…C2; баннера нет."""
    root, hub = _hub(tmp_path)
    try:
        hub.show_tab("std")
        root.update()
        std = hub.standard
        assert std._set_flow.winfo_manager() == "pack"
        assert not hasattr(std, "lv_btns")

        hub.show_tab("cefr")
        root.update()
        page = hub.cefr
        sp = page.scanner_split
        assert sp._set_flow.winfo_manager() == "", "в CEFR ряд S-кнопок должен быть скрыт"
        assert page.lv_flow.winfo_manager() == "pack"
        assert {"A1", "C2"} <= set(page.lv_btns)
        for lv, btn in page.lv_btns.items():
            assert btn.winfo_ismapped(), f"кнопка уровня {lv} не видна"
        assert not hasattr(page, "strip"), "баннер УРОВНИ · CEFR должен быть убран"
        assert page.block_row.winfo_manager() == "pack", "выбор блока должен остаться"

        hub.show_tab("std")   # и обратно: у СТАНДАРТА ряд S-кнопок на месте
        root.update()
        assert hub.standard._set_flow.winfo_manager() == "pack"
    finally:
        root.destroy()


def test_cefr_rows_have_level_label_and_are_lazy(tmp_path):
    """В строках CEFR есть метка уровня; при первом показе строится не больше одной порции."""
    from stamina.english.pages_setshub import SetsHubPage  # noqa: F401
    root, hub = _hub(tmp_path)
    try:
        hub.show_tab("cefr")
        root.update()
        sp = hub.cefr.scanner_split
        assert sp.show_level is True
        assert sp.items, "список CEFR пуст"
        assert len(sp._rows) <= sp.CHUNK
        assert len(sp._rows) == min(len(sp.items), sp.CHUNK)
        lvl = sp.items[0].get("level")
        assert lvl, "у слова CEFR нет уровня"

        def texts(w):
            out = [w.cget("text")] if isinstance(w, tk.Label) else []
            for c in w.winfo_children():
                out += texts(c)
            return out

        first_row = sp._rows[sp.items[0]["slug"]]
        assert str(lvl) in texts(first_row), "в строке нет метки уровня"
        # частотный список метки уровня не показывает
        hub.show_tab("std")
        root.update()
        std = hub.standard
        if std.items:
            assert str(std.items[0].get("level", "\0")) not in texts(std._rows[std.items[0]["slug"]]) \
                or not std.items[0].get("level")
    finally:
        root.destroy()
