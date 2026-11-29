# RECON — English grammar catalog before the Advanced C1 slice

Date: 2026-11-30. Branch: `agent/pickle/advanced-grammar-c1` (worktree `D:\tmp\.wt\st-terra-advanced-grammar`, based on `96be1e7`). Read-only: no product code was changed. Line references below were checked in this worktree unless a different path is stated.

## 1. Catalog, lesson schema, index generation

- `stamina/english/grammar/lessons.py:1-10` — the catalog is a study syllabus: red Murphy units 1–115 (A1–B1), blue Murphy 116–251 (B2); texts are rewritten in Russian. Files live next to the loader as `lessons/index.json` and `lessons/uNNN.json` (2–4 KB each).
- `stamina/english/grammar/lessons.py:20-25` — `DIR`, `INDEX_PATH`, `RED_UNITS=115`, `BLUE_UNITS=136`, `TOTAL_UNITS=251`, `LEVELS=("a1","a2","b1","b2")`.
- `stamina/english/grammar/lessons.py:31-32` — filename is strictly `u{int(n):03d}.json`.
- `stamina/english/grammar/lessons.py:35-53` — index and the filename set are cached once; lessons are loaded one at a time with an LRU of 32 (`:102-109`). The page never reads all 251 lessons up front.
- `stamina/english/grammar/lessons.py:81-95` — `book_of()` currently knows only `red`/`blue` via the index `book` field (fallback: `blue` iff level B2). `of_book()` filters by the same field.
- `stamina/english/grammar/lessons.py:112-136` — index-order neighbours, `first_unit()`, `total()`, `available()` (counts written files).
- `stamina/english/grammar/lessons.py:139-165` — answer checking: `normalize()` folds apostrophes/space/case/final punctuation; `choice.a` is an integer option index; `lesson_answers()` returns the option text for `choice` and the `a` list otherwise.

Index (`stamina/english/grammar/lessons/index.json`):
- `:2-3` — `title`, `source`; `:4` — `modules` (41 entries); `:293` — `units` (251 entries); `:2554-2575` — `books`: `red` 115 units (A1–B1) and `blue` 136 units (B2).
- Read-only count check: 251 units, level split `A1=30, A2=60, B1=25, B2=136`; every unit has a `module` and `title`.
- **Generator not verified.** No script producing `index.json` was found in `tools/` or `scripts/`; `tools/grammar_lessons_check.py` only validates.

Lesson schema (all 251 files carry these keys): `n, level, module, title, en, summary, can_do, theory, examples, traps, exercises`.
- Representative blue lesson: `stamina/english/grammar/lessons/u116.json:1-14` (header, `can_do`, start of `theory`), `:57-71` (`examples`, `traps`, first exercises).
- `theory` blocks: `h`, `p`, plus `formula` or `table` (`head`/`rows`); validator requires at least one formula/table: `tools/grammar_lessons_check.py:61-88`.
- `examples.en/ru`: English sentence plus Russian translation; `:90-99`.
- `traps`: `bad`/`good`/`why`; 2–4 entries: `:101-108`.
- `exercises`: `choice` (`q` with `___`, `options` ≥2, integer `a`, `why`) or `gap`/`translate` (`q`, `a` list, `why`); 6–12 exercises, at least one `choice` and one `gap`/`translate`; Russian is allowed in `q` only for `translate`, answers must be English: `:110-163`.
- Markdown markers `**`, `##`, `__`, ``` are banned in summary/title/en/theory: `:165-170`.
- Extra fields are not rejected by the validator. `stamina/grammar_ui/spread.py:796-807` already renders optional `attribution` and `original_url` from lesson data — usable for an explicit Hewings/Cambridge “source of topics” credit.

## 2. Levels and gating

- Murphy grammar levels are A1–B2 only: `stamina/english/grammar/lessons.py:25`, `stamina/english/pages_grammar.py:19-20`.
- The full CEFR ladder A1–C2 exists for English **vocabulary**, not grammar: `stamina/english/cefr.py:15-26,46`.
- Word-level unlocking (80% of the previous level) lives in `stamina/english/access.py:18,31-35,55-65`; `level_open()` checks the previous level's word slugs, with captain bypass at `:60-61`. Grammar pages do not call this function today.
- Grammar “done” on desktop is ≥50% of exercises: `stamina/english/progress.py:288-304`, UI fallback `stamina/grammar_ui/spread.py:1220-1247`. Non-English plugins use `GRAMMAR_PASS = 0.8`: `stamina/languages/core/progress.py:15-16,334,347-350`.
- UI level buttons are generated from `catalog.levels` with no lock state: `stamina/grammar_ui/spread.py:253-275`.
- **Conclusion:** a strict “B2 → C1” gate is not present and must be added deliberately if wanted; simply listing `C1` in `catalog.levels` shows it immediately.

## 3. Desktop UI entry points

- Tab registration: `stamina/english/screen.py:23-27` (`("grammar", t("ГРАММАТИКА"))`); lazy subpage construction at `stamina/english/screen.py:157-165`.
- English adapter: `stamina/english/pages_grammar.py:16-49` — `show_source_tabs=False`, `levels=gl.LEVELS`, `current_source_id()=="murphy"`, subtitle derived from `book_of()`.
- Plan/lesson methods: `stamina/english/pages_grammar.py:55-88` (module-grouped `list_plan`, `first_unit`, `level_of`, `load_lesson` with vocabulary extracted from examples/exercises/traps at `:90-143`), `:145-173` (neighbours, hint, progress, answer checking). `GrammarPage` wires this adapter into `GrammarSpread` at `:175-180`.
- Shared model: `stamina/grammar_ui/model.py:8-16` — `SourceTab(id, title, attribution, url)`; `:36-60` — the `GrammarCatalog` protocol the adapter must satisfy.
- Source tab bar: `stamina/grammar_ui/spread.py:230-251` (built only when `show_source_tabs` is true, calls `catalog.sources()`/`current_source_id()`); attribution rendering: `:796-807`.
- Chunked rendering: list `stamina/grammar_ui/spread.py:603-631`, lesson `stamina/grammar_ui/spread.py:742-791`; theory/tables `:913-958`; exercises/feedback/completion `:1047-1253`.
- **Impact:** adding units to the same catalog touches JSON + index + constants + tests only. A separate book/catalog additionally touches `lessons.py` (book helpers/loading), `pages_grammar.py` (adapter, subtitle, source switching), `model.py`/`spread.py` only if a second visible source tab is wanted, and tests. No change to the shared renderer is required for the lesson format itself.

## 4. Web/mobile compatibility contract (deferred work, do not break)

- `D:\tmp\st-web-reference\backend\app\grammar_data.py:17` — regex `^u(\d{3})\.json$`; `:20-34` candidate dirs from `GRAMMAR_LESSONS_DIR`, `settings.repo_root()`, `root/grammar/lessons`, sibling clones; `:37-45` picks the first dir containing `u001.json`; `:48-77` builds a light index by globbing `u*.json` and **ignores `index.json`**; `:80-92` loads a single `uNNN.json` and injects `id`.
- Endpoints: `D:\tmp\st-web-reference\backend\app\api_english.py:2475-2484` (`/grammar/index`), `:2487-2528` (`/grammar/lessons/{unit_id}`), `:2531-2591` (`/grammar/check`).
- Progress/coverage keys: `D:\tmp\st-web-reference\backend\app\course_coverage.py:59-76`, `course_progress.py:123-137`.
- **Contract to preserve:** UTF-8 `uNNN.json` filenames, fields `n, level, module, title, en, summary, theory, exercises`, integer `choice.a`, list `a` for `gap`/`translate`. `book`, `unit`, `can_do`, `traps` and extra fields are ignored by the web index but pass through in the lesson payload. `adv###` filenames will be invisible to the current web/mobile stack — expected, since mobile rollout is deferred.

