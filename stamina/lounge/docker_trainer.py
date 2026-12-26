"""Docker-тренажёр: миссии и стенд Док-станции. Поведение — в ``terminal_game``."""
from __future__ import annotations

from stamina.i18n import t as _t
from stamina.theme import CYAN, MUTED, TEXT

from . import docker_reference as ref
from .docker_sim import DockerSimulator
from .terminal_game import TerminalTrainerGame, mission_key, typed_char
from .terminal_missions import DOCKER_MISSIONS as MISSIONS

__all__ = ["MISSIONS", "DockerTrainerGame", "mission_key", "typed_char"]


class DockerTrainerGame(TerminalTrainerGame):
    game_id = "docker_trainer"
    title = "DOCKER ТРЕНАЖЁР · ДОК-СТАНЦИЯ"
    missions = MISSIONS
    reference = ref
    simulator = DockerSimulator
    legacy = tuple(range(1, 14))
    words = ("ship/radio", "ship/orion", "ship/lab", "ship/scanner", "ship/base", "--name", "--network", "--restart",
             "--detach", "--rm", "--tail", "--filter", "unless-stopped", "always", "volume", "network", "compose",
             "system", "inspect", "create", "connect", "prune", "Dockerfile", "compose.yml")

    def welcome(self) -> None:
        self._add_output(_t("Добро пожаловать на Док-станцию!"), CYAN)
        self._add_output(_t("Введи команды docker. F1 — помощь, F2 — учебник команд, "
                            "Tab — автодополнение."), MUTED)
        self._add_output("", TEXT)
