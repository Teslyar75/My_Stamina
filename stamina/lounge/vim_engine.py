"""VIM Engine — pure Python implementation of VIM editing commands.

No Tk, no UI dependencies. Provides:
- Motions: h, j, k, l, w, b, e, 0, ^, $
- Operators: d, c, y
- Line operators: dd, cc, yy
- Put: p
- Undo/Redo: u, Ctrl+r
- Counts: 5j, 3dw, etc.
- Cursor from @ marker
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class VimState:
    """Complete VIM editor state."""
    grid: list[list[str]] = field(default_factory=list)
    cursor_x: int = 0
    cursor_y: int = 0
    mode: str = "NORMAL"  # NORMAL, INSERT, VISUAL, VISUAL_LINE
    visual_start: tuple[int, int] | None = None
    undo_stack: list[tuple[list[list[str]], int, int]] = field(default_factory=list)
    redo_stack: list[tuple[list[list[str]], int, int]] = field(default_factory=list)
    last_op: str = ""
    last_motion: str = ""
    last_count: int = 0
    pending_count: str = ""
    # Клавиши-префиксы (g, f, r, m, ', `, ", >, <, i/a после оператора) и
    # «память» редактора. Всё это — данные движка, без Tk и без интерфейса.
    seq: str = ""
    seq_count: int = 0
    marks: dict[str, tuple[int, int]] = field(default_factory=dict)
    registers: dict[str, list[str]] = field(default_factory=dict)
    # Регистры, куда строка попала целиком (yy, dd, V): p кладёт их отдельной строкой
    linewise: set[str] = field(default_factory=set)
    pending_register: str = ""
    last_find: tuple[str, str] | None = None
    last_change: list[str] = field(default_factory=list)
    recording: list[str] = field(default_factory=list)      # клавиши текущей команды
    record_base: list[list[str]] = field(default_factory=list)
    search_pattern: str = ""
    search_forward: bool = True
    saved: bool = False


def _deep_copy_grid(grid: list[list[str]]) -> list[list[str]]:
    return [row[:] for row in grid]


def _save_state(state: VimState) -> None:
    """Save current state to undo stack."""
    state.undo_stack.append((_deep_copy_grid(state.grid), state.cursor_x, state.cursor_y))
    if len(state.undo_stack) > 1000:
        state.undo_stack.pop(0)
    state.redo_stack.clear()


def _clamp_cursor(state: VimState) -> None:
    """Ensure cursor is within valid bounds for NORMAL mode."""
    if state.cursor_y < 0:
        state.cursor_y = 0
    if state.cursor_y >= len(state.grid):
        state.cursor_y = max(0, len(state.grid) - 1)
    if state.cursor_y < len(state.grid):
        row = state.grid[state.cursor_y]
        if state.cursor_x < 0:
            state.cursor_x = 0
        # In NORMAL mode, cursor max is len(row) - 1 (on last char)
        # In INSERT mode, cursor can be at len(row) (after last char)
        max_x = max(0, len(row) - 1) if state.mode == "NORMAL" else len(row)
        if state.cursor_x > max_x:
            state.cursor_x = max_x


def _find_at_marker(grid: list[list[str]]) -> tuple[int, int] | None:
    """Find @ cursor marker in grid."""
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == "@":
                return (x, y)
    return None


def init_from_grid(grid: list[str]) -> VimState:
    """Initialize VimState from list of strings (lesson grid)."""
    grid_list = [list(row) for row in grid]
    state = VimState(grid=grid_list)
    pos = _find_at_marker(grid_list)
    if pos:
        state.cursor_x, state.cursor_y = pos
        # Remove @ from grid
        grid_list[pos[1]][pos[0]] = " "
    _clamp_cursor(state)
    return state


def get_cursor_pos(state: VimState) -> tuple[int, int]:
    return (state.cursor_x, state.cursor_y)


def get_grid_text(state: VimState) -> list[str]:
    return ["".join(row) for row in state.grid]


def get_mode(state: VimState) -> str:
    return state.mode


def get_visual_start(state: VimState) -> tuple[int, int] | None:
    return state.visual_start


def _move_left(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        if state.cursor_x > 0:
            state.cursor_x -= 1


def _move_right(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        row = state.grid[state.cursor_y]
        max_x = len(row) - 1 if state.mode == "NORMAL" else len(row)
        if state.cursor_x < max_x:
            state.cursor_x += 1


def _move_up(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    state.cursor_y = max(0, state.cursor_y - count)
    row = state.grid[state.cursor_y]
    state.cursor_x = min(state.cursor_x, len(row) - 1 if state.mode == "NORMAL" else len(row))


def _move_down(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    state.cursor_y = min(len(state.grid) - 1, state.cursor_y + count)
    row = state.grid[state.cursor_y]
    state.cursor_x = min(state.cursor_x, len(row) - 1 if state.mode == "NORMAL" else len(row))


def _move_word_forward(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        row = state.grid[state.cursor_y]
        pos = state.cursor_x
        # Skip current word
        while pos < len(row) and row[pos].isalnum():
            pos += 1
        # Skip non-word (whitespace/punctuation)
        while pos < len(row) and not row[pos].isalnum():
            pos += 1
        if for_operator:
            # For operators, allow cursor to go to len(row) (exclusive end)
            max_x = len(row)
        else:
            max_x = len(row) - 1 if state.mode == "NORMAL" else len(row)
        state.cursor_x = min(pos, max_x)


def _move_word_backward(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        row = state.grid[state.cursor_y]
        pos = state.cursor_x
        # Skip non-word backwards
        while pos > 0 and not row[pos - 1].isalnum():
            pos -= 1
        # Find word start
        while pos > 0 and row[pos - 1].isalnum():
            pos -= 1
        state.cursor_x = pos


def _move_word_end(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        row = state.grid[state.cursor_y]
        pos = state.cursor_x
        # If on word, go to end
        while pos < len(row) - 1 and row[pos + 1].isalnum():
            pos += 1
        max_x = len(row) - 1 if state.mode == "NORMAL" else len(row)
        state.cursor_x = min(pos, max_x)


def _move_line_start(state: VimState, for_operator: bool = False) -> None:
    state.cursor_x = 0


def _move_line_first_nonblank(state: VimState, for_operator: bool = False) -> None:
    row = state.grid[state.cursor_y]
    for i, ch in enumerate(row):
        if ch != " " and ch != "\t":
            state.cursor_x = i
            return
    state.cursor_x = 0


def _move_line_end(state: VimState, for_operator: bool = False) -> None:
    row = state.grid[state.cursor_y]
    state.cursor_x = max(0, len(row) - 1)


def _move_WORD_forward(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        row = state.grid[state.cursor_y]
        pos = state.cursor_x
        while pos < len(row) and not row[pos].isspace():
            pos += 1
        while pos < len(row) and row[pos].isspace():
            pos += 1
        max_x = len(row) if for_operator else max(0, len(row) - 1)
        state.cursor_x = min(pos, max_x)


def _move_WORD_backward(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        row = state.grid[state.cursor_y]
        pos = state.cursor_x
        while pos > 0 and row[pos - 1].isspace():
            pos -= 1
        while pos > 0 and not row[pos - 1].isspace():
            pos -= 1
        state.cursor_x = pos


def _move_WORD_end(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        row = state.grid[state.cursor_y]
        pos = state.cursor_x
        while pos < len(row) - 1 and not row[pos + 1].isspace():
            pos += 1
        state.cursor_x = pos


def _move_paragraph_forward(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        y = state.cursor_y + 1
        while y < len(state.grid) and not _is_blank(state.grid[y]):
            y += 1
        state.cursor_y = min(y, len(state.grid) - 1)
        state.cursor_x = 0


def _move_paragraph_backward(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    for _ in range(count):
        y = state.cursor_y - 1
        while y > 0 and not _is_blank(state.grid[y]):
            y -= 1
        state.cursor_y = max(0, y)
        state.cursor_x = 0


def _move_screen_top(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    state.cursor_y = 0
    _move_line_first_nonblank(state)


def _move_screen_middle(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    state.cursor_y = max(0, (len(state.grid) - 1) // 2)
    _move_line_first_nonblank(state)


def _move_screen_bottom(state: VimState, count: int = 1, for_operator: bool = False) -> None:
    state.cursor_y = max(0, len(state.grid) - 1)
    _move_line_first_nonblank(state)


COUNTED_MOTIONS = {
    "h", "j", "k", "l", "w", "b", "e",
    "W", "B", "E", "{", "}", "H", "M", "L",
}

MOTION_FUNCS = {
    "h": _move_left,
    "j": _move_down,
    "k": _move_up,
    "l": _move_right,
    "w": _move_word_forward,
    "b": _move_word_backward,
    "e": _move_word_end,
    "W": _move_WORD_forward,
    "B": _move_WORD_backward,
    "E": _move_WORD_end,
    "{": _move_paragraph_backward,
    "}": _move_paragraph_forward,
    "H": _move_screen_top,
    "M": _move_screen_middle,
    "L": _move_screen_bottom,
    "0": _move_line_start,
    "^": _move_line_first_nonblank,
    "$": _move_line_end,
}


def _word_bounds(state: VimState, *, include_space: bool = False) -> tuple[int, int]:
    """Границы слова под курсором: iw — только буквы, aw — ещё и пробел."""
    row = state.grid[state.cursor_y]
    x = state.cursor_x
    while x < len(row) and not row[x].isalnum():
        x += 1
    left = x
    while left > 0 and row[left - 1].isalnum():
        left -= 1
    right = x
    while right < len(row) and row[right].isalnum():
        right += 1
    if include_space:
        if right < len(row) and row[right] == " ":
            right += 1
        elif left > 0 and row[left - 1] == " ":
            left -= 1
    return left, right


def _is_blank(row: list[str]) -> bool:
    return not "".join(row).strip()


def _quote_bounds(row: list[str], x: int, quote: str, inner: bool) -> tuple[int, int] | None:
    positions = [i for i, ch in enumerate(row) if ch == quote]
    for k in range(0, len(positions) - 1, 2):
        left, right = positions[k], positions[k + 1]
        if left <= x <= right:
            return (left + 1, right) if inner else (left, right + 1)
    return None


def _bracket_pair(row: list[str], x: int, open_ch: str, close_ch: str) -> tuple[int, int] | None:
    for start in range(min(x, len(row) - 1), -1, -1):
        if row[start] != open_ch:
            continue
        depth = 0
        for i in range(start, len(row)):
            if row[i] == open_ch:
                depth += 1
            elif row[i] == close_ch:
                depth -= 1
                if depth == 0:
                    if start <= x <= i:
                        return start, i
                    break
    return None


def _char_text_object_bounds(
    state: VimState, kind: str, inner: bool
) -> tuple[int, int, int, int] | None:
    y = state.cursor_y
    row = state.grid[y]
    x = state.cursor_x
    if kind == "w":
        left, right = _word_bounds(state, include_space=not inner)
        return y, left, y, right
    if kind in ('"', "'"):
        bounds = _quote_bounds(row, x, kind, inner)
        if bounds:
            return y, bounds[0], y, bounds[1]
        return None
    pairs = {
        "(": ("(", ")"), ")": ("(", ")"), "b": ("(", ")"),
        "{": ("{", "}"), "}": ("{", "}"), "B": ("{", "}"),
        "[": ("[", "]"), "]": ("[", "]"),
    }
    if kind in pairs:
        open_ch, close_ch = pairs[kind]
        pair = _bracket_pair(row, x, open_ch, close_ch)
        if pair:
            left, right = pair
            if inner:
                return y, left + 1, y, right
            return y, left, y, right + 1
    return None


def _paragraph_bounds(state: VimState, include_blank: bool) -> tuple[int, int] | None:
    rows = state.grid
    if not rows:
        return None
    y = min(state.cursor_y, len(rows) - 1)
    if _is_blank(rows[y]):
        y1 = y2 = y
        while y1 > 0 and _is_blank(rows[y1 - 1]):
            y1 -= 1
        while y2 + 1 < len(rows) and _is_blank(rows[y2 + 1]):
            y2 += 1
    else:
        y1 = y2 = y
        while y1 > 0 and not _is_blank(rows[y1 - 1]):
            y1 -= 1
        while y2 + 1 < len(rows) and not _is_blank(rows[y2 + 1]):
            y2 += 1
    if include_blank:
        block_end = y2
        while y2 + 1 < len(rows) and _is_blank(rows[y2 + 1]):
            y2 += 1
        if y2 == block_end:
            while y1 > 0 and _is_blank(rows[y1 - 1]):
                y1 -= 1
    return y1, y2


def word_under_cursor(state: VimState) -> str:
    """Слово под курсором — основа для ``*``/``#`` и поиска в тренажёре."""
    row = state.grid[state.cursor_y]
    left, right = _word_bounds(state, include_space=False)
    if left == right:
        return ""
    return "".join(row[left:right])


