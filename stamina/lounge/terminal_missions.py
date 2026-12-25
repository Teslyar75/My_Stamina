"""Миссии терминальных тренажёров: Docker, Linux, PowerShell. Без Tk — общие с вебом.

Как устроена миссия:

* ``hint``     — задание: ЧТО получить, без готовой команды;
* ``tips``     — подсказки по одной (F3); после них открывается ``expected``;
* ``setup``    — команды, готовящие стенд, если нужного состояния нет;
* ``need``     — шаблоны команд, которые должны успешно выполниться в этой миссии;
* ``check``    — итоговое состояние или вывод: засчитывается любой верный способ;
* ``expected`` — один из правильных ответов;
* ``after``    — разбор: что важно вынести.
"""
from __future__ import annotations

import re

if __name__.startswith("stamina."):
    from stamina.i18n import t as _t
else:                                    # копия в веб-бэкенде: тексты отдаются ключами
    def _t(text: str) -> str:
        return text


SOLUTION = 99                            # уровень подсказки «показано решение»


def mission(num: int, title: str, subtitle: str, desc: str, hint: str, tips: list, expected: list, check,
            after: str, *, need: list | None = None, setup: list | None = None, xp: int = 50) -> dict:
    return {"id": f"mission_{num}", "title": f"Миссия {num}: {title}", "subtitle": subtitle, "desc": desc,
            "hint": "Задание: " + hint, "tips": tips, "expected": expected, "check": check, "after": after,
            "need": need or [], "setup": setup or [], "xp": xp}


def sandbox(example: str) -> dict:
    return {"id": "sandbox", "title": "Свободный полёт", "subtitle": "Попробуй любые команды из учебника",
            "desc": "Все миссии освоены. Включи режим песочницы (галочка ниже) "
                    "и экспериментируй свободно — миссии не проверяются.",
            "hint": f"Задание: включи галочку «Песочница · без миссий» и попробуй `{example}`",
            "tips": [], "expected": [], "check": lambda sim, out: True, "after": "", "need": [], "setup": [], "xp": 30}


def prepare(item: dict, sim) -> None:
    """Подготовить стенд к миссии: её можно начать и с середины списка.

    Команды, для которых всё уже готово, просто вернут ошибку «уже есть» — это нормально.
    """
    for cmd in item.get("setup") or []:
        sim.execute(cmd)


def solved(item: dict, sim, out: str, log: list[str]) -> bool:
    """Выполнена ли миссия. ``log`` — успешные команды, введённые в этой миссии."""
    for pattern in item.get("need") or []:
        if not any(re.search(pattern, cmd, re.I) for cmd in log):
            return False
    try:
        return bool(item["check"](sim, out))
    except Exception:  # noqa: BLE001 — нет нужного файла или процесса: ещё не решено
        return False


def progress_note(item: dict, log: list[str]) -> str:
    """«Сделано 1 из 2» — для миссий из нескольких шагов."""
    need = item.get("need") or []
    if len(need) < 2:
        return ""
    done = sum(any(re.search(p, cmd, re.I) for cmd in log) for p in need)
    return f"Шагов выполнено: {done} из {len(need)}" if 0 < done < len(need) else ""


