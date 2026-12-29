# Раздел «Орион и агенты» (Ship: Orion & Agents)

> **Область:** подсистема ИИ-ассистентов Орион — реестр агентов, чат, голосовой интерфейс, мостик к коду, уведомления, прогресс задач, роли пилота.
>
> **Префикс узлов:** `ship-`
>
> **Файлы зоны:** `stamina/orion.py`, `stamina/orion_screen.py`, `stamina/orion_link.py`, `stamina/ship_chat.py`, `stamina/agent_dialog.py`, `stamina/agent_connect.py`, `stamina/bridge.py`, `stamina/bridge_settings.py`, `stamina/comm_screen.py`, `stamina/voice_call.py`, `stamina/voice/`, `stamina/task_progress.py`, `stamina/roles.py` и их тесты.

---

## Карта узлов

| ID узла | Файл документации | Исходные файлы | Краткое описание |
|---------|-------------------|----------------|------------------|
| `ship-orion-core` | `sections/ship-orion-core.md` | `stamina/orion.py` | Ядро: реестр агентов, сессии, вызов CLI `opencode`, контроль доступа (COMMANDER/OBSERVER/CREW). |
| `ship-agent-wizard` | `sections/ship-agent-wizard.md` | `stamina/agent_wizard.py`, `stamina/agent_cli.py`, `stamina/openrouter_login.py`, `stamina/model_backup.py`, `stamina/character_dialog.py`, `stamina/orion_guide.py` | Мастер заселения, агенты по подписке, замена модели, характер, инструкция. |
| `ship-orion-screen` | `sections/ship-orion-screen.md` | `stamina/orion_screen.py` | UI экрана Орион: вкладки «Чат» и «Агенты», история диалога, управление агентами. |
| `ship-orion-link` | `sections/ship-orion-link.md` | `stamina/orion_link.py` | Генерация и парсинг deep-link приглашений (`stamina://orion/...`), QR-коды. |
| `ship-ship-chat` | `sections/ship-ship-chat.md` | `stamina/ship_chat.py` | Модель чата: `ChatMessage`, `ChatHistory`, `ChatStore` (персистентность, экспорт, поиск). |
| `ship-agent-dialog` | `sections/ship-agent-dialog.md` | `stamina/agent_dialog.py` | Модальное окно создания/редактирования custom-агентов (валидация, тест, импорт/экспорт JSON). |
| `ship-agent-connect` | `sections/ship-agent-connect.md` | `stamina/agent_connect.py` | Модальное окно подключения по ссылке/QR/ID сессии (парсинг, валидация, ошибки). |
| `ship-bridge` | `sections/ship-bridge.md` | `stamina/bridge.py`, `stamina/bridge_settings.py` | Мостик: сбор контекста (файлы, терминал, ошибки, git), запросы к агентам (патч, команда, объяснение), настройки. |
| `ship-comm-screen` | `sections/ship-comm-screen.md` | `stamina/comm_screen.py` | «Эфир»: общий чат, комнаты, личные диалоги, лента этого компьютера, окно переписки поверх отсеков. |
| `ship-voice` | `ship-voice.md` | `stamina/voice/` | Голосовая подсистема: STT (Vosk/Whisper), TTS (edge-tts/SAPI), микрофон, команды, голосовой чат с агентом. |
| `ship-task-progress` | `ship-task-progress.md` | `stamina/task_progress.py` | Трекер долгих задач: `TaskManager`, `Task`/`TaskProgress`, пул воркеров, UI панель, тосты. |
| `ship-roles` | `ship-roles.md` | `stamina/roles.py` | Роли пилота (COMMANDER…GUEST), матрица разрешений, маппинг в `AccessLevel`, профиль пилота. |

---

## Архитектурные связи

