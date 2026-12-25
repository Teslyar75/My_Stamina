=== Модуль 1. NumPy
== arrays | Массивы вместо циклов
**Data Science** — путь от сырых данных к решению: собрать → очистить → исследовать → построить модель → объяснить. До 80% времени уходит на первые шаги, и делают их NumPy, Pandas и Matplotlib.

`ndarray` хранит числа **одного типа** подряд в памяти, поэтому операции идут сразу над всем массивом, на скомпилированном коде — в десятки раз быстрее цикла.

```
import numpy as np
a = np.array([1, 2, 3])
a * 10            # [10 20 30]
a + a             # [2 4 6]
a > 1             # [False True True]
```

Создание: `np.zeros((2, 3))`, `np.ones(4)`, `np.arange(0, 10, 2)`, `np.linspace(0, 1, 5)` (5 точек, конец входит).

Свойства: `a.shape` — размеры, `a.ndim` — число осей, `a.dtype` — тип. `a.reshape(2, -1)` меняет форму, `-1` — «посчитай сам».

Случайные числа: `rng = np.random.default_rng(0)`; одинаковое зерно — одинаковые числа, и результат можно повторить.
? Почему массив NumPy быстрее списка?
(*) Числа одного типа лежат подряд, а цикл выполняется скомпилированным кодом
( ) Он сжимает данные
( ) Он считает на видеокарте
! Список хранит ссылки на отдельные объекты, и Python проверяет тип каждого.
>> Перевод температур | 15
Массив `c` — градусы Цельсия. Получи `f` в Фаренгейтах (`c * 9/5 + 32`) без цикла и напечатай.
%%need numpy
%%start
import numpy as np
c = np.array([-10, 0, 25, 100])

%%solution
import numpy as np
c = np.array([-10, 0, 25, 100])
f = c * 9 / 5 + 32
print(f)
%%check
assert np.allclose(f, [14, 32, 77, 212]), "Ожидается [14, 32, 77, 212]"
%%forbid \bfor\b :: Обойдись без цикла: арифметика работает над всем массивом
%%hint Пиши формулу так, будто c — одно число.
>> Форма | 15
Создай `m` — матрицу 3×4 из чисел от 0 до 11 по порядку. Напечатай `m` и `m.shape`.
%%need numpy
%%solution
import numpy as np
m = np.arange(12).reshape(3, 4)
print(m)
print(m.shape)
%%check
assert m.shape == (3, 4) and (m.ravel() == np.arange(12)).all(), "Нужны числа 0..11 по строкам, форма (3, 4)"
%%hint np.arange(12) и reshape.
== indexing | Индексы, маски, оси
```
m[0]          # первая строка
m[:, 1]       # второй столбец
m[1, 2]       # элемент
m[0:2, 1:3]   # кусок
m[m > 5]      # маска: только элементы, где условие истинно
m[m > 5] = 0  # изменить по маске
```

Условия соединяют `&` и `|` **со скобками**: `a[(a > 1) & (a < 5)]`. `and` здесь не работает.

**Срез — это вид**, а не копия: изменишь `b = a[:3]` — изменится и `a`. Маска и `a[[0, 2]]` дают копию. Нужна независимая — `.copy()`.

## Оси
`axis` — ось, которая **исчезнет**:

```
m.sum()          # всё
m.sum(axis=0)    # свернуть строки → сумма по каждому столбцу
m.mean(axis=1)   # свернуть столбцы → среднее каждой строки
```

`np.where(условие, a, b)` выбирает поэлементно, `argmax` — номер наибольшего, `np.isnan` находит пропуски.
? У m форма (100, 3). Какая форма у m.mean(axis=0)?
( ) (100,)
(*) (3,)
( ) ()
! Ось 0 (100 строк) исчезла, осталось по числу на столбец.
>> Убрать выбросы | 20
В `t` датчик иногда выдаёт значения больше 100 или меньше −50. Получи `clean` без них и напечатай среднее, округлённое до 2 знаков.
%%need numpy
%%start
import numpy as np
t = np.array([21.5, 999.0, 22.1, -273.0, 20.8, 23.0])

