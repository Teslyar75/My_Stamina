"""Мобильные модули «Радиорубки»: сборки, обмен «Моими волнами», название трека, окно «На телефон»."""
from __future__ import annotations

import json
import tkinter as tk
import types
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from stamina.mobile_module import media_bridge, panel, phone
from stamina.radio import icy, store

WAVE = {"uuid": "u1", "name": "Кино FM", "url": "https://a/1", "bitrate": "128"}


def _get(url: str):
    with urllib.request.urlopen(url, timeout=5) as resp:
        return resp.headers.get("Content-Type", ""), resp.read()


@pytest.mark.parametrize("name", ["radio", "player", "reader"])
def test_bundled_module_is_served_with_all_scripts(name) -> None:
    url = panel.media_url(panel.MODULES[name])
    assert url and url.endswith(f"/{name}-module/")
    base = url[: -len(f"/{name}-module/")]
    html = _get(url)[1].decode("utf-8")
    scripts = [part.split('"', 1)[0] for part in html.split('src="')[1:]]
    assert scripts and all(s.startswith(f"/{name}-module/") for s in scripts)
    for s in scripts:
        ctype, js = _get(base + s)
        assert "javascript" in ctype and len(js) > 100
    with pytest.raises(urllib.error.HTTPError):
        _get(base + f"/{name}-module/../../panel.py")


def test_title_endpoint_answers_like_the_web_server(monkeypatch) -> None:
    monkeypatch.setattr(icy, "stream_title", lambda url: "A - B" if url == "http://x/?a=1&b=2" else "")
    base = panel.media_url(panel.MODULES["radio"]).rsplit("/radio-module/", 1)[0]
    ask = base + "/api/radio/nowplaying?url="
    assert json.loads(_get(ask + "http%3A%2F%2Fx%2F%3Fa%3D1%26b%3D2")[1]) == {"title": "A - B", "ok": True}
    assert json.loads(_get(ask + "z")[1]) == {"title": None, "ok": False}


def test_stream_title_reads_metadata(monkeypatch) -> None:
    assert icy.title_of("StreamTitle='Guns N' Roses - Don't Cry';StreamUrl='';".encode()) == "Guns N' Roses - Don't Cry"
    assert icy.title_of(b"StreamTitle='Caf\xe9';") == "Café"
    assert icy.title_of(b"StreamTitle=' - ';") == ""
    meta = "StreamTitle='Кино - Звезда';".encode().ljust(48, b"\0")

    class Resp:
        headers = {"icy-metaint": "10"}
        data = b"x" * 10 + b"\0" + b"x" * 10 + bytes([3]) + meta
        def __enter__(self): return self
        def __exit__(self, *_a): return False
        def read(self, n):
            out, self.data = self.data[:min(n, 7)], self.data[min(n, 7):]
            return out

    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: Resp())
    assert icy.stream_title("http://x") == "Кино - Звезда"
    assert icy.stream_title("file:///c:/x") == ""


class Eng:
    def __init__(self):
        self.data, self.playing, self.stopped, self.subs = {"favorites": [dict(WAVE)]}, True, 0, []
    def bind_ui(self, _r): pass
    def subscribe(self, cb): self.subs.append(cb)
    def unsubscribe(self, cb): self.subs.remove(cb)
    def stop(self): self.playing, self.stopped = False, self.stopped + 1
    def _notify(self): pass


class Panel:
    def __init__(self, module):
        self.sent = []
        self.mod = panel.MODULES[module]
        self.app = types.SimpleNamespace(pilot={"callsign": "Ada"}, store=types.SimpleNamespace(settings={"skin": "zen_garden"}))
        self.browser = types.SimpleNamespace(post_json=lambda s: self.sent.append(json.loads(s)))
        self.bridge = None
    def after(self, _ms, _fn): return "job"
    def after_cancel(self, _job): pass
    def winfo_exists(self): return True


@pytest.fixture()
def pair(monkeypatch):
    eng, saved = Eng(), []
    monkeypatch.setattr(media_bridge, "get_engine", lambda: eng)
    monkeypatch.setattr(store, "save", lambda d: saved.append(json.loads(json.dumps(d))))
    out = {}
    for m in ("radio", "player", "reader"):
        p = Panel(m)
        p.bridge = media_bridge.MediaBridge(p)
        p.bridge.opened(f"http://127.0.0.1:18760/{m}-module/")
        out[m] = p
    monkeypatch.setattr(panel, "current_panel", lambda m="languages": out.get(m))
    return eng, saved, out


def say(p, kind, sender=None, **msg):
    src = f"http://127.0.0.1:18760/{p.mod.id}-module/index.html"
    p.bridge.on_message(src, json.dumps({"source": sender or f"star-{p.mod.id}-module", "v": 1, "type": kind, **msg}))


