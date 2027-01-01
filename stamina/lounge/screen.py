"""Комната отдыха экипажа — лобби выбора игр."""
from __future__ import annotations

from stamina.i18n import t as _t

import tkinter as tk
from pathlib import Path
import tkinter.font as tkfont

from stamina import planet_exam, nav, theme
from stamina.adapt import bind_wraplength
from stamina.hud import HudButton, HudPanel
from stamina.progress_mark import ProgressMark
from stamina.theme import AMBER, BG, CYAN, GREEN, MUTED, PANEL, PURPLE, RED, TEXT, blend, px

from . import passed
from . import store
from .breakout import BreakoutGame
from .planet import PlanetGame
from .snake import SnakeGame
from .tetris import TetrisGame
from .trainer import TrainerGame
from .vim_trainer import LESSONS as VIM_LESSONS, VimTrainerGame
from .docker_trainer import DockerTrainerGame
from .linux_trainer import LinuxTrainerGame
from .powershell_trainer import PowerShellTrainerGame
from .course_game import (
    AlgorithmsCourse, ArchitectureCourse, CssCourse, DataScienceCourse, GolangCourse, HtmlCourse, JavascriptCourse,
    MlCourse, MongoCourse, NetworksCourse, NeuralCourse, PatternsCourse, PythonCourse, PytorchCourse, SqlCourse,
)
from .project_game import PlayerProject
from .courses import loader as course_loader


def _draw_terminal_preview(
    c: tk.Canvas,
    ww: int,
    hh: int,
    ox: int,
    oy: int,
    box_w: int,
    box_h: int,
    bg_color: str,
    border_color: str,
    lines: list[tuple[str, str]],
    mono_font_spec: tuple,
) -> None:
    """Draw a terminal-style preview with proper line spacing and clipping.

    Args:
        c: Canvas to draw on.
        ww, hh: Canvas width/height.
        ox, oy: Top-left of terminal box.
        box_w, box_h: Terminal box width/height.
        bg_color: Terminal background color.
        border_color: Terminal border color.
        lines: List of (text, color) tuples.
        mono_font_spec: Font spec from theme.font(7, mono=True).
    """
    # Draw terminal chrome
    c.create_rectangle(ox, oy, ox + box_w, oy + box_h, fill=bg_color, outline=border_color, width=1)

    # Measure actual line height from the font
    mono_font = tkfont.Font(font=mono_font_spec)
    line_h = mono_font.metrics("linespace")
    # Add 1px gap between lines
    line_h = max(line_h, 1) + 1

    # Inner padding
    pad_x = 4
    pad_y = 2

    # Max lines that fit inside the box
    max_lines = max(1, (box_h - 2 * pad_y) // line_h)

    # Draw lines, clipped to max_lines
    for i, (text, color) in enumerate(lines[:max_lines]):
        y = oy + pad_y + i * line_h
        # Horizontal clip: measure text width and truncate if needed
        text_w = mono_font.measure(text)
        max_text_w = box_w - 2 * pad_x
        if text_w > max_text_w:
            # Truncate with ellipsis
            ellipsis = "\u2026"
            ellipsis_w = mono_font.measure(ellipsis)
            # Binary search for max chars that fit
            lo, hi = 0, len(text)
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if mono_font.measure(text[:mid]) + ellipsis_w <= max_text_w:
                    lo = mid
                else:
                    hi = mid - 1
            text = text[:lo] + ellipsis
        c.create_text(ox + pad_x, y, text=text, fill=color, anchor="nw", font=mono_font_spec)


def _draw_game_frame(
    c: tk.Canvas,
    ww: int,
    hh: int,
    color: str,
    bg_tint: float = 0.15,
) -> tuple[int, int, int, int]:
    """Draw a wide framed playfield for game previews.

    Returns (ox, oy, box_w, box_h) of the inner content area (inside the border).
    """
    box_w = int(ww * 0.85)
    box_h = int(hh * 0.8)
    ox = (ww - box_w) // 2
    oy = (hh - box_h) // 2

    bg_color = blend(PANEL, color, bg_tint)
    c.create_rectangle(ox, oy, ox + box_w, oy + box_h, fill=bg_color, outline=color, width=2)

    # Inner content area (1px inset from border)
    return ox + 1, oy + 1, box_w - 2, box_h - 2


EMBLEMS = Path(__file__).resolve().parents[1] / "assets" / "lounge_emblems"


def emblem_file(game_id: str) -> Path | None:
    """Знак технологии: «course_python», «docker_trainer» → PNG. У аркад своего знака нет."""
    path = EMBLEMS / f"{game_id.removeprefix('course_').removesuffix('_trainer')}.png"
    return path if path.is_file() else None


def _card_shot(game_id: str, master) -> tk.PhotoImage | None:
    """Картинка на карточке: обложка комикса или снимок готового приложения «Мастерской»."""
    if game_id == "planet":
        from .planet_comic import ART
        try:
            from PIL import Image, ImageTk
            return ImageTk.PhotoImage(Image.open(ART / "cover.webp").convert("RGB").resize((px(480), px(270)), Image.LANCZOS), master=master)
        except (ImportError, OSError):
            return None
    if not game_id.startswith("project_"):
        return None
    from .courses import project
    try:
        return tk.PhotoImage(file=str(project.root(game_id.removeprefix("project_")) / "card.png"), master=master)
    except tk.TclError:
        return None


def _load_emblem(path: Path, size: int, master) -> tk.PhotoImage:
    try:
        from PIL import Image, ImageTk
        return ImageTk.PhotoImage(Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS), master=master)
    except ImportError:                 # без Pillow — ближайшее целое уменьшение
        img = tk.PhotoImage(file=str(path), master=master)
        return img.subsample(max(1, round(img.width() / size)))


def _mission_count(cls) -> int:
    """Сколько настоящих миссий в игре: песочница — режим, а не задание."""
    return len([m for m in cls.missions if m.get("id") != "sandbox"])


