"""Обмен прогрессом «десктоп ↔ общий сервер» (GET/POST /api/integration/sync).

Здесь только чистые функции: что взять с сервера, что отправить. Сеть, файлы и
окна — в service.py. Слияние трёхстороннее: `base` — снимок после прошлого
обмена (web_sync.json в папке пилота). По нему отличаем «пилот снял отметку» от
«на той стороне этого ещё не было».

Правила (данные не удаляются):
  * оценки, повторы, звёзды, опыт — берётся большее;
  * «знаю» — объединение; снимается, только если пилот снял отметку явно;
  * карточки SM-2 — берётся сторона, которая изменилась; изменились обе —
    та, где больше повторений;
  * слова отсеков — объединение; убранное на одной стороне обратно не возвращается;
  * опустевший целиком раздел считается сбоем, а не «пилот снял всё».
"""
from __future__ import annotations

import datetime as dt
import time

from stamina.languages.lesson_path import merge_item

LANGS = ("en", "de", "es", "fr", "it")
MAX_RUNS = 500
MARKS = ("known", "unknown")
#: Набор меньше этого может опустеть по воле пилота, больше — считаем потерей файла или базы.
WIPE_GUARD = 3


def _today() -> str:
    return dt.date.today().isoformat()


def _int(v) -> int:
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def _dict(v) -> dict:
    return v if isinstance(v, dict) else {}


def _list(v) -> list:
    return v if isinstance(v, list) else []


# ------------------------------------------------------------------- множества
def merge_set(base: set, local: set, server: set) -> set:
    """Трёхстороннее слияние набора отметок без надгробий (фразовые глаголы, словообразование)."""
    gone = set()
    for side in (local, server):
        if side or len(base) <= WIPE_GUARD:
            gone |= base - side
    return (local | server) - gone


def merge_known(base: set, local: set, local_off: set, server: set, server_off: set) -> set:
    """«Знаю»: снимаем, только если слово было известно обеим сторонам и одна сняла отметку явно."""
    gone = base & (local_off | server_off)
    return (local | server) - gone


# --------------------------------------------------------------------- карточки
def card_key(c: dict) -> tuple:
    return (round(float(c.get("ef") or 2.5), 3), _int(c.get("interval")), _int(c.get("reps")),
            str(c.get("due") or "")[:10])


def _card(key) -> dict:
    ef, interval, reps, due = key
    return {"ef": ef, "interval": interval, "reps": reps, "due": due}


def merge_cards(base: dict, local: dict, server: dict) -> dict:
    """slug → ключ карточки (ef, interval, reps, due)."""
    out = {}
    for slug in set(local) | set(server):
        l, s, b = local.get(slug), server.get(slug), base.get(slug)
        if l is None or s is None or l == s:
            out[slug] = l or s
        elif l == b:
            out[slug] = s
        elif s == b:
            out[slug] = l
        else:
            out[slug] = max(l, s, key=lambda c: (c[2], c[3], c[1]))
    return out


def _last_review(key) -> str | None:
    try:
        return (dt.date.fromisoformat(key[3]) - dt.timedelta(days=key[1])).isoformat()
    except (ValueError, OverflowError):
        return None


# ------------------------------------------------------------------- грамматика
def lesson_id(lang: str, key) -> str:
    """Ключ урока десктопа → id сервера: у Мёрфи номер 7 ↔ «u007»."""
    key = str(key)
    return f"u{int(key):03d}" if lang == "en" and key.isdigit() else key.casefold()


def lesson_key(lang: str, sid: str) -> str:
    return str(int(sid[1:])) if lang == "en" and sid[:1] == "u" and sid[1:].isdigit() else sid


def _grammar_done(lang: str, data: dict) -> set[str]:
    g = _dict(data.get("grammar"))
    if lang == "en":
        rows = _dict(g.get("units"))
        return {lesson_id(lang, k) for k, v in rows.items() if _dict(v).get("done")}
    from stamina.languages.core.progress import GRAMMAR_PASS
    return {lesson_id(lang, k) for k, v in g.items()
            if k != "units" and float(_dict(v).get("score") or 0) >= GRAMMAR_PASS}


