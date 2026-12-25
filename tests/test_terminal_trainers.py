# -*- coding: utf-8 -*-
"""Тренажёры Linux и PowerShell: миссии проходятся, учебник несёт теорию.

Проверяем то, что легко сломать при правке данных: у каждой миссии есть
команды, которые симулятор действительно понимает; каждая тема учебника
объясняет себя (тезисы теории + вступление); панель F2 показывает теорию
той темы, которую выбрал игрок, а не первую попавшуюся.
"""
from __future__ import annotations

import pytest

from stamina.lounge import docker_reference, linux_reference, powershell_reference
from stamina.lounge.docker_trainer import MISSIONS as DOCKER_MISSIONS
from stamina.lounge.linux_trainer import LINUX_MISSIONS
from stamina.lounge.powershell_trainer import POWERSHELL_MISSIONS
from stamina.lounge import terminal_missions as tm
from stamina.lounge.docker_sim import DockerSimulator
from stamina.lounge.linux_sim import LinuxSimulator
from stamina.lounge.ps_sim import PowerShellSimulator

#: (название, миссии, учебник) — одна таблица на оба терминальных тренажёра.
TRAINERS = (
    ("linux", LINUX_MISSIONS, linux_reference),
    ("powershell", POWERSHELL_MISSIONS, powershell_reference),
)


SIMS = {"linux": LinuxSimulator, "powershell": PowerShellSimulator, "docker": DockerSimulator}


def _fallback(sim, cmd: str) -> bool:
    """Симулятор не знает команду (127) или отвечает прежней заглушкой."""
    out, code = sim.execute(cmd)
    return code == 127 or out.startswith("Запрос принят") or "is not recognized" in out


def _play(mission: dict, sim) -> tuple[bool, list[str]]:
    """Пройти миссию эталонным решением. Возвращает (решена, успешные команды)."""
    tm.prepare(mission, sim)
    log: list[str] = []
    assert not tm.solved(mission, sim, "", log), f"{mission['id']} засчитывается без единой команды"
    ok = False
    for cmd in mission["expected"]:
        out, code = sim.execute(cmd)
        if code == 0:
            log.append(cmd)
        ok = tm.solved(mission, sim, out, log)
    return ok, log


@pytest.mark.parametrize("name,missions,reference", TRAINERS)
class TestMissions:
    def test_missions_are_well_formed(self, name, missions, reference):
        ids = [m["id"] for m in missions]
        assert len(ids) == len(set(ids)), f"{name}: повторяются id миссий"
        for mission in missions:
            assert mission["title"].strip(), f"{name}: пустой title"
            assert mission["hint"].strip(), f"{name}.{mission['id']}: пустая подсказка"
            assert mission["desc"].strip(), f"{name}.{mission['id']}: пустое описание"
            assert isinstance(mission["xp"], int) and mission["xp"] > 0
            assert isinstance(mission["expected"], list)
            assert callable(mission["check"])

    def test_missions_in_a_row(self, name, missions, reference):
        sim = SIMS[name]()
        for mission in missions[:-1]:
            assert _play(mission, sim)[0], f"{name}.{mission['id']}: не засчитывается подряд"

    def test_each_mission_starts_from_clean_stand(self, name, missions, reference):
        """К любой миссии можно перейти сразу: нужное состояние создаёт setup."""
        for mission in missions[:-1]:
            assert _play(mission, SIMS[name]())[0], f"{name}.{mission['id']}: не решается с чистого стенда"

    def test_task_does_not_give_the_answer_away(self, name, missions, reference):
        for mission in missions[:-1]:
            assert mission["tips"] and mission["after"], mission["id"]
            for cmd in mission["expected"]:
                if len(cmd) > 8 and not cmd.startswith("/"):
                    assert cmd not in mission["hint"], f"{name}.{mission['id']}: ответ прямо в условии"

    def test_sandbox_is_last_and_free(self, name, missions, reference):
        last = missions[-1]
        assert last["id"] == "sandbox"
        assert last["expected"] == []
        assert last["check"](SIMS[name](), "")

    def test_missions_are_numbered_in_order(self, name, missions, reference):
        numbered = [m for m in missions if m["id"] != "sandbox"]
        for idx, mission in enumerate(numbered, 1):
            assert mission["id"] == f"mission_{idx}", mission["id"]
            assert mission["title"].startswith(f"Миссия {idx}:"), mission["title"]


