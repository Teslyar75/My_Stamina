"""Учебная копия проигрывателя для «Мастерской» из исходников My_Lab_Star_GO/mobile.

    python tools/build_player_project.py D:/My_Lab_Star_GO/mobile

Код копируется один в один, кроме того, что ученику не отдаём: общий ключ Jamendo, наши идентификаторы
приложения, картинки (вместо них — простые рисунки тех же имён) и названия чужих марок.
После запуска: python -m pytest tests/test_player_project.py
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "stamina" / "lounge" / "courses" / "projects" / "player" / "files"
TOP = ("package.json", "app.json", "app.config.js", "babel.config.js", "tsconfig.json", ".gitignore", ".env.example")
NAMES = {"Классический Spotify": "Классический зелёный", "Железный трон": "Старый замок",
         "Ночной паутинщик": "Ночной город"}


def text_of(rel: str, s: str) -> str:
    if rel == "src/api/jamendoKey.ts":
        s = re.sub(r'(EXPO_PUBLIC_JAMENDO_CLIENT_ID \?\? )"[^"]*"', r'\1""', s)
        s = s.replace("Общий ключ — запасной; сборка с пустым EXPO_PUBLIC_JAMENDO_CLIENT_ID требует свой.",
                      "Общий ключ сборки (EXPO_PUBLIC_JAMENDO_CLIENT_ID) — запасной; без него нужен свой.")
    if rel == "tests/text.test.ts":          # в примере — выдуманный ключ
        s = re.sub(r'"  \w{4} \w{4}\\n"\), "\w{8}"', '"  a1b2 c3d4\\\\n"), "a1b2c3d4"', s)
    if not rel.startswith("src/star/"):      # имя приложения на экранах; ключи хранилища строчными не трогаем
        s = s.replace("LobStars", "Мой проигрыватель")
    if rel == "app.json":
        d = json.loads(s)
        e = d["expo"]
        e.update(name="Мой проигрыватель", slug="my-player", scheme="myplayer")
        e["ios"]["bundleIdentifier"] = e["android"]["package"] = "com.example.myplayer"
        s = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    if rel == "package.json":
        s = s.replace('"my-lab-star-mobile"', '"my-player"')
    if rel == "tests/star.test.ts":          # сверка с общей папкой нашего репозитория ученику не нужна
        s = re.sub(r'test\("общий модуль.*?\n\}\);\n', "", s, flags=re.S)
        s = s.replace('import { readdirSync, readFileSync } from "node:fs";\n', "")
    if rel.startswith("src/"):               # по имени скина подбирается и музыка: менять везде сразу
        for a, b in NAMES.items():
            s = s.replace(a, b)
    return s


def picture(path: Path, rel: str, accents: dict[str, tuple[str, str]]) -> None:
    """Простой рисунок вместо нашей картинки: переход двух цветов и круги."""
    from PIL import Image, ImageDraw
    seed = sum(map(ord, rel))
    key = next((k for k in accents if f"/{k}/" in rel or f"/{k}_" in rel), "")
    a, b = accents.get(key) or [("#1DB954", "#0B3D91"), ("#7C3AED", "#0F172A"), ("#EA580C", "#1E1B4B"),
                                ("#0891B2", "#111827")][seed % 4]
    icon = "/bundled/" not in rel
    w, h = (512, 512) if icon else (320, 320) if "/media/" in rel else (480, 270)
    ca, cb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        k = y / h
        d.line((0, y, w, y), fill=tuple(int(ca[i] * (1 - k) * 0.75 + cb[i] * k * 0.6) for i in range(3)))
    if icon:
        d.rectangle((0, 0, w, h), fill="#060913")
        d.ellipse((96, 96, 416, 416), fill="#1DB954")
        d.polygon([(216, 176), (216, 336), (344, 256)], fill="#060913")
    else:
        for n in range(4):
            r = h // 8 + (seed * (n + 3)) % (h // 4)
            x, y = (seed * (37 + 11 * n)) % w, (seed * (23 + 7 * n)) % h
            d.ellipse((x - r, y - r, x + r, y + r), outline=tuple(min(255, c + 40) for c in ca), width=3)
    if rel.endswith("favicon.png"):
        im = im.resize((64, 64))
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".png":
        im.quantize(64).save(path, optimize=True)
    else:
        im.save(path, quality=60)


def main(src: Path) -> None:
    shutil.rmtree(ROOT, ignore_errors=True)
    rows = [src / n for n in TOP] + [p for d in ("app", "src", "tests", "assets") for p in (src / d).rglob("*") if p.is_file()]
    skins = json.loads(re.search(r"PRESET_SKINS: Skin\[\] = (\[.*?\n\]);", (src / "src/data/bundledAssets.ts").read_text(
        encoding="utf-8"), re.S).group(1))
    accents = {re.search(r"/skins/(\w+)/", s["banners"]["home"]).group(1): (s["accent_color"], s["accent_secondary"])
               for s in skins if "/skins/" in s["banners"]["home"]}
    for p in rows:
        rel = p.relative_to(src).as_posix()
        out = ROOT / rel
        if p.suffix in (".png", ".jpg", ".webp"):
            picture(out, rel, accents)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text_of(rel, p.read_text(encoding="utf-8").replace("\r\n", "\n")), encoding="utf-8", newline="\n")
    key = re.search(r'CLIENT_ID \?\? "(\w+)"', (src / "src/api/jamendoKey.ts").read_text(encoding="utf-8"))
    if key and any(key[1].encode() in p.read_bytes() for p in ROOT.rglob("*") if p.is_file()):
        raise SystemExit("в учебной копии остался общий ключ Jamendo")
    print(sum(1 for p in ROOT.rglob("*") if p.is_file()), "файлов,", sum(p.stat().st_size for p in ROOT.rglob("*") if p.is_file()) // 1024, "КБ")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
