"""Достижения: правила, счётчики, перенос прежнего, работа без сети и сверка с сервером."""
from __future__ import annotations

import json
import time
from datetime import date, timedelta

import pytest

from stamina import achievements as rules
from stamina import journal, pilot_achievements as store
from stamina.i18n import LANGS, load_table


def _row(day: int, section: str = "review", lang: str = "de", **more) -> dict:
    return {"day": (date(2026, 1, 1) + timedelta(days=day)).isoformat(), "section": section, "lang": lang,
            "ref": "haus", "ok": True, **more}


def _feed(rows) -> dict:
    tally, got = rules.Tally(), {}
    for r in rows:
        tally = rules.Tally(json.loads(json.dumps(tally.data)))       # счётчики переживают запись в файл
        got.update(tally.feed(r, got))
    return got


def test_streaks_need_every_day() -> None:
    got = _feed(_row(d) for d in range(7))
    assert got["days_7"]["day"] == got["de:streak_7"]["day"] == got["de:reviewer"]["day"] == "2026-01-07"
    assert got["de:first_step"]["day"] == "2026-01-01" and "typing_7" not in got
    assert "days_7" not in _feed(_row(d) for d in (0, 1, 2, 4, 5, 6, 7))
    late = _feed(_row(d) for d in (0, 1, 2, 4, 5, 6, 3))              # день пришёл позже остальных
    assert "days_7" in late


def test_comeback_is_after_a_real_break() -> None:
    assert "comeback" not in _feed([_row(0), _row(7)])
    assert "comeback" in _feed([_row(0), _row(8)])


def test_answers_in_a_row() -> None:
    run = [_row(0, "gender", ref=f"w{i}") for i in range(100)]
    assert "de:gender_100" in _feed(run)
    assert "de:gender_100" not in _feed(run[:60] + [_row(0, "gender", ok=False)] + run[60:])
    assert "de:perfect_session" in _feed(run[:10]) and "de:perfect_session" not in _feed(run[:9])
    assert rules.rule_of("en:gender_100") is None


def test_hard_word_needs_three_and_three() -> None:
    bad, good = _row(0, ok=False), _row(0)
    assert "de:hard_word" in _feed([bad, bad, bad, good, good, good])
    assert "de:hard_word" not in _feed([bad, bad, good, good, good])
    assert "de:hard_word" not in _feed([bad, bad, bad, good, good, bad, good])


def test_dictations_are_different_and_clean() -> None:
    one = [_row(0, "dictation", score=100, ref=f"d{i}") for i in range(7)]
    assert "de:dictation_7" in _feed(one)
    assert "de:dictation_7" not in _feed([one[0]] * 7)
    assert "de:dictation_7" not in _feed([*one[:6], {**one[6], "score": 96}])


def test_check_takes_the_first_day_and_keeps_what_is_earned() -> None:
    facts = {"cpm": [("2026-03-02", 320), ("2026-02-01", 210), ("", 150)], "schulte": [("2026-01-01", 40), ("", 0)],
             "xp": 700}
    got = rules.check(facts, {"rank_100"}, ())
    assert got["cpm_200"]["day"] == "2026-02-01" and got["cpm_300"]["day"] == "2026-03-02"
    assert "schulte_35" not in got and "rank_100" not in got and got["rank_700"]["day"] == ""
    assert rules.check({"schulte": [("2026-01-02", 30.5)]}, (), ())["schulte_35"]


def test_every_text_is_translated() -> None:
    used = {r["text"] for r in (*rules.GENERAL, *rules.LANGUAGE)}
    assert used == set(rules.TEXT)
    names = [s for pair in rules.TEXT.values() for s in pair] + [n for _xp, n in rules.RANKS]
    from stamina.missions import RANKS
    assert [tuple(x) for x in RANKS[1:]] == [tuple(x) for x in rules.RANKS]
    for lang in LANGS:
        if lang != "ru":
            table = load_table(lang)
            for s in names:
                assert table.get(s), (lang, s)
                assert table[s].count("{") == s.count("{"), (lang, s)


