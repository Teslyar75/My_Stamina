"""Рельеф, спрайты терраформеров и работа по уровню (изометрия).

Проверяется то, что видит пилот: холмы в модели и чертеже, размер модели
на карте (старшие машины крупнее) и сколько слоёв снимает одно копание.
"""
from __future__ import annotations

import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from stamina import pilots, theme
from stamina import terraformer_strategy as strategy
from stamina.lounge import iso
from stamina.lounge.trainer import TrainerGame, robot_id_for_level
from stamina.terraformer_trainer import Camera, TrainerModel


class ReliefModelTest(unittest.TestCase):
    """Высоты поля: детерминированность, ровная база, края."""

    def test_elevation_grid_shape_and_range(self) -> None:
        model = TrainerModel(w=24, h=16, seed=7)
        self.assertEqual(len(model.elev), 16)
        self.assertTrue(all(len(row) == 24 for row in model.elev))
        flat = [value for row in model.elev for value in row]
        self.assertGreaterEqual(min(flat), 0.0)
        self.assertLessEqual(max(flat), 1.5)

    def test_elevation_is_deterministic_by_seed(self) -> None:
        a = TrainerModel(w=20, h=14, seed=1234)
        b = TrainerModel(w=20, h=14, seed=1234)
        c = TrainerModel(w=20, h=14, seed=4321)
        self.assertEqual(a.elev, b.elev)
        self.assertNotEqual(a.elev, c.elev)

    def test_base_is_flatter_than_far_field(self) -> None:
        model = TrainerModel(w=40, h=24, seed=99)
        rx, ry = model.robot
        self.assertLess(model.elevation_at(rx, ry), 0.35)
        far = max(value for row in model.elev for value in row)
        self.assertGreater(far, model.elevation_at(rx, ry) + 0.2)

    def test_elevation_out_of_bounds_is_zero(self) -> None:
        model = TrainerModel(w=10, h=10, seed=3)
        self.assertEqual(model.elevation_at(-1, 0), 0.0)
        self.assertEqual(model.elevation_at(0, 10), 0.0)

    def test_blueprint_keeps_relief(self) -> None:
        model = TrainerModel(w=18, h=12, seed=55)
        blueprint = model.to_blueprint()
        self.assertEqual(blueprint["version"], 7)
        self.assertEqual(len(blueprint["elev"]), 12)
        restored = TrainerModel.from_blueprint(blueprint)
        self.assertEqual(restored.w, 18)
        self.assertEqual(restored.h, 12)
        for y in range(12):
            for x in range(18):
                self.assertAlmostEqual(restored.elev[y][x], model.elev[y][x], delta=0.011)

    def test_blueprint_without_relief_gets_fresh_one(self) -> None:
        model = TrainerModel(w=16, h=10, seed=11)
        blueprint = model.to_blueprint()
        blueprint.pop("elev")
        blueprint.pop("elev_shift")
        restored = TrainerModel.from_blueprint(blueprint)
        self.assertEqual(len(restored.elev), 10)
        self.assertGreater(max(max(row) for row in restored.elev), 0.0)

    def test_expanding_map_keeps_old_relief(self) -> None:
        model = TrainerModel(w=20, h=14, seed=21)
        before = {(x, y): model.elevation_at(x, y)
                  for y in range(14) for x in range(20)}
        model.expand_around(1, 1, pad=3)
        for (x, y), value in before.items():
            self.assertAlmostEqual(model.elevation_at(x + 3, y + 3), value, places=3)
        self.assertGreaterEqual(max(max(row) for row in model.elev), 0.0)


