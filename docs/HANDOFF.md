## i18n setup.ts: 35 TypeScript duplicate property errors (30.11)

Goal: Fix 35 TS1117 errors in `src/i18n/setup.ts` blocking `npm run build` and Docker container restart.

Problem: Each of 6 language blocks (de, en, uk, es, fr, it) in `src/i18n/setup.ts` contains duplicate subpage navigation keys (overview through grammar) causing TS1117 "Duplicate property in object literal" errors. 35 errors total across all language blocks.

Current state (30.11):
✅ **Completed:**
- `LanguagesPanel.tsx` — 2 TS errors fixed: removed scanner check, fixed Warehouse page props (onDuck, onOpenScanner), changed page render conditions from `langProfile &&` to `(langProfile || STUB_PROG)`
- `routes.ts` — `LANGUAGES_PAGES` now has 10 entries (scanner removed to match desktop)
- Ukrainian block (uk) — subpage navigation keys removed (verified: lines no longer contain duplicate keys)

🟡 **German block (de)** — subpage keys KEEP intentionally. This is the desktop reference language with Russian labels matching the desktop SUBPAGES order (overview through grammar).

🔴 **Blockers:**
- English, Spanish, French, Italian blocks — subpage navigation keys still present, need to be removed to eliminate 35 TS1117 errors
- Shell tools (bash, powershell, python) experiencing encoding issues preventing reliable file edits
- Build blocked, Docker container restart blocked

📋 **What needs to be done (Option B):**
Remove subpage navigation keys (`overview`, `sets`, `practice`, `reading`, `review`, `warehouse`, `book`, `log`) from:
1. English block (`en:`)
2. Spanish block (`es:`)
3. French block (`fr:`)
4. Italian block (`it:`)

Keep in German block (`de:`) only — this is the desktop reference.

After removal, run `.venv\Scripts\npx tsc --noEmit` to verify 0 TS1117 errors, then `npm run build` and `docker compose up --build -d` from `D:\Star_Typing\web_star_typing`.

Next: Fix the 35 TS1117 errors in `src/i18n/setup.ts` to unblock build and Docker restart.