```mermaid
graph TD
    subgraph Core
        OC[OrionCore] -->|реестр/сессии| AS[AgentSpec]
        OC -->|сессии| SS[AgentSession]
    end
    
    subgraph UI
        OS[OrionScreen] -->|вкладка Чат| CT[ChatTab]
        OS -->|вкладка Агенты| AT[AgentsTab]
        CT -->|история| CH[ChatHistory]
        AT -->|добавление| AD[AgentDialog]
        OS -->|подключение| AC[AgentConnect]
    end
    
    subgraph Link
        OL[OrionLink] -->|gen/parse| URL[stamina://orion/...]
        URL --> AC
        URL --> CS[CommScreen]
    end
    
    subgraph Chat
        CH -->|персистентность| CS2[ChatStore]
        CS2 -->|JSON| Disk[(%APPDATA%/orion_chats/)]
    end
    
    subgraph Bridge
        BR[Bridge] -->|контекст| BC[BridgeContext]
        BR -->|запросы| OC
        BR -->|настройки| BS[BridgeSettings]
    end
    
    subgraph Comm
        CS[CommScreen] -->|каналы| CM[CommMessage]
        CS -->|персистентность| Disk2[(%APPDATA%/comm_messages.json)]
    end
    
    subgraph Voice
        VE[VoiceEngine] -->|STT| STT[SpeechToText]
        VE -->|TTS| TTS[TextToSpeech]
        VE -->|микрофон| MIC[Microphone]
        VE -->|команды| VC[VoiceCommands]
        VE -->|агент| AV[AgentVoice]
        AV --> OC
    end
    
    subgraph Tasks
        TM[TaskManager] -->|пул| Task[Task]
        Task -->|прогресс| TP[TaskProgress]
        TM -->|события| UI[UI панели/тосты]
    end
    
    subgraph Roles
        RL[Roles] -->|PilotRole| Perm[RolePermissions]
        RL -->|маппинг| AL[AccessLevel]
        AL --> OC
        Perm --> UI2[UI visibility]
    end
    
    OS --> OC
    BR --> OC
    AV --> OC
    AC --> OC
    CT --> CH
    AT --> AD
    CS --> CM
    VE --> AV
```

---

## Потоки данных

### 1. Запуск чата с агентом
```
User → OrionScreen.AgentsTab → OrionCore.start_session() 
    → AgentSession → ChatHistory → ChatStore.save() 
    → OrionScreen.ChatTab → render
```

### 2. Голосовой вопрос агенту
```
Mic → SpeechToText → VoiceEngine.on_recognition 
    → AgentVoice.on_recognition 
    → OrionCore.continue_session() 
    → TextToSpeech.say() → Speaker
```

### 3. Мостик: запрос патча
```
Editor selection → Bridge.collect_context() → BridgeContext
    → Bridge.request_patch() 
    → OrionCore.invoke_agent(enriched_prompt) 
    → PatchResponse → apply / show diff
```

### 4. Входящее приглашение (deep link)
```
OS/WM → CommScreen.receive_deep_link(url) 
    → OrionLink.parse_link() 
    → CommMessage(type=invite_*) 
    → CommScreen.Inbox + badge + toast
    → User clicks → AgentConnectDialog → OrionCore.start_session()
```

### 5. Долгая задача с прогрессом
```
Code → TaskManager.submit(Task) 
    → WorkerPool.execute() 
    → TaskProgress updates (observer) 
    → UI: status bar spinner + TaskProgressPanel 
    → TaskStatus.COMPLETED → CommScreen.agents channel + toast
```

---

## Роли и доступ (RBAC)

| Действие | COMMANDER | NAVIGATOR | ENGINEER | SCIENCE | COMMS | MEDICAL | CREW | OBSERVER | GUEST |
|----------|-----------|-----------|----------|---------|-------|---------|------|----------|-------|
| Запуск агентов | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ | | |
| Управление агентами | ✓ | | | | | | | | |
| Мостик (чтение) | ✓ | ✓ | ✓ | ✓ | | | ✓ | | |
| Мостик (патчи/команды) | ✓ | | ✓ | | | | | | |
| Голосовой чат | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | | |
| Приглашения (создание) | ✓ | ✓ | | | ✓ | | | | |
| Приглашения (отзыв) | ✓ | | | | | | | | |
| Системные логи | ✓ | | | | | ✓ | | | |
| Настройки Орион | ✓ | | | | | | | | |
| Управление пилотами | ✓ | | | | | | | | |

*Полная матрица в `ship-roles.md`.*

---

## Точки входа в зону

| Точка входа | Файл | Описание |
|-------------|------|----------|
| Кнопка «ОРИОН» в лобби | `lobby_screen.py` | Открывает `OrionScreen` |
| Кнопка «СВЯЗЬ» в лобби | `lobby_screen.py` | Открывает `CommScreen` |
| ПКМ в редакторе → «Спросить Ориона» | `bridge.py` | Открывает Bridge панель |
| Хоткей `Ctrl+Shift+B` | `bridge.py` | Быстрый доступ к Мостику |
| Голосовая команда «Орион, ...» | `voice/commands.py` | Запуск AgentVoice |

