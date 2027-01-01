"""Смена скина, вида и масштаба без перезапуска программы и без повторного входа.

Кабина пересобирается внутри того же окна: старые виджеты, таймеры и привязки снимаются,
палитра и подписи обновляются, интерфейс строится заново. Пилот, радио, начатый полёт и
открытая вкладка остаются. Раньше вместо этого запускался новый процесс, и пилот с кодом
доступа каждый раз проходил вход.
"""
from __future__ import annotations

import sys
import tkinter as tk

from stamina import live, theme
from stamina.i18n import t as _t
from stamina.theme import blend, px

#: Что переживает пересборку. Остальные поля кабины создаются заново.
KEEP = ("store", "translator", "_fullscreen", "_fs_restore", "_last_action", "_last_bridge",
        "_rebuild_hooks")


def remember(app) -> None:
    """Запомнить чистое окно сразу после создания: к этому состоянию вернёмся при пересборке."""
    app._skin_base = {
        "attrs": set(vars(app)) | {"_skin_base"},
        "commands": set(app._tclCommands or ()),
        "binds": {tag: _binds(app, tag) for tag in ("all", ".")},
    }
    app._rebuild_hooks = []


def _binds(app, tag: str) -> dict:
    return {seq: app.tk.call("bind", tag, seq) for seq in app.tk.splitlist(app.tk.call("bind", tag))}


class Veil(tk.Toplevel):
    """Шторка поверх окна на время пересборки: вместо мелькания — имя нового скина."""

    def __init__(self, app) -> None:
        super().__init__(app, bg=theme.BG)
        self.withdraw()
        self.overrideredirect(True)
        w, h = app.winfo_width(), app.winfo_height()
        self.geometry(f"{w}x{h}+{app.winfo_rootx()}+{app.winfo_rooty()}")
        box = tk.Frame(self, bg=theme.BG)
        box.place(relx=0.5, rely=0.5, anchor="center")
        from stamina import i18n
        tk.Label(box, text=theme.theme_display_name(lang=i18n.language()), bg=theme.BG, fg=theme.AMBER,
                 font=theme.font(24, True)).pack()
        tk.Frame(box, bg=blend(theme.BG, theme.CYAN, 0.6), height=px(2), width=px(180)).pack(pady=px(10))
        tk.Label(box, text=_t("Меняем облик, всё остаётся на своих местах"), bg=theme.BG, fg=theme.MUTED,
                 font=theme.font(10)).pack()
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass
        self.deiconify()
        self.update_idletasks()


def _flight(app) -> dict | None:
    """Текущий полёт мостика: текст, место, счётчики. None — лететь нечего."""
    br = app.screens.get("bridge")
    eng = getattr(br, "engine", None)
    if eng is None:
        return None
    done = br.state == "done" or eng.finished
    if not done:
        br.leave_current()          # как при уходе с мостика: заход в журнал, груз в session.json
    import time
    return {"text": br._full_text or eng.text, "meta": dict(br.meta), "engine": eng, "done": done,
            "index": br._full_index(), "elapsed": eng.elapsed(time.perf_counter())}


def _restore_flight(app, f: dict) -> None:
    from stamina.session_storage import SessionState
    eng, meta = f["engine"], f["meta"]
    resume = None
    if not f["done"] and f["index"] > 0:
        resume = SessionState(text=f["text"], index=f["index"], typed=eng.typed, errors=eng.errors,
                              elapsed=f["elapsed"], case_sensitive=eng.case_sensitive)
    title, subtitle = meta["title"], meta["subtitle"]
    if meta.get("mission"):
        title, subtitle = app.mission_labels(meta["mission"])     # подписи — словами нового скина
    br = app.screens["bridge"]
    sound, app.sound.enabled = app.sound.enabled, False           # это не новый старт
    try:
        br.start(f["text"], mode=meta["mode"], title=title, subtitle=subtitle, mission=meta.get("mission"),
                 resume=resume, original=meta.get("original") or "", case_sensitive=eng.case_sensitive,
                 process=meta.get("process"))
    finally:
        app.sound.enabled = sound
    if resume is not None:
        new = br.engine
        new.key_stats, new.streak, new.best_streak = eng.key_stats, eng.streak, eng.best_streak


def busy(app) -> bool:
    """Орион отвечает или его исполнитель работает: ответ придёт в открытый экран, не рвём."""
    scr = (getattr(app, "screens", None) or {}).get("orion")
    return bool(getattr(scr, "_busy", False) or getattr(scr, "_job_busy", False))


def request(app) -> None:
    """Пересобрать кабину, как только закончится обработка текущего нажатия (и ответ Ориона)."""
    job = getattr(app, "_reskin_job", None)
    if job is not None:
        app.after_cancel(job)
        app._reskin_job = None
    if busy(app):
        app.set_status(_t("Облик сменится, как только Орион закончит ответ"), theme.AMBER)
        app._reskin_job = app.after(700, lambda: request(app))
        return
    app._reskin_job = app.after(1, lambda: rebuild(app))


