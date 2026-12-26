"""Заготовки блок-схем и макетов сайтов — без Tk. Веб берёт копию файла и переводит надписи у себя."""
from __future__ import annotations

from stamina.i18n import t as _t

from stamina import scheme_core as core


def _flow(nodes, edges) -> dict:
    """nodes: (id, фигура, x, y, надпись[, w, h]); edges: (откуда, куда, подпись[, пунктир])."""
    out = []
    for nid, shape, x, y, text, *size in nodes:
        w, h = size or core.SIZES[shape]
        n = {"id": nid, "shape": shape, "x": x, "y": y, "w": w, "h": h, "text": text}
        n["h"] = core.fit_height(n)
        out.append(n)
    links = [{"id": f"e{i + 1}", "from": e[0], "to": e[1], "text": e[2], "dash": len(e) > 3}
             for i, e in enumerate(edges)]
    return core.clean({"v": 1, "kind": "flow", "nodes": out, "edges": links})


def _site(accent, *pages) -> dict:
    """pages: (id, имя, [(тип, заголовок, текст, [(надпись, пояснение, страница)])])."""
    return core.clean({"v": 1, "kind": "site", "accent": accent, "pages": [
        {"id": pid, "name": name, "blocks": [
            {"id": f"b{i + 1}", "type": t, "title": title, "text": text,
             "items": [{"text": a, "note": b, "to": to} for a, b, to in items]}
            for i, (t, title, text, items) in enumerate(blocks)]} for pid, name, blocks in pages]})


def example_text() -> str:
    """Пример для «Схемы из списка»."""
    return "\n".join([_t("Начало"), _t("Ввести логин и пароль"), _t("Пароль верный?"),
                      "  " + _t("да") + ": " + _t("Открыть кабинет"),
                      "  " + _t("нет") + ": " + _t("Показать ошибку") + " -> " + _t("Ввести логин и пароль"),
                      _t("Конец")])


def _algorithm() -> dict:
    return core.from_text(example_text())


def _service() -> dict:
    return _flow(
        [("user", "user", 0, 110, _t("Пользователь")), ("web", "service", 190, 110, _t("Сайт или приложение")),
         ("api", "service", 480, 110, _t("Сервер")), ("ok", "if", 740, 80, _t("Запрос верный?")),
         ("db", "db", 760, 280, _t("База данных")), ("reply", "step", 490, 290, _t("Отправить ответ")),
         ("err", "step", 1010, 110, _t("Сообщить об ошибке")),
         ("note", "note", 190, 270, _t("Здесь опишите, что важно знать о сервисе"), 180, 100)],
        [("user", "web", _t("действие")), ("web", "api", _t("запрос")), ("api", "ok", ""), ("ok", "db", _t("да")),
         ("ok", "err", _t("нет")), ("db", "reply", _t("данные"))])


def _architecture() -> dict:
    return _flow(
        [("f1", "frame", 0, 0, _t("Клиенты"), 240, 380), ("f2", "frame", 320, 0, _t("Серверы"), 260, 380),
         ("f3", "frame", 660, 0, _t("Хранение"), 240, 380),
         ("site", "service", 30, 50, _t("Сайт")), ("app", "service", 30, 160, _t("Программа")),
         ("phone", "service", 30, 270, _t("Телефон")),
         ("gate", "service", 360, 50, _t("Входной сервер")), ("logic", "service", 360, 160, _t("Основная логика")),
         ("jobs", "service", 360, 270, _t("Фоновые задачи")),
         ("db", "db", 710, 150, _t("База данных")), ("files", "db", 710, 260, _t("Файлы"))],
        [("site", "gate", ""), ("app", "gate", ""), ("phone", "gate", ""), ("gate", "logic", ""),
         ("logic", "jobs", "", True), ("logic", "db", ""), ("jobs", "files", "")])


def _footer(name) -> tuple:
    return "footer", name, _t("Телефон, почта, адрес"), []


def _card() -> dict:
    name = _t("Имя мастера")
    head = ("header", name, "", [(_t("Главная"), "", "home"), (_t("Контакты"), "", "contacts")])
    return _site("blue", ("home", _t("Главная"), [
        head, ("hero", _t("Кто вы и чем полезны"), _t("Одно-два предложения о вашем деле"), [(_t("Связаться"), "", "contacts")]),
        ("cards", _t("Услуги"), "", [(_t("Услуга {0}").format(i), _t("Коротко: что входит и сколько стоит"), "") for i in (1, 2, 3)]),
        ("text", _t("О себе"), _t("Расскажите об опыте и о том, как вы работаете."), []), _footer(name)]),
        ("contacts", _t("Контакты"), [head, ("form", _t("Напишите мне"), _t("Отправить"), [
            (_t("Имя"), "", ""), (_t("Телефон или почта"), "", ""), (_t("Сообщение"), "", "")]), _footer(name)]))