def reward(item: dict, tips_used: int) -> int:
    """XP: за самостоятельное решение — полностью, за подсмотренное — четверть."""
    xp = int(item.get("xp", 50))
    if tips_used >= SOLUTION:
        return max(1, xp // 4)
    return max(1, round(xp * max(0.4, 1 - 0.25 * tips_used)))


def _box(sim, name: str):
    """Контейнер по имени или None."""
    return next((c for c in sim.containers.values() if c.name == name), None)


# ═══ Docker ═══════════════════════════════════════════════════════════════════

DOCKER_MISSIONS = [
    {
        "id": "mission_1",
        "title": _t("Миссия 1: Первые шаги"),
        "subtitle": _t("Запусти контейнер и проверь, что он работает"),
        "desc": _t("Docker — это платформа для запуска приложений в изолированных контейнерах.\n"
                   "Первая команда — `docker run`. Флаг `-d` запускает в фоне (detached)."),
        "hint": _t("Задание: запусти контейнер из образа ship/radio в фоновом режиме."),
        "tips": ["Запускает контейнер `docker run`, фоновый режим — флаг `-d`.", "Образ пишут последним: docker run -d ОБРАЗ"],
        "need": [],
        "expected": ["docker run -d ship/radio"],
        "check": lambda sim, out: any(c.image.name == "ship/radio" and c.status == "running" for c in sim.containers.values()),
        "after": "Без -d контейнер занял бы терминал и остановился вместе с ним.",
        "xp": 50,
    },
    {
        "id": "mission_2",
        "title": _t("Миссия 2: Порты и имена"),
        "subtitle": _t("Опубликуй порт и задай имя контейнеру"),
        "desc": _t("Флаг `-p HOST:CONTAINER` пробрасывает порт с хоста в контейнер.\n"
                   "Флаг `--name` задаёт понятное имя вместо случайного ID."),
        "hint": _t("Задание: запусти ship/orion в фоне с именем my_orion, чтобы порт 9000 хоста вёл на порт 9000 контейнера."),
        "tips": ["Порядок в -p: сначала порт хоста, потом порт контейнера.", "docker run -d -p ХОСТ:КОНТЕЙНЕР --name ИМЯ ОБРАЗ"],
        "need": [],
        "expected": ["docker run -d -p 9000:9000 --name my_orion ship/orion"],
        "check": lambda sim, out: any(c.name == "my_orion" and c.status == "running" and any(p.host_port == 9000 and p.container_port == 9000 for p in c.ports) for c in sim.containers.values()),
        "after": "Все флаги идут до образа: всё, что после него, — уже команда внутри контейнера.",
        "xp": 50,
    },
    {
        "id": "mission_3",
        "title": _t("Миссия 3: Список контейнеров"),
        "subtitle": _t("Посмотри, какие контейнеры запущены"),
        "desc": _t("Команда `docker ps` показывает запущенные контейнеры.\n"
                   "Флаг `-a` (или `--all`) показывает все, включая остановленные."),
        "hint": _t("Задание: выведи список работающих контейнеров и найди в нём my_orion."),
        "tips": ["Команда как в Linux для процессов — ps."],
        "setup": ["docker run -d -p 9000:9000 --name my_orion ship/orion"],
        "need": [r"docker (ps|container ls)"],
        "expected": ["docker ps"],
        "check": lambda sim, out: "my_orion" in out,
        "after": "Пустой список при «запущенном» контейнере значит, что он уже упал: смотри docker ps -a и логи.",
        "xp": 30,
    },
    {
        "id": "mission_4",
        "title": _t("Миссия 4: Логи контейнера"),
        "subtitle": _t("Посмотри вывод работы контейнера"),
        "desc": _t("Команда `docker logs <container>` показывает stdout/stderr контейнера.\n"
                   "Можно использовать имя или ID контейнера."),
        "hint": _t("Задание: посмотри, что написал в журнал контейнер my_orion."),
        "tips": ["docker logs ИМЯ"],
        "setup": ["docker run -d -p 9000:9000 --name my_orion ship/orion"],
        "need": [r"docker (container )?logs\b.*my_orion"],
        "expected": ["docker logs my_orion"],
        "check": lambda sim, out: "Module ready" in out,
        "after": "Первый вопрос при любой поломке: что в логах? Флаг -f следит за ними вживую.",
        "xp": 30,
    },
    {
        "id": "mission_5",
        "title": _t("Миссия 5: Остановка и удаление"),
        "subtitle": _t("Останови контейнер и удали его"),
        "desc": _t("`docker stop <container>` — мягкая остановка (SIGTERM, затем SIGKILL).\n"
                   "`docker rm <container>` — удаляет остановленный контейнер.\n"
                   "Флаг `-f` (force) позволяет удалить запущенный контейнер сразу."),
        "hint": _t("Задание: останови my_orion и затем удали его."),
        "tips": ["Две команды: stop, потом rm.", "Работающий контейнер rm не удалит без -f."],
        "setup": ["docker run -d -p 9000:9000 --name my_orion ship/orion"],
        "need": [r"docker (container )?(stop|rm -f|rm --force)"],
        "expected": ["docker stop my_orion", "docker rm my_orion"],
        "check": lambda sim, out: not any(c.name == "my_orion" for c in sim.containers.values()),
        "after": "stop даёт программе 10 секунд на корректное завершение, kill и rm -f — нет.",
        "xp": 50,
    },
    {
        "id": "mission_6",
        "title": _t("Миссия 6: Образы и тома"),
        "subtitle": _t("Посмотри локальные образы и создай том для данных"),
        "desc": _t("`docker images` — список локальных образов.\n"
                   "`docker volume create <name>` — создаёт именованный том для персистентных данных.\n"
                   "Тома выживают после удаления контейнеров."),
        "hint": _t("Задание: выведи список образов, затем создай том ship_data."),
        "tips": ["Образы — `docker images`, том — `docker volume create`."],
        "need": [r"docker (images|image ls)", r"docker volume create ship_data"],
        "expected": ["docker images", "docker volume create ship_data"],
        "check": lambda sim, out: "ship_data" in sim.volumes,
        "after": "Образ — шаблон только для чтения, контейнер — его запущенный экземпляр, том — данные, которые живут отдельно.",
        "xp": 40,
    },
    {
        "id": "mission_7",
        "title": _t("Миссия 7: Сети и Docker Compose"),
        "subtitle": _t("Создай сеть и запусти стек через compose"),
        "desc": _t("`docker network create <name>` — создаёт пользовательскую сеть.\n"
                   "`docker compose up -d` — запускает сервисы из compose.yml в фоне.\n"
                   "Сервисы в одной сети видят друг друга по имени сервиса."),
        "hint": _t("Задание: создай сеть shipnet, затем запусти в фоне через compose сервисы orion, lab и base."),
        "tips": ["docker network create ИМЯ", "docker compose up с флагом -d и именами сервисов."],
        "need": [r"docker compose up"],
        "expected": ["docker network create shipnet", "docker compose up -d orion lab base"],
        "check": lambda sim, out: "shipnet" in sim.networks and len([c for c in sim.containers.values() if c.name.startswith("compose_") and c.status == "running"]) >= 3,
        "after": "Compose описывает весь стенд одним файлом: его можно поднять на любой машине одинаково.",
        "xp": 60,
    },
    {
        "id": "mission_8",
        "title": _t("Миссия 8: Очистка и приведение в порядок"),
        "subtitle": _t("Удали всё лишнее одной командой"),
        "desc": _t("`docker system prune` — удаляет остановленные контейнеры, неиспользуемые образы, тома и сети.\n"
                   "Флаг `-a` удаляет также неиспользуемые образы (не только dangling).\n"
                   "`--volumes` удаляет неиспользуемые тома."),
        "hint": _t("Задание: удали всё неиспользуемое одной командой."),
        "tips": ["Команда уровня system."],
        "need": [r"docker system prune"],
        "expected": ["docker system prune"],
        "check": lambda sim, out: "reclaimed" in out,
        "after": "prune не трогает работающие контейнеры. С --volumes он удалит и данные — проверь дважды.",
        "xp": 50,
    },
    mission(9, "Данные в томе", "Том переживает контейнер",
            "Файлы внутри контейнера исчезают вместе с ним. Том хранится отдельно и монтируется внутрь:\n"
            "`-v имя:/путь`. Имя — это том, а путь вида `./папка:/путь` — папка хоста (bind mount).",
            "создай том radio_data и запусти в фоне ship/radio с именем radio_store так, чтобы том был виден внутри как /data.",
            ["docker volume create ИМЯ", "Флаг монтирования: -v ТОМ:/ПУТЬ"],
            ["docker volume create radio_data", "docker run -d -v radio_data:/data --name radio_store ship/radio"],
            lambda sim, out: any(v.source == "radio_data" and v.target == "/data" for v in _box(sim, "radio_store").volumes),
            "Базы данных всегда держат в томах: контейнер можно пересоздать с новой версией, а данные останутся."),
    mission(10, "Переменные окружения", "-e передаёт настройку внутрь контейнера",
            "Один и тот же образ работает в тестах и в бою — меняются только настройки.\n"
            "`-e KEY=VALUE` задаёт переменную, `--env-file .env` берёт их из файла.",
            "запусти в фоне ship/radio с именем radio_fm и переменной LOG_LEVEL=debug, затем проверь изнутри контейнера, что она дошла.",
            ["-e LOG_LEVEL=debug", "Команду внутри работающего контейнера выполняет docker exec ИМЯ КОМАНДА, переменные выводит env."],
            ["docker run -d -e LOG_LEVEL=debug --name radio_fm ship/radio", "docker exec radio_fm env"],
            lambda sim, out: _box(sim, "radio_fm").env.get("LOG_LEVEL") == "debug" and "LOG_LEVEL=debug" in out,
            "Пароли так передают только на своей машине: их видно в docker inspect. В бою — секреты.",
            need=[r"docker (compose )?(exec|inspect)"]),
    mission(11, "Порт и диагностика", "Куда ведёт проброс",
            "Сайт «не открывается»? Проверь по порядку: контейнер работает, порт проброшен, приложение слушает.\n"
            "Порт хоста может отличаться от порта внутри: 8090:8080.",
            "запусти в фоне ship/radio с именем radio_web так, чтобы порт 8090 хоста вёл на 8080 контейнера, и выведи его проброс.",
            ["-p ХОСТ:КОНТЕЙНЕР", "Проброс показывает docker port ИМЯ."],
            ["docker run -d -p 8090:8080 --name radio_web ship/radio", "docker port radio_web"],
            lambda sim, out: any(p.host_port == 8090 and p.container_port == 8080 for p in _box(sim, "radio_web").ports) and "8090" in out,
            "Приложение внутри должно слушать 0.0.0.0: если оно слушает 127.0.0.1, проброс не поможет.",
            need=[r"docker (port|ps|inspect|container ls)"]),
    mission(12, "Сборка образа", "Dockerfile → образ",
            "Dockerfile — рецепт: FROM (основа), WORKDIR (папка), COPY (файлы), RUN (команда при сборке), CMD (что запустить).\n"
            "`docker build -t имя:тег .` — точка в конце это контекст: папка, файлы которой доступны COPY.",
            "прочитай Dockerfile в текущей папке и собери из него образ ship/app с тегом 1.0.",
            ["Файл выводит cat Dockerfile.", "Имя и тег — флаг -t. Не забудь точку в конце."],
            ["cat Dockerfile", "docker build -t ship/app:1.0 ."],
            lambda sim, out: "ship/app:1.0" in sim.images,
            "Каждая инструкция — слой с кэшем. Редко меняющееся (зависимости) ставь выше, код — ниже: сборка ускорится в разы.",
            need=[r"cat .*Dockerfile"]),
    mission(13, "Свернуть проект", "docker compose ps и down",
            "`compose ps` показывает сервисы проекта, `compose logs` — их журналы.\n"
            "`compose down` останавливает и удаляет контейнеры и сеть; тома остаются, если не добавить -v.",
            "посмотри состояние сервисов compose-проекта и сверни его.",
            ["Обе команды начинаются с docker compose."], ["docker compose ps", "docker compose down"],
            lambda sim, out: not any(c.name.startswith("compose_") for c in sim.containers.values()),
            "down -v удалит и тома с данными. На рабочей базе это необратимо.",
            need=[r"docker compose ps", r"docker compose down"], setup=["docker compose up -d"]),
    mission(14, "Общая сеть", "Контейнеры находят друг друга по имени",
            "В стандартной сети bridge имена не работают. В своей сети Docker сам отвечает на имена контейнеров:\n"
            "приложение обращается к базе как к `db`, а не к IP-адресу, который меняется.",
            "создай сеть appnet; запусти в ней db (образ ship/base) и web (образ ship/radio), оба в фоне; проверь из web, что db отвечает на ping.",
            ["Сеть при запуске: --network appnet", "Проверка: docker exec web ping -c 1 db"],
            ["docker network create appnet", "docker run -d --name db --network appnet ship/base",
             "docker run -d --name web --network appnet ship/radio", "docker exec web ping -c 1 db"],
            lambda sim, out: "64 bytes" in out and "appnet" in _box(sim, "web").networks and "appnet" in _box(sim, "db").networks,
            "Порт базы наружу пробрасывать не нужно: внутри сети контейнеры видят его напрямую. Так безопаснее.",
            need=[r"docker exec .*web (ping|curl)"], xp=70),
    mission(15, "Осмотр контейнера", "inspect — полная правда",
            "`docker inspect` выдаёт всё о контейнере в JSON: сети, тома, переменные, код выхода.\n"
            "Одно поле достают шаблоном: `docker inspect -f '{{.State.Status}}' имя`.",
            "запусти ship/lab в фоне с именем lab_box и перезапуском unless-stopped; выведи через inspect имя его политики перезапуска.",
            ["Политика: --restart unless-stopped", "Поле: .HostConfig.RestartPolicy.Name"],
            ["docker run -d --name lab_box --restart unless-stopped ship/lab",
             "docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' lab_box"],
            lambda sim, out: _box(sim, "lab_box").restart == "unless-stopped" and "unless-stopped" in out,
            "Без политики перезапуска сервис не поднимется после перезагрузки сервера.",
            need=[r"docker inspect"], xp=60),
    mission(16, "Почему он упал", "Код выхода и журнал",
            "Упавшего контейнера нет в `docker ps` — его показывает `docker ps -a`.\n"
            "Код 0 — завершился сам, 1 — ошибка программы, 137 — убит (часто не хватило памяти), 127 — команда не найдена.",
            "контейнер probe не работает. Найди его среди остановленных, прочитай последние 3 строки журнала и запусти снова.",
            ["docker ps -a", "docker logs --tail 3 probe", "docker start probe"],
            ["docker ps -a", "docker logs --tail 3 probe", "docker start probe"],
            lambda sim, out: _box(sim, "probe").status == "running",
            "Порядок всегда один: ps -a → код выхода → logs → inspect. Не пересоздавай, пока не прочитал журнал: он исчезнет.",
            need=[r"docker ps .*-\w*a|docker ps --all|docker ps .*--filter", r"docker logs", r"docker (start|restart)"],
            setup=["docker run -d --name probe ship/scanner", "docker kill probe"], xp=70),
    mission(17, "Версия и публикация", "tag и push",
            "Имя образа: `реестр/имя:тег`. Тег `latest` — не «самый новый», а просто имя по умолчанию.\n"
            "Для выпуска ставят точную версию: так всегда ясно, что запущено, и можно откатиться.",
            "дай образу ship/app:1.0 ещё одно имя registry.local/app:1.0 и отправь его в реестр.",
            ["docker tag СТАРОЕ НОВОЕ", "docker push НОВОЕ"],
            ["docker tag ship/app:1.0 registry.local/app:1.0", "docker push registry.local/app:1.0"],
            lambda sim, out: "registry.local/app:1.0" in sim.images,
            "tag ничего не копирует: это второе имя тех же слоёв.",
            need=[r"docker (image )?push registry\.local/app:1\.0"], setup=["docker build -t ship/app:1.0 ."]),
    mission(18, "Экзамен: поднять сервис", "Без подсказок в тексте",
            "Собери всё вместе: сеть, том, переменные, порт, политику перезапуска.\n"
            "Проверяется результат, а не порядок команд.",
            "сеть prod. Контейнер pg: образ ship/base, том pg_data в /var/lib/data, в сети prod. Контейнер site: образ ship/orion, "
            "сеть prod, порт 80 хоста на 9000, DB_HOST=pg, перезапуск always. Убедись, что site видит pg.",
            ["Начни с сети, потом pg, потом site.", "Флаги pg: -d --name --network -v. Флаги site: ещё -p, -e, --restart.",
             "Проверка: docker exec site ping -c 1 pg"],
            ["docker network create prod", "docker run -d --name pg --network prod -v pg_data:/var/lib/data ship/base",
             "docker run -d --name site --network prod -p 80:9000 -e DB_HOST=pg --restart always ship/orion",
             "docker exec site ping -c 1 pg"],
            lambda sim, out: "64 bytes" in out and _box(sim, "site").restart == "always" and _box(sim, "site").env.get("DB_HOST") == "pg"
            and any(p.host_port == 80 and p.container_port == 9000 for p in _box(sim, "site").ports)
            and any(v.source == "pg_data" and v.target == "/var/lib/data" for v in _box(sim, "pg").volumes)
            and all("prod" in _box(sim, n).networks for n in ("pg", "site")),
            "Теперь запиши то же в compose.yml (пример: cat compose.yml) — и весь стенд поднимется одной командой.",
            need=[r"docker exec .*site (ping|curl)"], xp=120),
    sandbox("docker run -d ship/lab"),
]


# ═══ Linux ════════════════════════════════════════════════════════════════════

def _text(sim, path: str) -> str:
    return sim.fs[path]["text"]


LINUX_MISSIONS = [
    mission(1, "Первые шаги в Bash", "Где я и кто я",
            "Bash — оболочка: читает строку, запускает программу, показывает вывод. "
            "Перед любым делом на сервере выясни, где ты находишься и с какими правами. Группа sudo даёт право выполнять команды от имени root, "
            "docker — управлять контейнерами.",
            "узнай текущую папку, имя пользователя и свои группы.",
            ["Текущая папка: print working directory.", "Имя — whoami, группы и номера — id."],
            ["pwd", "whoami", "id"], lambda sim, out: True,
            "Половина аварий — команда, выполненная не в той папке или не на том сервере.",
            need=[r"\bpwd\b", r"\bwhoami\b", r"\b(id|groups)\b"]),
    mission(2, "Файлы и каталоги", "ls, cd, cat",
            "Путь от корня начинается с `/` (`/var/log`), относительный — от текущей папки (`logs/a.log`). `..` — на уровень выше, `~` — домашняя папка. "
            "`ls -la` показывает права, владельца, размер и скрытые файлы (с точкой).",
            "перейди в /var/log, выведи список файлов подробно и прочитай syslog.",
            ["cd ПУТЬ, затем ls с ключами -la.", "Содержимое файла выводит cat."],
            ["cd /var/log", "ls -la", "cat syslog"], lambda sim, out: "Module boot ok" in out,
            "Журналы системы лежат в /var/log, настройки — в /etc, программы — в /usr/bin, временное — в /tmp.",
            need=[r"\bls\b.*-\w*l", r"\b(cat|less|tail|head)\b"]),
    mission(3, "Создать, скопировать, удалить", "mkdir, cp, mv, rm",
            "`mkdir -p a/b` создаёт всю цепочку папок. `cp файл куда`, папку — `cp -r`. `mv` и переносит, и переименовывает. "
            "`rm` удаляет навсегда: корзины нет, `rm -r` удаляет папку целиком.",
            "в домашней папке создай backup/logs, скопируй туда /var/log/app.log и переименуй копию в app.old.",
            ["mkdir -p ~/backup/logs", "cp ЧТО КУДА, затем mv СТАРОЕ НОВОЕ"],
            ["mkdir -p ~/backup/logs", "cp /var/log/app.log ~/backup/logs/", "mv ~/backup/logs/app.log ~/backup/logs/app.old"],
            lambda sim, out: "app started" in _text(sim, "/home/orion/backup/logs/app.old") and "/home/orion/backup/logs/app.log" not in sim.fs,
            "Перед rm с маской сначала выполни ls с той же маской: увидишь, что именно удалится."),
    mission(4, "Поиск и фильтрация", "find ищет файлы, grep — строки",
            "`find папка -name '*.log'` ищет файлы по имени (маску бери в кавычки), `-type f`, `-size +1M`, `-mtime -1`. "
            "`grep шаблон файл` печатает подходящие строки: `-i` без учёта регистра, `-n` с номерами, `-r` по всей папке, `-v` наоборот.",
            "найди все файлы .log внутри /home/orion/ship, затем одной командой — все строки с ERROR в папке /home/orion/ship/logs.",
            ["find ПАПКА -name МАСКА", "Рекурсивный поиск текста: grep -r"],
            ["find /home/orion/ship -name '*.log'", "grep -r ERROR /home/orion/ship/logs"],
            lambda sim, out: out.count("ERROR") == 3 and "base.log" in out,
            "grep сообщает и кодом возврата: 0 — нашёл, 1 — нет. На этом строят проверки в скриптах.",
            need=[r"\bfind\b.*-name", r"\bgrep\b"]),
    mission(5, "Процессы", "ps, kill — найти и остановить",
            "`ps aux` — все процессы: PID, процессор, память, команда. `kill PID` вежливо просит завершиться (SIGTERM): "
            "программа успеет сохранить данные. `kill -9` (SIGKILL) убивает мгновенно — это последнее средство.",
            "какой-то процесс грузит процессор на 97%. Найди его и останови. Просьбу он проигнорирует.",
            ["Смотри столбец %CPU в ps aux.", "Сначала kill PID, проверь ps; если жив — kill -9 PID."],
            ["ps aux", "kill 3777", "kill -9 3777"], lambda sim, out: 3777 not in sim.procs,
            "kill -9 не даёт закрыть файлы и соединения. Начинай с обычного kill и жди несколько секунд.",
            need=[r"\b(ps|top|pgrep)\b", r"\bp?kill\b"], xp=60),
    mission(6, "Сеть", "Кто слушает порт",
            "`ss -tulpn`: t — TCP, u — UDP, l — слушающие, p — процесс, n — числа вместо имён. "
            "0.0.0.0:8080 — доступно отовсюду, 127.0.0.1:8080 — только с этой машины. `ping` проверяет узел, `curl` — сам сервис.",
            "выясни, какой процесс слушает порт 8080, и проверь ответ по адресу http://localhost:8080.",
            ["ss -tulpn (можно отфильтровать grep)", "HTTP-запрос делает curl."],
            ["ss -tulpn | grep 8080", "curl http://localhost:8080"], lambda sim, out: "hello" in out,
            "Узел может отвечать на ping, а сервис — нет, и наоборот: ping часто закрыт. Проверяй именно тот порт, который нужен.",
            need=[r"\b(ss|netstat)\b", r"\b(curl|wget)\b.*8080"]),
    mission(7, "Службы systemd", "status, start, enable",
            "Служба — программа, за которой следит systemd. `start`/`stop`/`restart` действуют сейчас, `enable` включает запуск при загрузке. "
            "Это разные вещи: можно запустить и забыть включить. Менять состояние может только root — через sudo.",
            "служба radio не работает. Проверь её состояние, запусти и включи автозапуск.",
            ["systemctl status radio", "Нужны права: sudo systemctl …", "Сразу и то и другое: sudo systemctl enable --now radio"],
            ["systemctl status radio", "sudo systemctl start radio", "sudo systemctl enable radio"],
            lambda sim, out: sim.units["radio"] == ["active", "enabled"],
            "После правки файла службы выполни systemctl daemon-reload, иначе systemd запустит старую версию.",
            need=[r"systemctl"], xp=60),
    mission(8, "Права доступа", "chmod и sudo",
            "Права — три тройки: владелец, группа, остальные. r = 4, w = 2, x = 1: 640 — это rw- r-- ---. "
            "Буквами: `chmod u+x файл`, `chmod o-r файл`. Скрипт без права x не запустится.",
            "сделай /home/orion/ship/deploy.sh исполняемым для владельца и запусти его.",
            ["chmod u+x ФАЙЛ", "Запуск по пути: /home/orion/ship/deploy.sh или ./deploy.sh из его папки"],
            ["chmod u+x /home/orion/ship/deploy.sh", "/home/orion/ship/deploy.sh"],
            lambda sim, out: "deploy finished" in out and sim.fs["/home/orion/ship/deploy.sh"]["mode"] & 0o100,
            "chmod 777 «чтобы заработало» открывает файл на запись всем. Дай ровно то право, которого не хватает.",
            need=[r"\bchmod\b"]),
    mission(9, "Перенаправления", "> >> 2> и tee",
            "`>` пишет вывод в файл, **стирая** прежнее, `>>` дописывает. `2>` — поток ошибок, `2>/dev/null` выбрасывает их, `2>&1` соединяет с выводом. "
            "`sudo echo x > /etc/f` не сработает: файл открывает твоя оболочка, а не sudo. Помогает `echo x | sudo tee /etc/f`.",
            "запиши в ~/report.txt строку start, затем допиши вторую строку done, не стерев первую.",
            ["Первый раз — >, второй — >>."], ["echo start > ~/report.txt", "echo done >> ~/report.txt"],
            lambda sim, out: _text(sim, "/home/orion/report.txt").split() == ["start", "done"],
            "Одна лишняя «>» вместо «>>» стирает файл. Для важных файлов сначала сделай копию.",
            need=[r">>"]),
    mission(10, "Конвейеры", "Маленькие программы вместе",
            "`|` отдаёт вывод левой команды на вход правой. Классика подсчёта: `sort | uniq -c | sort -rn` — uniq склеивает только **соседние** "
            "одинаковые строки, поэтому перед ним нужен sort. `cut -d' ' -f1` берёт первый столбец, `wc -l` считает строки.",
            "в /home/orion/ship/access.log первый столбец — IP. Выведи число запросов с каждого адреса, самые частые сверху.",
            ["Возьми столбец: cut -d' ' -f1 ФАЙЛ", "Дальше sort | uniq -c | sort -rn"],
            ["cut -d' ' -f1 /home/orion/ship/access.log | sort | uniq -c | sort -rn"],
            lambda sim, out: [x.split() for x in out.strip().splitlines()][:2] == [["4", "10.0.0.9"], ["3", "10.0.0.5"]],
            "Строй конвейер по одному звену, каждый раз глядя на результат.", need=[r"\|"], xp=70),
    mission(11, "sed и awk", "Правка и столбцы",
            "`sed 's/что/чем/g' файл` заменяет и печатает результат; `-i` меняет сам файл. "
            "`awk '{ print $1 }'` работает со столбцами, `-F,` задаёт разделитель, `awk '$4 >= 500'` отбирает строки, `{ s += $3 } END { print s }` складывает.",
            "в /home/orion/ship/config.yml поменяй log_level с info на debug (в самом файле); затем посчитай сумму третьего столбца crew.csv без заголовка.",
            ["sed -i 's/info/debug/' ФАЙЛ", "awk -F, 'NR > 1 { s += $3 } END { print s }' ФАЙЛ"],
            ["sed -i 's/info/debug/' /home/orion/ship/config.yml", "awk -F, 'NR > 1 { s += $3 } END { print s }' /home/orion/ship/crew.csv"],
            lambda sim, out: "log_level: debug" in _text(sim, "/home/orion/ship/config.yml") and out.strip() == "31400",
            "Сначала запусти sed без -i и посмотри на вывод, и только потом меняй файл.", xp=80),
    mission(12, "Архивы и место на диске", "tar, df, du",
            "`tar -czf архив.tar.gz папка`: c — создать, z — сжать, f — имя файла. x — распаковать, t — показать содержимое. "
            "`df -h` — свободное место по дискам, `du -sh папка` — сколько занимает папка.",
            "упакуй /home/orion/ship/logs в /tmp/ship-logs.tar.gz, проверь содержимое архива и посмотри место на дисках.",
            ["tar -czf ИМЯ ПАПКА", "Содержимое: tar -tzf ИМЯ", "Место: df -h"],
            ["tar -czf /tmp/ship-logs.tar.gz /home/orion/ship/logs", "tar -tzf /tmp/ship-logs.tar.gz", "df -h"],
            lambda sim, out: any("radio.log" in f for f in sim.archives["/tmp/ship-logs.tar.gz"]),
            "Архив, из которого ни разу не восстанавливались, — ещё не резервная копия.",
            need=[r"tar\s+-?\w*c", r"tar\s+-?\w*t", r"\bdf\b"]),
    mission(13, "Переменные и окружение", "$NAME, export, $( )",
            "`NAME=значение` без пробелов вокруг `=`. `$NAME` подставляет значение; в двойных кавычках подставляется, в одинарных — нет. "
            "`export` передаёт переменную запускаемым программам. `$(команда)` вставляет вывод команды. `$?` — код возврата последней.",
            "создай переменную SHIP со значением vega, сделай её видимой для программ и выведи строку: vega: N, где N — число строк в /home/orion/ship/crew.csv (через $( )).",
            ["export SHIP=vega", "echo \"$SHIP: $(wc -l < ФАЙЛ)\""],
            ["export SHIP=vega", "echo \"$SHIP: $(wc -l < /home/orion/ship/crew.csv)\""],
            lambda sim, out: out.strip() == "vega: 5" and "SHIP" in sim.exported,
            "Всегда бери переменные в кавычки: \"$FILE\". Иначе имя с пробелом распадётся на два слова.",
            need=[r"\$\("], xp=60),
    mission(14, "Скрипты: цикл и условие", "for, if, &&, ||",
            "`for f in *.log; do …; done` повторяет для каждого файла. `if [ -f файл ]; then …; else …; fi` проверяет условие: -f — файл, -d — папка, "
            "`[ $n -gt 5 ]` — сравнение чисел. `a && b` — b только при успехе a, `a || b` — только при неудаче.",
            "одной строкой для каждого файла /home/orion/ship/logs/*.log выведи его имя и число строк с ERROR.",
            ["for f in МАСКА; do echo \"$f …\"; done", "Число строк с ERROR: $(grep -c ERROR \"$f\")"],
            ["for f in /home/orion/ship/logs/*.log; do echo \"$f $(grep -c ERROR $f)\"; done"],
            lambda sim, out: all(any(n in ln and ln.split()[-1].endswith(k) for ln in out.splitlines())
                                 for n, k in (("base.log", "2"), ("lab.log", "0"), ("radio.log", "1"))),
            "В файле-скрипте первой строкой пиши #!/bin/bash, второй — set -euo pipefail: он остановится на первой ошибке.",
            need=[r"\bfor\b.*\bdo\b"], xp=80),
    mission(15, "Планировщик cron", "Задания по расписанию",
            "Пять полей: минута, час, день месяца, месяц, день недели. `*` — любое, `*/5` — каждые пять, `1-5` — с понедельника по пятницу. "
            "`0 3 * * *` — каждый день в 03:00. `crontab -l` показывает задания, `crontab -e` открывает редактор; здесь ставим строкой через `| crontab -`.",
            "поставь запуск /usr/local/bin/backup.sh по будням в 02:30 и проверь список заданий.",
            ["Минуты 30, часы 2, дни недели 1-5.", "echo \"РАСПИСАНИЕ КОМАНДА\" | crontab -"],
            ["echo \"30 2 * * 1-5 /usr/local/bin/backup.sh\" | crontab -", "crontab -l"],
            lambda sim, out: any(x.split()[:5] in (["30", "2", "*", "*", "1-5"], ["30", "02", "*", "*", "1-5"]) and "backup.sh" in x for x in sim.crontab),
            "cron запускает с коротким PATH и без твоих настроек: пиши полные пути и направляй вывод в журнал.",
            need=[r"crontab -l"], xp=60),
    mission(16, "Журнал службы", "journalctl",
            "`journalctl -u служба` — журнал одной службы, `-n 20` — последние строки, `-f` — следить вживую, "
            "`--since '1 hour ago'` — за период, `-p err` — только ошибки.",
            "выведи последние 3 записи журнала службы orion.",
            ["journalctl -u ИМЯ -n ЧИСЛО"], ["journalctl -u orion -n 3 --no-pager"],
            lambda sim, out: "orion" in out and len(out.strip().splitlines()) == 3,
            "Служба не стартует? systemctl status, затем journalctl -u с временем последнего запуска.",
            need=[r"journalctl.*-u"], xp=40),
    mission(17, "Удалённый узел", "ssh и scp",
            "`ssh пользователь@узел` открывает оболочку там, `ssh узел команда` выполняет одну команду и возвращается. "
            "Вместо пароля — ключ: `ssh-keygen -t ed25519`, открытую часть (.pub) кладут на сервер. `scp файл узел:путь` копирует.",
            "узнай uptime узла orion@10.0.0.5, не открывая там сеанс.",
            ["Команда пишется после адреса."], ["ssh orion@10.0.0.5 uptime"],
            lambda sim, out: "up " in out and "10.0.0.5" in out,
            "Закрытый ключ (файл без .pub) никогда никуда не копируют.", need=[r"ssh .*uptime"], xp=40),
    mission(18, "Экзамен: кто ломится в систему", "Расследование по журналу",
            "Настоящая задача дежурного: по журналу найти источник атаки, записать вывод и закрыть отчёт от посторонних. "
            "Готового рецепта нет — собери конвейер из того, что уже знаешь.",
            "в /home/orion/ship/access.log найди IP, с которого больше всего ответов 401; запиши в ~/attack.txt только этот IP; "
            "сделай файл доступным только владельцу (чтение и запись).",
            ["Отбери строки с 401: grep ' 401$' или awk '$4 == 401'.", "Самый частый: … | sort | uniq -c | sort -rn | head -n 1",
             "Только IP из «3 10.0.0.9»: awk '{ print $2 }'. Права — 600."],
            ["awk '$4 == 401 { print $1 }' /home/orion/ship/access.log | sort | uniq -c | sort -rn | head -n 1 | awk '{ print $2 }' > ~/attack.txt",
             "chmod 600 ~/attack.txt"],
            lambda sim, out: _text(sim, "/home/orion/attack.txt").strip() == "10.0.0.9" and sim.fs["/home/orion/attack.txt"]["mode"] == 0o600,
            "Ты прошёл путь от pwd до расследования. Закрепи на настоящей системе: в Windows её даёт WSL (wsl --install).",
            need=[r"\|"], xp=120),
    sandbox("ls -la /var/log | head -n 3"),
]


# ═══ PowerShell ═══════════════════════════════════════════════════════════════

def _proc(sim, name: str) -> bool:
    return any(p["ProcessName"] == name for p in sim.procs)


def _error_lines(sim) -> str:
    return str(sum(ln.upper().count("ERROR") > 0 for f, text in sim.files.items() if f.endswith(".log")
                   for ln in (text or "").splitlines()))


def _svc(sim, name: str) -> dict:
    return next(s for s in sim.services if s["Name"].lower() == name.lower())


POWERSHELL_MISSIONS = [
    mission(1, "Глагол-Существительное", "Первая команда",
            "Команды PowerShell (cmdlet) называются одинаково: действие и предмет — Get-Process, Stop-Service, New-Item. "
            "Регистр не важен, Tab дописывает имя. Команда возвращает не текст, а **объекты** со свойствами — в этом главное отличие от Bash.",
            "выведи список процессов.", ["«Получить» — Get, «процесс» — Process."], ["Get-Process"],
            lambda sim, out: "pwsh" in out and "ProcessName" in out,
            "Зная глаголы Get, Set, New, Remove, Start, Stop, имя половины команд можно угадать.", need=[r"get-process|\bg?ps\b"]),
    mission(2, "Найти нужную команду", "Get-Command, Get-Help, Get-Member",
            "Три команды заменяют учебник: `Get-Command *service*` ищет команды, `Get-Help Имя -Examples` показывает примеры, "
            "`… | Get-Member` — какие свойства есть у объекта.",
            "найди все команды, работающие со службами (*-Service), и посмотри, какие свойства есть у объекта службы.",
            ["Маска: Get-Command *-Service", "Get-Service | Get-Member"],
            ["Get-Command *-Service", "Get-Service | Get-Member"], lambda sim, out: "StartType" in out and "Property" in out,
            "Не знаешь, по какому свойству фильтровать? Сначала Get-Member.", need=[r"get-command|gcm", r"\|\s*(get-member|gm)"]),
    mission(3, "Файлы и содержимое", "Get-ChildItem и Get-Content",
            "`Get-ChildItem` — содержимое папки, `-Filter *.log` отбирает, `-Recurse` смотрит вглубь, `-File` — только файлы. "
            "`Get-Content` читает файл построчно, `-Tail 10` — конец. Псевдонимы ls, cd, cat работают, но в скриптах пиши полные имена.",
            "найди все файлы .log внутри C:\\ship, включая вложенные папки; выведи последние 2 строки C:\\ship\\app.log.",
            ["Get-ChildItem ПАПКА -Filter МАСКА -Recurse", "Get-Content ФАЙЛ -Tail ЧИСЛО"],
            ["Get-ChildItem C:\\ship -Filter *.log -Recurse", "Get-Content C:\\ship\\app.log -Tail 2"],
            lambda sim, out: "listening" in out and len(out.strip().splitlines()) == 2,
            "Get-Content -Wait следит за журналом вживую, как tail -f.", need=[r"-r\w*", r"-tail"]),
    mission(4, "Создать, скопировать, удалить", "New-Item, Copy-Item, Remove-Item",
            "`New-Item -ItemType Directory имя` — папка. `Copy-Item откуда куда`, `Move-Item`, `Rename-Item`. "
            "`Remove-Item папка -Recurse` удаляет без корзины. Сначала прогони с `-WhatIf`: команда покажет, что сделала бы.",
            "создай папку C:\\ship\\backup, скопируй в неё app.log; папку C:\\ship\\tmp удали целиком, но сперва проверь удаление через -WhatIf.",
            ["New-Item -ItemType Directory ПУТЬ", "Remove-Item ПУТЬ -Recurse -WhatIf, затем без -WhatIf"],
            ["New-Item -ItemType Directory C:\\ship\\backup", "Copy-Item C:\\ship\\app.log C:\\ship\\backup",
             "Remove-Item C:\\ship\\tmp -Recurse -WhatIf", "Remove-Item C:\\ship\\tmp -Recurse"],
            lambda sim, out: "C:\\ship\\backup\\app.log" in sim.files and "C:\\ship\\tmp" not in sim.files,
            "-WhatIf есть почти у всех команд, которые что-то меняют.", need=[r"-whatif"], xp=60),
    mission(5, "Фильтр по свойству", "Where-Object",
            "`Where-Object { $_.CPU -gt 5 }` оставляет объекты, для которых блок вернул True; `$_` — текущий объект. "
            "Операторы: -eq, -ne, -gt, -ge, -lt, -le, -like (маска), -match (регулярное выражение); соединяют -and, -or. "
            "Знак `>` здесь — запись в файл, а не «больше»!",
            "выведи службы, которые остановлены, но должны запускаться автоматически (StartType — Automatic).",
            ["Get-Service | Where-Object { … }", "$_.Status -eq 'Stopped' -and $_.StartType -eq 'Automatic'"],
            ["Get-Service | Where-Object { $_.Status -eq 'Stopped' -and $_.StartType -eq 'Automatic' }"],
            lambda sim, out: "ship-radio" in out and "sshd" not in out and "docker" not in out,
            "Именно так ищут службу, которая тихо упала.", need=[r"where|\?"], xp=60),
    mission(6, "Сортировка и выбор", "Sort-Object, Select-Object",
            "По конвейеру идут объекты, поэтому сортировать можно по любому свойству: `Sort-Object CPU -Descending`. "
            "`Select-Object -First 3` берёт первые, `Select-Object Name, CPU` оставляет нужные свойства, `-ExpandProperty Name` достаёт само значение.",
            "выведи имя и память (WS) трёх процессов, занимающих больше всего памяти.",
            ["Порядок: получить → отсортировать → выбрать.", "Sort-Object WS -Descending | Select-Object -First 3 Name, WS"],
            ["Get-Process | Sort-Object WS -Descending | Select-Object Name, WS -First 3"],
            lambda sim, out: [ln.split()[0] for ln in out.strip().splitlines()[2:]] == ["runaway", "chrome", "chrome"],
            "Форматирование (Format-Table) ставь только последним: после него в конвейере уже не данные, а разметка.", need=[r"\|"], xp=60),
    mission(7, "Процессы", "Найти и остановить",
            "`Stop-Process -Name имя` остановит **все** процессы с этим именем, `-Id номер` — один. "
            "Найденное можно передать по конвейеру: `Get-Process … | Stop-Process`.",
            "останови процесс, который загружает процессор больше чем на 90. Остальные не трогай.",
            ["Сначала найди: Where-Object CPU -gt 90", "Потом добавь | Stop-Process"],
            ["Get-Process | Where-Object CPU -gt 90 | Stop-Process"],
            lambda sim, out: not _proc(sim, "runaway") and _proc(sim, "chrome") and _proc(sim, "orion"),
            "Сначала посмотри на список, и только убедившись, добавляй | Stop-Process."),
    mission(8, "Службы", "Start-Service, Restart-Service",
            "`Get-Service имя` — состояние, `Start-Service`, `Stop-Service`, `Restart-Service` меняют его, `Set-Service имя -StartupType Automatic` — тип запуска. "
            "В настоящей Windows для этого нужен запуск от имени администратора.",
            "запусти службу ship-radio, а службе sshd поставь автоматический запуск.",
            ["Start-Service ИМЯ", "Set-Service ИМЯ -StartupType Automatic"],
            ["Start-Service ship-radio", "Set-Service sshd -StartupType Automatic"],
            lambda sim, out: _svc(sim, "ship-radio")["Status"] == "Running" and _svc(sim, "sshd")["StartType"] == "Automatic",
            "Тип запуска действует при следующей загрузке, а не сейчас."),
    mission(9, "Подсчёт и группы", "Measure-Object, Group-Object",
            "`Measure-Object WS -Sum -Average -Maximum` считает итоги по свойству; без свойства — только количество. "
            "`Group-Object Status` раскладывает по значениям. Число объектов быстро даёт `(команда).Count`.",
            "посчитай суммарный размер (Length) всех файлов в C:\\ship с вложенными папками; затем — сколько служб в каждом состоянии.",
            ["Get-ChildItem … -Recurse -File | Measure-Object Length -Sum", "Get-Service | Group-Object Status"],
            ["Get-ChildItem C:\\ship -Recurse -File | Measure-Object Length -Sum", "Get-Service | Group-Object Status"],
            lambda sim, out: "Running" in out and "Stopped" in out and "Count" in out,
            "Сумма приходит в байтах. Перевести: / 1MB — PowerShell знает KB, MB, GB.",
            need=[r"measure(-object)?\b.*-sum", r"group(-object)?\b"], xp=60),
    mission(10, "Переменные и строки", "$x, \"$x\", $( )",
            "Переменная начинается с `$`: `$port = 8080`. В двойных кавычках подставляется, в одинарных нет. "
            "Свойство внутри строки берут в `$( )`: \"$($p.Name)\". `$env:PATH` — переменная среды. Склеивает строки и складывает числа `+`.",
            "сохрани в $n число запущенных процессов и выведи строку: Процессов: 7 (число — из переменной).",
            ["$n = (Get-Process).Count", "Строка в двойных кавычках: \"Процессов: $n\""],
            ["$n = (Get-Process).Count", "\"Процессов: $n\""],
            lambda sim, out: out.strip() == f"Процессов: {len(sim.procs)}" and sim.vars.get("n") == len(sim.procs),
            "\"$p.Name\" подставит весь объект и допишет .Name — нужны скобки $( ).", need=[r"\$n\s*="]),
    mission(11, "Цикл и условие", "ForEach-Object, foreach, if",
            "`1..3 | ForEach-Object { $_ * 2 }` — действие для каждого объекта в конвейере. "
            "`foreach ($s in $list) { … }` — обычный цикл. `if ($s.Status -eq 'Running') { … } else { … }`.",
            "для каждой службы выведи строку «имя: OK», если она работает, и «имя: DOWN», если нет.",
            ["foreach ($s in Get-Service) { … }", "if ($s.Status -eq 'Running') { \"$($s.Name): OK\" } else { … }"],
            ["foreach ($s in Get-Service) { if ($s.Status -eq 'Running') { \"$($s.Name): OK\" } else { \"$($s.Name): DOWN\" } }"],
            lambda sim, out: sorted(out.strip().splitlines()) == sorted(
                f"{s['Name']}: {'OK' if s['Status'] == 'Running' else 'DOWN'}" for s in sim.services),
            "Этого достаточно для своего монитора служб: сохрани строки в файл check.ps1.", xp=80),
    mission(12, "Данные: CSV и JSON", "Import-Csv, ConvertTo-Json",
            "`Import-Csv` превращает строки файла в объекты со свойствами-столбцами; все значения — **строки**, поэтому для чисел `[int]$_.Salary`. "
            "`Export-Csv файл -NoTypeInformation` пишет обратно, `ConvertTo-Json` и `ConvertFrom-Json` — для API и настроек.",
            "из C:\\ship\\crew.csv отбери тех, у кого Salary больше 7000, и сохрани в C:\\ship\\rich.csv.",
            ["Import-Csv ФАЙЛ | Where-Object { [int]$_.Salary -gt 7000 }", "… | Export-Csv ФАЙЛ -NoTypeInformation"],
            ["Import-Csv C:\\ship\\crew.csv | Where-Object { [int]$_.Salary -gt 7000 } | Export-Csv C:\\ship\\rich.csv -NoTypeInformation"],
            lambda sim, out: all(n in sim.files["C:\\ship\\rich.csv"] for n in ("Ada", "Chen", "Hana")) and "Boris" not in sim.files["C:\\ship\\rich.csv"],
            "Без [int] сравнение пойдёт как у строк: '900' окажется больше '7000'.", xp=80),
    mission(13, "Кто занял порт", "Get-NetTCPConnection",
            "`Test-NetConnection узел -Port N` проверяет, открыт ли порт. `Get-NetTCPConnection -LocalPort N` показывает соединение, "
            "а его свойство OwningProcess — номер процесса. Результат одной команды подставляют в другую через скобки.",
            "узнай имя процесса, который слушает порт 8080.",
            ["Get-NetTCPConnection -LocalPort 8080", "Get-Process -Id (…).OwningProcess"],
            ["Get-Process -Id (Get-NetTCPConnection -LocalPort 8080).OwningProcess"],
            lambda sim, out: "orion" in out and "chrome" not in out,
            "Скобки выполняют команду и дают доступ к свойствам её результата.", need=[r"get-nettcpconnection", r"get-process|g?ps"], xp=60),
    mission(14, "Поиск в файлах", "Select-String",
            "`Select-String` — аналог grep: ищет по регулярному выражению и возвращает объекты с Filename, LineNumber и Line. "
            "Ему можно передать файлы по конвейеру: `Get-ChildItem -Recurse -Filter *.log | Select-String ERROR`.",
            "посчитай, сколько всего строк с ERROR во всех .log внутри C:\\ship. Должно получиться одно число.",
            ["(… | Select-String ERROR).Count", "Файлы дай через Get-ChildItem C:\\ship -Recurse -Filter *.log"],
            ["(Get-ChildItem C:\\ship -Recurse -Filter *.log | Select-String ERROR).Count"],
            lambda sim, out: _error_lines(sim) in (out.strip(), out.partition(":")[2].split("\n")[0].strip()),
            "У найденных объектов можно группировать по Filename — сразу видно, где ошибок больше.", need=[r"select-string|sls"], xp=70),
    mission(15, "Вычисляемые свойства", "@{Name=…; Expression={…}}",
            "`Select-Object` умеет создавать столбцы: `@{Name='MB'; Expression={ $_.WS / 1MB }}`. "
            "Округление — `[math]::Round(x, 1)`. Так сырые байты превращаются в понятный отчёт.",
            "выведи процессы с двумя столбцами: Name и MB — память в мегабайтах.",
            ["Get-Process | Select-Object Name, @{…}", "@{Name='MB'; Expression={ $_.WS / 1MB }}"],
            ["Get-Process | Select-Object Name, @{Name='MB'; Expression={ $_.WS / 1MB }}"],
            lambda sim, out: out.splitlines()[0].split() == ["Name", "MB"] and all(
                str(p["WS"] // 1024 ** 2) in out for p in sim.procs),
            "Кратко можно писать @{n='MB'; e={ … }}.", need=[r"@\{"], xp=70),
    mission(16, "Экзамен: отчёт о здоровье", "Без готового рецепта",
            "Соедини всё: фильтр, сортировку, вычисляемое свойство, экспорт. Проверяется содержимое файла.",
            "сохрани в C:\\ship\\top.csv процессы с памятью больше 100 МБ: столбцы Name и MB, по убыванию MB. "
            "Затем запусти все службы, которые остановлены, но имеют StartType Automatic.",
            ["Фильтр: Where-Object { $_.WS -gt 100MB }", "Select-Object Name, @{Name='MB'; Expression={ $_.WS / 1MB }} | Sort-Object MB -Descending | Export-Csv …",
             "Get-Service | Where-Object { … } | Start-Service"],
            ["Get-Process | Where-Object { $_.WS -gt 100MB } | Select-Object Name, @{Name='MB'; Expression={ $_.WS / 1MB }} | Sort-Object MB -Descending | Export-Csv C:\\ship\\top.csv -NoTypeInformation",
             "Get-Service | Where-Object { $_.Status -eq 'Stopped' -and $_.StartType -eq 'Automatic' } | Start-Service"],
            lambda sim, out: _report_ok(sim) and not any(
                s["Status"] == "Stopped" and s["StartType"] == "Automatic" for s in sim.services),
            "Это уже настоящий сценарий администратора. Сохрани такие строки в .ps1 и запускай планировщиком.", xp=120),
    sandbox("Get-Process | Where-Object { $_.CPU -gt 0.1 }"),
]


def _report_ok(sim) -> bool:
    rows = [ln.replace('"', "").split(",") for ln in sim.files["C:\\ship\\top.csv"].splitlines()]
    want = sorted(((p["ProcessName"], p["WS"] // 1024 ** 2) for p in sim.procs if p["WS"] > 100 * 1024 ** 2), key=lambda r: -r[1])
    return rows[0] == ["Name", "MB"] and [(n, int(float(m))) for n, m in rows[1:]] == want


MISSIONS_BY_KIND = {"linux": LINUX_MISSIONS, "docker": DOCKER_MISSIONS, "powershell": POWERSHELL_MISSIONS}
