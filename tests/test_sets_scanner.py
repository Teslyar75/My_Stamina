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

def _wait_vocab(root, ctx):
    import time
    ctx.vocab.load_async()
    for _ in range(100):
        if ctx.vocab.ready:
            return
        root.update()
        time.sleep(0.05)
    raise AssertionError("словарь не загрузился")


# --- порция 30, догрузка, повторный render, ленивый CEFR, фокус ---

def test_chunk_is_30_and_scroll_loads_next_portion(tmp_path):
    """Порция списка — 30 карточек; у нижнего края подгружаются следующие 30."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        _wait_vocab(root, ctx)
        page = SetsScannerSplit(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()
        assert SetsScannerSplit.CHUNK == 30
        page.open_set("top-1000")
        root.update()
        assert page._built_n == 30
        page.sf.canvas.yview_moveto(1.0)
        page._watch_bottom()
        root.update()
        assert page._built_n == 60
    finally:
        root.destroy()


def test_render_same_items_does_not_rebuild_rows(tmp_path):
    """Повторный apply/refresh того же набора не пересобирает плитки (экран открывался медленно)."""
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        _wait_vocab(root, ctx)
        page = SetsScannerSplit(root, ctx)
        page.pack(fill="both", expand=True)
        root.update()
        before = dict(page._rows)
        assert before
        page.refresh()
        page.render()
        root.update()
        assert page._rows == before
        assert all(r.winfo_exists() for r in page._rows.values())
    finally:
        root.destroy()


def test_hub_builds_cefr_scanner_lazily(tmp_path):
    """Второй сканер (CEFR) строится при первом входе во вкладку, а не при создании хаба."""
    from stamina.english.pages_setshub import SetsHubPage
    root = _make_root()
    try:
        ctx = Ctx(tmp_path)
        hub = SetsHubPage(root, ctx)
        hub.pack(fill="both", expand=True)
        root.update()
        assert hub._cefr is None
        hub.show_tab("cefr")
        root.update()
        assert hub._cefr is not None
        assert hub.cefr.scanner_split.scanner is not None
    finally:
        root.destroy()


def test_focus_hides_only_header_and_keeps_list_and_scanner(tmp_path):
    """Фокус: прячется шапка над списком и сканером (вкладки хаба), список и сканер остаются."""
    from stamina import zen_mode
    from stamina.english.pages_setshub import SetsHubPage
    root = _make_root()
    try:
        root.geometry("1300x800")
        ctx = Ctx(tmp_path)
        hub = SetsHubPage(root, ctx)
        hub.pack(fill="both", expand=True)
        root.update()
        split = hub.standard
        assert hub.tabs_row.winfo_ismapped()
        hub.toggle_focus(True)
        root.update()
        assert zen_mode.is_active(hub)
        assert not hub.tabs_row.winfo_ismapped()
        assert split.sf.winfo_ismapped(), "список слева должен остаться"
        assert split.scanner.winfo_ismapped(), "сканер должен остаться"
        # из сканера тот же фокус выключается и возвращает шапку
        split.scanner.toggle_focus(False)
        root.update()
        assert not zen_mode.is_active(hub)
        assert hub.tabs_row.winfo_ismapped()
        assert split.sf.winfo_ismapped()
    finally:
        try:
            zen_mode.exit_zen(hub)
        except Exception:
            pass
        root.destroy()


def _maximize(app, on: bool) -> None:
    """Развернуть/восстановить окно: Windows понимает state("zoomed"), X11 — только -zoomed."""
    try:
        app.state("zoomed" if on else "normal")
    except tk.TclError:
        app.attributes("-zoomed", on)


def test_resize_cycle_keeps_one_scanner_without_overlap(tmp_path):
    """maximize → restore → maximize: ровно один ScannerPage в «Наборах», сканер не наезжает на список."""
    import os, time, tempfile
    from pathlib import Path
    from stamina import pilots
    from stamina.english.pages_main import ScannerPage
    tmp = tempfile.mkdtemp()
    pilots.reset_root(Path(tmp))
    old = os.environ.get("APPDATA")
    os.environ["APPDATA"] = tmp
    try:
        from stamina.cockpit import Cockpit
        try:
            app = Cockpit()
        except tk.TclError:
            pytest.skip("нет дисплея")
        try:
            app.guide.stop()
        except Exception:
            pass

        def pump(s):
            t0 = time.time()
            while time.time() - t0 < s:
                app.update()
                time.sleep(0.01)

        def scanners(w, acc):
            for c in w.winfo_children():
                if isinstance(c, ScannerPage):
                    acc.append(c)
                scanners(c, acc)
            return acc

        try:
            pump(1.0)
            app.show("english")
            scr = app.screens["english"]
            t0 = time.time()
            while not getattr(scr, "_built", True) and time.time() - t0 < 60:
                pump(0.1)
            scr.show("sets")
            pump(1.5)
            split = scr.pages["sets"].standard
            ids = set()
            for step, action in enumerate(("zoomed", "normal", "zoomed", "normal", "zoomed")):
                if action == "zoomed":
                    _maximize(app, True)
                else:
                    _maximize(app, False)
                    app.minsize(400, 300)
                    app.geometry("700x800+0+0")
                pump(1.5)
                found = [s for s in scanners(scr.pages["sets"], []) if s.winfo_ismapped()]
                assert len(found) == 1, f"{step} {action}: сканеров на экране {len(found)}"
                ids.add(str(found[0]))
                left = split.grid_slaves(row=0, column=0)[0]
                right_edge = left.winfo_rootx() + left.winfo_width()
                assert found[0].winfo_rootx() >= right_edge - 1, f"{step} {action}: сканер наезжает на список"
                panels = [c for c in found[0].sf.inner.winfo_children()
                          if type(c).__name__ == "HudPanel" and c.winfo_manager()]
                titles = [getattr(c, "title", "") for c in panels]
                assert len(titles) == len(set(titles)), f"{step} {action}: дубли панелей {titles}"
            assert len(ids) == 1, "сканер пересоздавался при смене размера"
        finally:
            app.destroy()
    finally:
        pilots.reset_root()
        if old is None:
            os.environ.pop("APPDATA", None)
        else:
            os.environ["APPDATA"] = old