---

## Тестирование зоны

| Тестовый файл | Покрываемые модули |
|---------------|-------------------|
| `tests/test_orion.py` | `orion.py` — регистрация, сессии, доступ, invoke_agent |
| `tests/test_orion_screen.py` | `orion_screen.py` — вкладки, чат, агенты, горячие клавиши |
| `tests/test_orion_link.py` | `orion_link.py` — генерация/парсинг ссылок, QR |
| `tests/test_ship_chat.py` | `ship_chat.py` — ChatMessage/History/Store, экспорт, поиск |
| `tests/test_agent_dialog.py` | `agent_dialog.py` — создание/редактирование, валидация, тест |
| `tests/test_agent_connect.py` | `agent_connect.py` — парсинг ссылок, QR, подключение, ошибки |
| `tests/test_bridge.py` | `bridge.py` — контекст, запросы, патчи, команды |
| `tests/test_bridge_settings.py` | `bridge_settings.py` — load/save/update/reset |
| `tests/test_comm_net.py` | «Эфир» на сервере: лента, перевод, очередь, экран, окно |
| `tests/test_voice_engine.py` | `voice/engine.py` — инициализация, say/listen, команды |
| `tests/test_stt.py` | `voice/stt.py` — распознавание, модели |
| `tests/test_tts.py` | `voice/tts.py` — синтез, голоса, кэш |
| `tests/test_mic.py` | `voice/mic.py` — захват, VAD, устройства |
| `tests/test_voice_commands.py` | `voice/commands.py` — регистрация, срабатывание |
| `tests/test_agent_voice.py` | `voice/agent_voice.py` — цикл диалога |
| `tests/test_task_progress.py` | `task_progress.py` — задачи, прогресс, пул, UI |
| `tests/test_roles.py` | `roles.py` — матрица прав, маппинг, профиль |

---

## Конфигурация и персистентность

| Компонент | Путь хранения | Формат |
|-----------|---------------|--------|
| Агенты (builtin) | в коде `orion.py` | Python |
| Агенты (custom) | `%APPDATA%\StarTyping\orion_agents.json` | JSON |
| История чатов | `%APPDATA%\StarTyping\orion_chats\<session_id>.json` | JSON |
| Настройки моста | `%APPDATA%\StarTyping\bridge_settings.json` | JSON |
| Сообщения связи | `%APPDATA%\StarTyping\comm_messages.json` | JSON |
| Профиль пилота | `%APPDATA%\StarTyping\pilot_profile.json` | JSON |
| Модели Vosk | `stamina/voice/models/vosk-model-small-<lang>-*/` | Binary |
| Кэш TTS (edge-tts) | `stamina/voice/cache/<hash>.mp3` | MP3 |
| Прогресс задач | `%APPDATA%\StarTyping\task_progress.json` | JSON (опционально) |

---

## Зависимости

### Внутренние
- `stamina.screens.base` — базовый класс экранов.
- `stamina.i18n` — локализация (7 языков).
- `stamina.settings` — доступ к настройкам пилота.
- `stamina.editor` — доступ к открытым файлам/выделению (для Bridge).
- `stamina.terminal` — доступ к истории терминала (для Bridge).
- `stamina.git` — git статус/diff (для Bridge).

### Внешние (requirements.txt)
- `opencode` — CLI агент (вызывается через subprocess).
- `qrcode[pil]` — генерация QR-кодов.
- `vosk` — STT бэкенд.
- `edge-tts` — TTS бэкенд (приоритетный).
- `pyttsx3` — TTS фоллбэк.
- `pyzbar` / `opencv-python` — декодирование QR (опционально).
- `webrtcvad` — VAD для микрофона.

---

## Расширение зоны

1. **Новые агенты** — `OrionCore.register_agent(AgentSpec(...))` (плагины, пользовательские).
2. **Новые типы задач** — добавить в `TaskType`, реализовать worker в `TaskManager`.
3. **Новые голосовые команды** — `VoiceEngine.register_command(pattern, handler)`.
4. **Новые каналы связи** — расширить `CommMessage.channel`, добавить UI в `CommScreen`.
5. **Новые роли** — добавить в `PilotRole`, заполнить `ROLE_PERMISSIONS`, обновить маппинг в `AccessLevel`.
6. **Новые бэкенды STT/TTS** — реализовать интерфейс `SpeechToText` / `TextToSpeech`, зарегистрировать в `VoiceEngine`.