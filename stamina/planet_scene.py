"""Сцена капсулы: ровная площадка на срезе планеты, озеро и каналы, которые терраформер копает по дороге.

Образец — картинки Сергея по уровням A1…C2. Рисует Pillow, без Tk; вещи и подписи кладёт экран.
"""
from __future__ import annotations

import math
import random

N = 24                          # клеток по стороне площадки
LEVELS = 6                      # слоёв в толще
HOME = (15, 8)                  # откуда терраформер начинает смену: у берега, чтобы вода пошла за ним
LAKE = (18, 7)                  # середина озера: из него вода идёт по каналам
SS = 2                          # сглаживание

#: небо сверху и у горизонта, песок вдали и вблизи, силуэты
WORLDS = {
    "desert": ("#5E86A8", "#F0D2A0", "#DDA45E", "#C98A45", "#B9814A"),
    "towers": ("#1D2B4A", "#9DB7B4", "#A79B7C", "#83775A", "#4A5D70"),
    "ocean": ("#3C8FD0", "#CDEBF2", "#3FA0C0", "#1E6F92", "#4F8E9E"),
    "jungle": ("#4E9A86", "#E2EFB8", "#8DAA58", "#647F3C", "#3F7046"),
}
SAND, CLAY, STONE, GRASS = "#D6A65A", "#8A4A28", "#4B4B52", "#6E9A3C"
WATER = "#1F6F9E"
#: Клетки под вещи: по всей площадке, чтобы машине было куда ехать.
GROUND = ((4, 4), (11, 3), (3, 12), (21, 14), (6, 19), (14, 17), (8, 9), (20, 2),
          (15, 12), (1, 8), (10, 21), (7, 14))
SKY = ((.56, .07), (.68, .06), (.78, .09), (.51, .16), (.62, .16), (.73, .17), (.84, .16), (.94, .17))      # левее — таблички