def _strip(app, veil) -> None:
    """Снять с окна всё прежнее: виджеты, таймеры, привязки, команды."""
    from stamina import zen_mode
    for widget, _mode in list(zen_mode._ACTIVE.values()):
        try:
            zen_mode.exit_zen(widget)
        except tk.TclError:
            pass
    if getattr(app, "zen", None) is not None and app.zen.on:
        app.zen.overlay.carry_to_bridge()
    if getattr(app, "idle", None) is not None and app.idle.show is not None:
        app.idle.show.close()
    call = getattr(app, "voice_call", None)
    if call is not None and call.active():
        call.toggle()
    player = getattr(getattr(app, "guide", None), "player", None)
    if player is not None:
        player.stop()
    app.orion_link_watcher.stop()
    if getattr(app, "_stall_stop", None) is not None:
        app._stall_stop.set()
    if sys.platform != "win32":
        from stamina import tk_gc
        tk_gc.uninstall()


def _drop_dead_commands(app) -> None:
    """Команда таймера могла исчезнуть раньше виджета (after_cancel с другого виджета):
    ``destroy()`` на такой записи бросает TclError и обрывает разбор дерева на середине."""
    alive = set(app.tk.splitlist(app.tk.call("info", "commands")))
    stack = list(app.winfo_children())
    while stack:
        w = stack.pop()
        stack.extend(w.children.values())
        if w._tclCommands:
            w._tclCommands = [n for n in w._tclCommands if n in alive]


def tear_down(app, destroy) -> None:
    """``destroy()``, который доходит до конца. Команда может умереть и во время разбора — от таймера,
    который снял уже закрытый сосед. Чистим записи и продолжаем с того же места: разобранного в дереве уже нет."""
    for _ in range(50):
        _drop_dead_commands(app)
        try:
            return destroy()
        except tk.TclError as exc:
            if "can't delete Tcl command" not in str(exc):
                raise
    destroy()


def _wipe(app, veil) -> None:
    for w in list(app.winfo_children()):
        if w is not veil:
            tear_down(app, w.destroy)
    for job in app.tk.splitlist(app.tk.call("after", "info")):
        try:
            app.after_cancel(job)
        except tk.TclError:
            pass
    base = app._skin_base
    for tag, was in base["binds"].items():
        for seq in _binds(app, tag):
            app.tk.call("bind", tag, seq, was.get(seq, ""))
    for name in list(app._tclCommands or ()):
        if name not in base["commands"]:
            app.deletecommand(name)
    kept = {k: vars(app)[k] for k in KEEP if k in vars(app)}
    for k in list(vars(app)):
        if k not in base["attrs"]:
            del vars(app)[k]
    vars(app).update(kept)
    theme._listeners.clear()          # слушатели — только виджеты кабины, они уничтожены
    from stamina.radio.engine import get_engine
    eng = get_engine()
    eng._listeners.clear()
    eng._drain_job = None             # таймер снят вместе с остальными; новая плашка заведёт его


def rebuild(app) -> None:
    """Применить настройки облика (скин, вид, оболочка, масштаб) к открытой кабине."""
    place = app.snapshot_place()
    work_open = bool(getattr(app, "_xp_work_open", False)) or app._layout != "experienced"
    _strip(app, None)
    flight = _flight(app)
    cargo = app.screens["cargo"]
    draft = (cargo._get(), getattr(cargo, "_original", None))
    docs = app.screens.get("docs")
    if docs is not None:
        docs.save_now()
    app._save_all(keep_radio=True)
    st = app.store.settings
    theme.set_ui_scale(st.get("ui_scale", "M"))
    theme.load_theme(st.get("skin", "spaceship"), apply_ui=False, root=app)
    live.refresh()
    veil = Veil(app) if app.winfo_viewable() else None
    size = app.geometry() if app.state() == "normal" else None
    app.pack_propagate(False)         # пустое на миг окно не должно сжаться под содержимое
    try:
        _wipe(app, veil)
        app._assemble(again=True)
        if size is not None:
            app.geometry(size)
        app.screens["cargo"]._original = draft[1]
        app.screens["cargo"]._set(draft[0])
        if flight is not None:
            _restore_flight(app, flight)
        if place is not None:
            app.restore_place(place)
        else:
            app.show("bridge")
        if app._layout == "experienced" and work_open:
            from stamina.ui.experienced import open_work
            app.update_idletasks()        # ленты берут размеры у уже разложенного холста
            open_work(app)
        app.apply_settings()
        app._restore_mini_chat()          # окно личной переписки было открыто — вернуть
        for hook in app._rebuild_hooks:
            hook()
        app.update_idletasks()
    finally:
        if veil is not None:
            veil.destroy()
    app.focus_set()
