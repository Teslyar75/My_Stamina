# -*- coding: utf-8 -*-
"""Курсы «Отдыха»: тексты разбираются, эталоны верны, исполнители безопасны."""
from __future__ import annotations

import importlib.util

import pytest

from stamina.lounge.courses import checker, go_run, loader, mongo_sim, progress, py_run, sql_run, web_run

DAY = progress.DAY


def _python(job):
    return py_run.run_job(job)


def _code_items(course):
    return [(les, it) for les in loader.lessons(course) for it in les["items"] if it["kind"] == "code"]


@pytest.mark.parametrize("course", loader.COURSE_IDS)
def test_course_structure(course):
    lessons = loader.lessons(course)
    assert len(lessons) >= 7
    for les in lessons:
        assert len(les["theory"]) > (150 if les["id"] == "exam" else 300), f"{course}.{les['id']}: теория слишком короткая"
        assert les["module"], les["id"]
        for it in les["items"]:
            if it["kind"] == "code":
                assert it["solution"] not in it["prompt"], f"{it['id']}: ответ в условии"


#: Python-курсы: каждое решение — отдельный процесс, поэтому выполняем по одному тесту на задание.
_PY = [(c, it["id"]) for c in loader.COURSE_IDS if loader.LANG[c] == "python" for _l, it in _code_items(c)]
_FAST = [(c, it["id"]) for c in loader.COURSE_IDS if loader.LANG[c] not in ("python", *loader.WEB) for _l, it in _code_items(c)]


@pytest.mark.parametrize("course,item_id", _FAST + _PY)
def test_solution_passes_and_start_does_not(course, item_id):
    _les, it = loader.find_item(course, item_id)
    for lib in it["need"].split():
        if importlib.util.find_spec(lib) is None:
            pytest.skip(f"нет {lib}")
    res = checker.run_code(course, it["solution"], it, python=_python)
    assert res["ok"], (res["error"], res["message"], res["output"][:300])
    if it["start"]:
        assert not checker.run_code(course, it["start"], it, python=_python)["ok"], "заготовка засчитывается без решения"


needs_browser = pytest.mark.skipif(not web_run.browser(), reason="нет Edge/Chrome")


@needs_browser
@pytest.mark.parametrize("course", [c for c, lang in loader.COURSES if lang in loader.WEB])
def test_web_solutions_pass_and_starts_do_not(course):
    """Все задания курса — за один запуск браузера."""
    lang, items = loader.LANG[course], [it for _l, it in _code_items(course)]
    jobs = [checker.web_job(lang, it, code) for it in items for code in (it["solution"], it["start"] or " ")]
    results = web_run.run_jobs(jobs, 90)
    for n, it in enumerate(items):
        good, start = results[2 * n], results[2 * n + 1]
        assert good["ok"], (it["id"], good["error"], good["message"])
        assert checker.rules(it, it["solution"], lang) == "", it["id"]
        assert not start["ok"] or checker.rules(it, it["start"], lang), f"{it['id']}: заготовка засчитывается"


@needs_browser
class TestWeb:
    @staticmethod
    def js(code, **kw):
        return web_run.run_job({"lang": "js", "code": code, "mode": "run", **kw})

    def test_output_error_line_and_picture(self):
        res = self.js("console.log([1, 'a'], {b: null});\nnull.x")
        assert res["output"] == '[1, "a"] {b: null}' and "Строка 2: null.x" in res["error"] and not res["image"]
        page = web_run.run_job({"lang": "html", "code": "<h1>x</h1></script>", "mode": "run"})
        assert not page["error"] and page["image"]

    def test_endless_loop_is_stopped_and_next_run_works(self):
        res = web_run.run_job({"lang": "js", "code": "while (true) {}", "mode": "run"}, timeout=5)
        assert "бесконечный" in res["error"]
        assert self.js("console.log('жив')")["output"] == "жив"

    def test_loop_guard_leaves_strings_and_finite_loops_alone(self):
        res = self.js("const a = 'while(x)', b = `for(;;)${(() => { let n = 0; for (let i = 0; i < 3; i++) n += i; return n; })()}`;"
                      "let k = 0; for (;;) if (++k > 2) break; do k++; while (k < 9); console.log(a, b, k)")
        assert res["output"] == "while(x) for(;;)3 9", res

    def test_no_network_only_study_server(self):
        code = "const r = await fetch('https://example.com/'); console.log(r.status, (await (await fetch('/api/ships/1')).json()).name)"
        assert self.js(code)["output"] == "404 Orion"


