"""Документы пилота: формат .stdoc, список, автосохранение, экспорт.

.stdoc — обычный zip: ``document.json`` (заголовок, время, сегменты текста и
картинок), папка ``images/`` с оригиналами снимков и ``schemes/`` — источники блок-схем
и макетов (stamina/scheme_core.py). Схема в тексте — картинка, у сегмента которой есть ``scheme``. Открыть можно любым
архиватором — документы пилота не заперты в программе.
Модуль без Tk — его проверяют тесты.
"""
from __future__ import annotations

from stamina.i18n import t as _t

import io
import json
import os
import shutil
import time
import zipfile
from pathlib import Path

SUFFIX = ".stdoc"
# 2: ширина картинки "w" — логическая (px при 96 dpi, без масштаба экрана);
# в формате 1 там были экранные пиксели того компьютера, где документ правили.
FORMAT = 2
DOC_JSON = "document.json"
DIR_NAME = "documents"


def docs_dir() -> Path:
    """Папка документов активного пилота (без реестра — общий корень данных)."""
    from stamina import pilots
    d = Path(pilots.active_dir()) / DIR_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


TMP_DIR = ".tmp"
LEGACY_TMP = (".view", ".send", ".print")


def temp_dir(kind: str) -> Path:
    """Временная папка отсека (просмотр картинки, письмо, печать): documents/.tmp/<kind>.
    Стирается при входе в отсек и при выходе из программы (cleanup_temp)."""
    d = docs_dir() / TMP_DIR / kind
    d.mkdir(parents=True, exist_ok=True)
    return d


def cleanup_temp() -> int:
    """Стереть временные файлы отсека (и старые .view/.send). Занятый файл (открыт
    в почте или просмотрщике) пропускаем — сотрётся в следующий раз. → сколько стёрто."""
    base = docs_dir()
    n = 0
    for name in (TMP_DIR,) + LEGACY_TMP:
        d = base / name
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*"), key=lambda q: len(q.parts), reverse=True):
            try:
                if p.is_dir():
                    p.rmdir()
                else:
                    p.unlink()
                    n += 1
            except OSError:
                pass
        try:
            d.rmdir()
        except OSError:
            pass
    return n


#: Обычный текст, отдельная блок-схема, отдельный макет сайта.
KINDS = ("text", "flow", "site")


class Document:
    """Документ в памяти: заголовок и сегменты ``{"t": текст}`` / ``{"img": имя, "w": ширина}``."""

    def __init__(self, title: str = "", segments: list | None = None, images: dict | None = None,
                 created: float | None = None, modified: float | None = None,
                 path: Path | None = None, saved_ns: int | None = None, kind: str = "text") -> None:
        self.title = title
        self.kind = kind if kind in KINDS else "text"
        self.schemes: dict[str, dict] = {}                   # имя картинки → данные схемы или макета
        self.stale: set[str] = set()                         # схему правили, картинка ещё прежняя
        self.segments = list(segments or [])
        self.images: dict[str, bytes] = dict(images or {})   # имя → PNG/JPEG-байты
        self.created = created or time.time()
        self.modified = modified or self.created
        self.saved_ns = int(saved_ns or 0)
        self.path = path
        self.source: str | None = None    # файл с компьютера, из которого документ открыт

    @property
    def text(self) -> str:
        return "".join(s.get("t", "") for s in self.segments)

    def add_image(self, data: bytes, ext: str = ".png") -> str:
        n = len(self.images) + 1
        while f"images/{n}{ext}" in self.images:
            n += 1
        name = f"images/{n}{ext}"
        self.images[name] = data
        return name

    def add_scheme(self, data: dict) -> tuple[str, int]:
        """Нарисовать схему и положить в документ; → (имя картинки, логическая ширина рисунка)."""
        from stamina import scheme_core
        data = scheme_core.clean(data)
        png, w, _h = scheme_core.to_png(data)
        name = self.add_image(png)
        self.schemes[name] = data
        return name, w

    def redraw(self) -> list[tuple[str, int, int]]:
        """Нарисовать заново картинки изменённых схем; → [(имя, прежняя ширина, новая)]."""
        from stamina import scheme_core
        out = []
        for name in sorted(self.stale & set(self.schemes)):
            old = self.image_width(name)
            self.images[name], new, _h = scheme_core.to_png(self.schemes[name])
            out.append((name, old, new))
        self.stale.clear()
        return out

    def image_width(self, name: str) -> int:
        """Логическая ширина картинки схемы: рисуется вдвое крупнее, большая — мельче."""
        try:
            from PIL import Image
            with Image.open(io.BytesIO(self.images.get(name, b""))) as im:
                return max(1, round(im.width / 2))
        except Exception:  # noqa: BLE001
            return 1

    def migrate_widths(self, scale: float) -> None:
        """Формат 1 → 2: экранные px ширин картинок → логические (делим на масштаб экрана)."""
        if not scale or abs(scale - 1.0) < 1e-6:
            return
        for seg in self.segments:
            if "img" in seg and seg.get("w"):
                seg["w"] = max(1, int(round(int(seg["w"]) / scale)))

    def display_title(self) -> str:
        if self.title.strip():
            return self.title.strip()
        first = next((ln.strip() for ln in self.text.splitlines() if ln.strip()), "")
        return first[:60]