def rgb(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, k: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def _lake(x: int, y: int) -> bool:
    return math.hypot((x - LAKE[0]) / 2.7, (y - LAKE[1]) / 2.1) + .12 * math.sin(x * 2.3 + y) < 1


LAKE_CELLS = frozenset((x, y) for x in range(N) for y in range(N) if _lake(x, y))


def watered(dug: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """Каналы, до которых вода дошла из озера."""
    out: set[tuple[int, int]] = set()
    todo = list(LAKE_CELLS)
    while todo:
        x, y = todo.pop()
        for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if c in dug and c not in out:
                out.add(c)
                todo.append(c)
    return out


class Frame:
    """Геометрия сцены на холсте w×h."""

    def __init__(self, w: int, h: int) -> None:
        self.w, self.h = w, h
        self.hh = min(0.56 * h / (2 * N), 0.47 * w / N / 1.7)       # половина высоты плитки
        self.hw = min(0.47 * w / N, self.hh * 3.1)
        self.lv = self.hh * 1.7
        self.x0, self.y0 = w / 2, h * 0.215

    def at(self, x: float, y: float, level: float = LEVELS) -> tuple[float, float]:
        """Точка поверхности блока: (0, 0) — дальний угол."""
        return self.x0 + (x - y) * self.hw, self.y0 + (x + y) * self.hh + (LEVELS - level) * self.lv

    def spot(self, i: int, sky: bool) -> tuple[float, float]:
        return (SKY[i][0] * self.w, SKY[i][1] * self.h) if sky else self.at(GROUND[i][0] + .5, GROUND[i][1] + .5)

    @property
    def robot_height(self) -> float:
        return self.h * 0.155


def _background(f: Frame, world: str, night: bool):
    from PIL import Image, ImageDraw, ImageFilter
    w, h = f.w, f.h
    top, low, far, near, shape = map(rgb, WORLDS[world])
    if night:
        top, low, far, near, shape = (mix(c, (10, 16, 38), k) for c, k in ((top, .85), (low, .72), (far, .5), (near, .45), (shape, .62)))
    hy = round(h * 0.235)
    column = Image.new("RGB", (1, h))
    for y in range(h):
        column.putpixel((0, y), mix(top, low, (y / hy) ** 1.4) if y < hy else mix(far, near, (y - hy) / (h - hy)))
    img = column.resize((w, h))
    draw, rnd = ImageDraw.Draw(img), random.Random(world)
    if night:
        for _ in range(90):
            x, y, r = rnd.uniform(0, w), rnd.uniform(0, hy * .8), rnd.choice((.6, .6, 1.2))
            draw.ellipse((x - r, y - r, x + r, y + r), fill=(220, 228, 245))
    for layer in range(2):
        color = mix(low, shape, 0.4 + 0.45 * layer)
        for _ in range(8):
            x, s = rnd.uniform(0, w), rnd.uniform(.04, .1) * w
            base, tall = hy + 2 + layer * h * .012, s * rnd.uniform(.5, .95)
            if world == "desert":
                draw.polygon([(x - s, base), (x - s * .45, base - tall * .55), (x - s * .3, base - tall), (x + s * .25, base - tall * .96), (x + s * .4, base - tall * .5), (x + s, base)], fill=color)
                draw.polygon([(x, base), (x + s * .05, base - tall * .97), (x + s * .25, base - tall * .96), (x + s * .4, base - tall * .5), (x + s, base)], fill=mix(color, (60, 30, 20), .16))
            elif world == "towers":
                for k in range(4):
                    a, t = x + (k - 1.5) * s * .3, tall * rnd.uniform(.8, 1.6)
                    draw.polygon([(a - s * .1, base), (a - s * .1, base - t * .75), (a, base - t), (a + s * .1, base - t * .75), (a + s * .1, base)], fill=color)
            else:
                k = .35 if world == "ocean" else .8
                draw.pieslice((x - s, base - tall * k, x + s, base + tall * k), 180, 360, fill=color)
    waves = Image.new("L", (w, h), 0)           # рябь песка или воды
    wd = ImageDraw.Draw(waves)
    for _ in range(130):
        y = hy + (h - hy) * rnd.random() ** 1.5
        k = (y - hy) / (h - hy)
        x, s = rnd.uniform(0, w), w * (.02 + .09 * k)
        wd.arc((x - s, y, x + s, y + 4 + 26 * k), 190, 350, fill=round(34 + 30 * k), width=1 + round(2 * k))
    img.paste(Image.new("RGB", (w, h), mix(near, (0, 0, 0), .45)), (0, 0), waves.filter(ImageFilter.GaussianBlur(1)))
    return img


def _strata(level: int) -> str:
    return SAND if level > LEVELS - 1 else CLAY if level > LEVELS - 4 else STONE


def paint(w: int, h: int, world: str, spots: list[tuple[int, int]], dug: set[tuple[int, int]], life: float, mist: float,
          night: bool = False):
    """Картинка сцены. spots — клетки построек, dug — вырытые каналы: у построек и у воды растёт трава."""
    from PIL import Image, ImageDraw, ImageFilter
    f = Frame(w, h)
    img = _background(f, world, night)
    big = Frame(w * SS, h * SS)
    layer = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    draw, rnd = ImageDraw.Draw(layer), random.Random(5)
    hw, hh, lv = big.hw, big.hh, big.lv
    shade = Image.new("L", (w, h), 0)           # тень блока на песке
    a, b, c, d = f.at(0, N, 0), f.at(N, N, -1.5), f.at(N, 0, 0), f.at(0, 0, 0)
    ImageDraw.Draw(shade).polygon([(a[0] - 14, a[1]), (b[0], b[1] + 10), (c[0] + 34, c[1] + 8), d], fill=120)
    img.paste(Image.new("RGB", (w, h), (30, 18, 12)), (0, 0), shade.filter(ImageFilter.GaussianBlur(h * .02)))
    dark = (24, 15, 12)

    wet = watered(dug)
    height = {(x, y): LEVELS - (2 if (x, y) in LAKE_CELLS else (x, y) in dug) for x in range(N) for y in range(N)}
    grass_at: set[tuple[int, int]] = set()
    for cells, reach in ((spots, 2.3 + 1.6 * life), (wet, 1.9 + 1.2 * life), (LAKE_CELLS, .8 + 2 * life)):
        for cx, cy in cells:
            k = math.ceil(reach) + 1
            for x in range(max(0, cx - k), min(N, cx + k + 1)):
                for y in range(max(0, cy - k), min(N, cy + k + 1)):
                    if math.hypot(x - cx, y - cy) + .5 * math.sin(x * 2.1 + y * 1.3) + .4 * math.sin(y * 2.9) < reach:
                        grass_at.add((x, y))

    def side(p, q, level: int, tone: float, grassy: bool) -> None:
        """Грань одного уступа между верхними точками p и q."""
        base = mix(rgb(_strata(level)), dark, tone)
        draw.polygon([p, q, (q[0], q[1] + lv + 1), (p[0], p[1] + lv + 1)], fill=base)
        for _ in range(3):                      # кладка и крошка
            k, v = rnd.random(), rnd.uniform(.15, .9)
            x, y, s = p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k + lv * v, hw * rnd.uniform(.04, .12)
            draw.rectangle((x - s, y - s * .5, x + s, y + s * .5), fill=mix(base, rnd.choice((dark, (255, 225, 180))), .16))
        draw.line([(p[0], p[1] + lv), (q[0], q[1] + lv)], fill=mix(base, dark, .38), width=SS)
        if level % 2 == round(p[0] / hw) % 2:
            draw.line([p, (p[0], p[1] + lv)], fill=mix(base, dark, .3), width=SS)
        if grassy:
            fringe = [p, q]
            for k in range(6, -1, -1):
                fringe.append((p[0] + (q[0] - p[0]) * k / 6, p[1] + (q[1] - p[1]) * k / 6 + lv * (.28 if k % 2 else .55)))
            draw.polygon(fringe, fill=mix(rgb(GRASS), dark, tone))

    for s in range(2 * N - 1):
        for x in range(max(0, s - N + 1), min(N, s + 1)):
            y = s - x
            top = height[x, y]
            water = (x, y) in LAKE_CELLS or (x, y) in wet
            level = LEVELS - .55 if water else top
            grass = not water and (x, y) not in dug and (life >= 1 or (x, y) in grass_at)
            p0, p1, p2, p3 = big.at(x, y, level), big.at(x + 1, y, level), big.at(x + 1, y + 1, level), big.at(x, y + 1, level)
            for nx, ny, p, q, tone in ((x + 1, y, p2, p1, .34), (x, y + 1, p3, p2, .14)):
                low = height.get((nx, ny), 0)
                if (nx, ny) in LAKE_CELLS or (nx, ny) in wet:
                    low = LEVELS - 1
                if water and low:
                    continue                # вода под берегом, стенок не видно
                for lev in range(math.ceil(level), low, -1):
                    dy = (level - lev) * lv
                    side((p[0], p[1] + dy), (q[0], q[1] + dy), lev, tone, grass and lev == top)
            if water:
                face = rgb(WATER)
            elif (x, y) in dug:
                face = mix(rgb(CLAY), dark, .12)
            else:
                face = rgb(GRASS) if grass else mix(rgb(SAND), (255, 224, 170), .12)
            face = mix(face, dark, .035 * ((x * 7 + y * 5) % 3))
            draw.polygon([p0, p1, p2, p3], fill=face)
            for _ in range(2 if water else 4):
                u, v = rnd.random(), rnd.random()
                px, py = p0[0] + (u - v) * hw, p0[1] + (u + v) * hh
                if water:
                    draw.arc((px - hw * .4, py, px + hw * .4, py + hh * .5), 200, 340, fill=mix(face, (190, 235, 255), .4), width=SS)
                elif grass:
                    draw.line((px, py, px + rnd.uniform(-2, 2) * SS, py - hh * rnd.uniform(.3, .7)), fill=mix(face, (200, 235, 130), rnd.uniform(.1, .55)), width=SS)
                else:
                    r = hh * rnd.uniform(.05, .14)
                    draw.ellipse((px - r * 1.6, py - r, px + r * 1.6, py + r), fill=mix(face, dark, rnd.uniform(.1, .28)))
            edge = mix(face, (255, 240, 200), .25)
            if height.get((x + 1, y), 0) < top and not water:
                draw.line([p1, p2], fill=edge, width=SS)
            if height.get((x, y + 1), 0) < top and not water:
                draw.line([p3, p2], fill=edge, width=SS)
    layer = layer.resize((w, h), Image.LANCZOS)
    img.paste(layer, (0, 0), layer)
    if night:
        img = Image.blend(img, Image.new("RGB", (w, h), (14, 20, 46)), .16)
    if mist > 0.02:
        haze, hd = Image.new("L", (w, h), 0), None
        hd = ImageDraw.Draw(haze)
        for _ in range(16):
            x, y, s = rnd.uniform(0, w), rnd.uniform(h * .25, h * .85), rnd.uniform(.15, .35) * w
            hd.ellipse((x - s, y - s * .16, x + s, y + s * .16), fill=round(255 * min(1.0, mist)))
        img.paste(Image.new("RGB", (w, h), (214, 218, 224)), (0, 0), haze.filter(ImageFilter.GaussianBlur(h * .05)))
    return img


def robot_image(robot_id: str, height: int):
    """Модель из ангара нужного роста, с прозрачным фоном; None — нет Pillow."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    from stamina import terraformer_models as tm
    size = 640
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for pts, fill, outline in tm.frame_polys(robot_id, tm.DEFAULT_YAW, tm.DEFAULT_PITCH, width=size, height=size, scale=0.46):
        if len(pts) >= 6 and sum(rgb(fill)) > 30:       # чёрное пятно тени из ангара здесь не нужно
            draw.polygon(list(zip(pts[::2], pts[1::2])), fill=fill, outline=outline)
    img = img.crop(img.getbbox())
    k = height / img.height
    return img.resize((max(1, round(img.width * k)), height), Image.LANCZOS)
