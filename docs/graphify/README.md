# README.md — Star Typing Desktop Architecture Map

## What is this?

This is the architecture documentation map for the Star Typing desktop application (My_Stamina, Python/Tkinter). It provides documentation for porting features to the web version (Wed_Star_Typing_Version).

## Key Files

- **NODE_INDEX.md** — Unified index of all documented nodes/modules
- **DESKTOP_MAP.md** — High-level architecture overview
- **sections/** — Detailed markdown documentation for each module/feature
  - `core-main.md` — Entry point, main loop, cockpit
  - `core-themes.md` — Theme system, skins
  - `core-screens.md` — Screen management, navigation
  - `core-misc-files.md` — All other stamina/*.py files on root level
  - `ship-bridge.md`, `ship-lounge.md` — Bridge and lounge screens
  - `zen-mode.md` — Full-screen zen mode
  - `lang_grammar.md`, `lang_hub.md`, `lang_english.md` — Language modules
  - `trainer_terra.md` — Terraformer game
  - And ~20+ more section files
- **index_parts/** — Raw fragment files used to build NODE_INDEX.md

## Quick Start for Porting

### 1. Find what to port

```bash
# View the unified node index
type docs/graphify/NODE_INDEX.md

# See documentation for a specific module
type docs/graphify/sections/<module-name>.md

# Check coverage percentages
type docs/graphify/COVERAGE.md
```

### 2. Use graphify CLI

The graphify tool is available at:

```bash
# Install (if needed)
pip install graphify

# Generate fresh graph
cd D:\tmp\st-graphify-scratch
graphify update .

# Query the graph
graphify query "grammar lesson flow" --graph graphify-out/graph.json
graphify query "how does english progress work" --graph graphify-out/graph.json
graphify explain "GrammarPage" --graph graphify-out/graph.json
graphify path "OverviewPage" "EnglishTrainerGame" --graph graphify-out/graph.json
```

### 3. Compare desktop vs. web

```bash
# Desktop files
D:\tmp\st-graphify\stamina\

# Web versions (read-only comparison)
D:\tmp\stw-graphify\
```

## Running the Coverage Check Script

```bash
cd D:\tmp\st-graphify
python tools/graphify_map_check.py
```

This script identifies stamina/*.py files (root level only) and checks if they're documented in `docs/graphify/sections/`.

## Section File Format

Each section file follows this format:

```markdown
# section-name — Description

> Commit reference: `commit-hash` (version X.Y.Z)
> Generated from graph: `graph.json` nodes

## Summary
Brief description of what this section covers.

## Files
| Путь | Роль | Ключевые классы | Строки |
|----|------|-----------------|--------|
| stamina/module.py | Description | Class, Function | ~100 |

## Entry Points
- Point of entry: `cockpit.py` → `screen.py` → `module.py`
- Progress keys: `store:module_key`

## Navigation
Flow diagram or description of user navigation

## Testing
- `tests/test_*.py`
- How to test manually

## Web Version Parallels
- Web equivalent: `D:\tmp\stw-graphify/frontend/`
- Differences: list key differences
```

## Key Concepts for Porting

| Desktop Concept | Web Equivalent | Notes |
|-----------------|----------------|-------|
| `screen.py` (screen stack) | Page routing (`/screen/<name>`) | Web uses URL navigation instead of screen stacking |
| `cockpit.py` (main window) | HTTP server + root layout | Web doesn't have a "main window" concept |
| `theme.py` (Tk themes) | CSS variables | Web uses CSS custom properties |
| `zen_mode.py` (full-screen) | Not directly equivalent | Different UI paradigm |
| `store.settings` (local storage) | Session storage / LocalStorage | Web needs different persistence model |
| `<Configure>` events | CSS media queries | Responsive layout handled differently |
| `<Unmap>` events | CSS visibility/classes | Visibility handled via CSS |

## Important Directories

```
D:\tmp\st-graphify\
├── docs\
│   └── graphify\
│       ├── NODE_INDEX.md          # Unified index
│       ├── DESKTOP_MAP.md         # Architecture overview
│       ├── README.md              # This file
│       ├── COVERAGE.md            # Coverage report
│       ├── sections\               # Per-module documentation
│       └── index_parts\            # Raw index fragments
├── stamina\                        # Desktop source (read-only for porting)
├── tools\
│   └── graphify_map_check.py      # Coverage check script
└── tests\                          # Test files (for understanding behavior)

D:\tmp\st-graphify-scratch\
├── graphify-out\
│   ├── graph.json                 # Code structure graph
│   └── GRAPH_REPORT.md
```

## Maintenance

When adding new documentation:

1. Create/update section file in `docs/graphify/sections/`
2. Update appropriate file in `docs/graphify/index_parts/`
3. Run `graphify_map_check.py` to verify coverage
4. Update `COVERAGE.md`

## License

Documentation generated from My_Stamina repository (Star Typing desktop).