def _safe_name(title: str) -> str:
    keep = "".join(ch if ch.isalnum() or ch in " -_" else " " for ch in title).strip()
    return " ".join(keep.split())[:48] or "doc"


def new_path(title: str = "") -> Path:
    d = docs_dir()
    base = time.strftime("%Y-%m-%d_%H%M%S") + "_" + _safe_name(title)
    p = d / f"{base}{SUFFIX}"
    i = 2
    while p.exists():
        p = d / f"{base}_{i}{SUFFIX}"
        i += 1
    return p


def save(doc: Document, path: Path | None = None) -> Path:
    """Атомарная запись: во временный файл, затем replace — сбой не портит документ."""
    path = Path(path or doc.path or new_path(doc.title))
    if path.parent == docs_dir():
        snapshot(path)
    doc.modified = time.time()
    ns = time.time_ns()
    prev = int(getattr(doc, "saved_ns", 0) or 0)
    doc.saved_ns = ns if ns > prev else prev + 1
    used = {s["img"] for s in doc.segments if "img" in s}
    segs, sources = _with_schemes(doc)
    meta = {"format": FORMAT, "title": doc.title, "created": doc.created,
            "modified": doc.modified, "saved_ns": doc.saved_ns, "segments": segs}
    if doc.kind != "text":
        meta["kind"] = doc.kind
    if sources:
        from stamina import scheme_core
        meta["scheme_text"] = " ".join(scheme_core.words(d) for d in sources.values())[:20_000]
    if getattr(doc, "source", None):
        meta["source"] = str(doc.source)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(DOC_JSON, json.dumps(meta, ensure_ascii=False, indent=1))
        for name, data in doc.images.items():
            if name in used:
                z.writestr(name, data, compress_type=zipfile.ZIP_STORED)
        for name, data in sources.items():
            z.writestr(name, json.dumps(data, ensure_ascii=False))
    os.replace(tmp, path)
    doc.path = path
    return path


def _with_schemes(doc: Document) -> tuple[list, dict]:
    """Сегменты для записи: у схем — ссылка на источник; → (сегменты, {файл источника: данные})."""
    segs, sources = [], {}
    for s in doc.segments:
        s = {k: v for k, v in s.items() if k not in ("scheme", "stale")}
        data = doc.schemes.get(s.get("img")) if "img" in s else None
        if data is not None:
            s["scheme"] = "schemes/" + Path(s["img"]).stem + ".json"
            if s["img"] in doc.stale:
                s["stale"] = True
            sources[s["scheme"]] = data
        segs.append(s)
    return segs, sources