def _grammar_add(lang: str, data: dict, sids: set[str]) -> None:
    g = data.setdefault("grammar", {})
    if lang == "en":
        units = g.setdefault("units", {})
        for sid in sids:
            u = units.setdefault(lesson_key(lang, sid), {})
            u["done"] = True
            u.setdefault("at", _today())
        return
    from stamina.languages.core.progress import GRAMMAR_PASS
    for sid in sids:
        e = _dict(g.get(sid))
        e.update(done=True, score=max(float(e.get("score") or 0), GRAMMAR_PASS),
                 best=max(float(e.get("best") or 0), GRAMMAR_PASS))
        e.setdefault("ts", time.time())
        e.setdefault("attempts", 1)
        g[sid] = e


# ----------------------------------------------------------------------- отсеки
def _list_id(l: dict) -> str:
    return "*" if l.get("fav") or l.get("id") == "favorites" else "n:" + str(l.get("name") or "")


def _merge_lists(base: dict, data: dict, server: list) -> tuple[bool, list, dict]:
    """(изменился ли десктоп, что отправить, новый снимок)."""
    changed, push = False, []
    lists = data.setdefault("lists", [])
    mine = {_list_id(l): l for l in lists if isinstance(l, dict)}
    theirs = {_list_id(l): l for l in server if isinstance(l, dict)}
    snap = {}
    for key in list(mine) + [k for k in theirs if k not in mine]:
        l, s, old = mine.get(key), theirs.get(key), set(_list(base.get(key)))
        ls, ss = _list((l or {}).get("slugs")), _list((s or {}).get("slugs"))
        # Отсек целиком удалили на одной стороне: обратно не создаём.
        dropped_here = l is None and key in base
        dropped_there = s is None and key in base
        if not dropped_here:
            new = [x for x in ss if x not in set(ls) and x not in old]
            if l is None:
                l = {"id": f"l{int(time.time() * 1000)}{len(lists)}", "name": str(s.get("name") or ""),
                     "slugs": [], "created": _today()}
                lists.append(l)
                changed = True
            if new:
                l["slugs"] = ls + new
                changed = True
        if not dropped_there:
            send = [x for x in ls if x not in set(ss) and x not in old]
            if send or (s is None and key != "*"):
                push.append({"name": str(l.get("name") or ""), "fav": key == "*", "slugs": send})
        snap[key] = sorted(set(ls) | set(ss) | old)
    return changed, push, snap


def verb_scores(raw) -> dict:
    """Оценки глаголов под одним ключом: «go:4» старых версий и «go:past_simple» — это одно время."""
    from stamina.english.conjugation import TENSE_KEYS
    out: dict = {}
    for key, v in _dict(raw).items():
        lemma, _, t = str(key).rpartition(":")
        if t.isdigit() and int(t) < len(TENSE_KEYS):
            key = f"{lemma}:{TENSE_KEYS[int(t)]}"
        out[key] = max(_int(out.get(key)), _int(v))
    return out


def merge_marks(base: dict, local: dict, server: dict) -> dict:
    """Отметки глаголов «знаю / не знаю»: берётся сторона, которая изменилась; обе — десктоп."""
    out = {}
    for key in set(base) | set(local) | set(server):
        b, l, s = base.get(key, ""), local.get(key, ""), server.get(key, "")
        # Опустевшая целиком сторона — сбой, а не «пилот снял все отметки».
        if len(base) > WIPE_GUARD:
            l, s = (l if local else b), (s if server else b)
        val = s if l == b else l
        if l != b and not l and s and s != b:
            val = s                           # сняли здесь, переставили там — новая отметка важнее
        if val:
            out[key] = val
    return out


