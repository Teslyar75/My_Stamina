=== Модуль 1. Из чего состоит сеть
== neuron | Нейрон
Искусственный нейрон — взвешенная сумма входов, сдвиг и **функция активации**:

```
z = w₁x₁ + w₂x₂ + … + b
a = f(z)
```

Вес показывает, насколько вход важен и в какую сторону толкает, сдвиг `b` — насколько легко нейрон «включается».

Без активации он только проводит прямую. Один нейрон с сигмоидой — это логистическая регрессия. Он решает AND и OR, но не **XOR**: прямой линией точки (0,1) и (1,0) от (0,0) и (1,1) не отделить. Для этого нужны слои.

Сходство с мозгом поверхностное. Полезнее думать иначе: сеть — это большая настраиваемая функция из простых частей, у каждой из которых есть производная.

В этом курсе всё строится на NumPy с нуля. Готовые инструменты — в курсе PyTorch.
? Почему один нейрон не решает XOR?
( ) Мало данных
(*) Он делит плоскость одной прямой, а классы так не разделяются
( ) Нужен большой вес
! Нужны хотя бы два нейрона в скрытом слое: две прямые.
>> Нейрон-AND | 25
Подбери `w` (2 числа) и `b`, чтобы нейрон со ступенчатой активацией (1, если сумма > 0) вычислял AND.
%%need numpy
%%start
import numpy as np
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
w = np.array([0.0, 0.0])
b = 0.0
print((X @ w + b > 0).astype(int))
%%solution
import numpy as np
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
w = np.array([1.0, 1.0])
b = -1.5
print((X @ w + b > 0).astype(int))
%%check
assert list((X @ np.asarray(w, float) + b > 0).astype(int)) == [0, 0, 0, 1], "Нужно [0 0 0 1]"
%%hint При весах 1 и 1 сумма равна 0, 1, 1, 2.
%%hint Сдвиг должен оставить положительной только сумму 2.
== layers | Слои и прямой проход
Слой — много нейронов сразу, то есть матричное умножение:

```
Z = X @ W + b        # (n, вход) @ (вход, выход) → (n, выход)
A = relu(Z)
```

`n` — размер **батча**: объекты обрабатывают пачкой. Сеть — цепочка слоёв; **прямой проход** (forward) вычисляет ответ.

## Активации
- **ReLU** `max(0, z)` — стандарт для скрытых слоёв: проста, градиент не затухает. Но нейрон, у которого всегда z < 0, «умирает»; Leaky ReLU и GELU это смягчают;
- **сигмоида** — вероятность на выходе для двух классов;
- **softmax** — вероятности для нескольких классов;
- без активации — выход для регрессии.

Зачем нелинейность: `(X @ W₁) @ W₂ = X @ (W₁W₂)` — сто линейных слоёв равны одному.

Число параметров слоя: `вход × выход + выход`.
? Сколько параметров у слоя 10 → 5?
( ) 50
(*) 55
( ) 15
! 10·5 весов и 5 сдвигов.
? Что будет, если убрать активации из глубокой сети?
(*) Она станет равна одному линейному слою
( ) Она станет быстрее, но не хуже
! Произведение матриц — тоже матрица.
>> Прямой проход | 35
Напиши `softmax(z)` для строк матрицы (вычти максимум строки, чтобы экспонента не переполнилась) и `forward(X, W1, b1, W2, b2)`: ReLU в скрытом слое, softmax на выходе.
%%need numpy
%%start
import numpy as np

def softmax(z):
    ...

def forward(X, W1, b1, W2, b2):
    ...

rng = np.random.default_rng(0)
p = forward(rng.normal(size=(2, 3)), rng.normal(size=(3, 4)), np.zeros(4), rng.normal(size=(4, 3)), np.zeros(3))
print(p.round(3))
%%solution
import numpy as np

def softmax(z):
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)

def forward(X, W1, b1, W2, b2):
    h = np.maximum(0, X @ W1 + b1)
    return softmax(h @ W2 + b2)