def load(path: Path) -> Document:
    from stamina import docs_docx
    path = Path(path)
    sources = {}
    with zipfile.ZipFile(path) as z:
        docs_docx.check_zip(z, path.stat().st_size)
        meta = json.loads(z.read(DOC_JSON).decode("utf-8"))
        names = set(z.namelist())
        images = {n: z.read(n) for n in names if n.startswith("images/") and not n.endswith("/")}
        for s in meta.get("segments") or []:
            src = s.get("scheme") if isinstance(s, dict) else None
            if isinstance(src, str) and src.startswith("schemes/") and src in names:
                sources[s.get("img")] = z.read(src)
    segs = [s for s in meta.get("segments") or [] if isinstance(s, dict) and ("t" in s or "img" in s)]
    doc = Document(str(meta.get("title") or ""), segs, images, meta.get("created"),
                   meta.get("modified"), path, meta.get("saved_ns"))
    doc.source = meta.get("source") or None
    if sources:
        from stamina import scheme_core
        for name, raw in sources.items():
            try:
                doc.schemes[name] = scheme_core.clean(raw)
                if name not in images or any(s.get("img") == name and s.get("stale") for s in doc.segments):
                    doc.stale.add(name)          # картинки нет или она отстала от источника
            except scheme_core.SchemeError:
                pass                             # испорченный источник: остаётся обычной картинкой
        doc.redraw()
    if meta.get("kind") in KINDS and (meta["kind"] == "text" or doc.schemes):
        doc.kind = meta["kind"]
    try:
        fmt = int(meta.get("format") or 1)
    except (TypeError, ValueError):
        fmt = 1
    if fmt < 2:
        doc.migrate_widths(ui_scale())
    return doc


def ui_scale() -> float:
    """Текущий масштаб экрана программы (1.0 без Tk) — для перевода старых ширин."""
    try:
        from stamina import theme
        return float(theme.S) * float(theme.UI)
    except Exception:  # noqa: BLE001
        return 1.0


def peek(path: Path) -> dict:
    """Карточка для списка без чтения картинок: заголовок, время, начало текста и
    текст для поиска (search — в нижнем регистре, заголовок + текст)."""
    try:
        st = Path(path).stat()
    except OSError:
        st = None
    try:
        with zipfile.ZipFile(path) as z:
            meta = json.loads(z.read(DOC_JSON).decode("utf-8"))
    except (OSError, zipfile.BadZipFile, KeyError, ValueError):
        stem = Path(path).stem
        return {"path": Path(path), "title": stem, "modified": 0.0, "created": 0.0, "snippet": "",
                "search": stem.lower(), "kind": "text", "words": 0, "images": 0, "saved_ns": 0,
                "fs_mtime_ns": int(getattr(st, "st_mtime_ns", 0) or 0), "broken": True}
    doc = Document(str(meta.get("title") or ""), meta.get("segments") or [])
    text = " ".join(doc.text.split())
    pics = sum(1 for s in doc.segments if "img" in s)
    modified = float(meta.get("modified") or 0)
    try:
        saved_ns = int(meta.get("saved_ns") or 0)
    except (TypeError, ValueError):
        saved_ns = 0
    fs_mtime_ns = int(getattr(st, "st_mtime_ns", 0) or 0)
    return {"path": Path(path), "title": doc.display_title(), "modified": modified,
            "created": float(meta.get("created") or modified), "snippet": text[:120],
            "search": f"{doc.title}\n{text}\n{meta.get('scheme_text') or ''}".lower(),
            "words": len(text.split()), "images": pics,
            "kind": meta.get("kind") if meta.get("kind") in KINDS else "text",
            "saved_ns": saved_ns, "fs_mtime_ns": fs_mtime_ns, "broken": False}


SORTS = ("modified", "title", "created")


def sort_items(items: list[dict], by: str = "modified") -> list[dict]:
    """Порядок списка: «modified»/«created» — свежие сверху, «title» — по алфавиту."""
    if by == "title":
        return sorted(items, key=lambda d: (d["title"] or "").casefold())
    key = "created" if by == "created" else "modified"
    return [it for _i, it in sorted(
        enumerate(items),
        key=lambda pair: (
            float(pair[1].get(key) or 0),
            int(pair[1].get("saved_ns") or 0),
            int(pair[1].get("fs_mtime_ns") or 0),
            pair[0],
        ),
        reverse=True,
    )]


