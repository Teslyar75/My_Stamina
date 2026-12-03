# Voice Subsystem (`stamina/voice/`)

## Назначение
Подсистема голосового ввода/вывода для взаимодействия с Орионом и другими частями приложения. Включает: распознавание речи (STT), синтез речи (TTS), голосовые команды, аудио-устройства.

## Структура директории
```
stamina/voice/
├── __init__.py           # публичный API: VoiceEngine, say(), listen()
├── engine.py             # VoiceEngine — оркестратор STT + TTS
├── stt.py                # SpeechToText — Vosk / Whisper.cpp
├── tts.py                # TextToSpeech — edge-tts / SAPI / pyttsx3
├── mic.py                # Microphone — захват аудио, VAD
├── commands.py           # VoiceCommands — парсинг голосовых команд
├── agent_voice.py        # AgentVoice — голосовой интерфейс к Ориону
├── models/               # модели Vosk (скачиваются при первом запуске)
│   ├── vosk-model-small-ru-0.22/
│   ├── vosk-model-small-en-us-0.15/
│   └── ...
└── cache/                # кэш TTS (mp3 от edge-tts)
```

---

## `engine.py` — `VoiceEngine`

### Назначение
Единая точка входа для голосовых функций. Управляет жизненным циклом STT/TTS, очередью озвучки, режимами прослушивания.

### Публичный API
```python
class VoiceEngine:
    def __init__(self, config: VoiceConfig = None)
    
    # TTS
    def say(text: str, lang: str = "ru", voice: str = None, priority: int = 0) -> Future
    def say_sync(text: str, lang: str = "ru", voice: str = None) -> None
    def stop_speaking() -> None
    def is_speaking() -> bool
    
    # STT
    def listen_once(timeout: float = 10.0, lang: str = "ru") -> str | None
    def start_continuous(callback: Callable[[str], None], lang: str = "ru") -> None
    def stop_continuous() -> None
    def is_listening() -> bool
    
    # Команды
    def register_command(pattern: str, handler: Callable, lang: str = "ru") -> None
    def unregister_command(pattern: str) -> None
    
    # Состояние
    def get_available_languages() -> list[str]
    def get_available_voices(lang: str) -> list[str]
    def set_default_voice(lang: str, voice: str) -> None
```

### `VoiceConfig` (датакласс)
```python
@dataclass
class VoiceConfig:
    stt_backend: Literal["vosk", "whisper"] = "vosk"
    tts_backend: Literal["edge", "sapi", "pyttsx3"] = "edge"
    vosk_model_dir: str = "models/"
    edge_tts_voice_ru: str = "ru-RU-DmitryNeural"
    edge_tts_voice_en: str = "en-US-GuyNeural"
    sample_rate: int = 16000
    vad_aggressiveness: int = 2  # 0-3
    continuous_listening: bool = False
```

### События (callbacks)
- `on_speech_start()` — начало озвучки.
- `on_speech_end()` — окончание озвучки.
- `on_recognition_result(text: str, confidence: float)` — результат STT.
- `on_recognition_error(error: Exception)` — ошибка STT.
- `on_command_matched(command: str, args: dict)` — сработала голосовая команда.

---

## `stt.py` — `SpeechToText`

### Бэкенды
1. **Vosk** (по умолчанию) — офлайн, быстрый, модели ~50 MB на язык.
   - Поддерживаемые языки: ru, en, de, es, fr, it, uk, zh, и др.
   - Модели скачиваются автоматически при первом использовании (`scripts/download_vosk_model.py`).
2. **Whisper.cpp** — более точное, но медленное, требует GGML модель.

### API
```python
class SpeechToText:
    def __init__(self, backend: str = "vosk", model_dir: str = "models/", lang: str = "ru")
    
    def recognize_once(audio_data: bytes, sample_rate: int) -> RecognitionResult
    def start_streaming(callback: Callable[[RecognitionResult], None]) -> None
    def stop_streaming() -> None
    def load_model(lang: str) -> bool
    def unload_model(lang: str) -> None
    def is_model_loaded(lang: str) -> bool
```

### `RecognitionResult`
```python
@dataclass
class RecognitionResult:
    text: str
    confidence: float      # 0.0 - 1.0
    language: str
    backend: str
    processing_time_ms: int
```

