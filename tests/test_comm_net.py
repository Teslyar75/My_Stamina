"""«Эфир» на сервере: лента, перевод, очередь без связи и то, что личное не попадает на диск."""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pytest

from stamina import comm_net, pilots
from stamina.comm_net import Chat, SyncError, error_text, merge, wants_translation


def msg(mid, **more):
    return {"id": mid, "room": 1, "author": 2, "callsign": "Вега", "accent": "amber", "mine": False, "ts": float(mid),
            "text": f"m{mid}", "files": [], "images": [], "edited": False, "deleted": False, "hidden": False, "reply": None,
            "reactions": [], "lang": "", "tr": None, "client_id": "", **more}


def dm(**more):
    return {"id": 3, "pilot": {"id": 2, "callsign": "Вега", "accent": "cyan"}, "status": "ok", "unread": 1, "last": "секрет",
            "last_ts": 1.0, "blocked": False, "tr_mine": False, "tr_other": False, **more}


class Server:
    """Сервер в памяти: отвечает на то, о чём просит экран, и помнит запросы."""

    def __init__(self, app=None) -> None:
        self.feeds = {1: [msg(5, text="Hallo")], 2: [msg(7, room=2, text="Guten Tag")], 3: [msg(8, room=3, text="секрет")]}
        self.dms = [dm()]
        self.news: dict = {}
        self.fail: SyncError | None = None
        self.calls: list = []
        self.next = 100
        self.moderator = False

    @staticmethod
    def pilot():
        p = pilots.active()
        return (p, Path(pilots.active_dir())) if p else None

    @staticmethod
    def server():
        return "http://127.0.0.1:1"

    def lists(self):
        return {"rooms": [{"id": 1, "slug": "general", "unread": 1}, {"id": 2, "slug": "de", "unread": 0}],
                "dms": [dict(d) for d in self.dms], "unread": 2}

    def ask(self, method, path, body=None, raw=False):
        self.calls.append((method, path.split("?")[0], body))
        if self.fail:
            raise self.fail
        path = path.split("?")[0]
        room = int(m[1]) if (m := re.match(r"/rooms/(\d+)/", path)) else 0
        if path == "/state":
            return {**self.lists(), "cursor": 10, "blocked": [], "limits": {"reactions": ["👍"], "images": True},
                    "me": {"id": 1, "callsign": "Комета", "moderator": self.moderator, "admin": False, "dm": True, "muted_until": 0}}
        if path == "/updates":
            return {"cursor": 11, **self.news}
        if path == "/unread":
            return {"unread": 4, "dm": 1}
        if path.endswith("/messages") and method == "POST":
            self.next += 1
            m = msg(self.next, room=room, mine=True, callsign="Комета", text=body["text"], client_id=body["client_id"])
            self.feeds[room].append(m)
            return m
        if path.endswith("/messages"):
            return {"items": [dict(m) for m in self.feeds[room]], "older": False, "newer": False}
        if path.endswith("/files"):
            return {"id": 77, "w": 1, "h": 1}
        if path.endswith("/read"):
            return {"unread": 0}
        if path.endswith("/translate"):
            return {"tr": {}, "wait": body["ids"]}
        if path.endswith("/answer"):
            self.dms[0]["status"] = "ok"
            return self.lists()
        if path.startswith("/moderation"):
            return {"reports": [{"id": 5, "room": "general", "author": 2, "callsign": "Вега", "text": "грубость", "files": [],
                                 "ts": 1.0, "hidden": True, "deleted": False, "count": 3, "reasons": ["грубо"]}]
                    if path == "/moderation" else [], "mutes": [{"id": 2, "callsign": "Вега", "until": 1798000000.0}],
                    "moderators": [], "admin": True}
        if path.startswith("/files/"):
            from PIL import Image
            out = io.BytesIO()
            Image.new("RGB", (40, 30), "red").save(out, "WEBP")
            return out.getvalue()
        return self.lists()

    def sent(self, end):
        return [c for c in self.calls if c[0] == "POST" and c[1].endswith(end)]