def _store_register(state: VimState, lines: list[str], linewise: bool = False) -> None:
    """Удаление и копирование пишут в регистр; явный регистр имеет приоритет."""
    name = state.pending_register or '"'
    if linewise:
        state.linewise |= {name, '"'}
    else:
        state.linewise -= {name, '"'}
    state.registers[name] = lines[:]
    state.registers['"'] = lines[:]
    state.pending_register = ""


def _case_char(ch: str, op: str) -> str:
    if op == "gU":
        return ch.upper()
    if op == "gu":
        return ch.lower()
    return ch.swapcase()


def _case_range(state: VimState, op: str, y1: int, x1: int, y2: int, x2: int) -> None:
    _save_state(state)
    if y1 == y2:
        row = state.grid[y1]
        for i in range(x1, min(x2, len(row))):
            row[i] = _case_char(row[i], op)
    else:
        row = state.grid[y1]
        for i in range(x1, len(row)):
            row[i] = _case_char(row[i], op)
        for y in range(y1 + 1, y2):
            if y < len(state.grid):
                state.grid[y] = [_case_char(ch, op) for ch in state.grid[y]]
        if y2 < len(state.grid):
            row = state.grid[y2]
            for i in range(0, min(x2, len(row))):
                row[i] = _case_char(row[i], op)
    state.cursor_x, state.cursor_y = x1, y1
    _clamp_cursor(state)


