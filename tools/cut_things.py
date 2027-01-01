"""Вырезать вещи планеты из листов things_1…6.png (фон #FF00FF) в прозрачные картинки assets/comic/things/<вещь>.webp.

Запускать после замены листов: python tools/cut_things.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[1] / "stamina" / "assets" / "comic"
SIDE = 320                      # больше на поле не бывает
SHEETS = (
    "tree flower grass stone mountain river road sun",
    "moon star cloud rain snow wind bird butterfly",
    "water fish lake sea island duck wave frog",
    "earth sand clay hill valley cave root seed",
    "apple lemon pear nut bush leaf berry mushroom",
    "cat dog horse cow sheep pig rabbit bear",
)


def cut(cell: Image.Image, gaps: bool = False) -> Image.Image:
    """Фон — в прозрачность, розовая кайма по краю — долой; gaps — и белые просветы тоже."""
    rgb = np.asarray(cell.convert("RGB")).astype(float)
    pink = np.clip(np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1], 0, 255) / 255
    pink[pink < .06] = 0
    a = 1 - pink
    a[a < .06] = 0
    if gaps:
        a[rgb.min(axis=2) > 225] = 0
    safe = np.maximum(a, .06)[..., None]
    clean = (rgb - (1 - a)[..., None] * np.array([255, 0, 255])) / safe
    img = Image.fromarray(np.dstack([np.clip(clean, 0, 255), a * 255]).round().astype("uint8"), "RGBA")
    img = img.crop(img.getchannel("A").point(lambda v: 255 * (v > 24)).getbbox())
    img.thumbnail((SIDE, SIDE), Image.LANCZOS)
    return img


def main() -> None:
    out = ART / "things"
    out.mkdir(exist_ok=True)
    for n, names in enumerate(SHEETS, 1):
        sheet = Image.open(ART / f"things_{n}.png")
        w, h = sheet.width // 4, sheet.height // 2
        for i, name in enumerate(names.split()):
            x, y = i % 4 * w, i // 4 * h
            cut(sheet.crop((x, y, x + w, y + h)), name == "tree").save(out / f"{name}.webp", quality=90, method=6)


if __name__ == "__main__":
    main()
