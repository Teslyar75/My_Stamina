"""Мастер «Заселить ИИ-агента»: программы сервисов, вход OpenRouter, шаги окна."""
import json
import os
import sys
import threading
import time
import tkinter as tk
import urllib.request
from urllib.parse import parse_qs, urlparse

import pytest

from stamina import agent_cli as cli
from stamina import agent_connect as ac
from stamina import openrouter_login as orl
from stamina import orion


@pytest.fixture
def store(monkeypatch):
    keys = {}

    class Fake:
        def set_password(self, svc, user, pw):
            keys[svc] = pw

        def get_password(self, svc, user):
            return keys.get(svc)

        def delete_password(self, svc, user):
            keys.pop(svc, None)
    monkeypatch.setattr(ac, "_backend", lambda: ("keyring", Fake()))
    return keys


# ------------------------------------------------------------ права
def test_access_never_exceeds_granted():
    assert cli.level_for({"access": "observer"}, "orion-commander") == "observer"
    assert cli.level_for({"access": "commander"}, "orion-chat") == "crew"
    assert cli.level_for({"access": "commander"}, "orion-commander") == "commander"
    assert cli.level_for({}, "orion-commander") == "crew"


def test_commands_match_rights():
    codex = cli.build_command("codex", "codex", "observer")
    assert codex[codex.index("--sandbox") + 1] == "read-only" and codex[-1] == "-"
    codex = cli.build_command("codex", "codex", "commander", session="abc", cwd="X")
    assert codex[codex.index("--sandbox") + 1] == "workspace-write" and codex[-3:] == ["resume", "abc", "-"]
    assert "danger-full-access" not in codex
    talk = cli.build_command("claude", "claude", "crew")
    assert talk[talk.index("--tools") + 1] == "" and "acceptEdits" not in talk
    read = " ".join(cli.build_command("claude", "claude", "observer"))
    assert "Edit" not in read and "Bash" not in read
    assert "acceptEdits" in cli.build_command("claude", "claude", "commander")


# ------------------------------------------------------------ разбор ответа
def test_parse_events_and_errors():
    assert cli.parse_event("codex", {"type": "item.completed", "item": {
        "type": "agent_message", "text": "OK"}})["final"] == "OK"
    raw = json.dumps({"error": {"message": "The 'x' model is not supported"}})
    err = cli.parse_event("codex", {"type": "turn.failed", "error": {"message": raw}})["error"]
    assert err == "The 'x' model is not supported" and cli.error_code(err) == "cli_model"
    done = cli.parse_event("claude", {"type": "result", "result": "Привет", "session_id": "s"})
    assert done["final"] == "Привет" and done["session"] == "s"
    # Claude Code при сбое пишет subtype success — верим только is_error
    bad = cli.parse_event("claude", {"type": "result", "subtype": "success", "is_error": True,
                                     "result": "Not logged in · Please run /login"})
    assert "final" not in bad and cli.error_code(bad["error"]) == "cli_login"
    assert cli.error_code("requires a newer version of Codex") == "cli_old"
    assert cli.error_code("Usage limit reached") == "rate"


FAKE = r'''
import json, sys
text = sys.stdin.buffer.read().decode("utf-8")
print(json.dumps({"type": "thread.started", "thread_id": "t1"}))
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message",
      "text": text.splitlines()[-1] + "|" + str(text.count("\n") > 0)}}))
'''


def test_run_sends_multiline_prompt_through_stdin(tmp_path, monkeypatch):
    script = tmp_path / "fake.py"
    script.write_text(FAKE, "utf-8")
    monkeypatch.setattr(cli, "find", lambda tool: "codex")
    monkeypatch.setattr(cli, "build_command", lambda *a, **k: [sys.executable, str(script)])
    seen = []
    res = orion.run_profile({"id": "x", "kind": "cli", "cli": "codex", "access": "observer"},
                            "первая\nвторая", profile="orion-recon", auto=False, character="",
                            on_event=lambda k, v: seen.append(k))
    assert (res.reply, res.session, res.error) == ("вторая|True", "t1", "")
    assert "text" in seen and not orion.running("x")


