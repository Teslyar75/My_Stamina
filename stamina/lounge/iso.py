"""Изометрическая проекция карты терраформера (2.5D).

Идея взята из прототипа «remix»: настоящий рельеф с высотами и юбками склонов,
единый порядок отрисовки (painter's algorithm по ``gx + gy``), выбор клетки
с учётом высоты и зум с якорем на видимой поверхности.

Координаты мира — клетки (центр клетки ``(gx, gy)``), высота ``elev`` — в
«слоях» gz.  Экран:

    sx = ox + (gx - gy) * hw
    sy = oy + (gx + gy) * hh - elev * elev_px

Здесь ``hw``/``hh`` — половины диагоналей ромба, ``elev_px`` — пикселей на
единицу высоты.  Камера общая с плоским видом: ``cam.cx, cam.cy`` — клетка в
центре экрана.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Protocol

from stamina.terraformer_trainer import Camera


ISO_RATIO = 0.6                 # высота ромба / ширина
BASE_TILE_W = 54.0              # ширина ромба на экране при zoom = 1
ELEV_PX = 12.0                  # пикселей на единицу высоты при zoom = 1
DIG_DROP = 0.85                 # на сколько слоёв проседает клетка за копку
EDGE_DROP = 1.6                 # толщина плиты на краю карты, в слоях
MIN_ELEV = -6.0                 # нижняя граница для стенок (страховка)

# ─── зум (совпадает с Camera) ────────────────────────────────────────────────
ZOOM_MIN = 0.5
ZOOM_MAX = 3.0
ZOOM_STEP = 1.25


class TerrainLike(Protocol):
    """Минимум, который нужен геометрии от модели карты."""

    w: int
    h: int
    dug: list[list[int]]

    def elevation_at(self, x: int, y: int) -> float: ...


@dataclass(frozen=True)
class TileMetrics:
    """Предвычисленные метрики проекции для текущего зума."""

    hw: float
    hh: float
    elev_px: float
    ox: float
    oy: float
    zoom: float = 1.0


# ─── проекция ────────────────────────────────────────────────────────────────

def tile_metrics(zoom: float, canvas_w: int, canvas_h: int, cam: Camera) -> TileMetrics:
    """Половины диагоналей ромба и экранное начало координат.

    Начало выбрано так, чтобы центр камеры ``(cam.cx, cam.cy)`` на нулевой
    высоте попал ровно в центр холста.
    """
    zoom = max(0.05, float(zoom))
    hw = BASE_TILE_W * 0.5 * zoom
    hh = BASE_TILE_W * ISO_RATIO * 0.5 * zoom
    ox = canvas_w / 2.0 - (cam.cx - cam.cy) * hw
    oy = canvas_h / 2.0 - (cam.cx + cam.cy) * hh
    return TileMetrics(hw=hw, hh=hh, elev_px=ELEV_PX * zoom, ox=ox, oy=oy,
                       zoom=zoom)


def world_to_screen(gx: float, gy: float, elev: float, m: TileMetrics) -> tuple[float, float]:
    """Центр клетки (gx, gy) на высоте elev → пиксели экрана."""
    sx = m.ox + (gx - gy) * m.hw
    sy = m.oy + (gx + gy) * m.hh - elev * m.elev_px
    return sx, sy


def screen_to_world(sx: float, sy: float, m: TileMetrics) -> tuple[float, float]:
    """Обратная проекция на нулевую высоту (дробные координаты клетки)."""
    return screen_to_world_at_elev(sx, sy, 0.0, m)


def screen_to_world_at_elev(sx: float, sy: float, elev: float,
                            m: TileMetrics) -> tuple[float, float]:
    """Обратная проекция на плоскость заданной высоты."""
    dx = (sx - m.ox) / m.hw
    dy = (sy - m.oy + elev * m.elev_px) / m.hh
    return (dx + dy) * 0.5, (dy - dx) * 0.5


def tile_diamond(gx: int, gy: int, elev: float,
                 m: TileMetrics) -> list[tuple[float, float]]:
    """Четыре угла ромба клетки: верх, право, низ, лево."""
    cx, cy = world_to_screen(gx, gy, elev, m)
    return [
        (cx, cy - m.hh),
        (cx + m.hw, cy),
        (cx, cy + m.hh),
        (cx - m.hw, cy),
    ]


def tile_polygon(gx: int, gy: int, elev: float, m: TileMetrics) -> list[float]:
    """Ромб клетки плоским списком из 8 координат (для Canvas)."""
    return [v for p in tile_diamond(gx, gy, elev, m) for v in p]


def block_faces(cx: float, cy: float, hw: float, hh: float,
                height: float) -> tuple[list[float], list[float], list[float]]:
    """Призма: верх, юго-западная и юго-восточная стены.

    ``cx, cy`` — центр основания на экране, ``height`` — высота в пикселях.
    """
    top = [
        (cx, cy - hh - height),
        (cx + hw, cy - height),
        (cx, cy + hh - height),
        (cx - hw, cy - height),
    ]
    sw = [
        (cx - hw, cy - height),
        (cx, cy + hh - height),
        (cx, cy + hh),
        (cx - hw, cy),
    ]
    se = [
        (cx, cy + hh - height),
        (cx + hw, cy - height),
        (cx + hw, cy),
        (cx, cy + hh),
    ]
    return ([v for p in top for v in p],
            [v for p in sw for v in p],
            [v for p in se for v in p])


def wall_faces(gx: int, gy: int, elev: float, drop: float,
               m: TileMetrics) -> tuple[list[float], list[float]]:
    """Две видимые стены столбика: слева-снизу и справа-снизу."""
    cx, cy = world_to_screen(gx, gy, elev, m)
    hw, hh = m.hw, m.hh
    dy = drop * m.elev_px
    sw = [
        cx - hw, cy,
        cx, cy + hh,
        cx, cy + hh + dy,
        cx - hw, cy + dy,
    ]
    se = [
        cx, cy + hh,
        cx + hw, cy,
        cx + hw, cy + dy,
        cx, cy + hh + dy,
    ]
    return sw, se


# ─── высота поверхности ──────────────────────────────────────────────────────

def surface_elev(model: TerrainLike, x: int, y: int) -> float:
    """Высота видимой поверхности клетки: рельеф минус выкопанные слои."""
    if not (0 <= x < model.w and 0 <= y < model.h):
        return 0.0
    return model.elevation_at(x, y) - DIG_DROP * model.dug[y][x]


def wall_drop(model: TerrainLike, x: int, y: int) -> float:
    """Насколько пикселей тянется стена вниз до переднего соседа.

    Видимые стены — южная и восточная.  Передние соседи рисуются позже и сами
    закрывают низ стены, поэтому тянуть её до «дна мира» не нужно.
    """
    top = surface_elev(model, x, y)
    front: list[float] = []
    for nx, ny in ((x, y + 1), (x + 1, y)):
        if 0 <= nx < model.w and 0 <= ny < model.h:
            front.append(surface_elev(model, nx, ny))
    bottom = min(front) if front else top - EDGE_DROP
    return max(0.0, top - bottom)


def visible_cell_bounds(m: TileMetrics, w: int, h: int, canvas_w: int, canvas_h: int,
                        margin: int = 2) -> tuple[int, int, int, int]:
    """Клетки, пересекающие экран: (min_gx, min_gy, max_gx, max_gy)."""
    corners = [
        screen_to_world(0, 0, m),
        screen_to_world(canvas_w, 0, m),
        screen_to_world(0, canvas_h, m),
        screen_to_world(canvas_w, canvas_h, m),
    ]
    # высокие клетки рисуются выше своей клетки — берём запас по высоте
    pad = margin + 3
    gxs = [c[0] for c in corners]
    gys = [c[1] for c in corners]
    min_gx = max(0, math.floor(min(gxs)) - pad)
    max_gx = min(w - 1, math.ceil(max(gxs)) + pad)
    min_gy = max(0, math.floor(min(gys)) - pad)
    max_gy = min(h - 1, math.ceil(max(gys)) + pad)
    return min_gx, min_gy, max_gx, max_gy


# ─── выбор клетки ────────────────────────────────────────────────────────────

def point_in_polygon(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
    """Точка внутри выпуклого/вогнутого многоугольника (ray casting)."""
    inside = False
    n = len(poly)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > py) != (yj > py):
            x_cross = (xj - xi) * (py - yi) / ((yj - yi) or 1e-12) + xi
            if px < x_cross:
                inside = not inside
        j = i
    return inside


def _point_in_quad(px: float, py: float, quad: list[float]) -> bool:
    """Быстрая проверка четырёхугольника из 8 координат."""
    pts = [(quad[i], quad[i + 1]) for i in range(0, 8, 2)]
    return point_in_polygon(px, py, pts)


def pick_surface(sx: float, sy: float, m: TileMetrics,
                 model: TerrainLike, radius: int = 5
                 ) -> Optional[tuple[int, int, float]]:
    """Клетка и высота видимой поверхности под курсором.

    Перебираем кандидатов в обратном порядке отрисовки (сначала ближние:
    больше ``gx + gy``), поэтому попадание совпадает с тем, что нарисовано
    поверх.  Высота учитывается: ромб высокого холма стоит на экране выше.
    """
    gx_f, gy_f = screen_to_world(sx, sy, m)
    cx, cy = int(math.floor(gx_f)), int(math.floor(gy_f))
    candidates: list[tuple[int, int]] = []
    for gy in range(max(0, cy - radius), min(model.h, cy + radius + 1)):
        for gx in range(max(0, cx - radius), min(model.w, cx + radius + 1)):
            candidates.append((gx, gy))
    candidates.sort(key=lambda c: (c[0] + c[1], c[0]), reverse=True)

    for gx, gy in candidates:
        elev = surface_elev(model, gx, gy)
        if point_in_polygon(sx, sy, tile_diamond(gx, gy, elev, m)):
            return gx, gy, elev
    return None


def pick_cell(sx: float, sy: float, m: TileMetrics,
              model: TerrainLike) -> Optional[tuple[int, int]]:
    """Как pick_surface, но без высоты — для кликов и выделения."""
    hit = pick_surface(sx, sy, m, model)
    if hit is None:
        return None
    return hit[0], hit[1]


# ─── глубина и камера ────────────────────────────────────────────────────────

def depth_key(gx: float, gy: float, layer: int = 0,
              sub: float = 0.0) -> tuple[float, int, float]:
    """Ключ painter's algorithm: дальние (меньше gx + gy) рисуются первыми."""
    return (gx + gy, layer, sub)


