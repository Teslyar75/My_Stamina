"""Свои фотографии в слайдшоу: копия, список, порядок показа."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from stamina.idle import mine

try:
    from PIL import Image
except ImportError:
    Image = None


@unittest.skipIf(Image is None, "нужен Pillow")
class MineTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        p = mock.patch.object(mine, "folder", lambda: self.root / "slides")
        p.start()
        self.addCleanup(p.stop)

    def photo(self, name="a.jpg", size=(400, 300), color="#336699", **kw):
        f = self.root / name
        Image.new("RGB", size, color).save(f, **kw)
        return f

    def add(self, *names):
        for n, name in enumerate(names):
            self.assertTrue(mine.add(mine.prepare(self.photo(name, color=(n * 40, 9, 9)), mine.folder())))
        return [i["id"] for i in mine.load()]

    def test_copy_is_small_rotated_and_without_exif(self):
        ex = Image.Exif()
        ex[0x0112] = 6                       # снято боком
        ex[0x010F] = "SecretCamera"
        src = self.photo("big.jpg", (4000, 2000), exif=ex)
        before = src.read_bytes()
        it = mine.prepare(src, mine.folder())
        with Image.open(it["path"]) as im:
            self.assertEqual(im.size, (mine.SIDE // 2, mine.SIDE))
            self.assertEqual(len(im.getexif()), 0)
        self.assertNotIn(b"SecretCamera", Path(it["path"]).read_bytes())
        self.assertEqual(src.read_bytes(), before)

    def test_list_edit(self):
        a, b, c = self.add("a.jpg", "b.jpg", "c.jpg")
        self.assertFalse(mine.add(mine.prepare(self.root / "a.jpg", mine.folder())))
        mine.move(c, -1)
        mine.move(a, -1)                     # выше первого — без изменений
        self.assertEqual([i["id"] for i in mine.load()], [a, c, b])
        mine.update(c, name="  Море   летом ", on=False)
        self.assertEqual(mine.load()[1]["name"], "Море летом")
        self.assertEqual([s["title"] for s in mine.slides()], ["a", "b"])
        mine.remove(a)
        self.assertEqual([i["id"] for i in mine.load()], [c, b])
        self.assertFalse((mine.folder() / f"{a}.jpg").exists())
        self.assertTrue((self.root / "a.jpg").exists())

    def test_bad_file_and_broken_list(self):
        (self.root / "x.jpg").write_text("это не картинка", encoding="utf-8")
        with self.assertRaises(Exception):
            mine.prepare(self.root / "x.jpg", mine.folder())
        (mine.folder() / "slides.json").write_text("{", encoding="utf-8")
        self.assertEqual(mine.load(), [])

    def test_portrait_is_shown_whole(self):
        out = mine.fit_whole(Image.new("RGB", (600, 1200), "red"), 1600, 900)
        self.assertEqual(out.size, (1600, 900))
        for size in ((1500, 1000), (800, 600)):          # обычный снимок — на весь экран
            self.assertIsNone(mine.fit_whole(Image.new("RGB", size), 1366, 768))


class DeckTest(unittest.TestCase):
    def test_own_in_order_and_mixed(self):
        own = [{"path": str(n), "topic": ""} for n in range(3)]
        d = mine.Deck(own)
        self.assertEqual([d.next()["path"] for _ in range(4)], ["0", "1", "2", "0"])
        d = mine.Deck(own)
        d.add([{"path": "s1", "topic": "x"}, {"path": "s2", "topic": "y"}])
        got = [d.next()["path"] for _ in range(6)]
        self.assertEqual(got[::2], ["0", "1", "2"])
        self.assertTrue(all(p.startswith("s") for p in got[1::2]))
        self.assertIsNone(mine.Deck([]).next())

    def test_mode(self):
        self.assertEqual(mine.mode_of({}), "mix")
        self.assertEqual(mine.mode_of({"idle_photos": "??"}), "mix")
        self.assertEqual(mine.mode_of({"idle_photos": "mine"}), "mine")


if __name__ == "__main__":
    unittest.main()