rng = np.random.default_rng(0)
p = forward(rng.normal(size=(2, 3)), rng.normal(size=(3, 4)), np.zeros(4), rng.normal(size=(4, 3)), np.zeros(3))
print(p.round(3))
%%check
s = softmax(np.array([[1.0, 2.0, 3.0], [1000.0, 1000.0, 0.0]]))
assert np.isfinite(s).all(), "На больших числах получился NaN: вычти максимум строки"
assert np.allclose(s.sum(axis=1), 1), "Каждая строка должна давать в сумме 1"
assert np.allclose(s[0], [0.09003057, 0.24472847, 0.66524096])
r = np.random.default_rng(2)
X, W1, b1, W2, b2 = r.normal(size=(5, 3)), r.normal(size=(3, 6)), r.normal(size=6), r.normal(size=(6, 2)), r.normal(size=2)
h = np.maximum(0, X @ W1 + b1)
assert np.allclose(forward(X, W1, b1, W2, b2), softmax(h @ W2 + b2)), "Проверь порядок: слой → ReLU → слой → softmax"
%%hint keepdims=True сохраняет форму (n, 1), чтобы деление прошло по строкам.
%%hint ReLU: np.maximum(0, z)
=== Модуль 2. Как сеть учится
== backprop | Обратное распространение ошибки
Обучение — градиентный спуск, а градиент миллионов параметров находят **обратным распространением** (backpropagation). Это правило производной сложной функции, применённое с конца к началу.

Для `L = f(g(x))`: `dL/dx = dL/dg · dg/dx`. Каждый узел знает свою локальную производную и умножает её на пришедшую с выхода.

Сеть «слой → ReLU → слой → softmax» с кросс-энтропией:

```
p = forward(X)                      # вероятности
dz2 = (p - Y) / n                   # Y — one-hot; softmax + кросс-энтропия
dW2 = h.T @ dz2
db2 = dz2.sum(axis=0)
dz1 = (dz2 @ W2.T) * (z1 > 0)       # через ReLU проходит только где z1 > 0
dW1 = X.T @ dz1
db1 = dz1.sum(axis=0)
```

Форма градиента всегда совпадает с формой параметра — первая проверка.

**Численная проверка**: `(L(w + ε) − L(w − ε)) / 2ε` должно совпасть с формулой. Медленно, зато ловит любую ошибку.

Прямой проход запоминает промежуточные значения (`h`, `z1`), поэтому обучение требует намного больше памяти, чем предсказание.
? Что делает ReLU с градиентом при z < 0?
( ) Меняет знак
(*) Обнуляет
( ) Пропускает без изменений
! Производная max(0, z) слева от нуля равна 0 — параметры этого нейрона на этом объекте не меняются.
>> Производная цепочки | 30
Для `L = (w·x + b − y)²` напиши `grads(w, b, x, y)`, возвращающую `(dL/dw, dL/db)` для чисел.
%%start
def grads(w, b, x, y):
    ...

print(grads(2.0, 1.0, 3.0, 5.0))
%%solution
def grads(w, b, x, y):
    err = w * x + b - y
    return 2 * err * x, 2 * err

print(grads(2.0, 1.0, 3.0, 5.0))
%%check
def L(w, b, x, y): return (w * x + b - y) ** 2
for args in [(2.0, 1.0, 3.0, 5.0), (-1.0, 0.5, 2.0, 4.0)]:
    w, b, x, y = args
    e = 1e-6
    num = ((L(w + e, b, x, y) - L(w - e, b, x, y)) / (2 * e), (L(w, b + e, x, y) - L(w, b - e, x, y)) / (2 * e))
    got = grads(*args)
    assert all(abs(a - n) < 1e-4 for a, n in zip(got, num)), f"grads{args}: численно {num}, у тебя {got}"