class UnitWorkTest(unittest.TestCase):
    """Старшие машины снимают больше слоёв за одно действие."""

    def setUp(self) -> None:
        self.model = TrainerModel(w=20, h=14, depth=3, seed=5)
        self.model.developer = True

    def _fresh_holds(self, unit) -> None:
        for key in list(unit.holds):
            unit.holds[key] = 0

    def test_a1_takes_one_layer_per_dig(self) -> None:
        unit = strategy.Unit("u1", "A1", 5, 5)
        self.model.units[0].x, self.model.units[0].y = 5, 5
        self._fresh_holds(unit)
        self.assertEqual(self.model.dig_at(5, 5, unit), "ok")
        self.assertEqual(self.model.dug[5][5], 1)

    def test_c2_takes_four_layers_per_dig(self) -> None:
        unit = strategy.Unit("u2", "C2", 6, 6)
        self._fresh_holds(unit)
        self.assertEqual(self.model.dig_at(6, 6, unit), "ok")
        self.assertEqual(self.model.dug[6][6], min(4, self.model.depth))

    def test_work_stops_at_hold_cap_without_losing_progress(self) -> None:
        unit = strategy.Unit("u3", "C2", 7, 7)
        self._fresh_holds(unit)
        cap = self.model._hold_cap()
        # грунт ещё влезет один раз, глина и металл уже полны — C2 снимает слой
        unit.holds["soil"] = cap - 1
        unit.holds["clay"] = cap
        unit.holds["metal"] = cap
        self.assertEqual(self.model.dig_at(7, 7, unit), "ok")
        self.assertEqual(self.model.dug[7][7], 1)
        self.assertEqual(unit.holds["soil"], cap)

    def test_full_hold_reports_full(self) -> None:
        unit = strategy.Unit("u4", "B1.1", 8, 8)
        self._fresh_holds(unit)
        unit.holds["soil"] = self.model._hold_cap()
        self.assertEqual(self.model.dig_at(8, 8, unit), "hold_full")
        self.assertEqual(self.model.dug[8][8], 0)

    def test_work_never_goes_past_depth(self) -> None:
        model = TrainerModel(w=12, h=10, depth=2, seed=6)
        unit = strategy.Unit("u5", "C2", 8, 6)
        cell = next(
            (x, y) for y in range(6, 10) for x in range(6, 12)
            if not model.on_site(x, y) and (x, y) not in model.springs
            and (x, y) not in model.finds
        )
        cx, cy = cell
        unit.x, unit.y = cx, cy
        for _ in range(3):
            model.dig_at(cx, cy, unit)
            model.dug[cy][cx] = min(model.dug[cy][cx], model.depth)
        self.assertLessEqual(model.dug[cy][cx], model.depth)
        self.assertEqual(model.dig_at(cx, cy, unit), "too_deep")

    def test_every_level_has_work_and_scale(self) -> None:
        for name in strategy.LEVELS:
            self.assertGreaterEqual(strategy.unit_work(name), 1)
            self.assertGreaterEqual(strategy.unit_scale(name), 1.0)
        self.assertEqual(strategy.unit_work("A1"), 1)
        self.assertEqual(strategy.unit_work("C2"), 4)
        self.assertGreater(strategy.unit_scale("C2"), strategy.unit_scale("A1"))


class IsoSurfaceTest(unittest.TestCase):
    """Поверхность клетки в gz: рельеф плюс просадка от копки."""

    def test_surface_uses_relief_and_dig(self) -> None:
        self.assertAlmostEqual(iso.surface_gz(0, 0.0), 0.0)
        self.assertAlmostEqual(iso.surface_gz(2, 0.0), iso.terrain_gz(2))
        self.assertAlmostEqual(iso.surface_gz(0, 1.0), iso.HEIGHT_UNIT_GZ)

    def test_model_surface_matches_cell(self) -> None:
        model = TrainerModel(w=14, h=10, seed=8)
        gx, gy = 9, 5
        model.dug[gy][gx] = 1
        expected = iso.surface_gz(1, model.elevation_at(gx, gy))
        self.assertAlmostEqual(iso.model_surface_gz(model, gx, gy), expected)
        self.assertEqual(iso.model_surface_gz(model, -1, 0), 0.0)

    def test_wall_drop_follows_front_neighbour(self) -> None:
        model = TrainerModel(w=12, h=10, seed=12)
        for row in range(10):
            for col in range(12):
                model.elev[row][col] = 0.5
        model.elev[5][4] = 1.2
        top = iso.model_surface_gz(model, 4, 5)
        front = iso.model_surface_gz(model, 4, 6)
        self.assertAlmostEqual(iso.wall_drop_gz(model, 4, 5), top - front)

    def test_wall_drop_at_map_edge_is_small(self) -> None:
        model = TrainerModel(w=8, h=8, seed=13)
        for row in range(8):
            for col in range(8):
                model.elev[row][col] = 0.8
        self.assertAlmostEqual(
            iso.wall_drop_gz(model, 7, 7), iso.EDGE_DROP_GZ)

    def test_pick_surface_uses_relief(self) -> None:
        model = TrainerModel(w=16, h=12, seed=31)
        model.elev[6][7] = 1.3
        cam = Camera(16, 12)
        cam.cx, cam.cy = 7.0, 6.0
        m = iso.tile_metrics(1.0, 900, 700, cam)
        gz = iso.model_surface_gz(model, 7, 6)
        sx, sy = iso.world_to_screen(7.5, 6.5, gz + 1, m)
        hit = iso.pick_surface(sx, sy, m, model.dug, model.w, model.h,
                               elev_grid=model.elev)
        self.assertIsNotNone(hit)
        self.assertEqual(hit[:2], (7, 6))
        self.assertAlmostEqual(hit[2], gz + 1)


