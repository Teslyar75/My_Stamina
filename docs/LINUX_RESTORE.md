# Восстановление десктопа Star Typing на Linux с нуля

Пошаговая инструкция: чистая машина Arch Linux (или Debian/Ubuntu) → рабочий
десктоп Star Typing с вашим прогрессом.

**Что понадобится заранее:** доступ к Google Диску, где лежит бэкап
`StarTyping-progress-backup-2026-12-07/Stamina/` (1965 файлов, 1,4 ГБ).

Дополняет [LINUX.md](./LINUX.md): там особенности платформы и тесты, здесь —
полный путь от пустой системы до запущенного окна с прогрессом.

---

## 0. Что где лежит (карта восстановления)

| Что | Откуда | Куда на Linux |
|---|---|---|
| Код десктопа | `github.com/Teslyar75/My_Stamina`, ветка `agent/orion/content-db` | `~/StarTyping` |
| Контент (словари, грамматика) | тот же репозиторий, `stamina/english/data/`, `stamina/languages/plugins/` | едет с кодом |
| **Прогресс пилота** | **бэкап на Google Диске** | **`~/.local/share/StarTyping`** |
| Модели речи | в бэкапе (`Stamina/models/`) или скачиваются | `~/.local/share/StarTyping/models` |

**Главное правило:** код и данные живут в разных местах. Код в `~/StarTyping`,
данные в `~/.local/share/StarTyping`. Перепутать нельзя: прогресс не увидите.

---

## 1. Системные пакеты

### Arch Linux

```bash
sudo pacman -S --needed python tk python-pip git rsync rclone \
  ttf-dejavu espeak-ng speech-dispatcher portaudio \
  gnome-keyring libsecret xclip
```

### Debian / Ubuntu

```bash
sudo apt update
sudo apt install -y python3 python3-tk python3-venv python3-pip git rsync rclone \
  fonts-dejavu espeak-ng speech-dispatcher libportaudio2 \
  gnome-keyring libsecret-1-0 xclip
```

### Fedora

```bash
sudo dnf install -y python3 python3-tkinter python3-pip git rsync rclone \
  dejavu-sans-fonts espeak-ng speech-dispatcher portaudio \
  gnome-keyring libsecret xclip
```

**Зачем каждый пакет:**

| Пакет | Для чего |
|---|---|
| `python` + `tk` | само приложение: Tkinter-интерфейс |
| `python-pip`, `python3-venv` | изолированное окружение, не засоряем систему |
| `git` | клонировать репозиторий |
| `rsync` | перенести бэкап с Диска |
| `rclone` | скачать бэкап с Google Диска |
| `ttf-dejavu` | шрифты — без них интерфейс покажет квадраты |
| `espeak-ng`, `speech-dispatcher` | синтез речи: озвучка Ориона и чтение вслух |
| `portaudio` | микрофон и диктовка |
| `gnome-keyring`, `libsecret` | хранение ключей API агентов |
| `xclip` | буфер обмена (вставка текста и снимков) |

---

## 2. Скачать бэкап с Google Диска

### Вариант А: rclone (рекомендуется)

```bash
rclone config
```

Отвечайте: `n` (новый remote) → имя `gdrive` → тип `drive` → остальное по Enter,
на вопрос про авторизацию — `y` (откроется браузер, войдите в свой Google-аккаунт).

```bash
# скачать только папку Stamina
rclone copy gdrive:"Мой диск/StarTyping-progress-backup-2026-12-07/Stamina" \
  ~/stamina-backup -P
```

`-P` показывает прогресс. 1,4 ГБ скачается за пару минут.

### Вариант Б: Диск уже смонтирован

Если Google Drive смонтирован (GNOME Online Accounts, `rclone mount`,
`google-drive-ocamlfuse`), путь будет вида
`~/GoogleDrive/Мой диск/StarTyping-progress-backup-2026-12-07/Stamina`.

---

## 3. Разложить данные по месту

Программа ищет прогресс в `~/.local/share/StarTyping`
(см. `stamina/pilots.py::_root()`). Кладём туда **содержимое** папки `Stamina`:

```bash
mkdir -p ~/.local/share/StarTyping

rsync -a --info=progress2 \
  ~/stamina-backup/ \
  ~/.local/share/StarTyping/
```

### ⚠️ Слеш в конце — не опечатка