### Автозагрузка моделей
При первом запросе языка:
1. Проверка `models/vosk-model-small-<lang>-*/`.
2. Если нет — скачивание с `alphacephei.com/vosk/models` (показывается прогресс).
3. Распаковка, загрузка в память.

---

## `tts.py` — `TextToSpeech`

### Бэкенды (в порядке приоритета)
1. **edge-tts** — нейронные голоса Microsoft Edge (онлайн, высокое качество, бесплатно).
   - Голоса: `ru-RU-DmitryNeural`, `ru-RU-SvetlanaNeural`, `en-US-GuyNeural`, `en-US-JennyNeural`, `de-DE-ConradNeural` и т.д.
   - Кэширует MP3 в `voice/cache/` (ключ = hash(text + voice)).
2. **SAPI (Windows)** — системные голоса Windows (офлайн).
   - Требует установленных голосов в настройках Windows.
3. **pyttsx3** — кроссплатформенный фоллбэк (espeak / nsss / sapi5).

### API
```python
class TextToSpeech:
    def __init__(self, backend: str = "edge", cache_dir: str = "voice/cache/")
    
    def speak(text: str, lang: str = "ru", voice: str = None) -> Future
    def speak_sync(text: str, lang: str = "ru", voice: str = None) -> None
    def stop() -> None
    def is_speaking() -> bool
    def get_voices(lang: str) -> list[VoiceInfo]
    def set_voice(lang: str, voice_id: str) -> None
```

### `VoiceInfo`
```python
@dataclass
class VoiceInfo:
    id: str           # "ru-RU-DmitryNeural"
    name: str         # "Dmitry"
    lang: str         # "ru"
    gender: str       # "Male" / "Female"
    backend: str      # "edge" / "sapi" / "pyttsx3"
    local: bool       # True для SAPI/pyttsx3, False для edge
```

---

## `mic.py` — `Microphone`

### Назначение
Захват аудио с микрофона, Voice Activity Detection (VAD), буферизация для STT.

### API
```python
class Microphone:
    def __init__(self, device_index: int = None, sample_rate: int = 16000, chunk_size: int = 1024)
    
    def start_recording() -> None
    def stop_recording() -> bytes           # возвращает накопленный аудио
    def read_chunk() -> bytes               # неблокирующее чтение куска
    def get_audio_level() -> float          # 0.0 - 1.0 для VU-метра
    def is_recording() -> bool
    
    @staticmethod
    def list_devices() -> list[DeviceInfo]
    @staticmethod
    def get_default_device() -> DeviceInfo
```

### VAD (WebRTC VAD)
- Автоматическое определение начала/конца речи.
- Настройка агрессивности (0-3) через `VoiceConfig.vad_aggressiveness`.
- Используется в `listen_once` и `start_continuous` для экономии ресурсов.

---

## `commands.py` — `VoiceCommands`

### Назначение
Парсинг распознанного текста на предмет голосовых команд Ориона/приложения.

### Предустановленные команды (регистрируются в `VoiceEngine.__init__`)
| Паттерн (regex) | Действие | Описание |
|-----------------|----------|----------|
| `^орион[, ]?\s*(.+)` | `orion_ask` | Вопрос Ориону (остальной текст — вопрос) |
| `^запусти агент\s+(\w+)` | `start_agent` | Запуск агента по имени |
| `^прочитай (код|файл|ошибку)` | `read_context` | Чтение контекста через Bridge |
| `^объясни ошибку` | `explain_error` | Bridge.explain_error() |
| `^предложи команду` | `suggest_command` | Bridge.request_command() |
| `^останови(сь)?$` | `stop_all` | Остановка TTS, STT, агентов |
| `^повтори$` | `repeat_last` | Повторить последнюю фразу TTS |
| `^тише$` / `^громче$` | `volume_down/up` | Изменение громкости TTS |

### API
```python
class VoiceCommands:
    def __init__(self, engine: VoiceEngine)
    def register(pattern: str, handler: Callable, lang: str = "ru") -> None
    def process(text: str, lang: str = "ru") -> bool  # True если команда сработала
```

---

## `agent_voice.py` — `AgentVoice`

### Назначение
Голосовой интерфейс к Ориону: полный цикл «голос → STT → OrionCore → TTS → голос».

