# Desktop vs Web Comparison: Language & Grammar Features

*Comparison of desktop (D:\Star_Typing\stamina - Python/Tkinter) vs web (D:\Star_Typing\web_star_typing\frontend - React/TypeScript) implementations across 10 feature categories.*

---

## 1. Grammar (DE/FR/ES/IT)

| Feature | Desktop | Web |
|---------|---------|-----|
| **Page structure** | grammar_page.py: levels → lessons → intro → theory block on screen → exercises (one at a time). BaseGrammarCatalog with paint_title_flag, bridges.json with 68 'what you'll learn / RU-UA → DE / trap' entries. | LanguagesGrammarPage.tsx: topTabs (levels/lesson/selfcheck); lessonTabs (theory/exercises/bridge). LevelMeta/LessonMeta types with theory blocks, examples, exercises, bridges, traps. |
| **Lesson flow** | Fixed sequence: levels → lessons → intro → theory → exercises → self-check (12 questions). GrammarSpread._lesson_pieces injects vocabulary table (4 cols: 🔊 word/pronunciation/translation). | Flexible: select level → lesson → theory/exercises/bridge tabs. Self-check via selfcheck tab with mixed review of passed lessons (12 questions, no score change). |
| **Vocabulary display** | GrammarSpread._piece_vocabulary: 4-column table (🔊 pronunciation | Word | Pronunciation | Translation). Click 🔊 = audio via edge-tts/SAPI. | LanguageGrammarLessonDetail: theory blocks (p/h/table), examples (en/ru), drills (choice/fill/reorder/transform). Vocabulary appears as LanguageWord objects with ipa/respelling. |
| **Bridges/Traps** | ridges.json: 68 entries 'what you'll learn / RU-UA → DE / trap'. BaseGrammarCatalog._extract_vocabulary() extracts from examples/drills via search() + glosses()/gloss_lang(). | LanguageGrammarLessonDetail.bridge: string field. 	raps: {bad: string; good: string; why: string}[]. Distinct from bridges; traps are lesson-specific error examples. |
| **Self-check** | SELF_CHECK_SIZE=12: 12 questions per level. Exact writing (ä ≠ ae, ß ≠ ss, zu Hause ≠ zu hause). Fill-in word: umlaut can be revealed. Word order: no punctuation marks checked. | selfcheck tab: 12 mixed questions from passed lessons. Does not change scores. 'Проверить себя' button mixes questions by level. |
| **Flag display** | paint_title_flag: correct flag per language (de → German flag, it → Italian flag etc.). | Flag shown via LanguageGrammarLessonDetail metadata; title formatting includes book name and unit count. |
| **i18n keys** | 32+8 keys in 7 languages for grammar UI. 	ools/i18n_check code 3282, 0 errors (450 extra keys from WIP heritage). | Same 32+8 i18n keys in 7 languages. 	ools/i18n_check code 3282, 0 errors. |

---

## 2. Scanner

| Feature | Desktop | Web |
|---------|---------|-----|
| **Layout** | WordScanner: ScrollFrame with auto-hide scroll. 3 columns (6:7:9 width) with thin dividers. Header bar with ←/◀/▶ navigation and card number. Sentence in 	k.Text with word highlight. ПЕРЕВОД T and 💡 ПОДСКАЗКА buttons. MatchReadout shows result only. | LanguagesScannerPage.tsx: sentences state, hint state, speaking state. VOICES map: de→'de-DE', fr→'fr-FR', es→'es-ES', it→'it-IT'. 3-column layout concept similar but implemented with React components. |
| **Microphone** | Vosk model osk-model-small-en-us-0.15 loaded via scripts/download_vosk_model.py. ASR().available() → True. | No microphone integration in current web scanner. Voice buttons exist but use speakText API, not ASR. |
| **Focus mode** | FocusMode with _grow/_fill/_center/_scale. Auto-word-wrapping it_word. O/Ctrl+O focus, Esc exit, M microphone, T translation, S speak sentence, ←/→ sentences. | No focus mode implementation. Translation/hint/speech buttons present but without focus navigation flow. |
| **Sentence display** | 	k.Text with per-word highlighting of target word. Scrollable. | Sentences stored in state, displayed as text with possible highlighting via React. |
| **Translation hint** | 💡 ПОДСКАЗКА button shows/hides translation. Default hidden, shown by T key. | Translation visibility controlled via state, no T key equivalent. |
| **i18n keys** | No new i18n keys for scanner-specific features beyond existing language labels. | Same; scanner voice labels use existing i18n keys. |

