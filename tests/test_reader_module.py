"""Мобильная читалка внутри программы: полка, каталог, файлы, поиск лишнего, защита от чужих страниц."""
from __future__ import annotations

import json
import types
import urllib.error
import urllib.request

import pytest

from stamina import book_catalog, library
from stamina.mobile_module import media_bridge, panel, reader_api

BOOK = "Глава 1\n\nРаз два три.\n\nЧетыре пять."


@pytest.fixture()
def base(tmp_path, monkeypatch):
    lib = library.Library(tmp_path / "library")
    monkeypatch.setattr(reader_api, "_lib", lambda: library.Library(tmp_path / "library"))
    url = panel.media_url(panel.MODULES["reader"])
    return lib, url[: -len("/reader-module/")]


def ask(url, data=None, headers=None):
    if isinstance(data, dict):
        data, headers = json.dumps(data).encode(), {"Content-Type": "application/json", **(headers or {})}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers or {}), timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_shelf_and_text_of_the_program(base) -> None:
    lib, url = base
    m = lib.add(BOOK, title="Дорога", author="Петров")
    lib.add("", prepared="без оригинала", status="missing")
    code, rows = ask(url + "/api/library")
    assert code == 200 and [(r["text_id"], r["title"], r["author"]) for r in rows] == [(m["id"], "Дорога", "Петров")]
    assert ask(f"{url}/api/texts/{m['id']}/content")[1]["body"] == BOOK
    assert ask(url + "/api/texts/nope/content")[0] == 404
    code, made = ask(url + "/api/texts", {"title": "Новая · Автор", "lang": "ru", "content": "Текст книги"})
    assert code == 200 and lib.meta(made["id"])["author"] == "Автор"
    assert ask(url + "/api/texts", {"title": "x", "content": "  "})[0] == 400
    assert ask(url + "/api/texts", b"[1", {"Content-Type": "application/json"})[0] == 422


def test_foreign_pages_get_nothing(base) -> None:
    lib, url = base
    lib.add(BOOK, title="Дорога")
    for bad in ({"Origin": "https://evil.example"}, {"Origin": "null"}, {"Host": "evil.example:18760"}):
        assert ask(url + "/api/library", headers=bad)[0] == 403
        assert ask(url + "/api/texts", {"title": "x", "content": "y"}, bad)[0] == 403
    assert ask(url + "/api/library", headers={"Origin": url})[0] == 200
    assert len(lib.ids()) == 1


def test_catalog_and_download(base, monkeypatch) -> None:
    lib, url = base
    seen = []
    monkeypatch.setattr(book_catalog, "search_books", lambda **k: seen.append(k) or {"results": [
        {"gutenberg_id": 11, "title": "Alice", "authors": "Carroll", "languages": ["en"]}], "count": 1})
    assert ask(url + "/api/catalog/gutenberg/search?q=alice&languages=en")[1]["results"] == [
        {"id": 11, "title": "Alice", "authors": "Carroll", "languages": ["en"]}]
    assert seen[0]["query"] == "alice" and seen[0]["languages"] == "en"

    def down(book):
        if "cache/epub" in book["text_url"]:
            raise book_catalog.BookCatalogError("нет")
        return BOOK * 20
    monkeypatch.setattr(book_catalog, "download_text", down)
    code, made = ask(url + "/api/catalog/gutenberg/import", {"gutenberg_id": 11, "title": "Alice"})
    assert code == 200 and lib.original(made["text_id"]) == BOOK * 20
    monkeypatch.setattr(book_catalog, "list_free_books", lambda **_k: (_ for _ in ()).throw(book_catalog.BookCatalogError("x")))
    assert ask(url + "/api/catalog/gutenberg/popular")[0] == 503


def test_docx_is_read_and_junk_is_refused(base) -> None:
    import io
    import zipfile
    _lib, url = base
    xml = ('<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           "<w:body><w:p><w:r><w:t>Привет из Word</w:t></w:r></w:p></w:body></w:document>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", xml)

    def send(name, data):
        head = f'--b\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n\r\n'.encode()
        return ask(url + "/api/texts/extract", head + data + b"\r\n--b--\r\n", {"Content-Type": "multipart/form-data; boundary=b"})
    code, got = send("a.docx", buf.getvalue())
    assert code == 200 and "Привет из Word" in got["text"]
    assert send("a.pdf", b"junk")[0] == 400
    assert send("a.exe", b"MZ")[0] == 400


def test_search_for_extras_answers_the_module(monkeypatch) -> None:
    from stamina import book_trim_dialog
    made, sent = [], []

    class Search:
        def __init__(self, _app, text, title, done):
            self.text, self.title, self.done, self.skipped = text, title, done, 0
            made.append(self)
        def skip(self): self.skipped += 1

    monkeypatch.setattr(book_trim_dialog, "Search", Search)
    p = types.SimpleNamespace(mod=panel.MODULES["reader"], app=None, winfo_exists=lambda: True,
                              browser=types.SimpleNamespace(post_json=lambda s: sent.append(json.loads(s))))
    b = media_bridge.MediaBridge(p)
    b.url = "http://127.0.0.1:18760/reader-module/"

    def say(**m):
        b.on_message(b.url, json.dumps({"source": "star-reader-module", "v": 1, **m}))
    say(type="trim", id=5, text=BOOK, title="Дорога")
    assert (made[0].text, made[0].title) == (BOOK, "Дорога")
    say(type="trim-skip", id=4)
    say(type="trim-skip", id=5)
    assert made[0].skipped == 1
    made[0].done({"items": [], "by": "rules"})
    assert sent[-1]["type"] == "trim-plan" and sent[-1]["id"] == 5 and sent[-1]["by"] == "rules"


def test_words_are_translated_for_the_reader(base, monkeypatch) -> None:
    _lib, url = base
    from stamina import translator
    asked = []
    monkeypatch.setattr(translator, "_google", lambda text, sl, tl: asked.append((sl, tl)) or text.upper())
    code, got = ask(url + "/api/reader/word-tr-batch", {"words": ["house", "old  man", "house"], "src": "en", "dst": "ru"})
    assert code == 200 and got == {"tr": {"house": "HOUSE", "old man": "OLD MAN"}} and asked == [("en", "ru")]
    assert ask(url + "/api/reader/word-tr-batch", {"words": ["a"], "src": "en", "dst": "xx"})[0] == 422

    def down(*_a):
        raise OSError("нет сети")
    monkeypatch.setattr(translator, "_google", down)
    assert ask(url + "/api/reader/word-tr-batch", {"words": ["a"], "src": "en", "dst": "ru"})[0] == 503
