"""Экипаж: реестр, миграция, код доступа, экспорт/импорт, сводка. Всё на временной папке.

Коды доступа в тестах только случайные — фиксированных значений нет.
"""
import json
import os
import secrets
import tempfile
import time
import unittest
from pathlib import Path

from stamina import pilot_migrate, pilot_pin, pilots
from stamina.pilot_stats import pilot_stats


def rnd_code() -> str:
    n = 4 + secrets.randbelow(5)
    return "".join(str(secrets.randbelow(10)) for _ in range(n))


LEGACY = {
    "settings.json": {"sound": True, "geometry": "1200x800+10+10"},
    "stats.json": {"version": 1, "runs": [{"chars": 300, "cpm": 210.5, "acc": 97.2, "xp": 30,
                                            "ts": time.time() - 3600}],
                   "keys": {}, "missions": {"en-01": {"stars": 3}}, "xp": 404},
    "session.json": {"text": "a" * 1000, "index": 190, "typed": 200, "errors": 3, "elapsed": 61.5},
    "english.json": {"version": 1, "words": {"cat": {"known": True}, "dog": {"known": True}},
                     "cards": {"sun": {"interval": 30}}, "attempts": [
                         {"ts": time.time(), "mode": "speaking", "score": 80},
                         {"ts": time.time(), "mode": "speaking", "score": 90}],
                     "xp": {"total": 10, "by_day": {time.strftime("%Y-%m-%d"): 10}}, "achievements": {"first_step": "x"}},
}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "Stamina"
        self.root.mkdir()
        pilots.reset_root(self.root)

    def tearDown(self):
        pilots.reset_root()
        self.tmp.cleanup()

    def write_legacy(self):
        for name, data in LEGACY.items():
            (self.root / name).write_text(json.dumps(data), encoding="utf-8")
        (self.root / "cargo.txt").write_text("свой текст", encoding="utf-8")
        lib = self.root / "library" / "texts" / "t-1"
        lib.mkdir(parents=True)
        (lib / "original.txt").write_text("Original", encoding="utf-8")