@pytest.fixture
def old(tmp_path):
    """Папка пилота от прежней версии: достижений файлом ещё нет."""
    ts = time.mktime((2026, 5, 4, 12, 0, 0, 0, 0, -1))
    files = {
        "stats.json": {"runs": [{"chars": 300, "cpm": 210, "acc": 98.5, "ts": ts}], "missions": {"en-01": {"stars": 3}},
                       "xp": 404},
        "english.json": {"words": {f"w{i}": {"known": True, "known_at": "2026-06-01"} for i in range(10)},
                         "achievements": {"streak_3": "2026-04-03", "чужое": "2026-01-01"},
                         "attempts": [{"ts": ts, "mode": "review", "slug": "cat", "ok": True}]},
    }
    for name, data in files.items():
        (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")
    return tmp_path


def test_old_progress_is_carried_over_with_known_dates(old) -> None:
    new = store.update(old)
    got = store._read(old)["got"]
    assert {k: got[k]["day"] for k in ("cpm_200", "clean_200", "en:known_10", "en:streak_3", "en:first_step", "rank_300")} == {
        "cpm_200": "2026-05-04", "clean_200": "2026-05-04", "en:known_10": "2026-06-01", "en:streak_3": "2026-04-03",
        "en:first_step": "2026-05-04", "rank_300": ""}
    assert "cpm_300" not in got and len(new) >= 6
    assert store.take_new(old) == [], "о прежнем не объявляем"
    items = {x["key"]: x for x in store.view(old)}
    assert items["cpm_300"]["value"] == 210 and not items["cpm_300"]["earned"]
    assert not any(k.startswith("de:") for k in items), "язык, которым не занимались, не показан"


def test_new_one_is_told_once_and_dated_today(old) -> None:
    store.update(old)
    stats = json.loads((old / "stats.json").read_text())
    (old / "stats.json").write_text(json.dumps({**stats, "xp": 701}))
    assert store.update(old) == ["rank_700"]
    assert store._read(old)["got"]["rank_700"]["day"] == date.today().isoformat()
    assert store.take_new(old) == ["rank_700"] and store.take_new(old) == []
    (old / "stats.json").write_text("{}")
    store.update(old)
    assert "rank_700" in store._read(old)["got"], "полученное не отбирают"


def test_journal_counts_without_a_server(tmp_path) -> None:
    for i in range(10):
        journal.add(tmp_path, "gender", lang="fr", ref=f"fr:a:{i}", ok=True, score=100)
    assert set(store._read(tmp_path)["got"]) == {"fr:first_step", "fr:perfect_session"}
    assert store.take_new(tmp_path) == ["fr:perfect_session"]          # первое занятие собрано как прежняя история
    assert {x["key"]: x["value"] for x in store.view(tmp_path)}["fr:gender_100"] == 10
    assert store.grant(tmp_path, "fr:level_a1") and not store.grant(tmp_path, "fr:level_a1")
    assert not store.grant(tmp_path, "fr:level_z9")


def test_exchange_merges_and_resends_after_a_new_server(old) -> None:
    store.update(old)
    assert store.waiting(old)
    sent: list[dict] = []

    def server(body):
        sent.extend(body["items"])
        return {"items": [{"key": x["key"], "day": x["day"], "value": x["value"], "source": "server"}
                          for x in body["items"]] + [{"key": "it:known_10", "day": "2026-07-07", "value": 10},
                                                     {"key": "нет такого", "day": ""}]}

    assert store.exchange(old, server) == ["it:known_10"]
    assert len(sent) == len(store._read(old)["got"]) - 1 and not store.waiting(old)
    store.exchange(old, lambda body: {"items": []})
    assert store.waiting(old) and "it:known_10" in store._read(old)["got"]


def test_a_broken_file_does_not_stop_practice(tmp_path) -> None:
    (tmp_path / store.FILE).write_text('{"got": [1], "tally": 5}', encoding="utf-8")
    journal.add(tmp_path, "review", lang="de", ref="haus", ok=True)
    assert "de:first_step" in store._read(tmp_path)["got"]