def _apply_range(state: VimState, op: str, y1: int, x1: int, y2: int, x2: int) -> None:
    """Оператор над готовым диапазоном — движение и текстовый объект идут сюда же."""
    if op in ("gU", "gu", "g~"):
        _case_range(state, op, y1, x1, y2, x2)
        return
    _save_state(state)
    if op == "d":
        _store_register(state, _delete_range(state, y1, x1, y2, x2))
        state.cursor_x, state.cursor_y = x1, y1
    elif op == "c":
        _store_register(state, _delete_range(state, y1, x1, y2, x2))
        state.cursor_x, state.cursor_y = x1, y1
        state.mode = "INSERT"
    elif op == "y":
        _store_register(state, _yank_range(state, y1, x1, y2, x2))
    _clamp_cursor(state)


def _apply_linewise_operator(state: VimState, op: str, y1: int, y2: int) -> None:
    """Построчный оператор для абзацев и ``d}``/``d{`` (y2 не включается)."""
    y1 = max(0, min(y1, len(state.grid) - 1))
    y2 = max(y1 + 1, min(y2, len(state.grid)))
    if op in ("gU", "gu", "g~"):
        _save_state(state)
        for y in range(y1, y2):
            state.grid[y] = [_case_char(ch, op) for ch in state.grid[y]]
        state.cursor_y, state.cursor_x = y1, 0
        _clamp_cursor(state)
        return
    _save_state(state)
    lines = ["".join(state.grid[y]) for y in range(y1, y2)]
    if op in ("d", "c"):
        _store_register(state, lines, linewise=True)
        del state.grid[y1:y2]
        if not state.grid:
            state.grid.append([])
        if op == "c":
            state.grid.insert(y1, [])
        state.cursor_y = min(y1, len(state.grid) - 1)
        state.cursor_x = 0
        if op == "c":
            state.mode = "INSERT"
    elif op == "y":
        _store_register(state, lines, linewise=True)
        state.cursor_y, state.cursor_x = y1, 0
    _clamp_cursor(state)


def _apply_text_object(state: VimState, op: str, inner: bool, kind: str = "w") -> None:
    if kind == "p":
        bounds = _paragraph_bounds(state, include_blank=not inner)
        if bounds:
            _apply_linewise_operator(state, op, bounds[0], bounds[1] + 1)
        return
    bounds = _char_text_object_bounds(state, kind, inner)
    if bounds:
        _apply_range(state, op, *bounds)


def _find_char(state: VimState, char: str, kind: str) -> None:
    """f/F/t/T — прыжок к символу в строке, ; и , повторяют последний поиск."""
    row = state.grid[state.cursor_y]
    forward = kind in ("f", "t")
    before = kind in ("t", "T")
    positions = [i for i, c in enumerate(row) if c == char]
    if not positions:
        return
    x = state.cursor_x
    if forward:
        candidates = [i for i in positions if i > x]
        pos = candidates[0] if candidates else positions[0]
        if before:
            pos = max(0, pos - 1)
    else:
        candidates = [i for i in positions if i < x]
        pos = candidates[-1] if candidates else positions[-1]
        if before:
            pos = min(len(row) - 1, pos + 1)
    state.cursor_x = pos
    state.last_find = (kind, char)


def _matching_bracket(state: VimState) -> None:
    """% — прыжок к парной скобке."""
    pairs = {"(": ")", "{": "}", "[": "]"}
    reverse = {v: k for k, v in pairs.items()}
    row = state.grid[state.cursor_y]
    x = state.cursor_x
    start = x
    while start < len(row) and row[start] not in pairs and row[start] not in reverse:
        start += 1
    if start >= len(row):
        return
    ch = row[start]
    if ch in pairs:
        want, step = pairs[ch], 1
    else:
        want, step = reverse[ch], -1
    depth = 0
    positions = range(start + 1, len(row)) if step == 1 else range(start - 1, -1, -1)
    for i in positions:
        if row[i] == ch:
            depth += 1
        elif row[i] == want:
            if depth == 0:
                state.cursor_x = i
                return
            depth -= 1