| Команда | Что получится | Правильно? |
|---|---|---|
| `rsync -a ~/stamina-backup/ ~/.local/share/StarTyping/` | `.../StarTyping/pilots.json` | ✅ **да** |
| `rsync -a ~/stamina-backup ~/.local/share/StarTyping/` | `.../StarTyping/stamina-backup/pilots.json` | ❌ нет |
| `rsync -a .../Stamina/ ~/.local/share/StarTyping/Stamina/` | `.../StarTyping/Stamina/pilots.json` | ❌ нет |

### Если мало места — только прогресс

Бэкап весит 1,4 ГБ, но 96 % этого — кэши. Прогресс занимает 30 МБ:

```bash
rsync -a --info=progress2 \
  --exclude 'models/' --exclude 'idle_cache/' --exclude 'vocab_lazy_v1/' --exclude 'cache/' \
  ~/stamina-backup/ \
  ~/.local/share/StarTyping/
```

Модели речи скачаются при первом включении диктовки, картинки заставки —
при первом показе слайдов.

### Проверка, что данные на месте

```bash
ls ~/.local/share/StarTyping/
# ожидается: pilots  pilots.json  english.json  lang_en.json  library  orion  settings.json ...

cat ~/.local/share/StarTyping/pilots.json | head -20
# ожидается: "callsign": "George Orwell", "last_pilot": "p-20261009-4fa9"

ls ~/.local/share/StarTyping/pilots/
# ожидается 9 профилей: p-20261009-4fa9  p-20261010-5cba  и ещё 7
```

Если `pilots.json` не найден — почти всегда ошибка со слешем (шаг 3).

---

## 4. Код и зависимости

```bash
git clone https://github.com/Teslyar75/My_Stamina.git ~/StarTyping
cd ~/StarTyping
git checkout agent/orion/content-db
```

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt` ставит Pillow, numpy, pypdf, fpdf2. Опционально для диктовки:

```bash
pip install vosk sounddevice
```

---

## 5. Первый запуск десктопа

```bash
cd ~/StarTyping
source .venv/bin/activate
python main.py
```

Должно открыться окно выбора пилота со списком **9 профилей**. Выберите
**«George Orwell»** — это основной профиль: Адмирал флота, XP 15 392,
291 карточка английского.

### Быстрый путь: готовый скрипт

В репозитории есть `run_linux.sh` — он сам проверит `tkinter`, создаст `.venv`,
поставит зависимости и запустит программу:

```bash
cd ~/StarTyping
./run_linux.sh
```

При первом запуске спросит разрешение на установку системных пакетов через
`sudo` — можно отказаться, если шаг 1 уже выполнен.

### Если что-то не так

| Симптом | Причина и решение |
|---|---|
| `ModuleNotFoundError: No module named 'tkinter'` | не установлен пакет с Tk: `sudo pacman -S tk` / `sudo apt install python3-tk` |
| Окно не открывается, в консоли `no display` | нет графической сессии. Запускать из терминала в X11/Wayland, не по SSH без `-X` |
| **Пилотов нет, пустой список** | не тот путь к данным: проверьте `ls ~/.local/share/StarTyping/pilots.json` |
| Пилот есть, прогресса нет | скопирован не тот профиль — нужен `p-20261009-4fa9` |
| Квадраты вместо букв | нет шрифтов: `sudo pacman -S ttf-dejavu` |
| Нет звука озвучки | `espeak-ng` не установлен или PulseAudio/PipeWire не запущен |
| Ошибка прав доступа | `sudo chown -R $USER ~/.local/share/StarTyping` |

---

## 6. Автозапуск при входе в систему

Есть три способа. Выбирайте по вкусу; первый — самый предсказуемый.

### Вариант А: systemd user service (рекомендуется)

Не требует root, работает в графической сессии, легко включить и выключить.

```bash
mkdir -p ~/.config/systemd/user
nano ~/.config/systemd/user/star-typing.service
```

Содержимое (замените `%h` на ваш home, если нужно, но `%h` обычно работает):

```ini
[Unit]
Description=Star Typing (desktop)
# ждём графическую сессию: без неё Tkinter не откроет окно
After=graphical-session.target
PartOf=graphical-session.target

[Service]
Type=simple
WorkingDirectory=%h/StarTyping
ExecStart=%h/StarTyping/.venv/bin/python %h/StarTyping/main.py
Restart=on-failure
RestartSec=5
# переменные нужны, чтобы Tk нашёл дисплей и шрифты
Environment=DISPLAY=:0
Environment=XDG_RUNTIME_DIR=/run/user/%U

