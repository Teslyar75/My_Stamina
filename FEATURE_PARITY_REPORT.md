# Feature Parity Report: Desktop vs Web

**Generated:** 2026-12-01  
**Desktop:** `D:\Star_Typing` (Tkinter, Python)  
**Web:** `D:\Star_Typing\web_star_typing` (React/Vite/TS, Zustand, i18next)

---

## Summary

| Category | Desktop Features | Web Features | Gap Severity |
|----------|------------------|--------------|--------------|
| **English Module** | 11 subtabs, full scanner, missions, grammar (Murphy + Advanced C1/C2), warehouse, book, lists, log, settings | 11 subtabs ✓, unified scanner (web advantage), missions, grammar, warehouse, book, lists, log, settings | Low |
| **Other Languages (DE/FR/ES/IT)** | Grammar (A1-C2, bridges), Scanner, Cards, Vocabulary | **Missing entirely** | **Critical** |
| **Lounge/Trainers** | 8 trainers: Terraformer (strategy), Vim, Docker, Linux, PowerShell, Typing, Speed Reading, Snake/Tetris | 3 trainers: Tetris, Snake, Breakout | **Critical** |
| **Orion/Character Evolution** | Full agent system, character evolution, task progress, agents | Partial: OrionPanel only | **High** |
| **Bridge/Mostik** | 68 bridges (RU-UA→DE), progress, levels/lessons | BridgeScreen.tsx (partial) | **High** |
| **Living Space/Slideshow** | Slideshow, wallpaper, skins | IdleSlideshow.tsx (basic) | Medium |
| **Radio/Comm** | Full radio module | CommPanel.tsx (partial) | Medium |
| **Settings/Skins/i18n** | 7 languages, skin system, full settings | i18next (7 langs), themes, partial settings | Medium |
| **Voice (ASR/TTS)** | Vosk ASR, edge-tts + SAPI TTS, microphone panel | **Not implemented** | **Critical** |
| **Experienced Pilot** | Full keyboard-driven UI, dash hover, timeline | **Not implemented** | **Critical** |
| **Zen/Fullscreen** | zen_mode.py, zen.py, focus mode | ZenPanel.tsx (partial) | High |
| **Missions/XP/Progress** | missions.py, progress tracking, XP, levels | FlightLog API, partial progress | High |
| **Laboratory/Cargo** | Lab (math), Cargo (text processing) | LabPanel, CargoPanel (partial) | Medium |
| **Cockpit/Navigation** | cockpit.py, zone management | Shell (routeStore, zoneScreens) | Low |

---

## Detailed Gap Analysis

### 1. Other Languages (DE/FR/ES/IT) — **CRITICAL**

**Desktop (`stamina/languages/`):**
- `grammar_page.py` — GrammarPage for DE/FR/ES/IT with levels A1–C2, bridges.json integration, theory/exercises flow
- `scanner.py` — Compact scanner with word/sentence audio, translation, hints, focus mode
- `cards.py` — Vocabulary cards with "know/don't know", spaced repetition
- `ctx.py` — LangCtx with TTS/ASR integration
- `speech.py` — edge-tts + SAPI fallback TTS
- `bridges.json` — 68 RU-UA→DE bridge records

**Web:** **No implementation** for DE/FR/ES/IT languages at all.

**Required:**
- Grammar page component (matching desktop flow: levels → lessons → intro → theory blocks → exercises → summary)
- Scanner page (matching desktop: word card, sentence carousel, translation, hint, audio buttons, mic)
- Vocabulary cards with SRS
- Bridge integration (Mostik RU-UA→DE)
- i18n for 7 languages (already have infrastructure)

---

### 2. Lounge/Trainers — **CRITICAL**