class MigrationTest(Base):
    def test_fresh_install_does_nothing(self):
        self.assertEqual(pilot_migrate.migrate()["reason"], "fresh")
        self.assertIsNone(pilots.load_registry())

    def test_migration_preserves_bytes(self):
        self.write_legacy()
        before = {n: pilots.sha256_file(self.root / n) for n in list(LEGACY) + ["cargo.txt"]}
        rep = pilot_migrate.migrate()
        self.assertTrue(rep["done"])
        reg = pilots.load_registry()
        p = reg["pilots"][0]
        self.assertEqual((p["callsign"], p["name"]), ("George Orwell", "1984"))
        self.assertTrue(p["pin_setup_pending"])
        prof = pilots.profile(p["id"])
        self.assertNotIn("pin", prof)
        self.assertTrue(prof["pin_setup_pending"])
        d = pilots.pilot_dir(p["id"])
        for n, h in before.items():
            self.assertEqual(pilots.sha256_file(d / n), h, n)
            self.assertFalse((self.root / n).exists())
            self.assertTrue((self.root / (n + ".migrated")).exists())
        self.assertTrue((d / "library" / "texts" / "t-1" / "original.txt").exists())
        self.assertEqual(pilots.load_app()["geometry"], "1200x800+10+10")
        backups = list((self.root / "backups").glob("pre-pilots-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(pilots.sha256_file(backups[0] / "session.json"), before["session.json"])

    def test_idempotent(self):
        self.write_legacy()
        pilot_migrate.migrate()
        self.assertEqual(pilot_migrate.migrate()["reason"], "already")
        self.assertEqual(len(pilots.pilots()), 1)

    def test_retry_after_crash_before_commit(self):
        self.write_legacy()
        # сбой: папка пилота создана, реестр не записан
        (self.root / "pilots" / "p-half").mkdir(parents=True)
        rep = pilot_migrate.migrate()
        self.assertTrue(rep["done"])
        self.assertEqual(len(pilots.pilots()), 1)
        self.assertTrue(list((self.root / "backups").glob("incomplete-pilots-*")))

    def test_failure_leaves_data(self):
        self.write_legacy()
        orig = pilot_migrate.copy_verified
        pilot_migrate.copy_verified = lambda *a: (_ for _ in ()).throw(OSError("disk"))
        try:
            rep = pilot_migrate.migrate()
        finally:
            pilot_migrate.copy_verified = orig
        self.assertEqual(rep["reason"], "error")
        self.assertIsNone(pilots.load_registry())
        self.assertTrue((self.root / "session.json").exists())
        self.assertTrue((self.root / "pilots_error.log").exists())

    def test_late_sync(self):
        self.write_legacy()
        pilot_migrate.migrate()
        reg = pilots.load_registry()
        reg["migrated_at"] = time.time() - 100
        pilots.save_registry(reg)
        pid = reg["pilots"][0]["id"]
        os.utime(pilots.pilot_dir(pid) / "session.json", (time.time() - 200, time.time() - 200))
        (self.root / "session.json").write_text('{"text": "x", "index": 999}', encoding="utf-8")
        self.assertEqual(pilot_migrate.late_sync(), ["session.json"])
        self.assertEqual(json.loads((pilots.pilot_dir(pid) / "session.json").read_text())["index"], 999)


class RegistryTest(Base):
    def test_create_validate_activate(self):
        a = pilots.create("Комета", accent="amber")
        self.assertEqual(pilots.validate_callsign("комета"), "Позывной занят")
        self.assertTrue(pilots.validate_callsign("x"))
        self.assertTrue(pilots.validate_callsign("bad/name"))
        b = pilots.create("Vega-2")
        self.assertEqual(pilots.find("vega-2")["id"], b["id"])
        pilots.activate(a["id"])
        self.assertEqual(pilots.active_dir(), pilots.pilot_dir(a["id"]))
        self.assertNotEqual(pilots.pilot_dir(a["id"]), pilots.pilot_dir(b["id"]))

    def test_delete_rules(self):
        a = pilots.create("Alpha")
        with self.assertRaises(ValueError):
            pilots.delete(a["id"])          # последний
        b = pilots.create("Bravo")
        with self.assertRaises(ValueError):
            pilots.delete(a["id"], active=a["id"])
        dest = pilots.delete(b["id"], active=a["id"])
        self.assertTrue(dest.exists())
        self.assertIn("deleted", str(dest))
        self.assertIsNone(pilots.get(b["id"]))

    def test_export_import_roundtrip(self):
        a = pilots.create("Orion")
        d = pilots.pilot_dir(a["id"])
        (d / "stats.json").write_text(json.dumps(LEGACY["stats.json"]), encoding="utf-8")
        code = rnd_code()
        pilot_pin.set_pin(a["id"], code)
        pkg = Path(self.tmp.name) / "o.stpilot"
        pilots.export(a["id"], pkg)
        imp = pilots.import_package(pkg)
        self.assertNotEqual(imp["id"], a["id"])
        self.assertEqual(imp["callsign"], "Orion-2")
        self.assertEqual(pilots.sha256_file(pilots.pilot_dir(imp["id"]) / "stats.json"),
                         pilots.sha256_file(d / "stats.json"))
        self.assertTrue(pilot_pin.verify(imp["id"], code)[0])


class PinTest(Base):
    def test_pin_lifecycle(self):
        p = pilots.create("Lyra")
        code = rnd_code()
        pilot_pin.set_pin(p["id"], code)
        self.assertTrue(pilots.get(p["id"])["locked"])
        self.assertTrue(pilot_pin.verify(p["id"], code)[0])
        wrong = code[:-1] + str((int(code[-1]) + 1) % 10)
        ok, msg = pilot_pin.verify(p["id"], wrong)
        self.assertFalse(ok)
        self.assertIn("4", msg)
        for _ in range(4):
            pilot_pin.verify(p["id"], wrong)
        self.assertGreater(pilot_pin.lock_left(p["id"]), 0)
        self.assertFalse(pilot_pin.verify(p["id"], code)[0])      # заблокировано
        self.assertTrue(pilot_pin.verify(p["id"], code, now=time.time() + 31)[0])
        # код нигде не лежит открытым текстом
        for f in self.root.rglob("*"):
            if f.is_file():
                self.assertNotIn(f'"{code}"', f.read_text(encoding="utf-8", errors="ignore"))
        pilot_pin.clear_pin(p["id"], reason="test")
        self.assertFalse(pilots.get(p["id"])["locked"])
        self.assertTrue((self.root / "pilots_audit.log").exists())

    def test_salts_differ(self):
        code = rnd_code()
        a, b = pilot_pin.make_hash(code), pilot_pin.make_hash(code)
        self.assertNotEqual(a["salt"], b["salt"])
        self.assertNotEqual(a["hash"], b["hash"])
        self.assertEqual(a["iter"], 200_000)

    def test_code_length_and_chars(self):
        """Код доступа: 4–32 знака, цифры и буквы.

        Раньше было «только цифры, 4–8»: четыре цифры подбираются перебором,
        поэтому длину расширили и разрешили буквы. Старые цифровые коды годятся.
        """
        # прежние коды из цифр должны продолжать работать
        for old_code in ("1234", "12345678", "0000"):
            self.assertTrue(pilot_pin.valid_code(old_code), old_code)
        # буквы теперь разрешены, в том числе кириллица
        for good in ("12a4", "lodka12345", "МойКод2024", "x" * 32):
            self.assertTrue(pilot_pin.valid_code(good), good)
        # меньше 4 и больше 32 — нет
        self.assertFalse(pilot_pin.valid_code("123"))
        self.assertFalse(pilot_pin.valid_code("x" * 33))
        # пробелы и служебные символы не годятся: код вводят на любом клиенте
        for bad in ("12 34", "abc def", "код!"):
            self.assertFalse(pilot_pin.valid_code(bad), bad)
        with self.assertRaises(ValueError):
            pilot_pin.make_hash("123")

    def test_generated_code_is_strong_and_valid(self):
        """Режим «придумать код»: генерация криптостойкая и сразу годная.

        `random` предсказуем — зная прошлые значения, можно вычислить следующие.
        Поэтому генератор обязан брать `secrets`. Проверить это напрямую нельзя,
        но можно проверить следствия: код годен, содержит и буквы, и цифры,
        не содержит похожих друг на друга знаков, и не повторяется.
        """
        seen = set()
        for _ in range(50):
            code = pilot_pin.generate_code()
            self.assertTrue(pilot_pin.valid_code(code), code)
            self.assertEqual(len(code), pilot_pin.CODE_GEN_LEN)
            self.assertTrue(any(c.isdigit() for c in code), code)
            self.assertTrue(any(c.isalpha() for c in code), code)
            # 0/O, 1/l/I — код диктуют голосом и переписывают с экрана
            for bad in "0Oo1lI":
                self.assertNotIn(bad, code, code)
            self.assertNotIn(code, seen)
            seen.add(code)

    def test_generated_code_length_limits(self):
        """Длина генерации зажата в те же рамки, что и ручной ввод."""
        self.assertEqual(len(pilot_pin.generate_code(4)), pilot_pin.CODE_MIN)
        self.assertEqual(len(pilot_pin.generate_code(99)), pilot_pin.CODE_MAX)
        self.assertEqual(len(pilot_pin.generate_code(1)), pilot_pin.CODE_MIN)

    def test_generated_code_can_be_saved_and_verified(self):
        """Сгенерированный код проходит тот же путь, что и придуманный вручную."""
        code = pilot_pin.generate_code()
        rec = pilot_pin.make_hash(code)
        self.assertTrue(pilot_pin.check_hash(rec, code))
        # Последний знак сгенерированного кода сам может быть «x»:
        # тогда code[:-1] + "x" совпадает с кодом и проверка ложно зеленеет.
        wrong_last = "y" if code.endswith("x") else "x"
        self.assertFalse(pilot_pin.check_hash(rec, code[:-1] + wrong_last))

    def test_manual_and_generated_modes_are_equal(self):
        """Два режима — один код: ручной и сгенерированный проверяются одинаково.

        Разницы в хранении нет: оба идут через make_hash/check_hash. Это важно,
        иначе «свой привычный код» и «придуманный» вели бы себя по-разному.
        """
        manual = "мойКод2026"          # свой привычный: кириллица, буквы, цифры
        generated = pilot_pin.generate_code()
        for code in (manual, generated):
            rec = pilot_pin.make_hash(code)
            self.assertTrue(pilot_pin.check_hash(rec, code), code)
            self.assertFalse(pilot_pin.check_hash(rec, code + "y"), code)

    def test_cyrillic_code_roundtrip(self):
        """Код кириллицей хэшируется и проверяется (раньше падало на .encode('ascii'))."""
        code = "Кот2024"
        rec = pilot_pin.make_hash(code)
        self.assertTrue(pilot_pin.check_hash(rec, code))
        self.assertFalse(pilot_pin.check_hash(rec, "Кот2025"))


class StatsTest(Base):
    def test_summary(self):
        self.write_legacy()
        pilot_migrate.migrate()
        pid = pilots.pilots()[0]["id"]
        s = pilot_stats(pid)
        self.assertEqual(s["xp"], 404)
        self.assertEqual(s["rank"], "Мичман")
        self.assertEqual(s["best_cpm"], 210)
        self.assertEqual(s["book_pct"], 19.0)
        self.assertEqual(s["en_known"], 3)
        self.assertEqual(s["en_pron"], 85)
        self.assertGreaterEqual(s["streak"], 1)
        self.assertGreater(s["ach_done"], 0)
        w = pilot_stats(pid, "week")
        self.assertEqual(w["xp_week"], 40)

    def test_empty_pilot(self):
        p = pilots.create("Nova")
        s = pilot_stats(p["id"])
        self.assertEqual((s["xp"], s["best_cpm"], s["en_known"], s["book_pct"]), (0, 0, 0, None))
        self.assertEqual(s["rank"], "Кадет")


if __name__ == "__main__":
    unittest.main()
