"""Геометрия 2.5D-вида терраформера: рельеф, юбки, выбор клетки, зум.

Модуль чистый (без Tk): проверяем проекцию, высоты поверхности, painter's
order и якорь зума на видимой поверхности.
"""
from __future__ import annotations

import unittest

from stamina.lounge import iso
from stamina.terraformer_trainer import Camera


class FakeTerrain:
    """Минимальная карта для геометрии: ровная по умолчанию."""

    def __init__(self, w: int = 12, h: int = 10, elev: float = 0.0) -> None:
        self.w = w
        self.h = h
        self.dug = [[0] * w for _ in range(h)]
        self.elev = [[elev] * w for _ in range(h)]

    def elevation_at(self, x: int, y: int) -> float:
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.elev[y][x]
        return 0.0


def _cam(w: int = 12, h: int = 10) -> Camera:
    cam = Camera(w, h)
    cam.cx, cam.cy = w / 2.0, h / 2.0
    cam.follow = False
    return cam


class MetricsTest(unittest.TestCase):
    def test_diamond_ratio_and_base_size(self) -> None:
        cam = _cam()
        m = iso.tile_metrics(1.0, 800, 600, cam)
        self.assertAlmostEqual(m.hw * 2.0, iso.BASE_TILE_W)
        self.assertAlmostEqual(m.hh / m.hw, iso.ISO_RATIO)
        self.assertAlmostEqual(m.elev_px, iso.ELEV_PX)

    def test_camera_center_lands_in_canvas_center(self) -> None:
        cam = _cam()
        m = iso.tile_metrics(1.0, 800, 600, cam)
        sx, sy = iso.world_to_screen(cam.cx, cam.cy, 0.0, m)
        self.assertAlmostEqual(sx, 400.0)
        self.assertAlmostEqual(sy, 300.0)

    def test_zoom_scales_everything(self) -> None:
        cam = _cam()
        m1 = iso.tile_metrics(1.0, 800, 600, cam)
        m2 = iso.tile_metrics(2.0, 800, 600, cam)
        self.assertAlmostEqual(m2.hw, m1.hw * 2.0)
        self.assertAlmostEqual(m2.hh, m1.hh * 2.0)
        self.assertAlmostEqual(m2.elev_px, m1.elev_px * 2.0)

    def test_zoom_bottom_matches_camera_constants(self) -> None:
        self.assertEqual((iso.ZOOM_MIN, iso.ZOOM_MAX, iso.ZOOM_STEP),
                         (0.5, 3.0, 1.25))


class ProjectionTest(unittest.TestCase):
    def test_round_trip_flat(self) -> None:
        m = iso.tile_metrics(1.0, 800, 600, _cam())
        for gx, gy in ((0.0, 0.0), (3.5, 2.25), (11.0, 9.0), (-2.0, 4.0)):
            sx, sy = iso.world_to_screen(gx, gy, 0.0, m)
            bx, by = iso.screen_to_world(sx, sy, m)
            self.assertAlmostEqual(bx, gx, places=6)
            self.assertAlmostEqual(by, gy, places=6)

    def test_round_trip_at_height(self) -> None:
        m = iso.tile_metrics(1.0, 800, 600, _cam())
        for elev in (-3.0, 0.5, 2.2):
            sx, sy = iso.world_to_screen(4.25, 6.75, elev, m)
            gx, gy = iso.screen_to_world_at_elev(sx, sy, elev, m)
            self.assertAlmostEqual(gx, 4.25, places=6)
            self.assertAlmostEqual(gy, 6.75, places=6)

    def test_height_lifts_cell_on_screen(self) -> None:
        m = iso.tile_metrics(1.0, 800, 600, _cam())
        _flat_x, flat_y = iso.world_to_screen(5.0, 5.0, 0.0, m)
        _hill_x, hill_y = iso.world_to_screen(5.0, 5.0, 2.0, m)
        self.assertLess(hill_y, flat_y)
        self.assertAlmostEqual(flat_y - hill_y, 2.0 * iso.ELEV_PX)

    def test_diamond_order_and_polygon(self) -> None:
        m = iso.tile_metrics(1.0, 800, 600, _cam())
        top, right, bottom, left = iso.tile_diamond(3, 4, 0.0, m)
        self.assertAlmostEqual(top[0], right[0] - m.hw)
        self.assertAlmostEqual(bottom[1], right[1] + m.hh)
        self.assertAlmostEqual(left[1], right[1])
        self.assertEqual(len(iso.tile_polygon(3, 4, 0.0, m)), 8)

    def test_visible_bounds_cover_canvas(self) -> None:
        cam = _cam(40, 30)
        for zoom in (0.5, 1.0, 2.5):
            m = iso.tile_metrics(zoom, 900, 600, cam)
            min_gx, min_gy, max_gx, max_gy = iso.visible_cell_bounds(
                m, cam.w, cam.h, 900, 600)
            self.assertGreaterEqual(min_gx, 0)
            self.assertGreaterEqual(min_gy, 0)
            self.assertLess(max_gx, cam.w)
            self.assertLess(max_gy, cam.h)
            # углы экрана (в пределах карты) попадают в прямоугольник клеток
            for sx, sy in ((0, 0), (900, 0), (0, 600), (900, 600)):
                gx, gy = iso.screen_to_world(sx, sy, m)
                gx = min(max(gx, 0.0), float(cam.w - 1))
                gy = min(max(gy, 0.0), float(cam.h - 1))
                self.assertGreaterEqual(gx, min_gx)
                self.assertLessEqual(gx, max_gx)
                self.assertGreaterEqual(gy, min_gy)
                self.assertLessEqual(gy, max_gy)