[Install]
WantedBy=graphical-session.target
```

Включить и запустить:

```bash
systemctl --user daemon-reload
systemctl --user enable --now star-typing.service
```

Проверить состояние и логи:

```bash
systemctl --user status star-typing.service
journalctl --user -u star-typing.service -n 50
```

Выключить автозапуск:

```bash
systemctl --user disable --now star-typing.service
```

**Важно для Wayland:** если `DISPLAY=:0` не срабатывает, посмотрите свою
переменную в графической сессии (`echo $DISPLAY` в терминале) и подставьте её.
Для Wayland-композиторов с XWayland обычно работает `:0` или `:1`.

### Вариант Б: autostart через .desktop

Проще, если система — GNOME, KDE, XFCE с автозагрузкой.

```bash
mkdir -p ~/.config/autostart
nano ~/.config/autostart/star-typing.desktop
```

```ini
[Desktop Entry]
Type=Application
Name=Star Typing
Comment=Тренажёр печати и языков
Exec=/home/ВАШ_ЛОГИН/StarTyping/.venv/bin/python /home/ВАШ_ЛОГИН/StarTyping/main.py
Path=/home/ВАШ_ЛОГИН/StarTyping
Icon=/home/ВАШ_ЛОГИН/StarTyping/stamina/assets/star_typing_64.png
Terminal=false
X-GNOME-Autostart-enabled=true
```

Замените `ВАШ_ЛОГИН` на вывод `whoami`. Способ Б не требует `systemctl`,
но и перезапуска при падении не будет.

### Вариант В: ярлык в меню приложений

Не автозапуск, но удобно — запускать вручную из меню:

```bash
mkdir -p ~/.local/share/applications
cp ~/.config/autostart/star-typing.desktop ~/.local/share/applications/
update-desktop-database ~/.local/share/applications 2>/dev/null || true
```

Теперь «Star Typing» есть в поиске приложений.

### Проверить автозапуск без перезагрузки

```bash
systemctl --user start star-typing.service     # вариант А
# или
gtk-launch star-typing                          # вариант Б/В
```

---

## 7. Проверка, что всё работает

```bash
cd ~/StarTyping
source .venv/bin/activate
python -m pytest tests/ -q
```

Тесты гоняются без дисплея; часть GUI-тестов пропустится — это нормально.

Что должно быть по итогу:

- [ ] окно Star Typing открывается;
- [ ] в списке пилотов 9 профилей, включая «George Orwell»;
- [ ] у «George Orwell» виден XP 15 392 и звание «Адмирал флота»;
- [ ] в английском 291 карточка (было на момент бэкапа);
- [ ] озвучка Ориона звучит;
- [ ] после перезагрузки приложение стартует само (если настроен автозапуск).

---

## 8. Где что лежит после установки

| Путь | Что |
|---|---|
| `~/StarTyping` | **код** (git-репозиторий) |
| `~/StarTyping/.venv` | Python-окружение |
| `~/.local/share/StarTyping` | **данные и прогресс** |
| `~/.local/share/StarTyping/pilots/` | профили пилотов |
| `~/.local/share/StarTyping/models/` | модели распознавания речи |
| `~/.config/systemd/user/star-typing.service` | автозапуск (вариант А) |
| `~/.config/autostart/star-typing.desktop` | автозапуск (вариант Б) |
| `~/stamina-backup` | скачанный бэкап (можно удалить после проверки) |

**Резервная копия прогресса теперь:**

```bash
rsync -a --exclude 'models/' --exclude 'idle_cache/' \
  ~/.local/share/StarTyping/ ~/GoogleDrive/StarTyping-progress-backup/
```

---

## 9. Что осталось за рамками этого документа

- **Веб-версия** — отдельный репозиторий `Wed_Star_Typing_Version`, Docker +
  Postgres. См. `docs/web/SHARED_DATABASE.md` в том репозитории.
- **Мобильное приложение** — `github.com/Teslyar75/MyLingoStar` (React Native).
- **Общая база и аккаунты** — закладные в `web/docs/web/ACCOUNTS_AND_SYNC.md`:
  вход по нику, рейтинг, достижения. Пока на сервере, к десктопу не подключено.

Десктоп работает автономно: ему общая база не нужна, прогресс локальный.