def _shop() -> dict:
    name = _t("Название магазина")
    head = ("header", name, "", [(_t("Каталог"), "", "home"), (_t("Корзина"), "", "cart")])
    goods = [(_t("Товар {0}").format(i), _t("Цена и короткое описание"), "item") for i in range(1, 7)]
    return _site("green", ("home", _t("Каталог"), [
        head, ("menu", "", "", [(_t("Новинки"), "", ""), (_t("Популярное"), "", ""), (_t("Скидки"), "", "")]),
        ("cards", _t("Товары"), "", goods), _footer(name)]),
        ("item", _t("Товар"), [head, ("image", _t("Фото товара"), "", []),
                               ("text", _t("Название товара"), _t("Описание, размеры, доставка."), []),
                               ("buttons", "", "", [(_t("В корзину"), "", "cart"), (_t("Назад в каталог"), "", "home")]), _footer(name)]),
        ("cart", _t("Корзина"), [head, ("cards", _t("Вы выбрали"), "", goods[:1]),
                                 ("form", _t("Оформление заказа"), _t("Заказать"), [
                                     (_t("Имя"), "", ""), (_t("Телефон или почта"), "", ""), (_t("Адрес доставки"), "", "")]), _footer(name)]))


def _blog() -> dict:
    name = _t("Название блога")
    head = ("header", name, "", [(_t("Статьи"), "", "home"), (_t("Об авторе"), "", "about")])
    return _site("violet", ("home", _t("Статьи"), [
        head, ("hero", name, _t("О чём этот блог"), []),
        ("cards", _t("Свежие статьи"), "", [(_t("Статья {0}").format(i), _t("О чём статья, в двух строках"), "post") for i in (1, 2, 3)]), _footer(name)]),
        ("post", _t("Статья"), [head, ("text", _t("Заголовок статьи"), _t("Текст статьи."), []),
                                ("image", _t("Картинка к статье"), _t("Подпись"), []),
                                ("buttons", "", "", [(_t("Все статьи"), "", "home")]), _footer(name)]),
        ("about", _t("Об авторе"), [head, ("text", _t("Об авторе"), _t("Расскажите об опыте и о том, как вы работаете."), []), _footer(name)]))


def _landing() -> dict:
    name = _t("Название сервиса")
    return _site("amber", ("home", _t("Главная"), [
        ("header", name, "", [(_t("Войти"), "", "login")]),
        ("hero", _t("Какую задачу решает сервис"), _t("Для кого он и что изменится"), [(_t("Попробовать"), "", "login"), (_t("Как это работает"), "", "")]),
        ("image", _t("Снимок сервиса"), "", []),
        ("cards", _t("Возможности"), "", [(_t("Возможность {0}").format(i), _t("Что получает человек"), "") for i in (1, 2, 3)]),
        ("buttons", _t("Готовы начать?"), "", [(_t("Создать учётную запись"), "", "login")]), _footer(name)]),
        ("login", _t("Вход"), [("header", name, "", [(_t("На главную"), "", "home")]),
                               ("form", _t("Вход"), _t("Войти"), [(_t("Почта"), "", ""), (_t("Пароль"), "", "")]), _footer(name)]))


def templates() -> list[tuple[str, str, str, object]]:
    """(id, вид, название, функция, которая строит заготовку)."""
    return [
        ("algorithm", "flow", _t("Алгоритм"), _algorithm),
        ("service", "flow", _t("Работа сервиса"), _service),
        ("architecture", "flow", _t("Архитектура"), _architecture),
        ("card", "site", _t("Сайт-визитка"), _card),
        ("shop", "site", _t("Магазин"), _shop),
        ("blog", "site", _t("Блог"), _blog),
        ("landing", "site", _t("Страница сервиса"), _landing),
    ]


def new_block(kind: str, bid: str) -> dict:
    """Блок с понятными надписями: пустой прямоугольник ничего не подсказывает."""
    item = {"text": _t("Пункт"), "note": "", "to": ""}
    made = {
        "header": (_t("Название сайта"), "", 2), "menu": ("", "", 3), "hero": (_t("Большой заголовок"), _t("Поясняющая строка"), 1),
        "text": (_t("Заголовок"), _t("Текст раздела."), 0), "image": (_t("Картинка"), "", 0),
        "cards": (_t("Карточки"), "", 3), "form": (_t("Форма"), _t("Отправить"), 2), "buttons": ("", "", 2),
        "footer": (_t("Название сайта"), _t("Телефон, почта, адрес"), 0)}[kind]
    return {"id": bid, "type": kind, "title": made[0], "text": made[1], "items": [dict(item) for _ in range(made[2])]}


def shape_names() -> dict:
    return {"start": _t("Начало или конец"), "step": _t("Действие"), "if": _t("Условие"), "io": _t("Ввод или вывод"),
            "db": _t("База данных"), "service": _t("Сервис"), "user": _t("Пользователь"), "note": _t("Заметка"),
            "frame": _t("Рамка")}


def block_names() -> dict:
    return {"header": _t("Шапка"), "menu": _t("Меню"), "hero": _t("Большой заголовок"), "text": _t("Текст"),
            "image": _t("Картинка"), "cards": _t("Карточки"), "form": _t("Форма"), "buttons": _t("Кнопки"),
            "footer": _t("Подвал")}


def color_names() -> dict:
    return {"blue": _t("Синий"), "green": _t("Зелёный"), "amber": _t("Жёлтый"), "red": _t("Красный"),
            "violet": _t("Фиолетовый"), "gray": _t("Серый")}
