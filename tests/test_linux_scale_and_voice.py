"""Linux: отступы растут вместе со шрифтом (Xft.dpi), озвучка не уходит в PowerShell."""
import sys
import types

import pytest

from stamina import theme, tts_edge
from stamina.english import tts as etts


class FakeFont:
    ratio = 2.0

    def __init__(self, root=None, family="", size=0):
        self.size = size

    def metrics(self, _name):
        return round(-self.size * 1.37) if self.size < 0 else round(self.size * 96 / 72 * 1.37 * self.ratio)


@pytest.mark.parametrize("ratio, expected", [(1.0, 1.0), (1.5, 1.5), (2.0, 2.0), (0.78, 1.0)])
def test_spacing_follows_font_dpi(monkeypatch, ratio, expected):
    """GNOME ставит Xft.dpi 192, а экран XWayland по-прежнему отвечает «96 dpi»."""
    for name in ("S", "_root", "HUD_FAMILY", "MONO_FAMILY"):
        monkeypatch.setattr(theme, name, getattr(theme, name))
    monkeypatch.setattr(theme, "_CYR", set())
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(FakeFont, "ratio", ratio)
    monkeypatch.setattr(theme.tkfont, "Font", FakeFont)
    monkeypatch.setattr(theme.tkfont, "families", lambda r=None: ("Noto Sans",))
    calls = []
    theme.init(types.SimpleNamespace(bind=lambda *a, **k: None, winfo_fpixels=lambda _d: 96.0,
                                     tk=types.SimpleNamespace(call=lambda *a: calls.append(a))))
    assert calls[-1][:2] == ("tk", "scaling") and calls[-1][2] == pytest.approx(ratio * 96 / 72, abs=0.02)
    assert theme.S == pytest.approx(expected, abs=0.02)


@pytest.fixture
def linux(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr("shutil.which", lambda n: "/usr/bin/" + n if n == "espeak-ng" else None)


def _events(tts):
    out = []
    while not tts.events.empty():
        out.append(tts.events.get_nowait())
    return out


def test_network_voice_failure_falls_back_to_espeak(linux, monkeypatch):
    def no_net(*_a, **_k):
        raise OSError("нет сети")
    monkeypatch.setattr(tts_edge, "synth", no_net)
    said = []
    tts = etts.TTS()
    monkeypatch.setattr(tts, "_ensure", lambda: tts.linux is not None)    # conftest глушит голос
    monkeypatch.setattr(tts, "_speak_linux", lambda *a: said.append(a))
    tts._edge_worker(7, "Haus", 0, "de-*", "de")
    assert said == [(7, "Haus", 0, "de")]
    assert not [e for e in _events(tts) if e[0] == "error"]


def test_no_engine_explains_what_to_install(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr("shutil.which", lambda n: None)
    monkeypatch.setattr(tts_edge, "synth", lambda *a, **k: "x.mp3")
    tts = etts.TTS()
    tts._edge_worker(3, "word", 0, "", "en")
    kind, sid, msg = _events(tts)[-1]
    assert (kind, sid) == ("error", 3)
    assert "espeak-ng" in msg and "NoneType" not in msg


def test_espeak_speaks_the_right_language():
    cmd = etts.linux_command(["/usr/bin/espeak-ng", "-v", "en-us"], "Haus", 0, "de")
    assert cmd[cmd.index("-v") + 1] == "de" and cmd[-1] == "Haus"
    assert "en-us" in etts.linux_command(["/usr/bin/espeak-ng"], "word", 0)
    assert "de" in etts.linux_command(["/usr/bin/spd-say"], "Haus", 0, "de")


# --- установка недостающего ------------------------------------------------------------

@pytest.fixture
def installer(monkeypatch):
    """Установщик без настоящей установки: `box["ok"]` — чем она закончится."""
    import threading
    from stamina import auto_install, deps
    monkeypatch.delenv("STAR_TYPING_NO_AUTO_INSTALL", raising=False)
    box = {"ok": True, "runs": 0, "gate": threading.Event(), "missing": True}
    monkeypatch.setattr(auto_install, "_tried", set())
    monkeypatch.setattr(auto_install, "_waiting", {})
    monkeypatch.setattr(auto_install, "_running", False)
    monkeypatch.setattr(deps, "can_install", lambda key: True)
    monkeypatch.setattr(deps, "check", lambda: [
        {"key": k, "name": k, "ok": not box["missing"], "how": "sudo apt install " + k} for k in ("tts", "mpv", "vosk")])

    def install(items, log=print, system=None):
        assert [it["key"] for it in items] == ["tts", "mpv"]        # vosk без спроса не ставим
        box["runs"] += 1
        box["gate"].wait(5)
        box["missing"] = not box["ok"]
        return box["ok"]
    monkeypatch.setattr(deps, "install_all", install)
    return box


def _wait_done():
    import time
    from stamina import auto_install
    end = time.time() + 5
    while auto_install.running() and time.time() < end:
        time.sleep(0.01)
    time.sleep(0.05)


def test_install_once_and_continue_with_last_request(installer):
    from stamina import auto_install
    got = []
    assert auto_install.start("mpv", lambda ok: got.append(("first", ok)))
    assert auto_install.start("mpv", lambda ok: got.append(("second", ok)))
    installer["gate"].set()
    _wait_done()
    assert installer["runs"] == 1
    assert got == [("first", False), ("second", True)]


def test_refused_password_is_not_asked_again_by_itself(installer):
    from stamina import auto_install
    installer["ok"] = False
    installer["gate"].set()
    got = []
    assert auto_install.start("tts", got.append)
    _wait_done()
    assert got == [False]
    assert not auto_install.start("tts", got.append)          # сама больше не просит
    assert auto_install.start("tts", got.append, again=True)  # пилот нажал ещё раз
    _wait_done()


def test_phrase_is_spoken_after_install(installer, monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr("shutil.which", lambda n: None)
    tts = etts.TTS()
    monkeypatch.setattr(tts, "_ensure", lambda: tts.linux is not None)
    said = []
    monkeypatch.setattr(tts, "_speak_linux", lambda *a: said.append(a))
    first = tts.speak("one")
    second = tts.speak("two")            # второе слово во время установки не вешает программу
    assert first and second and not said
    tts.linux = ["/usr/bin/espeak-ng"]
    installer["gate"].set()
    _wait_done()
    assert said == [(second, "two", 0, "en")]
    assert ("cancel", first, "") in _events(tts)


def test_mpv_is_a_system_package_on_linux():
    from stamina import deps
    assert deps.system_command(["player"], "apt") == "sudo apt install -y mpv"
    assert next(i for i in deps.check("linux") if i["key"] == "mpv")["sys"] == ["player"]