OFF = SyncError(0, "нет сети")


@pytest.fixture
def pilot(tmp_path):
    pilots.reset_root(tmp_path)
    p = pilots.create("Комета")
    pilots.activate(p["id"])
    yield p, Path(pilots.active_dir())
    pilots.reset_root()


@pytest.fixture
def chat(pilot):
    c = Chat(Server(), pilot[1], "ru")
    c.enter({"id": 1, "slug": "general"})
    return c


def on_disk(folder: Path) -> str:
    return "".join(f.read_text(encoding="utf-8") for f in folder.glob("comm_*.json"))


def test_merge_keeps_order_and_does_not_jump():
    page = [msg(10), msg(11)]
    assert [m["id"] for m in merge(page, [msg(12), msg(10, text="new")], [11])] == [10, 12]
    assert merge(page, [msg(99), msg(3)], at_end=False) == page
    assert merge(page, [msg(3)]) == page


def test_what_is_worth_translating():
    assert wants_translation(msg(1, text="Hallo"), "ru")
    for more in ({"mine": True}, {"text": "👍 12"}, {"lang": "ru"}, {"deleted": True}, {"tr": {"state": "same", "text": ""}}):
        assert not wants_translation(msg(1, **more), "ru")


def test_new_messages_come_and_general_chat_is_translated(chat):
    assert chat.poll() and [m["id"] for m in chat.items] == [5]
    assert chat.client.sent("/translate")[0][2] == {"ids": [5], "lang": "ru"}
    chat.client.news = {"messages": [msg(5, text="Hallo", tr={"state": "ok", "text": "Привет"}), msg(6)], "gone": []}
    assert chat.poll() and [m["id"] for m in chat.items] == [5, 6] and chat.cursor == 11
    assert chat.items[0]["tr"]["text"] == "Привет"


def test_language_rooms_and_dialogs_are_not_translated_by_themselves(chat):
    chat.poll()
    for room in ({"id": 2, "slug": "de"}, {"id": 3, "dm": True}):
        chat.enter(room)
        chat.client.calls.clear()
        chat.load()
        assert chat.items and not chat.client.sent("/translate")
    assert not chat.can_translate()                       # личное — только с согласия обоих
    chat.state["dms"][0].update(tr_mine=True, tr_other=True)
    assert chat.can_translate()


def test_without_network_words_wait_and_go_once(chat, pilot):
    chat.poll()
    chat.client.fail = OFF
    assert chat.send("в очередь", client_id="k1") == "queued" and chat.online is False
    again = Chat(chat.client, pilot[1], "ru")             # программу перезапустили без сети
    again.enter({"id": 1, "slug": "general"})
    assert [m["text"] for m in again.items] == ["Hallo"] and again.queued_here()[0]["text"] == "в очередь"
    with pytest.raises(SyncError):
        again.poll()
    again.client.fail = None
    again.poll()
    assert [c[2]["client_id"] for c in again.client.sent("/1/messages")] == ["k1", "k1"]
    assert again.queued_here() == [] and again.items[-1]["text"] == "в очередь"


def test_refused_words_stay_with_the_reason(chat, monkeypatch):
    chat.poll()
    chat.client.fail = OFF
    chat.send("нельзя")
    chat.client.fail = SyncError(403, code="muted", info={"until": 1798000000})
    assert chat.flush()
    assert "запрещено" in chat.queued_here()[0]["error"]
    n = len(chat.client.calls)
    chat.flush()
    assert len(chat.client.calls) == n                    # второй раз не стучимся
    chat.drop_queued(chat.queued_here()[0]["client_id"])
    assert chat.queued_here() == []


def test_private_words_never_reach_the_disk(chat, pilot):
    chat.poll()
    chat.enter({"id": 3, "dm": True})
    chat.load()
    chat.send("моя тайна")
    chat.client.fail = OFF
    with pytest.raises(SyncError):
        chat.send("ещё тайна")
    chat.close()
    text = on_disk(pilot[1])
    assert "general" in text and "секрет" not in text and "тайна" not in text and "Вега" in text


