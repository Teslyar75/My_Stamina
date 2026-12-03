"""Ex-команды VIM без Tk.

Модуль разбирает строку после двоеточия и меняет ``VimState`` так же, как
движок: изменения кладутся в ``undo_stack``, поэтому ``u`` откатывает команду
целиком. Никакого tkinter здесь нет.
"""

from __future__ import annotations

import re

from stamina.i18n import t as _t

from .vim_engine import (
    VimState,
    _clamp_cursor,
    _deep_copy_grid,
    _save_state,
    process_key,
    process_special_key,
)

_ADDR_CHARS = set("0123456789.,$% \t")


def _split_first_delim(text: str, delim: str = "/") -> tuple[str, str] | None:
    """Разделить строку по первому неэкранированному разделителю."""
    buf: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            buf.append(ch)
            buf.append(text[i + 1])
            i += 2
            continue
        if ch == delim:
            return "".join(buf), text[i + 1:]
        buf.append(ch)
        i += 1
    return None


def _split_delim(text: str, delim: str = "/") -> list[str]:
    """Разделить строку по неэкранированным разделителям."""
    parts: list[str] = []
    buf: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            buf.append(ch)
            buf.append(text[i + 1])
            i += 2
            continue
        if ch == delim:
            parts.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return parts


def _vim_pattern(pattern: str) -> str:
    """Перевести поддержанные vim-конструкции в Python-regex."""
    out: list[str] = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\" and i + 1 < len(pattern):
            nxt = pattern[i + 1]
            if nxt in ("<", ">"):
                out.append(r"\b")
            elif nxt == "+":
                out.append("+")
            elif nxt in ("?", "="):
                out.append("?")
            else:
                out.append(ch)
                out.append(nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _vim_replacement(replacement: str) -> str:
    """``&`` в замене — всё совпадение; остальные escape-последовательности целы."""
    out: list[str] = []
    i = 0
    while i < len(replacement):
        ch = replacement[i]
        if ch == "\\" and i + 1 < len(replacement):
            out.append(ch)
            out.append(replacement[i + 1])
            i += 2
            continue
        if ch == "&":
            out.append(r"\g<0>")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _parse_substitution(text: str) -> tuple[str, str, str] | None:
    """Разобрать ``s/old/new/flags``; None — это не команда подстановки."""
    if not text.startswith("s/"):
        return None
    parts = _split_delim(text[2:])
    if len(parts) < 2:
        return None
    old = parts[0]
    new = parts[1]
    flags = parts[2] if len(parts) > 2 else ""
    return old, new, flags


def _take_address(text: str) -> tuple[str, str]:
    """Отрезать адрес/диапазон в начале команды."""
    i = 0
    while i < len(text) and text[i] in _ADDR_CHARS:
        i += 1
    return text[:i].strip(), text[i:].strip()


def _line_number(state: VimState, token: str) -> int:
    """Номер строки (0-based) из адреса vim."""
    token = token.strip()
    if token in ("", "."):
        return state.cursor_y
    if token == "$":
        return max(0, len(state.grid) - 1)
    return int(token) - 1


def _clamp_line(state: VimState, line: int) -> int:
    return max(0, min(line, max(0, len(state.grid) - 1)))


def _parse_range(state: VimState, addr: str) -> tuple[int, int]:
    """Вернуть диапазон (start, end) включительно, 0-based."""
    addr = addr.strip()
    if not addr:
        return state.cursor_y, state.cursor_y
    if addr == "%":
        return 0, max(0, len(state.grid) - 1)
    if "," in addr:
        left, right = addr.split(",", 1)
        start = _clamp_line(state, _line_number(state, left))
        end = _clamp_line(state, _line_number(state, right))
        return (start, end) if start <= end else (end, start)
    line = _clamp_line(state, _line_number(state, addr))
    return line, line


def _enter_normal(state: VimState) -> None:
    state.mode = "NORMAL"
    state.visual_start = None


def _compile(pattern: str, flags: str) -> re.Pattern[str]:
    py_flags = re.IGNORECASE if "i" in flags.lower() else 0
    return re.compile(_vim_pattern(pattern), py_flags)


def _collect_substitution(
    state: VimState,
    regex: re.Pattern[str],
    replacement: str,
    global_flag: bool,
    lines: list[int],
) -> tuple[dict[int, str], int, str | None]:
    """Посчитать замены, ничего не меняя. Возвращает изменения и число замен."""
    changes: dict[int, str] = {}
    total = 0
    for y in lines:
        if y < 0 or y >= len(state.grid):
            continue
        row = "".join(state.grid[y])
        count = 0 if global_flag else 1
        try:
            new_row, hits = regex.subn(replacement, row, count=count)
        except re.error as exc:
            return {}, 0, str(exc)
        if hits:
            changes[y] = new_row
            total += hits
    return changes, total, None


def _commit(state: VimState, changes: dict[int, str]) -> None:
    if not changes:
        return
    _save_state(state)
    for y, new_row in changes.items():
        if 0 <= y < len(state.grid):
            state.grid[y] = list(new_row)
    _clamp_cursor(state)


def _substitute(state: VimState, text: str, addr: str) -> tuple[bool, str]:
    parsed = _parse_substitution(text)
    if parsed is None:
        return True, _t("Ошибка команды: {0}").format("s")
    old, new, flags = parsed
    try:
        regex = _compile(old, flags)
    except re.error as exc:
        return True, _t("Ошибка шаблона: {0}").format(exc)
    replacement = _vim_replacement(new)
    start, end = _parse_range(state, addr)
    _enter_normal(state)
    changes, total, error = _collect_substitution(
        state, regex, replacement, "g" in flags.lower(), list(range(start, end + 1))
    )
    if error is not None:
        return True, _t("Ошибка шаблона: {0}").format(error)
    if not total:
        return True, _t("Совпадений не найдено")
    _commit(state, changes)
    return True, _t("Заменено вхождений: {0}").format(total)


def _global(state: VimState, raw: str) -> tuple[bool, str] | None:
    """Разобрать ``:g`` / ``:v`` / ``:g!``; None — это не global-команда."""
    if raw[:1] not in ("g", "v"):
        return None
    pos = 1
    inverted = raw[:1] == "v"
    if pos < len(raw) and raw[pos] == "!":
        inverted = not inverted
        pos += 1
    if pos >= len(raw) or raw[pos] != "/":
        return None
    split = _split_first_delim(raw[pos + 1:])
    if split is None:
        return True, _t("Ошибка шаблона: {0}").format("не закрыт разделитель")
    pattern, rest = split
    rest = rest.strip()
    try:
        regex = _compile(pattern, "")
    except re.error as exc:
        return True, _t("Ошибка шаблона: {0}").format(exc)

    lines: list[int] = []
    for y, row in enumerate(state.grid):
        matched = bool(regex.search("".join(row)))
        if matched != inverted:
            lines.append(y)

    _enter_normal(state)
    if not rest:
        return True, _t("Строк с совпадением: {0}").format(len(lines))

    if rest == "d":
        if not lines:
            return True, _t("Совпадений не найдено")
        _delete_lines(state, lines)
        return True, _t("Удалено строк: {0}").format(len(lines))

    if rest.startswith("s/"):
        parsed = _parse_substitution(rest)
        if parsed is None:
            return True, _t("Ошибка команды: {0}").format(rest)
        old, new, flags = parsed
        try:
            sub_re = _compile(old, flags)
        except re.error as exc:
            return True, _t("Ошибка шаблона: {0}").format(exc)
        replacement = _vim_replacement(new)
        if not lines:
            return True, _t("Совпадений не найдено")
        changes, total, error = _collect_substitution(
            state, sub_re, replacement, "g" in flags.lower(), lines
        )
        if error is not None:
            return True, _t("Ошибка шаблона: {0}").format(error)
        if not total:
            return True, _t("Совпадений не найдено")
        _commit(state, changes)
        return True, _t("Заменено вхождений: {0}").format(total)

    return True, _t("Ошибка команды: {0}").format(raw)


def _delete_lines(state: VimState, lines: list[int]) -> None:
    _save_state(state)
    for y in sorted(set(lines), reverse=True):
        if 0 <= y < len(state.grid):
            del state.grid[y]
    if not state.grid:
        state.grid.append([])
    state.cursor_y = min(min(lines), len(state.grid) - 1)
    state.cursor_x = 0
    _clamp_cursor(state)


def _delete(state: VimState, addr: str) -> tuple[bool, str]:
    start, end = _parse_range(state, addr)
    _enter_normal(state)
    count = end - start + 1
    _delete_lines(state, list(range(start, end + 1)))
    return True, _t("Удалено строк: {0}").format(count)


def _copy(state: VimState, addr: str, rest: str) -> tuple[bool, str]:
    start, end = _parse_range(state, addr)
    target_text = rest[1:].strip()
    target = _line_number(state, target_text) if target_text else state.cursor_y
    target = _clamp_line(state, target)
    source = [list(state.grid[y]) for y in range(start, end + 1)
              if 0 <= y < len(state.grid)]
    if not source:
        return True, _t("Совпадений не найдено")
    _enter_normal(state)
    _save_state(state)
    insert_at = target + 1
    for offset, row in enumerate(source):
        state.grid.insert(insert_at + offset, row)
    state.cursor_y = min(insert_at + len(source) - 1, len(state.grid) - 1)
    state.cursor_x = 0
    _clamp_cursor(state)
    return True, _t("Скопировано строк: {0}").format(len(source))


def _normal(state: VimState, addr: str, keys: str) -> tuple[bool, str]:
    start, end = _parse_range(state, addr)
    _enter_normal(state)
    before_grid = _deep_copy_grid(state.grid)
    before_x, before_y = state.cursor_x, state.cursor_y
    undo_base = len(state.undo_stack)
    for y in range(start, end + 1):
        if y >= len(state.grid):
            break
        state.mode = "NORMAL"
        state.visual_start = None
        state.cursor_x = 0
        state.cursor_y = y
        for ch in keys:
            if ch in ("\x1b",):
                process_special_key(state, "escape")
            elif len(ch) == 1:
                process_key(state, ch)
        if state.mode != "NORMAL":
            process_special_key(state, "escape")
    if state.grid != before_grid:
        del state.undo_stack[undo_base:]
        state.undo_stack.append((before_grid, before_x, before_y))
        if len(state.undo_stack) > 1000:
            state.undo_stack.pop(0)
        state.redo_stack.clear()
    _enter_normal(state)
    _clamp_cursor(state)
    return True, _t("Выполнено для строк: {0}").format(end - start + 1)


def run_ex(state: VimState, text: str) -> tuple[bool, str]:
    """Выполнить Ex-команду. Вернуть (распознана, сообщение по-русски)."""
    raw = (text or "").strip()
    if raw.startswith(":"):
        raw = raw[1:].strip()
    if not raw or state is None:
        return False, ""

    try:
        global_result = _global(state, raw)
        if global_result is not None:
            return global_result

        normal_match = re.match(
            r"^(?P<addr>[0-9.,$%\s]*?)normal(?:\s+(?P<keys>.*))?$", raw, re.S
        )
        if normal_match:
            keys = normal_match.group("keys") or ""
            return _normal(
                state,
                normal_match.group("addr") or "",
                keys,
            )

        addr, rest = _take_address(raw)

        if rest.startswith("s/"):
            return _substitute(state, rest, addr)

        if rest == "d":
            return _delete(state, addr)

        copy_target = rest[1:].strip() if rest.startswith("t") else ""
        if rest == "t" or (rest.startswith("t")
                           and re.fullmatch(r"[.$]|\d+", copy_target)):
            return _copy(state, addr, rest)

        if not rest:
            if re.fullmatch(r"\d+", addr):
                line = int(addr) - 1
                if line < 0 or line >= len(state.grid):
                    return True, _t("Строка {0} вне диапазона").format(addr)
                _enter_normal(state)
                state.cursor_y = line
                state.cursor_x = 0
                _clamp_cursor(state)
                return True, _t("Строка {0}").format(addr)
            if addr in (".", "$"):
                _enter_normal(state)
                state.cursor_y = _line_number(state, addr)
                state.cursor_x = 0
                _clamp_cursor(state)
                return True, _t("Строка {0}").format(state.cursor_y + 1)

        return False, ""
    except Exception as exc:  # Ex-команда не должна ронять тренажёр.
        return True, _t("Ошибка команды: {0}").format(exc)