%%hint Внешняя производная квадрата: 2·(ошибка).
%%hint Внутренняя: по w это x, по b это 1.
>> Backprop двухслойной сети | 60
Допиши `backward`: верни градиенты `dW1, db1, dW2, db2` средней кросс-энтропии. Проверка сравнит их с численными.
%%need numpy
%%start
import numpy as np

def forward(X, W1, b1, W2, b2):
    z1 = X @ W1 + b1
    h = np.maximum(0, z1)
    z2 = h @ W2 + b2
    e = np.exp(z2 - z2.max(axis=1, keepdims=True))
    return z1, h, e / e.sum(axis=1, keepdims=True)

def backward(X, Y, W2, z1, h, p):
    """Y — one-hot матрица (n, классы)."""
    n = len(X)
    ...
    return dW1, db1, dW2, db2
%%solution
import numpy as np

def forward(X, W1, b1, W2, b2):
    z1 = X @ W1 + b1
    h = np.maximum(0, z1)
    z2 = h @ W2 + b2
    e = np.exp(z2 - z2.max(axis=1, keepdims=True))
    return z1, h, e / e.sum(axis=1, keepdims=True)

def backward(X, Y, W2, z1, h, p):
    """Y — one-hot матрица (n, классы)."""
    n = len(X)
    dz2 = (p - Y) / n
    dW2, db2 = h.T @ dz2, dz2.sum(axis=0)
    dz1 = (dz2 @ W2.T) * (z1 > 0)
    dW1, db1 = X.T @ dz1, dz1.sum(axis=0)
    return dW1, db1, dW2, db2
%%check
r = np.random.default_rng(0)
X, Y = r.normal(size=(6, 3)), np.eye(2)[r.integers(0, 2, 6)]
P = [r.normal(size=(3, 4)), r.normal(size=4), r.normal(size=(4, 2)), r.normal(size=2)]
def loss():
    return -np.log((forward(X, *P)[2] * Y).sum(axis=1)).mean()
z1, h, p = forward(X, *P)
got = backward(X, Y, P[2], z1, h, p)
for name, par, g in zip(["dW1", "db1", "dW2", "db2"], P, got):
    assert np.shape(g) == par.shape, f"{name}: форма {np.shape(g)}, а нужна {par.shape}"
    for i in np.ndindex(par.shape):
        old = par[i]
        par[i] = old + 1e-6; up = loss()
        par[i] = old - 1e-6; dn = loss()
        par[i] = old
        assert abs((up - dn) / 2e-6 - g[i]) < 1e-4, f"{name}{list(i)}: численно {(up - dn) / 2e-6:.5f}, у тебя {g[i]:.5f}"
%%hint Начни с dz2 = (p - Y) / n.
%%hint dW2 = h.T @ dz2; назад через W2: dz2 @ W2.T.
%%hint Через ReLU: умножь на (z1 > 0).
== training | Цикл обучения
```
for epoch in range(epochs):              # эпоха — один проход по данным
    order = rng.permutation(n)           # перемешать
    for i in range(0, n, batch):
        idx = order[i:i + batch]
        # 1. прямой проход  2. ошибка  3. градиенты  4. шаг
```

**Мини-батчи** (32–256): градиент по части данных неточен, но шагов намного больше, а шум помогает выскальзывать из плохих мест.

## Инициализация
Если начать с нулей, все нейроны слоя одинаковы и останутся одинаковыми. Берут случайные веса с правильным разбросом: для ReLU — `normal(0, sqrt(2 / вход))` (He), для tanh — Xavier. Сдвиги можно нулями.

## Диагностика по кривой ошибки
- улетает в NaN — велик шаг;
- почти не меняется — мал шаг или мёртвые ReLU;
- train падает, а validation растёт — переобучение: остановись раньше (early stopping).