def test_other_server_does_not_get_foreign_queue(chat, pilot):
    chat.poll()
    chat.client.fail = OFF
    chat.send("для первого сервера")
    other = Server()
    other.server = lambda: "https://star.example.com"
    c = Chat(other, pilot[1], "ru")
    assert c.outbox == [] and c.rooms == []


def test_answer_for_a_closed_room_does_not_leak_into_the_open_one(chat):
    chat.poll()
    chat.enter({"id": 2, "slug": "de"})
    chat.load()
    chat._put(msg(500, room=1))
    assert [m["id"] for m in chat.items] == [7]


def test_errors_are_words():
    assert "2000" in error_text(SyncError(413, code="text_long", info={"limit": 2000}))
    assert "Нет связи" in error_text(OFF)
    assert "{" not in error_text(SyncError(500))


def test_pictures_are_prepared(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    Image.new("RGB", (30, 20), "blue").save(tmp_path / "a.png")
    Image.new("RGB", (30, 20), "blue").save(tmp_path / "a.bmp")
    assert comm_net.picture_bytes(tmp_path / "a.png") == (tmp_path / "a.png").read_bytes()
    assert comm_net.picture_bytes(tmp_path / "a.bmp")[:3] == b"\xff\xd8\xff"
    assert comm_net.picture_bytes(Image.new("RGBA", (5, 5)))[:4] == b"\x89PNG"
    (tmp_path / "b.png").write_text("не картинка", encoding="utf-8")
    with pytest.raises(Exception):
        comm_net.picture_bytes(tmp_path / "b.png")


def test_all_languages_have_the_words():
    root = Path(comm_net.__file__).parent
    code = "".join((root / f).read_text(encoding="utf-8") for f in ("comm_net.py", "comm_online.py", "comm_screen.py", "comm_local.py"))
    keys = {json.loads(f'"{k}"') for k in re.findall(r'\b_?t\("((?:[^"\\]|\\.)*)"\)', code)}
    assert len(keys) > 70
    for lang in ("ru", "uk", "en", "de", "es", "fr", "it"):
        d = json.loads((root / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        assert [k for k in keys if not d.get(k)] == [], lang


# ------------------------------------------------------------------------------ экран
@pytest.fixture
def screen(pilot, monkeypatch):
    tk = pytest.importorskip("tkinter")
    from stamina import comm_online, i18n, theme
    i18n.set_language("ru")
    monkeypatch.setattr(comm_net, "Client", Server)
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    root.geometry("1000x620+0+0")
    theme.init(root)

    class App:
        store = None
        after = staticmethod(root.after)
        badges = 0
        counts = None

        def comm_counts(self, unread, dm):
            self.counts = (unread, dm)

        def open_help(self): ...

        def update_comm_badge(self):
            self.badges += 1

    App.pilot = pilot[0]
    monkeypatch.setattr(comm_online, "POLL", 0.05)
    from stamina.comm_screen import CommScreen
    scr = CommScreen(root, App())
    scr.pack(fill="both", expand=True)
    scr.wait = lambda ok, n=80: next((True for _ in range(n) if (root.update(), root.after(25), ok())[2]), False)
    scr.feed = lambda: scr.online.text.get("1.0", "end")
    yield scr
    root.destroy()


def test_screen_shows_general_chat_and_sends(screen):
    screen.refresh()
    assert screen.current_tab == "general" and screen.tab_keys() == ["general", "rooms", "dm", "local"]
    assert screen.wait(lambda: "Hallo" in screen.feed())
    assert screen.online.entry.winfo_ismapped() and screen.online.send_btn.winfo_ismapped()
    screen.online.entry.insert_text("Привет всем")
    screen.online._send()
    assert screen.wait(lambda: "Привет всем" in screen.feed()) and screen.online.entry.get() == ""
    assert screen.online.client.sent("/1/messages")[0][2]["client_id"]
    assert screen.wait(lambda: screen.online.client.sent("/1/read"))


def test_screen_switches_between_translation_and_original(screen):
    screen.refresh()
    screen.wait(lambda: "Hallo" in screen.feed())
    screen.online.client.news = {"messages": [msg(5, text="Hallo", tr={"state": "ok", "text": "Привет"})], "gone": []}
    assert screen.wait(lambda: "Привет" in screen.feed()) and "Оригинал" in screen.feed()
    screen.online._flip(screen.online.chat.items[0], False)
    assert "Hallo" in screen.feed() and "Перевести" in screen.feed()


def test_request_must_be_accepted_before_writing(screen):
    screen.online.client.dms = [dm(status="request")]
    screen.refresh()
    screen.wait(lambda: "Hallo" in screen.feed())
    screen.show_tab("dm")
    screen.online.list.selection_set(0)
    screen.online._pick()
    assert screen.wait(lambda: "секрет" in screen.feed())
    assert not screen.online.input_row.winfo_manager() and screen.online.bar.winfo_manager()
    screen.online._run(lambda: screen.online.chat.answer(True))
    assert screen.wait(lambda: screen.online.input_row.winfo_manager())


def test_picture_goes_with_the_message(screen):
    Image = pytest.importorskip("PIL.Image")
    screen.refresh()
    screen.wait(lambda: "Hallo" in screen.feed())
    assert screen.online.attach(Image.new("RGB", (20, 10), "red"))
    assert screen.online.tray.winfo_manager()
    screen.online._send()
    assert screen.wait(lambda: screen.online.client.sent("/1/messages"))
    assert screen.online.client.sent("/1/messages")[0][2]["files"] == [77]
    assert screen.wait(lambda: not screen.online.files)


def test_no_server_says_what_to_do_and_local_feed_works(screen):
    from stamina import comm
    screen.online.client.fail = OFF
    screen.refresh()
    assert screen.wait(lambda: "запустите сайт" in screen.feed())
    screen.show_tab("local")
    screen.local.entry.insert_text("рядом")
    screen.local._send()
    assert comm.messages()[-1]["text"] == "рядом" and "рядом" in screen.local.text.get("1.0", "end")


def test_neighbour_wrote_and_network_was_never_used(screen):
    from stamina import comm
    comm.send("other", "Вега", "Есть связь?")
    screen.refresh()
    assert screen.current_tab == "local"


def test_moderator_decides_on_reports(screen):
    screen.online.client.moderator = True
    screen.refresh()
    assert screen.wait(lambda: "moderation" in screen.tab_keys())
    screen.show_tab("moderation")
    assert screen.wait(lambda: "грубость" in screen.feed())
    assert "Жалоб: 3" in screen.feed() and "Назначить модератором" in screen.feed() and not screen.online.input_row.winfo_manager()
    screen.online._moderate(lambda: screen.online.chat.decide(5, "delete"))
    assert screen.wait(lambda: "Жалоб нет" in screen.feed())
    assert screen.online.client.sent("/moderation/messages/5")[0][2] == {"action": "delete"}


def test_low_window_keeps_the_input(screen):
    top = screen.winfo_toplevel()
    top.geometry("900x420")
    screen.refresh()
    assert screen.wait(lambda: "Hallo" in screen.feed())
    entry, send = screen.online.entry, screen.online.send_btn
    screen.wait(lambda: False, 5)
    assert entry.winfo_ismapped() and entry.winfo_height() > 10 and send.winfo_width() > 40
    assert entry.winfo_rooty() + entry.winfo_height() <= top.winfo_rooty() + top.winfo_height()
    top.geometry("700x330")
    screen.show_tab("dm")
    screen.wait(lambda: False, 5)
    assert screen.online.dm_name.winfo_height() > 10       # новый диалог можно начать и здесь


def test_reader_stays_in_place_when_news_come(screen):
    screen.online.client.feeds[1] = [msg(i, text=f"строка {i}") for i in range(1, 60)]
    screen.refresh()
    assert screen.wait(lambda: "строка 59" in screen.feed())
    text = screen.online.text
    assert text.yview()[1] > 0.99                          # открыли — видно последнее
    text.yview("m20.first")
    screen.online.client.news = {"messages": [msg(60, text="новое")], "gone": []}
    assert screen.wait(lambda: "новое" in screen.feed())
    assert "m20" in text.tag_names("@0,0")


def test_markup_is_shown_like_in_the_web(screen):
    screen.online.client.feeds[1] = [msg(5, text="**важно** и <b>нет</b> https://example.com/a.")]
    screen.refresh()
    assert screen.wait(lambda: "важно" in screen.feed())
    assert "**" not in screen.feed() and "<b>нет</b>" in screen.feed()
    assert screen.online.text.get("bold.first", "bold.last") == "важно"


# ------------------------------------------------------------- окно поверх отсеков
@pytest.fixture
def ship(tmp_path, monkeypatch):
    """Настоящий пульт с сервером в памяти."""
    tk = pytest.importorskip("tkinter")
    from stamina import comm_online, i18n
    i18n.set_language("ru")
    pilots.reset_root(tmp_path)
    pilots.activate(pilots.create("Комета")["id"])
    monkeypatch.setattr(comm_net, "Client", Server)
    monkeypatch.setattr(comm_online, "POLL", 0.05)
    from stamina.cockpit import Cockpit
    try:
        app = Cockpit()
    except tk.TclError:
        pilots.reset_root()
        pytest.skip("нет дисплея")
    app.wait = lambda ok, n=80: next((True for _ in range(n) if (app.update(), app.after(25), ok())[2]), False)
    yield app
    app.destroy()
    pilots.reset_root()


def test_window_stays_while_the_pilot_walks_the_ship(ship):
    ship.wait(lambda: False, 5)
    ship.toggle_mini_chat()
    mini = ship.mini_chat
    assert ship.wait(lambda: mini.chat.list.size() == 1)                  # сначала список диалогов
    mini.chat.list.selection_set(0)
    mini.chat._pick()
    feed = lambda: mini.chat.text.get("1.0", "end")                       # noqa: E731
    assert ship.wait(lambda: "секрет" in feed() and mini.chat.entry.winfo_ismapped())
    for zone in ("missions", "log", "bridge", "settings"):
        ship.show(zone)
        ship.update()
        assert mini.winfo_exists() and "секрет" in feed()
    typed = []
    ship._on_key = lambda e: typed.append(e.keysym)
    mini.chat.entry.insert_text("ответ из окна")
    mini.chat._send()
    assert ship.wait(lambda: "ответ из окна" in feed()) and typed == []
    assert ship.mini_chat.name.cget("text") == "Вега"


def test_window_remembers_place_and_dialog(ship):
    ship.wait(lambda: False, 5)
    ship.open_mini_chat(3)
    first = ship.mini_chat
    assert ship.wait(lambda: "секрет" in first.chat.text.get("1.0", "end"))
    first.geometry("700x620+60+70")
    ship.update()
    ship._save_all()                                                       # закрыли корабль с открытым окном
    saved = ship.store.settings["comm_mini"]
    assert saved["open"] and saved["room"] == 3 and saved["w"] == 700
    assert "секрет" not in json.dumps(ship.store.settings, ensure_ascii=False)
    first.destroy()
    ship.mini_chat = None
    ship._restore_mini_chat()
    again = ship.mini_chat
    assert ship.wait(lambda: "секрет" in again.chat.text.get("1.0", "end"))
    again.close()
    assert ship.store.settings["comm_mini"]["open"] is False
    ship._restore_mini_chat()
    assert ship.mini_chat is None


def test_letter_button_glows_for_private_words(ship):
    from stamina import theme
    ship.comm_counts(5, 0)
    assert ship.btn_chat.color.upper() == theme.CYAN.upper()
    ship.comm_counts(5, 2)
    assert ship.btn_chat.color.upper() == theme.AMBER.upper()