GAMES = [
    {
        "id": "tetris",
        "title": _t("ТЕТРИС"),
        "subtitle": _t("СТЫКОВКА БЛОКОВ"),
        "blurb": _t("Соберите линии из падающих блоков. Классика на орбитальной станции."),
        "color": CYAN,
        "cls": TetrisGame,
    },
    {
        "id": "snake",
        "title": _t("ЗМЕЙКА"),
        "subtitle": _t("НАВИГАЦИОННЫЙ ШНУР"),
        "blurb": _t("Ведите шнур по сетке, собирайте маяки, не врежьтесь в стены и в себя."),
        "color": GREEN,
        "cls": SnakeGame,
    },
    {
        "id": "breakout",
        "title": _t("АРКАНОИД"),
        "subtitle": _t("ОТРАЖАТЕЛЬ ЩИТА"),
        "blurb": _t("Отбивайте заряд щитом и сбивайте блоки обшивки. Три жизни на заход."),
        "color": PURPLE,
        "cls": BreakoutGame,
    },
    {
        "id": "planet",
        "title": _t("ОЖИВИ ПЛАНЕТУ"),
        "subtitle": _t("ЭКЗАМЕН A1 · НОВАЯ"),
        "blurb": _t("Экзаменационная работа уровня A1 в виде комикса. Пройдёте игру полностью — подтвердите, что ваш уровень A1. "
                    "Готово тем: {0} из 10. Официальный сертификат выдаёт только экзаменационный центр.").format(len(planet_exam.THEMES)),
        "color": GREEN,
        "cls": PlanetGame,
    },
    {
        "id": "trainer",
        "title": _t("ТЕРРАФОРМЕР"),
        "subtitle": _t("СТРАТЕГИЯ ПЛАНЕТЫ"),
        "blurb": _t("Стратегическая смена: восемь уровней A1–C2, отряд, задания-тревоги, "
                    "туман войны, здания и песчаный червь."),
        "color": AMBER,
        "cls": TrainerGame,
    },
    {
        "id": "vim_trainer",
        "title": _t("VIM ТРЕНАЖЁР"),
        "subtitle": _t("РЕДАКТОР КОДА · {0} УРОКОВ").format(len(VIM_LESSONS)),
        "blurb": _t("Освой VIM: h/j/k/l, w/b/e, x/dw/dd, i/a/o, cw/cc, v/V, /, u, счетчики. "
                    "Интерактивные уроки на игровой сетке."),
        "color": PURPLE,
        "cls": VimTrainerGame,
    },
    {
        "id": "docker_trainer",
        "title": _t("DOCKER ТРЕНАЖЁР"),
        "subtitle": _t("{0} · миссий: {1}").format(_t("ДОК-СТАНЦИЯ"), _mission_count(DockerTrainerGame)),
        "blurb": _t("Освой Docker: run, ps, logs, stop, rm, volumes, networks, compose. "
                    "Интерактивный терминал с подсказками."),
        "color": CYAN,
        "cls": DockerTrainerGame,
    },
    {
        "id": "linux_trainer",
        "title": _t("LINUX ТРЕНАЖЁР"),
        "subtitle": _t("{0} · миссий: {1}").format(_t("BASH ТЕРМИНАЛ"), _mission_count(LinuxTrainerGame)),
        "blurb": _t("Освой Linux: ls, cd, grep, find, ps, systemctl, сеть, архивы. "
                    "Интерактивный терминал с подсказками."),
        "color": GREEN,
        "cls": LinuxTrainerGame,
    },
    {
        "id": "powershell_trainer",
        "title": _t("POWERSHELL ТРЕНАЖЁР"),
        "subtitle": _t("{0} · миссий: {1}").format(
            _t("СИСТЕМНЫЙ ИНТЕРФЕЙС"), _mission_count(PowerShellTrainerGame)),
        "blurb": _t("Освой PowerShell: Get-Process, Get-Service, файлы, сеть, службы. "
                    "Интерактивный терминал с подсказками."),
        "color": AMBER,
        "cls": PowerShellTrainerGame,
    },
]


def _course_card(cls, title: str, topic: str, blurb: str, color: str, preview: list[tuple[str, str]]) -> dict:
    """Карточка курса: число уроков берётся из самого курса."""
    return {
        "id": cls.game_id,
        "title": title,
        "subtitle": _t("{0} · уроков: {1}").format(topic, len(course_loader.lessons(cls.course))),
        "blurb": blurb,
        "color": color,
        "cls": cls,
        "preview": preview,
    }