@needs_browser
class TestNet:
    PAGE = ("pc1: 192.168.1.10/24; via 192.168.1.1\nr1: 192.168.1.1/24, 10.0.0.1/24; forward\n"
            "srv: 10.0.0.10/24; tcp 80 nginx\npc1 -- r1\nr1 -- srv")

    @staticmethod
    def play(*scripts, page=PAGE):
        return web_run.run_jobs([{"lang": "net", "code": s, "page": page, "mode": "run"} for s in scripts], 60)

    def test_packets_obey_the_rules(self):
        lost, back, nat, ttl, refused, drop = self.play(
            "pc1$ ping 10.0.0.10",
            "srv$ ip route add default via 10.0.0.1\npc1$ ping 10.0.0.10",
            "r1$ iptables -t nat -A POSTROUTING -o eth1 -j MASQUERADE\nsrv$ tcpdump\npc1$ ping 10.0.0.10",
            "srv$ ip route add default via 10.0.0.1\npc1$ traceroute 10.0.0.10",
            "r1$ nc -zv 10.0.0.10 81",
            "srv$ iptables -A INPUT -p tcp --dport 80 -j DROP\nr1$ curl http://10.0.0.10/")
        assert "100% packet loss" in lost["output"], "у srv нет обратного маршрута"
        assert "ttl=63" in back["output"], "один маршрутизатор уменьшает TTL на единицу"
        assert "0% packet loss" in nat["output"] and "IP 10.0.0.1 > 10.0.0.10" in nat["output"]
        assert " 1  192.168.1.1\n 2  10.0.0.10" in ttl["output"]
        assert "Connection refused" in refused["output"] and "timed out" in drop["output"] and drop["image"]

    def test_mistakes_are_explained(self):
        node, command, address, gate = self.play("pc7$ ping 1.1.1.1", "pc1$ rm -rf /", "pc1$ ip addr add 1.2.3.400/24 dev eth0",
                                                 "pc1$ ip route add default via 10.0.0.1")
        assert "Узлы здесь: pc1, r1, srv" in node["error"] and "command not found" in command["error"]
        assert "неверный адрес" in address["error"] and "invalid gateway" in gate["error"]

    def test_loops_and_long_scripts_end(self):
        page = ("r1: 10.0.0.1/24; forward; via 10.0.0.2\nr2: 10.0.0.2/24; forward; via 10.0.0.1\nr1 -- sw1\nr2 -- sw1\n"
                "sw1 -- sw2\nsw2 -- sw3\nsw3 -- sw1")
        ring, long = self.play("r1$ ping 8.8.8.8", "r1$ ping 10.0.0.2\n" * 301, page=page)
        assert "100% packet loss" in ring["output"] and "300" in long["error"]

    def test_code_in_the_scheme_is_only_text(self):
        res, = self.play("pc1$ echo <img src=x onerror=document.title=1>")
        assert "<img" in res["output"] and not res["error"]


class TestLoader:
    @pytest.mark.parametrize("text", [
        "текст вне урока", "== a\nтеория", "== a | A\nтеория", "== a | A\nт\n? в\n( ) x\n( ) y\n! z",
        "== a | A\nт\n>> Z\nусловие\n%%solution\n1", "== a | A\nт\n>> Z\nу\n%%nope\n1",
    ])
    def test_author_mistakes_are_reported(self, text):
        with pytest.raises(loader.CourseError):
            loader.parse(text)