## 5. Tests, i18n, gate

- `tests/test_english_grammar_lessons.py:13-22` — hard assertions: 251 units, contiguous `n=1..251`, level counts `{"a1":30,"a2":60,"b1":25,"b2":136}`. Adding a separate catalog should keep this file green and add parallel tests rather than loosening it.
- `tests/test_english_grammar_lessons.py:24-30` — every unit's module exists in the index; `:37-65` — lesson matches index and every exercise is answerable; `:84-113` — UTF-8 without BOM and progress semantics.
- Content validator: `tools/grammar_lessons_check.py:29-171` (see §1).
- i18n: seven locale files under `stamina/i18n/` (`ru, uk, en, de, es, fr, it`); `tools/i18n_check.py:23-36,48-84` checks missing keys and placeholders; `tests/test_i18n.py:41-70` checks coverage.
- Gate from repo rules: `python -m unittest discover -s tests`; `python tools/ci_gate.py --only contrast --only i18n --only dep`. Content check: `python tools/grammar_lessons_check.py`.
- **Not verified:** current test/i18n/gate status — nothing was executed during recon.

## 6. Attribution conventions

- Current English Murphy credit is minimal: `stamina/english/grammar/lessons.py:1-5` (“учебный конспект по порядку тем… тексты написаны заново по-русски”) and `index.json:2-3`. No per-lesson license fields.
- German open sources carry explicit CC BY 4.0 credit in source tabs: `stamina/languages/plugins/de/open_sources.py:19-28`; `source.json` with publisher/author/attribution: `tools/import_de_open_sources.py:843-861,1169-1202`; rendering at `stamina/grammar_ui/spread.py:796-807`.
- Repo policy: `docs/tasks/LANG_SENTENCE_RULES.md:20` — “Учебники, платные словари и длинные статьи не копировать.”
- No Cambridge/Hewings attribution or license field exists. With the owner's decision to write original formulations by topic and credit the book as a source of topics only, the safest pattern is a Russian paraphrase plus a per-lesson `attribution`/`original_url` credit via the already-supported renderer fields.

## Explicitly not verified

1. Exact generator/script/procedure that produced `index.json`.
2. Actual mobile client grammar consumption outside `st-web-reference/frontend`.
3. Current test/i18n/gate status (no commands run during recon).
4. Legal/licensing permissibility of Cambridge *Advanced Grammar in Use* material; this plan uses original text only.
5. Product decision: visible second source tab for the Advanced book vs. a hidden catalog switch, and the exact unlock rule for C1. Both are owner decisions for the next step.