%%solution
import numpy as np
t = np.array([21.5, 999.0, 22.1, -273.0, 20.8, 23.0])
clean = t[(t <= 100) & (t >= -50)]
print(round(clean.mean(), 2))
%%check
assert np.allclose(clean, [21.5, 22.1, 20.8, 23.0]), "Должно остаться 4 значения"
%%hint t[(условие) & (условие)] — скобки обязательны.
>> Лучший датчик | 25
Строки `m` — дни, столбцы — датчики. Напечатай среднее каждого датчика и номер (с нуля) датчика с наибольшим средним: переменные `means` и `best`.
%%need numpy
%%start
import numpy as np
m = np.array([[3, 9, 4],
              [5, 7, 6],
              [4, 8, 5]])

%%solution
import numpy as np
m = np.array([[3, 9, 4],
              [5, 7, 6],
              [4, 8, 5]])
means = m.mean(axis=0)
best = means.argmax()
print(means, best)
%%check
assert np.allclose(means, [4, 8, 5]), "Среднее нужно по столбцам: axis=0"
assert best == 1
%%hint Дни должны исчезнуть — это ось 0.
== broadcast | Broadcasting и линейная алгебра
**Broadcasting** — правило для массивов разной формы: размеры сравнивают **с конца**; они совместимы, если равны или один из них 1. Единица растягивается.

```
(100, 3) - (3,)     → (100, 3)   # вычесть среднее из каждого столбца
(100, 1) * (1, 5)   → (100, 5)
(100, 3) - (100,)   → ошибка: 3 и 100 не совпали
```

Последнее лечат так: `v[:, None]` превращает `(100,)` в `(100, 1)`.

**Стандартизация** — главный пример: `(x - x.mean(axis=0)) / x.std(axis=0)`. После неё у каждого столбца среднее 0 и отклонение 1.

## Матричное умножение
`a @ b` — строка на столбец, `*` — поэлементно. `(n, k) @ (k, m) → (n, m)`: внутренние размеры обязаны совпасть.

Скалярное произведение `u @ v = Σ uᵢvᵢ` измеряет, насколько векторы сонаправлены. На нём держится всё машинное обучение: предсказание линейной модели — это `X @ w + b`.

`np.linalg.norm(v)` — длина, `np.linalg.solve(A, b)` решает систему (не вычисляй обратную матрицу руками).
? Что даст (4, 3) @ (3, 2)?
(*) (4, 2)
( ) (3, 3)
( ) Ошибку
! Внутренние тройки совпали и исчезли.
>> Стандартизация | 25
Напиши `standardize(x)`: каждый **столбец** приводит к среднему 0 и отклонению 1. Столбец-константу (отклонение 0) преврати в нули, а не в NaN.
%%need numpy
%%start
import numpy as np

def standardize(x):
    ...

print(standardize(np.array([[1.0, 5.0], [3.0, 5.0]])))
%%solution
import numpy as np

def standardize(x):
    s = x.std(axis=0)
    return (x - x.mean(axis=0)) / np.where(s == 0, 1, s)

print(standardize(np.array([[1.0, 5.0], [3.0, 5.0]])))
%%check
r = np.random.default_rng(1).normal(5, 3, (50, 3))
z = standardize(r)
assert np.allclose(z.mean(axis=0), 0) and np.allclose(z.std(axis=0), 1), "Среднее столбца должно стать 0, отклонение — 1"
assert np.allclose(standardize(np.array([[1.0, 5.0], [3.0, 5.0]])), [[-1, 0], [1, 0]]), "Константный столбец → нули"
%%hint Среднее и отклонение бери по axis=0: broadcasting вычтет их из каждой строки.
%%hint Нулевое отклонение замени на 1: np.where(s == 0, 1, s).
>> Матрица расстояний | 35
Точки — строки `p` формы `(n, 2)`. Получи `d` формы `(n, n)`: `d[i, j]` — расстояние между точками i и j. Без циклов.
%%need numpy
%%start
import numpy as np
p = np.array([[0.0, 0.0], [3.0, 4.0], [0.0, 1.0]])

