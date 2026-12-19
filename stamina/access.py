"""Доступ к платным частям сервиса: три режима, один ответ на вопрос «можно?».

Задача — не платёжка, а модель: где хранится срок, как проверить при входе,
когда доступ гаснет и что сказать человеку. Решения и ценовые ориентиры —
`docs/ACCESS_MODEL.md`. Здесь только логика, без сети и без денег.

Три режима
----------
1. **Бесплатный базовый** (`free`) — всегда и всем. Печать, миссии, бортжурнал.
   Ядро сервиса бесплатно: человек должен уметь пользоваться кораблём, не заплатив.
2. **Подписка** (`sub`) — месяц или год за фиксированную сумму. Срок известен
   заранее, по окончании доступ гаснет сам, без действий человека.
3. **Добровольный донат** (`donate`) — человек сам решает, сколько и когда дать.
   Доступ за это — **не по календарю, а по «спасибо за поддержку»**: см.
   `DONATION_GRACE_DAYS` и `DONATION_FOREVER_FROM`.

Почему донат не привязан к месяцу
----------------------------------
Донат — благодарность, а не покупка. Если продавать его за месяц, он превращается
в подписку с непонятной ценой и без обещания срока: человек дал сто рублей и
думает, на сколько это. Поэтому правило простое и объяснимое:

* любая сумма даёт доступ на `DONATION_GRACE_DAYS` дней (по умолчанию 30);
* сумма от `DONATION_FOREVER_FROM` (по умолчанию 3000) даёт доступ **бессрочно**;
* повторный донат **продлевает** от дня взноса, а не от конца прошлого срока —
  иначе мелкие взносы «складывались» бы в неудобную очередь и человек терял бы
  то, за что уже поблагодарил;
* бессрочный доступ не отменяется и новым взносом — только решением владельца.

Порядок важен: бессрочный донат сильнее подписки, подписка сильнее истечения
доната. Смешивать режимы нельзя — об этом ниже.

Как не смешивать режимы
-----------------------
Одна строка `access` на пилота — **действующее разрешение сейчас**, а не история.
`kind` говорит, откуда оно: `sub`, `donate`, `free`, `owner` (владелец корабля).
История взносов живёт отдельно, в `access_events`, и на проверку не влияет.

Проверка — одна функция `state()`: она отвечает, есть ли доступ, до какого
момента, сколько дней осталось и что сказать человеку. Клиенты не считают сроки
сами: иначе три клиента разойдутся в том, «кончился доступ или нет».
"""

from __future__ import annotations

import time

# --- рамки режимов

# Донат даёт доступ на этот срок от дня взноса.
DONATION_GRACE_DAYS = 30
# Столько и выше — доступ бессрочно (не «навсегда куплено», а «пока сервис жив»).
DONATION_FOREVER_FROM = 3000.0

# Ценовые ориентиры подписки (в рублях). Не константы оплаты, а подсказка
# для интерфейса и повод не менять цену в пяти местах.
SUB_PRICES = {"month": 300.0, "year": 3000.0}

# За сколько дней до конца предупреждать о продлении.
WARN_DAYS = (7, 1)

# Порядок «силы» режимов: больше — сильнее. Нужен, чтобы апгрейд не понижал.
_WEIGHT = {"free": 0, "sub": 1, "donate": 2, "owner": 3}

# Бесплатная часть сервиса: что доступно без всякого взноса.
FREE_ZONES = ("bridge", "missions", "log", "settings", "docs")
# Что требует доступа. Список — решение пилота, не приговор: правится здесь.
PAID_ZONES = (
    "languages",    # иностранные языки: словари, грамматика, CEFR
    "english",      # английский: наборы, словарь, книги
    "speedread",    # скорочтение
    "lounge",       # тренажёры и игры отдыха
    "orion",        # бортовой разум и агенты
    "lab",          # лаборатория знаний
)

DAY = 86400


def now() -> float:
    return time.time()


def _day(ts: float) -> str:
    """Дата для показа человеку. Кривое время не должно валить проверку доступа.

    На Windows `localtime` на отрицательных значениях бросает OSError — а в
    запись доступа мог попасть мусор из старого файла или из чужого клиента.
    """
    try:
        return time.strftime("%Y-%m-%d", time.localtime(float(ts)))
    except (OSError, OverflowError, ValueError, TypeError):
        return "—"