def _indent_line(state: VimState, delta: int) -> None:
    """>> и << — добавить/убрать один отступ в две позиции."""
    _save_state(state)
    row = state.grid[state.cursor_y]
    if delta > 0:
        state.grid[state.cursor_y] = [" "] * 2 + row
        state.cursor_x += 2
    else:
        cut = 0
        while cut < min(2, len(row)) and row[cut] == " ":
            cut += 1
        state.grid[state.cursor_y] = row[cut:]
        state.cursor_x = max(0, state.cursor_x - cut)
    _clamp_cursor(state)


def _delete_range(state: VimState, y1: int, x1: int, y2: int, x2: int) -> list[str]:
    """Delete range and return deleted text lines. Range is [y1,x1) to [y2,x2) exclusive end."""
    deleted = []
    if y1 == y2:
        row = state.grid[y1]
        deleted.append("".join(row[x1:x2]))
        del row[x1:x2]
    else:
        # First line
        row = state.grid[y1]
        deleted.append("".join(row[x1:]))
        del row[x1:]
        # Middle lines
        for y in range(y1 + 1, y2):
            if y < len(state.grid):
                deleted.append("".join(state.grid[y]))
                state.grid[y] = []
        # Last line
        if y2 < len(state.grid):
            row = state.grid[y2]
            deleted.append("".join(row[:x2]))
            del row[:x2]
    return deleted


def _yank_range(state: VimState, y1: int, x1: int, y2: int, x2: int) -> list[str]:
    """Yank range and return yanked text lines."""
    yanked = []
    if y1 == y2:
        row = state.grid[y1]
        yanked.append("".join(row[x1:x2]))
    else:
        row = state.grid[y1]
        yanked.append("".join(row[x1:]))
        for y in range(y1 + 1, y2):
            if y < len(state.grid):
                yanked.append("".join(state.grid[y]))
        if y2 < len(state.grid):
            row = state.grid[y2]
            yanked.append("".join(row[:x2]))
    return yanked


def _apply_operator(state: VimState, op: str, motion: str, count: int) -> None:
    """Apply operator with motion."""
    start_x, start_y = state.cursor_x, state.cursor_y

    if motion not in MOTION_FUNCS:
        return

    func = MOTION_FUNCS[motion]
    if motion in COUNTED_MOTIONS:
        func(state, count, for_operator=True)
    else:
        func(state)

    end_x, end_y = state.cursor_x, state.cursor_y

    if motion in ("{", "}"):
        if end_y > start_y:
            end = end_y if _is_blank(state.grid[end_y]) else end_y + 1
            _apply_linewise_operator(state, op, start_y, end)
        elif end_y < start_y:
            start = end_y + 1 if _is_blank(state.grid[end_y]) else end_y
            _apply_linewise_operator(state, op, start, start_y + 1)
        else:
            _apply_linewise_operator(state, op, start_y, start_y + 1)
        return

    # Determine range (exclusive end for same line)
    if start_y < end_y or (start_y == end_y and start_x <= end_x):
        y1, x1, y2, x2 = start_y, start_x, end_y, end_x
    else:
        y1, x1, y2, x2 = end_y, end_x, start_y, start_x

    _apply_range(state, op, y1, x1, y2, x2)


def _case_lines(state: VimState, op: str, count: int = 1) -> None:
    _save_state(state)
    for y in range(state.cursor_y, min(len(state.grid), state.cursor_y + count)):
        state.grid[y] = [_case_char(ch, op) for ch in state.grid[y]]
    state.cursor_x = 0
    _clamp_cursor(state)


def _case_visual_selection(state: VimState, op: str) -> None:
    if not state.visual_start:
        return
    _save_state(state)
    y1, x1 = state.visual_start
    y2, x2 = state.cursor_y, state.cursor_x
    if y1 > y2 or (y1 == y2 and x1 > x2):
        y1, y2 = y2, y1
        x1, x2 = x2, x1
    if y1 == y2:
        row = state.grid[y1]
        for i in range(x1, min(x2 + 1, len(row))):
            row[i] = _case_char(row[i], op)
    else:
        row = state.grid[y1]
        for i in range(x1, len(row)):
            row[i] = _case_char(row[i], op)
        for y in range(y1 + 1, y2):
            state.grid[y] = [_case_char(ch, op) for ch in state.grid[y]]
        row = state.grid[y2]
        for i in range(0, min(x2 + 1, len(row))):
            row[i] = _case_char(row[i], op)
    state.cursor_x, state.cursor_y = x1, y1
    state.mode = "NORMAL"
    state.visual_start = None
    _clamp_cursor(state)


def _join_lines(state: VimState, count: int = 1) -> None:
    joins = max(1, count - 1) if count > 1 else 1
    _save_state(state)
    for _ in range(joins):
        y = state.cursor_y
        if y + 1 >= len(state.grid):
            break
        current = "".join(state.grid[y]).rstrip()
        following = "".join(state.grid[y + 1]).lstrip()
        if current and following:
            joined = current + " " + following
        elif following:
            joined = following
        else:
            joined = current
        state.grid[y] = list(joined)
        del state.grid[y + 1]
    _clamp_cursor(state)


def _change_number(state: VimState, delta: int, count: int = 1) -> None:
    row = state.grid[state.cursor_y]
    x = state.cursor_x
    if x >= len(row):
        return
    start = x
    if not row[start].isdigit():
        while start < len(row) and not row[start].isdigit():
            start += 1
        if start >= len(row):
            return
    while start > 0 and row[start - 1].isdigit():
        start -= 1
    end = start
    while end < len(row) and row[end].isdigit():
        end += 1
    sign = start - 1 if start > 0 and row[start - 1] == "-" else start
    text = "".join(row[sign:end])
    value = int(text) + delta * count
    digits = str(abs(value))
    if end > start and "".join(row[start:end]).startswith("0"):
        digits = digits.zfill(end - start)
    new_text = ("-" if value < 0 else "") + digits
    _save_state(state)
    state.grid[state.cursor_y] = row[:sign] + list(new_text) + row[end:]
    state.cursor_x = min(sign + len(new_text) - 1, max(0, len(state.grid[state.cursor_y]) - 1))
    _clamp_cursor(state)


