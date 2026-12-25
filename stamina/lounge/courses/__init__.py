"""Курсы отсека «Отдых»: SQL, MongoDB, Python, Go, Data Science, ML, PyTorch, нейросети.

Пакет без Tk и без импортов остального приложения: веб-версия берёт эти же файлы
один в один (``backend/app/lounge_courses``). Интерфейс десктопа — ``lounge/course_game.py``.

* ``loader``    — разбор текстов курсов из ``content/*.md``;
* ``checker``   — запуск и проверка решений;
* ``progress``  — XP, подсказки, интервальное повторение;
* ``sql_run``, ``mongo_sim``, ``go_interp``, ``py_harness`` — исполнители.
"""