# ------------------------------------------------------------------------- язык
def merge_lang(lang: str, data: dict, server: dict, base: dict) -> tuple[bool, dict, dict]:
    """Слить один язык прямо в `data` (формат english.json / lang_<код>.json).

    Возвращает (изменился ли десктоп, изменения для сервера, новый снимок).
    """
    first = not base
    changed = False
    push: dict = {}
    snap: dict = {}
    words = data.setdefault("words", {})

    # -- «знаю»
    local = {s for s, w in words.items() if _dict(w).get("known")}
    local_off = {s for s, w in words.items() if _dict(w).get("known") is False}
    s_known, s_off = set(_list(server.get("known"))), set(_list(server.get("not_known")))
    known = merge_known(set(_list(base.get("known"))), local, local_off, s_known, s_off)
    awarded = data.setdefault("xp", {}).setdefault("awarded", {})
    for slug in known - local:
        w = words.setdefault(slug, {})
        w["known"], w["known_at"] = True, _today()
        awarded[f"known:{slug}"] = True      # опыт за слово уже начислен на той стороне
        changed = True
    for slug in local - known:
        words[slug]["known"] = False
        changed = True
    push["known"], push["unmark"] = sorted(known - s_known), sorted(s_known - known)
    snap["known"] = sorted(known)

    # -- «Не знаю» и слова, возвращённые в конец основного списка
    l_un = {s for s, w in words.items() if _dict(w).get("unsure") and not w.get("known")}
    s_un = set(_list(server.get("unsure")))
    unsure = merge_set(set(_list(base.get("unsure"))), l_un, s_un) - known
    for slug in unsure - l_un:
        words.setdefault(slug, {})["unsure"] = True
        changed = True
    for slug in l_un - unsure:
        words[slug].pop("unsure", None)
        changed = True
    push["unsure"], push["unsure_off"] = sorted(unsure - s_un), sorted(s_un - unsure)
    snap["unsure"] = sorted(unsure)
    s_back = {str(k): _int(v) for k, v in _dict(server.get("back")).items()}
    push["back"] = {}
    for slug in set(s_back) | {s for s, w in words.items() if _dict(w).get("back")}:
        mine = _int(_dict(words.get(slug)).get("back"))
        at = 0 if slug in known or slug in unsure else max(mine, s_back.get(slug, 0))
        if at != mine:
            w = words.setdefault(slug, {})
            w["back"] = at
            if not at:
                del w["back"]
            changed = True
        if at > s_back.get(slug, 0):
            push["back"][slug] = at

    # -- свои переводы
    b_tr, s_tr = _dict(base.get("tr")), _dict(server.get("tr"))
    l_tr = {s: str(_dict(w).get("tr") or "") for s, w in words.items() if _dict(w).get("tr")}
    push["tr"], snap["tr"] = {}, {}
    for slug in set(l_tr) | set(s_tr):
        l, s, b = l_tr.get(slug, ""), str(s_tr.get(slug) or ""), b_tr.get(slug, "")
        val = s if s and (not l or l == b) else l
        if val != l:
            words.setdefault(slug, {})["tr"] = val
            changed = True
        if val != s:
            push["tr"][slug] = val
        snap["tr"][slug] = val

    # -- карточки SM-2
    cards = data.setdefault("cards", {})
    l_c = {s: card_key(c) for s, c in cards.items() if isinstance(c, dict) and (c.get("reps") or c.get("interval"))}
    s_c = {s: card_key(c) for s, c in _dict(server.get("cards")).items() if isinstance(c, dict)}
    b_c = {s: tuple(c) for s, c in _dict(base.get("cards")).items() if isinstance(c, (list, tuple))}
    merged = merge_cards(b_c, l_c, s_c)
    for slug, key in merged.items():
        if l_c.get(slug) == key:
            continue
        old = _dict(cards.get(slug))
        cards[slug] = {"slug": slug, "lapses": 0, "created": _today(), **old, **_card(key),
                       "last": _last_review(key)}
        changed = True
    push["cards"] = {s: _card(k) for s, k in merged.items() if s_c.get(s) != k}
    snap["cards"] = {s: list(k) for s, k in merged.items()}

    # -- склад: «Отработано»
    wh = data.setdefault("warehouse", {})
    cleared = wh.setdefault("cleared", {})
    b_done, s_done = set(_list(base.get("done"))), _dict(server.get("done"))
    for slug, v in s_done.items():
        mine = cleared.get(slug)
        if mine is None and slug in b_done:
            continue                          # пилот вернул карточку в работу на десктопе
        stars, avg = _int(_dict(v).get("stars")), float(_dict(v).get("avg") or 0)
        if mine is None or _int(_dict(mine).get("stars")) < stars:
            cleared[slug] = {"scores": {}, "day": _today(), "passes": 0, **_dict(mine), "stars": stars,
                             "avg": max(avg, float(_dict(mine).get("avg") or 0))}
            changed = True
    push["done"] = {
        s: {"stars": _int(_dict(v).get("stars")), "avg": float(_dict(v).get("avg") or 0)}
        for s, v in cleared.items()
        if (s not in s_done and s not in b_done)
        or (s in s_done and _int(_dict(v).get("stars")) > _int(_dict(s_done[s]).get("stars")))}
    snap["done"] = sorted(set(cleared) | set(s_done) | b_done)

    # -- отсеки
    ch, push["lists"], snap["lists"] = _merge_lists(_dict(base.get("lists")), data, _list(server.get("lists")))
    changed |= ch

    # -- пройденные уроки грамматики
    l_g, s_g = _grammar_done(lang, data), {str(x) for x in _list(server.get("grammar"))}
    if s_g - l_g:
        _grammar_add(lang, data, s_g - l_g)
        changed = True
    push["grammar"] = sorted(l_g - s_g)

    if lang == "en":
        for field, src in (("scores", "verb_scores"), ("phrasal_reps", "phrasal_reps"), ("wf_reps", "wf_reps")):
            mine, theirs = _dict(data.get(src)), _dict(server.get(field))
            if field == "scores":
                mine, theirs = verb_scores(mine), verb_scores(theirs)
            up = {k: _int(v) for k, v in theirs.items() if _int(v) > _int(mine.get(k))}
            if up:
                data[src] = {**_dict(data.get(src)), **up}
                changed = True
            push[field] = {k: _int(v) for k, v in mine.items() if _int(v) > _int(theirs.get(k))}
        mine = {str(k): v for k, v in _dict(data.get("verb_marks")).items() if v in MARKS}
        theirs = {str(k): v for k, v in _dict(server.get("marks")).items() if v in MARKS}
        both = merge_marks(_dict(base.get("marks")), mine, theirs)
        if both != mine:
            data["verb_marks"] = both
            changed = True
        push["marks"] = {k: both.get(k, "") for k in set(both) | set(theirs) if both.get(k) != theirs.get(k)}
        snap["marks"] = both
        mine = {str(k): _int(v) for k, v in _dict(data.get("verb_back")).items()}
        theirs = {str(k): _int(v) for k, v in _dict(server.get("marks_back")).items()}
        back = {k: max(mine.get(k, 0), theirs.get(k, 0)) for k in set(mine) | set(theirs) if k not in both}
        if back != mine:
            data["verb_back"] = back
            changed = True
        push["marks_back"] = {k: v for k, v in back.items() if v > theirs.get(k, 0)}
        for field, src in (("phrasal", "phrasal_known"), ("wf", "wf_known")):
            mine = {str(x) for x in _list(data.get(src))}
            theirs = {str(x) for x in _list(server.get(field))}
            both = merge_set(set(_list(base.get(field))), mine, theirs)
            if both != mine:
                data[src] = sorted(both)
                changed = True
            push[field], push[field + "_unmark"] = sorted(both - theirs), sorted(theirs - both)
            snap[field] = sorted(both)

    # -- опыт раздела
    xp = data["xp"]
    mine, theirs = _int(xp.get("total")), _int(server.get("xp"))
    if theirs > mine:
        xp["total"] = theirs
        if not first:                         # первый обмен — это история, а не сегодняшний день
            by = xp.setdefault("by_day", {})
            by[_today()] = _int(by.get(_today())) + theirs - mine
        changed = True
    if mine > theirs:
        push["xp"] = mine
    return changed, {k: v for k, v in push.items() if v}, snap