def apply_zoom(direction: int, sx: float, sy: float, canvas_w: int, canvas_h: int,
               cam: Camera, zoom: float,
               model: Optional[TerrainLike] = None) -> float:
    """Ctrl+колесо: масштаб с якорем на видимой поверхности под курсором.

    Если модель передана, точка под курсором берётся вместе с высотой —
    при зуме холм остаётся под мышью, а не «уезжает».
    """
    m = tile_metrics(zoom, canvas_w, canvas_h, cam)
    anchor_elev = 0.0
    anchor_gx, anchor_gy = screen_to_world(sx, sy, m)
    if model is not None:
        hit = pick_surface(sx, sy, m, model)
        if hit is not None:
            hx, hy, anchor_elev = hit
            anchor_gx, anchor_gy = screen_to_world_at_elev(sx, sy, anchor_elev, m)

    if direction < 0:
        zoom = min(ZOOM_MAX, zoom * ZOOM_STEP)
    elif direction > 0:
        zoom = max(ZOOM_MIN, zoom / ZOOM_STEP)

    hw = BASE_TILE_W * 0.5 * zoom
    hh = BASE_TILE_W * ISO_RATIO * 0.5 * zoom
    elev_px = ELEV_PX * zoom
    cx_minus_cy = (anchor_gx - anchor_gy) + (canvas_w / 2.0 - sx) / hw
    cx_plus_cy = (anchor_gx + anchor_gy) + (canvas_h / 2.0 - sy - anchor_elev * elev_px) / hh
    cam.cx = (cx_minus_cy + cx_plus_cy) * 0.5
    cam.cy = (cx_plus_cy - cx_minus_cy) * 0.5
    cam.follow = False
    cam._clamp()
    return zoom


def pan_by_screen(m: TileMetrics, cam: Camera, dx_px: float, dy_px: float) -> None:
    """Сдвинуть камеру так, чтобы картинка поехала за мышью на (dx, dy)."""
    dgx = (dx_px / m.hw + dy_px / m.hh) * 0.5
    dgy = (dy_px / m.hh - dx_px / m.hw) * 0.5
    cam.pan(-dgx, -dgy)


def camera_center_hint(m: TileMetrics, canvas_w: int, canvas_h: int) -> tuple[float, float]:
    """Какая клетка сейчас в центре экрана (для проверок и панорамы)."""
    return screen_to_world(canvas_w / 2.0, canvas_h / 2.0, m)
