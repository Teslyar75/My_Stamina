"""«Характер агента»: пилот меняет агента обычным текстом.

Текст — документ манер (``orion.character_path``): корабль прикладывает его к каждому
вопросу, поэтому правка действует со следующей реплики. Права доступа он не меняет:
их проверяет сам корабль при запуске агента.
"""
from __future__ import annotations

import tkinter as tk

from stamina import orion, theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.pilot_screens import Modal
from stamina.theme import BG2, CYAN, GREEN, MUTED, PANEL, TEXT, px


def samples() -> tuple[tuple[str, str], ...]:
    """Готовые характеры: (подпись кнопки, вид для orion.default_character)."""
    return ((_t("ДВОРЕЦКИЙ"), "butler"), (_t("СТРОГИЙ НАСТАВНИК"), "mentor"),
            (_t("ВЕСЁЛЫЙ ДРУГ"), "friend"))


class CharacterDialog(Modal):
    """result — сохранённый текст или None."""

    def __init__(self, master, agent_id: str) -> None:
        rec = orion.get(agent_id) or {}
        self.agent_id, self.name = agent_id, str(rec.get("name") or "")
        super().__init__(master, _t("ХАРАКТЕР АГЕНТА"), CYAN)
        self._line(_t("Каким будет {0}?").format(self.name), TEXT, 13, True)
        self._line(_t("Выберите готовый характер или напишите свой обычными словами. "
                      "Агент прочтёт этот текст перед каждым ответом."), MUTED, 10, False)
        row = tk.Frame(self.body, bg=PANEL)
        row.pack(fill=tk.X, pady=(px(10), px(6)))
        for title, kind in samples():
            HudButton(row, title, lambda k=kind: self.fill(orion.default_character(self.name, k)),
                      color=CYAN, height=32, font_size=9).pack(side=tk.LEFT, padx=(0, px(6)))
        self.text = tk.Text(self.body, wrap=tk.WORD, bg=BG2, fg=TEXT, insertbackground=TEXT,
                            relief="flat", font=theme.font(11), width=58, height=13, undo=True)
        self.text.pack(fill=tk.BOTH, expand=True)
        self.fill(orion.read_character(agent_id).strip() or orion.default_character(self.name))
        row = tk.Frame(self.body, bg=PANEL)
        row.pack(fill=tk.X, pady=(px(10), 0))
        HudButton(row, _t("СОХРАНИТЬ  Ctrl+Enter"), self.save, color=GREEN, height=40, font_size=11,
                  active=True).pack(side=tk.LEFT)
        HudButton(row, _t("ОТМЕНА"), self.cancel, height=40, font_size=9).pack(side=tk.RIGHT)
        self.bind("<Control-Return>", lambda _e: self.save() or "break")
        self.text.focus_set()

    def _line(self, text: str, fg, size: int, bold: bool) -> None:
        tk.Label(self.body, text=text, fg=fg, bg=PANEL, anchor="w", justify="left", wraplength=px(480),
                 font=theme.font(size, bold)).pack(fill=tk.X, pady=(px(4), 0))

    def fill(self, text: str) -> None:
        self.text.delete("1.0", tk.END)
        self.text.insert("1.0", text)

    def save(self) -> None:
        text = self.text.get("1.0", tk.END).strip() or orion.default_character(self.name)
        self.result = orion.save_character(self.agent_id, text)
        self.destroy()