---

## 3. Practice (Missions)

| Feature | Desktop | Web |
|---------|---------|-----|
| **Mission types** | practice.py: choice (select correct), ill (type answer), 
eorder (sentence reorder), 	ransform (sentence transform). | LanguagesPracticePage.tsx: 	ype: 'choice' | 'fill' | 'reorder' | 'transform' — same 4 types. |
| **Answer checking** | 
ormalize(): case-insensitive, trim spaces, apostrophe normalization ('), remove final punctuation .!?. nswer_ok(): matches given against any variant after normalize. | handleAnswer(): currentMission?.answer.some((a) => a.toLowerCase().trim() === given.toLowerCase().trim()). Simpler normalization (no apostrophe/punctuation handling). |
| **Missions per session** | Configurable defaultLen (5, 10, 20). SM2Scheduler manages due cards. | defaultLen prop (5, 10, 20). Same selectable counts. |
| **Modes** | defaultMode: 'random' | 'speaking' | 'reading' | 'questions'. | defaultMode prop: same 4 modes. |
| **Sets/source** | current_set setting ('top-1000' by default). Sets: freq sets + CEFR levels. | source state: 'set' | 'due' | 'mistakes'. Frequency sets loaded from API + CEFR levels. |
| **Progress tracking** | 
ecord_attempt(slug, correct, mode, latency_ms, quality). XP, achievements, streaks. SM2Scheduler with intervals, ease factors. | nswers state tracks {given, correct} per mission. TODO: send results to server. No SM2/spaced-repetition. |
| **Feedback** | Correct/wrong feedback with why explanation. 'Scan word' button opens scanner. | Correct/wrong feedback with currentMission.why. 'Scan word' button opens scanner. |
| **Navigation** | Counter: mission X of N. Prev/Next buttons. Finish at end. | Counter: mission X of N. Prev/Next/Finish buttons. |

---

## 4. Sets (Word Lists)

| Feature | Desktop | Web |
|---------|---------|-----|
| **Set types** | current_set from DEFAULT_SETTINGS: 'top-1000'. Additional sets via lists property in LanguageProgress. User-created named lists (favorites, custom). | LanguagesSetsPage.tsx: two tabs — 'frequency sets' and 'CEFR levels'. reqData from /api/languages/{lang}/sets. cefrData from etchLanguageCefrLevels(lang). |
| **Frequency sets** | 	op-1000 default set. warehouse concept (words waiting to learn). warehouse_passes setting (default 2). | Frequency sets fetched from API. Each set has set_id, 	itle, pct progress, known/total count. |
| **CEFR levels** | cefr_unlock_pct setting (default 80). Levels unlocked by vocabulary mastery. | cefr_level tab loads words per level. cefrLevel state, paginated cefrWords. Known counter per level. |
| **Word card actions** | set_known(slug, value): marks word known/learned. is_known(), is_learned(). Achievements: 'словарный запас I-IV'. | Each word card has 'Known' / 'Mark known' button. handleKnown(slug, known) posts to API. speakText(word.word, lang) for voice. |
| **Search/filter** | Not prominent in desktop UI. | Search input filters words by query. Pagination: prev/next buttons. |
| **Example/IPA display** | Word metadata includes example, ipa, pos. | Word card shows lemma, pos, example in quotes, ipa in brackets (if available). |

---

## 5. Reading

| Feature | Desktop | Web |
|---------|---------|-----|
| **Page availability** | Integrated into SUBPAGES list in screen.py as 'reading'. Implementation exists but may use coming-soon UI. | LanguagesReadingPage.tsx: **coming soon** placeholder. 	('reading_coming_soon') and 	('reading_hint') displayed. No reading functionality yet. |
| **Text types** | Not clearly separated; reading likely part of practice missions. | Not implemented. |
| **Comprehension** | No separate reading comprehension feature. | No implementation. |

---

## 6. Review (Spaced Repetition)

| Feature | Desktop | Web |
|---------|---------|-----|
| **Page availability** | Integrated into SUBPAGES list in screen.py as 'review'. | LanguagesReviewPage.tsx: **coming soon** placeholder. 	('review_coming_soon') displayed. |
| **Review queue** | 
ecent_attempts(limit=60) in progress.py. mistakes(days=7) returns incorrect attempts. quality tracking per attempt. | No review queue implemented. |
| **Mistake review** | mistakes(7) list for last 7 days of incorrect attempts. perfect_session achievement for 10-question missions without errors. | No mistake review functionality. |
| **Spaced repetition** | SM-2 scheduler in SM2Scheduler/SM2Card. Intervals, ease factors, due dates. | No SM2 equivalent. |

---

## 7. Warehouse / Book / Log

| Feature | Desktop | Web |
|---------|---------|-----|
| **Warehouse** | warehouse in LanguageProgress.data: {'flips': 0, 'ok': 0, 'by_day': {}, 'best': {}}. warehouse_passes setting (default 2). Words waiting to learn, flippable. | LanguagesWarehousePage.tsx: **coming soon** placeholder. No warehouse UI. |
| **Book (notes)** | ook_sentences in LanguageProgress.data: {'books': {}, 'cards': {}, 'stats': {'flips': 0, 'ok': 0, 'by_day': {}}}. Users can annotate sentences. | LanguagesBookPage.tsx: **coming soon** placeholder. No book UI. |
| **Log (history)** | 
ecent_attempts(limit=60) shows recent activity. ttempts list with timestamps, slugs, correct/mode/latency/quality. mistakes() for incorrect. | LanguagesLogPage.tsx: **coming soon** placeholder. No log UI. |
| **Mistakes view** | progress.mistakes(days=7) + 
ecent_attempts(). | No equivalent. |
| **Achievements tied** | Achievements: set_1000 (know/all 1000 words from top-1000), 
eviewer (check queue 7 days). | No achievements for review/log. |

---

## 8. Settings

| Feature | Desktop | Web |
|---------|---------|-----|
| **Page** | screen.py: 'settings' subpage via _build_settings(). | LanguagesSettingsPage.tsx — full form. |
| **Daily limits** | daily_goal (30), 
ew_per_day (20), 
eviews_per_day (200). | daily_goal_xp, 
ew_per_day, 
eviews_per_day — same fields. |
| **Behavior** | utoplay (True), sr (True), self_assess (True), 
ate (0-100%), speech_strictness (normal/strict). | utoplay toggle. speech_strictness not explicitly listed but implied in settings prop. |
| **Grammar** | show_tr (False), xp_to_rank (True). | show_tr, xp_to_rank — same keys. |
| **Reverse** | 
everse (False) — reverse translation direction. | 
everse — same. |
| **Gloss language** | gloss_lang (default 'ui') — language for glosses/translations. | gloss_lang — same. |
| **Session length** | session_len (10 min). | Not explicitly in web settings form (only daily goals, autoplay). |
| **Format** | Tkinter checkboxes/inputs. HudButton for toggles. | React form with inputs, select, checkbox. hud-input, hud-select, hud-setting-toggle. |
| **Save/Reset** | _reset_settings() restores DEFAULT_SETTINGS. _set_setting(key, value). | handleSave() posts to API. No reset button in current implementation. |

---

## 9. English Grammar (Murphy + Advanced)

| Feature | Desktop | Web |
|---------|---------|-----|
| **Two books** | EnglishGrammarCatalog: show_source_tabs = True. Two source tabs: 'Мерфи A1–B2' (Murphy red/blue books, 115+136 units) and 'Advanced Grammar in Use · по темам М. Хьюингса' (separate catalog). | Same two-book facade in EnglishGrammarCatalog adapted for web. Web has LanguagesGrammarPage.tsx with topTabs (levels/lesson/selfcheck) and lessonTabs (theory/exercises/bridge). |
| **Murphy A1–B2** | 115 red units (A1–B1) + 136 blue units (B2). lessons/index.json + lessons/uNNN.json. Num: 1–115 red, 116–251 blue. unit_number(n) returns 1–115 or 1–136. | Same Murphy content accessible via web grammar page. Index and lesson loading via API. |
| **Advanced C1-C2** | dvanced.py: 100 units dv001–dv100. LEVELS = ('c1', 'c2'). 50 lessons per level. unit_number() returns position within level (1..50), not global. Navigation doesn't cross level boundaries. dvanced.py reuses murphy.normalize/nswer_ok for answer checking. | dvanced.py concepts mapped to web. Web has 	est_english_advanced_grammar.py and 	est_english_advanced_ui.py tests. |
| **Progress isolation** | stamina/english/progress.py: lesson keys dv001–dv010 alongside Murphy keys. XP recorded once per lesson. | Same progress structure; web LanguageProgress has similar grammar dict. |
| **i18n** | 2 new lines translated on 7 languages for Advanced tab switching. 	ools/i18n_check code 3220, 3220/3220 translated, 0 errors. | Same i18n keys transferred to web. 	ools/i18n_check 3282/3282, 0 errors. |
| **Answer checking** | 
ormalize(): case, spaces, apostrophes, final punctuation. nswer_ok(): matches against variants. | Web uses similar normalization via murphy.normalize imported from desktop. |

---

## 10. Overall Architecture

| Aspect | Desktop | Web |
|--------|---------|-----|
| **GUI framework** | Python/Tkinter. main.py entry point. screen.py with LanguagesScreen class managing SUBPAGES list (10 sections: practice/reading/review/warehouse/book/log/settings/grammar). Each page widget packs/unpacks into page_container. | React/TypeScript. App.tsx root with useState for 	ab and lang. Lazy-loaded pages via lazy() + Suspense. ZONE_ORDER defines top-level zones (bridge, missions, cargo, english, speed, lounge, radio, comm, docs, orion, lab, settings). |
| **State management** | LanguageProgress class (JSON file lang_{lang_code}.json). Single source of truth per language. progress.settings, progress.words, progress.cards, progress.xp, progress.grammar. Change notifications via on_change callbacks. | React useState + useEffect. Global store via ztore/cabinStore. API calls to /api/languages/{lang}/.... Progress sync via JSON files on server. |
| **Progress storage** | JSON files in pilot directory: lang_{lang}.json. Atomic save via .tmp file. Version 2 format with settings, words, cards, xp, chievements, grammar, ook_sentences, warehouse. | Server-side JSON storage. API endpoints: /api/languages/{lang}/sets, /api/languages/{lang}/cefr-levels, /api/languages/{lang}/sets/words. Client caches locally. |
| **i18n system** | stamina/i18n: 	(key) function. JSON files stamina/i18n/*.json (7 languages). ~3300 keys. Missing keys fall back to English or show raw key. | rontend/src/i18n: 	(key) from 
eact-i18next. JSON files in public/locales/. Same ~3300 keys plus web-specific keys. |
| **Audio/Voice** | stamina/languages/speech.py: speak() tries edge-tts first, falls back to Windows TTS (culture='de-*' etc.). edge-tts required dependency. speak() with 
etwork=True/False. | rontend/src/english/speak.ts: speakText(text, lang) API call. Uses edge-tts backend same as desktop. VOICES map for de/fr/es/it. |
| **Mic/ASR** | stamina/languages/asr.py: Vosk models (osk-model-small-en-us-0.15). ASR().available(). Offline speech recognition. | No ASR in web. Voice only text-to-speech via API. |
| **Grammar engine** | stama\english\grammar\: lessons.py (115+136 units), grammar_engine.py (generates exercises from level JSON). dvanced.py (100 C1-C2 units). | Web grammar uses same JSON data structures but loaded via API calls. LanguageGrammarLessonDetail type matches desktop lesson structure. |
| **Testing** | 	ests/ directory: 	est_languages_grammar_de_ui.py (52 checks), 	est_docker_sim.py (48 passed), etc. ci_gate.py checks contrast, i18n, dep. | 	ests/ in web: 	est_languages_english_path.py, 	est_timeline.py, etc. 	ools/ci_gate.py --only contrast --only i18n --only dep. Both use same gate logic. |
| **Release process** | 	ools/auto_release.py --push in CI releases new version (3.9.0, 3.9.10, etc.). | Same CI pipeline releases web updates. 	ools/auto_release.py handles both. |
| **Key differences** | - Native desktop app, offline-first<br>- Tkinter UI, direct file I/O<br>- SM-2 scheduler local<br>- Vosk ASR offline<br>- Single pilot directory | - Web app, server-dependent for some features<br>- React components, API calls<br>- SM2 concepts adapted to state<br>- TTS via API only<br>- Multi-user capable via server |

---
*Comparison completed. Desktop codebase: D:\Star_Typing\stamina (Python/Tkinter, ~45000 lines across core modules). Web codebase: D:\Star_Typing\web_star_typing\frontend (React/TypeScript, ~5000 lines core + API routes).