@pytest.mark.parametrize("name,missions,reference", TRAINERS)
class TestReference:
    def test_topics_have_theory(self, name, missions, reference):
        topics = reference.topics()
        assert len(topics) >= 8, f"{name}: слишком мало тем"
        for topic in topics:
            assert topic["title"].strip(), topic["id"]
            assert topic["blurb"].strip(), topic["id"]
            theory = topic.get("theory") or []
            assert len(theory) >= 2, f"{name}.{topic['id']}: теории меньше двух тезисов"
            for line in theory:
                assert str(line).strip(), topic["id"]

    def test_commands_have_all_fields(self, name, missions, reference):
        seen = set()
        for item in reference.commands():
            assert item["cmd"].strip() and item["desc"].strip() and item["example"].strip()
            assert isinstance(item["sim"], bool)
            assert item["cmd"] not in seen, f"{name}: дубль команды {item['cmd']}"
            seen.add(item["cmd"])

    def test_sim_commands_are_understood(self, name, missions, reference):
        for item in reference.supported():
            assert not _fallback(SIMS[name](), item["cmd"]), \
                f"{name}: отмечена исполняемой, но не работает: {item['cmd']}"

    def test_completions_are_unique_and_nonempty(self, name, missions, reference):
        heads = reference.completions()
        assert heads
        assert len(heads) == len(set(heads))

    def test_search_finds_by_text(self, name, missions, reference):
        assert reference.search("") == reference.commands()
        assert not reference.search("нет-такой-команды-никогда")

    def test_panel_title_names_the_shell(self, name, missions, reference):
        title = reference.PANEL_TITLE.upper()
        assert name.upper() in title
        assert reference.SIM_HINT.strip()
        assert reference.REAL_HINT.strip()


class TestDockerMissions:
    def test_missions_are_numbered_and_end_with_sandbox(self):
        ids = [m["id"] for m in DOCKER_MISSIONS]
        assert ids == [f"mission_{i}" for i in range(1, len(ids))] + ["sandbox"]

    def test_missions_in_a_row_and_alone(self):
        row = DockerSimulator()
        for mission in DOCKER_MISSIONS[:-1]:
            assert _play(mission, row)[0], f"{mission['id']} подряд"
            assert _play(mission, DockerSimulator())[0], f"{mission['id']} с чистого стенда"

    def test_every_topic_has_theory(self):
        for topic in docker_reference.topics():
            theory = topic.get("theory") or []
            assert len(theory) >= 2, f"тема {topic['id']} без теории"
            assert topic.get("blurb"), topic["id"]