**Первая проверка любой сети**: переобучи её на 10 примерах. Если ошибка не упала почти до нуля — ошибка в коде, а не в данных.
? Почему веса нельзя начать с нулей?
( ) Градиент будет бесконечным
(*) Все нейроны слоя получат одинаковые градиенты и останутся копиями
( ) Нули запрещены в NumPy
! Случайность нарушает симметрию.
>> Сеть решает XOR | 60
Обучи сеть 2 → 8 → 1 (tanh в скрытом слое, сигмоида на выходе) на XOR. Допиши цикл: прямой проход, градиенты, шаг. Итог `p` — вероятности для четырёх точек.
%%need numpy
%%start
import numpy as np
rng = np.random.default_rng(0)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([[0], [1], [1], [0]], dtype=float)
W1, b1 = rng.normal(0, 1, (2, 8)), np.zeros(8)
W2, b2 = rng.normal(0, 1, (8, 1)), np.zeros(1)
lr = 0.5

for step in range(3000):
    # прямой проход: h = tanh(...), p = сигмоида(...)
    # градиент на выходе: dz2 = (p - y) / 4; производная tanh: 1 - h**2
    ...

%%solution
import numpy as np
rng = np.random.default_rng(0)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([[0], [1], [1], [0]], dtype=float)
W1, b1 = rng.normal(0, 1, (2, 8)), np.zeros(8)
W2, b2 = rng.normal(0, 1, (8, 1)), np.zeros(1)
lr = 0.5

for step in range(3000):
    h = np.tanh(X @ W1 + b1)
    p = 1 / (1 + np.exp(-(h @ W2 + b2)))
    dz2 = (p - y) / 4
    dz1 = (dz2 @ W2.T) * (1 - h ** 2)
    W2 -= lr * h.T @ dz2
    b2 -= lr * dz2.sum(axis=0)
    W1 -= lr * X.T @ dz1
    b1 -= lr * dz1.sum(axis=0)
print(p.round(2).ravel())
%%check
q = np.asarray(p).ravel()
assert q.shape == (4,), "p — четыре вероятности"
assert ((q > 0.5) == np.array([0, 1, 1, 0])).all(), f"Сеть ещё не решает XOR: {q.round(2)}"
assert np.abs(q - np.array([0, 1, 1, 0])).max() < 0.1, "Ответы верные, но неуверенные: проверь градиенты"
%%hint dz1 посчитай до обновления W2: ему нужны старые веса.
%%hint Обновления: W2 -= lr * h.T @ dz2, W1 -= lr * X.T @ dz1, сдвиги — суммы по оси 0.
%%after Один нейрон так не смог бы. Скрытый слой «согнул» плоскость, и классы стали разделимы.
== optim | Оптимизаторы и регуляризация
Обычный спуск (SGD) шагает одинаково по всем направлениям. Улучшения:

- **Momentum** — «инерция»: `v = 0.9·v + g; w -= lr·v`. Гасит колебания;
- **Adam** — у каждого параметра свой шаг. Хранит среднее градиента `m` и среднее квадрата `v`:

```
m = β1·m + (1 − β1)·g
v = β2·v + (1 − β2)·g²
m̂ = m / (1 − β1ᵗ);  v̂ = v / (1 − β2ᵗ)     # поправка первых шагов
w −= lr · m̂ / (√v̂ + ε)
```

Обычно β1 = 0.9, β2 = 0.999, lr = 0.001. **AdamW** правильно отделяет затухание весов — стандарт для трансформеров.

**Расписание шага**: разогрев (warmup) в начале и плавное снижение к концу.

## Против переобучения
- больше данных и **аугментация** (повороты, обрезка картинок);
- **dropout**: при обучении случайно обнулять часть нейронов; при предсказании выключен;
- weight decay (L2);
- ранняя остановка.

**BatchNorm / LayerNorm** нормируют активации внутри сети: обучение быстрее и устойчивее. BatchNorm считает по батчу и ведёт себя по-разному при обучении и предсказании; LayerNorm — по одному объекту, её берут в трансформерах.
? Когда dropout должен быть включён?
( ) Всегда
(*) Только при обучении
( ) Только при предсказании
! Предсказание должно быть стабильным и использовать всю сеть.
>> Adam своими руками | 45
Напиши `adam(grad, w, lr, steps)`: минимизирует функцию, градиент которой возвращает `grad(w)`. β1 = 0.9, β2 = 0.999, ε = 1e-8, шаги `t` считай с 1.
%%need numpy
%%start
import numpy as np