def test_missing_program_is_named(monkeypatch):
    monkeypatch.setattr(cli, "find", lambda tool: "")
    res = cli.run({"cli": "claude"}, "привет")
    assert res.error == "cli_missing" and not orion.can_answer({"kind": "cli", "cli": "claude"})


def test_opencode_limit_is_reported_at_once(tmp_path, monkeypatch):
    """OpenCode при лимите молча повторяет запрос — корабль не ждёт 15 минут."""
    script = tmp_path / "oc.py"
    script.write_text('import sys, time\n'
                      'sys.stderr.write(\'timestamp=1 level=ERROR error.error="AI_APICallError: '
                      'Free usage limit reached. More"\\n\')\nsys.stderr.flush()\ntime.sleep(60)\n', "utf-8")
    monkeypatch.setattr(orion, "find_cli", lambda: sys.executable)
    monkeypatch.setattr(orion, "build_command", lambda *a, **k: [sys.executable, str(script)])
    started = time.time()
    res = orion._run_opencode({"id": "oc"}, "привет", profile="orion-chat", timeout=40, character="")
    assert res.error == "rate" and time.time() - started < 20


def test_spare_uses_its_own_rights():
    assert orion.profile_for({"kind": "cli", "access": "crew"}, "orion-commander") == "orion-chat"


def test_cli_field_is_saved():
    rec = orion.upsert({"name": "ChatGPT", "kind": "cli", "cli": "codex", "access": "observer"})
    assert orion.get(rec["id"])["cli"] == "codex" and rec["kind"] == "cli"


# ------------------------------------------------------------ OpenRouter
def browser(answer):
    """Подменный браузер: открывает адрес возврата с тем, что вернул answer(state)."""
    def open_url(url):
        q = parse_qs(urlparse(url).query)
        assert q["code_challenge_method"] == ["S256"] and "code_verifier" not in q

        def visit():
            for tail in answer(q["state"][0]):
                try:
                    urllib.request.urlopen(q["callback_url"][0] + "?" + tail, timeout=5).read()
                except OSError:
                    pass
        threading.Thread(target=visit, daemon=True).start()
    return open_url


def test_openrouter_login_returns_key_and_ignores_strangers():
    got = []
    key = orl.login("ok", wait=20, open_url=browser(lambda s: ["code=evil&state=no", f"code=good&state={s}"]),
                    trade=lambda code, ver: got.append(code) or "sk-or-1")
    assert key == "sk-or-1" and got == ["good"]


def test_openrouter_cancel_and_denied():
    stop = threading.Event()
    stop.set()
    with pytest.raises(ValueError, match="cancelled"):
        orl.login("ok", cancel=stop, open_url=lambda u: None)
    with pytest.raises(ValueError, match="denied"):
        orl.login("ok", wait=20, open_url=browser(lambda s: [f"error=x&state={s}"]))


# ------------------------------------------------------------ окно
@pytest.fixture
def wizard(monkeypatch, store):
    from stamina import agent_wizard as aw
    root = tk.Tk()
    root.withdraw()
    monkeypatch.setattr(aw, "WATCH_SEC", 0.05)
    win = aw.AgentWizard(root, pilot="p1")
    yield win
    root.destroy()


def wait(win, ready, sec=10):
    end = time.time() + sec
    while time.time() < end:
        win.update()
        if ready():
            return
        time.sleep(0.02)
    raise AssertionError(win.msg.cget("text") if win.msg else "timeout")