%%solution
import numpy as np
p = np.array([[0.0, 0.0], [3.0, 4.0], [0.0, 1.0]])
diff = p[:, None, :] - p[None, :, :]
d = np.sqrt((diff ** 2).sum(axis=-1))
print(d.round(2))
%%check
assert d.shape == (3, 3), "Нужна форма (3, 3)"
assert np.allclose(d, [[0, 5, 1], [5, 0, np.sqrt(18)], [1, np.sqrt(18), 0]])
%%forbid \bfor\b :: Реши через broadcasting, без цикла
%%hint p[:, None, :] имеет форму (n, 1, 2), p[None, :, :] — (1, n, 2).
%%hint Возведи разность в квадрат, сложи по последней оси, возьми корень.
=== Модуль 2. Pandas
== frames | DataFrame: таблица с именами
`DataFrame` — таблица: столбцы с именами и строки с индексом. Столбец — `Series`, внутри которого массив.

```
import pandas as pd
df = pd.DataFrame({"ship": ["Orion", "Vega"], "fuel": [80, 35]})
df = pd.read_csv("log.csv")
```

Знакомство с данными всегда начинают одинаково:

```
df.head()          # первые строки
df.info()          # типы и число непустых
df.describe()      # среднее, квартили, крайние значения
df["ship"].value_counts()
```

Выбор:
```
df["fuel"]                 # столбец (Series)
df[["ship", "fuel"]]       # несколько (DataFrame)
df[df["fuel"] > 50]        # строки по условию
df.loc[df["fuel"] > 50, "ship"]   # строки и столбец ПО ИМЕНИ
df.iloc[0, 1]              # ПО НОМЕРУ
```

Менять по условию нужно одним `loc`: `df.loc[df["fuel"] < 40, "status"] = "low"`. Цепочка `df[df.fuel < 40]["status"] = …` меняет временную копию.

Новый столбец: `df["share"] = df["fuel"] / df["fuel"].sum()`.
? Чем loc отличается от iloc?
(*) loc — по именам и условиям, iloc — по номерам позиций
( ) loc быстрее
( ) iloc только для столбцов
! После сортировки метка строки и её позиция расходятся — здесь и путаются чаще всего.
>> Заправить в первую очередь | 20
Из `df` получи `low`: столбцы `ship` и `fuel` кораблей с топливом меньше 50, по возрастанию топлива.
%%need pandas
%%start
import pandas as pd
df = pd.DataFrame({
    "ship": ["Orion", "Vega", "Lyra", "Atlas"],
    "cls": ["cruiser", "scout", "cargo", "cargo"],
    "fuel": [80, 35, 60, 12],
})

%%solution
import pandas as pd
df = pd.DataFrame({
    "ship": ["Orion", "Vega", "Lyra", "Atlas"],
    "cls": ["cruiser", "scout", "cargo", "cargo"],
    "fuel": [80, 35, 60, 12],
})
low = df.loc[df["fuel"] < 50, ["ship", "fuel"]].sort_values("fuel")
print(low)
%%check
assert list(low.columns) == ["ship", "fuel"], "Нужны только столбцы ship и fuel"
assert list(low["ship"]) == ["Atlas", "Vega"], "Порядок — по возрастанию топлива"
%%hint df.loc[условие, [столбцы]]
%%hint Сортирует sort_values("fuel").
== clean | Очистка данных
Настоящие данные грязные: пропуски, дубли, числа строками, разный регистр.

```
df.isna().sum()                         # сколько пропусков в столбцах
df["age"] = df["age"].fillna(df["age"].median())
df = df.dropna(subset=["ship"])         # без корабля строка бесполезна
df = df.drop_duplicates()
df["price"] = pd.to_numeric(df["price"], errors="coerce")   # мусор → NaN
df["date"] = pd.to_datetime(df["date"])
df["name"] = df["name"].str.strip().str.lower()
```

Прежде чем заполнять пропуск, спроси, **почему** он возник. Датчик сломался при перегреве? Тогда средняя температура соврёт. Иногда честнее добавить столбец «значение было пропущено».