def adam(grad, w, lr=0.1, steps=500):
    ...

# вытянутая чаша: по одной оси в 100 раз круче
g = lambda w: np.array([2 * (w[0] - 3), 200 * (w[1] + 1)])
print(adam(g, np.array([0.0, 0.0])).round(3))
%%solution
import numpy as np

def adam(grad, w, lr=0.1, steps=500):
    w = w.astype(float).copy()
    m, v = np.zeros_like(w), np.zeros_like(w)
    for t in range(1, steps + 1):
        g = grad(w)
        m = 0.9 * m + 0.1 * g
        v = 0.999 * v + 0.001 * g ** 2
        w -= lr * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8)
    return w

# вытянутая чаша: по одной оси в 100 раз круче
g = lambda w: np.array([2 * (w[0] - 3), 200 * (w[1] + 1)])
print(adam(g, np.array([0.0, 0.0])).round(3))
%%check
one = adam(lambda w: np.array([5.0, -0.001]), np.array([0.0, 0.0]), lr=0.1, steps=1)
assert np.allclose(one, [-0.1, 0.1], atol=1e-4), f"Первый шаг Adam почти равен lr по каждой оси, а у тебя {one}. Проверь поправку 1 - β**t"
w = adam(lambda w: np.array([2 * (w[0] - 3), 200 * (w[1] + 1)]), np.array([0.0, 0.0]))
assert np.allclose(w, [3, -1], atol=0.05), f"Минимум в (3, -1), получено {w}"
%%hint m и v начинаются с нулей, поэтому первые шаги делят на (1 - β**t).
=== Модуль 3. Архитектуры
== cnn | Свёрточные сети
Картинка 224×224×3 — 150 528 чисел. Полносвязный слой на 1000 нейронов дал бы 150 млн весов и не знал бы, что соседние пиксели связаны.

**Свёртка**: маленький фильтр (3×3) скользит по картинке и в каждом месте считает взвешенную сумму. Один и тот же фильтр везде — отсюда мало параметров и то, что кошку узнают в любом углу.

```
размер выхода = (вход − ядро + 2·отступ) / шаг + 1
```

- первые слои находят края и пятна, глубокие — части предметов;
- **pooling** (максимум в окне 2×2) уменьшает карту;
- каналов много: каждый фильтр ищет своё;
- **остаточная связь** `x + F(x)` (ResNet) даёт градиенту короткий путь: можно обучать сотни слоёв.

**Transfer learning**: возьми сеть, обученную на миллионах картинок, замени последний слой и дообучи на своих сотнях. Так решают большинство практических задач.
? Вход 32, ядро 5, отступ 2, шаг 1. Размер выхода?
( ) 28
(*) 32
( ) 30
! (32 − 5 + 4) / 1 + 1 = 32: отступ 2 сохраняет размер при ядре 5.
>> Свёртка 2D | 45
Напиши `conv2d(img, k)` без отступа и с шагом 1. Как принято в нейросетях, фильтр не переворачивают.
%%need numpy
%%start
import numpy as np

def conv2d(img, k):
    ...

img = np.zeros((5, 6)); img[:, 3:] = 1          # слева темно, справа светло
edge = np.array([[-1, 0, 1]] * 3, dtype=float)  # ищет вертикальный край
print(conv2d(img, edge))
%%solution
import numpy as np

def conv2d(img, k):
    kh, kw = k.shape
    H, W = img.shape[0] - kh + 1, img.shape[1] - kw + 1
    out = np.zeros((H, W))
    for i in range(H):
        for j in range(W):
            out[i, j] = (img[i:i + kh, j:j + kw] * k).sum()
    return out

