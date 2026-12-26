"""Схемы внутри документов: файл .stdoc, выгрузка, чужие файлы, экран отсека."""
import io
import json
import os
import tempfile
import tkinter as tk
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from stamina import docs, docs_docx, docs_import, mdlite, pilots
from stamina import scheme_core as core
from stamina import scheme_templates as templates

BUILD = {t[0]: t[3] for t in templates.templates()}


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("STAMINA_PILOT_DIR", None)
        pilots.reset_root(Path(self._tmp.name))
        self.addCleanup(pilots.reset_root)
        self.dir = Path(self._tmp.name)


def made(*names, kind="text"):
    d = docs.Document("Проба", [{"t": "# Глава\nтекст\n"}] if kind == "text" else [], kind=kind)
    for n in names:
        name, w = d.add_scheme(BUILD[n]())
        d.segments += [{"img": name, "w": min(w, 560)}, {"t": "\n"}]
    return d


class FileTest(Base):
    def test_round_trip(self):
        d = made("algorithm", "shop")
        docs.save(d)
        e = docs.load(d.path)
        self.assertEqual(e.schemes, d.schemes)
        self.assertEqual(e.images, d.images)
        self.assertEqual([s.get("img") for s in e.segments], [s.get("img") for s in d.segments])

    def test_kind_and_search_in_list(self):
        docs.save(made("service", kind="flow"))
        it = docs.list_docs()[0]
        self.assertEqual((it["kind"], it["broken"]), ("flow", False))
        self.assertEqual(len(docs.filter_items([it], "запрос верный")), 1)

    def test_old_program_sees_a_picture(self):
        """Прежняя версия читает только t и img: сегмент схемы остаётся обычной картинкой."""
        d = made("algorithm")
        docs.save(d)
        with zipfile.ZipFile(d.path) as z:
            seg = json.loads(z.read("document.json"))["segments"][1]
            self.assertTrue(z.read(seg["img"]).startswith(b"\x89PNG"))
        self.assertEqual(seg["scheme"], "schemes/1.json")

    def test_old_document_is_untouched(self):
        p = docs.docs_dir() / "old.stdoc"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("document.json", json.dumps({"format": 2, "title": "Старый", "segments": [{"t": "a"}, {"img": "images/1.png", "w": 9}]}))
            z.writestr("images/1.png", b"\x89PNG1")
        d = docs.load(p)
        self.assertEqual((d.kind, d.schemes, d.images), ("text", {}, {"images/1.png": b"\x89PNG1"}))
        docs.save(d)
        with zipfile.ZipFile(p) as z:
            meta = json.loads(z.read("document.json"))
        self.assertEqual(meta["segments"], [{"t": "a"}, {"img": "images/1.png", "w": 9}])
        self.assertNotIn("kind", meta)

    def test_stale_picture_is_redrawn_on_load(self):
        d = made("algorithm")
        name = next(iter(d.schemes))
        old = d.images[name]
        d.schemes[name]["nodes"][0]["text"] = "Другое"
        d.stale.add(name)
        docs.save(d)
        e = docs.load(d.path)
        self.assertNotEqual(e.images[name], old)
        self.assertEqual(e.stale, set())

    def test_broken_source_leaves_the_picture(self):
        d = made("algorithm", kind="flow")
        docs.save(d)
        with zipfile.ZipFile(d.path) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        parts["schemes/1.json"] = b'{"kind":"flow","nodes":[{"id":"<x>","shape":"step"}]}'
        with zipfile.ZipFile(d.path, "w") as z:
            for n, raw in parts.items():
                z.writestr(n, raw)
        e = docs.load(d.path)
        self.assertEqual((e.schemes, e.kind, len(e.images)), ({}, "text", 1))

    def test_zip_bomb_is_refused(self):
        p = docs.docs_dir() / "bomb.stdoc"
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("document.json", "{}")
            z.writestr("images/1.png", b"\0" * (docs_docx.MAX_UNPACKED + 1))
        with self.assertRaises(ValueError):
            docs.load(p)

    def test_versions_keep_the_scheme(self):
        d = made("algorithm", kind="flow")
        docs.save(d)
        docs.snapshot(d.path, force=True)
        d.schemes = {k: BUILD["service"]() for k in d.schemes}
        docs.save(d)
        old = docs.load(docs.list_versions(d.path)[0]["path"])
        self.assertEqual(next(iter(old.schemes.values())), BUILD["algorithm"]())
        self.assertEqual(old.kind, "flow")


