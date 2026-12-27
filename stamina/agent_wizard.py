"""«Заселить ИИ-агента» — мастер для тех, кто с ИИ-агентами раньше не работал.

Правило окна: на каждом экране одна главная кнопка и ни одного технического термина.
Кнопка сама меняется по ходу дела: установить → войти → проверить. Поля вроде адреса
API живут в прежнем окне ``agent_dialog`` — сюда ведёт «Настроить вручную».

Агент попадает на борт только после ответа на проверочный вопрос. Свою копию
программы он меняет сразу: на компьютере пилота хозяин — пилот; запретить — одна кнопка в конце.
Только если на этом компьютере уже задан код владельца (``owner_key``), мастер его спросит.
"""
from __future__ import annotations

import queue
import threading
import tkinter as tk
import webbrowser

from stamina import agent_cli, agent_connect as ac, openrouter_login, orion, owner_key, theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.pilot_screens import Modal
from stamina.theme import AMBER, BG2, CYAN, GREEN, MUTED, PANEL, RED, TEXT, px

#: Сервисы, где ключ пилот копирует сам: (id, имя, страница ключа — пусто: сервис на этом компьютере)
KEY_SERVICES = (("gemini", "Google Gemini", "https://aistudio.google.com/apikey"),
                ("groq", "Groq", "https://console.groq.com/keys"),
                ("freellmapi", "FreeLLMAPI", "https://github.com/tashfeenahmed/freellmapi"))
POLL_MS = 150
WATCH_SEC = 2.0


def problem_text(code: str, detail: str = "") -> str:
    """Что случилось и что делать — без кодов и терминов."""
    if code == "rate":
        return _t("Бесплатный лимит сервиса на сейчас исчерпан. Попробуйте позже "
                  "или выберите другой вариант.")
    if code in ("cli_login", "auth", "no_key"):
        return _t("Сервис не узнал вас. Войдите ещё раз или проверьте ключ.")
    if code == "cli_model":
        return _t("Ваша подписка не даёт выбранную модель. Впишите другую в «Настройках модели».")
    if code == "cli_old":
        return _t("Программа сервиса устарела. Нажмите «Обновить».")
    if code in ("network", "timeout"):
        return _t("Сервис не ответил. Проверьте интернет и попробуйте ещё раз.")
    if code in ("no_cli", "cli_missing"):
        return _t("Программа сервиса ещё не установлена.")
    if code == "no_store":
        return _t("На этом компьютере нет защищённого хранилища ключей. Подробности — docs/LINUX.md.")
    return _t("Не получилось: {0}").format(detail or code)


