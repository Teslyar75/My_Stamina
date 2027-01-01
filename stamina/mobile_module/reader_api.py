"""Сервер программы для мобильной читалки: полка, каталог, PDF и DOCX.

Адреса и ответы — как у сайта (``/api/library``, ``/api/texts``, ``/api/catalog/gutenberg``), чтобы модулю было
всё равно, где он открыт. Работает в потоках ``http.server`` — без Tk. Отвечает только своему окну: чужая
страница в браузере не должна читать полку и добавлять на неё книги.
"""
from __future__ import annotations

import json
import re
import tempfile
import threading
from email.parser import BytesParser
from email.policy import HTTP
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

MAX_BODY = 60 * 1024 * 1024
_TEXT = re.compile(r"^/api/texts/([\w-]+)/content$")
_lock = threading.Lock()


class ApiError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        super().__init__(detail)
        self.status = status


def _lib():
    from stamina.library import Library
    return Library()


def owns(path: str) -> bool:
    return path.startswith(("/api/library", "/api/texts", "/api/catalog/gutenberg/", "/api/reader/word-tr"))


def trusted(headers) -> bool:
    """Запрос от нашего окна: свой адрес и свой Origin (подмена DNS и чужие сайты не проходят)."""
    host = str(headers.get("Host") or "")
    if not re.fullmatch(r"127\.0\.0\.1:\d+", host):
        return False
    origin = headers.get("Origin")
    return origin is None or origin == f"http://{host}"


def _shelf() -> list[dict]:
    from stamina.library import is_bilingual
    return [{"text_id": m["id"], "title": m["title"], "author": m.get("author", ""), "lang": m.get("lang", ""),
             "words": m["original"].get("words") or 0, "bilingual": False}
            for m in reversed(_lib().all()) if m["original"]["status"] != "missing" and not is_bilingual(m)]


def _content(tid: str) -> dict:
    lib = _lib()
    m = lib.meta(tid) if tid in lib.ids() else None
    if not m:
        raise ApiError(404, "text not found")
    return {"id": tid, "title": m["title"], "lang": m.get("lang", ""), "body": lib.original(tid)}


def _add(title: str, text: str, source: dict) -> dict:
    if not text.strip():
        raise ApiError(400, "empty text")
    title, _sep, author = title.partition(" · ")
    with _lock:
        return _lib().add(text, title=title.strip(), author=author.strip(), source=source)


def _catalog(kind: str, query: dict) -> dict:
    from stamina import book_catalog as bc
    lang, page = query.get("languages") or None, int(query.get("page") or 1)
    try:
        data = bc.search_books(query=query.get("q", ""), languages=lang, page=page) if kind == "search" \
            else bc.list_free_books(page=page, languages=lang)
    except bc.BookCatalogError as exc:
        raise ApiError(503, str(exc)) from exc
    rows = [{"id": b.get("gutenberg_id") or b.get("id"), "title": b.get("title", ""),
             "authors": b.get("authors") or b.get("author") or "", "languages": list(b.get("languages") or [])}
            for b in data.get("results") or []]
    return {"results": rows, "count": data.get("count", len(rows))}


def _import(body: dict) -> dict:
    from stamina import book_catalog as bc
    gid = int(body.get("gutenberg_id") or 0)
    if gid <= 0:
        raise ApiError(400, "bad id")
    error = ""
    for url in (f"https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.txt",
                f"https://www.gutenberg.org/ebooks/{gid}.txt.utf-8"):
        try:
            text = bc.download_text({"text_url": url})
            break
        except bc.BookCatalogError as exc:
            error = str(exc)
    else:
        raise ApiError(503, error)
    m = _add(str(body.get("title") or f"Gutenberg {gid}"), text, {"kind": "gutenberg", "gutenberg_id": gid})
    return {"text_id": m["id"], "title": m["title"], "chars": len(text)}