# --------------------------------------------------------------------- набор
def _run_key(r: dict) -> tuple:
    return (str(r.get("mode") or ""), _int(r.get("chars")), _int(r.get("typed")), _int(r.get("errors")),
            round(float(r.get("cpm") or 0), 4), round(float(r.get("elapsed") or 0), 4))


def merge_stats(stats: dict, server: dict) -> tuple[bool, dict]:
    """Звание, миссии, клавиши и забеги (stats.json)."""
    changed, push = False, {}
    mine, theirs = _int(stats.get("xp")), _int(server.get("xp"))
    if theirs > mine:
        stats["xp"] = theirs
        changed = True
    push["xp"] = max(mine, theirs)
    ms, s_ms = stats.setdefault("missions", {}), _dict(server.get("missions"))
    for mid, stars in s_ms.items():
        if _int(stars) > _int(_dict(ms.get(mid)).get("stars")):
            ms[mid] = {"stars": 0, "best_cpm": 0, "best_acc": 0, **_dict(ms.get(mid)), "stars": _int(stars)}
            changed = True
    push["missions"] = {m: _int(_dict(v).get("stars")) for m, v in ms.items()
                        if _int(_dict(v).get("stars")) > _int(s_ms.get(m))}
    keys, s_keys = stats.setdefault("keys", {}), _dict(server.get("keys"))
    push["keys"] = {}
    for ch in set(keys) | set(s_keys):
        l = [_int(x) for x in (_list(keys.get(ch)) + [0, 0])[:2]]
        s = [_int(x) for x in (_list(s_keys.get(ch)) + [0, 0])[:2]]
        top = [max(l[0], s[0]), max(l[1], s[1])]
        if top != l:
            keys[ch] = top
            changed = True
        if top != s:
            push["keys"][ch] = top
    runs = [r for r in _list(stats.get("runs")) if isinstance(r, dict)]
    s_runs = [r for r in _list(server.get("runs")) if isinstance(r, dict)]
    have, s_have = {_run_key(r) for r in runs}, {_run_key(r) for r in s_runs}
    oldest = min((float(r.get("ts") or 0) for r in runs), default=0) if len(runs) >= MAX_RUNS else 0
    new = [r for r in s_runs if _run_key(r) not in have and float(r.get("ts") or 0) >= oldest]
    if new:
        stats["runs"] = sorted(runs + new, key=lambda r: float(r.get("ts") or 0))[-MAX_RUNS:]
        stats["total_time"] = float(stats.get("total_time") or 0) + sum(float(r.get("elapsed") or 0) for r in new)
        stats["total_chars"] = _int(stats.get("total_chars")) + sum(_int(r.get("chars")) for r in new)
        changed = True
    s_oldest = min((float(r.get("ts") or 0) for r in s_runs), default=0) if len(s_runs) >= MAX_RUNS else 0
    push["runs"] = [r for r in runs if _run_key(r) not in s_have and float(r.get("ts") or 0) >= s_oldest]
    return changed, {k: v for k, v in push.items() if v}


def merge_path(local: dict[str, dict], server: dict[str, dict]) -> tuple[dict[str, dict], dict[str, dict]]:
    """Уроки «Пути» (правила склейки — lesson_path.merge_item): (записать у себя, отправить на сервер)."""
    keep, push = {}, {}
    for key in local.keys() | server.keys():
        mine, theirs = local.get(key), server.get(key)
        both = merge_item(mine, theirs) if mine and theirs else mine or theirs
        if not isinstance(both, dict):
            continue
        if both != mine:
            keep[key] = both
        if both != theirs:
            push[key] = both
    return keep, push


def is_empty(push: dict, server_xp: int) -> bool:
    """Отправлять нечего: сервер уже знает всё."""
    return (not push.get("langs") and _int(push.get("xp")) <= server_xp
            and not any(push.get(k) for k in ("missions", "keys", "runs", "path")))