def test_steps_follow_the_pilot(wizard, monkeypatch):
    """Установка → вход → проверка: шаг меняется сам, как только он сделан в чужом окне."""
    state = {"found": "", "in": False}
    opened = []
    monkeypatch.setattr(cli, "find", lambda tool: state["found"])
    monkeypatch.setattr(cli, "logged_in", lambda tool: state["in"])
    monkeypatch.setattr(cli, "install_command", lambda tool: "install")
    monkeypatch.setattr(cli, "open_console", lambda cmd: opened.append(cmd) or True)
    monkeypatch.setattr(cli, "check", lambda rec: orion.Result(reply="OK"))
    wizard.setup("codex")
    wait(wizard, lambda: wizard.main.command == wizard._install)
    wizard.main.command()
    state["found"] = "codex"
    wait(wizard, lambda: wizard.main.command == wizard._login)
    wizard.main.command()
    state["in"] = True
    wait(wizard, lambda: wizard.main.command == wizard._check_tool)
    assert opened == ["install", '"codex" login']
    wizard.main.command()
    wait(wizard, lambda: wizard.saved is not None)
    # своя копия на своём компьютере — менять её можно сразу; запретить — одна кнопка
    assert wizard.saved["access"] == "commander" and wizard.saved["pilot"] == "p1"
    wizard._forbid()
    assert orion.get(wizard.saved["id"])["access"] == "observer"
    assert orion.active()["id"] == wizard.saved["id"]


def test_failed_check_does_not_board(wizard, monkeypatch):
    monkeypatch.setattr(cli, "find", lambda tool: "x")
    monkeypatch.setattr(cli, "logged_in", lambda tool: True)
    monkeypatch.setattr(cli, "opencode_models", lambda: ["opencode/a-free"])
    monkeypatch.setattr(cli, "check", lambda rec: orion.Result(error="rate"))
    before = [a["id"] for a in orion.agents()]
    wizard.setup("opencode")
    wait(wizard, lambda: wizard.main.command == wizard._check_tool)
    wizard.main.command()
    wait(wizard, lambda: "лимит" in wizard.msg.cget("text"))
    assert wizard.saved is None and [a["id"] for a in orion.agents()] == before


def test_openrouter_boards_with_key_in_store(wizard, monkeypatch, store):
    monkeypatch.setattr(orl, "login", lambda page, cancel=None: "sk-or-1")
    monkeypatch.setattr(ac, "_run_with_key", lambda rec, key: orion.Result(reply="OK"))
    wizard.online()
    wizard.main.command()
    wait(wizard, lambda: wizard.saved is not None)
    rec = wizard.saved
    assert store[rec["cred_ref"]] == "sk-or-1" and rec["access"] == "crew"
    assert "sk-or-1" not in orion.agents_path().read_text("utf-8")
    # повторный вход тем же сервисом не плодит двойника
    wizard.online()
    wizard.main.command()
    wizard.saved = None
    wait(wizard, lambda: wizard.saved is not None)
    assert wizard.saved["id"] == rec["id"]


def test_later_keeps_pilot_without_agent(wizard):
    wizard.cancel()
    assert wizard.result is None


# ------------------------------------------------------------ язык в окне входа
def test_login_changes_language_at_once(monkeypatch, tmp_path):
    from stamina import i18n, live, pilot_screens
    monkeypatch.setattr(i18n, "_config_path", lambda: tmp_path / "ui.json")
    rebuilt = []
    root = tk.Tk()
    root.withdraw()
    try:
        login = pilot_screens.LoginScreen(root, on_enter=lambda p: None, on_exit=lambda: None,
                                          on_rebuild=rebuilt.append)
        login._pick_lang("de")
        assert i18n.language() == "de" and i18n.saved_language() == "de" and len(rebuilt) == 1
        assert i18n.t("ВЫХОД  ESC") != "ВЫХОД  ESC"
        login._pick_lang("de")          # тот же язык — ничего не пересобираем
        assert len(rebuilt) == 1
    finally:
        root.destroy()
        i18n.set_language("ru")
        live.refresh()


