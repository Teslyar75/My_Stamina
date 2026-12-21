"""Встроенная копия «Мобильного модуля» и локальный запасной http.server."""
from __future__ import annotations

import urllib.error
import urllib.request

from stamina.mobile_module import panel


def _get(url: str) -> tuple[int, str, bytes]:
    with urllib.request.urlopen(url, timeout=5) as resp:
        return int(resp.status), resp.headers.get("Content-Type", ""), resp.read()


def test_bundle_is_present_and_points_to_existing_js() -> None:
    assert panel.bundle_available()
    html = (panel.BUNDLE_DIR / "index.html").read_text(encoding="utf-8")
    marker = "/mobile-module/_expo/static/js/web/"
    assert marker in html
    name = html.split(marker, 1)[1].split(".js", 1)[0] + ".js"
    assert (panel.BUNDLE_DIR / "_expo" / "static" / "js" / "web" / name).is_file()


def test_bundle_server_serves_module_under_prefix() -> None:
    url = panel.start_bundle_server()
    assert url and url.endswith("/mobile-module/")
    status, ctype, body = _get(url)
    assert status == 200 and "text/html" in ctype and b'id="root"' in body
    base = url[: -len("/mobile-module/")]
    status, _, _ = _get(base + "/mobile-module")
    assert status == 200
    html = body.decode("utf-8")
    src = html.split('src="', 1)[1].split('"', 1)[0]
    status, ctype, js = _get(base + src)
    assert status == 200 and "javascript" in ctype and len(js) > 1000
    for bad in ("/mobile-module/../panel.py", "/other"):
        try:
            _get(base + bad)
        except urllib.error.HTTPError as e:
            assert e.code == 404
        else:
            raise AssertionError(f"{bad} must be 404")
    assert panel.start_bundle_server() == url


def test_probe_uses_bundle_when_backend_is_down(monkeypatch) -> None:
    monkeypatch.setattr(panel, "_http_status", lambda url, timeout=2.5: 200 if url != panel.MODULE_URL and url != panel.DEV_URL and (panel._bundle_server["url"] == url) else None)
    monkeypatch.setattr(panel, "_port_open", lambda port: False)
    kind, url = panel.probe()
    assert kind == "ok"
    assert url == panel._bundle_server["url"] or url.startswith("http://127.0.0.1:")
    assert url.endswith("/mobile-module/")