Медиана устойчива к выбросам, среднее — нет: у `[1, 2, 3, 1000]` среднее 251.5, медиана 2.5.

Большинство методов возвращает **новую** таблицу: без присваивания изменения пропадут.
? В столбце зарплат есть несколько огромных значений. Чем заполнять пропуски?
( ) Средним
(*) Медианой
( ) Нулём
! Среднее утянут выбросы, а ноль исказит все расчёты.
>> Привести в порядок | 35
Сделай `out` из `raw`: имена — без пробелов по краям и строчными; `temp` — числа, где мусор и пропуски заменены медианой; полные дубли удалены (после приведения имён!); индекс начинается с нуля.
%%need pandas
%%start
import pandas as pd
raw = pd.DataFrame({
    "ship": [" Orion", "vega ", "ORION", "Lyra", "vega"],
    "temp": ["20", "n/a", "20", "26", "22"],
})

%%solution
import pandas as pd
raw = pd.DataFrame({
    "ship": [" Orion", "vega ", "ORION", "Lyra", "vega"],
    "temp": ["20", "n/a", "20", "26", "22"],
})
out = raw.copy()
out["ship"] = out["ship"].str.strip().str.lower()
out["temp"] = pd.to_numeric(out["temp"], errors="coerce")
out["temp"] = out["temp"].fillna(out["temp"].median())
out = out.drop_duplicates().reset_index(drop=True)
print(out)
%%check
assert list(out["ship"]) == ["orion", "vega", "lyra", "vega"], "Ожидаются orion, vega, lyra, vega"
assert list(out["temp"].astype(float)) == [20, 21, 26, 22], "temp: 20, 21 (медиана), 26, 22"
assert list(out.index) == [0, 1, 2, 3], "Обнови индекс: reset_index(drop=True)"
%%hint Текстовые методы — через .str: .str.strip().str.lower()
%%hint pd.to_numeric(..., errors="coerce") превратит n/a в NaN.
%%hint Медиану считай до удаления дублей.
== groupby | groupby, merge, pivot
`groupby` работает как в SQL: разделить → посчитать → собрать.

```
df.groupby("ship")["ms"].mean()
df.groupby("ship").agg(n=("ms", "size"), avg=("ms", "mean"), worst=("ms", "max"))
```

`transform` возвращает результат **той же длины**, что исходные строки: отклонение от среднего своей группы — `df["ms"] - df.groupby("ship")["ms"].transform("mean")`.

Соединение таблиц:
```
pd.merge(crew, ships, on="ship", how="left")
```
`how`: `inner`, `left`, `outer`. После соединения проверь `len()`: если строк стало больше, ключ справа повторяется. Защита — `validate="many_to_one"`.

`pivot_table(index="ship", columns="level", values="ms", aggfunc="count", fill_value=0)` — сводная таблица. `melt` — обратно: из широкой в длинную.
? После left-merge строк стало больше, чем было слева. Почему?
( ) Ошибка Pandas
(*) В правой таблице ключ повторяется
( ) Появились пропуски
! Каждая строка слева соединилась с несколькими справа — суммы удвоятся.
>> Сводка по кораблям | 30
Получи `rep`: по каждому `ship` — столбцы `n` (число записей) и `avg` (среднее `ms`), отсортировано по `avg` по убыванию.
%%need pandas
%%start
import pandas as pd
log = pd.DataFrame({
    "ship": ["Orion", "Orion", "Vega", "Lyra", "Orion", "Vega"],
    "level": ["info", "error", "error", "info", "warn", "info"],
    "ms": [3, 12, 7, 1, 9, 2],
})

