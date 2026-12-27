# COVERAGE.md — Coverage Report

> Refreshed against desktop commit `084520a` (3.9.32) with `tools/graphify_map_check.py`.
> This checks path references for root-level `stamina/*.py` only; it is not a semantic review of every section. Lounge descriptions were refreshed, while other section prose may reflect earlier snapshots.

## Summary

| Metric | Value |
|--------|-------|
| Total stamina/*.py files (root level) | 122 files |
| Documented files | 122 files |
| Undocumented files | 0 files |
| **Coverage** | **100%** |

## How Coverage is Measured

The `graphify_map_check.py` script:
1. Scans `stamina/` directory for all `*.py` files on root level only (not subdirectories like `stamina/languages/`)
2. Checks if a file is referenced in any markdown file under `docs/graphify/sections/`
3. Reports undocumented files with their estimated roles

## File Categories

### Core Files (documented)
| Category | Files | Sections |
|----------|-------|----------|
| Entry/Main | `app.py`, `cockpit.py`, `screen.py`, `theme.py`, `monitors.py` | `core-main.md` |
| Screens | `nav_back.py`, `page_help.py` | `core-screens.md` |
| Themes | `theme.py`, `alt_ui.py`, `alt2_ui.py` | `core-themes.md` |
| Zen Mode | `zen_mode.py`, `zen.py` | `zen-mode.md` |
| Bridges | `bridge/`, `bridges.json` | `ship-bridge.md` |
| Lounge | `lounge/` | `ship-lounge.md` |
| Orion | `orion/` | `ship-orion.md` |

### English Module (documented)
- All files in `stamina/english/` documented in `lang_english.md`
- 35 files covering: overview, learning, grammar, books, progress, vocabulary

### Languages Module (documented)
- Hub screen: `lang_hub.md`
- Grammar pages: `lang_grammar.md` (DE/FR/ES/IT)
- Language tools, scanner, progress, scheduler, etc.

### Terraformer (documented)
- `trainer_terra.md` documents terraformer strategy game
- Models, render, bay, settings

### Miscellaneous Files (documented)
- `core-misc-files.md` covers 57 files:
  - access.py, adapt.py, alt2_ui.py, avatars.py, backups.py
  - bilinguis_catalog.py, book_check.py, chat_md.py
  - clip_html.py, clipboard.py, comm.py, comm_hook.py
  - compose.py, deps.py, doc_translate.py
  - english_hook.py, guests.py, guide_settings.py
  - hotkeys.py, image_viewer.py, keynav.py
  - lab_data.py, lab_demo.py, lab_hook.py, laboratory.py
  - langdetect.py, languages_hook.py, launch_check.py
  - lounge_hook.py, mailer.py, marks.py, mt_panel.py
  - nav.py, ontop.py, orion_hook.py, owner_key.py
  - pdf_dialog.py, pilot_migrate.py, pilot_pin.py
  - pilot_screens.py, pilot_stats.py, radio_hook.py
  - safe_mode.py, screens.py, shot_editor.py
  - shots.py, sounds.py, speedread_hook.py
  - terraformer_bay.py, terraformer_hook.py, terraformer_render.py
  - tk_gc.py, tts_edge.py, typing_style.py
  - updater.py, wheel_router.py, zone_greeting.py

## Status Legend

| Status | Meaning |
|--------|---------|
| ✅ Documented | Has section markdown file with documentation |
| ⏳ In Progress | Documentation is being created |
| ❌ Undocumented | No documentation exists |

## Coverage History

| Date | Coverage | Notes |
|------|----------|-------|
| Initial | ~37% | Only core sections existed |
| +core-misc-files.md | 100% | Added 55 undocumented files |
| Commit `084520a` | 100% | 122 root-level Python files mapped; 0 uncovered |

## Next Steps

1. **Run coverage check**: `python tools/graphify_map_check.py`
2. **Verify each undocumented file** has a place in `docs/graphify/sections/`
3. **Add missing sections** if new modules are added to stamina/
4. **Update NODE_INDEX.md** when adding new documentation

## Related Commands

```bash
# Generate this report fresh
python tools/graphify_map_check.py

# Run full test suite for module verification
pytest tests/ -q

# Check i18n keys
python tools/i18n_check

# Quality gate
python tools/ci_gate.py --only contrast --only dep
```