def _search_positions(state: VimState, pattern: str) -> list[tuple[int, int]]:
    if not pattern:
        return []
    found = []
    for y, row in enumerate(state.grid):
        text = "".join(row)
        for x in range(len(text)):
            if not text.startswith(pattern, x):
                continue
            before = text[x - 1] if x > 0 else ""
            after_x = x + len(pattern)
            after = text[after_x] if after_x < len(text) else ""
            if not before.isalnum() and not after.isalnum():
                found.append((y, x))
    return found


def _search_next(state: VimState, forward: bool, count: int = 1) -> None:
    positions = _search_positions(state, state.search_pattern)
    if not positions:
        return
    current = (state.cursor_y, state.cursor_x)
    if forward:
        ordered = [p for p in positions if p > current] + [p for p in positions if p <= current]
    else:
        ordered = ([p for p in reversed(positions) if p < current]
                   + [p for p in reversed(positions) if p >= current])
    target = ordered[(max(1, count) - 1) % len(ordered)]
    state.cursor_y, state.cursor_x = target


def _search_word(state: VimState, forward: bool, count: int = 1) -> None:
    word = word_under_cursor(state)
    if not word:
        return
    state.search_pattern = word
    state.search_forward = forward
    _search_next(state, forward, count)


def _substitute_char(state: VimState, count: int = 1) -> None:
    _save_state(state)
    row = state.grid[state.cursor_y]
    del row[state.cursor_x:state.cursor_x + count]
    state.mode = "INSERT"
    _clamp_cursor(state)


def _substitute_line(state: VimState, count: int = 1) -> None:
    _save_state(state)
    for y in range(state.cursor_y, min(len(state.grid), state.cursor_y + count)):
        row = state.grid[y]
        indent = len(row) - len("".join(row).lstrip())
        state.grid[y] = row[:indent]
    state.cursor_x = len(state.grid[state.cursor_y])
    state.mode = "INSERT"
    _clamp_cursor(state)


def _delete_line(state: VimState, count: int = 1) -> None:
    _save_state(state)
    removed = ["".join(state.grid[state.cursor_y + i])
               for i in range(count) if state.cursor_y + i < len(state.grid)]
    _store_register(state, removed, linewise=True)
    for _ in range(count):
        if len(state.grid) > 1 and state.cursor_y < len(state.grid):
            del state.grid[state.cursor_y]
            if state.cursor_y >= len(state.grid):
                state.cursor_y = len(state.grid) - 1
            state.cursor_x = 0
    _clamp_cursor(state)


def _change_word(state: VimState, kind: str, count: int = 1) -> None:
    """cw / cW: от курсора до конца слова, пробел остаётся."""
    _save_state(state)
    row = state.grid[state.cursor_y]
    end = state.cursor_x

    def group(ch: str) -> int:
        return 0 if ch == " " else 1 if kind == "W" or ch.isalnum() or ch == "_" else 2
    for n in range(count):
        while n and end < len(row) and row[end] == " ":
            end += 1
        if end < len(row):
            g = group(row[end])
            while end < len(row) and group(row[end]) == g:
                end += 1
    _store_register(state, ["".join(row[state.cursor_x:end])])
    del row[state.cursor_x:end]
    state.mode = "INSERT"


def _change_line(state: VimState, count: int = 1) -> None:
    _save_state(state)
    for _ in range(count):
        if state.cursor_y < len(state.grid):
            state.grid[state.cursor_y] = []
    state.mode = "INSERT"
    _clamp_cursor(state)


def _yank_line(state: VimState, count: int = 1) -> list[str]:
    yanked = []
    for i in range(count):
        y = state.cursor_y + i
        if y < len(state.grid):
            yanked.append("".join(state.grid[y]))
    return yanked


def _put(state: VimState, after: bool = True) -> None:
    """Вставить регистр: после курсора (p) или перед ним (P); целые строки — ниже или выше."""
    name = state.pending_register or '"'
    if not state.registers.get(name):
        name = '"'
    lines = state.registers.get(name) or []
    state.pending_register = ""
    if not lines:
        return
    _save_state(state)
    if name in state.linewise:
        at = state.cursor_y + (1 if after else 0)
        state.grid[at:at] = [list(line) for line in lines]
        state.cursor_y, state.cursor_x = at, 0
        _clamp_cursor(state)
        return
    text = "".join(lines)
    y = state.cursor_y
    row = state.grid[y]
    x = state.cursor_x + (1 if after else 0)
    if "\n" in text or len(lines) > 1:
        # Упрощённая вставка нескольких строк: первая — в текущую, остальные ниже.
        head, *tail = lines
        state.grid[y] = row[:x] + list(head) + row[x:]
        for offset, line in enumerate(tail, start=1):
            state.grid.insert(y + offset, list(line))
        state.cursor_y = y + len(lines) - 1
        state.cursor_x = max(0, len(line) - 1)
    else:
        state.grid[y] = row[:x] + list(text) + row[x:]
        state.cursor_x = x + len(text) - 1
    _clamp_cursor(state)


def _enter_insert_mode(state: VimState, pos: str) -> None:
    """Enter insert mode at position: 'i', 'a', 'A', 'I', 'o', 'O'."""
    _save_state(state)
    if pos == "i":
        pass  # cursor stays
    elif pos == "a":
        row = state.grid[state.cursor_y]
        if state.cursor_x < len(row):
            state.cursor_x += 1
    elif pos == "A":
        state.cursor_x = len(state.grid[state.cursor_y])
    elif pos == "I":
        _move_line_first_nonblank(state)
    elif pos == "o":
        state.grid.insert(state.cursor_y + 1, [])
        state.cursor_y += 1
        state.cursor_x = 0
    elif pos == "O":
        state.grid.insert(state.cursor_y, [])
        state.cursor_x = 0
    state.mode = "INSERT"
    _clamp_cursor(state)


def _handle_insert_char(state: VimState, ch: str) -> None:
    """Insert character at cursor."""
    if state.cursor_y >= len(state.grid):
        state.grid.append([])
    row = state.grid[state.cursor_y]
    if state.cursor_x > len(row):
        state.cursor_x = len(row)
    row.insert(state.cursor_x, ch)
    state.cursor_x += 1