%%solution
import pandas as pd
log = pd.DataFrame({
    "ship": ["Orion", "Orion", "Vega", "Lyra", "Orion", "Vega"],
    "level": ["info", "error", "error", "info", "warn", "info"],
    "ms": [3, 12, 7, 1, 9, 2],
})
rep = log.groupby("ship").agg(n=("ms", "size"), avg=("ms", "mean")).sort_values("avg", ascending=False)
print(rep)
%%check
r = rep.reset_index()
assert list(r["ship"]) == ["Orion", "Vega", "Lyra"], "Порядок: Orion, Vega, Lyra"
assert list(r["n"]) == [3, 2, 1] and list(r["avg"]) == [8, 4.5, 1], "Проверь столбцы n и avg"
%%hint .agg(n=("ms", "size"), avg=("ms", "mean"))
>> Отклонение от своей группы | 30
Добавь в `log` столбец `diff`: насколько `ms` записи отличается от среднего `ms` её корабля.
%%need pandas
%%start
import pandas as pd
log = pd.DataFrame({"ship": ["Orion", "Orion", "Vega", "Vega"], "ms": [10, 20, 4, 6]})

%%solution
import pandas as pd
log = pd.DataFrame({"ship": ["Orion", "Orion", "Vega", "Vega"], "ms": [10, 20, 4, 6]})
log["diff"] = log["ms"] - log.groupby("ship")["ms"].transform("mean")
print(log)
%%check
assert list(log["diff"]) == [-5, 5, -1, 1], "Ожидается -5, 5, -1, 1"
%%hint transform("mean") вернёт среднее группы для каждой строки.
== time | Время и окна
Даты превращают в тип `datetime`, и тогда доступны удобные операции:

```
df["date"] = pd.to_datetime(df["date"])
df["month"] = df["date"].dt.month
s = df.set_index("date")["value"]
s.resample("W").mean()       # среднее по неделям
s.rolling(3).mean()          # скользящее среднее по 3 точкам
s.shift(1)                   # значение предыдущего шага
s.diff(), s.pct_change()     # изменение и доля изменения
```

Скользящее среднее сглаживает шум; первые `n-1` значений будут NaN.

## Не заглядывай в будущее
Если предсказываешь завтра, в признаках не должно быть ничего, что станет известно завтра. `rolling` включает текущую точку, поэтому для прогноза берут `s.shift(1).rolling(3).mean()`. И делить такие данные на обучение и проверку нужно **по времени**, а не случайно.
? Почему временной ряд нельзя делить на train/test случайно?
(*) Модель увидит будущее и покажет завышенное качество
( ) Pandas этого не умеет
( ) Данных станет меньше
! Соседние точки похожи: зная среду и пятницу, четверг угадать легко.
>> Скользящее среднее | 20
Построй `smooth` — скользящее среднее `s` по 3 точкам без пропусков в начале (убери их).
%%need pandas
%%start
import pandas as pd
s = pd.Series([3, 6, 9, 30, 12, 15])

%%solution
import pandas as pd
s = pd.Series([3, 6, 9, 30, 12, 15])
smooth = s.rolling(3).mean().dropna()
print(smooth.tolist())
%%check
assert smooth.tolist() == [6, 15, 17, 19], "Ожидается [6, 15, 17, 19]"
%%hint rolling(3).mean(), затем dropna().
=== Модуль 3. Визуализация и статистика
== plots | Matplotlib
```
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(x, y, label="температура")
ax.set_title("Реактор")
ax.set_xlabel("час")
ax.set_ylabel("°C")
ax.legend()
```

`fig` — лист, `ax` — оси на нём. `plt.subplots(1, 2)` даст два графика рядом. В тренажёре график появится под кодом сам, `plt.show()` не нужен.

## Какой график выбрать
- изменение во времени — линия `plot`;
- сравнение категорий — столбцы `bar`;
- распределение — гистограмма `hist`, для групп — `boxplot`;
- связь двух чисел — точки `scatter`.

## Честность
- у столбцов ось начинается с нуля, иначе разница 98 и 100 выглядит двукратной;
- подписывай оси и единицы;
- заголовок формулирует вывод: «Топливо падает после старта», а не «График топлива»;
- круговая диаграмма с десятью долями нечитаема — возьми `barh`.
? Каким графиком показать распределение возраста экипажа?
( ) Линией
(*) Гистограммой
( ) Круговой диаграммой
! Гистограмма делит диапазон на корзины и показывает, где значений больше.
>> График температуры | 25
Построй линию `temp` по `hour`. Заголовок `Реактор`, подпись оси X — `час`, оси Y — `°C`.
%%need matplotlib
%%start
import matplotlib.pyplot as plt
hour = [0, 1, 2, 3, 4, 5]
temp = [20, 24, 31, 45, 43, 38]

