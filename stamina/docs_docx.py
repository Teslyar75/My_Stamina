"""Чтение .docx без внешних библиотек — без Tk; веб-бэкенд держит копию (backend/tools/sync_docs.py).

Файл чужой: XML с объявлением DTD не разбираем, распакованный размер ограничен.
"""
from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import PurePosixPath

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")

MAX_UNPACKED, MAX_RATIO, MAX_FILES = 64_000_000, 12, 20_000


def check_zip(z: zipfile.ZipFile, size: int) -> None:
    """Маленький архив не должен развернуться в гигабайты. Большой документ со снимками проходит:
    снимки почти не сжимаются, и отношение у него около единицы."""
    infos = z.infolist()
    total = sum(i.file_size for i in infos)
    if len(infos) > MAX_FILES or (total > MAX_UNPACKED and total > MAX_RATIO * max(1, size)):
        raise ValueError("file is too big when unpacked")


def _xml(raw: bytes) -> ET.Element:
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw or raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        raise ValueError("unexpected XML")
    return ET.fromstring(raw)


def _run_text(r) -> str:
    out = []
    for el in r:
        if el.tag == W + "t":
            out.append(el.text or "")
        elif el.tag == W + "tab":
            out.append("\t")
        elif el.tag in (W + "br", W + "cr"):
            out.append("\n")
    return "".join(out)


def _flag(rpr, name) -> bool:
    if rpr is None:
        return False
    el = rpr.find(W + name)
    return el is not None and el.get(W + "val", "true") not in ("0", "false", "none")


def read(raw: bytes) -> tuple[str, list, dict]:
    """→ (заголовок или '', сегменты, картинки) — как у документа .stdoc."""
    segments: list[dict] = []
    images: dict[str, bytes] = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_zip(z, len(raw))
        names = set(z.namelist())
        body = _xml(z.read("word/document.xml")).find(W + "body")
        rels, styles = {}, {}
        if "word/_rels/document.xml.rels" in names:
            for r in _xml(z.read("word/_rels/document.xml.rels")).iter(REL + "Relationship"):
                rels[r.get("Id")] = r.get("Target", "")
        if "word/styles.xml" in names:
            for st in _xml(z.read("word/styles.xml")).iter(W + "style"):
                nm = st.find(W + "name")
                styles[st.get(W + "styleId")] = (nm.get(W + "val") if nm is not None else "") or ""
        buf: list[str] = []

        def flush():
            if buf:
                segments.append({"t": "".join(buf)})
                buf.clear()

        def paragraph(p):
            ppr = p.find(W + "pPr")
            sid = ""
            if ppr is not None and ppr.find(W + "pStyle") is not None:
                sid = ppr.find(W + "pStyle").get(W + "val", "")
            name = (styles.get(sid) or sid).lower()
            m = re.search("(?:heading|заголовок)\\s*(\\d)", name)
            prefix = ""
            if m:
                prefix = "#" * max(1, min(6, int(m.group(1)))) + " "
            elif name in ("title", "название"):
                prefix = "# "
            elif ppr is not None and ppr.find(W + "numPr") is not None or "list" in name:
                prefix = "- "
            elif "quote" in name or "цитата" in name:
                prefix = "> "
            href = {id(r): rels.get(h.get(R + "id"), "") for h in p.iter(W + "hyperlink") for r in h.iter(W + "r")}
            line: list[str] = []
            for r in p.iter(W + "r"):
                for b in r.iter(A + "blip"):
                    target = rels.get(b.get(R + "embed"), "")
                    member = "word/" + target.lstrip("/").removeprefix("word/") if target else ""
                    ext = PurePosixPath(member).suffix.lower()
                    if member in names and ext in PICTURES:
                        buf.append(prefix + "".join(line))
                        line, prefix = [], ""
                        flush()
                        nm = f"images/{len(images) + 1}{'.jpg' if ext == '.jpeg' else ext}"
                        images[nm] = z.read(member)
                        segments.append({"img": nm, "w": 0})
                t = _run_text(r)
                if not t:
                    continue
                rpr = r.find(W + "rPr")
                b, i = _flag(rpr, "b"), _flag(rpr, "i")
                if (b or i) and t.strip() and not m:
                    mark = "***" if b and i else "**" if b else "*"
                    lead, core, tail = re.match(r"(\s*)(.*?)(\s*)$", t, re.S).groups()
                    t = f"{lead}{mark}{core}{mark}{tail}"
                url = href.get(id(r), "")
                if url.startswith(("http://", "https://", "mailto:")) and not re.search(r"[\s()]", url):
                    t = f"[{t}]({url})"
                line.append(t)
            txt = "".join(line)
            bm = re.match(r"\s*[•·▪◦]\s+", txt)
            if bm:                                   # маркер списка набран текстом
                prefix, txt = (prefix if prefix.startswith("-") else "- "), txt[bm.end():]
            box = re.match(r"\s*([☐☑])\s+", txt)
            if box:
                prefix, txt = "- [x] " if box.group(1) == "☑" else "- [ ] ", txt[box.end():]
            buf.append(prefix + txt + "\n")

        def table(tbl):
            rows = []
            for tr in tbl.iter(W + "tr"):
                cells = []
                for tc in tr.iter(W + "tc"):
                    text = " ".join(
                        "".join(_run_text(r) for r in p.iter(W + "r")) for p in tc.iter(W + "p"))
                    cells.append(" ".join(text.replace("|", "/").split()))
                if cells:
                    rows.append(cells)
            if not rows:
                return
            cols = max(len(r) for r in rows)
            rows = [r + [""] * (cols - len(r)) for r in rows]
            for k, r in enumerate(rows):
                buf.append("| " + " | ".join(r) + " |\n")
                if k == 0:
                    buf.append("|" + "---|" * cols + "\n")

        def walk(parent):
            for el in parent:
                if el.tag == W + "p":
                    paragraph(el)
                elif el.tag == W + "tbl":
                    # снимок внутри ячейки в таблицу Markdown не поместить: такую таблицу читаем подряд
                    if any(True for _ in el.iter(A + "blip")):
                        for p in el.iter(W + "p"):
                            paragraph(p)
                    else:
                        table(el)
                elif el.tag in (W + "sdt", W + "sdtContent", W + "smartTag", W + "ins"):
                    walk(el)

        if body is not None:
            walk(body)
        flush()
    title = ""
    if segments and "t" in segments[-1]:
        segments[-1]["t"] = segments[-1]["t"].rstrip("\n") + "\n"
    first = next((s for s in segments if "t" in s), None)
    if first is not None:
        mm = re.match(r"#\s+(.+?)\n+", first["t"])
        if mm:
            title, first["t"] = mm.group(1).strip(), first["t"][mm.end():]
    return title, segments, images
