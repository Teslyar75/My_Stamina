# Roles (`stamina/roles.py`)

## Назначение
Централизованное определение ролей пилота, уровней доступа и маппингов между ними. Используется во всей подсистеме Орион для проверки прав (RBAC), отображения UI в зависимости от роли и аудита действий.

## Ключевые сущности

### `PilotRole` (enum)
Роли пилота в иерархии (от высшей к низшей):
```python
class PilotRole(Enum):
    COMMANDER = "commander"       # Командир — полный доступ ко всему
    NAVIGATOR = "navigator"       # Навигатор — управление миссиями, карты
    ENGINEER = "engineer"         # Инженер — код, рефакторинг, билды
    SCIENCE = "science"           # Учёный — анализ, эксперименты, модели
    COMMUNICATIONS = "comms"      # Связист — внешние коммуникации, мосты
    MEDICAL = "medical"           # Врач — здоровье системы, мониторинг
    CREW = "crew"                 # Команда — базовый доступ
    OBSERVER = "observer"         # Наблюдатель — только чтение
    GUEST = "guest"               # Гость — минимальный доступ (демо)
```

### `AccessLevel` (enum) — из `orion.py`, реэкспортируется здесь
```python
class AccessLevel(Enum):
    COMMANDER = 3    # полный доступ
    OBSERVER = 2     # чтение + просмотр статусов
    CREW = 1         # базовый доступ
    NONE = 0         # доступ запрещён
```

### `RolePermissions` (датакласс)
Набор разрешений для роли:
```python
@dataclass
class RolePermissions:
    # Orion Core
    can_invoke_agents: bool = False
    can_manage_agents: bool = False       # register/unregister
    can_view_all_sessions: bool = False
    can_delete_sessions: bool = False
    
    # Bridge
    can_use_bridge: bool = False
    can_apply_patches: bool = False
    can_run_commands: bool = False
    
    # Task Progress
    can_view_all_tasks: bool = False
    can_cancel_any_task: bool = False
    
    # Comm Screen
    can_send_invites: bool = False
    can_revoke_invites: bool = False
    can_view_system_logs: bool = False
    
    # Voice
    def use_voice_chat(self) -> bool = False
    def manage_voice_models(self) -> bool = False
    
    # Settings
    def change_orion_settings(self) -> bool = False
    def manage_pilots(self) -> bool = False
    
    # File System (через Bridge/агентов)
    def read_files(self) -> bool = False
    def write_files(self) -> bool = False
    def execute_commands(self) -> bool = False
```

### `ROLE_PERMISSIONS` — словарь `PilotRole -> RolePermissions`
Полная матрица прав (фрагмент):
| Разрешение | COMMANDER | NAVIGATOR | ENGINEER | SCIENCE | COMMS | MEDICAL | CREW | OBSERVER | GUEST |
|------------|-----------|-----------|----------|---------|-------|---------|------|----------|-------|
| `can_invoke_agents` | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ | | |
| `can_manage_agents` | ✓ | | | | | | | | |
| `can_view_all_sessions` | ✓ | ✓ | | ✓ | | | | ✓ | |
| `can_delete_sessions` | ✓ | | | | | | | | |
| `can_use_bridge` | ✓ | ✓ | ✓ | ✓ | | | ✓ | | |
| `can_apply_patches` | ✓ | | ✓ | | | | | | |
| `can_run_commands` | ✓ | | ✓ | | | | | | |
| `can_view_all_tasks` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ | |
| `can_cancel_any_task` | ✓ | | ✓ | | | | | | |
| `can_send_invites` | ✓ | ✓ | | | ✓ | | | | |
| `can_revoke_invites` | ✓ | | | | | | | | |
| `can_view_system_logs` | ✓ | | | | | ✓ | | | |
| `use_voice_chat` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | | |
| `manage_voice_models` | ✓ | | | | | | | | |
| `change_orion_settings` | ✓ | | | | | | | | |
| `manage_pilots` | ✓ | | | | | | | | |
| `read_files` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `write_files` | ✓ | | ✓ | | | | | | |
| `execute_commands` | ✓ | | ✓ | | | | | | |

---

## `PilotProfile` (датакласс)
Профиль пилота (хранится в настройках):
```python
@dataclass
class PilotProfile:
    pilot_id: str                    # уникальный ID (uuid)
    name: str                        # отображаемое имя
    role: PilotRole = PilotRole.CREW
    callsign: str = ""               # позывной (короткий, для UI)
    avatar: str = ""                 # путь к аватару / emoji
    access_level: AccessLevel = AccessLevel.CREW
    preferences: dict = field(default_factory=dict)
    # preferences примеры:
    #   {"theme": "dark", "voice_enabled": true, "auto_accept_invites": false}
    created_at: float = field(default_factory=time.time)
    last_active: float = field(default_factory=time.time)
```

---

## Публичные функции

### `get_permissions(role: PilotRole) -> RolePermissions`
Получить разрешения для роли.