%%solution
import matplotlib.pyplot as plt
hour = [0, 1, 2, 3, 4, 5]
temp = [20, 24, 31, 45, 43, 38]
fig, ax = plt.subplots()
ax.plot(hour, temp)
ax.set_title("Реактор")
ax.set_xlabel("час")
ax.set_ylabel("°C")
%%check
assert plt.get_fignums(), "График не создан"
a = plt.gcf().axes[0]
assert a.lines and list(a.lines[0].get_ydata()) == temp, "Нужна линия ax.plot(hour, temp)"
assert a.get_title() == "Реактор", "Заголовок: Реактор"
assert a.get_xlabel() == "час" and a.get_ylabel() == "°C", "Подпиши оси: час и °C"
%%hint fig, ax = plt.subplots(), затем ax.plot(...).
%%hint Подписи: ax.set_title, ax.set_xlabel, ax.set_ylabel.
>> Два графика рядом | 30
На одном листе: слева столбцы `fuel` по `ships`, справа гистограмма `ages` (5 корзин).
%%need matplotlib numpy
%%start
import matplotlib.pyplot as plt
import numpy as np
ships = ["Orion", "Vega", "Lyra"]
fuel = [80, 35, 60]
ages = np.random.default_rng(0).normal(38, 7, 200)

%%solution
import matplotlib.pyplot as plt
import numpy as np
ships = ["Orion", "Vega", "Lyra"]
fuel = [80, 35, 60]
ages = np.random.default_rng(0).normal(38, 7, 200)
fig, (left, right) = plt.subplots(1, 2, figsize=(9, 4))
left.bar(ships, fuel)
right.hist(ages, bins=5)
%%check
ax_ = plt.gcf().axes
assert len(ax_) == 2, "Нужны две области: plt.subplots(1, 2)"
assert [p.get_height() for p in ax_[0].patches] == fuel, "Слева — столбцы fuel"
assert len(ax_[1].patches) == 5 and sum(p.get_height() for p in ax_[1].patches) == 200, "Справа — hist с bins=5"
%%hint fig, (left, right) = plt.subplots(1, 2)
%%hint left.bar(...), right.hist(..., bins=5)
== stats | Статистика для анализа
- **Среднее** — «центр тяжести», чувствительно к выбросам; **медиана** — середина отсортированных значений;
- **стандартное отклонение** — типичный разброс вокруг среднего;
- **квантиль** 0.95 — значение, ниже которого 95% данных. Скорость сервиса оценивают по p95: среднее прячет медленные ответы.

## Корреляция
Коэффициент от −1 до 1 показывает силу **линейной** связи: `np.corrcoef(x, y)[0, 1]`, `df.corr(numeric_only=True)`. Связь — не причина: мороженое и утопления растут вместе из-за жары. И нулевая корреляция не значит «связи нет»: у `y = x²` она около нуля.

## Случайность и выборка
Среднее выборки случайно. Насколько ему верить, показывает доверительный интервал. **Бутстрэп** строит его без формул: много раз взять выборку с возвращением, посчитать среднее, взять квантили 2.5% и 97.5%.

**p-value** — вероятность увидеть такую или большую разницу, если на самом деле разницы нет. Это не «вероятность, что гипотеза верна». Проверив 20 гипотез, одну «значимую» при пороге 0.05 найдёшь просто случайно.
? Корреляция продаж и температуры 0.9. Можно ли сказать, что жара увеличивает продажи?
( ) Да, это доказано
(*) Нет: возможна общая причина или совпадение
! Причину проверяет эксперимент (A/B-тест), а не корреляция.
? Почему время ответа сервиса оценивают по p95?
(*) Среднее не показывает, что часть пользователей ждёт очень долго
( ) p95 всегда меньше
! 95 быстрых ответов легко прячут 5 ужасных.
>> Бутстрэп | 40
Оцени 95% интервал среднего `x`: 5000 раз возьми выборку той же длины **с возвращением**, посчитай среднее и найди квантили 0.025 и 0.975. Результат — `lo, hi`.
%%need numpy
%%start
import numpy as np
rng = np.random.default_rng(0)
x = rng.exponential(10, 80)