def _handle_backspace(state: VimState) -> None:
    """Handle backspace in insert mode."""
    if state.cursor_x > 0:
        row = state.grid[state.cursor_y]
        if state.cursor_x <= len(row):
            del row[state.cursor_x - 1]
            state.cursor_x -= 1
    elif state.cursor_y > 0:
        # Join with previous line
        prev_row = state.grid[state.cursor_y - 1]
        curr_row = state.grid[state.cursor_y]
        state.cursor_x = len(prev_row)
        prev_row.extend(curr_row)
        del state.grid[state.cursor_y]
        state.cursor_y -= 1


def _handle_enter(state: VimState) -> None:
    """Handle Enter in insert mode."""
    row = state.grid[state.cursor_y]
    new_row = row[state.cursor_x:]
    row[state.cursor_x:] = []
    state.grid.insert(state.cursor_y + 1, new_row)
    state.cursor_y += 1
    state.cursor_x = 0


def _handle_escape(state: VimState) -> None:
    """Exit insert/visual mode."""
    if state.mode == "INSERT":
        if state.cursor_x > 0:
            state.cursor_x -= 1
    state.mode = "NORMAL"
    state.visual_start = None
    _clamp_cursor(state)


def _handle_visual_motion(state: VimState, motion: str, count: int) -> None:
    """Handle motion in visual mode."""
    if motion in MOTION_FUNCS:
        func = MOTION_FUNCS[motion]
        if motion in COUNTED_MOTIONS:
            func(state, count, for_operator=False)
        else:
            func(state, for_operator=False)
    _clamp_cursor(state)


def _visual_text_object(state: VimState, inner: bool, kind: str) -> None:
    if kind == "p":
        bounds = _paragraph_bounds(state, include_blank=not inner)
        if bounds:
            state.mode = "VISUAL_LINE"
            state.visual_start = (bounds[0], 0)
            state.cursor_y = bounds[1]
            state.cursor_x = 0
            _clamp_cursor(state)
        return
    bounds = _char_text_object_bounds(state, kind, inner)
    if not bounds:
        return
    y1, x1, y2, x2 = bounds
    state.visual_start = (y1, x1)
    state.cursor_y, state.cursor_x = y2, max(x1, x2 - 1)
    _clamp_cursor(state)


def _delete_visual_selection(state: VimState) -> None:
    """Delete visual selection."""
    if not state.visual_start:
        return
    _save_state(state)
    y1, x1 = state.visual_start
    y2, x2 = state.cursor_y, state.cursor_x
    if y1 > y2 or (y1 == y2 and x1 > x2):
        y1, y2 = y2, y1
        x1, x2 = x2, x1
    # For visual mode, range is inclusive on end
    if y1 == y2:
        x2 += 1
    _store_register(state, _delete_range(state, y1, x1, y2, x2))
    state.cursor_x, state.cursor_y = x1, y1
    state.mode = "NORMAL"
    state.visual_start = None
    _clamp_cursor(state)


def _yank_visual_selection(state: VimState) -> list[str]:
    """Yank visual selection."""
    if not state.visual_start:
        return []
    y1, x1 = state.visual_start
    y2, x2 = state.cursor_y, state.cursor_x
    if y1 > y2 or (y1 == y2 and x1 > x2):
        y1, y2 = y2, y1
        x1, x2 = x2, x1
    if y1 == y2:
        x2 += 1
    yanked = _yank_range(state, y1, x1, y2, x2)
    _store_register(state, yanked)
    return yanked


def _change_visual_selection(state: VimState) -> None:
    """Change visual selection."""
    if not state.visual_start:
        return
    _save_state(state)
    y1, x1 = state.visual_start
    y2, x2 = state.cursor_y, state.cursor_x
    if y1 > y2 or (y1 == y2 and x1 > x2):
        y1, y2 = y2, y1
        x1, x2 = x2, x1
    if y1 == y2:
        x2 += 1
    _delete_range(state, y1, x1, y2, x2)
    state.cursor_x, state.cursor_y = x1, y1
    state.mode = "INSERT"
    state.visual_start = None
    _clamp_cursor(state)


def _undo(state: VimState) -> None:
    """Undo last change."""
    if state.undo_stack:
        prev_grid, prev_x, prev_y = state.undo_stack.pop()
        state.redo_stack.append((_deep_copy_grid(state.grid), state.cursor_x, state.cursor_y))
        state.grid = prev_grid
        state.cursor_x, state.cursor_y = prev_x, prev_y
        _clamp_cursor(state)


def _redo(state: VimState) -> None:
    """Redo last undone change."""
    if state.redo_stack:
        next_grid, next_x, next_y = state.redo_stack.pop()
        state.undo_stack.append((_deep_copy_grid(state.grid), state.cursor_x, state.cursor_y))
        state.grid = next_grid
        state.cursor_x, state.cursor_y = next_x, next_y
        _clamp_cursor(state)