img = np.zeros((5, 6)); img[:, 3:] = 1          # слева темно, справа светло
edge = np.array([[-1, 0, 1]] * 3, dtype=float)  # ищет вертикальный край
print(conv2d(img, edge))
%%check
r = np.random.default_rng(0)
a, k = r.normal(size=(7, 5)), r.normal(size=(3, 2))
o = conv2d(a, k)
assert o.shape == (5, 4), f"Для 7×5 и ядра 3×2 выход 5×4, а у тебя {o.shape}"
assert abs(o[2, 1] - (a[2:5, 1:3] * k).sum()) < 1e-9, "Значение — сумма поэлементных произведений окна и ядра"
%%hint Размер выхода: вход − ядро + 1.
%%hint В каждой позиции: (img[i:i+kh, j:j+kw] * k).sum()
%%after Посмотри на вывод: фильтр «загорелся» ровно там, где проходит граница.
== sequences | Последовательности: RNN и эмбеддинги
Текст — последовательность. Слова (точнее, **токены** — куски слов) превращают в номера, а номера — в векторы: **эмбеддинги**. Это таблица `(словарь, размер)`, строки которой обучаются. Близкие по смыслу слова получают близкие векторы; близость измеряют косинусом:

```
cos(a, b) = a·b / (|a|·|b|)
```

**RNN** читает токены по одному и хранит состояние: `h_t = tanh(x_t W + h_{t−1} U + b)`. Две беды: градиент, проходя через много шагов, затухает или взрывается, и считать параллельно нельзя. **LSTM** и **GRU** добавили «ворота» — что запомнить, что забыть. Взрыв лечат обрезкой градиента (clipping).

Сегодня для текста почти всегда берут трансформеры, но идея состояния живёт в задачах с потоком данных.
? Почему RNN плохо помнит начало длинного текста?
(*) Градиент затухает, проходя через много шагов
( ) У неё мало слоёв
( ) Она читает с конца
! На каждом шаге градиент умножается на числа, обычно меньшие единицы.
>> Самое похожее слово | 30
Напиши `nearest(word, E, vocab)`: слово из `vocab` (кроме самого `word`) с наибольшим косинусным сходством. `E` — матрица эмбеддингов, строки в порядке `vocab`.
%%need numpy
%%start
import numpy as np
vocab = ["star", "sun", "engine", "motor"]
E = np.array([[1.0, 0.1], [9.0, 1.5], [0.1, 1.0], [0.4, 2.0]])

def nearest(word, E, vocab):
    ...

print(nearest("star", E, vocab), nearest("engine", E, vocab))
%%solution
import numpy as np
vocab = ["star", "sun", "engine", "motor"]
E = np.array([[1.0, 0.1], [9.0, 1.5], [0.1, 1.0], [0.4, 2.0]])

def nearest(word, E, vocab):
    N = E / np.linalg.norm(E, axis=1, keepdims=True)
    i = vocab.index(word)
    sim = N @ N[i]
    sim[i] = -np.inf
    return vocab[int(sim.argmax())]

print(nearest("star", E, vocab), nearest("engine", E, vocab))
%%check
assert nearest("star", E, vocab) == "sun" and nearest("engine", E, vocab) == "motor"
assert nearest("a", np.array([[1.0, 0.0], [100.0, 90.0], [0.5, 0.05]]), ["a", "b", "c"]) == "c", "Длина вектора не должна влиять: дели на норму"
%%hint Раздели каждую строку на её длину — тогда косинус это скалярное произведение.
%%hint Само слово исключи: поставь ему -np.inf перед argmax.
== attention | Внимание и трансформеры
**Внимание** позволяет каждому токену посмотреть на все остальные и собрать нужное. Каждый токен создаёт три вектора:

- **запрос** Q — что я ищу;
- **ключ** K — что я предлагаю;
- **значение** V — что отдам.

```
Attention(Q, K, V) = softmax(Q Kᵀ / √d) V
```