class ExportTest(Base):
    TABLE = "до\n| Что | **Сколько** |\n|---|---|\n| a | 1 |\nпосле [тут](https://a.b) [нет](javascript:alert(1))\n- [x] готово\n"

    def test_every_format(self):
        d = made("algorithm", "shop")
        d.segments.append({"t": self.TABLE})
        docs.export_docx(d, self.dir / "a.docx")
        docs.export_html(d, self.dir / "a.html")
        docs.export_md(d, self.dir / "a.md")
        docs.export_pdf(d, self.dir / "a.pdf")
        page = (self.dir / "a.html").read_text(encoding="utf-8")
        self.assertEqual(page.count("<img "), 1 + 3)            # схема и три страницы макета
        self.assertNotIn("javascript:", page)
        self.assertGreater((self.dir / "a.pdf").stat().st_size, 20_000)
        with zipfile.ZipFile(self.dir / "a.docx") as z:
            self.assertEqual(sum(n.startswith("word/media/") for n in z.namelist()), 4)
            self.assertIn("<w:tbl>", z.read("word/document.xml").decode())
            self.assertNotIn("javascript", z.read("word/_rels/document.xml.rels").decode())

    def test_docx_comes_back(self):
        d = docs.Document("Имя", [{"t": self.TABLE}])
        docs.export_docx(d, self.dir / "a.docx")
        e = docs_import.import_docx(self.dir / "a.docx")
        self.assertEqual(e.title, "Имя")
        self.assertIn("| Что | Сколько |\n|---|---|\n| a | 1 |\n", e.text)
        self.assertIn("[тут](https://a.b)", e.text)
        self.assertIn("- [x] готово", e.text)

    def test_docx_with_entities_is_refused(self):
        p = self.dir / "x.docx"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("word/document.xml", '<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>')
        with self.assertRaises(ValueError):
            docs_import.import_docx(p)

    def test_safe_url(self):
        for ok in ("https://a.b/c?d=e:f", "mailto:a@b.c", "#h", "page.html", "/x"):
            self.assertTrue(mdlite.safe_url(ok), ok)
        for bad in ("javascript:alert(1)", "JaVaScript:1", "java\tscript:1", " data:text/html,x", "vbscript:x", "file:///c:/x"):
            self.assertFalse(mdlite.safe_url(bad), bad)


