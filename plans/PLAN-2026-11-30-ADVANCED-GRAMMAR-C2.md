# Advanced Grammar in Use — вторая часть (C2)

**Status (2026-11-30):** 10 юнитов C2 написаны и подключены в той же книге Advanced. Ветка `agent/pickle/advanced-grammar-c2`, worktree `D:\tmp\.wt\st-terra-advanced-c2`. PR #73 (C1) ещё ждёт слияния; после слияния нужно подтянуть `origin/master` перед открытием PR для C2.

## Decisions

| Topic | Decision | Date |
|---|---|---|
| Scope | Ten follow-on units `adv011`…`adv020` at C2, same catalog and answer rules as C1. | 2026-11-30 |
| Content origin | Original Russian wording and exercises by Hewings topic syllabus; the book is credited as a source of topics only. No verbatim Cambridge text or drills. | 2026-11-30 |
| Catalog | `advanced/index.json` keeps one book with 20 units; two levels C1 and C2, ten units each. Existing Murphy `u###` catalog and progress keys untouched. | 2026-11-30 |
| Navigation | `← НАЗАД` / `ДАЛЬШЕ →` stay inside the current level; C2 starts at `adv011` with no backward link into C1. | 2026-11-30 |
| Display | Header and lesson hint show the count for the current level (10), not the whole book (20). | 2026-11-30 |
| Gating | No percentage lock; C2 is listed by level only, like C1. | 2026-11-30 |
| Mobile / web | Still deferred until the desktop slice is merged and green. | 2026-11-30 |

## Units

| Id | Topic |
|---|---|
| `adv011` | Negative inversion after negative and limiting adverbials |
| `adv012` | Cleft sentences: `It is … that`, `What … is` |
| `adv013` | Ellipsis and substitution: `do`, `so`, `one`, `those` |
| `adv014` | Nominalisation and long noun groups |
| `adv015` | Determiners and quantifiers: `all`, `every`, `both`, `most of`, `enough` |
| `adv016` | Pronouns and reference: `one`, `that`, `those`, `the former` |
| `adv017` | Reported speech and backshift |
| `adv018` | Reduced clauses after `when`, `although`, `if`, `while`, `once` |
| `adv019` | Modal speculation, including past speculation |
| `adv020` | Hedging and register |

## Gates

- `python -X utf8 tools/advanced_grammar_check.py` — 20 units, 20 written, 0 errors.
- `python -X utf8 -m unittest tests.test_english_advanced_grammar tests.test_english_advanced_ui -v` — 14 tests, OK.
- `python tools/ci_gate.py --only contrast --only i18n --only dep` — result recorded in `docs/HANDOFF.md`.
- Full suite is run separately; known baseline failures are documented in the C1 plan.

## Deferred

- Rebase/merge `origin/master` after PR #73 lands, then open the C2 PR.
- Web-server (`st-web-reference`) and mobile exposure.
- Verbatim Cambridge content (requires a licence).