### `get_access_level(role: PilotRole) -> AccessLevel`
Маппинг роли → уровень доступа Ориона:
```python
ROLE_TO_ACCESS = {
    PilotRole.COMMANDER: AccessLevel.COMMANDER,
    PilotRole.NAVIGATOR: AccessLevel.OBSERVER,
    PilotRole.ENGINEER: AccessLevel.OBSERVER,
    PilotRole.SCIENCE: AccessLevel.OBSERVER,
    PilotRole.COMMUNICATIONS: AccessLevel.OBSERVER,
    PilotRole.MEDICAL: AccessLevel.OBSERVER,
    PilotRole.CREW: AccessLevel.CREW,
    PilotRole.OBSERVER: AccessLevel.OBSERVER,
    PilotRole.GUEST: AccessLevel.NONE,
}
```

### `can_access(role: PilotRole, required: AccessLevel) -> bool`
Проверка: достаточно ли роли для требуемого уровня доступа.
```python
def can_access(role: PilotRole, required: AccessLevel) -> bool:
    return get_access_level(role).value >= required.value
```

### `get_role_hierarchy() -> list[PilotRole]`
Возвращает роли в порядке убывания привилегий (для UI селекторов).

### `get_role_display_name(role: PilotRole, lang: str = "ru") -> str`
Локализованное название роли.

### `get_default_role() -> PilotRole`
Роль по умолчанию для новых пилотов (`CREW`).

### `promote_role(current: PilotRole, steps: int = 1) -> PilotRole`
Повышение роли (с клампом до COMMANDER).

### `demote_role(current: PilotRole, steps: int = 1) -> PilotRole`
Понижение роли (с клампом до GUEST).

---

## Интеграция

### `OrionCore.can_access(pilot_access, required)`
```python
# В orion.py используется AccessLevel напрямую
# roles.py предоставляет маппинг PilotRole -> AccessLevel
```

### `OrionScreen` / `AgentDialog` / `Bridge`
```python
from stamina.roles import can_access, get_permissions

# Проверка перед действием
if not can_access(current_pilot_role, AccessLevel.OBSERVER):
    raise PermissionError("Недостаточно прав")

# UI: скрыть/показать кнопки
perms = get_permissions(current_pilot_role)
show_manage_agents_btn = perms.can_manage_agents
```

### `CommScreen` — отправка приглашений
```python
perms = get_permissions(pilot_role)
if perms.can_send_invites:
    show_invite_button()
```

### `VoiceEngine` — голосовые модели
```python
perms = get_permissions(pilot_role)
if perms.manage_voice_models:
    show_model_management_ui()
```

### `TaskManager` — отмена чужих задач
```python
perms = get_permissions(pilot_role)
if perms.can_cancel_any_task or task.owner == pilot_id:
    allow_cancel()
```

---

## Настройки пилота (UI)
Экран «Профиль пилота» (в настройках):
- Поле имени.
- Селектор роли (только для COMMANDER — управление другими пилотами).
- Поле позывного.
- Аватар (emoji или загрузка изображения).
- Предпочтения: тема, голос, автопринятие приглашений.
- Кнопка «Сбросить прогресс» (только свои данные).

Хранение: `%APPDATA%\StarTyping\pilot_profile.json`.

---

## Тестирование
Файл: `tests/test_roles.py`

Покрываемые сценарии:
- Матрица разрешений: все роли × все разрешения.
- Маппинг `PilotRole -> AccessLevel`.
- `can_access` для всех комбинаций.
- `promote_role` / `demote_role` границы.
- `PilotProfile` сериализация/десериализация.
- UI функции: `get_role_display_name` для всех языков.
- Интеграция: мок пилота с разными ролями, проверка доступа к фичам.

---

## i18n ключи (фрагмент)
| Ключ | RU | EN |
|------|-----|-----|
| `КОМАНДИР` | КОМАНДИР | COMMANDER |
| `НАВИГАТОР` | НАВИГАТОР | NAVIGATOR |
| `ИНЖЕНЕР` | ИНЖЕНЕР | ENGINEER |
| `УЧЁНЫЙ` | УЧЁНЫЙ | SCIENCE OFFICER |
| `СВЯЗИСТ` | СВЯЗИСТ | COMMUNICATIONS |
| `ВРАЧ` | ВРАЧ | MEDICAL OFFICER |
| `КОМАНДА` | КОМАНДА | CREW |
| `НАБЛЮДАТЕЛЬ` | НАБЛЮДАТЕЛЬ | OBSERVER |
| `ГОСТЬ` | ГОСТЬ | GUEST |
| `ПРОФИЛЬ ПИЛОТА` | ПРОФИЛЬ ПИЛОТА | PILOT PROFILE |
| `ПОЗЫВНОЙ` | ПОЗЫВНОЙ | CALLSIGN |
| `РОЛЬ` | РОЛЬ | ROLE |
| `ПОВЫСИТЬ РОЛЬ` | ПОВЫСИТЬ РОЛЬ | PROMOTE |
| `ПОНИЗИТЬ РОЛЬ` | ПОНИЗИТЬ РОЛЬ | DEMOTE |
| `НЕДОСТАТОЧНО ПРАВ` | НЕДОСТАТОЧНО ПРАВ | INSUFFICIENT PERMISSIONS |