def _file(content_type: str, raw: bytes) -> tuple[str, bytes]:
    msg = BytesParser(policy=HTTP).parsebytes(b"Content-Type: " + content_type.encode("latin-1") + b"\r\n\r\n" + raw)
    for part in msg.iter_parts() if msg.is_multipart() else ():
        if part.get_filename():
            return part.get_filename(), part.get_payload(decode=True) or b""
    raise ApiError(422, "no file")


def _extract(name: str, data: bytes) -> dict:
    """PDF и DOCX — теми же разборщиками, что в программе; остальное модуль читает сам."""
    ext = Path(name).suffix.lower()
    if ext not in (".pdf", ".docx"):
        raise ApiError(400, "unsupported")
    with tempfile.TemporaryDirectory(prefix="stamina-reader-") as folder:
        path = Path(folder) / f"book{ext}"
        path.write_bytes(data)
        try:
            if ext == ".pdf":
                from stamina import pdf_import
                text = pdf_import.load(path).text
            else:
                from stamina import docs_import
                text = "".join(str(s.get("t") or "") for s in docs_import.import_docx(path).segments)
        except Exception as exc:  # noqa: BLE001 — битый файл: разборщики бросают что угодно
            raise ApiError(400, "bad file") from exc
    if not text.strip():
        raise ApiError(400, "empty file")
    return {"text": text, "chars": len(text)}


def _translate(words: list, src: str, dst: str) -> dict:
    """Перевод слов для гипердрайва: ``{"tr": {слово: перевод}}`` — как ``/api/reader/word-tr-batch`` сайта.

    Кэш и сеть — у переводчика UPLINK; здесь поток http.server, поэтому к Tk не обращаемся."""
    from stamina import translator
    if not re.fullmatch(r"[a-z]{2}|auto", src) or dst not in translator.TARGETS:
        raise ApiError(422, "bad language")
    lines = list(dict.fromkeys(" ".join(str(w).split())[:120] for w in words[:80]))
    lines = [w for w in lines if w]
    if not lines or src == dst:
        return {"tr": {}}
    from stamina.english import glossing
    try:
        got = glossing.fetch(lines, src, dst)
    except Exception as exc:  # noqa: BLE001 — нет сети или отказ Google
        raise ApiError(503, "translator") from exc
    return {"tr": {w: t for w, t in zip(lines, got) if t}}


def handle(method: str, target: str, headers, raw: bytes = b"") -> tuple[int, object]:
    """→ (код, ответ). Ошибки — как у сайта: ``{"detail": …}``."""
    if not trusted(headers):
        return 403, {"detail": "foreign request"}
    url = urlsplit(target)
    query = {k: v[0] for k, v in parse_qs(url.query).items()}
    kind = str(headers.get("Content-Type") or "")
    try:
        if method == "GET":
            if url.path == "/api/library":
                return 200, _shelf()
            if found := _TEXT.match(url.path):
                return 200, _content(found.group(1))
            if url.path in ("/api/catalog/gutenberg/search", "/api/catalog/gutenberg/popular"):
                return 200, _catalog(url.path.rsplit("/", 1)[1], query)
        elif method == "POST":
            if url.path == "/api/texts/extract":
                return 200, _extract(*_file(kind, raw))
            if url.path == "/api/reader/word-tr-batch":
                body = json.loads(raw.decode("utf-8"))
                if not isinstance(body, dict) or not isinstance(body.get("words"), list):
                    raise ApiError(422, "invalid json")
                return 200, _translate(body["words"], str(body.get("src") or "auto"), str(body.get("dst") or ""))
            if url.path in ("/api/texts", "/api/catalog/gutenberg/import"):
                body = json.loads(raw.decode("utf-8"))
                if not isinstance(body, dict):
                    raise ApiError(422, "invalid json")
                if url.path == "/api/texts":
                    m = _add(str(body.get("title") or ""), str(body.get("content") or ""), {"kind": "reader-module"})
                    return 200, {"id": m["id"], "title": m["title"]}
                return 200, _import(body)
        return 404, {"detail": "not found"}
    except ApiError as exc:
        return exc.status, {"detail": str(exc)}
    except (ValueError, TypeError):
        return 422, {"detail": "invalid request"}
