=== Модуль 1. Основы
== values | Значения, имена, типы
Переменная в Python — **имя**, приклеенное к объекту, а не коробка со значением. Тип есть у объекта, а не у имени.

```
speed = 7            # int — целое любой длины
ratio = 0.75         # float — дробное, хранится приближённо
name = "Orion"       # str
ready = True         # bool
target = None        # «ничего»
```

- `/` всегда даёт дробное: `7 / 2 == 3.5`; `//` — деление вниз, `%` — остаток, `**` — степень;
- `0.1 + 0.2 != 0.3`: дробные сравнивают через `math.isclose`, деньги считают в копейках или `Decimal`;
- `int("42")`, `str(42)`, `float("1.5")` — явные преобразования: `"4" + 2` — ошибка `TypeError`.

f-строка подставляет значения: `f"{name}: {ratio:.1%}"` → `Orion: 75.0%`. После двоеточия — формат: `.2f` — два знака, `>8` — выровнять вправо, `,` — разделять тысячи.

`print(a, b)` печатает через пробел.

## Имена и объекты
```
a = [1, 2]
b = a          # второе имя того же списка
b.append(3)
print(a)       # [1, 2, 3]
```

Числа и строки неизменяемы, поэтому с ними такого сюрприза нет: `x += 1` создаёт новое число и переклеивает имя. Проверить, один ли это объект, можно через `is` или `id(x)`.

Имя без значения использовать нельзя: получишь `NameError`. Чаще всего это опечатка.
? Чему равно -7 // 2?
( ) -3
(*) -4
( ) -3.5
! // округляет вниз, к минус бесконечности, а не к нулю.
>> Сводка корабля | 10
Даны `name`, `fuel` и `capacity`. Напечатай одну строку: `Orion: 30 из 120 (25.0%)`. Процент посчитай, один знак после запятой.
%%start
name = "Orion"
fuel = 30
capacity = 120

