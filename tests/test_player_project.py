"""«Собери свой проигрыватель»: уроки опираются на настоящий код, а проверка — на папку ученика."""
from __future__ import annotations

import re

import pytest

from stamina.lounge.courses import loader, project

FILES = project.root("player") / "files"
STEPS = [it for les in loader.lessons("player") for it in les["items"] if it["kind"] in loader.STEPS]


def step(path: str) -> dict:
    return next(it for it in STEPS if path in it.get("paths", ()))


def test_the_guide_hands_over_the_whole_application():
    given = [p for it in STEPS for ref in it["paths"] if project.split_ref(ref)[1] == "files"
             for p, _src in project.sources("player", ref)]
    real = {p.relative_to(FILES).as_posix() for p in FILES.rglob("*") if p.is_file()}
    assert set(given) == real and len(given) == len(real), "каждый файл выдан, и только один раз"


def test_every_file_written_by_hand_is_explained():
    """Строки файла, который ученик пишет сам, разобраны в теории (кроме стилей в конце)."""
    text = (loader.DIR / "player.md").read_text(encoding="utf-8")
    for it in STEPS:
        for ref in it["paths"] if it["kind"] == "file" else ():
            path, base = project.split_ref(ref)
            if base in ("stages/2", "stages/3"):
                continue                       # пробные экраны: их показывает сам шаг
            lines = project.sources("player", ref)[0][1].read_text(encoding="utf-8").splitlines()
            end = next((i for i, ln in enumerate(lines) if ln.startswith("const styles = StyleSheet")), len(lines))
            shown = set()
            for m in project._SLICE.finditer(text):
                if project.split_ref(m["path"]) == (path, base):
                    shown |= set(range(int(m["a"] or 1) - 1, int(m["b"] or len(lines))))
            lost = [i + 1 for i in range(end) if lines[i].strip() and i not in shown]
            assert not lost, f"{path}: не объяснены строки {lost[:5]}"


def test_nothing_private_is_handed_over():
    text = "\n".join(p.read_text(encoding="utf-8") for p in FILES.rglob("*") if p.suffix in (".ts", ".tsx", ".json", ".js"))
    assert re.search(r'EXPO_PUBLIC_JAMENDO_CLIENT_ID \?\? ""', text)
    assert "com.teslyar75" not in text and "Spotify" not in text


def test_written_file_is_compared_by_meaning(tmp_path):
    it = step("src/utils/text.ts")
    folder = str(tmp_path)
    assert not project.check("player", it, "")[0]
    assert "Нет файла" in project.check("player", it, folder)[1]
    code = (FILES / "src/utils/text.ts").read_text(encoding="utf-8")
    mine = tmp_path / "src/utils/text.ts"
    mine.parent.mkdir(parents=True)
    mine.write_text("// моя заметка\r\n\r\n" + code.replace("  ", "    ").replace("\n", "\r\n"), encoding="utf-8")
    assert project.check("player", it, folder)[0]
    mine.write_text(code.replace("0x10ffff", "0x1ffff"), encoding="utf-8")
    ok, why = project.check("player", it, folder)
    assert not ok and "0x1ffff" in why and "0x10ffff" in why
    mine.write_text(code[: len(code) // 2], encoding="utf-8")
    assert not project.check("player", it, folder)[0]


def test_ready_files_do_not_destroy_own_work(tmp_path):
    it = step("src/utils/theme.ts")
    own = tmp_path / "src/utils/theme.ts"
    own.parent.mkdir(parents=True)
    own.write_text("export const MINE = 1;\n", encoding="utf-8")
    assert len(project.deliver("player", it, str(tmp_path))) == 2
    assert (own.parent / "theme.ts.мой").read_text(encoding="utf-8") == "export const MINE = 1;\n"
    assert project.check("player", it, str(tmp_path))[0]
    assert project.deliver("player", it, str(tmp_path)) == [], "второй раз писать нечего"
    with pytest.raises(FileNotFoundError):
        project.deliver("player", it, str(tmp_path / "нет"))


def test_own_settings_may_differ(tmp_path):
    (tmp_path / "app.json").write_text('{"expo": {"name": "Моё"}}', encoding="utf-8")
    assert project.check("player", step("app.json"), str(tmp_path))[0]


def test_temporary_screen_must_go(tmp_path):
    it = next(i for i in STEPS if i["gone"])
    (tmp_path / "app").mkdir()
    (tmp_path / "app/index.tsx").write_text("x", encoding="utf-8")
    assert not project.check("player", it, str(tmp_path))[0]
    (tmp_path / "app/index.tsx").unlink()
    assert project.check("player", it, str(tmp_path))[0]


def test_program_checks_only_with_known_commands():
    assert {it["auto"].split()[0] for it in STEPS if it["auto"]} <= {"node", "npx"}


def test_window_goes_through_a_file_step(tmp_path, monkeypatch):
    import time
    import tkinter as tk
    from stamina.lounge import store
    from stamina.lounge.project_game import PlayerProject
    data: dict = {}
    monkeypatch.setattr(store, "load", lambda: data)
    monkeypatch.setattr(store, "save", lambda d: data.update(d))
    root = tk.Tk()
    try:
        game = PlayerProject(root, on_back=lambda: None, app=None)
        game.pack()
        les = next(i for i, x in enumerate(game.lessons) if x["id"] == "theme")
        game.open_lesson(les)
        game.open_step(1)
        assert game.item["kind"] == "take" and len(game.files) == 2
        game.set_folder(str(tmp_path))
        game.give()
        end = time.time() + 5
        while game.busy and time.time() < end:
            root.update()
            time.sleep(0.01)
        assert game.item["id"] in data["courses"]["player"]["items"] and (tmp_path / "src/utils/theme.ts").is_file()
        assert data["courses"]["player"]["items"][game.item["id"]]["done"] and not game._due()
        game.next_step()
        assert game.item["kind"] == "file" and "useSkinStore" in game.sample.get("1.0", "end")
    finally:
        root.destroy()