GAMES += [
    _course_card(SqlCourse, _t("SQL"), _t("РЕЛЯЦИОННЫЕ БАЗЫ"),
                 _t("SELECT, JOIN, группировка, транзакции, индексы, окна. Запросы идут в настоящую базу SQLite."),
                 CYAN, [("SELECT s.name, COUNT(c.id) AS people", AMBER), ("FROM ships s", AMBER),
                        ("LEFT JOIN crew c ON c.ship_id = s.id", AMBER), ("GROUP BY s.id;", AMBER),
                        ("Orion │ 4", TEXT), ("Vega  │ 2", TEXT)]),
    _course_card(MongoCourse, _t("MONGODB"), _t("NOSQL · ДОКУМЕНТЫ"),
                 _t("Документы, фильтры, массивы, агрегации, индексы и проектирование. Команды mongosh."),
                 GREEN, [("db.crew.aggregate([", AMBER), ("  { $match: { active: true } },", AMBER),
                         ("  { $group: { _id: \"$ship\" } }", AMBER), ("])", AMBER),
                         ("{ _id: \"Orion\", n: 3 }", CYAN)]),
    _course_card(PythonCourse, _t("PYTHON"), _t("ЯЗЫК ПРОГРАММИРОВАНИЯ"),
                 _t("От переменных до классов, генераторов и декораторов. Код выполняется по-настоящему."),
                 AMBER, [("def fib():", AMBER), ("    a, b = 0, 1", TEXT), ("    while True:", TEXT),
                         ("        yield a", TEXT), ("        a, b = b, a + b", TEXT), ("0 1 1 2 3 5 8", CYAN)]),
    _course_card(GolangCourse, _t("GOLANG"), _t("ЯЗЫК ПРОГРАММИРОВАНИЯ"),
                 _t("Типы, срезы, интерфейсы, ошибки, горутины и каналы. Компилятор ставить не нужно."),
                 CYAN, [("func main() {", AMBER), ("\tch := make(chan int)", TEXT), ("\tgo send(ch)", TEXT),
                        ("\tfmt.Println(<-ch)", TEXT), ("}", AMBER), ("42", CYAN)]),
    _course_card(DataScienceCourse, _t("DATA SCIENCE"), _t("NUMPY · PANDAS · MATPLOTLIB"),
                 _t("Массивы, таблицы, очистка данных, графики и статистика."),
                 GREEN, [("df.groupby(\"ship\").agg(", AMBER), ("    n=(\"ms\", \"size\"))", AMBER),
                         ("ship    n", TEXT), ("Orion   3", TEXT), ("Vega    2", TEXT)]),
    _course_card(MlCourse, _t("MACHINE LEARNING"), _t("ТЕОРИЯ И ПРАКТИКА"),
                 _t("Регрессия, классификация, метрики, деревья, кластеры. Алгоритмы пишешь сам на NumPy."),
                 PURPLE, [("err = X @ w + b - y", AMBER), ("w -= lr * X.T @ err / n", AMBER),
                          ("loss 4.81", TEXT), ("loss 0.37", TEXT), ("loss 0.01", CYAN)]),
    _course_card(NeuralCourse, _t("НЕЙРОННЫЕ СЕТИ"), _t("С НУЛЯ ДО ТРАНСФОРМЕРА"),
                 _t("Нейрон, backprop, оптимизаторы, свёртки, внимание и свой autograd."),
                 PURPLE, [("h = relu(X @ W1 + b1)", AMBER), ("p = softmax(h @ W2 + b2)", AMBER),
                          ("dz2 = (p - Y) / n", TEXT), ("dW2 = h.T @ dz2", TEXT), ("XOR: 0.01 0.99 0.99 0.01", CYAN)]),
    _course_card(PytorchCourse, _t("PYTORCH"), _t("ГЛУБОКОЕ ОБУЧЕНИЕ"),
                 _t("Тензоры, autograd, nn.Module, цикл обучения, данные и отладка."),
                 AMBER, [("opt.zero_grad()", AMBER), ("loss = loss_fn(model(xb), yb)", AMBER),
                         ("loss.backward()", AMBER), ("opt.step()", AMBER), ("acc 0.981", CYAN)]),
    _course_card(NetworksCourse, _t("СЕТИ"), _t("ОТ ПРОВОДА ДО САЙТА"),
                 _t("Адреса, маршруты, DNS, HTTPS, NAT и защита. Команды идут в учебную сеть, а путь пакета виден на схеме."),
                 GREEN, [("pc1$ ping 10.0.0.10", AMBER), ("64 bytes from 10.0.0.10: ttl=63", TEXT),
                         ("pc1$ curl http://shop.star/", AMBER), ("HTTP/1.1 200 OK", TEXT),
                         ("pc1 ─ sw1 ─ r1 ─ srv", CYAN)]),
    _course_card(AlgorithmsCourse, _t("АЛГОРИТМЫ"), _t("СТРУКТУРЫ ДАННЫХ"),
                 _t("Сложность, поиск, сортировки, деревья, графы, динамика. Проверка замечает медленные решения."),
                 CYAN, [("while lo < hi:", AMBER), ("    mid = (lo + hi) // 2", TEXT), ("    if a[mid] < x:", TEXT),
                        ("        lo = mid + 1", TEXT), ("O(log n)", CYAN)]),
    _course_card(PatternsCourse, _t("ПАТТЕРНЫ И SOLID"), _t("ПРОЕКТИРОВАНИЕ КЛАССОВ"),
                 _t("SOLID, все 23 паттерна GoF и современные: репозиторий, предохранитель, шина событий, Result."),
                 PURPLE, [("class Logistics(ABC):", AMBER), ("    @abstractmethod", TEXT),
                          ("    def create_transport(self): ...", TEXT), ("class SeaLogistics(Logistics):", AMBER),
                          ("S · O · L · I · D", CYAN)]),
    _course_card(ArchitectureCourse, _t("АРХИТЕКТУРА ПО"), _t("ОТ СЛОЁВ ДО СИСТЕМ"),
                 _t("Слои, порты и адаптеры, события, DDD, API, данные, кеш, надёжность, безопасность и выпуск."),
                 GREEN, [("HTTP → порт → ПРАВИЛА", AMBER), ("ПРАВИЛА → порт → база", AMBER), ("R + W > N", TEXT),
                         ("p95 ≤ 300 мс", TEXT), ("SLO 99,9%", CYAN)]),
    _course_card(HtmlCourse, _t("HTML"), _t("СТРУКТУРА СТРАНИЦЫ"),
                 _t("Разметка, формы, таблицы, доступность и готовые элементы. Страница видна сразу после запуска."),
                 AMBER, [("<main>", AMBER), ("  <h1>Станция Орион</h1>", TEXT), ("  <form action=\"/crew\">", TEXT),
                         ("    <button>Старт</button>", TEXT), ("</main>", AMBER)]),
    _course_card(CssCourse, _t("CSS"), _t("ВНЕШНИЙ ВИД И РАСКЛАДКА"),
                 _t("Каскад, Flexbox, Grid, адаптивность, состояния, анимация и новые возможности CSS."),
                 CYAN, [(".cards {", AMBER), ("  display: grid;", TEXT), ("  gap: 16px;", TEXT), ("}", AMBER),
                        ("▢ ▢ ▢", CYAN)]),
    _course_card(JavascriptCourse, _t("JAVASCRIPT"), _t("ЯЗЫК ВЕБ-СТРАНИЦ"),
                 _t("Язык, замыкания, промисы, запросы, DOM, события и формы. В конце — своё приложение."),
                 AMBER, [("const res = await fetch(url);", AMBER), ("list.addEventListener(", TEXT),
                         ("  \"click\", (e) => {", TEXT), ("    toggle(e.target);", TEXT), ("});", AMBER)]),
    _course_card(PlayerProject, _t("СВОЙ ПРОИГРЫВАТЕЛЬ"), _t("ПРИЛОЖЕНИЕ ДЛЯ ТЕЛЕФОНА"),
                 _t("Соберите копию нашего мобильного проигрывателя: музыка из интернета, фон, плейлисты, скины. "
                    "В конце — готовое приложение и понимание, как оно устроено."),
                 PURPLE, [("const player = createAudioPlayer(", AMBER), ("  { uri: track.file_url });", TEXT),
                          ("player.play();", TEXT), ("▶ 1:24 ━━━━━━●──── 3:51", CYAN)]),
]
_ORDER = [i for _key, _title, ids in nav.LOUNGE_PARTS for i in ids]
GAMES.sort(key=lambda g: _ORDER.index(g["id"]))

#: Подписи частей: (ключ, название, пояснение)
PARTS = tuple((key, title, about) for (key, title, _ids), about in zip(nav.LOUNGE_PARTS, (
    _t("короткий перерыв между полётами · рекорды сохраняются на борту"),
    _t("живой терминал и редактор: задания вместо чтения"),
    _t("теория, вопросы и код, который выполняется по-настоящему"),
    _t("большие проекты по шагам: в конце у вас работающее приложение"),
    _t("экзаменационная работа в виде комикса: пройдёте целиком — подтвердите уровень"),
)))