def filter_items(items: list[dict], query: str) -> list[dict]:
    """Поиск по заголовку и тексту: все слова запроса, без учёта регистра."""
    words = query.lower().split()
    if not words:
        return list(items)
    return [d for d in items if all(w in d.get("search", "") for w in words)]


def list_docs(by: str = "modified") -> list[dict]:
    """Документы пилота: по умолчанию свежие сверху."""
    return sort_items([peek(p) for p in docs_dir().glob(f"*{SUFFIX}")], by)


TRASH_DIR = ".trash"
VERSIONS_DIR = ".versions"
VERSION_EVERY = 10 * 60      # не чаще одной версии в 10 минут
VERSION_KEEP = 20


def _free_name(folder: Path, name: str) -> Path:
    """folder/name, а если занято — «имя (2).stdoc», «имя (3).stdoc»…"""
    dest = folder / name
    stem, suf = Path(name).stem, Path(name).suffix
    k = 2
    while dest.exists():
        dest = folder / f"{stem} ({k}){suf}"
        k += 1
    return dest


def remove_to_trash(path: Path) -> Path:
    """«Удалить» — переложить в корзину documents/.trash; одноимённые не затирают друг друга."""
    path = Path(path)
    trash = path.parent / TRASH_DIR
    trash.mkdir(exist_ok=True)
    dest = _free_name(trash, path.name)
    os.replace(path, dest)
    return dest


def list_trash() -> list[dict]:
    """Корзина: свежие удаления сверху (по времени переноса)."""
    trash = docs_dir() / TRASH_DIR
    items = []
    for p in trash.glob(f"*{SUFFIX}") if trash.is_dir() else []:
        info = peek(p)
        info["deleted"] = p.stat().st_mtime if p.exists() else 0
        items.append(info)
    return sorted(items, key=lambda d: d["deleted"], reverse=True)


def restore_from_trash(path: Path) -> Path:
    path = Path(path)
    dest = _free_name(docs_dir(), path.name)
    os.replace(path, dest)
    return dest


def purge(path: Path) -> None:
    """Удалить из корзины насовсем (только файлы внутри .trash)."""
    path = Path(path)
    if path.parent.name != TRASH_DIR:
        raise ValueError(_t("purge: только из корзины"))
    path.unlink(missing_ok=True)


def _versions_dir(path: Path) -> Path:
    return Path(path).parent / VERSIONS_DIR / Path(path).stem


def _by_time(folder: Path) -> list[Path]:
    """Версии от старых к новым: по времени снимка, при равенстве — по имени."""
    if not folder.is_dir():
        return []
    return sorted(folder.glob(f"*{SUFFIX}"), key=lambda p: (p.stat().st_mtime, p.name))


def snapshot(path: Path, force: bool = False) -> Path | None:
    """Сохранить прежнее состояние файла как версию (раз в VERSION_EVERY, последние VERSION_KEEP)."""
    path = Path(path)
    if not path.is_file():
        return None
    folder = _versions_dir(path)
    olds = _by_time(folder)
    if olds and not force and time.time() - olds[-1].stat().st_mtime < VERSION_EVERY:
        return None
    folder.mkdir(parents=True, exist_ok=True)
    now = time.time()
    dest = _free_name(folder, time.strftime("%Y-%m-%d_%H%M%S", time.localtime(now))
                      + f"_{int(now * 1000) % 1000:03d}{SUFFIX}")
    shutil.copy2(path, dest)
    os.utime(dest)                      # время версии — момент снимка
    for old in _by_time(folder)[:-VERSION_KEEP]:
        old.unlink(missing_ok=True)
    return dest


def list_versions(path: Path) -> list[dict]:
    """Версии документа: свежие сверху; when — время снимка."""
    folder = _versions_dir(path)
    out = []
    for p in reversed(_by_time(folder)):
        info = peek(p)
        info["when"] = p.stat().st_mtime
        out.append(info)
    return out


