"""Каталог «Магазина»: что лежит на витрине. Без Tk — его читают навигация и тесты.

catalog.json и папка media одни и те же у программы и сайта (frontend/src/shop, frontend/public/shop).
Новый товар — запись в ``apps``: ``kind`` — полка из ``kinds``; телефонным приложениям адрес и QR-код
даёт mobile_module/phone_apps.json по ``id``, остальным — поле ``url``. ``price`` — строка с ценой,
без неё приложение бесплатное.
"""
from __future__ import annotations

import json
from pathlib import Path

from stamina import i18n

HERE = Path(__file__).resolve().parent
MEDIA = HERE / "media"
CATALOG = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
QR = json.loads((HERE.parent / "mobile_module" / "phone_apps.json").read_text(encoding="utf-8"))
APPS: list[dict] = CATALOG["apps"]


def text(value: dict | None) -> str:
    """Надпись на языке интерфейса; нет перевода — английская."""
    return (value or {}).get(i18n.language()) or (value or {}).get("en", "")


def app(app_id: str) -> dict | None:
    return next((a for a in APPS if a["id"] == app_id), None)


def shelves() -> list[tuple[str, list[dict]]]:
    """Полки витрины: [(название, приложения)]; пустые не показываем."""
    rows = [(text(k["title"]), [a for a in APPS if a["kind"] == k["id"]]) for k in CATALOG["kinds"]]
    return [row for row in rows if row[1]]


def link(a: dict) -> str:
    """Страница установки: у телефонных приложений — та же, что в QR-коде."""
    if a["id"] in QR:
        return f"{QR[a['id']]['url']}&lang={i18n.language()}"
    return a.get("url", "")


def shots(a: dict) -> list[Path]:
    """Снимки: русские для русского и украинского, остальным — английские, если они есть."""
    want = "ru" if i18n.language() in ("ru", "uk") else "en"
    lang = want if want in a["shot_langs"] else a["shot_langs"][0]
    return [MEDIA / f"{a['id']}-{lang}-{n}.jpg" for n in range(1, a["shots"] + 1)]


def icon(a: dict) -> Path:
    return MEDIA / f"{a['id']}-icon.png"