def empty_record() -> dict:
    """Пустое разрешение: только бесплатный базовый доступ."""
    return {"kind": "free", "until": None, "since": None, "amount": 0.0,
            "source": "", "note": ""}


def normalize(rec: dict | None) -> dict:
    """Привести запись к известному виду: чужие поля не ломают проверку."""
    out = empty_record()
    if isinstance(rec, dict):
        for k in out:
            if k in rec:
                out[k] = rec[k]
    kind = str(out.get("kind") or "free")
    if kind not in _WEIGHT:
        kind = "free"
    out["kind"] = kind
    try:
        out["amount"] = float(out.get("amount") or 0)
    except (TypeError, ValueError):
        out["amount"] = 0.0
    # Срок: число секунд или None. Строка «завтра» и прочий мусор — это «срока
    # нет», а не падение при сравнении (иначе проверка доступа валила вход).
    until = out.get("until")
    if until is not None:
        try:
            out["until"] = float(until)
        except (TypeError, ValueError):
            out["until"] = None
    since = out.get("since")
    if since is not None:
        try:
            out["since"] = float(since)
        except (TypeError, ValueError):
            out["since"] = None
    return out


# --- выдача и продление


def grant_subscription(current: dict | None, period: str = "month",
                       ts: float | None = None) -> dict:
    """Подписка на месяц или год. Продление считается от конца прошлого срока.

    Так человек не теряет дни, если продлил заранее: месяц, купленный за неделю
    до конца, добавляется к остатку, а не начинается с нуля.
    """
    ts = now() if ts is None else ts
    if period not in SUB_PRICES:
        raise ValueError("period: month | year")
    days = 30 if period == "month" else 365
    rec = normalize(current)
    start = ts
    until = rec.get("until")
    if rec.get("kind") == "sub" and until and until > ts:
        start = until                     # приклеиваем к остатку
    return {"kind": "sub", "since": rec.get("since") or ts, "until": start + days * DAY,
            "amount": SUB_PRICES[period], "source": "subscription", "note": period}


def grant_donation(current: dict | None, amount: float, ts: float | None = None) -> dict:
    """Донат на любую сумму. От дня взноса, а не от конца прошлого срока.

    Бессрочный доступ (`until = None`) уже выданный не отменяется: новый взнос
    его только подтверждает.
    """
    ts = now() if ts is None else ts
    rec = normalize(current)
    amount = float(amount or 0)
    if amount <= 0:
        raise ValueError("amount > 0")
    if rec.get("kind") in ("owner", "donate") and rec.get("until") is None:
        # Уже бессрочно — сумму запоминаем, срок не трогаем.
        return {**rec, "amount": rec.get("amount", 0) + amount, "note": "donation_topup"}
    if amount >= DONATION_FOREVER_FROM:
        return {"kind": "donate", "since": rec.get("since") or ts, "until": None,
                "amount": amount, "source": "donation", "note": "forever"}
    return {"kind": "donate", "since": rec.get("since") or ts,
            "until": ts + DONATION_GRACE_DAYS * DAY,
            "amount": amount, "source": "donation", "note": "grace"}


def grant_owner(ts: float | None = None) -> dict:
    """Владелец корабля: доступ есть всегда, режим отдельный и сильнейший."""
    ts = now() if ts is None else ts
    return {"kind": "owner", "since": ts, "until": None, "amount": 0.0,
            "source": "owner", "note": ""}


def revoke(rec: dict | None, ts: float | None = None) -> dict:
    """Снять доступ: срок кончается сейчас. История взносов остаётся отдельно."""
    ts = now() if ts is None else ts
    out = normalize(rec)
    out["until"] = ts
    out["note"] = "revoked"
    return out


# --- проверка


def is_expired(rec: dict | None, ts: float | None = None) -> bool:
    """Истёк ли доступ. `until = None` — бессрочный, не истекает никогда."""
    ts = now() if ts is None else ts
    rec = normalize(rec)
    until = rec.get("until")
    return bool(until) and until <= ts