# -- экспорт ---------------------------------------------------------------------
# Текст документа — Markdown (stamina/mdlite.py): в .md он уходит как есть,
# в HTML/PDF/DOCX — настоящим форматированием, в TXT — без разметки.
def export_txt(doc: Document, path: Path) -> Path:
    from stamina import mdlite
    head = (doc.title.strip() + "\n\n") if doc.title.strip() else ""
    Path(path).write_text(head + mdlite.plain(doc.text), encoding="utf-8")
    return Path(path)


def export_md(doc: Document, path: Path) -> Path:
    """Markdown; снимки — файлами в папке «<имя>_files» рядом."""
    path = Path(path)
    files = path.with_name(path.stem + "_files")
    parts = [f"# {doc.title.strip()}\n\n"] if doc.title.strip() else []
    for s in doc.segments:
        if "t" in s:
            parts.append(s["t"])
        elif s.get("img") in doc.images:
            files.mkdir(parents=True, exist_ok=True)
            name = Path(s["img"]).name
            (files / name).write_bytes(doc.images[s["img"]])
            w = int(s.get("w") or 0)
            src = f"{files.name}/{name}"
            # ширина, заданная в редакторе, сохраняется (HTML-тег понимают все просмотрщики Markdown)
            parts.append(f'<img src="{src}" width="{w}">' if w else f"![]({src})")
    path.write_text("".join(parts), encoding="utf-8")
    return path


def import_md(path: Path) -> Document:
    """Документ из .md: первый «# заголовок» — название, ![](файл) — снимки."""
    import re
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    title = path.stem
    m = re.match(r"\s*#\s+(.+?)\s*(?:\n+|$)", text)
    if m:
        title, text = m.group(1), text[m.end():]
    doc = Document(title)
    pos = 0
    rx = r'!\[[^\]]*\]\(([^)\s]+)\)|<img\s+src="([^"]+)"(?:\s+width="(\d+)")?\s*/?>'
    for im in re.finditer(rx, text):
        if im.start() > pos:
            doc.segments.append({"t": text[pos:im.start()]})
        src = (path.parent / (im.group(1) or im.group(2)))
        if src.is_file():
            name = doc.add_image(src.read_bytes(), src.suffix.lower() or ".png")
            doc.segments.append({"img": name, "w": int(im.group(3) or 0)})
        else:
            doc.segments.append({"t": im.group(0)})
        pos = im.end()
    if pos < len(text):
        doc.segments.append({"t": text[pos:]})
    return doc


def export_html(doc: Document, path: Path) -> Path:
    """HTML с картинками внутри (data URI) — один файл, открывается где угодно."""
    from stamina import docs_export
    Path(path).write_bytes(docs_export.html_bytes(doc.title, doc.segments, doc.images, doc.schemes))
    return Path(path)


def image_bytes(img, fmt: str = "PNG") -> bytes:
    """PIL.Image → байты (снимок из буфера или с экрана)."""
    buf = io.BytesIO()
    img.save(buf, fmt)
    return buf.getvalue()


def export_docx(doc: Document, path: Path) -> Path:
    """Word .docx: заголовки, начертания, ссылки, списки, цитаты, таблицы, снимки и схемы."""
    from stamina import docs_export
    Path(path).write_bytes(docs_export.docx_bytes(doc.title, doc.segments, doc.images, doc.schemes))
    return Path(path)


# -- PDF (fpdf2: чистый Python, бесплатный; кириллица — системный TTF) ----------
FONT_CANDIDATES = (
    r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\tahoma.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/Library/Fonts/Arial Unicode.ttf",
)
# начертания рядом с обычным шрифтом: arial.ttf → arialbd/ariali/arialbi
FONT_STYLES = {"arial": ("arialbd", "ariali", "arialbi"), "segoeui": ("segoeuib", "segoeuii", "segoeuiz"),
               "dejavusans": ("DejaVuSans-Bold", "DejaVuSans-Oblique", "DejaVuSans-BoldOblique")}
PX_TO_MM = 25.4 / 96


def pdf_available() -> bool:
    try:
        import fpdf  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def find_font() -> Path | None:
    return next((Path(p) for p in FONT_CANDIDATES if Path(p).is_file()), None)


