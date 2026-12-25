"""Документ → Word и HTML — без Tk и без файлов на диске: байты на входе, байты на выходе.

Веб-бэкенд держит копию этого модуля и mdlite.py (backend/tools/sync_docs.py), поэтому документ из
программы и с сайта выгружается одинаково. Сегменты — как в .stdoc: {"t": текст} и {"img": имя, "w": ширина}.
"""
from __future__ import annotations

import base64
import html
import io
import zipfile
from xml.sax.saxutils import escape

from stamina import mdlite, scheme_core

PAGE_W, PAGE_H = 620, 880          # место для картинки на листе A4, px при 96 dpi

HTML_CSS = ("body{font-family:'Segoe UI',sans-serif;max-width:860px;margin:2em auto;padding:0 1em;"
            "line-height:1.5;color:#1d2330}"
            "h1,h2{line-height:1.25}blockquote{border-left:3px solid #aab;margin:.4em 0;padding-left:1em;color:#555}"
            "code{background:#eef;padding:0 .2em;border-radius:3px}p{margin:.25em 0}mark{background:#ffe58a}"
            "table{border-collapse:collapse;margin:.6em 0}td,th{border:1px solid #bbc;padding:.25em .6em}"
            "th{background:#eef}ul.tasks{list-style:none;padding-left:1em}"
            "nav.toc{border:1px solid #dde;padding:.4em 1em;margin-bottom:1.5em}nav.toc ul{list-style:none;padding:0}"
            "nav.toc .l2{padding-left:1.2em}img{display:block;margin:.5em 0}"
            "@media print{nav.toc{display:none}}")


def mime(name: str) -> str:
    ext = name.lower().rsplit(".", 1)[-1]
    return {"jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif", "webp": "image/webp"}.get(ext, "image/png")


def expand(segments: list, images: dict, schemes: dict) -> tuple[list, dict]:
    """Для выгрузки: макет из нескольких страниц — отдельной картинкой на каждую, иначе на листе
    ничего не прочитать. Остальное — как есть."""
    out, pics = [], dict(images)
    for s in segments:
        data = schemes.get(s.get("img")) if "img" in s else None
        if not data or data["kind"] != "site" or len(data["pages"]) < 2:
            out.append(s)
            continue
        for i, sheet in enumerate(scheme_core.sheets(data)):
            name = f"{s['img'].rsplit('.', 1)[0]}-p{i + 1}.png"
            pics[name] = scheme_core.to_png(data, sheet, 1.5)[0]
            out += [{"img": name, "w": PAGE_W}, {"t": "\n"}]
    return out, pics


def fit(w: int, h: int, w_px: int = 0) -> tuple[int, int]:
    """Размер на листе: заданная ширина, но не шире и не выше страницы."""
    k = min((w_px or w) / w, PAGE_W / w, PAGE_H / h)
    return max(1, round(w * k)), max(1, round(h * k))


def _picture(data: bytes, name: str, w_px: int) -> tuple[bytes, str, int, int]:
    """(байты, расширение, ширина, высота) для Word: WebP он не понимает, перекодируем."""
    try:
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            w, h = fit(im.width, im.height, w_px)
            if im.format in ("PNG", "JPEG", "GIF"):
                return data, {"PNG": ".png", "JPEG": ".jpg", "GIF": ".gif"}[im.format], w, h
            buf = io.BytesIO()
            im.convert("RGBA").save(buf, "PNG")
            return buf.getvalue(), ".png", w, h
    except Exception:  # noqa: BLE001 — битая картинка не должна сорвать выгрузку
        w = w_px or 400
        return data, ".jpg" if mime(name) == "image/jpeg" else ".png", w, w * 3 // 4


def html_bytes(title: str, segments: list, images: dict, schemes: dict | None = None) -> bytes:
    """Одна HTML-страница с картинками внутри."""
    segments, images = expand(segments, images, schemes or {})
    toc = True
    parts = [f"<h1>{html.escape(title)}</h1>"] if title.strip() else []
    for s in segments:
        if "t" in s:
            parts.append(mdlite.to_html(s["t"], toc=toc))
            toc = False
        elif s.get("img") in images:
            b64 = base64.b64encode(images[s["img"]]).decode("ascii")
            w = int(s.get("w") or 0)
            style = f' style="width:{w}px;max-width:100%"' if w else ' style="max-width:100%"'
            parts.append(f'<img src="data:{mime(s["img"])};base64,{b64}"{style}>')
    first = next((ln.strip() for s in segments for ln in s.get("t", "").splitlines() if ln.strip()), "")
    body = "\n".join(parts)
    return ("<!doctype html><html><head><meta charset=\"utf-8\">"
            f"<title>{html.escape(title.strip() or first[:60])}</title>"
            f"<style>{HTML_CSS}</style></head><body>{body}</body></html>").encode("utf-8")


