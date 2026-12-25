"""PowerShell-тренажёр: стенд с объектным конвейером. Поведение — в ``terminal_game``."""
from __future__ import annotations

from stamina.i18n import t as _t
from stamina.theme import CYAN, MUTED, TEXT

from . import powershell_reference as ref
from .ps_sim import VERBS, PowerShellSimulator
from .terminal_game import TerminalTrainerGame, mission_key, typed_char
from .terminal_missions import POWERSHELL_MISSIONS

__all__ = ["POWERSHELL_MISSIONS", "PowerShellTrainerGame", "mission_key", "typed_char"]


class PowerShellTrainerGame(TerminalTrainerGame):
    """Терминал Windows PowerShell: миссии, учебник, песочница — как в Док-станции."""

    game_id = "powershell_trainer"
    title = _t("POWERSHELL ТРЕНАЖЁР · СИСТЕМНЫЙ ИНТЕРФЕЙС")
    missions = POWERSHELL_MISSIONS
    reference = ref
    simulator = PowerShellSimulator
    legacy = (1, 8, 3, 0, 2, 7, 0, 6, 5, 9, 3, 12, 13)      # 0 — такой темы больше нет
    words = (*VERBS, "-Recurse", "-Filter", "-Descending", "-ExpandProperty", "-NoTypeInformation", "-WhatIf",
             "-ItemType", "-LocalPort", "-StartupType", "-First", "-Tail", "-File", "-Sum", "Directory", "Automatic")

    def prompt(self) -> str:
        return f"PS {self.sim.cwd}>"

    def welcome(self) -> None:
        self._add_output(_t("Добро пожаловать в PowerShell-тренажёр!"), CYAN)
        self._add_output(_t("Введи команды PowerShell. F1 — помощь, F2 — учебник команд, Tab — автодополнение."), MUTED)
        self._add_output("", TEXT)
