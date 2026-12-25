=== Модуль 1. Оценка сложности
== bigo | O-большое
Время на часах зависит от компьютера, поэтому алгоритмы сравнивают по тому, **как растёт** число шагов при росте данных. Это и есть O-большое.

- `O(1)` — не зависит от размера: `d[key]`, `a[i]`, `a.append(x)`;
- `O(log n)` — каждый шаг отбрасывает половину: двоичный поиск;
- `O(n)` — один проход;
- `O(n log n)` — хорошая сортировка;
- `O(n²)` — цикл в цикле, все пары;
- `O(2ⁿ)` — все подмножества; `O(n!)` — все перестановки.

Ориентир: около 10⁷ простых шагов в секунду для чистого Python.

```
n = 1 000 000
O(n)        ≈ 0.1 с
O(n log n)  ≈ 2 с
O(n²)       ≈ сутки
```

Правила счёта: константы отбрасываем (`3n` → `O(n)`), оставляем самое быстрорастущее (`n² + n` → `O(n²)`), вложенные циклы умножаем, идущие подряд складываем.

Осторожно со скрытыми циклами: `x in список`, `список.insert(0, x)`, `s[1:]`, `max(a)` — каждый по `O(n)`.

Память считают так же: `O(1)` — несколько переменных, `O(n)` — копия данных.
? Сложность: два цикла for по n подряд, не вложенные.
(*) O(n)
( ) O(n²)
( ) O(log n)
! n + n = 2n, константу отбрасываем.
? for x in a: if x in b — списки a и b длины n. Сложность?
( ) O(n)
(*) O(n²)
( ) O(n log n)
! «x in b» для списка — сам по себе проход. Если b сделать множеством, станет O(n).
?= Сколько сравнений максимум нужно двоичному поиску среди 1000 элементов?
= 10
! 2¹⁰ = 1024: десять делений пополам оставляют один элемент.
>> Есть ли повтор | 20
Функция `has_duplicate(items)` отвечает, встречается ли какое-то значение дважды. Нужен один проход. Проверка считает обращения к списку.
%%start
def has_duplicate(items):
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i] == items[j]:
                return True
    return False
%%solution
def has_duplicate(items):
    seen = set()
    for x in items:
        if x in seen:
            return True
        seen.add(x)
    return False
%%check
class _L(list):
    n = 0
    def __iter__(self):
        for x in list.__iter__(self):
            self.n += 1
            yield x
    def __getitem__(self, i):
        r = list.__getitem__(self, i)
        self.n += len(r) if isinstance(i, slice) else 1
        return r
assert has_duplicate([1, 2, 3, 1]) is True, "[1, 2, 3, 1] — повтор есть"
assert has_duplicate([1, 2, 3]) is False and has_duplicate([]) is False, "Без повторов — False"
data = _L(range(300))
assert has_duplicate(data) is False
assert data.n <= 1000, f"На 300 элементов ушло {data.n} обращений. Нужен один проход: запоминай увиденное во множестве"
%%hint Множество отвечает на «видел ли я x» за O(1).
%%hint Увидел знакомое — сразу return True.
%%after Память O(n) обменяли на время: было O(n²), стало O(n). Такой обмен — самый частый приём ускорения.
== recursion | Рекурсия
Функция вызывает себя на задаче **поменьше**. Нужны две вещи:

- **база** — случай, который решается сразу;
- **шаг** — сведение к меньшей задаче, который обязательно приближает к базе.

```
def factorial(n):
    if n <= 1:                 # база
        return 1
    return n * factorial(n - 1)
```

Способ думать: поверь, что функция уже умеет решать меньшую задачу, и напиши только один шаг.

Каждый вызов занимает место в стеке. В Python предел — около 1000 уровней, дальше `RecursionError`. Для глубоких данных используют цикл и свой стек.

Повторный счёт губит скорость: наивный `fib(40)` делает сотни миллионов вызовов, потому что одни и те же числа считаются заново. Спасает запоминание — `functools.lru_cache`.
? Что будет, если забыть базу?
( ) Функция вернёт None
( ) Python сам остановится на нуле
(*) RecursionError
! Вызовы продолжаются, пока не закончится стек.
>> Глубина списка | 20
Функция `depth(x)`: число — глубина 0, список — на единицу больше самого глубокого элемента. `[1, [2, [3]]]` → 3, `[]` → 1.
%%start
def depth(x):
    ...
%%solution
def depth(x):
    if not isinstance(x, list):
        return 0
    return 1 + max((depth(i) for i in x), default=0)
%%check
assert depth(5) == 0, "Число — глубина 0"
assert depth([]) == 1, "Пустой список — глубина 1"
assert depth([1, 2]) == 1, "[1, 2] → 1"
assert depth([1, [2, [3]]]) == 3, "[1, [2, [3]]] → 3"
assert depth([[[]], 1, [2]]) == 3, "Берём самый глубокий элемент"
%%hint База — не список: вернуть 0.
%%hint max(..., default=0) выручит на пустом списке.
>> Быстрая степень | 25
Функция `power(base, n)` возводит в целую степень `n ≥ 0` за `O(log n)` умножений: чётная степень — квадрат половинной. Без `**` и `pow`.
%%start
def power(base, n):
    result = 1
    for _ in range(n):
        result = result * base
    return result