class AgentWizard(Modal):
    """result — запись заселённого агента или None (пилот отложил)."""

    def __init__(self, master, *, pilot: str = "") -> None:
        super().__init__(master, _t("ЗАСЕЛИТЬ ИИ-АГЕНТА"), GREEN)
        self.pilot = pilot
        self.saved: dict | None = None
        self._q: queue.Queue = queue.Queue()
        self._cancel = threading.Event()
        self._turn = 0              # ответ потока со старого экрана не трогает новый
        self._watch = 0
        self.tool = ""
        self.model = tk.StringVar()
        self.key = tk.StringVar()
        self.wrap = px(460)
        self.bind("<Return>", lambda _e: self._press_main())
        self.main: HudButton | None = None
        self.home()
        self.after(POLL_MS, self._poll)

    # ------------------------------------------------------------ разметка
    def _page(self, title: str, text: str) -> None:
        self._turn += 1
        self._watch += 1
        self._cancel.set()
        self._cancel = threading.Event()
        for w in self.body.winfo_children():
            w.destroy()
        self.main = None
        self._say(title, fg=TEXT, size=13, bold=True)
        self._say(text, fg=MUTED)
        self.msg: tk.Label | None = None

    def _say(self, text: str, *, fg=None, size=10, bold=False, pad=4) -> tk.Label:
        lab = tk.Label(self.body, text=text, fg=TEXT if fg is None else fg, bg=PANEL, anchor="w",
                       justify="left", wraplength=self.wrap, font=theme.font(size, bold))
        lab.pack(fill=tk.X, pady=(px(pad), 0))
        return lab

    def _choice(self, title: str, text: str, command, color=None) -> None:
        HudButton(self.body, title, command, color=color or CYAN, height=42,
                  font_size=11).pack(fill=tk.X, pady=(px(12), 0))
        self._say(text, fg=MUTED, size=9, pad=2)

    def _main_button(self, text: str, command) -> None:
        self.main = HudButton(self.body, text, command, color=GREEN, height=46, font_size=12,
                              active=True)
        self.main.pack(fill=tk.X, pady=(px(14), 0))
        self.msg = self._say("", fg=AMBER, pad=8)

    def _foot(self, *extra, back=None) -> None:
        row = tk.Frame(self.body, bg=PANEL)
        row.pack(fill=tk.X, pady=(px(12), 0))
        if back is not None:
            HudButton(row, _t("‹ НАЗАД"), back, height=30, font_size=9).pack(side=tk.LEFT)
        for text, command in extra:
            HudButton(row, text, command, height=30, font_size=9).pack(side=tk.LEFT, padx=(px(6), 0))
        HudButton(row, _t("ПОЗЖЕ"), self.cancel, height=30, font_size=9).pack(side=tk.RIGHT)

    def _press_main(self) -> None:
        if self.main is not None and self.main._enabled:  # noqa: SLF001
            self.main.command()

    def _note(self, text: str, color=None) -> None:
        if self.msg is not None:
            self.msg.configure(text=text, fg=color or AMBER)

    # ------------------------------------------------------------ шаг 1: выбор
    def home(self) -> None:
        self._page(_t("Кто будет отвечать на борту?"),
                   _t("Пока с вами говорит гид: у него готовые шутки, факты и подсказки. "
                      "ИИ-агент понимает вопросы, а ещё меняет вашу копию программы, если вы попросите."))
        self._choice(_t("У МЕНЯ ЕСТЬ ПОДПИСКА"),
                     _t("ChatGPT или Claude. Доплачивать не нужно, расходуется лимит подписки."),
                     self.subscription, GREEN)
        self._choice(_t("БЕСПЛАТНО, БЕЗ РЕГИСТРАЦИИ"),
                     _t("Бесплатные модели OpenCode. Есть лимит сообщений."),
                     lambda: self.setup("opencode"), GREEN)
        self._choice(_t("ОНЛАЙН-СЕРВИС"),
                     _t("Ничего не устанавливать: вход через браузер. Агент отвечает на вопросы, "
                        "но менять программу не может."), self.online)
        self._foot((_t("НАСТРОИТЬ ВРУЧНУЮ"), self.manual))

    def subscription(self) -> None:
        self._page(_t("Какая у вас подписка?"),
                   _t("Вход откроется в окне самого сервиса. Пароль программа не видит и не хранит."))
        self._choice("CHATGPT", _t("Нужен тариф, в который входит Codex."),
                     lambda: self.setup("codex"), GREEN)
        self._choice("CLAUDE", _t("Нужен платный тариф: в бесплатном Claude Code нет."),
                     lambda: self.setup("claude"), GREEN)
        self._foot(back=self.home)

    # ------------------------------------------------------------ шаг 2: программа сервиса
    def setup(self, tool: str) -> None:
        self.tool = tool
        self.model.set("")
        spec = agent_cli.TOOLS[tool]
        text = _t("Нужна программа {0}. Кнопка ниже сама проведёт по шагам.").format(spec.title)
        if tool == "opencode":
            text += " " + _t("Не пишите агенту личные данные: бесплатные сервисы могут "
                             "сохранять сообщения.")
        self._page(spec.title, text)
        self.stage = self._say("", fg=CYAN, bold=True, pad=10)
        self._main_button(_t("СМОТРЮ, ЧТО УЖЕ ЕСТЬ…"), lambda: None)
        self.main.set_enabled(False)
        self._foot((_t("НАСТРОЙКИ МОДЕЛИ"), self._show_model), back=self.home)
        self.model_row = tk.Frame(self.body, bg=PANEL)
        self._look()

    def _show_model(self) -> None:
        """Для опытных: своя модель вместо обычной."""
        if self.model_row.winfo_manager():
            return
        tk.Label(self.model_row, text=_t("Модель (пусто — обычная для сервиса)"), fg=MUTED, bg=PANEL,
                 font=theme.font(8), anchor="w").pack(fill=tk.X)
        tk.Entry(self.model_row, textvariable=self.model, bg=BG2, fg=TEXT, insertbackground=TEXT,
                 relief="flat", font=theme.font(10)).pack(fill=tk.X, ipady=px(3))
        self.model_row.pack(fill=tk.X, pady=(px(8), 0))

    def _look(self) -> None:
        """Что уже сделано: программа есть? вошли? — следующий шаг выбирается сам."""
        tool = self.tool
        self._work("look", lambda: (bool(agent_cli.find(tool)), agent_cli.logged_in(tool)))

    def _show_step(self, state: tuple[bool, bool]) -> None:
        found, logged = state
        if not found:
            self.stage.configure(text=_t("Шаг 1 из 3 · Установка"))
            self._set_main(_t("УСТАНОВИТЬ"), self._install)
        elif not logged:
            self.stage.configure(text=_t("Шаг 2 из 3 · Вход"))
            self._set_main(_t("ВОЙТИ"), self._login)
        else:
            self._watch += 1
            self.stage.configure(text=_t("Шаг 3 из 3 · Проверка"))
            self._set_main(_t("ПРОВЕРИТЬ И ЗАСЕЛИТЬ"), self._check_tool)
            self._note(_t("Всё готово: осталось проверить, что агент отвечает."), GREEN)

    def _set_main(self, text: str, command) -> None:
        self.main.command = command
        self.main.set_text(text)
        self.main.set_enabled(True)

    def _install(self) -> None:
        command = agent_cli.install_command(self.tool)
        if command and agent_cli.open_console(command):
            self._note(_t("Открылось окно установки. Дождитесь конца — мастер сам перейдёт дальше."))
        else:
            webbrowser.open(agent_cli.TOOLS[self.tool].page)
            self._note(_t("Открыл страницу установки. Поставьте программу — мастер сам перейдёт дальше."))
        self._watch_step()

    def _login(self) -> None:
        if agent_cli.open_console(agent_cli.login_command(self.tool)):
            self._note(_t("Войдите в открывшемся окне. Мастер сам увидит, что вы вошли."))
        else:
            self._note(_t("Не удалось открыть окно входа. Выполните в терминале: {0}")
                       .format(agent_cli.login_command(self.tool)), RED)
        self._watch_step()

    def _watch_step(self) -> None:
        """Ждать, пока шаг выполнится в чужом окне: пилоту не нужно ничего подтверждать."""
        self._watch += 1
        mark, turn, tool, stop = self._watch, self._turn, self.tool, self._cancel
        before = bool(agent_cli.find(tool))

        def work() -> None:
            while not stop.wait(WATCH_SEC) and mark == self._watch:
                found = bool(agent_cli.find(tool))
                logged = found and agent_cli.logged_in(tool)
                if logged or found != before:
                    self._q.put((turn, "look", (found, logged)))
                    return
        threading.Thread(target=work, daemon=True).start()

    def _check_tool(self) -> None:
        tool, model = self.tool, self.model.get().strip()
        self._busy(_t("Спрашиваю агента… обычно это меньше минуты."))

        def work():
            use = model
            if tool == "opencode" and not use:
                use = next((m for m in agent_cli.opencode_models() if agent_cli.is_free(m)), "")
            rec = {"kind": "opencode" if tool == "opencode" else "cli", "model": use,
                   "name": {"codex": "ChatGPT", "claude": "Claude"}.get(tool, "OpenCode"),
                   "access": "observer" if owner_key.is_set() else "commander"}
            if tool != "opencode":
                rec["cli"] = tool
            return self._first_answer(rec, agent_cli.check)
        self._work("checked", work)

    def _update(self) -> None:
        """Старая версия: та же команда установки ставит свежую."""
        if agent_cli.open_console(agent_cli.install_command(self.tool)):
            self._note(_t("Открылось окно обновления. Когда оно закончит, нажмите кнопку ещё раз."))
        self._set_main(_t("ПРОВЕРИТЬ И ЗАСЕЛИТЬ"), self._check_tool)

    # ------------------------------------------------------------ шаг 2: онлайн-сервис
    def online(self) -> None:
        self._page("OpenRouter",
                   _t("Нажмите кнопку, войдите на сайте OpenRouter и разрешите доступ. "
                      "Бесплатные модели включатся сами. Не пишите агенту личные данные: "
                      "бесплатные сервисы могут сохранять сообщения."))
        self._main_button(_t("ВОЙТИ В OPENROUTER"), self._openrouter)
        self._foot((_t("У МЕНЯ КЛЮЧ ДРУГОГО СЕРВИСА"), self.keys), back=self.home)

    def _openrouter(self) -> None:
        self._busy(_t("Жду вас в браузере: войдите и разрешите доступ."))
        page, stop = _t("Готово. Вернитесь в Star Typing."), self._cancel

        def work():
            key = openrouter_login.login(page, cancel=stop)
            return self._try_key("openrouter", "OpenRouter", key)
        self._work("keyed", work)

    def keys(self) -> None:
        self._page(_t("Ключ какого сервиса у вас есть?"),
                   _t("Ключ — это длинный код со страницы сервиса. Он останется в защищённом "
                      "хранилище этого компьютера."))
        for sid, title, url in KEY_SERVICES:
            hint = {"gemini": _t("Бесплатный ключ от Google. Сообщения могут идти на обучение моделей."),
                    "groq": _t("Быстрые открытые модели."),
                    "freellmapi": _t("Для опытных: сборщик бесплатных моделей на вашем компьютере.")}[sid]
            self._choice(title.upper(), hint, lambda s=sid, n=title, u=url: self.key_page(s, n, u))
        self._foot((_t("ДРУГОЙ СЕРВИС"), self.manual), back=self.online)

    def key_page(self, sid: str, title: str, url: str) -> None:
        self.key.set("")
        self._page(title, _t("1. Откройте страницу сервиса и создайте ключ.\n"
                             "2. Скопируйте его и вставьте сюда."))
        HudButton(self.body, _t("ОТКРЫТЬ СТРАНИЦУ СЕРВИСА"), lambda: webbrowser.open(url), color=CYAN,
                  height=36, font_size=10).pack(fill=tk.X, pady=(px(10), 0))
        entry = tk.Entry(self.body, textvariable=self.key, show="•", bg=BG2, fg=TEXT,
                         insertbackground=TEXT, relief="flat", font=theme.font(12))
        entry.pack(fill=tk.X, ipady=px(6), pady=(px(10), 0))
        entry.focus_set()

        def go() -> None:
            key = self.key.get().strip()
            if not key:
                self._note(_t("Вставьте ключ в поле выше."), RED)
                return
            self._busy(_t("Спрашиваю агента… обычно это меньше минуты."))
            self._work("keyed", lambda: self._try_key(sid, title, key))
        self._main_button(_t("ПРОВЕРИТЬ И ЗАСЕЛИТЬ"), go)
        self._foot(back=self.keys)

    @staticmethod
    def _try_key(sid: str, title: str, key: str):
        url, model = ac.PRESETS[sid]
        if sid == "freellmapi":
            url = ac.freellmapi_url()
            if not url:
                raise ValueError(_t("FreeLLMAPI не запущен. Запустите его и нажмите кнопку ещё раз."))
        rec = {"kind": "openai_compat", "name": title, "base_url": url, "model": model, "access": "crew"}
        rec, res = AgentWizard._first_answer(rec, lambda r: ac._run_with_key(r, key))  # noqa: SLF001
        return rec, key, res

    @staticmethod
    def _first_answer(rec: dict, ask):
        """Проверка с заменой модели: на борт попадает та, что ответила."""
        from stamina import model_backup
        res = model_backup.run(rec, lambda r, _patient: ask(r))
        return ({**rec, "model": res.model} if res.model else rec), res

    # ------------------------------------------------------------ потоки
    def _busy(self, text: str) -> None:
        self._note(text, CYAN)
        self.main.set_enabled(False)

    def _work(self, kind: str, fn) -> None:
        turn = self._turn

        def run() -> None:
            try:
                self._q.put((turn, kind, fn()))
            except Exception as exc:  # noqa: BLE001 — сбой показываем пилоту, окно живёт
                self._q.put((turn, "failed", str(exc)))
        threading.Thread(target=run, daemon=True).start()

    def _poll(self) -> None:
        if not self.winfo_exists():
            return
        try:
            while True:
                turn, kind, val = self._q.get_nowait()
                if turn == self._turn:
                    self._handle(kind, val)
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(POLL_MS, self._poll)

    def _handle(self, kind: str, val) -> None:
        if kind == "look":
            self._show_step(val)
            return
        if kind == "failed":
            self.main.set_enabled(True)
            self._note(problem_text(val if val in ("timeout",) else "other", val), RED)
            return
        rec, res = val[0], val[-1]
        if res.error:
            self.main.set_enabled(True)
            self._note(problem_text(res.error, res.detail), RED)
            if res.error == "cli_old":
                self._set_main(_t("ОБНОВИТЬ"), self._update)
            elif res.error == "cli_login":
                self._set_main(_t("ВОЙТИ"), self._login)
            elif res.error == "cli_model":
                self._show_model()
            return
        self._board(rec, val[1] if kind == "keyed" else "")

    # ------------------------------------------------------------ шаг 3: на борту
    def _same(self, rec: dict) -> dict | None:
        """Тот же сервис у того же пилота — обновляем запись, а не плодим двойников."""
        return next((a for a in orion.agents() if a.get("pilot") == self.pilot and self.pilot
                     and all(str(a.get(k) or "") == str(rec.get(k) or "")
                             for k in ("kind", "cli", "base_url"))), None)

    def _board(self, rec: dict, key: str) -> None:
        old = self._same(rec) or {}
        saved = orion.upsert({**old, **rec, "name": old.get("name") or rec["name"],
                              "access": old.get("access") or rec["access"], "pilot": self.pilot})
        if key:
            try:
                saved = orion.upsert({**saved, "cred_ref": ac.store_key(saved["id"], key)})
            except Exception as exc:  # noqa: BLE001 — без ключа агент бесполезен: на борт не берём
                if not old:
                    orion.remove(saved["id"])
                self.main.set_enabled(True)
                self._note(problem_text(str(exc), str(exc)), RED)
                return
        orion.set_active(saved["id"])
        self.saved = saved
        if rec["access"] == "observer" and saved.get("access") != "commander":
            self.rights()
        else:
            self.done()

    def rights(self) -> None:
        self._page(_t("Агент на борту. Можно ли ему менять программу?"),
                   _t("Речь о копии на этом компьютере: сайт и программы других людей не изменятся. "
                      "На этом компьютере задан код владельца — он и подтверждает разрешение. "
                      "Без него агент только читает и отвечает."))
        self._main_button(_t("ТОЛЬКО ОТВЕЧАТЬ НА ВОПРОСЫ"), self.done)
        HudButton(self.body, _t("РАЗРЕШИТЬ МЕНЯТЬ МОЮ КОПИЮ"), self._allow, color=AMBER, height=40,
                  font_size=10).pack(fill=tk.X, pady=(px(4), 0))

    def _allow(self) -> None:
        from stamina.orion_screen import _OwnerCodeDialog
        granted = _OwnerCodeDialog(self, str(self.saved.get("name") or "")).run()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        if granted:
            self.saved = orion.upsert({**self.saved, "access": "commander"})
            self.done()
        else:
            self._note(_t("Разрешение не выдано: код не введён."))

    def done(self) -> None:
        name = str(self.saved.get("name") or "")
        text = _t("Откройте раздел «Орион» и просто напишите ему.")
        if self.saved.get("access") == "commander":
            text += " " + _t("Например: «Сделай кнопку „Начать“ крупнее». Перед большими "
                             "переменами сохраните копию папки программы.")
        self._page(_t("{0} на связи").format(name), text)
        self._main_button(_t("ГОТОВО"), self.destroy)
        if self.saved.get("access") == "commander":
            HudButton(self.body, _t("ЗАПРЕТИТЬ МЕНЯТЬ ПРОГРАММУ"), self._forbid, height=32,
                      font_size=9).pack(fill=tk.X, pady=(0, px(6)))
        HudButton(self.body, _t("ИЗМЕНИТЬ ХАРАКТЕР"), self._character, color=CYAN, height=36,
                  font_size=10).pack(fill=tk.X)
        self.result = self.saved

    def _forbid(self) -> None:
        self.saved = orion.upsert({**self.saved, "access": "observer"})
        self.done()
        self._note(_t("Готово: агент только читает и отвечает."), GREEN)

    def _character(self) -> None:
        from stamina.character_dialog import CharacterDialog
        if CharacterDialog(self, str(self.saved["id"])).run():
            self._note(_t("Характер сохранён. Агент учтёт его со следующего ответа."), GREEN)
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def cancel(self) -> None:
        self._cancel.set()
        self.result = self.saved
        self.destroy()

    def manual(self) -> None:
        """Прежнее окно со всеми полями: свой адрес, мост GitHub, голос."""
        from stamina.agent_dialog import ConnectAgentDialog
        rec = ConnectAgentDialog(self, pilot=self.pilot).run()
        if rec:
            self.result = rec
            self._cancel.set()
            self.destroy()
            return
        try:
            self.grab_set()
        except tk.TclError:
            pass