Скалярное произведение запроса и ключа — оценка соответствия; softmax превращает оценки в веса; результат — взвешенная сумма значений. Деление на `√d` не даёт оценкам стать слишком большими: иначе softmax выбирает одно, и градиент исчезает.

**Маска**: модель, которая пишет текст, не должна видеть будущее. Запрещённым позициям ставят `−∞` до softmax.

## Трансформер
Блок: многоголовое внимание → остаточная связь и нормировка → полносвязная сеть → снова остаточная связь и нормировка. Порядок слов внимание не видит, поэтому добавляют **позиционное кодирование**.

- **BERT** видит обе стороны — хорош для понимания;
- **GPT** и другие языковые модели видят только прошлое и предсказывают следующий токен.

LLM проходят предобучение на огромных текстах, затем дообучение на инструкциях и предпочтениях людей. Они предсказывают правдоподобное продолжение, поэтому могут уверенно ошибаться. **RAG** добавляет в запрос найденные документы, **LoRA** дёшево дообучает, меняя малую часть весов.

Стоимость внимания растёт как квадрат длины текста.
? Зачем в модели, пишущей текст, маска?
( ) Для скорости
(*) Чтобы при обучении токен не видел следующих за ним
( ) Чтобы скрыть личные данные
! Иначе задача «угадай следующее слово» решалась бы подсматриванием.
>> Внимание | 50
Напиши `attention(Q, K, V, mask=None)`. Возвращает `(результат, веса)`. `mask` — булева матрица `(n, m)`: где `False`, смотреть нельзя.
%%need numpy
%%start
import numpy as np

def attention(Q, K, V, mask=None):
    ...

x = np.random.default_rng(0).normal(size=(3, 4))
causal = np.tril(np.ones((3, 3), dtype=bool))
out, w = attention(x, x, x, causal)
print(w.round(2))
%%solution
import numpy as np

def attention(Q, K, V, mask=None):
    s = Q @ K.T / np.sqrt(K.shape[-1])
    if mask is not None:
        s = np.where(mask, s, -np.inf)
    w = np.exp(s - s.max(axis=-1, keepdims=True))
    w /= w.sum(axis=-1, keepdims=True)
    return w @ V, w

x = np.random.default_rng(0).normal(size=(3, 4))
causal = np.tril(np.ones((3, 3), dtype=bool))
out, w = attention(x, x, x, causal)
print(w.round(2))
%%check
r = np.random.default_rng(1)
Q, K, V = r.normal(size=(2, 4)), r.normal(size=(3, 4)), r.normal(size=(3, 5))
o, w = attention(Q, K, V)
s = Q @ K.T / 2
e = np.exp(s) / np.exp(s).sum(axis=1, keepdims=True)
assert w.shape == (2, 3) and np.allclose(w.sum(axis=1), 1), "Строка весов даёт в сумме 1"
assert np.allclose(w, e), "Проверь деление на √d, где d — длина ключа"
assert np.allclose(o, e @ V) and o.shape == (2, 5)
m = np.tril(np.ones((3, 3), dtype=bool))
_, wm = attention(K, K, K, m)
assert np.allclose(np.triu(wm, 1), 0) and np.allclose(wm.sum(axis=1), 1), "С маской будущее получает вес 0, а сумма остаётся 1"
%%hint Оценки: Q @ K.T / np.sqrt(K.shape[-1])
%%hint Маску применяй ДО softmax: np.where(mask, s, -np.inf)
%%after Верхний треугольник весов нулевой: каждый токен видит только себя и прошлое.
== exam | Экзамен: автоматическое дифференцирование
Как PyTorch сам находит градиенты? Он запоминает операции в **граф** и проходит его назад. Каждая операция знает, как передать градиент своим входам.

```
c = a * b     # при обратном проходе: a.grad += b.data * c.grad
              #                       b.grad += a.data * c.grad
```