# ------------------------------------------------------------ характер
def test_every_kind_gets_role_and_character(monkeypatch):
    """Документ пилота и роль Ориона доходят и до онлайн-сервиса, и до программы по подписке."""
    seen = []
    monkeypatch.setattr(ac, "run_openai_compat",
                        lambda rec, prompt, **k: seen.append((rec["system"], prompt)) or orion.Result(reply="ок"))
    rec = orion.upsert({"name": "Сова", "kind": "openai_compat", "base_url": "http://localhost/v1", "model": "m"})
    orion.save_character(rec["id"], "Отвечай загадками.")
    orion.run_profile(rec, "привет", profile="orion-chat", auto=False)
    assert "бортовой разум" in seen[0][0] and "Отвечай загадками." in seen[0][1]
    monkeypatch.setattr(cli, "find", lambda tool: "codex")
    monkeypatch.setattr(cli, "_stream", lambda tool, cmd, text, *a, **k: seen.append(text) or orion.Result(reply="ок"))
    rec = orion.upsert({"name": "ChatGPT", "kind": "cli", "cli": "codex", "access": "observer"})
    orion.save_character(rec["id"], "Отвечай стихами.")
    orion.run_profile(rec, "привет", profile="orion-commander", auto=False)
    assert "бортовой разум" in seen[1] and "Отвечай стихами." in seen[1]


def test_character_dialog_saves_plain_text():
    from stamina.character_dialog import CharacterDialog
    rec = orion.upsert({"name": "Сова", "kind": "openai_compat"})
    root = tk.Tk()
    root.withdraw()
    try:
        win = CharacterDialog(root, rec["id"])
        win.fill(orion.default_character("Сова", "friend"))
        win.save()
        assert "весёлый" in orion.read_character(rec["id"]) and "Сова" in orion.read_character(rec["id"])
    finally:
        root.destroy()


def test_guide_has_all_languages():
    from stamina import i18n, orion_guide
    for lang in i18n.LANGS:
        rows = orion_guide.pages(lang)
        assert len(rows) == 5 and all(r["title"] and len(r["text"]) > 80 for r in rows), lang


def test_owner_code_still_guards_shared_computer(wizard, monkeypatch):
    """Владелец компьютера задал код — без него мастер право менять программу не даёт."""
    from stamina import owner_key
    monkeypatch.setattr(owner_key, "is_set", lambda: True)
    monkeypatch.setattr(cli, "find", lambda tool: "x")
    monkeypatch.setattr(cli, "logged_in", lambda tool: True)
    monkeypatch.setattr(cli, "check", lambda rec: orion.Result(reply="OK"))
    wizard.setup("claude")
    wait(wizard, lambda: wizard.main.command == wizard._check_tool)
    wizard.main.command()
    wait(wizard, lambda: wizard.saved is not None)
    assert wizard.saved["access"] == "observer" and wizard.result is None


def test_changed_copy_is_not_overwritten(monkeypatch, tmp_path):
    """Агент поправил программу — автообновление не пишет поверх."""
    from types import SimpleNamespace

    from stamina import own_copy, updater
    monkeypatch.setattr(updater, "fetch_latest", lambda: SimpleNamespace(is_newer=True, version="9.9.9", tag="v9.9.9"))
    staged = []
    monkeypatch.setattr(updater, "stage_release", lambda *a, **k: staged.append(1))
    monkeypatch.setattr(updater, "write_update_notice", lambda *a: None)
    monkeypatch.setattr(orion, "PROJECT_DIR", tmp_path)
    # отметка — в своей папке данных: общую видят тесты обновления
    monkeypatch.setattr(orion, "_root", lambda: tmp_path / "data")
    (tmp_path / "stamina").mkdir()
    (tmp_path / "stamina" / "a.py").write_text("old", "utf-8")
    os.utime(tmp_path / "stamina" / "a.py", (1, 1))
    edits = []

    def agent(rec, text, **k):
        for path in edits:
            path.write_text("new", "utf-8")
        return orion.Result(reply="ок", tools=["Bash"])
    monkeypatch.setattr(orion, "_call_agent", agent)
    ask = lambda: orion.run_profile({"id": "x", "kind": "cli", "cli": "claude", "access": "commander"},  # noqa: E731
                                    "сделай", profile="orion-commander", auto=False)
    ask()
    assert not own_copy.changed()           # агент только читал
    edits.append(tmp_path / "stamina" / "a.py")
    ask()
    assert own_copy.changed()
    assert updater.run_auto_update({"auto_update": True}, tmp_path).status == "skipped" and not staged
