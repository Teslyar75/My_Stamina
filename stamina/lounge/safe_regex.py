"""Регулярные выражения от пользователя: без шаблонов, на которых ``re`` зависает.

``re`` держит GIL, поэтому на веб-сервере один такой шаблон остановил бы всех.
Запрещены повторы групп и больше трёх неограниченных повторов; строки длиннее
``MAX_LINE`` сопоставляются по началу. Учебным заданиям этого хватает с запасом.
"""
from __future__ import annotations

import re

MAX_LINE = 500


class RegexError(ValueError):
    pass


def compile_safe(pattern: str, flags: int = 0) -> re.Pattern:
    bare = re.sub(r"\\.|\[(?:\\.|[^\]])*\]", "x", pattern)
    if len(pattern) > 200 or re.search(r"\)\s*[*+{]", bare) or len(re.findall(r"[*+]|\{\d*,\d*\}", bare)) > 3:
        raise RegexError("шаблон слишком сложный для тренажёра: не больше трёх повторов и без повтора групп")
    try:
        return re.compile(pattern, flags)
    except re.error as exc:
        raise RegexError(f"неверный шаблон: {exc}") from exc


def search(pattern: str, text: str, flags: int = 0):
    return compile_safe(pattern, flags).search(text[:MAX_LINE])
