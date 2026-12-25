# -*- coding: utf-8 -*-
"""Стенды работают и на общем веб-сервере: ни один ввод не должен съесть память или время."""
from __future__ import annotations

import time

import pytest

from stamina.lounge.courses import go_run, mongo_sim, sql_run
from stamina.lounge.linux_sim import LinuxSimulator
from stamina.lounge.ps_sim import PowerShellSimulator
from stamina.lounge.safe_regex import RegexError, compile_safe


def _go(body):
    return go_run.run("package main\nimport (\"fmt\"; \"strings\")\nfunc main() {\n" + body + "\nfmt.Print(strings.ToUpper(\"\"))\n}")


CASES = [
    ("go: удвоение строки", lambda: _go('s := "ab"\nfor i := 0; i < 60; i++ { s += s }\nfmt.Println(len(s))')),
    ("go: Repeat", lambda: _go('fmt.Println(len(strings.Repeat("abc", 1<<40)))')),
    ("go: срезы", lambda: _go("var a [][]int\nfor { a = append(a, make([]int, 1000000)) }\nfmt.Println(len(a))")),
    ("go: ReplaceAll", lambda: _go('s := "a"\nfor i := 0; i < 60; i++ { s = strings.ReplaceAll(s, "a", "aaaa") }\nfmt.Println(len(s))')),
    ("mongo: удвоение массива", lambda: mongo_sim.run(
        "db.crew.aggregate([" + ",".join(['{$addFields: {a: ["$a", "$a"]}}'] * 60) + "])")),
    ("mongo: unwind", lambda: mongo_sim.run(
        "db.logs.aggregate([" + ",".join(['{$lookup: {from: "logs", localField: "z", foreignField: "z", as: "x"}}, {$unwind: "$x"}'] * 12) + "])")),
    ("sql: большая строка", lambda: sql_run.run("SELECT length(replace(hex(zeroblob(900000)), '0', '000000000000'))")),
    ("sql: большая таблица", lambda: sql_run.run(
        "CREATE TABLE t AS WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT x, hex(randomblob(500)) FROM c")),
    ("bash: удвоение", lambda: LinuxSimulator().execute(
        "X=ab; for i in {1,2,3,4,5,6,7,8,9,10}; do for j in {1,2,3,4,5,6,7,8,9,10}; do X=\"$X$X\"; done; done")),
    ("bash: вложенные циклы", lambda: LinuxSimulator().execute(
        "for a in {1,2,3,4,5,6,7,8,9}; do for b in {1,2,3,4,5,6,7,8,9}; do for c in {1,2,3,4,5,6,7,8,9}; do for d in {1,2,3,4,5,6,7,8,9}; do echo; done; done; done; done")),
    ("bash: шаблон", lambda: LinuxSimulator().execute("echo aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa | grep -E '(a+)+b'")),
    ("ps: удвоение", lambda: PowerShellSimulator().execute("$x = 'ab'; 1..60 | ForEach-Object { $x += $x }")),
    ("ps: replace", lambda: PowerShellSimulator().execute("$x = 'a'; 1..60 | ForEach-Object { $x = $x -replace 'a','aaaaaaaa' }")),
]


@pytest.mark.parametrize("name,run", CASES, ids=[c[0] for c in CASES])
def test_greedy_input_is_refused_quickly(name, run, monkeypatch):
    monkeypatch.setattr(sql_run, "TIME_LIMIT", 1.0)
    start = time.monotonic()
    res = run()
    assert time.monotonic() - start < 8
    failed = res["error"] if isinstance(res, dict) else res[1] != 0
    assert failed, res


@pytest.mark.parametrize("pattern", ["(a+)+b", "(a|a)*b", "a*a*a*a*b", "(x{1,9}){9}", "["])
def test_dangerous_patterns_are_refused(pattern):
    with pytest.raises(RegexError):
        compile_safe(pattern)


@pytest.mark.parametrize("pattern,text", [("ERROR|WARN", "a WARN b"), (r"^\d+\.\d+$", "10.5"), ("[+*]{2}", "a+*"), (r"\(a\)+", "(a))")])
def test_ordinary_patterns_work(pattern, text):
    assert compile_safe(pattern).search(text)