**Desktop (`stamina/lounge/`):**
| Trainer | File | Key Features |
|---------|------|--------------|
| Terraformer | `terraformer_trainer.py` + `terraformer_strategy.py` | Isometric strategy game, 8 CEFR levels, missions, buildings, sandworm, fog of war, unit management, blueprint save/load |
| Vim | `vim_trainer.py` + `vim_reference.py` | 12 lessons, 95 keys, F2 reference panel with theory/examples, F1 help |
| Docker | `docker_trainer.py` + `docker_sim.py` | 13 missions, sandbox, F2 reference (103 commands), terminal UI |
| Linux | `terminal_sim.py` + `linux_reference.py` | 12 missions, sandbox, permissions, archives, cron, pipelines |
| PowerShell | `terminal_sim.py` + `powershell_reference.py` | 13 missions, sandbox, pipeline, Where-Object, JSON, ports |
| Typing | `typing_trainer.py` | Core typing practice |
| Speed Reading | `speedread_trainer.py` | Flash, table, bi-page exercises |
| Snake/Tetris | `snake.py`, `tetris.py` | Classic games |

**Web (`frontend/src/lounge/`):**
- Only: Tetris, Snake, Breakout (basic implementations)
- **Missing 5 major trainers**

**Required:** Port all 5 missing trainers with full feature parity.

---

### 3. Orion/Character Evolution — **HIGH**

**Desktop (`stamina/orion.py`, `stamina/agents/`):**
- Character evolution stages (8 stages)
- Agent system (Orion, Pickle, etc.)
- Task progress tracking (`_orion/tasks/`)
- Agent communication, handoffs
- Developer mode (`STAR_TYPING_DEV=1`)

**Web (`frontend/src/orion/`):**
- Only OrionPanel.tsx (UI display)
- No agent system, no task progress, no evolution

---

### 4. Bridge/Mostik — **HIGH**

**Desktop (`stamina/bridge.py`, `bridges.json`):**
- 68 bridge records: "what you'll master / bridge RU-UA→DE / trap"
- Levels → lessons flow
- Progress tracking per bridge
- Keyboard navigation (←/→, PgUp/PgDn)

**Web (`frontend/src/bridge/BridgeScreen.tsx`):**
- Basic bridge screen exists
- Needs full bridge data integration, progress, keyboard nav

---

### 5. Living Space/Slideshow — **Medium**

**Desktop:**
- `slideshow.py` — Crossfade slideshow, wallpaper per skin
- `living_space.py` — Living space with furniture, pets
- Skin-aware backgrounds

**Web:**
- `IdleSlideshow.tsx` — Basic slideshow only
- No living space, no furniture/pets

---

### 6. Radio/Comm — **Medium**

**Desktop (`stamina/radio/`):**
- Radio module with stations, frequencies
- Message encoding/decoding
- Signal visualization

**Web (`frontend/src/radio/CommPanel.tsx`):**
- Partial implementation
- Missing full radio simulation

---

### 7. Settings/Skins/i18n — **Medium**

**Desktop:**
- 7 languages (ru/uk/en/de/es/fr/it) in `stamina/i18n/*.json`
- Skin system (`stamina/skins/`) with ALT_SKIN_GUIDE.md
- Full settings: microphone, TTS rate, ASR, UI scale, backspace behavior, etc.

**Web:**
- i18next with 7 languages ✓
- Theme system (`frontend/src/theme/`) ✓
- SettingsPage.tsx — partial (missing many desktop settings)

---

### 8. Voice (ASR/TTS) — **CRITICAL**

**Desktop:**
- `stamina/voice/mic.py` — Microphone panel, VU meter
- `stamina/voice/stt.py` — Vosk ASR integration
- `stamina/tts_edge.py` — edge-tts (network) + SAPI fallback
- `stamina/speech.py` — Unified TTS with button highlight during playback
- Microphone in Scanner (DE/EN), English scanner

**Web:** **Zero voice implementation**
- No Web Audio API integration for TTS
- No Web Speech API or Vosk WASM for ASR
- No microphone UI

---

### 9. Experienced Pilot — **CRITICAL**

**Desktop (`stamina/ui/experienced.py`, `stamina/ui/timeline.py`):**
- Full keyboard-driven dashboard
- Dash bars (top/right) with hover-expand
- Popup tables for each dash item
- Hotkeys Ctrl+1…9, arrows navigation
- Fullscreen per work window (zen mode integration)
- Slideshow integration
- Multi-monitor support

**Web:** **Not implemented at all**

---

### 10. Zen/Fullscreen — **HIGH**