def state(rec: dict | None, ts: float | None = None) -> dict:
    """Единственный ответ на вопрос «что у меня с доступом».

    Возвращает и факт доступа, и всё нужное для показа человеку: до какого дня,
    сколько осталось, надо ли предупредить о продлении и какой текст сказать.
    """
    ts = now() if ts is None else ts
    rec = normalize(rec)
    until = rec.get("until")
    expired = is_expired(rec, ts)
    active = not expired
    days_left = None
    if until and not expired:
        days_left = max(0, int(round((until - ts) / DAY)))
    warn = bool(active and days_left is not None and days_left <= max(WARN_DAYS))
    return {
        "kind": rec["kind"],
        "active": active,
        "expired": expired,
        # «Бессрочно» — только у donate/owner. У бесплатного until тоже None,
        # но это не платный доступ: путать нельзя, иначе free показывался бы
        # как вечная благодарность за донат.
        "forever": until is None and rec["kind"] in ("donate", "owner"),
        "until": until,
        "until_day": _day(until) if until else "",
        "days_left": days_left,
        "warn": warn,
        "amount": rec.get("amount", 0.0),
        "source": rec.get("source", ""),
        "message": message(rec, ts),
    }


def message(rec: dict | None, ts: float | None = None) -> str:
    """Что сказать человеку. Понятно и без чисел, которых он не поймёт.

    Тексты — русской фразой (переводы через i18n клиента), потому что это
    интерфейс, а не логика.
    """
    ts = now() if ts is None else ts
    st = state_quiet(rec, ts)
    kind, until, days = st["kind"], st["until"], st["days_left"]
    if kind == "owner":
        return "Доступ владельца корабля: все разделы открыты."
    if not st["expired"] and until is None and kind == "donate":
        return "Спасибо за поддержку! Все разделы открыты бессрочно."
    if st["expired"]:
        if kind == "sub":
            return ("Подписка закончилась {0}. Продлите её, чтобы вернуть платные разделы — "
                    "прогресс сохранён.".format(_day(until or ts)))
        if kind == "donate":
            return ("Срок благодарности за поддержку истёк {0}. Можно поддержать снова — "
                    "прогресс сохранён.".format(_day(until or ts)))
        return "Открыты бесплатные разделы. Платные можно открыть подпиской или донатом."
    if kind == "sub":
        if days is not None and days <= 1:
            return "Подписка заканчивается сегодня или завтра ({0}). Продлите, чтобы не потерять доступ.".format(_day(until))
        if days is not None and days <= 7:
            return "Подписка до {0}, осталось {1} дн. Продлить можно в любой момент.".format(_day(until), days)
        return "Подписка активна до {0}.".format(_day(until))
    if kind == "donate":
        return ("Спасибо за поддержку! Доступ до {0} ({1} дн.).").format(_day(until), days)
    return "Бесплатный базовый доступ: печать, миссии и бортжурнал открыты."


def state_quiet(rec: dict | None, ts: float | None = None) -> dict:
    """То же, что `state`, но без текста — чтобы не зациклиться."""
    ts = now() if ts is None else ts
    rec = normalize(rec)
    until = rec.get("until")
    expired = is_expired(rec, ts)
    days_left = None
    if until and not expired:
        days_left = max(0, int(round((until - ts) / DAY)))
    return {"kind": rec["kind"], "until": until, "expired": expired,
            "days_left": days_left,
            "forever": until is None and rec["kind"] in ("donate", "owner")}


def paid_active(rec: dict | None, ts: float | None = None) -> bool:
    """Есть ли именно ПЛАТНЫЙ доступ.

    `state()["active"]` для бесплатного режима тоже True — базовый доступ ведь
    работает. Поэтому платное проверяем отдельно: нужен режим sub/donate/owner
    и не истёкший срок. Иначе бесплатный открывал бы платные отсеки.
    """
    ts = now() if ts is None else ts
    st = state_quiet(rec, ts)
    if st["kind"] not in ("sub", "donate", "owner"):
        return False
    return not st["expired"]


def zone_allowed(zone: str, rec: dict | None, ts: float | None = None) -> bool:
    """Можно ли открыть отсек. Бесплатные — всегда, платные — по платному доступу."""
    zone = str(zone or "")
    if zone in FREE_ZONES:
        return True
    if zone not in PAID_ZONES:
        return True          # неизвестный отсек не запираем: лучше открыть, чем спрятать
    return paid_active(rec, ts)


def allowed_zones(rec: dict | None, ts: float | None = None) -> list[str]:
    """Полный список открытых отсеков — для меню и для проверки в тестах."""
    return [z for z in FREE_ZONES + PAID_ZONES if zone_allowed(z, rec, ts)]