def _font_variants(font: Path) -> dict:
    names = FONT_STYLES.get(font.stem.lower())
    out = {}
    if names:
        for style, stem in zip(("B", "I", "BI"), names):
            for cand in (font.with_name(stem + font.suffix), font.with_name(stem.lower() + font.suffix)):
                if cand.is_file():
                    out[style] = cand
                    break
    return out


def _pdf_table(pdf, rows: list, have: set) -> None:
    """Таблица с рамкой; ширина колонок — поровну, длинный текст переносится."""
    from fpdf.fonts import FontFace
    from stamina import mdlite
    cols = max(len(r) for r in rows)
    pdf.set_font("doc", "", size=10.5)
    head = FontFace(emphasis="BOLD" if "B" in have else None)
    with pdf.table(headings_style=head, first_row_as_headings=len(rows) > 1, line_height=6) as t:
        for r in rows:
            row = t.row()
            for c in [*r, *[""] * (cols - len(r))]:
                row.cell("".join(x[0] for x in mdlite.runs(c)))
    pdf.ln(3)


def export_pdf(doc: Document, path: Path, font: Path | None = None) -> Path:
    """PDF A4: заголовок, текст с разметкой (кириллица через TTF), картинки в своём размере."""
    from fpdf import FPDF
    from stamina import docs_export, mdlite
    font = font or find_font()
    if font is None:
        raise RuntimeError(_t("нет TTF-шрифта с кириллицей"))
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.set_margins(18, 18, 18)
    pdf.add_font("doc", "", str(font))
    have = {""}
    for style, f in _font_variants(font).items():
        pdf.add_font("doc", style, str(f))
        have.add(style)
    pdf.set_title(doc.display_title())
    pdf.add_page()
    if doc.title.strip():
        pdf.set_font("doc", "B" if "B" in have else "", size=18)
        pdf.multi_cell(0, 9, doc.title.strip())
        pdf.ln(3)
    width = pdf.w - pdf.l_margin - pdf.r_margin
    sizes = {"h1": (16, 8), "h2": (13.5, 7)}
    segments, images = docs_export.expand(doc.segments, doc.images, doc.schemes)
    for s in segments:
        if "t" in s:
            text = s["t"][:-1] if s["t"].endswith("\n") else s["t"]
            if not text:
                continue
            for kind, rs in mdlite.blocks(text):
                if kind == "table":
                    _pdf_table(pdf, rs, have)
                    continue
                size, lh = sizes.get(kind, (11.5, 6))
                indent = 6 if kind in ("li", "quote") else 0
                pdf.set_x(pdf.l_margin + indent)
                if kind in ("h1", "h2"):
                    pdf.ln(2)
                for t, st, url in rs:
                    style = ("B" if ("b" in st or kind in ("h1", "h2")) else "") + ("I" if ("i" in st or kind == "quote") else "")
                    if style not in have:
                        style = style[:1] if style[:1] in have else ""
                    pdf.set_font("doc", style + ("U" if ("u" in st or url) else ""), size=size)
                    pdf.set_text_color(31, 95, 191) if url else pdf.set_text_color(0, 0, 0)
                    pdf.write(lh, t, link=url or "")
                pdf.set_text_color(0, 0, 0)
                pdf.ln(lh)
        elif s.get("img") in images:
            data = images[s["img"]]
            try:
                from PIL import Image
                with Image.open(io.BytesIO(data)) as im:
                    w_px = int(s.get("w") or im.width)
                    w_mm = min(width, w_px * PX_TO_MM)
                    h_mm = w_mm * im.height / im.width
                    room = pdf.h - pdf.t_margin - pdf.b_margin
                    if h_mm > room:                      # выше листа — ужать, иначе низ обрежется
                        w_mm, h_mm = w_mm * room / h_mm, room
            except Exception:  # noqa: BLE001
                continue
            if pdf.get_y() + h_mm > pdf.h - pdf.b_margin:
                pdf.add_page()
            pdf.image(io.BytesIO(data), w=w_mm, h=h_mm)
            pdf.ln(2)
    pdf.output(str(path))
    return Path(path)