**Desktop:**
- `stamina/zen_mode.py` — Global zen mode (Ctrl+O), double-ESC exit
- `stamina/zen.py` — FocusMode, underline caret, per-widget zen
- Integrated in: Grammar, Bridge, Lounge, Speed Reading, Lab, Orion

**Web (`frontend/src/zen/`):**
- `ZenPanel.tsx` — Basic fullscreen toggle
- No double-ESC, no nested zen handling, no focus mode

---

### 11. Missions/XP/Progress — **HIGH**

**Desktop:**
- `stamina/missions.py` — Mission definitions, XP rewards
- `stamina/progress/` — Progress tracking, levels, streaks
- Warehouse (spaced repetition)
- Review system (due cards)

**Web:**
- `flightLogApi.ts` — Mission logging
- Partial progress in EnglishPanel
- Missing: unified mission system, XP, levels, streaks, warehouse SRS

---

### 12. Laboratory/Cargo — **Medium**

**Desktop:**
- `stamina/lab/lab.py` — Math trainer, expressions
- `stamina/cargo/processText.py` — Text processing, encoding

**Web:**
- `LabPanel.tsx`, `CargoPanel.tsx` — Partial UI
- Missing full math trainer, text processing logic

---

### 13. Cockpit/Navigation — **Low**

**Desktop:** `cockpit.py` — Zone management, cabin switching, key routing

**Web:** `shell/routeStore.ts`, `shell/zones.ts` — Good parity, modern architecture

---

## Implementation Priority Order

### Phase 1: Critical Foundation (Weeks 1-3)
1. **Voice (ASR/TTS)** — Web Audio API + Web Speech API / Vosk WASM
2. **Other Languages (DE/FR/ES/IT)** — Grammar, Scanner, Cards, Bridges
3. **Lounge: Terraformer** — Most complex, core "rest zone" feature

### Phase 2: Major Trainers (Weeks 4-6)
4. **Lounge: Vim Trainer** + Reference Panel
5. **Lounge: Docker Trainer** + Reference Panel
6. **Lounge: Linux Trainer** + Reference Panel
7. **Lounge: PowerShell Trainer** + Reference Panel

### Phase 3: Core Systems (Weeks 7-9)
8. **Orion/Character Evolution** — Agent system, task progress
9. **Bridge/Mostik** — Full 68 bridges, progress, keyboard nav
10. **Experienced Pilot** — Keyboard dashboard, hotkeys, zen integration

### Phase 4: Polish & Complete (Weeks 10-12)
11. **Zen/Fullscreen** — Full zen_mode parity, double-ESC, focus mode
12. **Missions/XP/Progress** — Unified system, warehouse SRS
13. **Living Space/Slideshow** — Full slideshow, living space
14. **Radio/Comm** — Full radio simulation
15. **Settings** — Complete all desktop settings
16. **Lab/Cargo** — Complete math trainer, text processing

---

## Technical Notes

### Web Advantages to Preserve
- Single Scanner page (vs desktop's per-language scanners)
- 6-zone layout system
- Breadcrumbs navigation
- React component composition
- Lazy loading / code splitting
- Zustand state management
- i18next (better than desktop's custom i18n)

### Desktop Patterns to Port
- Lazy loading of grammar levels (manifest → level data on demand)
- Chunked rendering (6 items per `after(1)` tick)
- Deterministic shuffling (seeded RNG)
- Exact answer matching (ä≠ae, ß≠ss, case-sensitive)
- Error explanations with "why"
- Retry-only-mistakes flow
- 80% threshold for lesson completion
- Single lesson recording (no duplicate XP)

### Architecture Alignment
- Desktop: `stamina/` modules → Web: `frontend/src/` feature folders
- Desktop: `cockpit.py` → Web: `shell/` (routeStore, zoneScreens)
- Desktop: `progress/` → Web: unified progress store
- Desktop: `voice/` → Web: `voice/` (new folder needed)
- Desktop: `zen_mode.py` → Web: `zen/` (enhance existing)

---

## Next Steps

1. **Start Phase 1** — Implement Voice (TTS first, then ASR)
2. **Parallel** — Scaffold DE/FR/ES/IT language modules with Grammar + Scanner
3. **Then** — Terraformer trainer (most complex lounge game)

Each phase should maintain desktop parity while leveraging web advantages (React composition, lazy loading, better state management).