Почему `+=`: если значение использовано дважды, градиенты с обоих путей **складываются**.

Порядок обхода — обратный топологическому: узел обрабатывают, когда все, кто его использовал, уже передали ему градиент.

Написав это, ты поймёшь `loss.backward()` до конца.
? Переменная использована в двух местах формулы. Как объединить градиенты?
( ) Взять больший
(*) Сложить
( ) Перемножить
! Полная производная — сумма по всем путям.
>> Свой autograd | 80
Допиши класс `Value`: сложение, умножение, `relu` и `backward()`. Правые операнды — всегда `Value`.
%%start
class Value:
    def __init__(self, data, parents=()):
        self.data = data
        self.grad = 0.0
        self.parents = parents
        self.push = lambda: None        # передать градиент родителям

    def __add__(self, other):
        out = Value(self.data + other.data, (self, other))
        def push():
            self.grad += out.grad
            other.grad += out.grad
        out.push = push
        return out

    def __mul__(self, other):
        ...

    def relu(self):
        ...

    def backward(self):
        """self.grad = 1, затем push() всех узлов от выхода ко входам."""
        ...

a, b = Value(2.0), Value(-3.0)
c = a * b + a
c.backward()
print(c.data, a.grad, b.grad)
%%solution
class Value:
    def __init__(self, data, parents=()):
        self.data = data
        self.grad = 0.0
        self.parents = parents
        self.push = lambda: None        # передать градиент родителям

    def __add__(self, other):
        out = Value(self.data + other.data, (self, other))
        def push():
            self.grad += out.grad
            other.grad += out.grad
        out.push = push
        return out

    def __mul__(self, other):
        out = Value(self.data * other.data, (self, other))
        def push():
            self.grad += other.data * out.grad
            other.grad += self.data * out.grad
        out.push = push
        return out

    def relu(self):
        out = Value(max(0.0, self.data), (self,))
        def push():
            self.grad += (self.data > 0) * out.grad
        out.push = push
        return out

    def backward(self):
        """self.grad = 1, затем push() всех узлов от выхода ко входам."""
        order, seen = [], set()
        def visit(v):
            if id(v) in seen:
                return
            seen.add(id(v))
            for p in v.parents:
                visit(p)
            order.append(v)
        visit(self)
        self.grad = 1.0
        for v in reversed(order):
            v.push()

a, b = Value(2.0), Value(-3.0)
c = a * b + a
c.backward()
print(c.data, a.grad, b.grad)
%%check
a, b = Value(2.0), Value(-3.0)
c = a * b + a
c.backward()
assert (c.data, a.grad, b.grad) == (-4.0, -2.0, 2.0), "c = ab + a: a.grad = b + 1 = -2, b.grad = 2"
x = Value(3.0)
(x * x).backward()
assert x.grad == 6.0, "x·x: оба пути ведут в x, градиенты складываются — 6"
def f(p, q):
    t = p * q + p
    u = t * t + q
    return (u * t).relu()
p, q = Value(1.5), Value(0.5)
f(p, q).backward()
n = lambda p, q: max(0.0, ((p * q + p) ** 2 + q) * (p * q + p))
e = 1e-6
assert abs(p.grad - (n(1.5 + e, 0.5) - n(1.5 - e, 0.5)) / (2 * e)) < 1e-3, "Ошибка на ветвящемся графе: проверь порядок обхода в backward"
assert abs(q.grad - (n(1.5, 0.5 + e) - n(1.5, 0.5 - e)) / (2 * e)) < 1e-3
z = Value(-1.0)
z.relu().backward()
assert z.grad == 0, "relu не пропускает градиент при отрицательном входе"
%%hint В __mul__ градиент каждого множителя — другой множитель на out.grad.
%%hint backward: обойди граф в глубину, добавляя узел в список ПОСЛЕ родителей, и иди по списку с конца.
%%after Ты написал сердце PyTorch. Настоящий autograd отличается тем, что узлы хранят тензоры, а операций — сотни.
