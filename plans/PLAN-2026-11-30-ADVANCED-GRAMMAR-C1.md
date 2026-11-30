# Advanced Grammar in Use continuation for English (C1, then C2)

**Status (2026-11-30):** all four steps are done on the clean branch `agent/pickle/advanced-grammar-c1-clean` from `origin/master` (`726efe3`); PR #73 is open, the earlier PR #72 was closed because it carried an unrelated unmerged commit. Next: merge, then C2. Work happens in worktree `D:\tmp\.wt\st-terra-advanced-grammar`.

## Decisions

| Topic | Decision | Date |
|---|---|---|
| Order of work | Implement in the main Star Typing app first; only then expose in the mobile app. | 2026-11-30 |
| Content origin | Original wording and exercises based on the syllabus of *Advanced Grammar in Use* (Martin Hewings). No verbatim copying of Cambridge text or drills; the book is credited as a source of topics only. | 2026-11-30 |
| First scope | 10 units at C1, vertical slice end to end; C2 follows in a later step. | 2026-11-30 |
| Placement | A separate grammar book/catalog with `adv###` unit ids, unlocked after B2.2; the existing blue-Murphy `u###` catalog stays untouched. | 2026-11-30 |
| Verbatim reproduction | Deferred by owner — not part of this plan. Revisit only with a license. | 2026-11-30 |
| Mobile rollout | Deferred until the desktop slice is green and merged. | 2026-11-30 |
| C1 access | Listed after B2.2 with no percentage lock. Grammar UI has no level gating today; no new lock logic will be added. | 2026-11-30 |
| Source tab label | `Advanced Grammar in Use` (book title) with credit “по темам М. Хьюингса”; lessons state that formulations and exercises are original. | 2026-11-30 |
| Id space | Advanced units use string ids `adv001`…`adv010` in their own catalog; Murphy `u001`…`u251` and its hard 251-unit tests stay untouched. Progress keys must accept the string ids without colliding with numeric Murphy keys. | 2026-11-30 |

## Order

Each step is one commit plus a gate. Base gate: `python -m unittest discover -s tests`. When i18n/skins/dependencies are touched, also `python tools/i18n_check.py` and `python tools/ci_gate.py --only contrast --only i18n --only dep`. Content steps also run `python tools/grammar_lessons_check.py` and the new Advanced validator.

1. **RECON — done** (`729592c`): map catalog, gating, UI entry points, web-server compatibility. Output `ops/advanced-grammar-c1-2026-11-30/RECON.md`. No code changes.
2. **Catalog and content — done** (`bbe3aef`): added `stamina/english/grammar/advanced.py` (own index/cache/loaders, reuse Murphy answer checks), `advanced/index.json`, `advanced/adv001.json`…`adv010.json` (10 original C1 lessons by Hewings topic sequence), `tools/advanced_grammar_check.py`, `tests/test_english_advanced_grammar.py`. Gate passed: 25 targeted tests, Advanced validator 0 errors. Note: the old Murphy validator reports 12 pre-existing content complaints in `u213/u217/u218/u222/u227/u233/u235/u238/u239/u240/u244/u248`; they were not introduced here and are out of scope.
3. **Desktop wiring — done** (`5303f12`): `progress.py` accepts string keys via `_grammar_key` (numeric Murphy keys unchanged); `pages_grammar.py` is a two-source facade with `murphy` / `advanced` `SourceTab`s and delegates catalog calls to the selected library; 2 i18n keys translated into all 7 locales; `tests/test_english_advanced_ui.py` covers tabs, C1 list/lesson, GUI switching and progress-key isolation. Gate: 29 targeted tests, i18n check 3220/3220, ci_gate all exit 0. Full unittest: 1323 tests, 9 unrelated failures (6 reproduced on clean origin/master, 3 full-suite GUI flakiness).
4. **Handoff and review — done:** `docs/HANDOFF.md` updated with what shipped and what stays deferred; clean branch pushed and PR #73 opened after the owner's go-ahead. Gate: full unittest + ci_gate on the final diff.

## Deferred after this slice

- C2 units in the same Advanced catalog.
- Web-server and mobile exposure: the current `st-web-reference` loader globs `u*.json` only and must be adapted later.
- Verbatim Cambridge text (requires a license).

## Out of scope

- Verbatim Cambridge content and licensed assets.
- C2 units in the first slice (deferred by owner).
- Mobile client and web-server changes (deferred until desktop is merged).
- Telegram/push notifications and automatic basket release.
