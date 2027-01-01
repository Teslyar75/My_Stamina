"""Картинки комикса «Пилот звездолёта»: кадры вырезаются из готовых страниц, портреты — отдельные файлы (assets/comic).

Страницы рисует Grok Bot, слов на них нет: рассказ пишет программа. Места кадров — planet_frames.BOXES.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from stamina.planet_frames import BOXES, PAGE, PAGES, PER_PAGE

INK = "#15110C"
ART = Path(__file__).resolve().parents[1] / "assets" / "comic"
_PHOTOS: dict[tuple, object] = {}
_THINGS: dict[tuple, object] = {}


def _keep(store: dict, key: tuple, make, cap: int):
    """Картинка из запаса; самые давние уходят, те, что на экране, остаются."""
    photo = store.pop(key, None) or make()
    store[key] = photo
    while len(store) > cap:
        store.pop(next(iter(store)))
    return photo


def page_file(page: int) -> Path | None:
    """Страница комикса по ходу истории, с нуля."""
    path = ART / f"page_{PAGES[page]}.webp"
    return path if path.is_file() else None


@lru_cache(maxsize=4)
def _page(path: Path):
    from PIL import Image
    return Image.open(path).convert("RGB")


def _put(c, x: float, y: float, w: float, h: float, path: Path | None, box) -> tuple[float, float, float, float] | None:
    """Кусок страницы, вписанный в место; вернуть, где он лёг. None — нет файла или Pillow."""
    if path is None or w < 20 or h < 20:
        return None
    k = min(w / (box[2] - box[0]), h / (box[3] - box[1]))
    size = max(8, int((box[2] - box[0]) * k)), max(8, int((box[3] - box[1]) * k))
    key = (str(c), c.winfo_id(), path, tuple(box), size)
    try:
        from PIL import Image, ImageTk
    except ImportError:
        return None

    def make():
        img = _page(path)
        scale = img.width / PAGE[0]
        return ImageTk.PhotoImage(img.crop([round(v * scale) for v in box]).resize(size, Image.LANCZOS), master=c)
    photo = _keep(_PHOTOS, key, make, 60)
    left, top = x + (w - size[0]) / 2, y + (h - size[1]) / 2
    c.create_image(left, top, image=photo, anchor="nw")
    return left, top, left + size[0], top + size[1]


def draw_frame(c, x: float, y: float, w: float, h: float, at: int):
    """Кадр номер at (с нуля, по всей книге) крупно."""
    return _put(c, x, y, w, h, page_file(at // PER_PAGE), BOXES[at // PER_PAGE][at % PER_PAGE])


def draw_page(c, x: float, y: float, w: float, h: float, page: int):
    """Страница целиком (page — с нуля)."""
    return _put(c, x, y, w, h, page_file(page), (0, 0, *PAGE))


GLOBE = .8                      # диаметр планеты в долях картинки
STAGES = 5                      # planet_1 — мёртвая … planet_5 — живая


def globe_stage(done: int) -> int:
    """Какой стала планета после стольких сданных тем: живой — только после всех десяти."""
    return min(STAGES, 1 + (done + 2) // 3)


def draw_globe(c, x: float, y: float, r: float, done: int):
    """Планета с центром (x, y) и радиусом r. None — рисунка нет."""
    path, side = ART / f"planet_{globe_stage(done)}.webp", 2 * r / GLOBE
    return _put(c, x - side / 2, y - side / 2, side, side, path if path.is_file() else None, (0, 0, PAGE[0], PAGE[0]))


MOODS = {"good": 0, "bad": 1}   # на листе mood_<имя> слева радость, справа раздумье


def draw_face(c, who: str, x: float, y: float, side: float, mood: str = ""):
    """Портрет героя; mood — как он принял ответ."""
    half = PAGE[0] / 2
    path, box = ART / f"mood_{who}.webp", (half * MOODS.get(mood, 0), 0, half * (MOODS.get(mood, 0) + 1), half)
    if not mood or not path.is_file():
        path, box = ART / f"cast_{who}.webp", (0, 0, PAGE[0], PAGE[0])
    return _put(c, x, y, side, side, path if path.is_file() else None, box)


#: Широкие вещи занимают больше места в ширину, чем в высоту.
WIDE = ("water", "river", "lake", "sea", "island", "mountain", "valley", "hill", "wave", "road", "cloud", "rain", "snow", "wind", "fish", "duck")


@lru_cache(maxsize=None)
def _thing(name: str):
    path = ART / "things" / f"{name}.webp"
    try:
        from PIL import Image
        return Image.open(path).convert("RGBA")
    except (ImportError, OSError):
        return None


def draw_art(c, name: str, x: float, y: float, s: float, sky: bool) -> bool:
    """Вещь планеты ростом около s: (x, y) — подножие, в небе — середина. False — рисунка нет."""
    img = _thing(name)
    if img is None:
        return False
    k = min((1.9 if name in WIDE else 1.35) * s / img.width, 1.35 * s / img.height)
    step = max(1, img.width * k // 24)          # вещь растёт плавно, но размеров в запасе немного
    wide = max(4, round(img.width * k / step) * step)
    size = int(wide), max(4, round(img.height * wide / img.width))

    def make():
        from PIL import Image, ImageTk
        return ImageTk.PhotoImage(img.resize(size, Image.LANCZOS), master=c)
    c.create_image(x, y if sky else y + s * .08, image=_keep(_THINGS, (str(c), c.winfo_id(), name, size), make, 400), anchor="center" if sky else "s")
    return True