### API
```python
class AgentVoice:
    def __init__(self, engine: VoiceEngine, orion_core: OrionCore)
    
    def start_session(agent_name: str, access: AccessLevel) -> None
    def stop_session() -> None
    def ask(question: str) -> None           # асинхронно: STT уже сделан, вопрос в текст
    def on_recognition(text: str) -> None    # callback от STT
    
    # Внутренний поток:
    # 1. on_recognition(text) -> orion_core.continue_session()
    # 2. Получение ответа -> engine.say(response)
    # 3. Готово -> готов к следующему вопросу
```

### Режим «Разговор» (continuous)
```python
def start_conversation(agent_name: str = "orion", lang: str = "ru"):
    engine.start_continuous(lang=lang, callback=agent_voice.on_recognition)
```

---

## `voice_call.py` — `VoiceCallScreen`

### Назначение
Экран голосового вызова с агентом (полноэкранный модальный интерфейс).

### UI
- Крупная анимированная волна / сфера (визуализация громкости/состояния).
- Статус: «Слушаю...», «Думаю...», «Говорю...».
- Кнопка «Стоп» (красная, крупная).
- Текст распознанной речи (промежуточный + финальный).
- Текст ответа агента (появление по словам при TTS).
- Лог диалога (сверху/снизу, прокручиваемый).

### Горячие клавиши / жесты
- `Пробел` / `Кнопка мыши` — Push-to-Talk (зажимаешь — говоришь).
- `Esc` — Завершить вызов.
- `Ctrl+M` — Вкл/выкл микрофон.

---

## Интеграция с остальной подсистемой

| Модуль | Использование |
|--------|---------------|
| `orion_screen.py` | Кнопка «Голосовой чат» → `VoiceCallScreen` |
| `bridge.py` | Голосовые команды «прочитай код», «объясни ошибку» |
| `comm_screen.py` | Озвучка входящих уведомлений (настройка) |
| `task_progress.py` | Голосовые уведомления о завершении задач |
| `settings_screen.py` | Настройка голосов, языков, бэкендов |

---

## Тестирование
Файлы: `tests/test_voice_engine.py`, `tests/test_stt.py`, `tests/test_tts.py`, `tests/test_mic.py`, `tests/test_voice_commands.py`, `tests/test_agent_voice.py`

Покрываемые сценарии:
- Инициализация движка с разными конфигами.
- TTS: say/stop, смена голосов, кэширование edge-tts.
- STT: распознавание тестовых WAV файлов, загрузка моделей.
- Микрофон: список устройств, запись/чтение, VAD.
- Команды: регистрация, срабатывание, многolingual.
- AgentVoice: полный цикл диалога с моком OrionCore.
- VoiceCallScreen: рендер состояний, PTT, остановка.

---

## i18n ключи (фрагмент)
| Ключ | RU | EN |
|------|-----|-----|
| `ГОЛОСОВОЙ ЧАТ` | ГОЛОСОВОЙ ЧАТ | VOICE CHAT |
| `СЛУШАЮ` | СЛУШАЮ | LISTENING |
| `ДУМАЮ` | ДУМАЮ | THINKING |
| `ГОВОРЮ` | ГОВОРЮ | SPEAKING |
| `ОСТАНОВИТЬ` | ОСТАНОВИТЬ | STOP |
| `МИКРОФОН ВЫКЛ` | МИКРОФОН ВЫКЛ | MIC OFF |
| `МИКРОФОН ВКЛ` | МИКРОФОН ВКЛ | MIC ON |
| `ГОЛОС` | ГОЛОС | VOICE |
| `ЯЗЫК РАСПОЗНАВАНИЯ` | ЯЗЫК РАСПОЗНАВАНИЯ | RECOGNITION LANGUAGE |
| `ЯЗЫК ОЗВУЧКИ` | ЯЗЫК ОЗВУЧКИ | TTS LANGUAGE |
| `СКАЧАТЬ МОДЕЛЬ` | СКАЧАТЬ МОДЕЛЬ | DOWNLOAD MODEL |
| `МОДЕЛЬ ЗАГРУЖЕНА` | МОДЕЛЬ ЗАГРУЖЕНА | MODEL LOADED |