class TestSimulators:
    """Стенды меняют состояние по-настоящему и не делят его между пользователями."""

    @pytest.mark.parametrize("cmd,want", [
        ("cd ship && cut -d' ' -f1 access.log | sort | uniq -c | sort -rn | head -n 1", "4 10.0.0.9"),
        ("awk -F, 'NR > 1 { s += $3 } END { print s }' ~/ship/crew.csv", "31400"),
        ("echo a > f; echo b >> f; wc -l < f", "2"),
        ("ls nope 2>/dev/null || echo no", "no"),
        ("X=5; echo \"$X\" '$X'", "5 $X"),
        ("for f in ~/ship/logs/*.log; do grep -c ERROR $f; done | sort -n | tail -n 1", "2"),
        ("if [ -d /tmp ]; then echo yes; else echo no; fi", "yes"),
        ("echo $(whoami)@$(hostname)", "orion@ship"),
        ("sudo cat /etc/shadow | wc -l", "2"),
    ])
    def test_bash(self, cmd, want):
        out, code = LinuxSimulator().execute(cmd)
        assert (out.strip(), code) == (want, 0)

    def test_bash_permissions(self):
        sim = LinuxSimulator()
        assert sim.execute("cat /etc/shadow")[1] != 0
        assert "Permission denied" in sim.execute("echo x > /etc/hosts")[0]
        assert sim.execute("~/ship/deploy.sh")[1] == 126
        assert sim.execute("chmod +x ~/ship/deploy.sh && ~/ship/deploy.sh")[1] == 0

    @pytest.mark.parametrize("cmd,want", [
        ("(Get-Process | Sort-Object CPU -Descending | Select-Object -First 1).Name", "runaway"),
        ("(Get-Service | Where-Object { $_.Status -eq 'Stopped' }).Count", "2"),
        ("$c = Get-Content config.json -Raw | ConvertFrom-Json; \"$($c.name):$($c.port)\"", "Orion:8080"),
        ("(1..4 | ForEach-Object { $_ * $_ }) -join '-'", "1-4-9-16"),
        ("(Import-Csv crew.csv | Measure-Object Salary -Sum).Sum", "31400"),
        ("if (Test-Path C:\\nope) { 'a' } else { 'b' }", "b"),
    ])
    def test_powershell(self, cmd, want):
        out, code = PowerShellSimulator().execute(cmd)
        assert (out.strip(), code) == (want, 0)

    def test_state_is_not_shared_between_users(self):
        for sim, drop, look in (
            (LinuxSimulator, "sudo rm /var/log/syslog", "cat /var/log/syslog"),
            (PowerShellSimulator, "Remove-Item C:\\ship\\app.log", "Get-Content C:\\ship\\app.log"),
        ):
            assert sim().execute(drop)[1] == 0
            assert sim().execute(look)[1] == 0, "удаление одного пользователя видно другому"

    @pytest.mark.parametrize("kind,change,look", [
        ("linux", "echo hi > ~/a.txt; sudo systemctl start radio", "cat ~/a.txt; systemctl is-active radio"),
        ("powershell", "Set-Content a.txt hi; $x = 5; Stop-Process -Name chrome", "Get-Content a.txt; $x; (Get-Process).Count"),
        ("docker", "docker run -d --name z --restart always ship/lab", "docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' z"),
    ])
    def test_state_survives_json(self, kind, change, look):
        import json
        sim = SIMS[kind]()
        sim.execute(change)
        again = SIMS[kind].from_dict(json.loads(json.dumps(sim.to_dict())))
        assert again.execute(look) == sim.execute(look)

    def test_hints_cost_xp(self):
        m = LINUX_MISSIONS[0]
        assert tm.reward(m, 0) == m["xp"] > tm.reward(m, 1) > tm.reward(m, tm.SOLUTION) > 0


@pytest.fixture
def tk_root():
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    root.geometry("900x420")
    root.update()
    yield root
    root.destroy()


@pytest.mark.parametrize("name,reference", (
    ("linux", linux_reference),
    ("powershell", powershell_reference),
    ("docker", docker_reference),
))
class TestReferencePanel:
    """Панель F2 показывает теорию выбранной темы, а не первую попавшуюся."""

    def _panel(self, root, reference):
        from stamina.lounge.docker_ref_panel import DockerReferencePanel

        panel = DockerReferencePanel(root, ref_source=reference,
                                     on_insert=lambda _c: None,
                                     on_run=lambda _c: None,
                                     on_close=lambda: None)
        panel.pack(fill="both", expand=True)
        root.update()
        return panel

    def test_theory_matches_selected_topic(self, tk_root, name, reference):
        panel = self._panel(tk_root, reference)
        try:
            first = reference.topics()[0]
            assert first["blurb"] in panel.visible_theory()
            for topic in reference.topics():
                panel.select_topic(topic["id"])
                tk_root.update()
                text = panel.visible_theory()
                assert topic["blurb"] in text, f"{name}.{topic['id']}: нет вступления"
                for line in topic["theory"]:
                    assert line in text, f"{name}.{topic['id']}: нет тезиса «{line}»"
        finally:
            panel.destroy()

    def test_search_keeps_theory_of_open_topic(self, tk_root, name, reference):
        panel = self._panel(tk_root, reference)
        try:
            topic = reference.topics()[-1]
            panel.select_topic(topic["id"])
            panel.var_query.set("zzz-ничего-нет")
            tk_root.update()
            assert topic["blurb"] in panel.visible_theory()
            panel.var_query.set("")
            tk_root.update()
            assert topic["blurb"] in panel.visible_theory()
        finally:
            panel.destroy()


def test_lobby_counts_missions_itself():
    """Подпись в лобби берёт число миссий из класса, а не из захардкоженного текста."""
    from stamina.lounge.screen import GAMES

    by_id = {game["id"]: game for game in GAMES}
    for gid in ("docker_trainer", "linux_trainer", "powershell_trainer"):
        entry = by_id[gid]
        # песочница — режим, а не миссия: в подписи только настоящие задания
        count = len([m for m in entry["cls"].missions if m["id"] != "sandbox"])
        assert str(count) in entry["subtitle"], (gid, entry["subtitle"])
        assert "8 МИССИЙ" not in entry["subtitle"].upper() or count == 8