def test_module_gets_skin_callsign_and_waves(pair) -> None:
    _eng, _saved, p = pair
    assert p["radio"].sent == []
    say(p["radio"], "ready")
    ctx = p["radio"].sent[-1]
    assert (ctx["type"], ctx["skin"], ctx["callsign"]) == ("context", "zen_garden", "Ada")
    assert ctx["favs"][0]["name"] == "Кино FM" and ctx["favs"][0]["bitrate"] == 128
    n = len(p["radio"].sent)
    p["radio"].bridge.push()
    assert len(p["radio"].sent) == n, "без изменений не шлём"
    p["radio"].app.store.settings["skin"] = "steampunk"
    p["radio"].bridge.push()
    assert p["radio"].sent[-1]["skin"] == "steampunk"
    say(p["player"], "ready")
    assert "favs" not in p["player"].sent[-1]


def test_waves_from_module_are_saved_and_foreign_ones_ignored(pair) -> None:
    eng, saved, p = pair
    say(p["radio"], "ready")
    say(p["radio"], "favs", favs=[dict(WAVE, uuid="u2"), {"url": "javascript:1"}, 5])
    assert [f["uuid"] for f in saved[-1]["favorites"]] == ["u2"]
    say(p["radio"], "favs", sender="mylingo-module", favs=[])
    say(p["player"], "favs", favs=[])
    p["radio"].bridge.on_message("https://evil.example/", json.dumps({"source": "star-radio-module", "v": 1, "type": "favs", "favs": []}))
    assert [f["uuid"] for f in eng.data["favorites"]] == ["u2"]


def test_only_one_source_plays(pair) -> None:
    eng, _saved, p = pair
    say(p["radio"], "playing")
    assert eng.stopped == 1
    assert p["player"].sent[-1]["type"] == "pause" and not p["radio"].sent
    assert p["reader"].sent[-1]["type"] == "pause", "книга вслух тоже умолкает"
    eng.playing = True
    for cb in list(eng.subs):
        cb()
    assert p["radio"].sent[-1]["type"] == "pause"
    p["radio"].bridge.closed()
    assert len(eng.subs) == 2


def test_phone_dialog_shows_a_code_for_every_app() -> None:
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        d = phone.open_dialog(root, "radio")
        for key, _title in phone.TITLES:
            assert phone.open_dialog(root, key) is d
            rows = phone.qr_rows(key)
            assert len(rows) == phone.APPS[key]["size"] == len(rows[0])
            assert rows[0].startswith("1111111") and rows[-1].startswith("1111111") and rows[0].endswith("1111111")
            assert len(d.qr.find_all()) == "".join(rows).count("1")
    finally:
        root.destroy()


def test_builds_are_the_same_as_declared() -> None:
    for m in panel.MODULES.values():
        assert (Path(m.folder) / "index.html").is_file(), m.id


def test_open_modules_return_after_skin_change(monkeypatch) -> None:
    hooks, shown, alive = [], [], {}
    app = types.SimpleNamespace(on_rebuild=hooks.append, after=lambda _ms, fn: fn())

    class Win:
        def __init__(self, _app, module): alive[module] = self
        def show(self): shown.append(next(k for k, v in alive.items() if v is self))
        def winfo_exists(self): return self in alive.values()

    monkeypatch.setattr(panel, "MobileModulePanel", Win)
    monkeypatch.setattr(panel, "_panels", {})
    monkeypatch.setattr(panel, "_open", set())
    monkeypatch.setattr(panel, "_hooked", None)
    monkeypatch.setattr(panel, "_embeds", lambda: True)
    panel.open_module(app, "radio")
    panel.open_module(app)                      # окно языков, как и раньше, само не возвращается
    for _ in range(2):
        alive.clear()
        for hook in hooks:
            hook()
    assert len(hooks) == 1
    assert shown == ["radio", "languages", "radio", "radio"]


@pytest.mark.parametrize("name", ["radio", "player", "reader"])
def test_linux_opens_the_module_itself_in_a_browser(monkeypatch, name) -> None:
    """Без WebView2 открывается сборка модуля, а не адрес сервера языков; радио программы замолкает."""
    opened, stopped = [], []
    from stamina.radio import engine
    monkeypatch.setattr(engine, "get_engine", lambda: types.SimpleNamespace(playing=True, stop=lambda: stopped.append(1)))
    monkeypatch.setattr(panel, "_embeds", lambda: False)
    monkeypatch.setattr(panel, "MobileModulePanel", lambda *_a: pytest.fail("окно Windows на Linux"))
    monkeypatch.setattr(panel.webbrowser, "open", lambda url: opened.append(url) or True)
    assert panel.open_module(None, name) is None
    assert opened[0].endswith(f"/{name}-module/")
    assert b"<html" in _get(opened[0])[1]
    assert bool(stopped) == (name != "reader")


@pytest.mark.parametrize("name", ["radio", "player", "reader"])
def test_icon_font_is_not_ignored_by_git(name) -> None:
    fonts = list(panel.MODULES[name].folder.rglob("Ionicons*.ttf"))
    assert fonts
    import subprocess
    try:
        res = subprocess.run(["git", "check-ignore", "-q", str(fonts[0])], cwd=panel.HERE, capture_output=True)
    except OSError:
        pytest.skip("нет git")
    assert res.returncode != 0, "без шрифта у пользователя вместо значков пустые квадраты"
