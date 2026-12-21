"""Слайдер «Опытного пилота»: только космос — корабль и станция.

Растения на станции (Veggie с салатом), люди без скафандров и наземные обсерватории
из перечня убраны: они ломали атмосферу космоса.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CREDITS = (Path(__file__).resolve().parents[1] / "stamina" / "assets" / "idle_photos"
           / "spaceship" / "credits.json")

PLANTS = re.compile(r"(?i)veggie|lettuce|plants|greenhouse")
PEOPLE = re.compile(r"(?i)crew|couples|galley|Kuipers")
GROUND = re.compile(r"(?i)Kitt Peak|Paranal|bog in Estonia")


def _rows() -> list[dict]:
    return json.loads(CREDITS.read_text(encoding="utf-8"))


def test_no_plants_in_slides():
    bad = [r["title"] for r in _rows() if PLANTS.search(r.get("title", ""))]
    assert bad == [], f"растения на станции вернулись: {bad}"


def test_no_people_without_suits():
    bad = [r["title"] for r in _rows() if PEOPLE.search(r.get("title", ""))]
    assert bad == [], f"люди без скафандров вернулись: {bad}"


def test_no_ground_observatories():
    bad = [r["title"] for r in _rows() if GROUND.search(r.get("title", ""))]
    assert bad == [], f"наземные кадры вернулись: {bad}"


def test_slides_still_exist():
    rows = _rows()
    assert len(rows) >= 40, "слайдов должно остаться достаточно"
    assert all(Path("stamina", "assets", r["file"]).is_file() for r in rows)
