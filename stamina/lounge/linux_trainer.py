"""Linux-тренажёр: Bash-стенд с живыми файлами и процессами. Поведение — в ``terminal_game``."""
from __future__ import annotations

from stamina.i18n import t as _t
from stamina.theme import CYAN, MUTED, TEXT

from . import linux_reference as ref
from .linux_sim import HOME, LinuxSimulator
from .terminal_game import TerminalTrainerGame, mission_key, typed_char
from .terminal_missions import LINUX_MISSIONS

__all__ = ["LINUX_MISSIONS", "LinuxTrainerGame", "mission_key", "typed_char"]


class LinuxTrainerGame(TerminalTrainerGame):
    """Терминал Linux (Bash): миссии, учебник, песочница — как в Док-станции."""

    game_id = "linux_trainer"
    title = _t("LINUX ТРЕНАЖЁР · BASH ТЕРМИНАЛ")
    missions = LINUX_MISSIONS
    reference = ref
    simulator = LinuxSimulator
    legacy = (1, 2, 4, 5, 6, 7, 8, 12, 10, 15, 16, 17)
    words = ("systemctl", "journalctl", "crontab", "restart", "status", "enable", "disable", "/var/log", "/home/orion",
             "access.log", "crew.csv", "deploy.sh", "config.yml", "syslog", "sort", "uniq", "head", "tail", "xargs", "chmod",
             "chown", "export", "history")

    def prompt(self) -> str:
        cwd = self.sim.cwd
        return f"orion@ship:{'~' + cwd[len(HOME):] if cwd.startswith(HOME) else cwd}$"

    def welcome(self) -> None:
        self._add_output(_t("Добро пожаловать в Linux-тренажёр!"), CYAN)
        self._add_output(_t("Введи команды bash. F1 — помощь, F2 — учебник команд, Tab — автодополнение."), MUTED)
        self._add_output("", TEXT)

    def _autocomplete(self) -> None:
        """Сначала файлы текущей папки — как в настоящем Bash, потом команды."""
        head, _, word = self.command_buffer.rpartition(" ")
        if head and word and not word.startswith("-"):
            hits = self.sim._glob(word + "*")
            if len(hits) == 1:
                full = self.sim.fs.get(self.sim._resolve(hits[0]))
                self.command_buffer = f"{head} {hits[0]}{'/' if full and full['text'] is None else ' '}"
                self.redraw()
                return
            if hits:
                self._add_output("  " + "  ".join(hits[:24]), MUTED)
                self.redraw()
                return
        super()._autocomplete()