class FacesTest(unittest.TestCase):
    def test_block_faces_stack_above_base(self) -> None:
        top, sw, se = iso.block_faces(100.0, 200.0, 20.0, 10.0, 30.0)
        self.assertEqual(len(top), 8)
        self.assertEqual(len(sw), 8)
        self.assertEqual(len(se), 8)
        # верх призмы выше основания ровно на height
        self.assertAlmostEqual(top[1], 200.0 - 10.0 - 30.0)
        self.assertAlmostEqual(sw[7], 200.0)

    def test_wall_faces_hang_below_tile(self) -> None:
        m = iso.tile_metrics(1.0, 800, 600, _cam())
        sw, se = iso.wall_faces(2, 3, 1.0, 1.5, m)
        self.assertEqual(len(sw), 8)
        self.assertEqual(len(se), 8)
        cx, cy = iso.world_to_screen(2, 3, 1.0, m)
        self.assertAlmostEqual(sw[1], cy)
        self.assertAlmostEqual(sw[7], cy + 1.5 * m.elev_px)


class SurfaceTest(unittest.TestCase):
    def test_dig_lowers_surface(self) -> None:
        t = FakeTerrain()
        t.elev[4][3] = 1.30
        top = iso.surface_elev(t, 3, 4)
        t.dug[4][3] = 2
        self.assertLess(iso.surface_elev(t, 3, 4), top)
        self.assertAlmostEqual(top - iso.surface_elev(t, 3, 4),
                               2 * iso.DIG_DROP)

    def test_wall_drop_hill_and_flat(self) -> None:
        t = FakeTerrain()
        t.elev[5][5] = 2.0
        self.assertAlmostEqual(iso.wall_drop(t, 5, 5), 2.0)
        self.assertEqual(iso.wall_drop(t, 6, 5), 0.0)
        self.assertEqual(iso.wall_drop(t, 5, 6), 0.0)

    def test_map_edge_has_thickness(self) -> None:
        t = FakeTerrain()
        self.assertAlmostEqual(iso.wall_drop(t, t.w - 1, t.h - 1),
                               iso.EDGE_DROP)

    def test_out_of_range_is_zero_elevation(self) -> None:
        t = FakeTerrain()
        self.assertEqual(iso.surface_elev(t, -1, 0), 0.0)
        self.assertEqual(iso.surface_elev(t, 0, 999), 0.0)


class PickTest(unittest.TestCase):
    def setUp(self) -> None:
        self.cam = _cam()
        self.m = iso.tile_metrics(1.0, 900, 600, self.cam)

    def _center(self, x: int, y: int, elev: float = 0.0) -> tuple[float, float]:
        return iso.world_to_screen(x, y, elev, self.m)

    def test_point_in_polygon(self) -> None:
        poly = [(0, 0), (10, 5), (0, 10), (-10, 5)]
        self.assertTrue(iso.point_in_polygon(0, 5, poly))
        self.assertFalse(iso.point_in_polygon(0, 11, poly))

    def test_pick_cell_at_centers(self) -> None:
        t = FakeTerrain()
        for gx, gy in ((0, 0), (4, 5), (9, 2)):
            sx, sy = self._center(gx, gy)
            self.assertEqual(iso.pick_cell(sx, sy, self.m, t), (gx, gy))

    def test_pick_prefers_nearer_cell_on_overlap(self) -> None:
        """Передняя клетка рисуется позже — она и должна выигрывать."""
        t = FakeTerrain()
        t.elev[5][5] = 2.0          # высокий дальний холм
        self.cam.cx, self.cam.cy = 6.0, 6.0
        m = iso.tile_metrics(1.0, 900, 600, self.cam)
        # точка, где верх дальнего холма перекрывает ближнюю плоскую клетку
        sx, sy = iso.world_to_screen(5, 5, 2.0, m)
        hit = iso.pick_surface(sx, sy, m, t)
        self.assertIsNotNone(hit)
        self.assertEqual((hit[0], hit[1]), (5, 5))
        self.assertAlmostEqual(hit[2], 2.0)

    def test_pick_returns_none_outside_map(self) -> None:
        t = FakeTerrain(w=4, h=4)
        sx, sy = self._center(20, 20)
        self.assertIsNone(iso.pick_surface(sx, sy, self.m, t))

    def test_depth_key_orders_far_first(self) -> None:
        far = iso.depth_key(1, 1)
        near = iso.depth_key(2, 2)
        self.assertLess(far, near)


