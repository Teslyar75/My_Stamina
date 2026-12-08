# DESKTOP_MAP.md — Star Typing Desktop Architecture Map

> Based on commit 2fe2496 (My_Stamina 3.9.26)
> 
> **Architecture type**: Tkinter / Python desktop application
> **Version**: 3.9.26
> **Total Python modules (root level)**: 148 files
> **Documented modules**: 93 files (63% coverage)
> **Undocumented modules**: 55 files (core-misc-files.md)

## High-Level Architecture

```
stamina/
├── cockpit.py          # Main application window, event loop, zen mode handling
├── screen.py           # Screen manager, screen stacking, navigation
├── theme.py            # Theme system, colors, fonts, skin switching
├── monitors.py         # Multi-monitor geometry, work_area, monitor_rect
├── zen_mode.py         # Full-screen zen mode (EscDouble, Ctrl+O)
├── lounge/             # Lounge (main menu / lobby)
│   ├── screen.py       # LoungeScreen
│   ├── docker_sim.py   # Docker simulator
│   ├── docker_trainer.py # Docker trainer UI
│   └── ...
├── english/            # English module (35 files)
├── languages/          # Languages module (core + 5 language plugins)
├── terraformer/        # Terraformer strategy game
├── grammar/            # Grammar pages (DE/FR/ES/IT + EN)
├── bridge/             # Pilot bridge / мостик
└── ... (other modules)
```

## Core Modules (Top-Level stamina/*.py)

| Category | Key Files | Role |
|----------|-----------|------|
| **Entry & Main** | `app.py`, `cockpit.py`, `screen.py`, `theme.py`, `monitors.py`, `zen_mode.py` | Point of entry, main event loop, window management |
| **Screens & Navigation** | `screen.py`, `nav_back.py`, `page_help.py` | Screen stacking, navigation, help |
| **Themes & UI** | `theme.py`, `alt_ui.py`, `alt2_ui.py` | Theme system, alternative UI modes |
| **Zen Mode** | `zen_mode.py`, `zen.py` | Full-screen mode with double-Esc exit |
| **Miscellaneous** | 55 files in core-misc-files.md | Adapt, avatars, backups, hooks, various utilities |

## Language Modules

| Module | Key Files | Description |
|--------|-----------|-------------|
| **English** | `stamina/english/` (35 files) | Full English course: levels, grammar, books, progress |
| **Languages (Hub)** | `stamina/languages/` | Language selection screen, progress per language |
| **Grammar (DE/FR/ES/IT)** | `stamina/languages/plugins/de/fr/it/es/` | Grammar pages with theory, exercises, traps |
| **English Advanced** | `stamina/english/grammar/advanced/` | C1/C2 Advanced Grammar in Use |

## Game & Special Modules

| Module | Description |
|--------|-------------|
| **Terraformer** | Strategy game: colony building, resource management, sandbox |
| **Bridge** | Pilot bridge: progress, agent management, bridges.json |
| **Docker** | Docker trainer: container management, missions |
| **Vim textbook** | VIM reference and trainer |
| **Term games** | Linux/PowerShell terminal trainers |

## Data & Storage

- **Settings**: `store.settings`, `%APPDATA%\Stamina\settings.json`
- **Progress**: Per-module progress in `store` under module-specific keys
- **Cache**: Various caches in `stamina/cache/` or temp directories
- **i18n**: `stamina/i18n/*.json` (7 languages, ~3309 keys)

## Navigation Flow

1. **Launch** → `app.py` / `cockpit.py` → shows language selection
2. **Language selection** → `stamina/languages/screen.py` → chosen language screen
3. **Main modules**: English, Languages, Grammar, Terraformer, Bridge, etc.
4. **Within module**: Screens → Lessons → Exercises → Progress tracking
5. **Zen mode**: Ctrl+O (double Esc to exit), full-screen with hidden UI

## Key Data Flow

```
User input
    ↓
screen.py (screen manager)
    ↓
module-specific handler (english/, languages/, grammar/, etc.)
    ↓
progress updates → store.settings
    ↓
UI refresh → theme.py, monitors.py
    ↓
output: sound (tts_edge.py), images, etc.
```

## Web Version Parallel

The web version (`D:\tmp\stw-graphify`) implements similar concepts:
- **Entry**: HTTP server + page routing instead of Tkinter
- **Screens**: Dynamic imports + URL routing vs. screen stacking
- **Themes**: CSS variables vs. Tk theme system
- **Progress**: Session storage / Redux vs. `store.settings`
- **Zen mode**: Not directly equivalent (different UI paradigm)

## How to Explore Further

1. **Run graphify queries**: `graphify query "<question>" --graph D:\tmp\st-graphify-scratch\graphify-out\graph.json`
2. **Read section docs**: `docs/graphify/sections/` for detailed module documentation
3. **Check coverage**: `COVERAGE.md` for documented vs. undocumented files
4. **Compare with web**: `D:\tmp\stw-graphify\` for web architecture parallels
5. **Test suite**: `tests/` directory for module-specific tests

---
*Generated from graphify_map_check.py analysis. For full module details, see individual section markdown files in docs/graphify/sections/.*