%%solution
name = "Orion"
fuel = 30
capacity = 120
print(f"{name}: {fuel} из {capacity} ({fuel / capacity:.1%})")
%%forbid print\(\s*["']Orion :: Подставь переменные, а не готовый текст
%%hint f-строка: f"{name}: {fuel} из ..."
%%hint Формат .1% сам умножит на 100 и добавит знак процента.
>> Секунды в часы | 15
Переведи `total = 3725` секунд в вид `1:02:05` (минуты и секунды — две цифры). Нужны `//` и `%`.
%%start
total = 3725

%%solution
total = 3725
h = total // 3600
m = total % 3600 // 60
s = total % 60
print(f"{h}:{m:02}:{s:02}")
%%require %|divmod :: Посчитай остаток через % или divmod
%%hint Часы — total // 3600, остаток — total % 3600.
%%hint Две цифры с нулём: {m:02}
== flow | Условия и циклы
Блоки выделяются **отступом** в 4 пробела.

```
if fuel < 10:
    print("тревога")
elif fuel < 50:
    print("мало")
else:
    print("хватит")
```

- `and`, `or`, `not`; можно писать `0 <= x < 10`;
- ложью считаются `0`, `""`, `[]`, `{}`, `None`: `if items:` — «если список не пуст»;
- `is` сравнивает объекты, `==` — значения. `is` нужен только для `None`: `if x is None`.

```
for i in range(1, 6):      # 1 2 3 4 5 — конец не входит
    ...
for i, name in enumerate(names, start=1):   # номер и элемент
    ...
while attempts > 0:
    attempts -= 1
```

`break` выходит из цикла, `continue` переходит к следующему шагу.

## Чем заменить длинную цепочку
Много `elif` по одному значению удобнее записать словарём: `names = {"ok": "Готов", "err": "Сбой"}`. Для разбора структуры есть `match`:

```
match command.split():
    case ["go", place]:
        print("летим к", place)
    case _:
        print("не понял")
```

Цикл с `else` выполнит эту ветку, если не было `break`: удобно для поиска «не нашли ни одного».
? Сколько раз выполнится тело for i in range(2, 10, 3)?
( ) 8
(*) 3
( ) 2
! Значения 2, 5, 8 — следующее 11 уже за границей.
>> FizzBuzz станции | 20
Для чисел от 1 до 15 печатай каждое с новой строки; вместо кратных 3 — `Fizz`, кратных 5 — `Buzz`, кратных обоим — `FizzBuzz`.
%%solution
for i in range(1, 16):
    if i % 15 == 0:
        print("FizzBuzz")
    elif i % 3 == 0:
        print("Fizz")
    elif i % 5 == 0:
        print("Buzz")
    else:
        print(i)
%%hint Кратно — значит остаток i % 3 равен 0.
%%hint Проверку «обоим» ставь первой, иначе до неё не дойдёт.
>> Сколько шагов до единицы | 20
Гипотеза Коллатца: чётное `n` дели на 2, нечётное замени на `3n + 1`. Начни с `n = 27` и напечатай, за сколько шагов получится 1.
%%start
n = 27

%%solution
n = 27
steps = 0
while n != 1:
    n = n // 2 if n % 2 == 0 else 3 * n + 1
    steps += 1
print(steps)
%%require while :: Число шагов неизвестно заранее — подойдёт while
%%hint Повторяй, пока n != 1, и считай шаги.
%%hint Дели через //, чтобы n оставалось целым.
== strings | Строки
Строка неизменяема: методы возвращают **новую** строку, а не меняют старую.

```
s = "  Orion;Vega  "
s.strip()              # "Orion;Vega"
s.strip().split(";")   # ["Orion", "Vega"]
"-".join(["a", "b"])   # "a-b"
"Orion".lower(), "Orion".replace("O", "0"), "Orion".startswith("Or")
```

Срезы `s[начало:конец:шаг]`: конец не входит, отрицательные индексы — с хвоста.

```
s = "Orion"
s[0], s[-1], s[1:4], s[:2], s[::-1]   # 'O' 'n' 'rio' 'Or' 'noirO'
```

`"ri" in s` — есть ли подстрока. Собирая длинный текст, складывай части в список и делай `"".join(parts)`: многократное `+=` копирует строку каждый раз.

## Строка и байты
Строка состоит из символов Unicode, а файлы и сеть передают байты. Переводит кодировка: `"Привет".encode("utf-8")` даёт 12 байт, обратно — `.decode("utf-8")`. Кракозябры означают, что прочитали не в той кодировке.

Путь в Windows пиши с `r`: `r"C:\new"`, иначе `\n` станет переводом строки. Тройные кавычки держат текст в несколько строк.
? Что напечатает: s = "abc"; s.upper(); print(s)?
( ) ABC
(*) abc
! upper() вернул новую строку, и её никто не сохранил.
>> Разбор строки журнала | 20
Из `line` напечатай уровень в нижнем регистре и сообщение: `error -> no signal`.
%%start
line = "2026-11-21 | ERROR | no signal  "

%%solution
line = "2026-11-21 | ERROR | no signal  "
date, level, text = line.split("|")
print(f"{level.strip().lower()} -> {text.strip()}")
%%require split :: Раздели строку через split
%%hint split("|") даст три части с лишними пробелами.
%%hint Пробелы по краям убирает strip().
>> Палиндром | 25
Напиши функцию `is_palindrome(s)`: читается ли строка одинаково в обе стороны без учёта регистра и пробелов.
%%start
def is_palindrome(s):
    ...

print(is_palindrome("А роза упала на лапу Азора"))
%%solution
def is_palindrome(s):
    s = s.lower().replace(" ", "")
    return s == s[::-1]

print(is_palindrome("А роза упала на лапу Азора"))
%%check
assert is_palindrome("А роза упала на лапу Азора") is True, "Фраза про розу — палиндром"
assert is_palindrome("Orion") is False, "Orion — не палиндром"
assert is_palindrome("") is True, "Пустая строка — палиндром"
%%hint Сначала приведи строку к одному виду: lower и replace.
%%hint Перевёрнутая строка — s[::-1].
=== Модуль 2. Коллекции и функции
== lists | Списки и кортежи
```
crew = ["Ada", "Chen"]
crew.append("Hana")         # в конец
crew.insert(0, "Boris")     # по месту
last = crew.pop()           # забрать последний
crew.sort()                 # отсортировать на месте, вернёт None!
new = sorted(crew, key=len, reverse=True)   # новый список
```

**Ловушка общих ссылок.** `b = a` не копирует список, а даёт второе имя тому же объекту. Копия — `a.copy()` или `a[:]`; вложенные списки копирует `copy.deepcopy`.

Кортеж `(3, 4)` — неизменяемый: годится ключом словаря и для возврата нескольких значений. Распаковка: `x, y = point`, `first, *rest = items`.

Не удаляй элементы из списка, по которому идёшь циклом: часть пропустишь. Строй новый.

## Во что обходятся операции
Добавить или снять с конца — мгновенно. Вставить в начало или искать `x in items` — просмотр всего списка: на тысяче элементов незаметно, на миллионе уже больно.

Сортировка устойчива: равные остаются в прежнем порядке. `sort` и `sorted` принимают `key` — функцию, которая говорит, **по чему** сравнивать: `sorted(crew, key=lambda c: c["age"])`.
? a = [1, 2]; b = a; b.append(3). Чему равно a?
( ) [1, 2]
(*) [1, 2, 3]
! b — второе имя того же списка.
>> Второй по величине | 20
Функция `second_max(nums)` возвращает второе по величине **различное** число, а если его нет — `None`.
%%start
def second_max(nums):
    ...

print(second_max([4, 9, 9, 7]))
%%solution
def second_max(nums):
    uniq = sorted(set(nums))
    return uniq[-2] if len(uniq) > 1 else None

print(second_max([4, 9, 9, 7]))
%%check
assert second_max([4, 9, 9, 7]) == 7, "[4, 9, 9, 7] → 7"
assert second_max([5, 5]) is None, "[5, 5] → None"
assert second_max([-1, -2]) == -2, "[-1, -2] → -2"
data = [3, 1, 2]
second_max(data)
assert data == [3, 1, 2], "Не меняй исходный список"
%%hint Повторы убирает set().
%%hint sorted() вернёт новый список, вторым с конца будет [-2].
== dicts | Словари и множества
Словарь хранит пары «ключ — значение» и находит значение по ключу почти мгновенно, сколько бы их ни было.

```
fuel = {"Orion": 80, "Vega": 35}
fuel["Lyra"] = 60
fuel["Nova"]            # KeyError
fuel.get("Nova", 0)     # 0
for ship, amount in fuel.items(): ...
```

Подсчёт — самый частый приём:

```
counts = {}
for level in levels:
    counts[level] = counts.get(level, 0) + 1
```

То же готовое — `collections.Counter(levels)`, а `defaultdict(list)` удобен для группировки.

Множество `{1, 2}` хранит уникальные значения: `a & b` — общее, `a | b` — всё, `a - b` — разность. `x in множество` намного быстрее, чем `x in список`.

Ключом может быть только неизменяемый объект: строка, число, кортеж.

## Порядок и слияние
Словарь помнит порядок добавления. Слить два — `a | b`: при совпадении ключей победит правый. Удалить — `del d["x"]` или `d.pop("x", None)`, если ключа может не быть.

Менять размер словаря во время обхода нельзя: Python поднимет ошибку. Обходи копию ключей: `for k in list(d):`.
? Почему список не может быть ключом словаря?
( ) Он слишком большой
(*) Он изменяемый, и его хеш потерял бы смысл
( ) Это просто запрет Python без причины
! Изменив ключ, ты не нашёл бы его: словарь ищет по хешу.
>> Частота слов | 25
Функция `top_words(text, n)` возвращает `n` самых частых слов (в нижнем регистре) списком пар `(слово, сколько)`: по убыванию частоты, при равенстве — по алфавиту.
%%start
def top_words(text, n):
    ...

print(top_words("Red ship blue ship red moon", 2))
%%solution
def top_words(text, n):
    counts = {}
    for w in text.lower().split():
        counts[w] = counts.get(w, 0) + 1
    return sorted(counts.items(), key=lambda p: (-p[1], p[0]))[:n]

print(top_words("Red ship blue ship red moon", 2))
%%check
assert top_words("Red ship blue ship red moon", 2) == [("red", 2), ("ship", 2)], "Для примера нужно [('red', 2), ('ship', 2)]"
assert top_words("b a b c", 3) == [("b", 2), ("a", 1), ("c", 1)], "При равенстве — по алфавиту"
%%hint Посчитай слова словарём или Counter.
%%hint Ключ сортировки из двух частей: (-частота, слово).
>> Сгруппировать экипаж | 25
Функция `by_ship(crew)` из списка пар `(имя, корабль)` делает словарь «корабль → список имён».
%%start
def by_ship(crew):
    ...

print(by_ship([("Ada", "Orion"), ("Dina", "Vega"), ("Chen", "Orion")]))
%%solution
def by_ship(crew):
    out = {}
    for name, ship in crew:
        out.setdefault(ship, []).append(name)
    return out

print(by_ship([("Ada", "Orion"), ("Dina", "Vega"), ("Chen", "Orion")]))
%%check
assert by_ship([("Ada", "Orion"), ("Dina", "Vega"), ("Chen", "Orion")]) == {"Orion": ["Ada", "Chen"], "Vega": ["Dina"]}
assert by_ship([]) == {}, "Пустой список → пустой словарь"
%%hint Если ключа ещё нет, сначала нужен пустой список: setdefault или defaultdict(list).
== functions | Функции
```
def jump(ship, distance, *, speed=1.0):
    """Время перелёта в часах."""
    return distance / speed

jump("Orion", 10, speed=2)
```

- нет `return` — вернётся `None`;
- параметры после `*` передают только по имени: вызов читается без справки;
- `*args` собирает лишние позиционные аргументы, `**kwargs` — именованные.

## Ловушка изменяемого значения по умолчанию
```
def add(x, items=[]):     # список создан ОДИН раз, при объявлении
    items.append(x)
    return items
```
Второй вызов увидит элементы первого. Правильно: `items=None`, а внутри `if items is None: items = []`.

Имена внутри функции локальны. Хорошая функция получает всё через параметры и отдаёт через `return` — её легко проверить.

Аннотации `def f(x: int) -> str:` не проверяются при запуске, но помогают редактору и `mypy`.

## Маленькая функция лучше большой
Признаки, что пора делить: в названии просится «и», внутри есть комментарии «шаг 1, шаг 2», тело не помещается на экран. Имя начинай с глагола: `load_crew`, `count_errors`.

Не смешивай расчёт и печать. Функцию, которая **возвращает** результат, можно проверить тестом и использовать ещё раз, а ту, что печатает, — только прочитать глазами.
? add(1), затем add(2) из примера вернёт…
( ) [2]
(*) [1, 2]
! Список по умолчанию один на все вызовы.
>> Исправь накопитель | 20
Функция `log(msg, lines=None)` должна добавлять сообщение в переданный список, а если его нет — в новый. Сейчас вызовы мешают друг другу. Исправь.
%%start
def log(msg, lines=[]):
    lines.append(msg)
    return lines

print(log("a"))
print(log("b"))
%%solution
def log(msg, lines=None):
    if lines is None:
        lines = []
    lines.append(msg)
    return lines

print(log("a"))
print(log("b"))
%%check
assert log("x") == ["x"], "Каждый вызов без списка начинает новый"
assert log("y") == ["y"], "Каждый вызов без списка начинает новый"
mine = []
assert log("z", mine) is mine, "Переданный список нужно дополнять, а не копировать (даже пустой!)"
%%hint По умолчанию — None, список создавай внутри.
%%hint Проверяй именно «is None»: пустой переданный список тоже ложный.
>> Любое число аргументов | 20
Функция `average(*nums)` возвращает среднее, а без аргументов — `0`.
%%start
def average(*nums):
    ...

print(average(2, 4, 9))
%%solution
def average(*nums):
    return sum(nums) / len(nums) if nums else 0

print(average(2, 4, 9))
%%check
assert average(2, 4, 9) == 5
assert average() == 0, "Без аргументов — 0, а не ошибка"
%%hint nums — кортеж: есть sum() и len().
== comprehensions | Включения и генераторы
```
squares = [x * x for x in range(5)]
evens   = [x for x in nums if x % 2 == 0]
lengths = {name: len(name) for name in crew}
roles   = {p.role for p in crew}
```

Если выражение не помещается в строку или в нём два условия, обычный цикл понятнее.

**Генератор** отдаёт значения по одному и не хранит их все:

```
def read_errors(lines):
    for line in lines:
        if "ERROR" in line:
            yield line
```

`yield` приостанавливает функцию до следующего запроса. Так обрабатывают файл в 50 ГБ. Генератор одноразовый: второй проход будет пустым.

`sum(x * x for x in nums)` — выражение-генератор, без лишнего списка.

Полезно: `zip(a, b)` идёт по двум сразу, `any(...)`, `all(...)`.

## Список или генератор
Квадратные скобки строят весь список сразу, круглые — отдают по одному. Если результат нужен один раз и сразу сворачивается (`sum`, `max`, `any`), хватает генератора.

`any` и `all` останавливаются, как только ответ ясен. Пустой набор: `any([])` — ложь, `all([])` — истина.

Читай включение так: «возьми `x*x` для каждого `x` из nums, если…». Сначала пишется результат, хотя выполняется он последним.
? Что даст list(g) второй раз для генератора g?
( ) Те же элементы
(*) Пустой список
( ) Ошибку
! Генератор уже исчерпан. Нужны данные повторно — сохрани список.
>> Одной строкой | 20
Из словаря `fuel` сделай `low` — отсортированный список имён кораблей, где топлива меньше 50. Используй включение. Напечатай `low`.
%%start
fuel = {"Orion": 80, "Vega": 35, "Lyra": 60, "Atlas": 12}

%%solution
fuel = {"Orion": 80, "Vega": 35, "Lyra": 60, "Atlas": 12}
low = sorted(name for name, amount in fuel.items() if amount < 50)
print(low)
%%require \bfor\b.+\bin\b.+\bif\b :: Нужно включение с условием: … for … in … if …
%%check
assert low == ["Atlas", "Vega"], "Ожидается ['Atlas', 'Vega']"
%%hint Перебирай fuel.items() — пары имя и количество.
>> Генератор Фибоначчи | 25
Напиши генератор `fib()`, бесконечно выдающий 0, 1, 1, 2, 3, 5…
%%start
def fib():
    ...

from itertools import islice
print(list(islice(fib(), 8)))
%%solution
def fib():
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b

from itertools import islice
print(list(islice(fib(), 8)))
%%check
from itertools import islice as _s
assert list(_s(fib(), 8)) == [0, 1, 1, 2, 3, 5, 8, 13]
%%require yield :: Генератор отдаёт значения через yield
%%hint Бесконечный цикл с yield внутри — это нормально.
%%hint Пара обновляется одним присваиванием: a, b = b, a + b
=== Модуль 3. Надёжные программы
== errors | Исключения
Ошибка в Python — объект, который «летит» вверх по вызовам, пока его не поймают.

```
try:
    value = int(text)
except ValueError:
    value = 0
else:
    print("разобрали")       # если ошибки не было
finally:
    print("в любом случае")
```

- лови **конкретный** класс: голый `except:` спрячет и опечатку в имени;
- в `try` — только строка, которая может сломаться;
- своё исключение: `class FuelError(Exception): pass`, поднять — `raise FuelError("мало")`;
- `raise FuelError(...) from exc` сохранит исходную причину.

Читай трассировку **снизу вверх**: последняя строка — что случилось, над ней — где.

Файлы открывают через `with`: он закроет файл, даже если случилась ошибка.
```
with open("log.txt", encoding="utf-8") as f:
    for line in f: ...
```

## Два стиля
«Сначала проверь» и «сначала попробуй». В Python чаще выбирают второй: `try: value = d[key]` короче и надёжнее, ведь между проверкой и действием всё могло измениться — файл, например, уже удалили.

Знакомые классы: `KeyError` — нет ключа, `IndexError` — нет такого номера, `AttributeError` — у объекта нет такого имени (часто это `None` вместо объекта), `TypeError` — не тот тип.
? Чем плох except: pass?
( ) Он медленный
(*) Он молча прячет любые ошибки, включая опечатки
( ) Он не работает в функциях
! Программа продолжит работать с неверными данными, и искать причину придётся вслепую.
>> Сумма с мусором | 25
Функция `total(items)` складывает числа из списка строк, пропуская то, что не число. Верни пару `(сумма, сколько пропущено)`.
%%start
def total(items):
    ...

print(total(["10", "x", "5", ""]))
%%solution
def total(items):
    s = bad = 0
    for item in items:
        try:
            s += int(item)
        except ValueError:
            bad += 1
    return s, bad

print(total(["10", "x", "5", ""]))
%%check
assert total(["10", "x", "5", ""]) == (15, 2)
assert total(["-3"]) == (-3, 0), "Отрицательные числа — тоже числа"
%%require except\s+\(?ValueError :: Лови именно ValueError
%%hint int("x") поднимает ValueError.
%%hint try ставь внутрь цикла, иначе первая ошибка прервёт всё.
>> Своё исключение | 25
Объяви `FuelError` и функцию `burn(fuel, amount)`: возвращает остаток, а если топлива не хватает — поднимает `FuelError` с текстом `нужно 50, есть 30`.
%%start
def burn(fuel, amount):
    ...
%%solution
class FuelError(Exception):
    pass

def burn(fuel, amount):
    if amount > fuel:
        raise FuelError(f"нужно {amount}, есть {fuel}")
    return fuel - amount
%%check
assert burn(80, 30) == 50
assert burn(30, 30) == 0, "Ровно столько, сколько есть, — можно"
try:
    burn(30, 50)
except FuelError as e:
    assert str(e) == "нужно 50, есть 30", "Текст ошибки: нужно 50, есть 30"
else:
    raise AssertionError("burn(30, 50) должна поднять FuelError")
assert issubclass(FuelError, Exception)
%%hint class FuelError(Exception): pass
%%hint raise FuelError(f"...")
== classes | Классы
Класс объединяет данные и действия над ними.

```
class Ship:
    def __init__(self, name, fuel=100):
        self.name = name
        self.fuel = fuel

    def fly(self, cost):
        self.fuel -= cost

    def __repr__(self):
        return f"Ship({self.name!r}, {self.fuel})"
```

`self` — сам объект; Python передаёт его первым аргументом. `__init__`, `__repr__`, `__eq__`, `__len__` — специальные методы: через них объект работает с `print`, `==`, `len()`.

Класс для данных короче описать через `dataclass`:

```
from dataclasses import dataclass, field

@dataclass
class Cargo:
    name: str
    weight: float = 1.0
    tags: list = field(default_factory=list)
```

- наследование: `class Scout(Ship):`, вызов родителя — `super().__init__(name)`;
- `@property` превращает метод в вычисляемое поле;
- наследуй, только если «Scout **является** Ship». Если «имеет» — храни внутри.

**Ловушка:** список, объявленный прямо в теле класса, общий на все объекты. Создавай его в `__init__`.

## Когда класс не нужен
Если в классе только `__init__` и один метод, это функция. Если только данные — `dataclass`. Класс оправдан, когда есть состояние, которое меняется по правилам.

Имена с `_` в начале — «внутреннее, не трогай снаружи»: запрета нет, это договорённость. `@classmethod` часто служит вторым способом создать объект: `Ship.from_json(text)`.
? Зачем нужен __repr__?
( ) Он обязателен для классов
(*) Чтобы объект было понятно видно в print и отладчике
( ) Он ускоряет создание
! Иначе увидишь <__main__.Ship object at 0x…>.
>> Грузовой отсек | 35
Класс `Hold(limit)`: метод `load(name, weight)` добавляет груз, а если суммарный вес превысит `limit` — поднимает `ValueError` и ничего не меняет; свойство `free` — сколько ещё влезет; `len(hold)` — число грузов.
%%start
class Hold:
    ...

h = Hold(10)
h.load("ice", 4)
print(h.free, len(h))
%%solution
class Hold:
    def __init__(self, limit):
        self.limit = limit
        self.items = []

    @property
    def free(self):
        return self.limit - sum(w for _, w in self.items)

    def load(self, name, weight):
        if weight > self.free:
            raise ValueError("не влезет")
        self.items.append((name, weight))

    def __len__(self):
        return len(self.items)

h = Hold(10)
h.load("ice", 4)
print(h.free, len(h))
%%check
a, b = Hold(10), Hold(5)
a.load("x", 4)
assert a.free == 6 and len(a) == 1, "После load(4) из 10: free == 6, len == 1"
assert len(b) == 0, "Грузы одного отсека не должны попадать в другой"
try:
    a.load("y", 7)
except ValueError:
    pass
else:
    raise AssertionError("Перегруз должен поднимать ValueError")
assert len(a) == 1, "После отказа груз не должен остаться"
a.load("z", 6)
assert a.free == 0
%%hint Список грузов создай в __init__.
%%hint free — метод с @property над ним; len() вызывает __len__.
== decorators | Замыкания и декораторы
Функция — обычный объект: её передают, возвращают, хранят. Внутренняя функция помнит переменные внешней — это **замыкание**.

```
def multiplier(k):
    def inner(x):
        return x * k
    return inner

double = multiplier(2)
```

**Декоратор** принимает функцию и возвращает обёрнутую:

```
import functools

def logged(fn):
    @functools.wraps(fn)            # сохранить имя и описание
    def wrapper(*args, **kwargs):
        print("вызов", fn.__name__)
        return fn(*args, **kwargs)
    return wrapper

@logged
def scan(): ...                     # то же, что scan = logged(scan)
```

Готовые: `functools.lru_cache` запоминает результаты, `contextlib.contextmanager` делает из генератора объект для `with`.

## Как читать `@`
Декоратор срабатывает **один раз**, когда функция объявляется, а обёртка — при каждом вызове. Если декоратору нужны настройки, появляется ещё один слой: `@retry(times=3)` сначала вызывает `retry(3)`, а уже результат оборачивает функцию.

Порядок снизу вверх: ближайший к функции декоратор применяется первым.

`lru_cache` подходит только функциям, у которых ответ зависит лишь от аргументов. Время, случайность и чтение файла так запоминать нельзя.
? Что вернёт обёрнутая функция, если в wrapper забыть return?
(*) None
( ) Результат fn
( ) Ошибку
! wrapper вызовет fn, но результат потеряет.
>> Счётчик вызовов | 35
Декоратор `counted`: функция работает как раньше, а её атрибут `calls` хранит число вызовов.
%%start
def counted(fn):
    ...

@counted
def add(a, b):
    return a + b

add(1, 2)
add(a=3, b=4)
print(add.calls)
%%solution
import functools

def counted(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        wrapper.calls += 1
        return fn(*args, **kwargs)
    wrapper.calls = 0
    return wrapper

@counted
def add(a, b):
    return a + b

add(1, 2)
add(a=3, b=4)
print(add.calls)
%%check
@counted
def f(x, y=1):
    return x * y
@counted
def g():
    return "g"
assert f(3, y=5) == 15, "Результат и аргументы должны проходить насквозь"
assert f(2) == 2 and f.calls == 2, "calls должен считать вызовы"
assert g.calls == 0, "У каждой функции свой счётчик, до вызовов он 0"
assert f.__name__ == "f", "Сохрани имя функции: functools.wraps"
%%hint Атрибут можно повесить прямо на функцию: wrapper.calls = 0.
%%hint wrapper(*args, **kwargs) увеличивает счётчик и возвращает fn(*args, **kwargs).
=== Модуль 4. Практика
== stdlib | Стандартная библиотека
Прежде чем писать своё, загляни сюда:

- `pathlib.Path` — пути и файлы: `Path("logs").glob("*.txt")`, `p.read_text(encoding="utf-8")`;
- `json` — `json.loads(текст)`, `json.dumps(объект, ensure_ascii=False, indent=2)`;
- `datetime` — `datetime.fromisoformat("2026-11-21")`, разность дат — `timedelta`;
- `collections` — `Counter`, `defaultdict`, `deque` (быстрая очередь с двух концов);
- `itertools` — `islice`, `chain`, `product`, `pairwise`;
- `re` — регулярные выражения: `re.findall(r"\d+", s)`;
- `csv`, `random`, `math`, `statistics`, `subprocess`, `argparse`.

## Модули и окружения
Файл `nav.py` — модуль, импорт `import nav`. Код под `if __name__ == "__main__":` выполнится только при прямом запуске.

Сторонние библиотеки ставят в отдельное окружение проекта:

```
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install requests
```

## Как искать готовое
Сначала спроси себя, как называется действие: «разобрать дату», «найти файлы», «посчитать повторы». Почти на каждое есть модуль. `help(str.split)` показывает справку прямо в консоли, `dir(obj)` — список методов.

Версии библиотек записывают в `requirements.txt` или `pyproject.toml`: через год проект должен собраться так же. Окружение `.venv` в git не кладут.
? Зачем проекту собственное виртуальное окружение?
( ) Код в нём быстрее
(*) Чтобы версии библиотек разных проектов не мешали друг другу
( ) Без него pip не работает
! Одному проекту нужна версия 1, другому — 2. Вместе они не уживутся.
>> Разбор JSON | 25
Из JSON-текста `raw` напечатай имена активных кораблей через запятую и пробел, по алфавиту.
%%start
raw = '[{"name": "Vega", "active": true}, {"name": "Lyra", "active": false}, {"name": "Orion", "active": true}]'

%%solution
import json
raw = '[{"name": "Vega", "active": true}, {"name": "Lyra", "active": false}, {"name": "Orion", "active": true}]'
print(", ".join(sorted(s["name"] for s in json.loads(raw) if s["active"])))
%%require json :: Разбери текст модулем json
%%hint json.loads вернёт список словарей; true станет True.
%%hint ", ".join(sorted(...))
>> Числа из текста | 25
Функция `sensor_sum(text)` складывает все целые числа, что встретятся в тексте.
%%start
def sensor_sum(text):
    ...

print(sensor_sum("t1=15 deg, t2=7; err 100"))
%%solution
import re

def sensor_sum(text):
    return sum(int(x) for x in re.findall(r"\d+", text))

print(sensor_sum("t1=15 deg, t2=7; err 100"))
%%check
assert sensor_sum("t1=15 deg, t2=7; err 100") == 1 + 15 + 2 + 7 + 100, "Цифры в t1 и t2 — тоже числа: всего 125"
assert sensor_sum("нет чисел") == 0
%%hint re.findall(r"\d+", text) найдёт все группы цифр строками.
== testing | Тесты и отладка
Тест — код, который вызывает твою функцию и сверяет ответ:

```
def test_speed():
    assert speed(100, 2) == 50
    assert speed(0, 5) == 0
```

`pytest` находит файлы `test_*.py` и сам показывает, что не совпало. Ожидаемую ошибку проверяют так: `with pytest.raises(ValueError): …`.

Что проверять: обычный случай; границы (пусто, ноль, один элемент); ошибочный ввод; каждую найденную ошибку — чтобы не вернулась.

## Как искать ошибку
1. Воспроизведи на самом маленьком примере.
2. Прочти трассировку до конца.
3. Проверь **предположение**: `print(f"{x=}")` или `breakpoint()`.
4. Исправь причину, а не симптом, и добавь тест.

Стиль: `snake_case` для функций, `CamelCase` для классов. Форматирует и находит ошибки `ruff`.

## Хороший тест
Состоит из трёх частей: подготовить, вызвать, сравнить. Проверяет одно поведение и называется так, чтобы по имени упавшего теста было ясно, что сломалось: `test_empty_log_gives_zero`.

Один тест на много случаев — `@pytest.mark.parametrize`. Сеть, часы и случайность подменяют: тест, который иногда падает, скоро перестанут читать.
? Какие случаи важнее всего добавить к обычному?
( ) Ещё десять похожих
(*) Границы: пустой ввод, ноль, один элемент
! Ошибки живут на краях: «на единицу больше», деление на ноль, пустой список.
>> Почини бинарный поиск | 40
`find(items, x)` должна вернуть индекс `x` в отсортированном списке или `-1`. В коде две ошибки. Найди их: попробуй пустой список, один элемент, последний элемент и отсутствующий.
%%start
def find(items, x):
    lo, hi = 0, len(items) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if items[mid] == x:
            return mid
        if items[mid] < x:
            lo = mid
        else:
            hi = mid - 1
    return -1

print(find([1, 3, 5, 7], 3))
%%solution
def find(items, x):
    lo, hi = 0, len(items) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if items[mid] == x:
            return mid
        if items[mid] < x:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1

print(find([1, 3, 5, 7], 3))
%%check
assert find([], 1) == -1, "Пустой список → -1"
assert find([5], 5) == 0, "Один элемент: find([5], 5) → 0"
nums = [1, 3, 5, 7, 9]
for i, v in enumerate(nums):
    assert find(nums, v) == i, f"find({nums}, {v}) → {i}"
assert find(nums, 4) == -1 and find(nums, 10) == -1, "Чего нет, то -1"
%%hint Когда lo == hi, остался один непроверенный элемент.
%%hint Если середина меньше искомого, её саму проверять больше не нужно.
== async | Потоки, процессы, asyncio
Программа ждёт двух вещей: **ввода-вывода** (сеть, диск) или **процессора**.

- много ожидания сети → `asyncio` или потоки (`ThreadPoolExecutor`);
- тяжёлые вычисления → процессы (`ProcessPoolExecutor`): в обычной сборке CPython глобальная блокировка (GIL) пускает к байткоду один поток за раз.

```
import asyncio

async def ping(name, delay):
    await asyncio.sleep(delay)      # отдать управление, пока ждём
    return f"{name} ok"

async def main():
    results = await asyncio.gather(ping("Orion", 1), ping("Vega", 1))
    print(results)                  # обе — за 1 секунду, а не за 2

asyncio.run(main())
```

`await` — место, где функция уступает очередь другим. Обычный `time.sleep` внутри `async` остановит **всех**.

## Как выбрать
- скачать сто страниц → `asyncio` или потоки: почти всё время — ожидание;
- обработать сто картинок → процессы: работает процессор;
- один короткий расчёт → ничего не нужно, просто вызови функцию.

Общие данные между потоками защищают `threading.Lock` или передают через `queue.Queue`. Главное правило `asyncio`: внутри `async` вызывай только то, что умеет ждать через `await`; остальное уноси в `asyncio.to_thread`.
? Обработать 1000 картинок тяжёлым алгоритмом быстрее…
( ) asyncio
( ) потоками
(*) процессами
! Это работа процессора, а не ожидание: нужны несколько ядер.
? Зачем await перед asyncio.sleep(1)?
(*) Без него сон не начнётся, а создастся неисполненная корутина
( ) Для красоты
! Вызов async-функции лишь создаёт корутину; выполняет её await.
== exam | Экзамен: анализ журнала
Проект целиком: разобрать текст, пережить мусор, посчитать, показать результат. Все приёмы уже знакомы: `split`, исключения, словари, сортировка.

Работай по частям: сначала функция, которая разбирает **одну** строку, потом сводка по всем. Промежуточный результат смотри кнопкой «Выполнить».
? С чего удобнее начать такую программу?
( ) Сразу написать всё целиком
(*) С функции, разбирающей одну строку, и проверки на примере
! Маленькую функцию легко проверить, а остальное строится на ней.
>> Отчёт по журналу | 60
Функция `report(text)`: строки вида `время уровень корабль мс`, например `10:00 ERROR Orion 120`. Некорректные строки (не 4 части или `мс` не целое) пропусти. Верни словарь «корабль → (число записей, число ERROR, среднее мс, округлённое до 1 знака)».
%%start
LOG = """10:00 INFO Orion 20
10:01 ERROR Orion 121
10:02 INFO Vega 15
битая строка
10:03 ERROR Vega abc
10:04 WARN Orion 30"""

def report(text):
    ...

print(report(LOG))
%%solution
LOG = """10:00 INFO Orion 20
10:01 ERROR Orion 121
10:02 INFO Vega 15
битая строка
10:03 ERROR Vega abc
10:04 WARN Orion 30"""

def report(text):
    data = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 4:
            continue
        _, level, ship, ms = parts
        try:
            ms = int(ms)
        except ValueError:
            continue
        data.setdefault(ship, []).append((level, ms))
    return {ship: (len(rows), sum(lv == "ERROR" for lv, _ in rows),
                   round(sum(ms for _, ms in rows) / len(rows), 1))
            for ship, rows in data.items()}

print(report(LOG))
%%check
assert report(LOG) == {"Orion": (3, 1, 57.0), "Vega": (1, 0, 15.0)}, "Для примера: {'Orion': (3, 1, 57.0), 'Vega': (1, 0, 15.0)}"
assert report("") == {}, "Пустой журнал → {}"
assert report("1 ERROR X 1\n2 ERROR X 2") == {"X": (2, 2, 1.5)}
%%hint Собери записи корабля в список: data.setdefault(ship, []).append(...)
%%hint Вторым проходом посчитай по каждому списку длину, ошибки и среднее.
%%after Это готовая основа настоящего инструмента: добавь чтение файла и argparse — и им можно пользоваться.
