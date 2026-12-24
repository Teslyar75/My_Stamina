"""Аккаунт на своём сервере: адрес, вход, хранение токена, смена сервера."""
from __future__ import annotations

import json

import pytest

from stamina import agent_connect, journal, pilots
from stamina.mobile_module import account, service

URL = "https://star.example.com"


@pytest.fixture
def folder(tmp_path, monkeypatch):
    pilots.reset_root(tmp_path)
    p = pilots.create("Mate")
    pilots.activate(p["id"])
    keys: dict[str, str] = {}
    monkeypatch.setattr(agent_connect, "store_key", lambda _p, tok, ref="": keys.__setitem__(ref, tok) or ref)
    monkeypatch.setattr(agent_connect, "read_key", lambda ref: keys.get(ref, ""))
    monkeypatch.setattr(agent_connect, "delete_key", lambda ref: keys.pop(ref, None))
    account._memory.clear()
    yield pilots.pilot_dir(p["id"])
    account._memory.clear()
    pilots.reset_root()


def reply(token="tok-1", nick="mate", callsign="Mate"):
    return {"token": token, "sid": "s", "summary": {"account": {"nickname": nick}, "pilot": {"callsign": callsign}}}


@pytest.mark.parametrize(("text", "url"), [
    ("star.example.com", URL), (" https://star.example.com/bridge?x=1 ", URL), ("localhost:8000", "http://localhost:8000"),
    ("192.168.1.5:8000", "http://192.168.1.5:8000"), ("http://[::1]:8000", "http://[::1]:8000"),
])
def test_address_is_understood(text, url):
    assert account.clean_url(text) == url


@pytest.mark.parametrize(("text", "code"), [
    ("", "empty"), ("ftp://x.com", "bad"), ("https://a b.com", "bad"), ("https://me@x.com", "bad"),
    ("http://star.example.com", "http"), ("http://x.com:99999", "bad"),
])
def test_wrong_address_is_refused(text, code):
    with pytest.raises(account.AddressError, match=code):
        account.clean_url(text)


def test_token_is_kept_outside_the_pilot_folder(folder):
    assert account.link(folder, URL, reply())
    assert account.load(folder) == {"url": URL, "nick": "mate", "callsign": "Mate"}
    account._memory.clear()
    assert account.token(folder) == "tok-1"
    assert not [f for f in folder.rglob("*") if f.is_file() and b"tok-1" in f.read_bytes()]
    account.unlink(folder)
    assert account.load(folder) is None and account.token(folder) == ""


def test_without_a_password_store_the_login_lives_until_exit(folder, monkeypatch):
    def broken(*_a, **_k):
        raise OSError("no store")
    monkeypatch.setattr(agent_connect, "store_key", broken)
    assert account.link(folder, URL, reply()) is False
    assert account.token(folder) == "tok-1"


def test_another_server_starts_the_exchange_history_over(folder):
    base, state = folder / service.BASE_FILE, folder / journal.STATE
    account.link(folder, URL, reply())
    base.write_text('{"x": 1}', encoding="utf-8")
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text('{"history": true, "k": 1}', encoding="utf-8")
    account.link(folder, URL, reply("tok-2"))                # вошли заново туда же — история цела
    assert base.is_file() and account.token(folder) == "tok-2"
    account.link(folder, "https://other.example.com", reply("tok-3"))
    assert not base.is_file()
    assert json.loads(state.read_text(encoding="utf-8")) == {"k": 1}


def test_exchange_goes_to_the_account_server(folder, monkeypatch):
    seen = []

    def fake(method, path, body=None, token="", timeout=0, base=""):
        seen.append((base, path, token))
        return {}
    monkeypatch.setattr(service, "_request", fake)
    account.link(folder, URL, reply())
    account.sign_in(URL, "mate", "pw")
    account.sign_out(URL, "tok-1")
    assert seen == [(URL, "/api/v1/auth/login", ""), (URL, "/api/v1/auth/logout", "tok-1")]
