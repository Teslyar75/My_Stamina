"""Счётчик пилотов в окне входа: спрашивает нужный сервер, молчит без связи, ничего личного не шлёт."""
import http.server
import json
import threading
import time

import pytest

from stamina import head_count, pilots
from stamina.mobile_module import service


@pytest.fixture()
def server():
    asked = []

    class H(http.server.BaseHTTPRequestHandler):
        answer = {"accounts": 1234, "online": 7}

        def do_GET(self):
            asked.append((self.path, dict(self.headers)))
            body = json.dumps(self.answer).encode()
            self.send_response(200 if self.answer else 404)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}", H, asked
    srv.shutdown()


def test_two_numbers_and_nothing_personal(server):
    url, handler, asked = server
    assert head_count.fetch(url) == (1234, 7)
    path, headers = asked[0]
    assert path == "/api/v1/accounts/count" and "Authorization" not in headers and "Cookie" not in headers
    handler.answer = {}                                  # старый сервер: такого адреса нет
    assert head_count.fetch(url) is None
    handler.answer = {"accounts": "много"}
    assert head_count.fetch(url) is None


def test_no_connection_is_silent():
    assert head_count.fetch("http://127.0.0.1:9") is None


def test_answer_is_remembered_and_window_does_not_wait(server, monkeypatch):
    url, _handler, asked = server
    monkeypatch.setattr(head_count, "_seen", {})
    monkeypatch.delenv("STAR_TYPING_NO_COMM_NET", raising=False)
    assert head_count.latest(url) is None                # сразу, не дожидаясь ответа
    end = time.monotonic() + 5
    while head_count.latest(url) is None and time.monotonic() < end:
        time.sleep(0.02)
    assert head_count.latest(url) == (1234, 7) and len(asked) == 1


def test_server_of_selected_pilot_first(monkeypatch, tmp_path):
    for pid, url in (("a", "https://a.example"), ("b", "https://b.example"), ("c", "")):
        (tmp_path / pid).mkdir()
        if url:
            (tmp_path / pid / "server.json").write_text(json.dumps({"url": url, "nick": "n", "callsign": "c"}), "utf-8")
    monkeypatch.setattr(pilots, "pilots", lambda: [{"id": i} for i in "abc"])
    monkeypatch.setattr(pilots, "pilot_dir", lambda pid: tmp_path / pid)
    assert head_count.server_for("b") == "https://b.example"
    assert head_count.server_for("c") == "https://a.example"      # сам не входил - сервер экипажа
    monkeypatch.setattr(pilots, "pilots", lambda: [{"id": "c"}])
    assert head_count.server_for("c") == service.SERVER