def docx_bytes(title: str, segments: list, images: dict, schemes: dict | None = None) -> bytes:
    """Word .docx: заголовки, начертания, ссылки, списки, цитаты, таблицы, снимки."""
    segments, images = expand(segments, images, schemes or {})
    EMU = 9525
    rels, body, media, links = [], [], {}, {}

    def run(text, st=frozenset()):
        rpr = ""
        if "code" in st:
            rpr += '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>'
        if "b" in st:
            rpr += "<w:b/>"
        if "i" in st:
            rpr += "<w:i/>"
        if "link" in st:
            rpr += '<w:color w:val="1F5FBF"/>'
        if "hl" in st:
            rpr += '<w:highlight w:val="yellow"/>'
        if "u" in st or "link" in st:
            rpr += '<w:u w:val="single"/>'
        if "code" in st:
            rpr += '<w:shd w:val="clear" w:color="auto" w:fill="EEEEEE"/>'
        rpr = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
        return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'

    def runs(rs):
        out = []
        for t, st, url in rs:
            r = run(t, st)
            if url and mdlite.safe_url(url) and not url.startswith("#"):
                if url not in links:
                    links[url] = f"rIdLink{len(links) + 1}"
                    rels.append(f'<Relationship Id="{links[url]}" Type="http://schemas.openxmlformats.org/officeDocument/'
                                f'2006/relationships/hyperlink" Target="{html.escape(url, quote=True)}" TargetMode="External"/>')
                r = f'<w:hyperlink r:id="{links[url]}">{r}</w:hyperlink>'
            out.append(r)
        return "".join(out)

    def para(kind, rs):
        style = {"h1": "Heading1", "h2": "Heading2", "quote": "Quote", "li": "ListParagraph", "task": "ListParagraph"}.get(kind)
        ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        return f"<w:p>{ppr}{runs(rs)}</w:p>"

    def table(rows):
        cols = max(len(r) for r in rows)
        grid = "".join(f'<w:gridCol w:w="{9600 // cols}"/>' for _ in range(cols))
        out = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>'
               + "".join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="AAB3C0"/>'
                         for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
               + f"</w:tblBorders></w:tblPr><w:tblGrid>{grid}</w:tblGrid>"]
        for i, r in enumerate(rows):
            out.append("<w:tr>")
            for c in [*r, *[""] * (cols - len(r))]:
                rs = mdlite.runs(c)
                if i == 0 and len(rows) > 1:
                    rs = [(t, st | {"b"}, u) for t, st, u in rs]
                out.append(f'<w:tc><w:tcPr><w:tcW w:w="{9600 // cols}" w:type="dxa"/></w:tcPr><w:p>{runs(rs)}</w:p></w:tc>')
            out.append("</w:tr>")
        return "".join(out) + "</w:tbl><w:p/>"

    if title.strip():
        body.append(f'<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr>{run(title.strip())}</w:p>')
    for s in segments:
        if "t" in s:
            text = s["t"][:-1] if s["t"].endswith("\n") else s["t"]
            for kind, value in mdlite.blocks(text) if text else ():
                body.append(table(value) if kind == "table" else para(kind, value))
        elif s.get("img") in images:
            n = len(media) + 1
            data, ext, w, h = _picture(images[s["img"]], s["img"], int(s.get("w") or 0))
            media[f"word/media/image{n}{ext}"] = data
            rid = f"rIdImg{n}"
            rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image{n}{ext}"/>')
            cx, cy = w * EMU, h * EMU
            body.append(
                f'<w:p><w:r><w:drawing><wp:inline><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="img{n}"/>'
                '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="img{n}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
                '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
    ns = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
          'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
          'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {ns}><w:body>'
                + "".join(body) + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="0" w:footer="0" w:gutter="0"/>'
                '</w:sectPr></w:body></w:document>')

    def st(sid, name, rpr, ppr=""):
        return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/>'
                f'<w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
              '<w:sz w:val="23"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="80" w:line="288" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
              + st("Title", "Title", '<w:b/><w:sz w:val="40"/>', '<w:spacing w:after="240"/>')
              + st("Heading1", "heading 1", '<w:b/><w:sz w:val="32"/>', '<w:keepNext/><w:spacing w:before="240" w:after="120"/><w:outlineLvl w:val="0"/>')
              + st("Heading2", "heading 2", '<w:b/><w:sz w:val="27"/>', '<w:keepNext/><w:spacing w:before="200" w:after="100"/><w:outlineLvl w:val="1"/>')
              + st("Quote", "Quote", '<w:i/><w:color w:val="555555"/>', '<w:ind w:left="567"/><w:pBdr><w:left w:val="single" w:sz="12" w:space="8" w:color="AAAAAA"/></w:pBdr>')
              + st("ListParagraph", "List Paragraph", "", '<w:ind w:left="567" w:hanging="283"/>')
              + '</w:styles>')
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Default Extension="png" ContentType="image/png"/><Default Extension="jpg" ContentType="image/jpeg"/><Default Extension="gif" ContentType="image/gif"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
          '</Types>')
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                 '</Relationships>')
    doc_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                + "".join(rels) + '</Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/_rels/document.xml.rels", doc_rels)
        for name, data in media.items():
            z.writestr(name, data)
    return buf.getvalue()