%%solution
def power(base, n):
    if n == 0:
        return 1
    half = power(base, n // 2)
    if n % 2 == 0:
        return half * half
    return half * half * base
%%check
class _N:
    muls = 0
    def __init__(self, v): self.v = v
    def __mul__(self, o):
        _N.muls += 1
        return _N(self.v * (o.v if isinstance(o, _N) else o) % 1000007)
    __rmul__ = __mul__
assert power(2, 10) == 1024 and power(3, 5) == 243, "2¹⁰ = 1024, 3⁵ = 243"
assert power(7, 0) == 1 and power(5, 1) == 5, "Проверь степени 0 и 1"
power(_N(3), 900)
assert _N.muls <= 40, f"На степень 900 ушло {_N.muls} умножений, а достаточно двух десятков"
%%forbid \*\*|\bpow\( :: Напиши возведение сам
%%hint Посчитай power(base, n // 2) один раз и сохрани в переменную.
%%hint Для нечётной степени домножь ещё раз на base.
=== Модуль 2. Линейные приёмы
== two_pointers | Два указателя
Вместо перебора всех пар ведём два индекса навстречу или вслед друг другу. `O(n²)` превращается в `O(n)`.

**Навстречу** — в отсортированном массиве ищем пару с суммой:

```
i, j = 0, len(a) - 1
while i < j:
    s = a[i] + a[j]
    if s == target: return i, j
    if s < target: i += 1        # нужна сумма больше
    else:          j -= 1        # нужна меньше
```

Почему ничего не пропустим: если сумма мала, `a[i]` не подойдёт **ни с кем**, ведь `a[j]` — самый большой из оставшихся.

**Вслед** — медленный указатель пишет, быстрый читает: удаление на месте без второго массива.
? Что нужно для поиска пары указателями навстречу?
(*) Отсортированный массив
( ) Чётная длина
( ) Все числа положительные
! По порядку мы и решаем, какой указатель сдвинуть.
>> Пара с суммой | 25
В отсортированном списке `a` найди два разных индекса `(i, j)`, `i < j`, с суммой `target`. Верни кортеж или `None`. Нужен один проход двумя указателями.
%%start
def pair_sum(a, target):
    ...
%%solution
def pair_sum(a, target):
    i, j = 0, len(a) - 1
    while i < j:
        s = a[i] + a[j]
        if s == target:
            return i, j
        if s < target:
            i += 1
        else:
            j -= 1
    return None
%%check
class _L(list):
    n = 0
    def __getitem__(self, i):
        self.n += 1
        return list.__getitem__(self, i)
    def __iter__(self):
        for x in list.__iter__(self):
            self.n += 1
            yield x
def _ok(a, t):
    r = pair_sum(a, t)
    return r is not None and r[0] < r[1] and a[r[0]] + a[r[1]] == t
assert _ok([1, 3, 4, 8, 11], 12), "В [1, 3, 4, 8, 11] есть пара с суммой 12"
assert _ok([5, 5], 10), "Одинаковые числа на разных местах — тоже пара"
assert pair_sum([1, 2, 5], 10) is None, "Один элемент дважды брать нельзя: 5 + 5"
assert pair_sum([], 1) is None and pair_sum([1], 2) is None, "Мало элементов — None"
d = _L(range(0, 1000, 2))
assert pair_sum(d, 5001) is None
assert d.n <= 2100, f"На 500 элементов ушло {d.n} обращений — нужен один проход"
%%hint Начни с краёв: i = 0, j = len(a) - 1.
%%hint Сумма мала — сдвинь i вправо, велика — j влево.
>> Убрать повторы на месте | 25
Из отсортированного списка удали повторы **в самом списке**: `dedupe(a)` ставит уникальные числа в начало и возвращает их количество. Что останется дальше — неважно. Новые списки не создавай.
%%start
def dedupe(a):
    ...
%%solution
def dedupe(a):
    if not a:
        return 0
    write = 1
    for read in range(1, len(a)):
        if a[read] != a[write - 1]:
            a[write] = a[read]
            write += 1
    return write
%%check
for src, want in (([1, 1, 2, 3, 3], [1, 2, 3]), ([], []), ([7], [7]), ([5, 5, 5], [5]), ([1, 2], [1, 2])):
    a = list(src)
    k = dedupe(a)
    assert k == len(want), f"{src}: уникальных {len(want)}, а вернулось {k}"
    assert a[:k] == want, f"{src}: в начале должно быть {want}"
%%forbid set\(|sorted\(|list\(|\bdel\b|pop\(|remove\( :: Обойдись двумя указателями в самом списке
%%hint write — куда писать следующий уникальный, read бежит по всему списку.
%%hint Сравнивай a[read] с последним записанным a[write - 1].
== window | Скользящее окно и префиксные суммы
**Скользящее окно** — непрерывный кусок, который едет по массиву. Сумму не пересчитывают: прибавили вошедший, вычли вышедший.

```
s = sum(a[:k]); best = s
for i in range(k, len(a)):
    s += a[i] - a[i - k]
    best = max(best, s)
```

**Окно переменной длины**: правый край идёт вперёд, левый догоняет, пока условие нарушено. Каждый элемент входит и выходит один раз — `O(n)`, хотя внутри цикла есть `while`.

**Префиксные суммы**: `p[i]` — сумма первых `i` элементов. Тогда сумма куска `a[l:r]` — это `p[r] - p[l]` за `O(1)`.

```
p = [0]
for x in a: p.append(p[-1] + x)
```
?= p = [0, 3, 5, 9, 10]. Чему равна сумма a[1:3]?
= 6
! p[3] - p[1] = 9 - 3 = 6.
>> Сумма окна | 20
`best_window(a, k)` — наибольшая сумма `k` идущих подряд чисел. Если чисел меньше `k`, верни `None`. Не суммируй каждое окно заново.
%%start
def best_window(a, k):
    ...
%%solution
def best_window(a, k):
    if len(a) < k:
        return None
    s = sum(a[:k])
    best = s
    for i in range(k, len(a)):
        s += a[i] - a[i - k]
        best = max(best, s)
    return best
%%check
class _L(list):
    n = 0
    def __getitem__(self, i):
        r = list.__getitem__(self, i)
        self.n += len(r) if isinstance(i, slice) else 1
        return r
    def __iter__(self):
        for x in list.__iter__(self):
            self.n += 1
            yield x
assert best_window([2, 1, 5, 1, 3, 2], 3) == 9, "5 + 1 + 3 = 9"
assert best_window([-5, -2, -3], 2) == -5, "Числа могут быть отрицательными: -2 + -3 = -5"
assert best_window([4], 2) is None and best_window([4, 6], 2) == 10, "Проверь короткие списки"
d = _L(range(400))
assert best_window(d, 200) == sum(range(200, 400))
assert d.n <= 1700, f"{d.n} обращений на 400 чисел: сумма окна считается заново"
%%hint Начни best с суммы первого окна, а не с нуля.
%%hint s += a[i] - a[i - k]
>> Самая длинная строка без повторов | 30
`longest_unique(s)` — длина самого длинного куска строки, в котором все символы разные. `"abcabcbb"` → 3.
%%start
def longest_unique(s):
    ...
%%solution
def longest_unique(s):
    last = {}
    left = best = 0
    for right, ch in enumerate(s):
        if ch in last and last[ch] >= left:
            left = last[ch] + 1
        last[ch] = right
        best = max(best, right - left + 1)
    return best
%%check
for s, want in (("abcabcbb", 3), ("bbbb", 1), ("", 0), ("pwwkew", 3), ("abba", 2), ("dvdf", 3), ("abcdef", 6)):
    got = longest_unique(s)
    assert got == want, f"{s!r}: ожидается {want}, получено {got}"
%%hint Помни последнее место каждого символа.
%%hint Левый край двигается только вправо: проверь, что старое место не левее left.
== binary_search | Двоичный поиск
В **отсортированных** данных каждый шаг отбрасывает половину: `O(log n)`. Миллиард элементов — 30 сравнений.

Надёжная форма — **левая граница**: первый индекс, где условие стало истинным.

```
lo, hi = 0, len(a)            # hi не входит
while lo < hi:
    mid = (lo + hi) // 2
    if a[mid] < x:
        lo = mid + 1          # mid точно не подходит
    else:
        hi = mid              # mid может быть ответом
return lo                     # место для x
```

Так работает `bisect.bisect_left`. Правая граница (`<=` вместо `<`) — `bisect_right`; их разность — число вхождений.

**Поиск по ответу**: если для большого значения «да», а для малого «нет», и граница одна, искать можно не в массиве, а среди чисел — минимальная скорость, вместимость, время.

Две частые ошибки: `lo = mid` (вечный цикл) и поиск в неотсортированном списке.
? Почему при a[mid] < x пишут lo = mid + 1, а не lo = mid?
( ) Так меньше сравнений
(*) Иначе при hi = lo + 1 цикл не закончится
( ) Чтобы не выйти за границу
! mid равен lo, и отрезок перестаёт уменьшаться.
>> Первое вхождение | 25
`find_first(a, x)` в отсортированном списке возвращает индекс **первого** вхождения `x` или `-1`. Напиши двоичный поиск сам, без `bisect` и `index`.
%%start
def find_first(a, x):
    ...
%%solution
def find_first(a, x):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    if lo < len(a) and a[lo] == x:
        return lo
    return -1
%%check
class _L(list):
    n = 0
    def __getitem__(self, i):
        self.n += 1
        return list.__getitem__(self, i)
    def __iter__(self):
        for x in list.__iter__(self):
            self.n += 1
            yield x
assert find_first([1, 3, 3, 3, 9], 3) == 1, "Нужно первое вхождение тройки — индекс 1"
assert find_first([1, 3, 9], 4) == -1 and find_first([1, 3, 9], 10) == -1, "Нет числа — верни -1"
assert find_first([], 1) == -1, "Пустой список — -1"
assert find_first([5], 5) == 0 and find_first([1, 2], 2) == 1, "Проверь края"
d = _L([7] * 5000)
assert find_first(d, 7) == 0
assert d.n <= 40, f"{d.n} обращений на 5000 элементов — это не двоичный поиск"
%%forbid bisect|\.index\( :: Напиши поиск сам
%%hint Найди левую границу: первый индекс, где a[i] >= x.
%%hint В конце проверь, что lo не вышел за список и a[lo] == x.
>> Скорость погрузки | 30
Ящики с весами `weights` грузят по порядку. За день корабль берёт подряд несколько ящиков, но не больше вместимости. `min_capacity(weights, days)` — наименьшая вместимость, чтобы управиться за `days` дней. Ящик не делится.
%%start
def min_capacity(weights, days):
    ...
%%solution
def min_capacity(weights, days):
    def days_needed(cap):
        used, load = 1, 0
        for w in weights:
            if load + w > cap:
                used += 1
                load = 0
            load += w
        return used

    lo, hi = max(weights), sum(weights)
    while lo < hi:
        mid = (lo + hi) // 2
        if days_needed(mid) <= days:
            hi = mid
        else:
            lo = mid + 1
    return lo
%%check
assert min_capacity([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5) == 15, "Для 1…10 за 5 дней нужна вместимость 15"
assert min_capacity([3, 2, 2, 4, 1, 4], 3) == 6, "[3, 2, 2, 4, 1, 4] за 3 дня → 6"
assert min_capacity([5], 1) == 5, "Один ящик — его вес"
assert min_capacity([5, 5, 5], 10) == 5, "Меньше самого тяжёлого ящика нельзя"
assert min_capacity([7, 1, 1], 1) == 9, "За один день — вся сумма"
assert min_capacity([10**9, 10**9], 1) == 2 * 10**9, "Большие числа: перебор по единице не успеет"
%%hint Для данной вместимости легко посчитать число дней одним проходом.
%%hint Ищи ответ между max(weights) и sum(weights).
== hashing | Хеш-таблицы
Словарь и множество находят ключ за `O(1)` **в среднем**. Ключ превращается в число (`hash`), число — в номер ячейки.

- Два ключа в одной ячейке — **коллизия**; её разрешают цепочкой или следующей свободной ячейкой.
- Таблица заполнилась — её расширяют вдвое и раскладывают заново. Дорого, но редко, поэтому в среднем `O(1)`.
- Ключ обязан быть неизменяемым: иначе его хеш изменится, и он «потеряется». Поэтому список ключом быть не может, а кортеж — может.

Типовые приёмы:

```
Counter(words)                          # сколько раз
seen = {}                               # значение → где видели
groups.setdefault(key(x), []).append(x) # группы по признаку
```

Признак группы придумывают: анаграммы совпадают после `sorted(word)`.
? Почему список не может быть ключом словаря?
( ) Он слишком длинный
( ) У него нет порядка
(*) Он изменяем, и его хеш мог бы измениться
! После изменения ключ искали бы не в той ячейке.
>> Две суммы | 20
Список **не отсортирован**. `two_sum(a, target)` возвращает индексы `(i, j)`, `i < j`, двух чисел с суммой `target`, или `None`. Один проход.
%%start
def two_sum(a, target):
    ...
%%solution
def two_sum(a, target):
    seen = {}
    for j, x in enumerate(a):
        if target - x in seen:
            return seen[target - x], j
        seen[x] = j
    return None
%%check
class _L(list):
    n = 0
    def __getitem__(self, i):
        r = list.__getitem__(self, i)
        self.n += len(r) if isinstance(i, slice) else 1
        return r
    def __iter__(self):
        for x in list.__iter__(self):
            self.n += 1
            yield x
assert two_sum([8, 2, 11, 7], 9) == (1, 3), "2 + 7 = 9 → (1, 3)"
assert two_sum([3, 3], 6) == (0, 1), "Две тройки → (0, 1)"
assert two_sum([3, 1], 6) is None, "Одну тройку дважды брать нельзя"
d = _L(range(400))
assert two_sum(d, 5000) is None
assert d.n <= 1300, f"{d.n} обращений на 400 чисел — нужен один проход"
%%hint Для числа x ищем target - x среди уже увиденных.
%%hint Сначала проверь, потом запомни — тогда число не сложится само с собой.
>> Группы анаграмм | 20
`group_anagrams(words)` объединяет слова из одних и тех же букв. Группы и слова в них идут в порядке появления: `["ток", "кот", "дом"]` → `[["ток", "кот"], ["дом"]]`.
%%start
def group_anagrams(words):
    ...
%%solution
def group_anagrams(words):
    groups = {}
    for w in words:
        groups.setdefault(tuple(sorted(w)), []).append(w)
    return list(groups.values())
%%check
assert group_anagrams(["ток", "кот", "дом", "кто", "мод"]) == [["ток", "кот", "кто"], ["дом", "мод"]]
assert group_anagrams([]) == [], "Пустой вход — пустой список"
assert group_anagrams(["аа", "а"]) == [["аа"], ["а"]], "Число букв важно: множество букв не подойдёт"
%%hint У анаграмм одинаковые отсортированные буквы.
%%hint sorted() возвращает список — преврати его в кортеж или строку.
== stack_queue | Стек, очередь, монотонный стек
**Стек** — последним пришёл, первым ушёл: `append` и `pop`. **Очередь** — первым пришёл, первым ушёл: `collections.deque`, `append` и `popleft`. У списка `pop(0)` сдвигает всё — `O(n)`.

Стек нужен там, где важно последнее незакрытое: скобки, отмена, вложенные вызовы, обход в глубину.

**Монотонный стек** отвечает на вопрос «где ближайший больший справа» за `O(n)`:

```
stack = []                      # индексы, у которых ответа ещё нет
for i, x in enumerate(a):
    while stack and a[stack[-1]] < x:
        ans[stack.pop()] = i    # x — первый больший
    stack.append(i)
```

Каждый индекс один раз кладут и один раз снимают.
? Почему для очереди берут deque, а не list?
( ) deque занимает меньше памяти
( ) list не умеет удалять с начала
(*) list.pop(0) сдвигает все элементы — O(n)
! popleft у deque работает за O(1).
>> Скобки | 20
`balanced(s)` проверяет скобки `()[]{}`: каждая закрыта своей парой и в верном порядке. Остальные символы пропускай.
%%start
def balanced(s):
    ...
%%solution
def balanced(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in pairs.values():
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack
%%check
for s, want in (("([]{})", True), ("(]", False), ("([)]", False), ("", True), ("((", False), ("))", False), ("f(a[1])", True)):
    assert balanced(s) is want, f"{s!r}: ожидается {want}"
%%hint Открывающую клади в стек, на закрывающей снимай и сравнивай.
%%hint В конце стек должен быть пуст.
>> Ждать тепла | 30
`days_until_warmer(t)`: для каждого дня — через сколько дней станет **теплее**, или 0. `[20, 21, 19, 18, 22]` → `[1, 3, 2, 1, 0]`. Решение — за один проход.
%%start
def days_until_warmer(t):
    ...
%%solution
def days_until_warmer(t):
    ans = [0] * len(t)
    stack = []
    for i, x in enumerate(t):
        while stack and t[stack[-1]] < x:
            j = stack.pop()
            ans[j] = i - j
        stack.append(i)
    return ans
%%check
class _L(list):
    n = 0
    def __getitem__(self, i):
        r = list.__getitem__(self, i)
        self.n += len(r) if isinstance(i, slice) else 1
        return r
    def __iter__(self):
        for x in list.__iter__(self):
            self.n += 1
            yield x
assert days_until_warmer([20, 21, 19, 18, 22]) == [1, 3, 2, 1, 0]
assert days_until_warmer([5, 5, 6]) == [2, 1, 0], "Такая же температура — ещё не теплее"
assert days_until_warmer([]) == [], "Пустой список"
d = _L(range(500, 0, -1))
assert days_until_warmer(d) == [0] * 500
assert d.n <= 2600, f"{d.n} обращений на 500 дней — перебор всех пар слишком долог"
%%hint В стеке — индексы дней, которые ещё ждут тепла.
%%hint Стало теплее — сними из стека всех, кто холоднее, и запиши разность индексов.
== linked_list | Связный список
Узел хранит значение и ссылку на следующий. Вставка и удаление рядом с известным узлом — `O(1)`, доступ по номеру — `O(n)`.

```
class Node:
    def __init__(self, value, next=None):
        self.value, self.next = value, next
```

Приёмы:

- **три ссылки** — разворот: `prev`, `cur`, `next`;
- **фиктивная голова** — не нужно отдельно обрабатывать удаление первого узла;
- **быстрый и медленный** — один шагает по 2, другой по 1: находят середину и цикл.

На практике в Python хватает `list` и `deque`, но связные узлы внутри LRU-кеша, планировщиков и файловых систем живут повсюду.
? Быстрый указатель шагает по 2, медленный по 1. Что значит их встреча?
(*) В списке есть цикл
( ) Список отсортирован
( ) Длина списка чётная
! Без цикла быстрый дошёл бы до конца и не встретил бы медленного.
>> Развернуть список | 25
`reverse(head)` разворачивает связный список, переставляя ссылки, и возвращает новую голову. Новые узлы не создавай.
%%start
class Node:
    def __init__(self, value, next=None):
        self.value, self.next = value, next

def reverse(head):
    ...
%%solution
class Node:
    def __init__(self, value, next=None):
        self.value, self.next = value, next

def reverse(head):
    prev = None
    while head:
        nxt = head.next
        head.next = prev
        prev, head = head, nxt
    return prev
%%check
nodes = [Node(i) for i in range(4)]
for a, b in zip(nodes, nodes[1:]): a.next = b
h, got = reverse(nodes[0]), []
while h and len(got) < 10:
    got.append(h); h = h.next
assert [n.value for n in got] == [3, 2, 1, 0], "0→1→2→3 должно стать 3→2→1→0"
assert all(any(n is m for m in nodes) for n in got), "Переставляй ссылки, а не создавай узлы"
assert reverse(None) is None, "Пустой список"
one = Node(1)
assert reverse(one) is one and one.next is None, "Один узел остаётся на месте"
%%hint Запомни head.next, прежде чем перезаписать ссылку.
%%hint В конце новая голова — prev.
>> LRU-кеш | 35
`LRU(size)`: `get(key)` возвращает значение или `None`, `put(key, value)` сохраняет. При переполнении вытесняется тот, к кому дольше всего не обращались (и `get`, и `put` считаются обращением).
%%start
class LRU:
    ...
%%solution
from collections import OrderedDict

class LRU:
    def __init__(self, size):
        self.size = size
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.size:
            self.data.popitem(last=False)
%%check
c = LRU(2)
c.put("a", 1); c.put("b", 2)
assert c.get("a") == 1, "a на месте"
c.put("c", 3)
assert c.get("b") is None, "Вытеснить нужно b: к a обращались позже"
assert c.get("a") == 1 and c.get("c") == 3, "a и c остаются"
c.put("a", 10); c.put("d", 4)
assert c.get("a") == 10 and c.get("c") is None, "Обновление значения — тоже обращение"
z = LRU(1); z.put("x", 0)
assert z.get("x") == 0, "Значение 0 — не «нет ключа»"
z.put("x", 5); z.put("x", 6)
assert z.get("x") == 6, "Повторный put не должен вытеснять сам себя"
%%hint OrderedDict помнит порядок и умеет move_to_end.
%%hint popitem(last=False) убирает самый старый.
=== Модуль 3. Сортировка
== simple_sorts | Простые сортировки и устойчивость
**Вставками**: берём очередной элемент и двигаем влево, пока он меньше соседа. `O(n²)`, но на почти готовом массиве — почти `O(n)`. Поэтому быстрые сортировки переходят на неё для коротких кусков.

```
for i in range(1, len(a)):
    x, j = a[i], i
    while j > 0 and a[j - 1] > x:
        a[j] = a[j - 1]; j -= 1
    a[j] = x
```

**Устойчивая** сортировка сохраняет порядок равных. Благодаря этому можно сортировать по двум признакам: сначала по второму, потом по первому.

В работе пользуйся встроенной: `sorted(a, key=…)` — Timsort, `O(n log n)`, устойчива. Свою пишут, чтобы понять идею или когда данные особые.

```
sorted(crew, key=lambda c: (-c.age, c.name))   # возраст по убыванию, имя по возрастанию
```
? На каких данных сортировка вставками быстрее всего?
( ) Отсортированных наоборот
(*) Почти отсортированных
( ) Случайных
! Каждый элемент сдвигается на один-два места.
? Что сохраняет устойчивая сортировка?
(*) Порядок элементов с равными ключами
( ) Исходный список без изменений
( ) Память O(1)
! sorted в Python устойчива — на это можно опираться.
>> Вставками | 25
Напиши `insertion_sort(a)`: сортирует список **на месте** и возвращает его же. На уже отсортированном списке — один проход.
%%start
def insertion_sort(a):
    ...
%%solution
def insertion_sort(a):
    for i in range(1, len(a)):
        x, j = a[i], i
        while j > 0 and a[j - 1] > x:
            a[j] = a[j - 1]
            j -= 1
        a[j] = x
    return a
%%check
class _L(list):
    n = 0
    def __getitem__(self, i):
        self.n += 1
        return list.__getitem__(self, i)
    def __setitem__(self, i, v):
        self.n += 1
        list.__setitem__(self, i, v)
for src in ([3, 1, 2], [], [1], [5, 5, 1], [9, 8, 7, 6, 5], [-1, 3, -7]):
    a = list(src)
    r = insertion_sort(a)
    assert r is a, "Сортируй тот же список и верни его"
    assert a == sorted(src), f"{src} → {sorted(src)}, получилось {a}"
d = _L(range(300)); insertion_sort(d)
assert d.n <= 1600, f"На готовом списке {d.n} обращений — остановись, как только сосед не больше"
%%forbid \.sort\(|sorted\(|min\( :: Напиши сортировку сам
%%hint Сохрани a[i] в x и сдвигай соседей вправо, пока они больше.
%%hint Условие цикла: j > 0 and a[j - 1] > x.
>> Рейтинг | 15
`rank(crew)` сортирует пары `(имя, очки)`: больше очков — выше, при равенстве — имя по алфавиту. Верни список имён.
%%start
def rank(crew):
    ...
%%solution
def rank(crew):
    return [name for name, _score in sorted(crew, key=lambda c: (-c[1], c[0]))]
%%check
src = [("Чен", 5), ("Ада", 7), ("Боб", 5)]
assert rank(src) == ["Ада", "Боб", "Чен"], "Ада 7, затем Боб и Чен по алфавиту"
assert src[0] == ("Чен", 5), "Исходный список не меняй"
%%hint Ключ из двух частей: (-очки, имя).
%%hint sorted не меняет исходный список, .sort() — меняет.
== merge_sort | Сортировка слиянием
Приём **«разделяй и властвуй»**: разделили пополам, отсортировали половины, слили.

```
def merge_sort(a):
    if len(a) <= 1: return a
    mid = len(a) // 2
    return merge(merge_sort(a[:mid]), merge_sort(a[mid:]))
```

Слияние двух готовых списков — один проход двумя указателями. Уровней `log n`, на каждом `n` работы: всего `O(n log n)` **всегда**, даже в худшем случае. Цена — `O(n)` памяти. Устойчива, если при равенстве брать из левой половины.

Слияние полезно и само: объединить отсортированные файлы, которые не помещаются в память, — `heapq.merge`.
?= Сколько уровней деления у массива из 16 элементов?
= 4
! 16 → 8 → 4 → 2 → 1: четыре деления, log₂16.
>> Слияние | 20
`merge(a, b)` объединяет два отсортированных списка в один отсортированный за один проход, без сортировки. При равенстве первым идёт элемент из `a`.
%%start
def merge(a, b):
    ...
%%solution
def merge(a, b):
    out = []
    i = j = 0
    while i < len(a) and j < len(b):
        if b[j] < a[i]:
            out.append(b[j])
            j += 1
        else:
            out.append(a[i])
            i += 1
    return out + a[i:] + b[j:]
%%check
assert merge([1, 4], [2, 3, 9]) == [1, 2, 3, 4, 9]
assert merge([], [1]) == [1] and merge([1], []) == [1] and merge([], []) == [], "Пустые списки"
r = merge([1, 2], [1.0, 2.0])
assert [type(x) for x in r] == [int, float, int, float], "При равенстве первым — элемент из a, иначе сортировка не устойчива"
%%forbid sort|heapq :: Нужен один проход, а не сортировка
%%hint Два индекса, каждый шаг — меньший в результат.
%%hint В конце допиши остаток того списка, который не кончился.
>> Число беспорядков | 35
Беспорядок — пара, где больший стоит **раньше** меньшего. `inversions(a)` считает их за `O(n log n)`: при слиянии, когда берёшь из правой половины, все оставшиеся в левой образуют с ним беспорядок.
%%start
def inversions(a):
    count = 0
    for i in range(len(a)):
        for j in range(i + 1, len(a)):
            if a[i] > a[j]:
                count += 1
    return count
%%solution
def inversions(a):
    def sort(xs):
        if len(xs) <= 1:
            return xs, 0
        mid = len(xs) // 2
        left, n1 = sort(xs[:mid])
        right, n2 = sort(xs[mid:])
        out, i, j, n = [], 0, 0, n1 + n2
        while i < len(left) and j < len(right):
            if right[j] < left[i]:
                out.append(right[j])
                j += 1
                n += len(left) - i
            else:
                out.append(left[i])
                i += 1
        return out + left[i:] + right[j:], n

    return sort(list(a))[1]
%%check
class _C:
    n = 0
    def __init__(self, v): self.v = v
    def __lt__(self, o): _C.n += 1; return self.v < o.v
    def __gt__(self, o): _C.n += 1; return self.v > o.v
    def __le__(self, o): _C.n += 1; return self.v <= o.v
    def __ge__(self, o): _C.n += 1; return self.v >= o.v
assert inversions([2, 4, 1, 3, 5]) == 3, "Пары: (2,1), (4,1), (4,3)"
assert inversions([]) == 0 and inversions([1, 2, 3]) == 0 and inversions([1, 1]) == 0, "Равные — не беспорядок"
assert inversions([5, 4, 3, 2, 1]) == 10, "Обратный порядок: 5·4/2 = 10"
src = [3, 1, 2]; inversions(src)
assert src == [3, 1, 2], "Исходный список не меняй"
assert inversions([_C(i) for i in range(400, 0, -1)]) == 79800
assert _C.n <= 9000, f"{_C.n} сравнений на 400 элементов — это перебор пар"
%%hint Функция сортировки возвращает пару: (отсортированный список, число беспорядков).
%%hint Взяли из правой: прибавь len(left) - i.
== quick_sort | Быстрая сортировка и выбор
**Quicksort**: выбираем опорный элемент, меньшие — влево, большие — вправо, повторяем для частей.

- в среднем `O(n log n)`, на месте, быстрая на практике;
- худший случай `O(n²)` — если опорный каждый раз крайний (готовый массив и «всегда первый»);
- поэтому опорный берут **случайно**; не устойчива.

Разбиение на три части — меньше, равно, больше — спасает от множества повторов.

**Quickselect** ищет `k`-й по величине, не сортируя всё: после разбиения идём только в **одну** часть. В среднем `O(n)`: n + n/2 + n/4 + … ≈ 2n.

Маленькое `k` удобно брать кучей: `heapq.nsmallest(k, a)`.
? Когда quicksort вырождается в O(n²)?
( ) Когда элементов много
( ) Когда числа отрицательные
(*) Когда опорный элемент всё время оказывается крайним
! Части получаются размером 0 и n − 1, уровней становится n.
>> Быстрая сортировка | 25
`quick_sort(a)` возвращает новый отсортированный список. Раздели на меньшие, равные и большие. Готовый список и список из одинаковых чисел не должны быть проблемой.
%%start
def quick_sort(a):
    ...
%%solution
import random

def quick_sort(a):
    if len(a) <= 1:
        return list(a)
    pivot = random.choice(a)
    less = [x for x in a if x < pivot]
    same = [x for x in a if x == pivot]
    more = [x for x in a if x > pivot]
    return quick_sort(less) + same + quick_sort(more)
%%check
import random as _r
src = [_r.randint(-50, 50) for _ in range(300)]
copy = list(src)
assert quick_sort(src) == sorted(src), "Список отсортирован неверно"
assert src == copy, "Исходный список не меняй"
assert quick_sort([]) == [] and quick_sort([1]) == [1], "Пустой и из одного элемента"
for d, name in ((list(range(3000)), "готовом списке"), ([7] * 3000, "одинаковых числах")):
    try:
        assert quick_sort(d) == d
    except RecursionError:
        raise AssertionError(f"На {name} рекурсия слишком глубока: бери случайный опорный и отделяй равные")
%%forbid \.sort\(|sorted\( :: Напиши сортировку сам
%%hint Опорный — random.choice(a).
%%hint Равные опорному в рекурсию не отправляй.
>> k-й по величине | 30
`kth_smallest(a, k)` — `k`-е по возрастанию число (`k` с единицы) без полной сортировки. После разбиения продолжай только в нужной части.
%%start
def kth_smallest(a, k):
    ...
%%solution
import random

def kth_smallest(a, k):
    while True:
        pivot = random.choice(a)
        less = [x for x in a if x < pivot]
        same = [x for x in a if x == pivot]
        if k <= len(less):
            a = less
        elif k <= len(less) + len(same):
            return pivot
        else:
            k -= len(less) + len(same)
            a = [x for x in a if x > pivot]
%%check
import random as _r
assert kth_smallest([7, 1, 5, 3], 1) == 1 and kth_smallest([7, 1, 5, 3], 4) == 7, "Первый — минимум, последний — максимум"
assert kth_smallest([2, 2, 1, 2], 3) == 2, "Повторы считаются отдельно"
for _ in range(30):
    d = [_r.randint(0, 40) for _ in range(60)]
    k = _r.randint(1, 60)
    assert kth_smallest(list(d), k) == sorted(d)[k - 1], f"k = {k}: неверный ответ"
%%forbid \.sort\(|sorted\(|heapq :: Без сортировки: выбирай нужную часть
%%hint Если k не больше числа меньших — ответ среди них.
%%hint Идёшь вправо — вычти из k размер отброшенных частей.
== counting | Сортировки без сравнений
Сравнениями быстрее `O(n log n)` не отсортировать — это доказано. Но если о данных что-то известно, можно не сравнивать.

- **Подсчётом** — небольшие целые: посчитали, сколько каких, и выписали. `O(n + k)`, где `k` — размах значений.
- **Поразрядная** (radix) — сортируем по единицам, десяткам, сотням устойчивой сортировкой.
- **Блочная** (bucket) — раскидали по корзинам, каждую отсортировали.

Если значения до миллиарда, а чисел десять, подсчёт бессмыслен: массив счётчиков больше данных.
? Чисел 100, значения до миллиарда. Подойдёт сортировка подсчётом?
(*) Нет, понадобится миллиард счётчиков
( ) Да, это O(n)
! Сложность O(n + k), и здесь k огромно.
>> Подсчётом | 20
`counting_sort(a, top)` сортирует целые числа от 0 до `top` включительно и возвращает новый список. Без сравнений элементов.
%%start
def counting_sort(a, top):
    ...
%%solution
def counting_sort(a, top):
    count = [0] * (top + 1)
    for x in a:
        count[x] += 1
    out = []
    for value, n in enumerate(count):
        out.extend([value] * n)
    return out
%%check
assert counting_sort([3, 0, 2, 3, 1], 3) == [0, 1, 2, 3, 3], "[3, 0, 2, 3, 1] → [0, 1, 2, 3, 3]"
assert counting_sort([], 5) == [], "Пустой список"
assert counting_sort([5, 5], 5) == [5, 5], "Значение top тоже допустимо"
%%forbid \.sort\(|sorted\( :: Посчитай, сколько раз встретилось каждое число
%%hint Счётчиков нужно top + 1: от 0 до top.
%%hint [value] * n повторит число n раз.
=== Модуль 4. Деревья и кучи
== trees | Двоичные деревья
Узел имеет левого и правого ребёнка. Почти все задачи решаются рекурсией: ответ для узла складывается из ответов для детей.

```
def height(t):
    if t is None: return 0
    return 1 + max(height(t.left), height(t.right))
```

Обходы в глубину:

- **прямой** (узел, левый, правый) — копирование;
- **симметричный** (левый, узел, правый) — по порядку в дереве поиска;
- **обратный** (левый, правый, узел) — удаление, подсчёт размеров.

**По уровням** — в ширину, с очередью.

**Дерево поиска** (BST): слева меньше, справа больше. Поиск, вставка, удаление — `O(высота)`. Высота `log n`, если дерево сбалансировано, и `n`, если вставлять готовый порядок. Поэтому в библиотеках — самобалансирующиеся: красно-чёрные, AVL; в базах данных — B-деревья.
? Какой обход дерева поиска даёт числа по возрастанию?
( ) Прямой
(*) Симметричный
( ) По уровням
! Сначала всё меньшее слева, затем узел, затем большее справа.
? Во что превратится дерево поиска, если вставлять 1, 2, 3, 4, 5?
(*) В цепочку высотой 5
( ) В сбалансированное дерево
( ) В кучу
! Каждое число больше предыдущего и уходит вправо — поиск станет O(n).
>> Обход по уровням | 25
`levels(root)` возвращает список уровней сверху вниз, слева направо. Для пустого дерева — `[]`.
%%start
class Node:
    def __init__(self, value, left=None, right=None):
        self.value, self.left, self.right = value, left, right

def levels(root):
    ...
%%solution
class Node:
    def __init__(self, value, left=None, right=None):
        self.value, self.left, self.right = value, left, right

def levels(root):
    out = []
    level = [root] if root else []
    while level:
        out.append([n.value for n in level])
        level = [c for n in level for c in (n.left, n.right) if c]
    return out
%%check
t = Node(1, Node(2, None, Node(4)), Node(3, Node(5)))
assert levels(t) == [[1], [2, 3], [4, 5]], "Ожидается [[1], [2, 3], [4, 5]]"
assert levels(None) == [], "Пустое дерево — []"
assert levels(Node(0)) == [[0]], "Один узел, значение 0"
%%hint Держи список узлов текущего уровня.
%%hint Следующий уровень — все непустые дети текущего.
>> Проверка дерева поиска | 30
`is_bst(root)` отвечает, верно ли, что для **каждого** узла всё левое поддерево строго меньше, а всё правое строго больше.
%%start
class Node:
    def __init__(self, value, left=None, right=None):
        self.value, self.left, self.right = value, left, right

def is_bst(t):
    if t is None:
        return True
    if t.left and t.left.value >= t.value:
        return False
    if t.right and t.right.value <= t.value:
        return False
    return is_bst(t.left) and is_bst(t.right)
%%solution
class Node:
    def __init__(self, value, left=None, right=None):
        self.value, self.left, self.right = value, left, right

def is_bst(t, low=float("-inf"), high=float("inf")):
    if t is None:
        return True
    if not low < t.value < high:
        return False
    return is_bst(t.left, low, t.value) and is_bst(t.right, t.value, high)
%%check
assert is_bst(None) is True and is_bst(Node(1)) is True, "Пустое дерево и один узел — верно"
assert is_bst(Node(5, Node(3, Node(1), Node(4)), Node(8))) is True, "Это правильное дерево"
assert is_bst(Node(5, Node(3), Node(8, Node(4)))) is False, "4 лежит в правом поддереве пятёрки — нарушение, хотя с родителем 8 всё в порядке"
assert is_bst(Node(5, Node(5))) is False, "Равные не допускаются"
%%hint Сравнения с родителем мало: у узла есть нижняя и верхняя границы от всех предков.
%%hint Влево передай верхнюю границу t.value, вправо — нижнюю.
== heaps | Куча и очередь с приоритетом
**Куча** — дерево, где родитель не больше детей. Наверху всегда минимум. Хранится прямо в списке: дети узла `i` — `2i + 1` и `2i + 2`.

```
import heapq
h = []
heapq.heappush(h, 5)          # O(log n)
heapq.heappop(h)              # минимум, O(log n)
h[0]                          # посмотреть минимум, O(1)
heapq.heapify(список)         # O(n)
```

- максимум: кладём числа со знаком минус;
- с приоритетом: кортежи `(приоритет, номер, задача)`. Номер нужен, чтобы при равенстве не сравнивать задачи.

**Топ-k**: держим кучу из `k` лучших. Для `k` **наибольших** нужна куча **минимумов**: наверху самый слабый из лучших, его и вытесняем. `O(n log k)` и память `O(k)` — годится для бесконечного потока.
? Нужны 10 самых больших из миллиарда чисел потока. Что держать в памяти?
( ) Все числа
(*) Кучу минимумов из 10 элементов
( ) Кучу максимумов из 10 элементов
! Наверху самый маленький из лучших: новое число сравнивают именно с ним.
>> Топ-k потока | 25
`top_k(stream, k)` возвращает `k` наибольших чисел по убыванию. Поток может быть генератором: в памяти держи не больше `k` чисел.
%%start
def top_k(stream, k):
    return sorted(stream, reverse=True)[:k]
%%solution
import heapq

def top_k(stream, k):
    heap = []
    for x in stream:
        if len(heap) < k:
            heapq.heappush(heap, x)
        elif heap and x > heap[0]:
            heapq.heapreplace(heap, x)
    return sorted(heap, reverse=True)
%%check
assert top_k(iter([5, 1, 9, 3, 7]), 3) == [9, 7, 5], "Три наибольших: 9, 7, 5"
assert top_k([1, 2], 5) == [2, 1], "Чисел меньше k — верни все"
assert top_k([4, 4, 4], 2) == [4, 4], "Повторы считаются"
assert top_k([1, 2], 0) == [], "k = 0 — пусто"
%%require heap :: Держи кучу из k элементов, а не весь поток
%%forbid (sorted|list)\(\s*stream :: Весь поток в память класть нельзя
%%hint Пока в куче меньше k — клади; дальше сравнивай с heap[0].
%%hint heapq.heapreplace(heap, x) убирает минимум и кладёт x.
>> Планировщик задач | 30
`Scheduler`: `add(priority, task)` и `next()`. Первой выходит задача с **большим** приоритетом, при равенстве — добавленная раньше. Пусто — `None`. Задачи — словари, сравнивать их нельзя.
%%start
class Scheduler:
    ...
%%solution
import heapq
from itertools import count

class Scheduler:
    def __init__(self):
        self.heap = []
        self.order = count()

    def add(self, priority, task):
        heapq.heappush(self.heap, (-priority, next(self.order), task))

    def next(self):
        return heapq.heappop(self.heap)[2] if self.heap else None
%%check
s = Scheduler()
assert s.next() is None, "Пусто — None"
a, b, c = {"n": "a"}, {"n": "b"}, {"n": "c"}
s.add(1, a); s.add(5, b); s.add(5, c)
assert [s.next(), s.next(), s.next(), s.next()] == [b, c, a, None], "Порядок: b, c (равный приоритет, но позже), a"
s.add(0, a); s.add(9, b)
assert s.next() is b, "Добавлять можно и после извлечения"
%%hint Клади кортеж (-priority, порядковый номер, task).
%%hint Номер различает равные приоритеты — до сравнения словарей дело не дойдёт.
== trie | Префиксное дерево
**Trie** хранит слова по буквам: общий префикс — общий путь. Поиск слова — `O(длина слова)` и не зависит от размера словаря.

```
root = {}
for word in words:
    node = root
    for ch in word:
        node = node.setdefault(ch, {})
    node["$"] = True            # здесь кончается слово
```

Метка конца обязательна: иначе `«кот»` не отличить от начала `«котёл»`.

Применение: подсказки при вводе, проверка орфографии, маршруты по IP-адресам. Хеш-множество тоже находит слово за `O(длина)`, но не умеет отвечать «какие слова начинаются на…».
? Что умеет trie, чего не умеет множество слов?
( ) Проверять, есть ли слово
( ) Хранить слова без повторов
(*) Быстро находить все слова с данным началом
! Дошли до узла префикса — дальше всё поддерево подходит.
>> Подсказки ввода | 35
`Trie`: `add(word)`, `has(word)` — есть ли **целое** слово, `starts(prefix)` — все слова с этим началом по алфавиту.
%%start
class Trie:
    ...
%%solution
class Trie:
    def __init__(self):
        self.root = {}

    def add(self, word):
        node = self.root
        for ch in word:
            node = node.setdefault(ch, {})
        node["$"] = True

    def _find(self, prefix):
        node = self.root
        for ch in prefix:
            if ch not in node:
                return None
            node = node[ch]
        return node

    def has(self, word):
        node = self._find(word)
        return node is not None and "$" in node

    def starts(self, prefix):
        out = []

        def walk(node, text):
            for ch, child in node.items():
                if ch == "$":
                    out.append(text)
                else:
                    walk(child, text + ch)
        node = self._find(prefix)
        if node is not None:
            walk(node, prefix)
        return sorted(out)
%%check
t = Trie()
for w in ("кот", "котёл", "код", "дом"): t.add(w)
assert t.has("кот") is True and t.has("ко") is False, "«ко» — только начало, а не слово"
assert t.has("коты") is False and t.has("") is False, "Таких слов нет"
assert t.starts("ко") == ["код", "кот", "котёл"], "Слова на «ко» по алфавиту"
assert t.starts("кот") == ["кот", "котёл"], "Само слово тоже подходит"
assert t.starts("я") == [], "Нет таких слов — []"
t.add("кот")
assert t.starts("кот") == ["кот", "котёл"], "Повторное добавление не даёт дубликатов"
assert len(t.starts("")) == 4, "Пустое начало — все слова"
%%hint Узел — словарь буква → узел и метка конца слова.
%%hint starts: дойди до узла префикса и собери всё ниже рекурсией.
=== Модуль 5. Графы
== graph_bfs | Графы и обход в ширину
Граф — вершины и связи: города и дороги, люди и дружба, страницы и ссылки. Удобное представление — **список смежности**:

```
g = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
```

**Обход в ширину** (BFS) идёт волнами: сначала соседи, затем соседи соседей. Поэтому первый раз попав в вершину, мы нашли **кратчайший** путь по числу рёбер.

```
dist = {start: 0}
queue = deque([start])
while queue:
    v = queue.popleft()
    for u in g[v]:
        if u not in dist:            # помечаем при добавлении
            dist[u] = dist[v] + 1
            queue.append(u)
```

Помечать вершину надо **когда кладёшь** в очередь, иначе она попадёт туда много раз. Сложность — `O(V + E)`.

Лабиринт — тоже граф: клетки и их соседи. Хранить рёбра отдельно не нужно, их вычисляют.
? Почему BFS находит кратчайший путь?
( ) Он перебирает все пути
( ) Он идёт сначала вглубь
(*) Вершины посещаются по возрастанию расстояния
! Это верно, пока все рёбра одинаковой длины; для разных нужен Дейкстра.
>> Выход из лабиринта | 35
`shortest(maze)` — длина кратчайшего пути от `S` до `E` по клеткам вверх, вниз, влево, вправо. `#` — стена. Пути нет — `-1`. Лабиринт — список строк.
%%start
def shortest(maze):
    ...
%%solution
from collections import deque

def shortest(maze):
    start = next((r, row.index("S")) for r, row in enumerate(maze) if "S" in row)
    dist = {start: 0}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        if maze[r][c] == "E":
            return dist[r, c]
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if (0 <= nr < len(maze) and 0 <= nc < len(maze[nr])
                    and maze[nr][nc] != "#" and (nr, nc) not in dist):
                dist[nr, nc] = dist[r, c] + 1
                queue.append((nr, nc))
    return -1
%%check
assert shortest(["S.E"]) == 2, "S.E — два шага"
assert shortest(["S#E"]) == -1, "Стена — пути нет"
assert shortest(["S.#", ".#E", "..."]) == 5, "Обход вниз и вправо: 5 шагов"
assert shortest(["..E", ".#.", "S.."]) == 4, "Два пути по 4 шага"
assert shortest(["#E", "S."]) == 2, "Не выходи за край: индекс -1 в Python — это последний элемент"
assert shortest(["S" + "." * 40] + ["." * 41] * 39 + ["." * 40 + "E"]) == 80, "Большое поле 41 × 41"
%%hint Очередь клеток и словарь расстояний.
%%hint Проверяй границы: 0 <= nr < len(maze).
== graph_dfs | Обход в глубину и порядок зависимостей
**DFS** идёт вглубь до упора и возвращается. Рекурсия или свой стек.

Что им решают:

- **связные части**: сколько островов, есть ли путь;
- **циклы** в ориентированном графе: встретили вершину, которая ещё «в работе»;
- **топологическая сортировка**: порядок, где каждая зависимость идёт раньше. Так работают сборщики, менеджеры пакетов, порядок изучения тем.

Три цвета вершин:

```
белая  — не были
серая  — зашли, но не вышли (в текущем пути)
чёрная — закончили
```

Ребро в **серую** вершину — цикл.

Другой способ — **алгоритм Кана**: берём вершины без входящих рёбер, убираем их, повторяем. Остались вершины — есть цикл.
? Ребро ведёт в уже законченную (чёрную) вершину. Это цикл?
( ) Да
(*) Нет
! Просто второй путь к ней. Цикл — только ребро в серую.
>> Острова | 25
`islands(grid)` считает острова в списке строк: `1` — суша, `0` — вода. Клетки соединяются по сторонам, но не по углам.
%%start
def islands(grid):
    ...
%%solution
def islands(grid):
    land = {(r, c) for r, row in enumerate(grid) for c, x in enumerate(row) if x == "1"}
    count = 0
    while land:
        count += 1
        stack = [land.pop()]
        while stack:
            r, c = stack.pop()
            for near in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if near in land:
                    land.remove(near)
                    stack.append(near)
    return count
%%check
assert islands(["110", "010", "001"]) == 2, "Угол не соединяет: два острова"
assert islands(["000"]) == 0 and islands([]) == 0, "Нет суши — 0"
assert islands(["101", "111"]) == 1, "Подкова — один остров"
assert islands(["1" * 60] * 60) == 1, "Большой остров: рекурсия может не выдержать — возьми свой стек"
src = ["11", "11"]; islands(src)
assert src == ["11", "11"], "Карту не меняй"
%%hint Нашёл сушу — обойди весь остров и пометь клетки.
%%hint Множество клеток суши удобно «съедать» по мере обхода.
>> Порядок сборки | 35
`build_order(deps)`: словарь «модуль → от чего зависит». Верни список, где зависимости идут раньше. Если есть цикл — `ValueError`. Модуль может встретиться только среди зависимостей.
%%start
def build_order(deps):
    ...
%%solution
def build_order(deps):
    order, state = [], {}

    def visit(v):
        if state.get(v) == "done":
            return
        if state.get(v) == "open":
            raise ValueError(f"цикл через {v}")
        state[v] = "open"
        for d in deps.get(v, ()):
            visit(d)
        state[v] = "done"
        order.append(v)

    for v in deps:
        visit(v)
    return order
%%check
def _ok(deps):
    o = build_order(deps)
    every = set(deps) | {d for ds in deps.values() for d in ds}
    assert sorted(o) == sorted(every), f"Каждый модуль — ровно один раз, получено {o}"
    for v, ds in deps.items():
        for d in ds:
            assert o.index(d) < o.index(v), f"{d} нужен раньше {v}, получено {o}"
_ok({"app": ["ui", "db"], "ui": ["core"], "db": ["core"], "core": []})
_ok({"a": ["b"]})
_ok({})
for bad in ({"a": ["b"], "b": ["a"]}, {"x": ["x"]}, {"s": ["a"], "a": ["b"], "b": ["c"], "c": ["a"]}):
    try:
        build_order(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"{bad}: цикл, нужен ValueError")
%%hint Сначала зайди во все зависимости, потом добавь сам модуль.
%%hint Встретил модуль, который ещё не закончен, — это цикл.
== dijkstra | Кратчайшие пути: Дейкстра
Когда у рёбер разная длина, первой надо брать вершину с **наименьшим известным расстоянием**. Этим занимается куча.

```
dist = {start: 0}
heap = [(0, start)]
while heap:
    d, v = heappop(heap)
    if d > dist[v]: continue          # устаревшая запись
    for u, w in g[v]:
        if d + w < dist.get(u, inf):
            dist[u] = d + w
            heappush(heap, (dist[u], u))
```

`O(E log V)`. Старые записи из кучи не удаляют, а пропускают при извлечении.

Работает только с **неотрицательными** рёбрами. Для отрицательных — Беллман — Форд, `O(V·E)`; для всех пар на малом графе — Флойд — Уоршелл, `O(V³)`. Если есть карта и цель, ускоряет A*: к расстоянию прибавляют оценку остатка.

Чтобы вернуть сам путь, запоминают, **откуда** пришли: `prev[u] = v`.
? Почему Дейкстра не работает с отрицательными рёбрами?
( ) Куча не хранит отрицательные числа
(*) Он считает расстояние окончательным, а позже его можно уменьшить
( ) Сумма станет нулевой
! Извлечённую вершину больше не пересматривают.
>> Маршрут между станциями | 40
`route(graph, start, goal)`: `graph` — словарь «станция → {сосед: длина}». Верни пару `(длина, [станции пути])` или `None`, если пути нет.
%%start
def route(graph, start, goal):
    ...
%%solution
import heapq

def route(graph, start, goal):
    dist = {start: 0}
    prev = {}
    heap = [(0, start)]
    while heap:
        d, v = heapq.heappop(heap)
        if v == goal:
            path = [v]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return d, path[::-1]
        if d > dist[v]:
            continue
        for u, w in graph.get(v, {}).items():
            if u not in dist or d + w < dist[u]:
                dist[u] = d + w
                prev[u] = v
                heapq.heappush(heap, (d + w, u))
    return None
%%check
g = {"A": {"B": 7, "C": 2}, "C": {"B": 3, "D": 9}, "B": {"D": 1}, "D": {}}
assert route(g, "A", "D") == (6, ["A", "C", "B", "D"]), "A→C→B→D: 2 + 3 + 1 = 6, хотя рёбер больше"
assert route(g, "D", "A") is None, "Из D дорог нет"
assert route(g, "A", "A") == (0, ["A"]), "Путь в себя — длина 0"
n = 18
ladder = {}
for i in range(n):
    ladder[f"s{i:02}"] = {f"a{i:02}": 1, f"b{i:02}": 1}
    ladder[f"a{i:02}"] = {f"s{i + 1:02}": 1}
    ladder[f"b{i:02}"] = {f"s{i + 1:02}": 1}
ladder[f"s{n:02}"] = {}
assert route(ladder, "s00", f"s{n:02}")[0] == 2 * n, "Перебор всех путей здесь не успеет: их больше 200 тысяч"
%%hint В куче — пары (расстояние, станция).
%%hint Запоминай prev[u] = v и восстанови путь с конца.
== union_find | Система непересекающихся множеств
**Union-Find** (DSU) отвечает «в одной ли группе?» и объединяет группы почти за `O(1)`.

```
parent = {}
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]     # сжатие пути
        x = parent[x]
    return x
def union(a, b):
    parent[find(a)] = find(b)
```

У каждой группы есть представитель — корень. Два ускорения: **сжатие пути** и присоединение меньшей группы к большей.

Главное применение — **алгоритм Краскала**: самая дешёвая сеть, соединяющая всех (минимальное остовное дерево). Сортируем рёбра по цене и берём ребро, если оно соединяет **разные** группы.

Группы только сливаются; разделять DSU не умеет.
?= Сколько рёбер в остовном дереве графа из 8 вершин?
= 7
! Всегда на одно меньше, чем вершин: каждое ребро объединяет две группы.
>> Дешёвая сеть | 40
`min_network(nodes, cables)`: `cables` — тройки `(цена, a, b)`. Верни наименьшую общую цену, чтобы соединить все станции, или `None`, если это невозможно.
%%start
def min_network(nodes, cables):
    ...
%%solution
def min_network(nodes, cables):
    parent = {n: n for n in nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total, groups = 0, len(parent)
    for price, a, b in sorted(cables):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            total += price
            groups -= 1
    return total if groups <= 1 else None
%%check
c = [(4, "A", "B"), (1, "B", "C"), (3, "A", "C"), (7, "C", "D"), (9, "B", "D")]
assert min_network("ABCD", c) == 11, "1 + 3 + 7 = 11"
assert min_network("ABCDE", c) is None, "Станцию E не соединить"
assert min_network("A", []) == 0, "Одна станция — уже сеть"
assert min_network("ABCD", [(1, "A", "B"), (1, "C", "D"), (5, "B", "C"), (1, "A", "B")]) == 7, "Повторный кабель не нужен"
%%hint Сортируй кабели по цене и бери, если концы в разных группах.
%%hint Считай группы: каждое объединение уменьшает их на одну.
=== Модуль 6. Методы
== backtracking | Перебор с возвратом
Собираем решение по шагам. Зашли в тупик — **отменяем последний шаг** и пробуем другой.

```
def go(partial):
    if готово: out.append(partial[:]); return      # копия!
    for вариант in варианты:
        if подходит:
            partial.append(вариант)     # сделать
            go(partial)
            partial.pop()               # отменить
```

- сохранять нужно **копию**: сам список дальше изменится;
- **отсечение** — главное ускорение: не заходи туда, где решения точно нет;
- всего вариантов: подмножеств `2ⁿ`, перестановок `n!`.

Готовое в Python: `itertools.permutations`, `combinations`, `product`.
? Зачем в out кладут partial[:], а не partial?
(*) Список продолжит меняться, и все ответы стали бы одинаковыми
( ) Так быстрее
( ) Иначе будет ошибка типа
! partial — один и тот же объект на весь перебор.
>> Наборы с суммой | 30
`combos(nums, target)` — все наборы из **разных** положительных чисел `nums` с суммой `target`; каждое число можно брать много раз. Числа в наборе по возрастанию, порядок наборов любой. `[2, 3, 7]`, 7 → `[2, 2, 3]` и `[7]`.
%%start
def combos(nums, target):
    ...
%%solution
def combos(nums, target):
    nums = sorted(nums)
    out = []

    def go(start, left, part):
        if left == 0:
            out.append(part[:])
            return
        for i in range(start, len(nums)):
            if nums[i] > left:
                break
            part.append(nums[i])
            go(i, left - nums[i], part)
            part.pop()

    go(0, target, [])
    return out
%%check
assert sorted(combos([2, 3, 7], 7)) == [[2, 2, 3], [7]], "[2, 2, 3] и [7]"
assert sorted(combos([5, 2, 3], 8)) == [[2, 2, 2, 2], [2, 3, 3], [3, 5]], "Каждый набор — один раз, числа по возрастанию"
assert combos([4], 7) == [], "Набрать нельзя — []"
assert len(combos([2, 3, 5, 7, 11, 13], 40)) == 206, "Для [2, 3, 5, 7, 11, 13] и 40 наборов 206"
%%hint Передавай номер, с которого можно брать: тогда [3, 2, 2] не появится.
%%hint Число больше остатка — дальше можно не смотреть, список отсортирован.
>> Ферзи | 40
`queens(n)` — сколько способов расставить `n` ферзей на доске `n × n`, чтобы они не били друг друга. Ставь по одному в ряд и запоминай занятые столбцы и диагонали.
%%start
def queens(n):
    ...
%%solution
def queens(n):
    cols, diag, anti = set(), set(), set()

    def go(row):
        if row == n:
            return 1
        total = 0
        for c in range(n):
            if c in cols or row - c in diag or row + c in anti:
                continue
            cols.add(c); diag.add(row - c); anti.add(row + c)
            total += go(row + 1)
            cols.remove(c); diag.remove(row - c); anti.remove(row + c)
        return total

    return go(0)
%%check
for n, want in ((1, 1), (2, 0), (3, 0), (4, 2), (5, 10), (6, 4), (7, 40)):
    got = queens(n)
    assert got == want, f"queens({n}) = {want}, получено {got}"
%%hint На одной диагонали одинаковы row - c, на другой — row + c.
%%hint После рекурсивного вызова убери ферзя.
== greedy | Жадные алгоритмы
На каждом шаге берём **локально лучшее** и не пересматриваем. Быстро и коротко, но верно не всегда — нужен довод, почему выбор не испортит ответ.

Верно:

- **больше всего встреч** в одной комнате — бери ту, что раньше **заканчивается**: она оставляет больше времени остальным;
- Краскал, Дейкстра, коды Хаффмана.

Неверно: размен монет `1, 3, 4` на сумму 6. Жадный даст `4 + 1 + 1`, а лучше `3 + 3`. Здесь нужно динамическое программирование.

Как проверить жадность: придумай контрпример на 3–4 элементах или сравни с полным перебором на случайных малых данных.
? Как выбрать больше всего непересекающихся встреч?
( ) Брать самые короткие
( ) Брать самые ранние по началу
(*) Брать те, что раньше заканчиваются
! Контрпример для «ранних по началу» — одна встреча на весь день.
>> Расписание стыковок | 25
`max_dockings(slots)` — наибольшее число непересекающихся интервалов `(начало, конец)`. Конец одного и начало другого могут совпадать.
%%start
def max_dockings(slots):
    ...
%%solution
def max_dockings(slots):
    count, free = 0, float("-inf")
    for start, end in sorted(slots, key=lambda s: s[1]):
        if start >= free:
            count += 1
            free = end
    return count
%%check
assert max_dockings([(1, 3), (2, 4), (3, 5)]) == 2, "(1,3) и (3,5)"
assert max_dockings([(0, 10), (1, 2), (2, 3), (3, 4)]) == 3, "Длинный интервал не должен вытеснить три коротких"
assert max_dockings([(1, 5), (4, 7), (6, 10)]) == 2, "Самый короткий — не всегда лучший"
assert max_dockings([]) == 0
%%hint Сортируй по концу.
%%hint Бери интервал, если он начинается не раньше конца последнего взятого.
>> Слить интервалы | 25
`merge_slots(slots)` объединяет пересекающиеся и соприкасающиеся интервалы и возвращает список кортежей по возрастанию.
%%start
def merge_slots(slots):
    ...
%%solution
def merge_slots(slots):
    out = []
    for start, end in sorted(slots):
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out
%%check
assert merge_slots([(8, 10), (1, 3), (2, 6)]) == [(1, 6), (8, 10)]
assert merge_slots([(1, 4), (4, 5)]) == [(1, 5)], "Соприкасающиеся тоже сливаются"
assert merge_slots([(1, 10), (2, 3)]) == [(1, 10)], "Вложенный интервал не должен укоротить внешний"
assert merge_slots([]) == []
%%hint Сортируй по началу и сравнивай с последним в результате.
%%hint Новый конец — max двух концов.
== dp1 | Динамическое программирование
Если задача распадается на **повторяющиеся** подзадачи, решим каждую один раз и запомним.

Рецепт:

1. **Состояние**: что значит `dp[i]`. Скажи словами.
2. **Переход**: как `dp[i]` получается из меньших.
3. **База**: что известно сразу.
4. **Порядок**: меньшие раньше.
5. **Ответ**: какая клетка.

Лестница: шагаем на 1 или 2 ступени. `dp[i]` — число способов дойти до `i`; последний шаг был либо с `i-1`, либо с `i-2`: `dp[i] = dp[i-1] + dp[i-2]`.

Два стиля:

- **сверху**: рекурсия и `@lru_cache` — проще написать;
- **снизу**: цикл по таблице — нет предела рекурсии, легко сэкономить память.

Размен монет: `dp[s]` — меньше всего монет на сумму `s`; `dp[s] = 1 + min(dp[s - c])` по всем монетам.
? С чего начинать решение динамикой?
( ) Завести двумерный массив
(*) Сказать словами, что означает состояние
( ) Отсортировать данные
! Если смысл dp[i] ясен, переход обычно виден сразу.
>> Размен монет | 30
`min_coins(coins, total)` — наименьшее число монет на сумму `total` или `-1`. Монет каждого вида сколько угодно.
%%start
def min_coins(coins, total):
    count = 0
    for c in sorted(coins, reverse=True):
        count += total // c
        total %= c
    return count if total == 0 else -1
%%solution
def min_coins(coins, total):
    INF = float("inf")
    dp = [0] + [INF] * total
    for s in range(1, total + 1):
        for c in coins:
            if c <= s and dp[s - c] + 1 < dp[s]:
                dp[s] = dp[s - c] + 1
    return dp[total] if dp[total] < INF else -1
%%check
assert min_coins([1, 3, 4], 6) == 2, "6 = 3 + 3: жадный выбор 4 + 1 + 1 хуже"
assert min_coins([1, 2, 5], 11) == 3, "11 = 5 + 5 + 1"
assert min_coins([5, 3], 7) == -1 and min_coins([2], 3) == -1, "Набрать нельзя — -1"
assert min_coins([7], 0) == 0, "На ноль монеты не нужны"
assert min_coins([3, 5], 9) == 3, "9 = 3 + 3 + 3: жадный застрянет на 5"
%%hint dp[s] — ответ для суммы s, dp[0] = 0.
%%hint dp[s] = min(dp[s - c] + 1) по монетам c <= s.
>> Груз без соседей | 25
Отсеки стоят в ряд, у каждого ценность груза. Брать груз из двух **соседних** нельзя. `best_loot(values)` — наибольшая сумма.
%%start
def best_loot(values):
    ...
%%solution
def best_loot(values):
    take, skip = 0, 0
    for v in values:
        take, skip = skip + v, max(take, skip)
    return max(take, skip)
%%check
assert best_loot([2, 7, 9, 3, 1]) == 12, "2 + 9 + 1 = 12"
assert best_loot([2, 1, 1, 2]) == 4, "Можно пропустить два подряд: 2 + 2"
assert best_loot([]) == 0 and best_loot([5]) == 5
assert best_loot([1] * 2000) == 1000, "Длинный ряд: перебор и глубокая рекурсия не справятся"
%%hint Для каждого отсека два варианта: взять или пропустить.
%%hint Взять можно, только если предыдущий пропущен: take = skip + v.
== dp2 | Двумерная динамика
Состояние описывают **два** числа: два префикса строк, номер предмета и вместимость, строка и столбец.

**Рюкзак 0/1**: `dp[w]` — лучшая ценность при вместимости `w`. Предмет берут один раз, поэтому `w` перебирают **сверху вниз**:

```
for weight, value in items:
    for w in range(cap, weight - 1, -1):
        dp[w] = max(dp[w], dp[w - weight] + value)
```

Если идти снизу вверх, один предмет возьмётся много раз — это другая задача (как монеты).

**Расстояние Левенштейна** — сколько вставок, удалений и замен превратят одно слово в другое:

```
буквы равны:  dp[i][j] = dp[i-1][j-1]
иначе:        1 + min(dp[i-1][j],      # удалить
                      dp[i][j-1],      # вставить
                      dp[i-1][j-1])    # заменить
```

Так работают исправление опечаток, `diff` и сравнение ДНК.
? Почему в рюкзаке 0/1 вместимость перебирают сверху вниз?
(*) Чтобы предмет не был взят дважды
( ) Так быстрее
( ) Чтобы сначала шли тяжёлые предметы
! dp[w − weight] ещё не учитывает текущий предмет.
>> Рюкзак | 30
`knapsack(items, cap)`: `items` — пары `(вес, ценность)`, каждый предмет один. Верни наибольшую ценность при общем весе не больше `cap`.
%%start
def knapsack(items, cap):
    ...
%%solution
def knapsack(items, cap):
    dp = [0] * (cap + 1)
    for weight, value in items:
        for w in range(cap, weight - 1, -1):
            dp[w] = max(dp[w], dp[w - weight] + value)
    return dp[cap]
%%check
assert knapsack([(1, 1), (3, 4), (4, 5), (5, 7)], 7) == 9, "3 + 4 → 4 + 5 = 9"
assert knapsack([(2, 10)], 6) == 10, "Предмет один: трижды его взять нельзя"
assert knapsack([(5, 100)], 4) == 0 and knapsack([], 10) == 0
assert knapsack([(6, 30), (3, 14), (4, 16), (2, 9)], 10) == 46, "Самый «выгодный за килограмм» первым — не всегда лучший"
assert knapsack([(i % 7 + 1, i % 5 + 1) for i in range(40)], 50) == knapsack([(i % 7 + 1, i % 5 + 1) for i in reversed(range(40))], 50), "Порядок предметов не важен"
%%hint dp[w] — лучшая ценность при вместимости w.
%%hint Внутренний цикл — от cap вниз до weight.
>> Расстояние между словами | 35
`distance(a, b)` — расстояние Левенштейна: наименьшее число вставок, удалений и замен одной буквы.
%%start
def distance(a, b):
    ...
%%solution
def distance(a, b):
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, row = row, [i]
        for j, cb in enumerate(b, 1):
            if ca == cb:
                row.append(prev[j - 1])
            else:
                row.append(1 + min(prev[j], row[j - 1], prev[j - 1]))
    return row[-1]
%%check
assert distance("кот", "кит") == 1, "Одна замена"
assert distance("кот", "скот") == 1 and distance("скот", "кот") == 1, "Вставка и удаление"
assert distance("", "abc") == 3 and distance("abc", "") == 3 and distance("", "") == 0, "Пустые строки"
assert distance("kitten", "sitting") == 3, "kitten → sitting: 3"
assert distance("a" * 60, "b" * 60) == 60, "Длинные слова: рекурсия без запоминания не успеет"
%%hint База: превратить пустую строку в j букв — j вставок.
%%hint Равные буквы ничего не стоят: берём значение по диагонали.
== bits | Биты
Целое число — набор битов, с которым процессор работает мгновенно.

```
x & 1            # нечётное?
x >> 1           # деление на 2
x << k           # умножение на 2^k
x & (x - 1)      # убрать младшую единицу
x ^ x == 0       # XOR с собой — ноль
mask | (1 << i)  # включить бит i
mask & (1 << i)  # проверить бит i
```

**Маска** — множество маленьких чисел в одном целом. Права доступа `rwx` в Linux — тоже маска. Все подмножества `n` предметов — числа от `0` до `2ⁿ − 1`.

XOR не зависит от порядка и сам себя уничтожает — на этом держатся контрольные суммы и RAID.
?= Чему равно 6 & 3?
= 2
! 110 & 011 = 010.
>> Одинокое число | 20
Каждое число в списке встречается дважды, и только одно — один раз. `single(a)` находит его за один проход **без** дополнительных коллекций.
%%start
def single(a):
    ...
%%solution
def single(a):
    x = 0
    for n in a:
        x ^= n
    return x
%%check
assert single([4, 1, 2, 1, 2]) == 4 and single([7]) == 7
assert single([-3, 5, 5]) == -3, "Отрицательные числа тоже"
assert single(iter([1, 2, 1])) == 2, "Один проход: вход может быть генератором"
%%forbid set\(|\{|Counter|count\(|sort|\[\] :: Без дополнительных коллекций
%%hint x ^ x = 0, а x ^ 0 = x.
%%hint Сложи все числа операцией ^=.
>> Все подмножества | 20
`subsets(items)` — список всех подмножеств (списками). Построй их битовыми масками: бит `i` числа говорит, берём ли `items[i]`.
%%start
def subsets(items):
    ...
%%solution
def subsets(items):
    n = len(items)
    return [[items[i] for i in range(n) if mask & (1 << i)] for mask in range(1 << n)]
%%check
assert sorted(subsets([1, 2])) == [[], [1], [1, 2], [2]], "Для двух — четыре подмножества"
assert subsets([]) == [[]], "У пустого набора одно подмножество — пустое"
r = subsets("abcd")
assert len(r) == 16 and len({tuple(x) for x in r}) == 16, "Для четырёх — 16 разных"
%%require << :: Используй сдвиги: 1 << i
%%hint Масок всего 1 << n.
%%hint Берём items[i], если mask & (1 << i).
=== Модуль 7. Практикум
== choose | Как узнать нужный алгоритм
Смотри на **размер данных** — он подсказывает сложность:

- `n ≤ 20` — перебор `2ⁿ`;
- `n ≤ 500` — `O(n³)`;
- `n ≤ 5 000` — `O(n²)`;
- `n ≤ 1 000 000` — `O(n log n)` или `O(n)`;
- больше — `O(log n)`, `O(1)` или поток.

И на **слова** в условии:

- «отсортированный» → двоичный поиск, два указателя;
- «непрерывный кусок» → окно, префиксные суммы;
- «сколько раз», «встречалось ли» → словарь;
- «k лучших» → куча;
- «меньше всего шагов» → BFS; «самый дешёвый путь» → Дейкстра;
- «порядок с зависимостями» → топологическая сортировка;
- «сколько способов», «наибольшая сумма при ограничении» → динамика;
- «все варианты» → перебор с возвратом;
- «ближайший больший» → монотонный стек.

План решения: понять на примере → написать простой перебор → найти лишнюю работу → убрать её → проверить края (пусто, один элемент, повторы, отрицательные).
? n = 200 000, список не отсортирован, найти пару с суммой. Что подойдёт?
( ) Перебрать все пары
( ) Перебрать подмножества
(*) Словарь увиденных чисел
! Пар — 20 миллиардов, а словарь справится за один проход.
? Наименьшее число пересадок между станциями метро.
( ) Дейкстра обязателен
(*) BFS
( ) Двоичный поиск
! Каждая пересадка стоит одинаково — рёбра равны.
? Сколькими способами можно набрать сумму из монет?
(*) Динамическое программирование
( ) Жадный алгоритм
( ) Два указателя
! «Сколько способов» с перекрывающимися подзадачами.
? 10 самых частых слов в огромном файле.
( ) Дерево поиска по буквам
(*) Словарь счётчиков и куча из 10
( ) Топологическая сортировка
! Считаем словарём, выбираем кучей: O(n log 10).
== exam | Экзамен
Три задачи без подсказки, какой приём нужен. Сначала оцени размер, потом выбери.

Привычка, которая спасает на собеседовании и в работе: проговори сложность **до** того, как писать код.
>> Самая длинная последовательность | 30
`longest_run(a)` — длина самой длинной цепочки идущих подряд целых чисел, в любом порядке: `[100, 4, 200, 1, 3, 2]` → 4 (это 1, 2, 3, 4). Нужно `O(n)`.
%%start
def longest_run(a):
    ...
%%solution
def longest_run(a):
    nums = set(a)
    best = 0
    for x in nums:
        if x - 1 not in nums:
            end = x
            while end + 1 in nums:
                end += 1
            best = max(best, end - x + 1)
    return best
%%check
assert longest_run([100, 4, 200, 1, 3, 2]) == 4 and longest_run([]) == 0
assert longest_run([1, 1, 2]) == 2, "Повторы не удлиняют цепочку"
assert longest_run([-1, 0, 1]) == 3, "Ноль и отрицательные"
assert longest_run(list(range(5000))[::-1]) == 5000, "Начинай счёт только с начала цепочки"
%%forbid \.sort\(|sorted\( :: Сортировка — это O(n log n), а можно за O(n)
%%hint Множество отвечает на «есть ли x + 1» за O(1).
%%hint x — начало цепочки, если x - 1 нет в множестве.
>> Переговорные комнаты | 30
`min_rooms(meetings)` — сколько комнат нужно, чтобы провести все встречи `(начало, конец)`. Если одна закончилась в момент начала другой, комната та же.
%%start
def min_rooms(meetings):
    ...
%%solution
import heapq

def min_rooms(meetings):
    ends = []
    for start, end in sorted(meetings):
        if ends and ends[0] <= start:
            heapq.heapreplace(ends, end)
        else:
            heapq.heappush(ends, end)
    return len(ends)
%%check
assert min_rooms([(0, 30), (5, 10), (15, 20)]) == 2, "Две комнаты"
assert min_rooms([(1, 5), (5, 9)]) == 1, "Впритык — одна комната"
assert min_rooms([]) == 0
assert min_rooms([(1, 10), (2, 9), (3, 8), (11, 12)]) == 3, "Три одновременно"
assert min_rooms([(i, i + 2) for i in range(1000)]) == 2
%%hint Освобождается первой комната с самым ранним концом — это куча.
%%hint Другой путь: события «+1» и «−1» по времени, конец раньше начала.
>> Слово на поле | 40
`find_word(board, word)`: можно ли прочитать слово на поле из букв, двигаясь по соседним клеткам (не по диагонали), не наступая на клетку дважды. `board` — список строк.
%%start
def find_word(board, word):
    ...
%%solution
def find_word(board, word):
    def go(r, c, i, used):
        if i == len(word):
            return True
        if not (0 <= r < len(board) and 0 <= c < len(board[r])):
            return False
        if (r, c) in used or board[r][c] != word[i]:
            return False
        used.add((r, c))
        found = any(go(nr, nc, i + 1, used)
                    for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)))
        used.remove((r, c))
        return found

    return any(go(r, c, 0, set()) for r in range(len(board)) for c in range(len(board[r])))
%%check
b = ["ABCE", "SFCS", "ADEE"]
assert find_word(b, "ABCCED") is True, "ABCCED читается змейкой"
assert find_word(b, "SEE") is True
assert find_word(b, "ABCB") is False, "Клетку B нельзя использовать дважды"
assert find_word(["AA"], "AAA") is False, "Клеток меньше, чем букв"
assert find_word(["CAA", "AAA", "BCD"], "AAB") is True, "Не забудь освободить клетку при возврате"
assert find_word(["AB"], "BA") is True, "Читать можно в любую сторону"
%%hint Перебор с возвратом: занял клетку, пошёл дальше, освободил.
%%hint Проверяй границы до обращения к board[r][c].