class LoungeScreen(tk.Frame):
    def page_help_key(self) -> str:
        return "lounge"

    def __init__(self, master, app) -> None:
        super().__init__(master, bg=BG)
        self.app = app
        self.game = None

        self.lobby = tk.Frame(self, bg=BG)
        self.lobby.pack(fill=tk.BOTH, expand=True)
        self.game_host = tk.Frame(self, bg=BG)

        # Header (fixed at top)
        head = tk.Frame(self.lobby, bg=BG)
        head.pack(fill=tk.X, padx=px(16), pady=(px(10), px(4)))
        tk.Label(head, text=_t("КОМНАТА ОТДЫХА ЭКИПАЖА"), bg=BG, fg=AMBER,
                 font=theme.font(18, True)).pack(side=tk.LEFT)
        HudButton(head, "?", lambda: self.app.open_help(), height=32, font_size=12,
                  width=36, color=AMBER).pack(side=tk.RIGHT)
        self.part = PARTS[0][0]
        saved = store.load().get("part")
        if saved in nav.LOUNGE_PART_IDS:
            self.part = saved
        tabs = tk.Frame(self.lobby, bg=BG)
        tabs.pack(fill=tk.X, padx=px(16))
        self.part_btns = {}
        for key, title, _about in PARTS:
            b = HudButton(tabs, _t(title), lambda k=key: self.show_part(k), height=36, font_size=11, width=170 if key == "exams" else 150,
                          color=CYAN)
            b.pack(side=tk.LEFT, padx=(0, px(6)))
            self.part_btns[key] = b
        line = tk.Frame(self.lobby, bg=BG)
        line.pack(fill=tk.X, padx=px(16), pady=(px(6), 0))
        self.handbook_bar = tk.Frame(line, bg=BG)       # теория курсов: в окне и на телефоне
        self.module_btns = {}
        for key, title, color, go in (("phone", _t("📲 НА ТЕЛЕФОН"), CYAN, self._handbook_to_phone),
                                      ("courses", _t("📘 СПРАВОЧНИК"), AMBER, self._open_handbook)):
            self.module_btns[key] = b = HudButton(self.handbook_bar, title, go, height=32, font_size=10, color=color)
            b.pack(side=tk.RIGHT, padx=(px(6), 0))
        self.lbl_part = tk.Label(line, text="", bg=BG, fg=MUTED, font=theme.font(11), anchor="w")
        self.lbl_part.pack(side=tk.LEFT)

        # Scrollable grid area
        scroll_frame = tk.Frame(self.lobby, bg=BG)
        scroll_frame.pack(fill=tk.BOTH, expand=True, padx=px(14), pady=px(8))

        # Колесо крутит общий wheel_router. Свой bind_all здесь нельзя: он стирал роутер,
        # и после «Отдыха» колесо не работало ни в одном другом отсеке.
        canvas = tk.Canvas(scroll_frame, bg=BG, highlightthickness=0, bd=0, yscrollincrement=px(40))
        vbar = tk.Scrollbar(scroll_frame, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=vbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)

        grid = tk.Frame(canvas, bg=BG)
        grid_id = canvas.create_window((0, 0), window=grid, anchor="nw")

        def _on_grid_configure(_e):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfigure(grid_id, width=canvas.winfo_width())
        grid.bind("<Configure>", _on_grid_configure)

        def _on_canvas_configure(_e):
            canvas.itemconfigure(grid_id, width=_e.width)
        canvas.bind("<Configure>", _on_canvas_configure)

        # 3 columns
        for i in range(3):
            grid.grid_columnconfigure(i, weight=1, uniform="g")

        self._grid_canvas = canvas
        self._lobby_index = 0          # выбранная карточка (клавиши без мыши)
        self._card_widgets: list = []  # карточки открытой части, по порядку
        self._shown: list = []         # они же записями из self.cards
        self._spots: list = []         # (строка, столбец) каждой — для стрелок
        self._heads: list = []         # подзаголовки курсов
        self.cards = []
        for g in GAMES:
            card = HudPanel(grid, g["subtitle"], accent=g["color"])
            body = card.body
            name = tk.Label(body, text=g["title"], bg=PANEL, fg=g["color"],
                            font=theme.font(26 if len(g["title"]) <= 12 else 20, True), wraplength=px(200), justify="left")
            name.pack(anchor="w", pady=(px(6), px(4)))
            bind_wraplength(name, body, margin=8)
            blurb = tk.Label(body, text=g["blurb"], bg=PANEL, fg=TEXT, wraplength=px(200),
                             justify="left", font=theme.font(13))
            blurb.pack(anchor="w", pady=(0, px(12)))
            bind_wraplength(blurb, body, margin=16)     # иначе в узком окне текст резался с обеих сторон
            rec = tk.Label(body, text="", bg=PANEL, fg=MUTED, font=theme.font(12, True, mono=True))
            rec.pack(anchor="w")
            mark = ProgressMark(body)           # пройдено; у аркад конца нет - там только рекорд
            HudButton(body, _t("▶ ИГРАТЬ") if nav.lounge_part(g["id"]) in ("games", "exams") else _t("▶ ОТКРЫТЬ"), lambda gid=g["id"]: self.launch(gid),
                      color=g["color"], height=48, font_size=14).pack(
                side=tk.BOTTOM, fill=tk.X, pady=(px(12), px(8)))
            # мини-превью на canvas (без Living Space — иначе превью тоже «дрожит»)
            prev = tk.Canvas(body, bg=blend(PANEL, g["color"], 0.12), highlightthickness=0,
                             height=px(100))
            prev.living_skip = True
            prev.pack(fill=tk.X, pady=(px(8), px(10)))
            # Фокус карточки = выбранная. Обводку рисуем сами: у HudPanel
            # highlightthickness=0, иначе не видно, где стоит клавиатура.
            card.bind("<FocusIn>", lambda _e, c=card: self._mark_card(c, True), add="+")
            card.bind("<FocusOut>", lambda _e, c=card: self._mark_card(c, False), add="+")
            card.takefocus = 1
            self.cards.append({"id": g["id"], "card": card, "rec": rec, "mark": mark, "cls": g["cls"], "prev": prev, "color": g["color"]})
            self._draw_preview(prev, g["id"], g["color"])

        # Footer (fixed at bottom of scroll area)
        foot = tk.Frame(grid, bg=BG)
        foot.grid(row=999, column=0, columnspan=3, sticky="ew", pady=(px(12), 0))
        tk.Label(foot, text=_t("Esc — пауза в игре · R — заново · выход в лобби — кнопка «← В ЛОББИ»"),
                 bg=BG, fg=MUTED, font=theme.font(10)).pack()

        self._grid = grid
        self.show_part(self.part)

    def _open_handbook(self) -> None:
        from stamina.languages.screen import open_mobile_module
        open_mobile_module(self.app, "courses")

    def _handbook_to_phone(self) -> None:
        from stamina.mobile_module import phone
        phone.open_dialog(self.app, "courses")

    def show_part(self, key: str) -> None:
        """Открыть часть «Отдыха»: игры, тренажёры, курсы, мастерскую или комиксы-экзамены."""
        if key not in nav.LOUNGE_PART_IDS:
            return
        if not nav.fits_part(key):              # полка другого скина
            key = nav.LOUNGE_PART_IDS[0]
        if self.game is not None:
            self.show_lobby()
        if key != self.part:
            self.part = key
            data = store.load()
            data["part"] = key
            store.save(data)
        for k, b in self.part_btns.items():
            b.set_active(k == key)
            b.pack_forget()
            if nav.fits_part(k):
                b.pack(side=tk.LEFT, padx=(0, px(6)))
        if key == "courses":
            self.handbook_bar.pack(side=tk.RIGHT)
        else:
            self.handbook_bar.pack_forget()
        self.lbl_part.configure(text=_t(next(about for k, _title, about in PARTS if k == key)))
        for w in self._heads:
            w.destroy()
        self._heads = []
        for rec in self.cards:
            rec["card"].grid_forget()
        by_id = {rec["id"]: rec for rec in self.cards}
        groups = nav.COURSE_GROUPS if key == "courses" else (
            ("", next(ids for k, _title, ids in nav.LOUNGE_PARTS if k == key)),)
        self._card_widgets, self._shown, self._spots = [], [], []
        row, span = 0, 3 if key in ("workshop", "exams") else 1       # проекту — вся ширина: на карточке его снимок
        for title, ids in groups:
            ids = [i for i in ids if nav.fits_skin(i)]
            if title:
                head = tk.Label(self._grid, text=_t(title), bg=BG, fg=AMBER, font=theme.font(12, True), anchor="w")
                head.grid(row=row, column=0, columnspan=3, sticky="ew", padx=px(8), pady=(px(10), 0))
                self._heads.append(head)
                row += 1
            for i, gid in enumerate(ids):
                spot = (row + i, 0) if span == 3 else (row + i // 3, i % 3)
                by_id[gid]["card"].grid(row=spot[0], column=spot[1], columnspan=span, sticky="nsew", padx=px(6), pady=px(6))
                self._card_widgets.append(by_id[gid]["card"])
                self._shown.append(by_id[gid])
                self._spots.append(spot)
            row += len(ids) if span == 3 else (len(ids) + 2) // 3
        self._lobby_index = 0
        self._grid_canvas.yview_moveto(0)
        self._tell_shell()

    def _tell_shell(self) -> None:
        """Точка на ленте «Опытного пилота» идёт за открытой частью."""
        if getattr(self.app, "_xp_side", None) is not None:
            from stamina.ui.experienced import sync_leaf
            sync_leaf(self.app)

    def _draw_preview(self, c: tk.Canvas, gid: str, color: str) -> None:
        c.delete("all")
        w, h = px(240), px(90)
        c.configure(width=w)
        preview = next((g.get("preview") for g in GAMES if g["id"] == gid), None)

        shot = _card_shot(gid, c)
        if shot is not None:                    # готовая картинка вместо рисунка кодом
            c.shot = shot
            c.configure(height=shot.height() + px(12))

            def center(_e=None):
                c.delete("all")
                c.create_image(max(c.winfo_width(), 40) // 2, max(c.winfo_height(), 40) // 2, image=shot, tags="emblem")
            c.bind("<Configure>", center)
            self.after(50, center)
            return
        path = emblem_file(gid)
        size, gap = px(72), px(14)
        left = gap + size if path else 0        # место под знак слева, рисунок — правее
        c.emblem = _load_emblem(path, size, c) if path else None

        def draw(_e=None):
            paint()
            if c.emblem is not None:
                c.move("all", left, 0)
                c.create_image(gap, max(c.winfo_height(), 40) // 2, image=c.emblem, anchor="w", tags="emblem")

        def paint():
            c.delete("all")
            ww = max(c.winfo_width() - left, 40)
            hh = max(c.winfo_height(), 40)
            if gid == "tetris":
                ox, oy, box_w, box_h = _draw_game_frame(c, ww, hh, color)
                # Tetris well: 10 cols x ~15 rows visible, scaled to fit
                cols = 10
                rows = 14
                cell = min(box_w // cols, box_h // rows)
                # Center the grid in the frame
                gx = ox + (box_w - cols * cell) // 2
                gy = oy + (box_h - rows * cell) // 2

                # Stacked tetrominoes (frozen pieces)
                frozen = [
                    # Bottom row - almost complete line (missing one)
                    (0, 13), (1, 13), (2, 13), (3, 13), (4, 13), (5, 13), (6, 13), (7, 13), (9, 13),
                    # Row above
                    (0, 12), (2, 12), (3, 12), (4, 12), (5, 12), (6, 12), (7, 12), (8, 12), (9, 12),
                    # Scattered blocks above
                    (1, 11), (3, 11), (6, 11), (8, 11),
                    (0, 10), (2, 10), (5, 10), (9, 10),
                    (4, 9), (7, 9),
                ]
                for x, y in frozen:
                    cx = gx + x * cell
                    cy = gy + y * cell
                    c.create_rectangle(cx, cy, cx + cell - 1, cy + cell - 1,
                                       fill=blend(color, PANEL, 0.3), outline=blend(color, PANEL, 0.6))

                # Active falling piece (I-piece, vertical, about to complete the line)
                active = [(8, 5), (8, 6), (8, 7), (8, 8)]
                for x, y in active:
                    cx = gx + x * cell
                    cy = gy + y * cell
                    c.create_rectangle(cx, cy, cx + cell - 1, cy + cell - 1,
                                       fill=color, outline=blend(color, TEXT, 0.3))
            elif gid == "snake":
                ox, oy, box_w, box_h = _draw_game_frame(c, ww, hh, color)
                # Wide grid: ~16 cols x 10 rows
                cols = 16
                rows = 10
                cell = min(box_w // cols, box_h // rows)
                gx = ox + (box_w - cols * cell) // 2
                gy = oy + (box_h - rows * cell) // 2

                # Faint grid lines
                for x in range(cols + 1):
                    c.create_line(gx + x * cell, gy, gx + x * cell, gy + rows * cell,
                                  fill=blend(color, PANEL, 0.8), width=1)
                for y in range(rows + 1):
                    c.create_line(gx, gy + y * cell, gx + cols * cell, gy + y * cell,
                                  fill=blend(color, PANEL, 0.8), width=1)

                # Longer snake weaving across the grid
                # Head at right, body weaving left
                snake_body = [
                    (14, 5), (13, 5), (12, 5), (11, 5), (10, 5),
                    (10, 4), (10, 3), (9, 3), (8, 3), (7, 3),
                    (7, 4), (7, 5), (6, 5), (5, 5), (4, 5),
                ]
                for i, (x, y) in enumerate(snake_body):
                    cx = gx + x * cell
                    cy = gy + y * cell
                    is_head = (i == 0)
                    fill = CYAN if is_head else (blend(color, CYAN, 0.3) if i < 3 else color)
                    c.create_rectangle(cx + 1, cy + 1, cx + cell - 1, cy + cell - 1,
                                       fill=fill, outline=blend(fill, PANEL, 0.3))
                    # Head indicator
                    if is_head:
                        c.create_oval(cx + cell // 3, cy + cell // 3,
                                      cx + 2 * cell // 3, cy + 2 * cell // 3,
                                      fill=AMBER, outline="")

                # Apple/beacon at top-left area
                ax, ay = 2, 2
                c.create_oval(gx + ax * cell + 2, gy + ay * cell + 2,
                              gx + (ax + 1) * cell - 2, gy + (ay + 1) * cell - 2,
                              fill=AMBER, outline=blend(AMBER, TEXT, 0.5), width=1)
            elif gid == "planet":
                ox, oy, box_w, box_h = _draw_game_frame(c, ww, hh, color)
                rows = ("..,,,,,,,,..", ".,,~~~~~~,,.", ".,,~,,,,~,,.", "S~~~,..,~~~,", ".,,,,..,,,,,", "............")
                fills = {".": "#7A4A2B", ",": "#3FA34D", "~": "#2E9BFF", "S": "#DDF3FF"}
                cell = min(box_w // len(rows[0]), box_h // len(rows))
                gx, gy = ox + (box_w - cell * len(rows[0])) // 2, oy + (box_h - cell * len(rows)) // 2
                for y, row in enumerate(rows):
                    for x, ch in enumerate(row):
                        c.create_rectangle(gx + x * cell, gy + y * cell, gx + (x + 1) * cell - 1, gy + (y + 1) * cell - 1,
                                           fill=fills[ch], outline="")
            elif gid == "trainer":
                ox, oy, box_w, box_h = _draw_game_frame(c, ww, hh, color)
                # Wide work site: layered soil, dug cells, foundation footprint, robot
                cols = 14
                rows = 8
                cell = min(box_w // cols, box_h // rows)
                gx = ox + (box_w - cols * cell) // 2
                gy = oy + (box_h - rows * cell) // 2

                # Layered soil (bottom rows, darker)
                soil_colors = [
                    blend(AMBER, PANEL, 0.15),  # top soil
                    blend(AMBER, PANEL, 0.25),
                    blend(AMBER, PANEL, 0.35),
                    blend(AMBER, PANEL, 0.45),  # deep soil
                ]
                for row in range(rows):
                    soil_idx = min(row, len(soil_colors) - 1)
                    for col in range(cols):
                        cx = gx + col * cell
                        cy = gy + row * cell
                        c.create_rectangle(cx, cy, cx + cell - 1, cy + cell - 1,
                                           fill=soil_colors[soil_idx], outline="")

                # Dug cells (excavated - lighter)
                dug = [(2, 5), (3, 5), (4, 5), (5, 5), (2, 4), (5, 4)]
                for x, y in dug:
                    cx = gx + x * cell
                    cy = gy + y * cell
                    c.create_rectangle(cx + 1, cy + 1, cx + cell - 1, cy + cell - 1,
                                       fill=blend(AMBER, PANEL, 0.05), outline=blend(AMBER, PANEL, 0.3))

                # Dashed foundation footprint (4x3 area)
                fx, fy = 7, 4
                fw, fh = 5, 3
                c.create_rectangle(gx + fx * cell, gy + fy * cell,
                                   gx + (fx + fw) * cell, gy + (fy + fh) * cell,
                                   outline=AMBER, dash=(4, 3), width=1)

                # Placed foundation blocks inside footprint
                for bx in range(fw):
                    for by in range(fh):
                        if (bx + by) % 2 == 0 or by == fh - 1:
                            cx = gx + (fx + bx) * cell
                            cy = gy + (fy + by) * cell
                            c.create_rectangle(cx + 2, cy + 2, cx + cell - 2, cy + cell - 2,
                                               fill=blend(AMBER, CYAN, 0.3), outline=blend(AMBER, TEXT, 0.4))

                # Robot (left side)
                rx, ry = 1, 2
                c.create_rectangle(gx + rx * cell, gy + ry * cell,
                                   gx + (rx + 1) * cell - 1, gy + (ry + 2) * cell - 1,
                                   fill=CYAN, outline=blend(CYAN, TEXT, 0.4))
                # Robot arm/indicator
                c.create_line(gx + (rx + 1) * cell, gy + (ry + 1) * cell,
                              gx + (rx + 2) * cell, gy + (ry + 1) * cell,
                              fill=AMBER, width=2, arrow="last")
            elif gid == "vim_trainer":
                ox, oy, box_w, box_h = _draw_game_frame(c, ww, hh, color)

                # Use a small mono font; compute actual linespace
                mono_font_spec = theme.font(7, mono=True)
                mono_font = tkfont.Font(font=mono_font_spec)
                line_h = mono_font.metrics("linespace") + 1  # actual linespace + 1px gap

                # Inner padding
                pad_x = 4
                pad_y = 2
                max_text_w = box_w - 2 * pad_x

                # Editor content lines
                buffer_lines = [
                    "def navigate(ship):",
                    "    if ship.radar:",  # cursor on 'i' of 'if'
                    "        scan()",
                    "    return course",
                    "",
                    "-- NORMAL --",
                ]

                # Truncate each line to fit, compute actual drawn lines count
                drawn_lines = []
                for line in buffer_lines:
                    text_w = mono_font.measure(line)
                    if text_w > max_text_w:
                        ellipsis = "\u2026"
                        ellipsis_w = mono_font.measure(ellipsis)
                        lo, hi = 0, len(line)
                        while lo < hi:
                            mid = (lo + hi + 1) // 2
                            if mono_font.measure(line[:mid]) + ellipsis_w <= max_text_w:
                                lo = mid
                            else:
                                hi = mid - 1
                        line = line[:lo] + ellipsis
                    drawn_lines.append(line)

                # Max lines that fit with optional status line
                status_text = "h j k l  w b e  x dw dd  i a o  v / u"
                status_font_spec = theme.font(6, mono=True)
                status_font = tkfont.Font(font=status_font_spec)
                status_h = status_font.metrics("linespace") + 1

                # Determine how many buffer lines fit with status
                max_buffer_lines = max(1, (box_h - 2 * pad_y - status_h) // line_h)
                if max_buffer_lines > len(drawn_lines):
                    max_buffer_lines = len(drawn_lines)

                # Vertically center the buffer+status block
                total_h = max_buffer_lines * line_h + status_h
                gy = oy + pad_y + (box_h - 2 * pad_y - total_h) // 2
                if gy < oy + pad_y:
                    gy = oy + pad_y

                gx = ox + pad_x

                # ---- Editor chrome (non-text) ----
                # Top title/tab bar
                tab_h = line_h
                c.create_rectangle(ox, oy, ox + box_w, oy + tab_h,
                                   fill=blend(PANEL, color, 0.2), outline="")
                # Thin separator under tab bar
                sep_y = oy + tab_h
                c.create_line(ox, sep_y, ox + box_w, sep_y, fill=blend(color, PANEL, 0.5), width=1)

                # Left gutter (narrow strip)
                gutter_w = 3
                c.create_rectangle(ox, oy + tab_h, ox + gutter_w, oy + box_h,
                                   fill=blend(PANEL, color, 0.15), outline="")

                # Right scrollbar track + thumb
                sb_w = 4
                sb_x = ox + box_w - sb_w
                c.create_rectangle(sb_x, oy + tab_h, ox + box_w, oy + box_h,
                                   fill=blend(PANEL, color, 0.1), outline="")
                # Thumb (small, near top)
                thumb_h = max(8, box_h // 6)
                thumb_y = oy + tab_h + 4
                c.create_rectangle(sb_x + 1, thumb_y, sb_x + sb_w - 1, thumb_y + thumb_h,
                                   fill=blend(color, PANEL, 0.4), outline="")

                # Adjust text start x to account for gutter
                gx = ox + gutter_w + pad_x
                max_text_w = box_w - gutter_w - 2 * pad_x

                # Draw buffer lines
                for row, line in enumerate(drawn_lines[:max_buffer_lines]):
                    y = gy + row * line_h
                    # Line background
                    c.create_rectangle(gx, y, gx + max_text_w, y + line_h - 1,
                                       fill=blend(PANEL, color, 0.1), outline="")
                    # Text
                    c.create_text(gx, y, text=line, fill=TEXT, anchor="nw",
                                  font=mono_font_spec)

                # Block cursor on 'i' of 'if' (line 1, col 4)
                cursor_row = 1
                cursor_col = 4  # character index in the original line
                if cursor_row < max_buffer_lines:
                    line = buffer_lines[cursor_row]
                    # Measure exact x position of cursor character
                    cursor_x = mono_font.measure(line[:cursor_col])
                    cx = gx + cursor_x
                    cy = gy + cursor_row * line_h
                    char_w = mono_font.measure(line[cursor_col:cursor_col+1]) or mono_font.measure("i")
                    c.create_rectangle(cx, cy, cx + char_w, cy + line_h - 1,
                                       fill=CYAN, outline="")
                    # Do NOT add extra text for cursor letter; line text already shows it

                # Extra empty-row backgrounds below buffer (no text, just tilde-less rows)
                # Add 2 more row rects below the last buffer line if space permits
                extra_rows = 2
                for i in range(extra_rows):
                    y = gy + max_buffer_lines * line_h + i * line_h
                    if y + line_h <= oy + box_h - pad_y - status_h:
                        c.create_rectangle(gx, y, gx + max_text_w, y + line_h - 1,
                                           fill=blend(PANEL, color, 0.05), outline="")

                # Status line below buffer, anchor nw, strictly inside frame
                status_y = gy + max_buffer_lines * line_h + extra_rows * line_h
                if status_y + status_h <= oy + box_h - pad_y:
                    status_w = status_font.measure(status_text)
                    if status_w > max_text_w:
                        # Truncate status with ellipsis
                        ellipsis = "\u2026"
                        ellipsis_w = status_font.measure(ellipsis)
                        lo, hi = 0, len(status_text)
                        while lo < hi:
                            mid = (lo + hi + 1) // 2
                            if status_font.measure(status_text[:mid]) + ellipsis_w <= max_text_w:
                                lo = mid
                            else:
                                hi = mid - 1
                        status_text = status_text[:lo] + ellipsis
                    c.create_text(gx, status_y, text=status_text, fill=AMBER, anchor="nw",
                                  font=status_font_spec)
            elif gid == "docker_trainer":
                mono_font_spec = theme.font(7, mono=True)
                box_w = int(ww * 0.85)
                box_h = int(hh * 0.7)
                ox = (ww - box_w) // 2
                oy = (hh - box_h) // 2
                lines = [
                    ("$ docker run -d ship/radio", AMBER),
                    ("abc123def456", TEXT),
                    ("$ docker ps", AMBER),
                    ("CONTAINER ID   IMAGE          STATUS    PORTS     NAMES", TEXT),
                    ("abc123def456   ship/radio     Up 5s     8080/tcp  ship_abc", TEXT),
                    ("$ docker logs abc123", AMBER),
                    ("[radio] Module ready ✓", CYAN),
                ]
                _draw_terminal_preview(c, ww, hh, ox, oy, box_w, box_h, "#0D1117", AMBER, lines, mono_font_spec)
            elif gid == "linux_trainer":
                mono_font_spec = theme.font(7, mono=True)
                box_w = int(ww * 0.85)
                box_h = int(hh * 0.7)
                ox = (ww - box_w) // 2
                oy = (hh - box_h) // 2
                lines = [
                    ("$ pwd", AMBER),
                    ("/home/cosmonaut", TEXT),
                    ("$ whoami", AMBER),
                    ("cosmonaut", TEXT),
                    ("$ ls -la /var/log", AMBER),
                    ("syslog  auth.log  kern.log", TEXT),
                    ("$ grep -i error syslog", AMBER),
                    ("[error] module radio timeout", CYAN),
                ]
                _draw_terminal_preview(c, ww, hh, ox, oy, box_w, box_h, "#1a1a2e", CYAN, lines, mono_font_spec)
            elif gid == "powershell_trainer":
                mono_font_spec = theme.font(7, mono=True)
                box_w = int(ww * 0.85)
                box_h = int(hh * 0.7)
                ox = (ww - box_w) // 2
                oy = (hh - box_h) // 2
                lines = [
                    ("PS C:\\ship> Get-Process", AMBER),
                    ("  123  pwsh    12.4  45MB", TEXT),
                    ("  456  orion   8.1   128MB", TEXT),
                    ("PS C:\\ship> Get-Service", AMBER),
                    ("Running  ship-radio   Radio Module", TEXT),
                    ("Stopped  ship-scanner Offline", TEXT),
                    ("PS C:\\ship> Test-NetConnection localhost -Port 8080", AMBER),
                    ("TcpTestSucceeded : True", CYAN),
                ]
                _draw_terminal_preview(c, ww, hh, ox, oy, box_w, box_h, "#012456", AMBER, lines, mono_font_spec)
            elif gid == "breakout":
                ox, oy, box_w, box_h = _draw_game_frame(c, ww, hh, color)
                # Brick rows spanning frame width
                brick_rows = 5
                brick_cols = 14
                cell_w = box_w // brick_cols
                cell_h = (box_h // 2) // brick_rows  # bricks in upper half
                bx0 = ox + (box_w - brick_cols * cell_w) // 2
                by0 = oy + 4

                # Color variations per row
                row_colors = [
                    blend(PURPLE, RED, 0.6),
                    blend(PURPLE, AMBER, 0.5),
                    blend(PURPLE, CYAN, 0.4),
                    blend(PURPLE, GREEN, 0.4),
                    blend(PURPLE, TEXT, 0.3),
                ]

                for row in range(brick_rows):
                    for col in range(brick_cols):
                        # Skip some bricks to show gaps (like broken ones)
                        if (row == 2 and col in (3, 4, 5)) or (row == 4 and col in (8, 9)):
                            continue
                        bx = bx0 + col * cell_w
                        by = by0 + row * cell_h
                        c.create_rectangle(bx + 1, by + 1, bx + cell_w - 1, by + cell_h - 1,
                                           fill=row_colors[row], outline=blend(row_colors[row], TEXT, 0.3))

                # Paddle near bottom
                paddle_w = box_w // 3
                paddle_h = max(4, cell_h // 2)
                px = ox + (box_w - paddle_w) // 2
                py = oy + box_h - paddle_h - 6
                c.create_rectangle(px, py, px + paddle_w, py + paddle_h,
                                   fill=CYAN, outline=blend(CYAN, TEXT, 0.4), width=1)

                # Ball in flight
                ball_r = max(3, cell_h // 2)
                ball_x = ox + box_w // 2 + 10
                ball_y = py - 20
                c.create_oval(ball_x - ball_r, ball_y - ball_r,
                              ball_x + ball_r, ball_y + ball_r,
                              fill=AMBER, outline=blend(AMBER, TEXT, 0.5), width=1)

                # Three lives indicators (small circles top-right)
                for i in range(3):
                    lx = ox + box_w - 18 - i * 14
                    ly = oy + 8
                    c.create_oval(lx - 3, ly - 3, lx + 3, ly + 3, fill=RED, outline="")
            elif preview:
                box_w, box_h = int(ww * 0.85), int(hh * 0.7)
                _draw_terminal_preview(c, ww, hh, (ww - box_w) // 2, (hh - box_h) // 2, box_w, box_h,
                                       "#0D1117", color, preview, theme.font(7, mono=True))
            else:
                for r in range(3):
                    for col in range(8):
                        c.create_rectangle(10 + col * ((ww - 20) // 8), 12 + r * 14,
                                           10 + (col + 1) * ((ww - 20) // 8) - 2, 24 + r * 14,
                                           fill=blend(color, PANEL, 0.2 * r), outline="")
                c.create_rectangle(ww // 2 - 30, hh - 22, ww // 2 + 30, hh - 12, fill=CYAN, outline="")
                c.create_oval(ww // 2 - 5, hh - 40, ww // 2 + 5, hh - 30, fill=AMBER, outline="")

        c.bind("<Configure>", draw)
        self.after(50, draw)

    def refresh(self) -> None:
        if self.game is not None:
            return
        data = store.load()
        for card in self.cards:
            card["rec"].configure(text=_t("РЕКОРД  {0}").format(store.best(card["id"])))
            got = passed.of(card["cls"], data)
            if got is None:
                card["mark"].pack_forget()
                continue
            card["mark"].set(*got)
            if not card["mark"].winfo_manager():
                card["mark"].pack(fill=tk.X, pady=(px(4), 0), after=card["rec"])

    def launch(self, game_id: str) -> None:
        if game_id in nav.LOUNGE_PART_IDS:       # пункт ленты «Опытного пилота» — часть целиком
            self.show_part(game_id)
            return
        meta = next((g for g in GAMES if g["id"] == game_id), None)
        if not meta or game_id in nav.HIDDEN:
            return
        if not nav.fits_skin(game_id):
            self.app.set_status(_t("«Оживи планету» открывается в скине «Звездолёт»"), AMBER)
            return
        if self.part != nav.lounge_part(game_id):
            self.show_part(nav.lounge_part(game_id))
        self._clear_game()
        self.game_id = game_id
        self.lobby.pack_forget()
        self.game_host.pack(fill=tk.BOTH, expand=True)
        self.game = meta["cls"](self.game_host, on_back=self.show_lobby, app=self.app)
        self.game.pack(fill=tk.BOTH, expand=True)
        self.game.start()
        # Перескан Living Space: игровой холст с living_skip не должен попасть в «стекло»
        living = getattr(self.app, "living", None)
        if living is not None:
            try:
                living.scan()
            except Exception:
                pass
        self.app.set_status(_t("КОМНАТА ОТДЫХА · {0}").format(meta["title"]), CYAN)
        self.focus_set()

    def show_lobby(self) -> None:
        self._clear_game()
        self.game_host.pack_forget()
        self.lobby.pack(fill=tk.BOTH, expand=True)
        self.refresh()
        self.app.set_status(_t("КОМНАТА ОТДЫХА ЭКИПАЖА"), CYAN)

    def _clear_game(self) -> None:
        self.game_id = None            # какая игра открыта: точка в ленте «Опытного пилота»
        if self.game is not None:
            from stamina import zen_mode
            zen_mode.exit_zen(self.game)
            try:
                self.game.stop()
            except Exception:
                pass
            self.game.destroy()
            self.game = None
        for w in self.game_host.winfo_children():
            w.destroy()

    def handle_back(self) -> bool:
        if self.game is not None:
            self.show_lobby()
            return True
        return False

    def backspace_edits(self) -> bool:
        """Backspace правит текст в игре (Docker-тренажёр), а не выходит в лобби."""
        return bool(self.game is not None and getattr(self.game, "backspace_edits", False))

    # -- навигация по лобби без мыши -------------------------------------------
    def _mark_card(self, card, on: bool) -> None:
        """Рамка выбранной карточки — по фокусу клавиатуры."""
        try:
            if on:
                card.configure(highlightthickness=2, highlightbackground=AMBER,
                               highlightcolor=AMBER)
                card._request_draw()
            else:
                card.configure(highlightthickness=0)
                card._request_draw()
        except (tk.TclError, AttributeError):
            pass

    def _lobby_focus(self, index: int) -> None:
        """Выбрать карточку по номеру и прокрутить ленту к ней."""
        if not self._card_widgets:
            return
        self._lobby_index = max(0, min(index, len(self._card_widgets) - 1))
        card = self._card_widgets[self._lobby_index]
        try:
            card.focus_set()
        except tk.TclError:
            return
        canvas = getattr(self, "_grid_canvas", None)
        if canvas is None:
            return
        # Прокрутка к карточке: лента длинная, ниже экрана Tab раньше не доходил.
        try:
            top = card.winfo_rooty() - canvas.winfo_rooty()
            height = card.winfo_height()
            view = canvas.winfo_height()
            y1, y2 = canvas.yview()
            scroll_top = y1 * canvas.bbox("all")[3]
            if top < 0:
                canvas.yview_moveto(max(0.0, (scroll_top + top) / max(1, canvas.bbox("all")[3])))
            elif top + height > view:
                canvas.yview_moveto(
                    min(1.0, (scroll_top + top + height - view) / max(1, canvas.bbox("all")[3]))
                )
        except (tk.TclError, TypeError, IndexError):
            pass

    def _neighbour(self, i: int, d: int) -> int:
        """Карточка строкой выше или ниже — в том же столбце или ближайшем к нему."""
        row, col = self._spots[i]
        rows = [r for r, _c in self._spots if (r - row) * d > 0]
        if not rows:
            return i
        near = min(rows, key=lambda r: abs(r - row))
        return min((n for n, (r, _c) in enumerate(self._spots) if r == near), key=lambda n: abs(self._spots[n][1] - col))

    def _lobby_key(self, e: tk.Event) -> bool:
        """Стрелки водят по карточкам, Enter/пробел — открыть, PgUp/PgDn — соседняя часть."""
        ks = getattr(e, "keysym", "")
        if ks not in ("Left", "Right", "Up", "Down", "Return", "KP_Enter", "space",
                      "Home", "End", "Prior", "Next"):
            return False
        count = len(self._card_widgets)
        if not count:
            return False
        i = min(getattr(self, "_lobby_index", 0), count - 1)
        if ks in ("Prior", "Next"):
            keys = [k for k in nav.LOUNGE_PART_IDS if nav.fits_part(k)]
            n = keys.index(self.part) + (1 if ks == "Next" else -1)
            if 0 <= n < len(keys):
                self.show_part(keys[n])
                self._lobby_focus(0)
            return True
        if ks == "Right":
            i = min(count - 1, i + 1)
        elif ks == "Left":
            i = max(0, i - 1)
        elif ks in ("Up", "Down"):
            i = self._neighbour(i, 1 if ks == "Down" else -1)
        elif ks == "Home":
            i = 0
        elif ks == "End":
            i = count - 1
        else:
            gid = self._shown[i]["id"]
            self.launch(gid)
            return True
        self._lobby_focus(i)
        return True

    def on_key(self, e: tk.Event) -> None:
        # F1 уже обрабатывает cockpit.open_help → game.on_help; не слать второй раз.
        if getattr(e, "keysym", "") == "F1":
            return
        # В лобби клавиши водят по карточкам игр — мышь не нужна.
        if self.game is None and self.lobby.winfo_manager():
            if self._lobby_key(e):
                return
        if self.game is not None:
            # Ctrl+O приходит из cockpit._on_key; здесь хелпер для прямых вызовов.
            from stamina import zen_mode
            if zen_mode.handle_key(e, widget=self.game, allow_esc=False):
                return
            self.game.on_key(e)

    def on_help(self) -> bool:
        """F1: у игры своя инструкция (тренажёр) — отдать ей; иначе обычная справка страницы."""
        handler = getattr(self.game, "on_help", None)
        return bool(handler()) if callable(handler) else False

    def on_leave(self) -> None:
        if self.game is not None:
            self.game.pause_leave()

    def close(self) -> None:
        self._clear_game()
