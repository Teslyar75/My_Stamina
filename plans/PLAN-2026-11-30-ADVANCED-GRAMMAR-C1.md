# Advanced Grammar in Use continuation for English (C1, then C2)

**Status (2026-11-30):** owner decisions recorded; read-only recon of the desktop grammar catalog is running. No product code changed yet. Next: write `ops/advanced-grammar-c1-2026-11-30/RECON.md`, turn recon findings into executable steps, then implement step by step in this worktree/branch `agent/pickle/advanced-grammar-c1`.

## Decisions

| Topic | Decision | Date |
|---|---|---|
| Order of work | Implement in the main Star Typing app first; only then expose in the mobile app. | 2026-11-30 |
| Content origin | Original wording and exercises based on the syllabus of *Advanced Grammar in Use* (Martin Hewings). No verbatim copying of Cambridge text or drills; the book is credited as a source of topics only. | 2026-11-30 |
| First scope | 10 units at C1, vertical slice end to end; C2 follows in a later step. | 2026-11-30 |
| Placement | A separate grammar book/catalog with `adv###` unit ids, unlocked after B2.2; the existing blue-Murphy `u###` catalog stays untouched. | 2026-11-30 |
| Verbatim reproduction | Deferred by owner — not part of this plan. Revisit only with a license. | 2026-11-30 |
| Mobile rollout | Deferred until the desktop slice is green and merged. | 2026-11-30 |

## Order

Pending recon. Each step will be one commit plus the project gate (`python -m unittest discover -s tests`, plus `python tools/ci_gate.py --only contrast --only i18n --only dep` when skins/i18n/deps are touched).

1. RECON — map the current English grammar catalog, gating, UI entry points, and web-server compatibility. Output: `ops/advanced-grammar-c1-2026-11-30/RECON.md`. No code changes.
2. (to be detailed after recon)
3. (to be detailed after recon)

## Out of scope

- Verbatim Cambridge content and licensed assets.
- C2 units in the first slice (deferred by owner).
- Mobile client and web-server changes (deferred until desktop is merged).
- Telegram/push notifications and automatic basket release.
