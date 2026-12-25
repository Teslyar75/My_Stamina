"""Запуск учебного Python-кода: печать, ошибки, график, проверка.

Один и тот же файл работает в двух местах: на десктопе — отдельным процессом
(задание приходит JSON-ом в stdin), в вебе — внутри Pyodide в браузере
(``run_job`` зовётся напрямую). Поэтому здесь только стандартная библиотека.
"""
import base64
import contextlib
import io
import json
import sys
import traceback

LIMIT = 20000


def _clean_error(exc, code):
    """Трассировка без внутренностей стенда: строка ученика и сама ошибка."""
    if isinstance(exc, SyntaxError):
        line = (exc.text or "").rstrip()
        return "Строка {0}: {1}\n{2}: {3}".format(exc.lineno, line, type(exc).__name__, exc.msg)
    rows = code.splitlines()
    out = []
    for fr in traceback.extract_tb(exc.__traceback__):
        if fr.filename == "<код>" and fr.lineno and fr.lineno <= len(rows):
            out.append("Строка {0}: {1}".format(fr.lineno, rows[fr.lineno - 1].strip()))
    out.append("{0}: {1}".format(type(exc).__name__, exc))
    return "\n".join(out[-6:])


def _figure():
    """PNG текущего графика matplotlib (base64) или пусто."""
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None or not plt.get_fignums():
        return ""
    buf = io.BytesIO()
    plt.gcf().savefig(buf, format="png", dpi=80, bbox_inches="tight")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _exec(code, ns):
    out = io.StringIO()
    err = ""
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            exec(compile(code, "<код>", "exec"), ns)
    except SystemExit:
        pass
    except BaseException as exc:  # noqa: BLE001 — ошибку показываем ученику
        err = _clean_error(exc, code)
    return out.getvalue(), err


def _norm(text):
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


def run_job(job):
    """{code, check, solution, mode} → {output, error, ok, message, image}."""
    code = job["code"]
    if "matplotlib" in code:
        try:
            import matplotlib
            matplotlib.use("Agg")
        except ImportError:
            pass
    ns = {"__name__": "__main__"}
    output, error = _exec(code, ns)
    res = {"output": output[:LIMIT], "error": error, "ok": False, "message": "", "image": ""}
    if error.startswith(("ModuleNotFoundError", "ImportError")) or "\nModuleNotFoundError" in error:
        res["message"] = "Нужна библиотека, которой нет в учебном окружении."
    try:
        res["image"] = _figure()
    except Exception:  # noqa: BLE001 — кривой график не должен скрывать вывод
        pass
    if error or job.get("mode") != "check":
        return res
    if job.get("check"):
        ns["_output"] = output
        ns["_code"] = code
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(job["check"], "<проверка>", "exec"), ns)
            res["ok"] = True
        except AssertionError as exc:
            res["message"] = str(exc) or "Результат не совпал с ожидаемым."
        except Exception as exc:  # noqa: BLE001
            res["message"] = "Проверка не нашла нужного: {0}: {1}".format(type(exc).__name__, exc)
    else:
        want, sol_err = _exec(job["solution"], {"__name__": "__main__"})
        if sol_err:
            res["message"] = "Эталон не выполнился: " + sol_err
        elif _norm(want) == _norm(output):
            res["ok"] = True
        else:
            res["message"] = "Вывод отличается. Ожидается:\n" + _norm(want)[:1500]
    return res


def main():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    job = json.loads(sys.stdin.read())
    if job.get("libs"):
        sys.path.insert(0, job["libs"])
    real = sys.stdout
    res = run_job(job)
    real.write("\n@@RESULT@@" + json.dumps(res, ensure_ascii=False))
    real.flush()


if __name__ == "__main__":
    main()
