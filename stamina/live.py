"""Живые константы: цвет или подпись, которые помнят, откуда они взялись.

Модули держат ``STATES = {"new": (t("Не начато"), MUTED)}`` на уровне файла: значения
вычисляются один раз, при импорте. Раньше после смены скина такие константы оставались от
старого скина, и программу приходилось перезапускать. ``Live`` — обычная строка, которая
знает свой токен темы или ключ перевода; ``refresh()`` обходит модули ``stamina`` и
подставляет текущие значения. Обычные строки и данные не трогаются.
"""
from __future__ import annotations

import dataclasses
import sys
import types
from typing import Any, Callable

#: Вид («c» — цвет, «t» — подпись) → функция «ключ → текущее значение».
_resolvers: dict[str, Callable[[str], str]] = {}


class Live(str):
    """Строка с происхождением. Для Tk, JSON и сравнений — обычная ``str``."""

    kind: str
    key: str

    def __new__(cls, value: str, kind: str, key: str) -> "Live":
        self = super().__new__(cls, value)
        self.kind, self.key = kind, key
        return self

    def __reduce__(self):
        return (str, (str(self),))


def register(kind: str, resolve: Callable[[str], str]) -> None:
    _resolvers[kind] = resolve


def _fresh(v: Live) -> Live:
    resolve = _resolvers.get(v.kind)
    if resolve is None:
        return v
    now = resolve(v.key)
    return v if str.__eq__(v, now) else Live(now, v.kind, v.key)


def _functions(fn: types.FunctionType, memo: dict) -> None:
    """Значения по умолчанию: ``def f(title=t("СКОРОСТЬ"))`` тоже вычислены при импорте."""
    if fn.__defaults__:
        new = _conv(fn.__defaults__, memo)
        if new is not fn.__defaults__:
            fn.__defaults__ = new
    if fn.__kwdefaults__:
        _conv(fn.__kwdefaults__, memo)


def _conv(v: Any, memo: dict) -> Any:
    if isinstance(v, Live):
        return _fresh(v)
    tp = type(v)
    if tp in (str, int, float, bool, bytes, type(None)):
        return v
    if id(v) in memo:
        return memo[id(v)][1]
    if isinstance(v, tuple):
        items = [_conv(x, memo) for x in v]
        out = v
        if any(a is not b for a, b in zip(items, v)):
            out = tp._make(items) if hasattr(tp, "_make") else tuple(items)
        memo[id(v)] = (v, out)
        return out
    memo[id(v)] = (v, v)          # до обхода: структуры могут ссылаться сами на себя
    if tp is list:
        for i, x in enumerate(v):
            new = _conv(x, memo)
            if new is not x:
                v[i] = new
    elif tp is dict:
        for k, x in list(v.items()):
            new = _conv(x, memo)
            if new is not x:
                v[k] = new
    elif isinstance(v, types.FunctionType):
        if (v.__module__ or "").startswith("stamina"):
            _functions(v, memo)
    elif isinstance(v, (staticmethod, classmethod)):
        _conv(v.__func__, memo)
    elif isinstance(v, type):
        if (v.__module__ or "").startswith("stamina"):
            for k, x in list(vars(v).items()):
                if k.startswith("__") and k != "__init__":
                    continue
                new = _conv(x, memo)
                if new is not x:
                    try:
                        setattr(v, k, new)
                    except (AttributeError, TypeError):
                        pass
    elif dataclasses.is_dataclass(v):
        for f in dataclasses.fields(v):
            x = getattr(v, f.name, None)
            new = _conv(x, memo)
            if new is not x:
                object.__setattr__(v, f.name, new)
    return v


def refresh() -> None:
    """Обновить живые константы во всех загруженных модулях программы."""
    memo: dict = {}
    for name, mod in list(sys.modules.items()):
        if mod is None or not name.startswith("stamina"):
            continue
        for attr, val in list(vars(mod).items()):
            if attr.startswith("__"):
                continue
            new = _conv(val, memo)
            if new is not val:
                setattr(mod, attr, new)