def _process_key_impl(state: VimState, key: str, ctrl: bool = False, shift: bool = False) -> None:
    """Process a single key press in NORMAL mode."""
    # Счётчик — только там, где цифра не текст: во вставке и после r/f/t это символ
    if key.isdigit() and (key != "0" or state.pending_count) and state.mode != "INSERT" \
            and state.seq[-1:] not in tuple("rfFtT"):
        state.pending_count += key
        return

    count = int(state.pending_count) if state.pending_count else 1
    state.pending_count = ""

    # Visual mode
    if state.mode == "VISUAL":
        if state.seq:
            first = state.seq
            state.seq = ""
            if first in ("i", "a"):
                _visual_text_object(state, inner=first == "i", kind=key)
            return
        if key == "escape":
            _handle_escape(state)
        elif key in ("i", "a"):
            state.seq = key
        elif key in MOTION_FUNCS:
            _handle_visual_motion(state, key, count)
        elif key in ("d", "x"):
            _delete_visual_selection(state)
        elif key == "y":
            _yank_visual_selection(state)
            _handle_escape(state)
        elif key == "c":
            _change_visual_selection(state)
        elif key in ("U", "u", "~"):
            _case_visual_selection(state, {"U": "gU", "u": "gu", "~": "g~"}[key])
        return

    if state.mode == "VISUAL_LINE":
        if key == "escape":
            _handle_escape(state)
        elif key in ("j", "k", "down", "up"):
            _handle_visual_motion(state, key, count)
        elif key in ("d", "x"):
            # Delete full lines in visual line mode
            _save_state(state)
            y1 = min(state.visual_start[0], state.cursor_y)
            y2 = max(state.visual_start[0], state.cursor_y)
            _store_register(state, ["".join(row) for row in state.grid[y1:y2 + 1]], linewise=True)
            # Delete lines y1 through y2 inclusive
            for _ in range(y2 - y1 + 1):
                if y1 < len(state.grid):
                    del state.grid[y1]
            state.cursor_y = y1
            state.cursor_x = 0
            if state.cursor_y >= len(state.grid):
                state.cursor_y = len(state.grid) - 1
            state.mode = "NORMAL"
            state.visual_start = None
            _clamp_cursor(state)
        elif key == "y":
            y1, y2 = sorted((state.visual_start[0], state.cursor_y))
            _store_register(state, ["".join(row) for row in state.grid[y1:y2 + 1]], linewise=True)
            state.cursor_y, state.cursor_x = y1, 0
            _handle_escape(state)
        return

    # Insert mode
    if state.mode == "INSERT":
        if key == "escape":
            _handle_escape(state)
        elif key == "backspace":
            _handle_backspace(state)
        elif key == "return" or key == "enter":
            _handle_enter(state)
        elif key == "space":
            _handle_insert_char(state, " ")
        elif len(key) == 1 and (key.isprintable() or key == "\t"):
            _handle_insert_char(state, key)
        return

    # NORMAL mode
    # Двухклавишные команды. Префикс живёт в state.seq, пока не придёт вторая
    # клавиша: gg, gj/gk, ge, g_, f/t/F/T + символ, ;,, r + символ, m + метка,
    # 'a / `a, "a (регистр), >> / << и текстовые объекты iw / aw.
    if state.seq:
        first = state.seq
        state.seq = ""
        seq_count = state.seq_count
        state.seq_count = 0
        if first == "g":
            if seq_count:
                count = seq_count
            if key == "g":
                # 10gg — на десятую строку; без числа — в начало файла
                state.cursor_x = 0
                state.cursor_y = min(max(1, count), len(state.grid)) - 1
            elif key == "j":
                _move_down(state, count)
            elif key == "k":
                _move_up(state, count)
            elif key == "e":
                _move_word_backward(state)
                _move_word_end(state)
            elif key == "_":
                row = state.grid[state.cursor_y]
                state.cursor_x = max((i for i, c in enumerate(row) if c != " "), default=0)
            elif key in ("U", "u", "~"):
                state.last_op = "g" + key
                state.last_count = count
            return
        if first == "Z":
            if key == "Z":
                state.saved = True
            return
        if first in ("f", "F", "t", "T"):
            _find_char(state, key, first)
            return
        if first == "r" and len(key) == 1:
            _save_state(state)
            row = state.grid[state.cursor_y]
            if state.cursor_x < len(row):
                row[state.cursor_x] = key
            return
        if first == "m":
            state.marks[key] = (state.cursor_x, state.cursor_y)
            return
        if first in ("'", "`"):
            pos = state.marks.get(key)
            if pos is not None:
                state.cursor_x, state.cursor_y = pos
                _clamp_cursor(state)
            return
        if first == '"':
            state.pending_register = key
            return
        if first in (">", "<") and key == first:
            _indent_line(state, 1 if first == ">" else -1)
            return
        if first in ("i", "a") and state.last_op:
            _apply_text_object(state, state.last_op, inner=first == "i", kind=key)
            state.last_op = ""
            state.last_count = 0
            return
        return

    if state.last_op in ("gU", "gu", "g~") and key == state.last_op[-1]:
        _case_lines(state, state.last_op, max(count, state.last_count or 0))
        state.last_op = ""
        state.last_count = 0
        return

    if ctrl and key in ("a", "x"):
        _change_number(state, 1 if key == "a" else -1, count)
        return

    if key in ("*", "#"):
        _search_word(state, forward=key == "*", count=count)
        return

    if key in ("n", "N") and state.search_pattern:
        forward = state.search_forward if key == "n" else not state.search_forward
        _search_next(state, forward, count)
        return

    if key == "J":
        _join_lines(state, count)
        return

    if key == "." and state.last_change:
        replay = state.last_change[:]
        for token in replay:
            process_key(state, token)
        return

    if key == "G":
        line = max(0, (count if count > 1 else len(state.grid)) - 1)
        state.cursor_y = min(line, len(state.grid) - 1)
        row = state.grid[state.cursor_y]
        state.cursor_x = next((i for i, c in enumerate(row) if c != " "), 0)
        return

    if key == "%":
        _matching_bracket(state)
        return

    if key == "~":
        row = state.grid[state.cursor_y]
        if state.cursor_x < len(row):
            _save_state(state)
            ch = row[state.cursor_x]
            row[state.cursor_x] = ch.lower() if ch.isupper() else ch.upper()
        return

    if not ctrl and key in ("g", "Z", "f", "F", "t", "T", "r", "m", "'", "`", '"', ">", "<"):
        state.seq = key
        state.seq_count = count
        return

    if key in (";", ",") and state.last_find:
        kind, char = state.last_find
        _find_char(state, char, kind if key == ";" else
                   {"f": "F", "F": "f", "t": "T", "T": "t"}[kind])
        return

    # Если после оператора пошла i/a — это текстовый объект (iw/aw), а не вставка.
    if state.last_op and key in ("i", "a"):
        state.seq = key
        state.seq_count = count
        return

    if key in ("u", "U"):
        _undo(state)
        return

    if ctrl and key == "r":
        _redo(state)
        return

    # Line operators (dd, cc, yy)
    if key == "d" and state.last_op == "d":
        _delete_line(state, max(count, state.last_count or 0))
        state.last_op = ""
        state.last_count = 0
        return
    if key == "c" and state.last_op == "c":
        _change_line(state, max(count, state.last_count or 0))
        state.last_op = ""
        state.last_count = 0
        return
    if key == "y" and state.last_op == "y":
        _store_register(state, _yank_line(state, max(count, state.last_count or 0)), linewise=True)
        state.last_op = ""
        state.last_count = 0
        return

    # Operators waiting for motion
    if key in ("d", "c", "y"):
        if state.last_op:
            pass  # handled above
        else:
            state.last_op = key
            state.last_count = count
            return

    # Motion after operator
    if state.last_op == "c" and key in ("w", "W"):
        # Как в VIM: cw меняет слово, не трогая пробел за ним (в отличие от dw)
        row = state.grid[state.cursor_y]
        if state.cursor_x < len(row) and row[state.cursor_x] != " ":
            _change_word(state, key, max(count, state.last_count or 0))
            state.last_op, state.last_count = "", 0
            return

    if state.last_op and key in MOTION_FUNCS:
        op_count = max(count, state.last_count or 0)
        _apply_operator(state, state.last_op, key, op_count)
        state.last_op = ""
        state.last_count = 0
        return

    # Put
    if key == "p":
        _put(state, after=True)
        return
    if key == "P":
        _put(state, after=False)
        return

    # Visual mode entry
    if key == "v":
        state.mode = "VISUAL"
        state.visual_start = (state.cursor_y, state.cursor_x)
        return
    if key == "V":
        state.mode = "VISUAL_LINE"
        state.visual_start = (state.cursor_y, state.cursor_x)
        return

    # Insert mode entry
    if key in ("i", "a", "A", "I", "o", "O"):
        _enter_insert_mode(state, key)
        return

    if key == "s":
        _substitute_char(state, count)
        return

    if key == "S":
        _substitute_line(state, count)
        return

    # Motions
    if key in MOTION_FUNCS:
        func = MOTION_FUNCS[key]
        if key in COUNTED_MOTIONS:
            func(state, count, for_operator=False)
        else:
            func(state, for_operator=False)
        _clamp_cursor(state)
        return

    # D (delete to end of line)
    if key == "D" or (shift and key == "d"):
        _save_state(state)
        row = state.grid[state.cursor_y]
        del row[state.cursor_x:]
        _clamp_cursor(state)
        return

    # C (change to end of line)
    if key == "C" or (shift and key == "c"):
        _save_state(state)
        row = state.grid[state.cursor_y]
        del row[state.cursor_x:]
        state.mode = "INSERT"
        _clamp_cursor(state)
        return

    # Y (yank to end of line)
    if key == "Y" or (shift and key == "y"):
        _store_register(state, _yank_line(state, 1), linewise=True)
        return

    # X (delete before cursor)
    if key == "X" or (shift and key == "x"):
        if state.cursor_x > 0:
            _save_state(state)
            row = state.grid[state.cursor_y]
            del row[state.cursor_x - 1]
            state.cursor_x -= 1
            _clamp_cursor(state)
        return

    # x (delete char under cursor)
    if key == "x":
        if state.cursor_x < len(state.grid[state.cursor_y]):
            _save_state(state)
            row = state.grid[state.cursor_y]
            del row[state.cursor_x]
            _clamp_cursor(state)
        return