%%solution
import numpy as np
rng = np.random.default_rng(0)
x = rng.exponential(10, 80)
means = rng.choice(x, size=(5000, len(x))).mean(axis=1)
lo, hi = np.quantile(means, [0.025, 0.975])
print(round(lo, 2), round(x.mean(), 2), round(hi, 2))
%%check
se = x.std() / np.sqrt(len(x))
assert lo < x.mean() < hi, "Среднее выборки должно лежать внутри интервала"
assert abs((hi - lo) - 3.92 * se) < 0.5 * se, "Ширина интервала не та: проверь размер выборки и квантили"
%%hint rng.choice(x, size=(5000, len(x))) сразу даст все выборки.
%%hint np.quantile(means, [0.025, 0.975])
== exam | Экзамен: исследование данных
Порядок разведочного анализа (EDA):

1. Что в строке? Сколько строк, какие типы, есть ли дубли?
2. Пропуски и невозможные значения.
3. Распределение каждого важного столбца.
4. Связи с тем, что хотим объяснить.
5. Выводы словами, а не только цифры.

Сомневайся в красивых результатах: чаще всего за ними стоит ошибка в данных.
? Модель показывает 99.9% точности с первой попытки. Что делать?
( ) Радоваться
(*) Искать утечку: не попал ли ответ в признаки
! Настоящие задачи редко решаются так легко.
>> Отчёт по миссиям | 60
Из `df`: удали дубли; `hours` ≤ 0 считай ошибкой и удали; пропуски `cost` заполни медианой **своего класса** `cls`; добавь `rate = cost / hours`. Получи `rep` — средний `rate` по `cls`, по убыванию.
%%need pandas
%%start
import pandas as pd
import numpy as np
df = pd.DataFrame({
    "id": [1, 2, 2, 3, 4, 5, 6, 7],
    "cls": ["cargo", "scout", "scout", "cargo", "cargo", "scout", "scout", "cargo"],
    "hours": [10, 5, 5, 20, -3, 4, 10, 10],
    "cost": [100, 150, 150, np.nan, 90, np.nan, 250, 300],
})

%%solution
import pandas as pd
import numpy as np
df = pd.DataFrame({
    "id": [1, 2, 2, 3, 4, 5, 6, 7],
    "cls": ["cargo", "scout", "scout", "cargo", "cargo", "scout", "scout", "cargo"],
    "hours": [10, 5, 5, 20, -3, 4, 10, 10],
    "cost": [100, 150, 150, np.nan, 90, np.nan, 250, 300],
})
d = df.drop_duplicates()
d = d[d["hours"] > 0].copy()
d["cost"] = d["cost"].fillna(d.groupby("cls")["cost"].transform("median"))
d["rate"] = d["cost"] / d["hours"]
rep = d.groupby("cls")["rate"].mean().sort_values(ascending=False)
print(rep)
%%check
got = dict(rep.items()) if hasattr(rep, "items") and not hasattr(rep, "columns") else dict(zip(rep.index, rep.iloc[:, 0]))
assert set(got) == {"cargo", "scout"}
assert abs(got["scout"] - 35) < 1e-6, f"scout: ожидается 35, получено {got['scout']}"
assert abs(got["cargo"] - 50 / 3) < 1e-6, f"cargo: ожидается 16.667, получено {got['cargo']}"
assert list(got)[0] == "scout", "Отсортируй по убыванию"
%%hint Медиана группы для каждой строки: d.groupby("cls")["cost"].transform("median").
%%hint Сначала удали дубли и ошибки, потом считай медиану: иначе она учтёт мусор.