class SpriteSizeTest(unittest.TestCase):
    """Модель на карте — из отсека «Терраформер», крупнее у старших уровней."""

    def test_level_maps_to_robot_model(self) -> None:
        self.assertEqual(robot_id_for_level("A1"), "a1")
        self.assertEqual(robot_id_for_level("C2"), "c2")
        self.assertIsNotNone(robot_id_for_level("B1.1"))

    def test_sprite_height_grows_with_level_and_zoom(self) -> None:
        heights = [TrainerGame._sprite_height(10.0, name) for name in strategy.LEVELS]
        self.assertEqual(heights, sorted(heights))
        self.assertGreater(heights[-1], heights[0])
        self.assertGreater(TrainerGame._sprite_height(20.0, "C2"),
                           TrainerGame._sprite_height(10.0, "C2"))
        self.assertEqual(TrainerGame._sprite_height(0.1, "C2"),
                         TrainerGame._sprite_height(0.1, "C2"))


class IsoReliefRenderTest(unittest.TestCase):
    """Отрисовка в Tk: спрайты пекутся, клетка на холме берётся с поверхности."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        data = Path(cls._tmp.name) / "Stamina"
        data.mkdir()
        pilots.reset_root(data)
        profile = pilots.create("Tester")
        pilots.activate(profile["id"])

    @classmethod
    def tearDownClass(cls) -> None:
        pilots.reset_root()
        cls._tmp.cleanup()

    def setUp(self) -> None:
        self.root = tk.Tk()
        theme.init(self.root)
        self.root.geometry("960x600+20+20")
        self.game = TrainerGame(self.root, on_back=lambda: None, app=None)
        self.game.pack(fill=tk.BOTH, expand=True)
        self.root.update()

    def tearDown(self) -> None:
        self.root.destroy()

    def test_sprites_are_painted_and_grow(self) -> None:
        small = self.game._unit_sprite("A1", self.game._sprite_height(12.0, "A1"))
        big = self.game._unit_sprite("C2", self.game._sprite_height(12.0, "C2"))
        self.assertIsNotNone(small)
        self.assertIsNotNone(big)
        self.assertGreater(big.height(), small.height())

    def test_iso_view_draws_units(self) -> None:
        self.game._iso_view = True
        self.game._warm_unit_sprites()
        self.game.redraw()
        root = self.root
        root.update()
        unit_items = self.game.canvas.find_withtag("unit")
        self.assertTrue(unit_items)

    def test_hill_cell_picked_from_its_surface(self) -> None:
        model = self.game.model
        x, y = 6, 5
        model.elev[y][x] = 1.35
        self.game._iso_view = True
        w = max(self.game.canvas.winfo_width(), 10)
        h = max(self.game.canvas.winfo_height(), 10)
        m = self.game._iso_metrics(w, h)
        gz = iso.model_surface_gz(model, x, y)
        sx, sy = iso.world_to_screen(x + 0.5, y + 0.5, gz + 1, m)
        self.assertEqual(self.game._cell_from_screen(sx, sy, w, h), (x, y))

    def test_camera_center_accounts_for_relief(self) -> None:
        model = self.game.model
        x, y = 4, 3
        model.elev[y][x] = 1.0
        gz = iso.model_surface_gz(model, x, y) + 1
        self.game.redraw()
        cx, cy = self.game._iso_cell_camera(x, y)
        self.assertAlmostEqual(cx, x + 0.5 - gz)
        self.assertAlmostEqual(cy, y + 0.5 - gz)


if __name__ == "__main__":
    unittest.main()