class ScreenTest(Base):
    def setUp(self):
        super().setUp()
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("нет дисплея")
        self.addCleanup(self.root.destroy)
        self.root.geometry("1200x760+20+20")
        from stamina.docs_screen import DocsScreen
        self.scr = DocsScreen(self.root, mock.Mock(store=None))
        self.scr.pack(fill=tk.BOTH, expand=True)
        self.root.update()

    def key(self, w, sym, code=0, state=0):
        return w._key(type("E", (), {"keysym": sym, "keycode": code, "state": state, "char": ""})())

    def test_insert_edit_and_return(self):
        s = self.scr
        s.new_doc()
        s.text.insert("1.0", "текст\n")
        s.insert_scheme(core.empty("flow"))
        self.root.update()
        v = s._scheme["view"]
        name = s._scheme["name"]
        v.add("step", 0, 0)
        v.box.insert("1.0", "Первый")
        self.assertTrue(s.close_scheme())                  # надпись не дописана, но не теряется
        self.assertEqual(s.doc.schemes[name]["nodes"][0]["text"], "Первый")
        self.assertIn("текст", s.text.get("1.0", "end"))
        s.save_now()
        self.assertEqual(docs.load(s.doc.path).schemes[name]["nodes"][0]["text"], "Первый")

    def test_alone_document_opens_in_editor_and_switches(self):
        s = self.scr
        s.new_scheme(BUILD["algorithm"](), "Вход")
        path = s.doc.path
        s._scheme["view"].model.set_text("n1", "Старт")
        s._scheme["view"].changed()
        s.new_doc()
        self.assertIsNone(s._scheme)
        self.assertEqual(docs.load(path).schemes["images/1.png"]["nodes"][0]["text"], "Старт")
        s._pick_index(0)
        self.assertEqual(s._scheme["alone"], True)
        self.assertFalse(s.handle_back())
        self.assertIn("◇ Вход", s.listbox.get(0))

    def test_keyboard_only(self):
        self.scr.new_scheme(core.empty("flow"), "Клавиши")
        self.root.update()
        v = self.scr._scheme["view"]
        self.assertEqual(self.key(v, "2", 50), "break")
        v.box.insert("1.0", "А")
        v._commit()
        self.assertEqual(self.key(v, "n", 78), "break")
        v.box.insert("1.0", "Б")
        v._commit()
        self.assertEqual([n["text"] for n in v.model.nodes], ["А", "Б"])
        self.assertEqual(len(v.model.edges), 1)
        y = v.model.nodes[1]["y"]
        self.key(v, "Down")
        self.assertEqual(v.model.nodes[1]["y"], y + 10)
        self.key(v, "c", 67)
        self.key(v, "Tab", state=1)                         # назад, к первой фигуре
        self.key(v, "Return")
        self.assertEqual({(e["from"], e["to"]) for e in v.model.edges}, {("n1", "n2"), ("n2", "n1")})
        self.key(v, "z", 90, 4)
        self.assertEqual(len(v.model.edges), 1)
        self.key(v, "a", 65, 4)
        self.key(v, "Delete")
        self.assertEqual(v.model.nodes, [])
        self.assertIsNone(self.key(v, "Escape"))            # пустой холст: Esc — программе

    def test_drag_moves_and_arrow_follows(self):
        self.scr.new_scheme(BUILD["algorithm"](), "Мышь")
        self.root.update()
        v = self.scr._scheme["view"]
        v.fit()
        n = v.model.nodes[1]
        x, y = map(round, v.p.at(n["x"] + 12, n["y"] + 8))
        was = n["x"]
        d = round(100 * v.p.k)
        ev = lambda dx=0: type("E", (), {"x": x + dx, "y": y, "state": 0})()   # noqa: E731
        v._press(ev())
        v._motion(ev(d))
        v._release(ev(d))
        self.assertAlmostEqual(n["x"], was + 100, delta=10)
        self.assertEqual(self.scr.doc.schemes["images/1.png"]["nodes"][1]["x"], n["x"])

    def test_site_answers_before_first_draw(self):
        """До первой раскладки рисунка ещё нет, но блоки уже можно выбирать (на CI это падало)."""
        self.scr.new_scheme(BUILD["shop"](), "Магазин")
        v = self.scr._scheme["view"]
        block = v.model.here["blocks"][2]
        v.select(block["id"])
        self.assertEqual(v.model.current["id"], block["id"])
        self.assertEqual(v.place_of(block["id"])["id"], block["id"])

    def test_site_fields_and_play(self):
        self.scr.new_scheme(BUILD["shop"](), "Магазин")
        self.root.update()
        v = self.scr._scheme["view"]
        v.select(v.scene["blocks"][2]["id"])
        v._fields["title"].insert(0, "Наши ")
        v.flush()
        self.assertEqual(v.model.current["title"], "Наши Товары")
        v.set_link(0, "cart")
        self.assertEqual(v.model.current["items"][0]["to"], "cart")
        v.delete_item(1)
        self.assertEqual(len(v.model.current["items"]), 5)
        v.toggle_play()
        v.open_page(next(h["to"] for h in v.scene["hits"]))
        self.assertTrue(v.model.page)
        v.toggle_phone()
        self.assertEqual(v.scene["w"], core.PHONE)

    def test_export_menu_files(self):
        self.scr.new_scheme(BUILD["card"](), "Визитка")
        data = self.scr._scheme["view"].model.data
        with mock.patch("tkinter.filedialog.asksaveasfilename") as ask, mock.patch("stamina.shots.open_file"):
            for kind, head in (("png", b"\x89PNG"), ("svg", b"<svg"), ("zip", b"PK")):
                ask.return_value = str(self.dir / f"x.{kind}")
                self.scr.export_scheme(kind, data)
                self.assertTrue((self.dir / f"x.{kind}").read_bytes().startswith(head))


class LimitsTest(unittest.TestCase):
    def test_big_photo_document_is_not_a_bomb(self):
        """Много снимков: распаковано много, но архив такой же большой — открываем."""
        class Z:
            def infolist(self):
                return [type("I", (), {"file_size": docs_docx.MAX_UNPACKED})() for _ in range(3)]
        docs_docx.check_zip(Z(), 3 * docs_docx.MAX_UNPACKED)
        with self.assertRaises(ValueError):
            docs_docx.check_zip(Z(), 1000)

    def test_webp_goes_to_word_as_png(self):
        from PIL import Image
        from stamina import docs_export
        buf = io.BytesIO()
        Image.new("RGB", (30, 20), "red").save(buf, "WEBP")
        raw = docs_export.docx_bytes("", [{"img": "images/1.webp", "w": 0}], {"images/1.webp": buf.getvalue()})
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertIn("word/media/image1.png", z.namelist())


if __name__ == "__main__":
    unittest.main()
