"""«ОТКРЫТЬ» — загрузить документ с компьютера на борт.

Форматы: .txt, .md, .docx (со снимками, без внешних библиотек — читаем XML
внутри zip), .stdoc. Открытый файл становится документом в списке; у документа
запоминается исходник (``doc.source``), и для .txt/.md/.docx его можно
сохранить обратно в тот же файл. Последние открытые файлы — в настройках.
"""
from __future__ import annotations

from pathlib import Path

from stamina import docs, docs_docx

KINDS = (".txt", ".md", ".markdown", ".docx", ".stdoc")
WRITE_BACK = {".txt": "txt", ".md": "md", ".markdown": "md", ".docx": "docx"}
RECENT_KEY = "docs_recent_files"
RECENT_MAX = 12


def supported(path) -> bool:
    return Path(path).suffix.lower() in KINDS


def can_write_back(doc) -> bool:
    src = getattr(doc, "source", None)
    return bool(src) and Path(src).suffix.lower() in WRITE_BACK


def import_txt(path: Path) -> docs.Document:
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp1251"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", "replace")
    return docs.Document(Path(path).stem, [{"t": text.replace("\r\n", "\n")}])


def import_docx(path: Path) -> docs.Document:
    """Абзацы, заголовки, списки, жирный/курсив, таблицы, снимки — разбор в docs_docx.py."""
    path = Path(path)
    title, segments, images = docs_docx.read(path.read_bytes())
    return docs.Document(title or path.stem, segments, images)


def import_file(path) -> docs.Document:
    """Файл с диска → новый документ на борту (ещё не сохранён)."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".stdoc":
        d = docs.load(path)
        d.path = None                       # копия на борту, оригинал не трогаем
    elif ext in (".md", ".markdown"):
        d = docs.import_md(path)
    elif ext == ".docx":
        d = import_docx(path)
    elif ext == ".txt":
        d = import_txt(path)
    else:
        raise ValueError(ext)
    d.source = str(path)
    return d


def write_back(doc) -> Path:
    """Сохранить документ обратно в исходный файл (.txt/.md/.docx)."""
    src = Path(doc.source)
    kind = WRITE_BACK[src.suffix.lower()]
    fn = {"txt": docs.export_txt, "md": docs.export_md, "docx": docs.export_docx}[kind]
    return fn(doc, src)


# -- последние файлы --------------------------------------------------------------
def recent(settings) -> list[str]:
    items = (settings or {}).get(RECENT_KEY) or []
    return [p for p in items if isinstance(p, str)]


def remember(settings, path) -> None:
    if settings is None:
        return
    p = str(Path(path))
    items = [x for x in recent(settings) if x != p]
    settings[RECENT_KEY] = ([p] + items)[:RECENT_MAX]