class ZoomTest(unittest.TestCase):
    def test_zoom_in_out_returns_to_same_anchor(self) -> None:
        cam = _cam()
        w, h = 900, 600
        m = iso.tile_metrics(1.0, w, h, cam)
        t = FakeTerrain()
        sx, sy = iso.world_to_screen(6.0, 5.0, 0.0, m)
        before = iso.screen_to_world(sx, sy, m)
        zoom = iso.apply_zoom(-1, sx, sy, w, h, cam, 1.0, t)
        self.assertGreater(zoom, 1.0)
        m2 = iso.tile_metrics(zoom, w, h, cam)
        after = iso.screen_to_world(sx, sy, m2)
        self.assertAlmostEqual(after[0], before[0], places=5)
        self.assertAlmostEqual(after[1], before[1], places=5)
        iso.apply_zoom(1, sx, sy, w, h, cam, zoom, t)
        self.assertAlmostEqual(cam.cx, 6.0, places=5)
        self.assertAlmostEqual(cam.cy, 5.0, places=5)

    def test_zoom_anchors_on_hill_surface(self) -> None:
        cam = _cam()
        w, h = 900, 600
        t = FakeTerrain()
        t.elev[5][5] = 2.0
        m = iso.tile_metrics(1.0, w, h, cam)
        sx, sy = iso.world_to_screen(5.0, 5.0, 2.0, m)
        zoom = iso.apply_zoom(-1, sx, sy, w, h, cam, 1.0, t)
        m2 = iso.tile_metrics(zoom, w, h, cam)
        ax, ay = iso.world_to_screen(5.0, 5.0, 2.0, m2)
        self.assertAlmostEqual(ax, sx, places=4)
        self.assertAlmostEqual(ay, sy, places=4)

    def test_zoom_is_clamped(self) -> None:
        cam = _cam()
        zoom = 1.0
        for _ in range(20):
            zoom = iso.apply_zoom(-1, 450, 300, 900, 600, cam, zoom)
        self.assertAlmostEqual(zoom, iso.ZOOM_MAX)
        for _ in range(30):
            zoom = iso.apply_zoom(1, 450, 300, 900, 600, cam, zoom)
        self.assertAlmostEqual(zoom, iso.ZOOM_MIN)

    def test_pan_moves_picture_with_mouse(self) -> None:
        cam = _cam()
        cam.cx, cam.cy = 6.0, 5.0
        w, h = 900, 600
        m = iso.tile_metrics(1.0, w, h, cam)
        sx, sy = iso.world_to_screen(4.0, 4.0, 0.0, m)
        iso.pan_by_screen(m, cam, 30.0, 12.0)
        m2 = iso.tile_metrics(1.0, w, h, cam)
        ax, ay = iso.world_to_screen(4.0, 4.0, 0.0, m2)
        self.assertAlmostEqual(ax, sx + 30.0, places=5)
        self.assertAlmostEqual(ay, sy + 12.0, places=5)

    def test_camera_center_hint(self) -> None:
        cam = _cam()
        m = iso.tile_metrics(1.0, 900, 600, cam)
        gx, gy = iso.camera_center_hint(m, 900, 600)
        self.assertAlmostEqual(gx, cam.cx)
        self.assertAlmostEqual(gy, cam.cy)


class TrainerIntegrationTest(unittest.TestCase):
    """Модель и рендер связаны через высоты: проверяем, что данные на месте."""

    def test_trainer_model_has_terrain(self) -> None:
        from stamina.terraformer_trainer import TrainerModel

        m = TrainerModel()
        self.assertEqual(len(m.elev), m.h)
        self.assertEqual(len(m.elev[0]), m.w)
        values = [m.elevation_at(x, y) for y in range(0, m.h, 5)
                  for x in range(0, m.w, 5)]
        self.assertTrue(all(v >= 0 for v in values))
        self.assertGreater(max(values), 0.0, "рельеф полностью плоский")

    def test_start_area_is_flat(self) -> None:
        from stamina.terraformer_trainer import TrainerModel

        m = TrainerModel()
        rx, ry = m.robot
        self.assertLess(m.elevation_at(rx, ry), 0.5)

    def test_blueprint_keeps_elevation(self) -> None:
        from stamina.terraformer_trainer import TrainerModel

        m = TrainerModel()
        m.elev[3][4] = 1.234
        data = m.to_blueprint()
        self.assertIn("elev", data)
        self.assertIn("elev_shift", data)
        back = TrainerModel.from_blueprint(data)
        self.assertAlmostEqual(back.elevation_at(4, 3), 1.234, places=2)


if __name__ == "__main__":
    unittest.main()
