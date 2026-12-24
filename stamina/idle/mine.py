"""Свои фотографии пилота для слайдшоу простоя.

Файлы — <папка пилота>/slides/<id>.jpg (кадр) и <id>_s.jpg (миниатюра), список — slides.json:
порядок строк = порядок показа. Хранится уменьшенная копия без EXIF (в нём бывает место съёмки);
исходный файл пилота не трогаем. Веб-аналог — backend/app/api_slides.py.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

try:
    from PIL import Image, ImageFilter, ImageOps
except ImportError:  # pragma: no cover
    Image = ImageFilter = ImageOps = None

LIMIT = 200                # фотографий у пилота
SIDE = 2560                # длинная сторона копии
THUMB = (240, 135)
NAME_MAX = 80
MODES = ("skin", "mix", "mine")
EXTS = "*.jpg *.jpeg *.png *.webp *.bmp *.gif *.tif *.tiff"


def folder() -> Path:
    from stamina import storage
    return storage.DATA_DIR / "slides"


def load() -> list[dict]:
    """Список фотографий: {id, name, on, path, thumb}. Пропавшие файлы не показываем."""
    d = folder()
    try:
        rows = json.loads((d / "slides.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for r in rows if isinstance(rows, list) else []:
        pid = str(r.get("id", "")) if isinstance(r, dict) else ""
        if pid.isalnum() and (d / f"{pid}.jpg").is_file():
            out.append({"id": pid, "name": str(r.get("name", ""))[:NAME_MAX], "on": bool(r.get("on", True)),
                        "path": str(d / f"{pid}.jpg"), "thumb": str(d / f"{pid}_s.jpg")})
    return out


def save(items: list[dict]) -> None:
    d = folder()
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "slides.json.tmp"
    tmp.write_text(json.dumps([{k: i[k] for k in ("id", "name", "on")} for i in items], ensure_ascii=False, indent=1),
                   encoding="utf-8")
    os.replace(tmp, d / "slides.json")


def prepare(src: str | Path, d: Path) -> dict:
    """Копия и миниатюра одного файла (вызывать в потоке). Не картинка — исключение."""
    src = Path(src)
    pid = hashlib.sha1(src.read_bytes()).hexdigest()[:16]
    d.mkdir(parents=True, exist_ok=True)
    full, small = d / f"{pid}.jpg", d / f"{pid}_s.jpg"
    if not (full.is_file() and small.is_file()):
        with Image.open(src) as im:
            im.draft("RGB", (SIDE, SIDE))                  # JPEG читаем сразу уменьшенным
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                back = Image.new("RGBA", im.size, "#000000")
                back.alpha_composite(im)
                im = back
            im = im.convert("RGB")
        im.thumbnail((SIDE, SIDE), Image.LANCZOS)
        ImageOps.fit(im, THUMB, Image.LANCZOS).save(small, quality=82)
        part = d / f"{pid}.part"
        im.save(part, "JPEG", quality=88)
        os.replace(part, full)
    return {"id": pid, "name": src.stem[:NAME_MAX], "on": True, "path": str(full), "thumb": str(small)}


def add(item: dict) -> bool:
    """Добавить подготовленную копию в конец списка. False — такая фотография уже есть."""
    items = load()
    if any(i["id"] == item["id"] for i in items):
        return False
    save([*items, item])
    return True


def update(pid: str, **changes) -> None:
    items = load()
    for i in items:
        if i["id"] == pid:
            i.update(changes)
            i["name"] = " ".join(str(i["name"]).split())[:NAME_MAX]
    save(items)


def move(pid: str, delta: int) -> None:
    items = load()
    k = next((n for n, i in enumerate(items) if i["id"] == pid), None)
    if k is None or not 0 <= k + delta < len(items):
        return
    items.insert(k + delta, items.pop(k))
    save(items)


def remove(pid: str) -> None:
    items = load()
    if not any(i["id"] == pid for i in items):
        return
    save([i for i in items if i["id"] != pid])
    for name in (f"{pid}.jpg", f"{pid}_s.jpg"):
        try:
            (folder() / name).unlink()
        except OSError:
            pass


def slides() -> list[dict]:
    """Включённые фотографии в виде кадров слайдшоу."""
    return [{"path": i["path"], "title": i["name"], "author": "", "license": "", "source": "mine"}
            for i in load() if i["on"]]


def mode_of(settings: dict) -> str:
    m = settings.get("idle_photos", "mix")
    return m if m in MODES else "mix"


class Deck:
    """Очередь кадров: свои — по порядку списка, фото скина — из мешка; в смеси через один."""

    def __init__(self, own: list[dict], bag=None) -> None:
        self.own, self.bag = list(own), bag
        self.k = 0
        self.mine_next = True

    def add(self, items: list[dict]) -> None:
        from stamina.idle.images import ShuffleBag
        if self.bag is None:
            self.bag = ShuffleBag(items)
        else:
            self.bag.add(items)

    def next(self) -> dict | None:
        skin = self.bag is not None and bool(self.bag.items)
        if self.own and (self.mine_next or not skin):
            self.mine_next = False
            it = self.own[self.k % len(self.own)]
            self.k += 1
            return it
        self.mine_next = True
        return self.bag.next() if skin else None


def fit_whole(img, w: int, h: int):
    """Фото целиком: если обрезка по экрану съела бы почти треть кадра (портрет на
    широком экране), показываем его полностью на размытом фоне из него же."""
    img = img.convert("RGB")
    sw, sh = img.size
    cover = max(w / sw, h / sh)
    if (w * h) / (sw * cover * sh * cover) >= 0.7:
        return None
    back = ImageOps.fit(img, (max(1, w // 8), max(1, h // 8)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    back = back.resize((w, h), Image.BILINEAR).point(lambda v: int(v * 0.45))
    sc = min(w / sw, h / sh) * 0.92                       # запас на медленный «проплыв»
    img = img.resize((max(1, int(sw * sc)), max(1, int(sh * sc))), Image.BILINEAR)
    back.paste(img, ((w - img.width) // 2, (h - img.height) // 2))
    return back