class TestSql:
    def test_any_correct_query_counts(self):
        _l, it = loader.find_item("sql", "leftjoin.2")
        other = "SELECT name, (SELECT COUNT(*) FROM crew WHERE ship_id = ships.id) AS people FROM ships"
        assert sql_run.run(other, it)["ok"]
        wrong = "SELECT s.name, COUNT(*) AS people FROM ships s LEFT JOIN crew c ON c.ship_id = s.id GROUP BY s.id"
        assert not sql_run.run(wrong, it)["ok"], "COUNT(*) насчитает 1 человека на пустом корабле"

    def test_wrong_order_is_explained(self):
        _l, it = loader.find_item("sql", "order.2")
        assert "ORDER BY" in sql_run.run("SELECT * FROM (SELECT name, salary FROM crew ORDER BY salary DESC, name LIMIT 3) ORDER BY salary", it)["message"]

    @pytest.mark.parametrize("code", ["ATTACH 'evil.db' AS x", "VACUUM INTO 'evil.db'", "SELECT load_extension('x')"])
    def test_no_access_to_files(self, code, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        assert sql_run.run(code)["error"]
        assert not list(tmp_path.iterdir())

    def test_endless_query_is_stopped(self, monkeypatch):
        monkeypatch.setattr(sql_run, "TIME_LIMIT", 0.2)
        res = sql_run.run("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT COUNT(*) FROM c")
        assert "остановлен" in res["error"]

    def test_each_run_gets_fresh_database(self):
        sql_run.run("DELETE FROM mission_crew; DROP TABLE mission_crew;")
        assert "12" in sql_run.run("SELECT COUNT(*) FROM mission_crew")["output"]


class TestMongo:
    def test_elem_match_differs_from_separate_conditions(self):
        db = mongo_sim.Mongo()
        loose = db.execute('db.ships.find({"modules.name": "radar", "modules.power": {$gt: 20}})')[0]
        strict = db.execute('db.ships.find({modules: {$elemMatch: {name: "radar", power: {$gt: 20}}}})')[0]
        assert {d["_id"] for d in loose} == {"Orion", "Vega"} and [d["_id"] for d in strict] == ["Vega"]

    @pytest.mark.parametrize("query,text", [
        ("db.crew.find({home.planet: 1})", "кавычки"), ("db.crew.find({role: pilot})", "кавычках"),
        ("db.crew.updateOne({name: 'Ada'}, {age: 1})", "$set"), ("db.crew.insertOne({_id: 1})", "E11000"),
        ("db.crew.find({name: /(a+)+b/})", "повтор"), ("db.crew.find(", "")])
    def test_errors_are_explained(self, query, text):
        error = mongo_sim.run(query)["error"]
        assert error and text in error

    def test_null_matches_missing_field(self):
        assert len(mongo_sim.Mongo().execute("db.crew.find({bonus: null})")[0]) == 8


def _go(body: str, imports: str = '"fmt"') -> tuple[str, str]:
    return go_run.execute(f"package main\nimport ({imports})\nfunc main() {{\n{body}\n}}\n")


class TestGo:
    @pytest.mark.parametrize("body,want", [
        ("fmt.Println(7/2, -7/2, -7%3, 7/2.0, 0.1+0.2, 1e21)", "3 -3 -1 3.5 0.3 1e+21"),
        ("var x uint8 = 250\nx += 10\nfmt.Println(x)", "4"),
        ("a := []int{1,2,3}\nb := a[:2]\nb = append(b, 9)\nfmt.Println(a, len(b), cap(b))", "[1 2 9] 3 3"),
        ("a := [2]int{1,2}\nb := a\nb[0] = 9\nfmt.Println(a, b, a == b)", "[1 2] [9 2] false"),
        ("for i, r := range \"aЯ\" { fmt.Print(i, string(r), \" \") }\nfmt.Println(len(\"aЯ\"))", "0a 1Я 3"),
        ("for i := 0; i < 3; i++ { defer fmt.Print(i) }", "210"),
        ("var fs []func() int\nfor i := 0; i < 3; i++ { fs = append(fs, func() int { return i }) }\nfmt.Println(fs[0](), fs[2]())", "0 2"),
        ("m := map[string]int{\"b\": 2, \"a\": 1}\nv, ok := m[\"z\"]\nfmt.Println(m, v, ok)", "map[a:1 b:2] 0 false"),
        ("type P struct{ X, Y int }\np := &P{1, 2}\nq := *p\nq.X = 9\nfmt.Printf(\"%v %+v %T\\n\", *p, q, q)", "{1 2} {X:9 Y:2} main.P"),
        ("fmt.Printf(\"%5.1f|%-4s|%04d|%x|%q|%t|%d%%\\n\", 3.14159, \"ab\", 42, 255, \"hi\", true, 5)", "  3.1|ab  |0042|ff|\"hi\"|true|5%"),
        ("fmt.Printf(\"%d\\n\", \"s\")", "%!d(string=s)"),
    ])
    def test_matches_real_go(self, body, want):
        out, err = _go(body)
        assert (out.strip("\n"), err) == (want, "")

    @pytest.mark.parametrize("body,err", [
        ("x := 1", "declared and not used: x"), ("var a int = \"s\"\nfmt.Println(a)", "cannot use"),
        ("a := 1\nfmt.Println(a + 2.5)", "truncated"), ("a, b := 1, 2.5\nfmt.Println(a * b)", "mismatched types"),
        ("fmt.Println(y)", "undefined: y"), ("a := 1\na := 2\nfmt.Println(a)", "no new variables"),
        ("var s fmt.Stringer\nfmt.Println(s)", "недоступен"),
    ])
    def test_compile_errors(self, body, err):
        out, got = _go(body)
        assert out == "" and err in got

    @pytest.mark.parametrize("body,err", [
        ("ch := make(chan int)\nch <- 1", "deadlock"), ("var m map[string]int\nm[\"a\"] = 1", "nil map"),
        ("a := []int{1}\ni := 5\nfmt.Println(a[i])", "index out of range [5] with length 1"),
        ("var p *int\nfmt.Println(*p)", "nil pointer dereference"), ("a := 0\nfmt.Println(1 / a)", "divide by zero"),
        ("panic(\"boom\")", "panic: boom")])
    def test_runtime_errors(self, body, err):
        assert err in _go(body + "\nfmt.Print()")[1]

    def test_unused_import(self):
        assert "imported and not used" in _go("fmt.Println(1)", '"fmt"; "os"')[1]

    def test_missing_return_and_interface(self):
        assert "missing return" in go_run.execute("package main\nfunc f() int { }\nfunc main() { f() }")[1]
        code = ('package main\nimport "fmt"\ntype S interface{ A() }\ntype T struct{}\nfunc (t *T) A() {}\n'
                "func main() { var s S = T{}; fmt.Println(s) }")
        assert "missing method A" in go_run.execute(code)[1]

    def test_endless_loop_is_stopped(self, monkeypatch):
        monkeypatch.setattr(go_run.G, "TIME_LIMIT", 0.3)
        assert "слишком долго" in _go("for { }\nfmt.Println()")[1]


class TestPythonRunner:
    def test_error_points_to_student_line(self):
        res = py_run.run_job({"code": "x = 1\nprint(x / 0)", "mode": "run"})
        assert "Строка 2: print(x / 0)" in res["error"] and "py_harness" not in res["error"]

    def test_endless_loop_is_killed(self):
        assert "бесконечный цикл" in py_run.run_job({"code": "while True: pass", "mode": "run"}, timeout=2)["error"]

    def test_libraries_go_to_their_own_folder(self):
        cmd = py_run.install_command(["pandas", "нет-такой"], "D:/libs")
        assert cmd[cmd.index("--target") + 1] == "D:/libs" and cmd[-1] == "pandas"


class TestProgress:
    def test_clean_solution_gives_full_xp_once(self):
        st = progress.empty()
        assert progress.record(st, "a", True, 20, now=0) == 20
        assert progress.record(st, "a", True, 20, now=0) == 0 and progress.score(st) == 20

    def test_solution_peek_costs_and_returns_sooner(self):
        st = progress.empty()
        progress.note_hint(st, "a", progress.SOLUTION)
        assert progress.record(st, "a", True, 20, now=0) == 5
        progress.record(st, "b", True, 20, now=0)
        assert progress.due(st, now=1.5 * DAY) == ["a"], "подсмотренное возвращается через день, решённое само — через три"

    def test_intervals_grow_and_failure_resets(self):
        st = progress.empty()
        now = 0.0
        progress.record(st, "a", True, 10, now)
        gaps = []
        for _ in range(3):
            due = st["items"]["a"]["due"]
            gaps.append((due - now) / DAY)
            now = due
            progress.record(st, "a", True, 10, now)
        assert gaps == [3, 7, 21]
        progress.record(st, "a", False, 10, now)
        assert (st["items"]["a"]["due"] - now) / DAY == 1


def test_answers_ignore_spaces_and_quotes():
    it = {"kind": "answer", "accept": ["nn.Linear(10, 5)"]}
    assert checker.check_answer(it, " nn.Linear( 10,5 ) ;") and not checker.check_answer(it, "nn.Linear(5, 10)")


@pytest.fixture
def course(tmp_path, monkeypatch):
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    from stamina.lounge import course_game, store
    monkeypatch.setattr(store, "_path", lambda: tmp_path / "lounge.json")
    root.geometry("1100x700")
    made = []

    def make(cls=course_game.SqlCourse):
        g = cls(root, on_back=lambda: None)
        g.pack(fill="both", expand=True)
        g.start()
        root.update()
        made.append(g)
        return g
    yield make
    for g in made:
        if g.winfo_exists():
            g.destroy()
    root.destroy()


class TestCourseScreen:
    def test_quiz_wrong_then_right(self, course):
        g = course()
        g.open_step(1)
        right = g.item["right"]
        assert not g.answer((right + 1) % len(g.item["options"]))
        assert g.answer(right) and g.score > 0

    def test_check_scores_and_progress_survives_reopen(self, course):
        g = course()
        g.open_lesson(1)
        g.open_step(2)
        g.show_result(True, checker.run_code("sql", g.item["solution"], g.item))
        score = g.score
        assert score == g.item["xp"]
        g.stop()
        g.destroy()
        again = course()
        assert again.lesson_idx == 1 and again.score == score

    def test_draft_is_kept_and_restart_does_not_touch_progress(self, course):
        g = course()
        g.open_step(1)
        g.answer(g.item["right"])
        g.open_step(2)
        g.editor.insert("1.0", "SELECT 1")
        g.open_step(0)
        g.open_step(2)
        assert g.code() == "SELECT 1"
        score = g.score
        g.restart()
        assert g.code() == "" and g.score == score

    def test_hints_go_one_by_one_then_solution(self, course):
        g = course()
        g.open_step(3)
        for _ in g.item["hint"]:
            g.show_hint()
        assert g.item["solution"] not in g.output.get("1.0", "end")
        g.show_hint()
        assert g.item["solution"] in g.output.get("1.0", "end")

    def test_all_courses_are_in_the_lobby(self):
        from stamina.lounge.screen import GAMES
        ids = {g["id"] for g in GAMES}
        assert {f"course_{c}" for c in loader.COURSE_IDS} <= ids