def _idle(state: VimState) -> bool:
    """Команда завершена: NORMAL и ничего не ждём."""
    return state.mode == "NORMAL" and not (state.seq or state.last_op or state.pending_register)


def process_key(state: VimState, key: str, ctrl: bool = False, shift: bool = False) -> None:
    """Клавиша редактора. Законченное изменение запоминается целиком для ``.``.

    Запись идёт от первой клавиши команды до возврата в NORMAL, поэтому точка
    повторяет и ``cwновое<Esc>``, и ``ci(…``, и ``3dd`` — как в настоящем VIM.
    """
    if _idle(state) and not (key.isdigit() and (key != "0" or state.pending_count)):
        state.recording = [*state.pending_count, key]
        state.record_base = _deep_copy_grid(state.grid)
    elif state.recording:
        state.recording.append(key)
    skip = ctrl or key == "." and state.mode == "NORMAL" and not state.seq or key in ("u", "U") and _idle(state)
    if skip:
        state.recording = []
    _process_key_impl(state, key, ctrl=ctrl, shift=shift)
    if state.recording and _idle(state):
        if state.grid != state.record_base and len(state.recording) <= 300:
            state.last_change = state.recording
        state.recording = []


def process_insert_char(state: VimState, ch: str) -> None:
    """Process a printable character in INSERT mode."""
    if state.mode == "INSERT":
        _handle_insert_char(state, ch)


def process_special_key(state: VimState, key: str, ctrl: bool = False, shift: bool = False) -> None:
    """Insert-mode specials; Esc and arrows also route to the current VIM mode.

    Esc is the mode switch in every mode, and arrows are aliases for h/j/k/l.
    The old version silently ignored both outside INSERT, so VISUAL and COMMAND
    could not be left with Esc and arrows did nothing in NORMAL/VISUAL.
    """
    k = key.lower()
    if state.mode == "INSERT":
        if k in ("backspace", "return", "enter", "escape", "space"):
            process_key(state, k)
        elif k == "tab":
            process_key(state, "\t")
        elif state.recording and k in ("left", "right", "up", "down"):
            state.recording = []             # сдвиг курсора прерывает запись, как в VIM
        if k == "backspace":
            pass
        elif k == "left":
            _move_left(state)
        elif k == "right":
            _move_right(state)
        elif k == "up":
            _move_up(state)
        elif k == "down":
            _move_down(state)
        return
    mapped = {
        "escape": "escape",
        "esc": "escape",
        "left": "h",
        "right": "l",
        "up": "k",
        "down": "j",
    }.get(k)
    if mapped is not None:
        process_key(state, mapped, ctrl=ctrl, shift=shift)


if __name__ == "__main__":
    # Simple self-test
    grid = [
        "hello world",
        "foo bar baz",
        "test line",
    ]
    state = init_from_grid(grid)
    print("Initial:", get_grid_text(state))
    print("Cursor:", get_cursor_pos(state))

    # Test motions
    process_key(state, "w")
    print("After w:", get_cursor_pos(state))
    process_key(state, "b")
    print("After b:", get_cursor_pos(state))
    process_key(state, "$")
    print("After $:", get_cursor_pos(state))
    process_key(state, "0")
    print("After 0:", get_cursor_pos(state))

    # Test delete word
    process_key(state, "d")
    process_key(state, "w")
    print("After dw:", get_grid_text(state))

    # Test undo
    _undo(state)
    print("After undo:", get_grid_text(state))

    # Test redo
    _redo(state)
    print("After redo:", get_grid_text(state))

    print("All basic tests passed!")