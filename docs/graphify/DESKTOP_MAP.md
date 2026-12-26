# DESKTOP_MAP.md — Star Typing Desktop Architecture Map

> Refreshed against desktop commit `084520a` (Star Typing 3.9.32); Lounge details are checked against the desktop source.
> 
> **Architecture type**: Tkinter / Python desktop application
> **Version**: 3.9.32
> **Total Python modules (root level)**: 122 files
> **Documented modules**: 122 files (100% coverage)
> **Undocumented modules**: 0 files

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

## Lounge Reference (Desktop)

The desktop Lounge presents eight cards in this order: **Tetris, Snake, Breakout, Terraformer, VIM, Docker, Linux, PowerShell**. The map's `ship-lounge-*` sections describe their launch paths, controls, help, and content sources. The web Lounge was aligned to the same card count and order; Terraformer now opens from the Lounge.

Web UI parity does not yet mean one shared content database for every trainer: VIM lessons/help use shared content data, terminal mission/help definitions remain in backend code, and Terraformer strategy state remains in browser storage.

## Core Modules (Top-Level stamina/*.py)

| Category | Key Files | Role |
|----------|-----------|------|
| **Entry & Main** | `app.py`, `cockpit.py`, `screen.py`, `theme.py`, `monitors.py`, `zen_mode.py` | Point of entry, main event loop, window management |
| **Screens & Navigation** | `screen.py`, `nav_back.py`, `page_help.py` | Screen stacking, navigation, help |
| **Themes & UI** | `theme.py`, `alt_ui.py`, `alt2_ui.py` | Theme system, alternative UI modes |
| **Zen Mode** | `zen_mode.py`, `zen.py` | Full-screen mode with double-Esc exit |
| **Miscellaneous** | 57 files in core-misc-files.md | Access rules, zone greetings, adapt, avatars, hooks, and utilities |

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

The web version (`D:\Star Typing Web`) implements similar concepts:
- **Entry**: HTTP server + page routing instead of Tkinter
- **Screens**: Dynamic imports + URL routing vs. screen stacking
- **Themes**: CSS variables vs. Tk theme system
- **Progress**: API-backed progress for several trainers; Terraformer still stores strategy state in browser storage
- **Zen mode**: Shared Help and fullscreen controls are present in Lounge trainers

## How to Explore Further

1. **Run graphify queries**: `graphify query "<question>" --graph <separate-copy>\graphify-out\graph.json`
2. **Read section docs**: `docs/graphify/sections/` for detailed module documentation
3. **Check coverage**: `COVERAGE.md` for documented vs. undocumented files
4. **Compare with web**: `D:\Star Typing Web\` for current web implementation
5. **Test suite**: `tests/` directory for module-specific tests

---
*Generated from graphify_map_check.py analysis. For full module details, see individual section markdown files in docs/graphify/sections/.*