"""Права разработчика через вход в GitHub: соавтор получает, снятый — теряет, токена нет на диске."""
from __future__ import annotations

import io
import json
import urllib.error

import pytest

from stamina import github_login, pilots, roles


class Hub:
    def __init__(self):
        self.crew, self.reply, self.down = {"mate"}, {"access_token": "gho_x"}, False

    def __call__(self, req, timeout=0):
        url = req.full_url
        if self.down:
            raise urllib.error.URLError("no net")
        if "/assignees/" in url:
            ok = url.rsplit("/", 1)[1] in self.crew
            if not ok:
                raise urllib.error.HTTPError(url, 404, "", {}, io.BytesIO())
            r = io.BytesIO()
            r.status = 204
            return r
        body = ({"user_code": "ABCD-1234", "device_code": "dev", "interval": 5} if url.endswith("/device/code")
                else self.reply if url.endswith("/access_token") else {"login": "mate"})
        return io.BytesIO(json.dumps(body).encode())


@pytest.fixture
def hub(tmp_path, monkeypatch):
    h = Hub()
    monkeypatch.setattr("urllib.request.urlopen", h)
    monkeypatch.setattr(roles, "_FORCE_FILE_STORE", True)
    monkeypatch.setattr(github_login, "CLIENT_ID", "cid")
    pilots.reset_root(tmp_path)
    h.pid = pilots.create("Mate")["id"]
    yield h
    pilots.reset_root()


def dev(h) -> bool:
    return roles.is_developer(pilots.get(h.pid))


def test_code_then_rights_then_loss(hub, tmp_path):
    d = github_login.start()
    assert d["code"] == "ABCD-1234"
    hub.reply = {"error": "authorization_pending"}
    assert github_login.poll(d["secret"]) == ("", 5)
    hub.reply = {"access_token": "gho_x"}
    login, _ = github_login.poll(d["secret"])
    assert not dev(hub)
    assert roles.prove(hub.pid, login) and dev(hub)
    assert not [f for f in tmp_path.rglob("*") if f.is_file() and b"gho_x" in f.read_bytes()]
    hub.down = True
    assert roles.verify_github(pilots.get(hub.pid), force=True)      # нет связи — прежний ответ
    hub.down, hub.crew = False, set()
    assert not roles.verify_github(pilots.get(hub.pid), force=True)
    assert not dev(hub)
    hub.crew = {"mate"}
    assert roles.verify_github(pilots.get(hub.pid), force=True)      # вернули в соавторы — без нового входа
    roles.unlink_github(hub.pid)
    assert not dev(hub) and roles.github_state(hub.pid) == ("", False)


def test_errors_are_named(hub, monkeypatch):
    for reply, code in (({"error": "access_denied"}, "denied"), ({"error": "expired_token"}, "expired")):
        hub.reply = reply
        with pytest.raises(github_login.GithubError, match=code):
            github_login.poll("dev")
    hub.down = True
    with pytest.raises(github_login.GithubError, match="down"):
        github_login.start()
    monkeypatch.setattr(github_login, "CLIENT_ID", "")
    with pytest.raises(github_login.GithubError, match="off"):
        github_login.start()
