=== Модуль 1. Язык
== values | Переменные и типы
```
const name = "Орион";     // не переназначается — бери по умолчанию
let fuel = 80;            // будет меняться
```

`var` — старый способ с неожиданной областью видимости; в новом коде его не пишут.

`const` запрещает **переназначить** имя, но не изменить содержимое: в массив `const` можно добавлять.

Типы: `number` (и целые, и дробные), `string`, `boolean`, `null` — «намеренно пусто», `undefined` — «не задано», `bigint`, `symbol` и `object`.

- `typeof x` — тип строкой; `typeof null` — `"object"`, старая ошибка языка;
- `0.1 + 0.2 !== 0.3`: дробные хранятся приближённо, деньги считают в копейках;
- `NaN` — «не число», не равен даже себе: проверяй `Number.isNaN(x)`.

**Сравнивай через `===`**. Двойное `==` приводит типы: `"5" == 5` и `0 == ""` — истина.

Ложными считаются `false`, `0`, `""`, `null`, `undefined`, `NaN`. Пустой массив — истина!

`??` подставляет запасное только вместо `null` и `undefined`, а `||` — вместо любого ложного:

```
const n = 0;
n || 10     // 10 — ноль потерян
n ?? 10     // 0
```

`console.log(…)` печатает в консоль — здесь она под редактором.

## Приведение типов
```
"5" + 2     // "52"  — плюс со строкой склеивает
"5" - 2     // 3     — минус превращает в число
[] + {}     // "[object Object]"
Number("")  // 0
Number("a") // NaN
```

Не запоминай таблицу странностей: преобразуй явно и сразу на входе, через `Number(x)` или `String(x)`. Большие целые точны до `Number.MAX_SAFE_INTEGER` (около 9 · 10¹⁵): номера длиннее храни строкой.
? Чему равно "5" + 1?
( ) 6
( ) Ошибка
(*) "51"
! Со строкой + склеивает. А "5" - 1 даст 4: минус переводит в число.
? Настройка volume может быть 0. Как взять значение по умолчанию 50?
( ) volume || 50
(*) volume ?? 50
( ) volume && 50
! || сочтёт ноль отсутствием значения.
>> Приборная строка | 20
Функция `status(ship)` возвращает строку вида `Орион: 80%`. Если `fuel` не задан (`undefined` или `null`) — `Орион: нет данных`. Ноль — это данные: `Вега: 0%`.
%%start
function status(ship) {
  return ship.name + ": " + (ship.fuel || "нет данных") + "%";
}

console.log(status({ name: "Орион", fuel: 80 }));
%%solution
function status(ship) {
  if (ship.fuel == null) return `${ship.name}: нет данных`;
  return `${ship.name}: ${ship.fuel}%`;
}

console.log(status({ name: "Орион", fuel: 80 }));
%%check
T.same(status({ name: "Орион", fuel: 80 }), "Орион: 80%");
T.same(status({ name: "Вега", fuel: 0 }), "Вега: 0%", "Ноль — это данные");
T.same(status({ name: "Лира" }), "Лира: нет данных", "fuel не задан");
T.same(status({ name: "Лира", fuel: null }), "Лира: нет данных", "fuel равен null");
%%hint Шаблонная строка: `${ship.name}: …`
%%hint fuel == null истинно и для null, и для undefined — единственный случай, где == удобен.
== strings | Строки
Строка неизменяема: методы возвращают новую.

```
const s = "  Орион;Вега ";
s.trim().split(";")          // ["Орион", "Вега"]
["a", "b"].join("-")         // "a-b"
"Орион".toUpperCase()
"Орион".slice(0, 2)          // "Ор"
"Орион".at(-1)               // "н"
"Орион".includes("ри")       // true
"a-b-c".replaceAll("-", " ")
"7".padStart(3, "0")         // "007"
```

Обратные кавычки — **шаблон**: подставляют `${выражение}` и держат переносы строк.

Число из строки: `Number("42")` строг (`Number("42px")` → `NaN`), `parseInt("42px", 10)` берёт начало. `Number("")` — это `0`, осторожно с пустыми полями.

Число в строку для человека: `(1234.5).toLocaleString("ru")` → `1 234,5`; `(3.14159).toFixed(2)` → `"3.14"`.

## Символы не так просты
`"😀".length` равно 2: длина считается в частях UTF-16. Чтобы получить настоящие символы, разверни строку: `[..."😀"].length` — 1.

Сравнивая для людей, используй `a.localeCompare(b, "ru")`: иначе «Ё» окажется не на месте, а «Z» раньше «a». Готовый объект `new Intl.Collator("ru")` быстрее при сортировке длинных списков.
? Что вернёт Number("42px")?
(*) NaN
( ) 42
( ) Ошибку
! Number требует, чтобы вся строка была числом.
>> Инициалы | 20
`initials(name)` превращает `"анна  петровна "` в `"А. П."`: первые буквы всех слов заглавными, пробелов между словами может быть много. Пустая строка — `""`.
%%start
function initials(name) {
}
%%solution
function initials(name) {
  return name.split(" ")
    .filter((word) => word)
    .map((word) => word[0].toUpperCase() + ".")
    .join(" ");
}
%%check
T.same(initials("Ада Лавлейс"), "А. Л.");
T.same(initials("анна  петровна "), "А. П.", "Лишние пробелы и строчные буквы");
T.same(initials("чен"), "Ч.");
T.same(initials("") + initials("   "), "", "Пустая строка и одни пробелы");
%%hint split(" ") на двойном пробеле даёт пустую строку — отфильтруй.
%%hint filter → map → join.
== flow | Условия и циклы
```
if (fuel < 10) alarm();
else if (fuel < 50) warn();
else go();

const mark = fuel < 10 ? "мало" : "хватит";   // тернарный оператор
```

Циклы:

```
for (let i = 0; i < 3; i++) { … }
for (const ship of ships) { … }        // значения — основной способ
for (const key in object) { … }        // ключи объекта, не для массивов
while (queue.length) { … }
```

`for…of` работает с массивами, строками, `Map`, `Set`. Нужен номер — `ships.entries()`:

```
for (const [i, ship] of ships.entries()) { … }
```

`switch` сравнивает через `===`; забытый `break` проваливается в следующий `case`. Часто нагляднее объект-таблица: `const TEXT = { ok: "Готов", err: "Сбой" }`.

`break` выходит из цикла, `continue` переходит к следующему шагу.

**Ранний выход** проще вложенных `if`: сначала отсекли неподходящее через `return`, потом основная работа.

## Какой цикл выбрать
`for…of` — по значениям, основной выбор. `for…in` — по **ключам** объекта, массивам не подходит: номера придут строками. Обычный `for` — когда нужен шаг или движение назад. `forEach` нельзя прервать, и он не ждёт `await`.

Условие вида `if (items.length)` понятно, а `if (items)` — ловушка: пустой массив истинен.
? Чем перебирать элементы массива?
( ) for…in
(*) for…of
! for…in отдаёт ключи строками и захватывает посторонние свойства.
>> Отсчёт | 20
Напечатай отсчёт от `5` до `1`, каждое число с новой строки; на числе `3` вместо него — `зажигание`; в конце — `старт`.
%%solution
for (let i = 5; i >= 1; i--) {
  console.log(i === 3 ? "зажигание" : i);
}
console.log("старт");
%%require \bfor\b|\bwhile\b :: Используй цикл
%%hint for (let i = 5; i >= 1; i--)
%%hint Выбор одной строкой: условие ? одно : другое
>> Первый сбой | 20
`firstFail(checks)`: массив объектов `{ name, ok }`. Верни имя первой проверки с `ok: false` или `null`, если всё в порядке. Дальше первой ошибки не смотри.
%%start
function firstFail(checks) {
}
%%solution
function firstFail(checks) {
  for (const check of checks) {
    if (!check.ok) return check.name;
  }
  return null;
}
%%check
T.same(firstFail([{ name: "связь", ok: true }, { name: "топливо", ok: false }, { name: "люк", ok: false }]), "топливо");
T.same(firstFail([{ name: "связь", ok: true }]), null, "Всё в порядке — null");
T.same(firstFail([]), null, "Пустой список — null");
let looked = 0;
const spy = (ok) => ({ name: "x", get ok() { looked++; return ok; } });
firstFail([spy(true), spy(false), spy(true), spy(true)]);
assert(looked <= 2, "Нашёл сбой — остановись: остальные проверки смотреть не нужно");
%%hint return внутри цикла сразу завершает функцию.
%%hint Можно короче: checks.find(…)?.name ?? null
== functions | Функции и замыкания
```
function add(a, b = 0) { return a + b; }
const add2 = (a, b = 0) => a + b;          // стрелочная: выражение и есть результат
const make = (n) => ({ id: n });           // объект — в круглых скобках
const sum = (...nums) => nums.reduce((a, b) => a + b, 0);
```

Функция без `return` возвращает `undefined`. Функции — значения: их передают, возвращают и хранят.

**Замыкание**: функция помнит переменные места, где **создана**, даже когда внешняя уже закончилась.

```
function counter() {
  let n = 0;
  return () => ++n;
}
const a = counter(), b = counter();
a(); a();      // 2
b();           // 1 — у каждой своё n
```

Так прячут данные: до `n` снаружи не добраться.

`let` создаёт новую переменную на **каждый** шаг цикла, поэтому обработчики в цикле помнят своё `i`. С `var` все помнили бы последнее.

Объявление `function` доступно до своей строки, а `const f = …` — только после.

## Параметры
```
function fly({ ship, speed = 1, crew = [] } = {}) { … }
fly({ ship: "Orion", speed: 2 });
```

Объект вместо длинного списка: порядок не важен, вызов читается. Значение по умолчанию вычисляется при **каждом** вызове, поэтому общего массива, как в Python, не будет.

**Чистая** функция зависит только от аргументов и ничего не меняет снаружи. Чем их больше, тем проще проверять.
? Что вернёт const f = (x) => { x * 2 }; f(5)?
(*) undefined
( ) 10
( ) Ошибку
! Фигурные скобки — тело функции, и в нём нет return.
? Два вызова counter() выше. Общий ли у них счёт?
(*) Нет, у каждого вызова своя переменная n
( ) Да
! Замыкание создаётся заново при каждом вызове внешней функции.
>> Запомнить результат | 30
`memo(fn)` возвращает функцию с одним аргументом, которая помнит ответы: для уже виденного аргумента `fn` не вызывается. `1` и `"1"` — разные аргументы, а `undefined` — тоже ответ.
%%start
function memo(fn) {
}
%%solution
function memo(fn) {
  const cache = new Map();
  return (x) => {
    if (!cache.has(x)) cache.set(x, fn(x));
    return cache.get(x);
  };
}
%%check
let calls = [];
const f = memo((x) => { calls.push(x); return x === "нет" ? undefined : x + x; });
T.same([f(2), f(2), f(3)], [4, 4, 6]);
T.same(calls, [2, 3], "Повторный аргумент не должен вызывать fn");
T.same(f("2"), "22", "Строка \"2\" — другой аргумент, чем число 2");
calls = [];
f("нет"); f("нет");
T.same(calls.length, 1, "Ответ undefined тоже нужно запомнить: проверяй has");
calls = [];
memo((x) => calls.push(x))(2);
T.same(calls.length, 1, "У каждой обёртки своя память");
%%hint Map различает 1 и "1", а ключи обычного объекта — нет.
%%hint Память создай в memo, а не внутри возвращаемой функции.
=== Модуль 2. Данные
== arrays | Массивы
Меняют сам массив: `push`, `pop`, `shift`, `unshift`, `splice`, `sort`, `reverse`.

Возвращают новый: `slice`, `concat`, `map`, `filter`, `[...a, x]`, а также `toSorted`, `toReversed`, `with`.

```
const a = [3, 10, 1];
a.sort();                      // [1, 10, 3] — сравнивает как строки!
a.sort((x, y) => x - y);       // [1, 3, 10]
```

Главные помощники:

```
ships.map((s) => s.name)              // превратить каждый
ships.filter((s) => s.fuel > 20)      // оставить подходящие
ships.find((s) => s.id === 2)         // первый или undefined
ships.some(…)   ships.every(…)        // хоть один / все
ships.reduce((sum, s) => sum + s.fuel, 0)   // свернуть в одно
```

`map` — когда нужен результат, `forEach` или `for…of` — когда нужно действие.

Массив и объект — **ссылки**: `const b = a; b.push(1)` изменит и `a`. Копия — `[...a]`, но она поверхностная: объекты внутри общие. Глубокая — `structuredClone(a)`.

## Цепочки
```
crew.filter((c) => c.active)
    .map((c) => c.name)
    .toSorted((a, b) => a.localeCompare(b, "ru"))
    .slice(0, 3);
```

Без функции сравнения `sort` сравнивает **как строки**: `[10, 9, 1]` станет `[1, 10, 9]`. Для чисел — `(a, b) => a - b`.

`reduce` хорош для суммы, но сложную сборку понятнее записать циклом. `at(-1)` — последний элемент, `find` возвращает первый подходящий или `undefined`.
? Что вернёт [10, 9, 1].sort()?
( ) [1, 9, 10]
( ) Ошибку
(*) [1, 10, 9]
! Без функции сравнения элементы сравниваются как строки: "10" < "9".
? const b = a, затем b.push(5). Изменится ли a?
(*) Да, это один и тот же массив
( ) Нет
! Скопировалась ссылка, а не содержимое.
>> Отчёт по флоту | 30
`report(ships)` получает массив `{ name, fuel }` и возвращает `{ low, total, order }`: `low` — имена кораблей с топливом **меньше 20**, `total` — сумма топлива, `order` — имена по убыванию топлива. Исходный массив не меняй.
%%start
function report(ships) {
}
%%solution
function report(ships) {
  return {
    low: ships.filter((s) => s.fuel < 20).map((s) => s.name),
    total: ships.reduce((sum, s) => sum + s.fuel, 0),
    order: [...ships].sort((a, b) => b.fuel - a.fuel).map((s) => s.name),
  };
}
%%check
const src = [{ name: "Вега", fuel: 9 }, { name: "Орион", fuel: 100 }, { name: "Лира", fuel: 20 }];
const copy = structuredClone(src);
T.same(report(src), { low: ["Вега"], total: 129, order: ["Орион", "Лира", "Вега"] });
T.same(src, copy, "Исходный массив изменился: сортируй копию");
T.same(report([]), { low: [], total: 0, order: [] }, "Пустой флот");
%%hint sort меняет массив — сначала [...ships] или toSorted.
%%hint У reduce задай начальное значение 0.
== objects | Объекты и деструктуризация
```
const ship = { name: "Орион", crew: { size: 4 } };
ship.name;  ship["name"];
const key = "fuel";
const more = { ...ship, [key]: 80, name: "Вега" };   // копия с заменой
```

**Деструктуризация**:

```
const { name, fuel = 0, crew: { size } } = ship;
const [first, , third] = list;
const { name: _, ...rest } = ship;       // всё, кроме name
function show({ name, fuel = 0 }) { … }  // прямо в параметрах
```

`?.` останавливается, если слева пусто: `ship.captain?.name` → `undefined`, а не ошибка.

Перебор: `Object.keys(o)`, `Object.values(o)`, `Object.entries(o)`; обратно — `Object.fromEntries(pairs)`.

`{ ...o }` копирует **один уровень**. Изменить вложенное, не трогая оригинал:

```
const next = { ...ship, crew: { ...ship.crew, size: 5 } };
```

Так обновляют состояние в React и подобных.

`JSON.stringify(o)` и `JSON.parse(text)` — в текст и обратно; функции и `undefined` пропадают.

## Ссылки и сравнение
`{} === {}` — ложь: сравниваются не поля, а «тот же ли это объект». Поэтому сравнение по содержимому пишут руками или берут готовое.

`Object.freeze(o)` запрещает менять поля, но только на верхнем уровне. `structuredClone` копирует глубоко, включая даты и `Map`, но не функции.

Ключ из переменной — в квадратных скобках: `{ [name]: value }`.
? user.address?.city, когда address нет. Что получится?
( ) Ошибка
(*) undefined
( ) null
! Цепочка остановится на ?. и вернёт undefined.
>> Обновить без изменений | 25
`refuel(state, id, amount)`: `state` — `{ ships: [{ id, fuel }], log: [] }`. Верни **новое** состояние, где кораблю `id` добавлено топливо, но не больше 100. Старое состояние и его корабли не меняй; остальные корабли — те же объекты.
%%start
function refuel(state, id, amount) {
  const ship = state.ships.find((s) => s.id === id);
  ship.fuel += amount;
  return state;
}
%%solution
function refuel(state, id, amount) {
  return {
    ...state,
    ships: state.ships.map((s) => (s.id === id ? { ...s, fuel: Math.min(100, s.fuel + amount) } : s)),
  };
}
%%check
const old = { ships: [{ id: 1, fuel: 50, name: "Орион" }, { id: 2, fuel: 10 }], log: ["старт"] };
const copy = structuredClone(old);
const now = refuel(old, 1, 30);
T.same(now, { ships: [{ id: 1, fuel: 80, name: "Орион" }, { id: 2, fuel: 10 }], log: ["старт"] });
T.same(old, copy, "Старое состояние изменилось");
assert(now !== old && now.ships !== old.ships && now.ships[0] !== old.ships[0], "Нужны новые объекты там, где есть изменение");
assert(now.ships[1] === old.ships[1], "Нетронутый корабль остаётся тем же объектом");
T.same(refuel(old, 1, 70).ships[0].fuel, 100, "Не больше 100");
T.same(refuel(old, 9, 5), copy, "Нет такого корабля — содержание прежнее");
%%hint map вернёт новый массив: заменяем один элемент, остальные отдаём как есть.
%%hint { ...s, fuel: Math.min(100, …) }
== collections | Map, Set и группировка
**Map** — словарь с любыми ключами, помнит порядок и знает размер:

```
const m = new Map([["a", 1]]);
m.set("b", 2); m.get("a"); m.has("c"); m.size;
for (const [key, value] of m) { … }
```

**Set** — множество без повторов: `[...new Set(items)]` убирает дубликаты.

Объект годится для записи с известными полями, `Map` — для словаря, ключи которого приходят из данных. У объекта есть унаследованные имена: `counts["constructor"]` — уже не пусто.

Подсчёт:

```
const counts = new Map();
for (const w of words) counts.set(w, (counts.get(w) ?? 0) + 1);
```

Группировка — готовая: `Object.groupBy(crew, (c) => c.ship)`.

`WeakMap` держит данные об объекте, пока объект нужен кому-то ещё, — удобно для кеша без утечки памяти.

## Операции с множествами
В современных браузерах у `Set` есть `union`, `intersection`, `difference` и `isSubsetOf`: `a.intersection(b)` — общее для двух.

`Map` легко превратить в массив и обратно: `new Map([...m].filter(([, v]) => v > 0))`. В JSON он сам не превратится: сначала `Object.fromEntries(m)`.

Поиск в `Set` мгновенный, а `includes` у массива просматривает всё.
?= Сколько элементов в new Set([1, 1, "1", 2])?
= 3
! Число 1, строка "1" и число 2: типы различаются.
>> Частые слова | 25
`topWords(text, n)` — `n` самых частых слов: массив пар `[слово, количество]`, по убыванию количества, при равенстве — по алфавиту. Регистр не важен, слова — это буквы, всё остальное — разделители.
%%start
function topWords(text, n) {
}
%%solution
function topWords(text, n) {
  const counts = new Map();
  for (const word of text.toLowerCase().match(/\p{L}+/gu) ?? []) {
    counts.set(word, (counts.get(word) ?? 0) + 1);
  }
  return [...counts]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "ru"))
    .slice(0, n);
}
%%check
T.same(topWords("Старт, старт! Орион на старт", 2), [["старт", 3], ["на", 1]], "При равенстве — по алфавиту");
T.same(topWords("б а б а в", 3), [["а", 2], ["б", 2], ["в", 1]]);
T.same(topWords("", 3), [], "Пустой текст");
T.same(topWords("constructor constructor", 1), [["constructor", 2]], "Слово constructor есть у каждого объекта — возьми Map");
%%hint Слова: text.toLowerCase().match(/\p{L}+/gu) — на пустом тексте вернёт null.
%%hint Сортировка по двум признакам: b[1] - a[1] || a[0].localeCompare(b[0])
== classes | Классы и this
```
class Ship {
  #fuel = 0;                         // приватное поле
  static count = 0;
  constructor(name) { this.name = name; Ship.count++; }
  get fuel() { return this.#fuel; }  // читается как свойство
  refuel(n) { this.#fuel += n; return this; }
}
class Shuttle extends Ship {
  constructor(name, seats) { super(name); this.seats = seats; }
}
```

**`this` зависит от того, как функцию вызвали**, а не где написали:

```
ship.refuel(5);              // this — ship
const f = ship.refuel; f(5); // this потерян — ошибка
button.addEventListener("click", ship.start);        // тоже потерян
button.addEventListener("click", () => ship.start()); // правильно
```

У **стрелочной** функции своего `this` нет: она берёт его снаружи. Поэтому внутри методов обработчики пишут стрелками, а сами методы объекта — нет.

Под капотом — **прототипы**: методы лежат в одном общем объекте, а экземпляры на него ссылаются.

Класс нужен, когда есть состояние и правила вокруг него. Для простых данных хватает объекта и функций.

## Потерянный this
```
const f = ship.launch;     // оторвали метод от объекта
f();                       // this — undefined
button.onclick = ship.launch;           // та же беда
button.onclick = () => ship.launch();   // верно
```

Правило: смотри, что стоит **слева от точки** в момент вызова. Это и есть `this`. Закрепить навсегда можно через `bind`.

Поля с `#` действительно закрыты снаружи: `#fuel` не прочитать даже через квадратные скобки.
? setTimeout(ship.start, 100) — this внутри start?
( ) ship
(*) Потерян: это уже не вызов ship.start()
! Передали саму функцию. Нужно () => ship.start().
>> Топливный бак | 30
Класс `Tank(size)`: приватный уровень, сначала 0. `fill(n)` добавляет не больше вместимости и возвращает `this`; `use(n)` — если топлива не хватает, бросает `RangeError`, иначе уменьшает; свойство `level` только для чтения. Метод `watcher()` возвращает функцию, которая сообщает текущий уровень, даже если её передали отдельно.
%%start
class Tank {
}
%%solution
class Tank {
  #level = 0;

  constructor(size) {
    this.size = size;
  }

  get level() {
    return this.#level;
  }

  fill(n) {
    this.#level = Math.min(this.size, this.#level + n);
    return this;
  }

  use(n) {
    if (n > this.#level) throw new RangeError("не хватает топлива");
    this.#level -= n;
    return this;
  }

  watcher() {
    return () => this.#level;
  }
}
%%check
const t = new Tank(100);
T.same(t.level, 0, "Сначала уровень 0");
T.same(t.fill(30).fill(20).level, 50, "fill возвращает this — вызовы идут цепочкой");
T.same(t.fill(500).level, 100, "Не больше вместимости");
t.use(40);
T.same(t.level, 60);
assert(await T.throws(() => t.use(61), RangeError), "Не хватает топлива — RangeError");
T.same(t.level, 60, "После отказа уровень прежний");
t.use(60);
T.same(t.level, 0, "Весь остаток взять можно");
try { t.level = 999; } catch { /* в строгом режиме — ошибка, это нормально */ }
T.same(t.level, 0, "level — только для чтения: get level()");
const w = t.watcher(); t.fill(7);
T.same(w(), 7, "watcher вернул функцию, потерявшую this: сделай её стрелочной");
%%require # :: Спрячь уровень в приватное поле: #level
%%hint #level = 0; get level() { return this.#level; }
%%hint watcher() { return () => this.#level; }
== errors | Ошибки
```
try {
  const data = JSON.parse(text);
  check(data);
} catch (error) {
  if (error instanceof SyntaxError) return null;   // ждали именно её
  throw error;                                     // остальное — дальше
} finally {
  close();                                         // в любом случае
}
```

- бросай **объекты ошибок**: `throw new Error("текст")` — в них есть след вызовов;
- своя ошибка: `class FuelError extends Error {}`; причина — `new Error("…", { cause: error })`;
- пустой `catch {}` прячет проблему: через месяц никто не поймёт, почему кнопка молчит;
- ловят там, где **знают, что делать**, а не вокруг каждой строки.

Частая ошибка — `Cannot read properties of undefined (reading 'name')`: слева от точки пусто. Ищи, почему данных нет, а не лепи всюду `?.`.

Отладка: `debugger;` останавливает выполнение при открытых инструментах, точки останова ставят на вкладке Sources.

## Границы ответственности
Внизу ошибку бросают с подробностями, вверху решают, что показать человеку. Посередине либо добавляют контекст, либо не трогают.

Неперехваченное ловят в одном месте: `window.addEventListener("error", …)` и `"unhandledrejection"`. Оттуда отправляют отчёт, иначе о поломках ты узнаешь только из жалоб.

`finally` выполняется всегда: там прячут индикатор загрузки.
? Что плохо в catch (e) {}?
(*) Ошибка исчезает бесследно
( ) Код работает медленнее
( ) Такого синтаксиса нет
! Хотя бы запиши её в журнал.
>> Безопасные настройки | 25
`readSettings(text)`: разбирает JSON и возвращает `{ volume, theme }`, где по умолчанию `volume: 50`, `theme: "dark"`. Неверный JSON — вернуть умолчания. Но если `volume` не число от 0 до 100, бросить `RangeError` — это уже ошибка вызывающего, прятать её нельзя.
%%start
function readSettings(text) {
}
%%solution
function readSettings(text) {
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    data = {};
  }
  const { volume = 50, theme = "dark" } = data ?? {};
  if (typeof volume !== "number" || !(volume >= 0 && volume <= 100)) {
    throw new RangeError("volume должен быть от 0 до 100");
  }
  return { volume, theme };
}
%%check
T.same(readSettings('{"volume": 0, "theme": "light"}'), { volume: 0, theme: "light" }, "Ноль — допустимая громкость");
T.same(readSettings('{"theme": "light"}'), { volume: 50, theme: "light" });
T.same(readSettings("{сломано"), { volume: 50, theme: "dark" }, "Неверный JSON — умолчания");
T.same(readSettings("null"), { volume: 50, theme: "dark" }, "\"null\" — верный JSON, но пустой");
for (const bad of ['{"volume": 101}', '{"volume": -1}', '{"volume": "громко"}']) {
  assert(await T.throws(() => readSettings(bad), RangeError), `${bad}: нужен RangeError, а не тихая замена`);
}
%%hint В try — только JSON.parse. Проверку громкости вынеси наружу, иначе catch поймает и её.
%%hint const { volume = 50, theme = "dark" } = data ?? {};
=== Модуль 3. Асинхронность
== eventloop | Цикл событий
JavaScript выполняет код **в одном потоке**. Пока работает функция, страница не отвечает: ни клики, ни прокрутка.

Долгое — таймер, сеть — браузер делает сам, а готовое ставит в **очередь**:

1. выполняется весь текущий код до конца;
2. затем **все** микрозадачи — продолжения промисов (`then`, код после `await`);
3. затем одна задача — таймер, клик; и снова микрозадачи.

```
console.log("1");
setTimeout(() => console.log("4"), 0);
Promise.resolve().then(() => console.log("3"));
console.log("2");
```

`setTimeout(f, 0)` — не «сейчас», а «когда освободишься, но не раньше».

- `setTimeout(f, ms)` — один раз, `setInterval` — повторять; отмена — `clearTimeout(id)`;
- `requestAnimationFrame` — перед кадром, для движения;
- тяжёлый расчёт режут на части или уносят в **Web Worker** — отдельный поток.

## Проверь себя
```
console.log(1);
setTimeout(() => console.log(2), 0);
Promise.resolve().then(() => console.log(3));
console.log(4);          // 1 4 3 2
```

Сначала весь обычный код, потом микрозадачи, потом таймер. Бесконечная цепочка промисов не даст странице даже перерисоваться, а бесконечная цепочка `setTimeout` — даст.
? Что напечатается раньше: then готового промиса или setTimeout с нулём?
( ) setTimeout
(*) then
( ) Как повезёт
! Микрозадачи выполняются раньше следующей задачи.
? Цикл считает 5 секунд. Что с кнопками на странице?
( ) Работают: они в другом потоке
(*) Не отвечают, пока цикл не закончится
! Поток один. Помогут Worker или работа кусками.
>> Debounce | 30
`debounce(fn, ms)` — вызывать `fn` лишь после паузы: пока вызовы идут чаще, чем раз в `ms`, ждать. `fn` получает аргументы **последнего** вызова. Так не шлют запрос на каждую букву поиска.
%%start
function debounce(fn, ms) {
}
%%solution
function debounce(fn, ms) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}
%%check
const got = [];
const f = debounce((...a) => got.push(a), 60);
f("о"); f("ор"); f("ори", 1);
T.same(got, [], "Сразу вызывать нельзя");
await T.wait(20);
f("орион", 2);
await T.wait(40);
T.same(got, [], "Новый вызов начинает отсчёт заново");
await T.wait(60);
T.same(got, [["орион", 2]], "Один вызов с последними аргументами");
f("вега");
await T.wait(90);
T.same(got.length, 2, "После паузы можно снова");
const g = debounce(() => got.push("g"), 20);
g(); f("x");
await T.wait(100);
T.same(got.length, 4, "У каждой обёртки свой таймер");
%%hint Храни номер таймера в замыкании.
%%hint Каждый вызов: clearTimeout, затем новый setTimeout.
== promises | Промисы и async/await
**Промис** — обещание результата: ждёт, затем выполнен или отклонён — один раз и навсегда.

```
async function load(id) {
  try {
    const ship = await getShip(id);     // ждём, не блокируя страницу
    return ship.name;
  } catch (error) {
    return "нет связи";
  }
}
```

- `async`-функция **всегда** возвращает промис;
- забытый `await` — частая ошибка: вместо данных получаешь `Promise {}`, а ошибка пролетает мимо `try`;
- `await` в цикле делает запросы **по очереди**. Независимые запускай вместе:

```
const [ships, crew] = await Promise.all([getShips(), getCrew()]);
```

- `Promise.all` — всё или первая ошибка;
- `Promise.allSettled` — итог каждого;
- `Promise.race` — первый завершившийся, `Promise.any` — первый удачный.

Свой промис нужен редко — чтобы обернуть старое API:

```
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
```

## Ограничить параллельность
Запустить тысячу запросов разом — плохая мысль. Иди пачками: возьми двадцать, дождись `Promise.all`, возьми следующие.

```
const [ships, crew] = await Promise.all([load("ships"), load("crew")]);
```

Ошибку промиса, которого никто не ждёт, перехватить через `try` нельзя. Либо жди его, либо прицепи `.catch`.

`Promise.withResolvers()` отдаёт промис и его «кнопки» отдельно: удобно, когда ответ приходит из события.
? Три независимых запроса по 1 секунде. Как уложиться в секунду?
( ) await по очереди
( ) Синхронный цикл
(*) Promise.all
! Запросы уходят вместе и ждут друг друга параллельно.
? Что вернёт async function f() { return 5 }?
(*) Промис с результатом 5
( ) 5
! Число получишь через await f().
>> Срок ожидания | 25
`withTimeout(promise, ms)`: вернуть результат `promise`, если он успел; не успел за `ms` — отклониться ошибкой с текстом `время вышло`. Ошибка самого `promise` проходит как есть.
%%start
function withTimeout(promise, ms) {
}
%%solution
function withTimeout(promise, ms) {
  let timer;
  const late = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error("время вышло")), ms);
  });
  return Promise.race([promise, late]).finally(() => clearTimeout(timer));
}
%%check
const after = (ms, v, bad) => new Promise((ok, no) => setTimeout(() => (bad ? no(new Error(v)) : ok(v)), ms));
const text = (p) => p.then((v) => `ок ${v}`, (e) => `ошибка ${e.message}`);
T.same(await text(withTimeout(after(10, "данные"), 80)), "ок данные");
T.same(await text(withTimeout(after(150, "поздно"), 30)), "ошибка время вышло");
T.same(await text(withTimeout(after(10, "сбой", true), 80)), "ошибка сбой", "Своя ошибка промиса не подменяется");
%%hint Промис, который отклоняется по таймеру, и Promise.race.
%%hint Лишний таймер убери: .finally(() => clearTimeout(timer))
>> Не больше двух сразу | 40
`pool(tasks, limit)`: `tasks` — функции, возвращающие промис. Выполни все, держа одновременно не больше `limit`, и верни массив результатов **в исходном порядке**.
%%start
async function pool(tasks, limit) {
  return Promise.all(tasks.map((t) => t()));
}
%%solution
async function pool(tasks, limit) {
  const results = new Array(tasks.length);
  let next = 0;
  async function worker() {
    while (next < tasks.length) {
      const i = next++;
      results[i] = await tasks[i]();
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, tasks.length) }, worker));
  return results;
}
%%check
let active = 0, peak = 0;
const task = (ms, v) => async () => { active++; peak = Math.max(peak, active); await T.wait(ms); active--; return v; };
T.same(await pool([task(60, "a"), task(10, "b"), task(30, "c"), task(10, "d")], 2), ["a", "b", "c", "d"], "Порядок как у задач");
assert(peak <= 2, `Одновременно шло ${peak}, а можно не больше 2`);
assert(peak === 2, "Задачи идут по одной — используй весь предел");
T.same(await pool([], 3), [], "Нет задач — пустой массив");
const t0 = performance.now();
await pool([task(120, 1), task(30, 2), task(30, 3), task(30, 4)], 2);
assert(performance.now() - t0 < 190, "Свободное место занимай сразу, а не жди всю пару");
%%hint Запусти limit «работников»: каждый в цикле берёт следующую задачу.
%%hint Номер бери через next++ до await — тогда двое не возьмут одну.
== fetch | Запросы к серверу
```
const res = await fetch("/api/ships/2");
if (!res.ok) throw new Error(`HTTP ${res.status}`);
const ship = await res.json();
```

**Главная ловушка**: `fetch` отклоняется только при обрыве связи. Ответ `404` или `500` — для него успех, поэтому `res.ok` проверяют всегда.

Отправка:

```
await fetch("/api/ships", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ name: "Лира" }),
});
```

Отмена — `AbortController`: передай `signal`, вызови `controller.abort()`. Нужна, когда человек ушёл или ввёл новый запрос: иначе старый ответ придёт **позже** нового и затрёт его.

**CORS**: читать ответ чужого сайта браузер разрешит, только если тот сайт позволил заголовком. Это решает сервер, а не твой код.

В этом курсе вместо сети — учебный сервер: `/api/ships`, `/api/ships/1…3`, `/api/crew`; остальное отвечает 404, а `/api/down` — обрыв связи.

## Повторы и порядок
Прерванный по сроку запрос: `fetch(url, { signal: AbortSignal.timeout(5000) })`. Повторять без опаски можно чтение; запись — только если сервер умеет узнавать повтор.

При поиске по мере ввода подожди 200–300 мс после последней буквы (**debounce**) и отменяй прошлый запрос. Иначе уйдёт десять запросов, а ответ покажется от случайного.

Три состояния экрана: загрузка, ошибка с кнопкой «Повторить», пустой результат. Их рисуют сразу, а не «потом».
? Сервер ответил 500. Что сделает await fetch()?
( ) Бросит исключение
(*) Вернёт ответ, у которого ok — false
! Исключение будет только при сбое сети.
? Человек быстро печатает в поиске, и показались результаты старого запроса. Почему?
( ) Сервер ошибся
( ) Нужен синхронный запрос
(*) Старый ответ пришёл позже нового
! Отменяй прежний запрос через AbortController.
>> Экипаж корабля | 30
`async function crewOf(id)`: загрузи **параллельно** `/api/ships/<id>` и `/api/crew` и верни `{ ship: "Orion", crew: ["Ада", "Чен"] }` — у людей поле `ship` это номер корабля. Нет корабля (404) — верни `null`. Обрыв связи не прячь.
%%start
async function crewOf(id) {
}

console.log(await crewOf(1));
%%solution
async function crewOf(id) {
  const [shipRes, crewRes] = await Promise.all([fetch(`/api/ships/${id}`), fetch("/api/crew")]);
  if (shipRes.status === 404) return null;
  if (!shipRes.ok || !crewRes.ok) throw new Error("сервер не ответил");
  const ship = await shipRes.json();
  const people = await crewRes.json();
  return { ship: ship.name, crew: people.filter((p) => p.ship === id).map((p) => p.name) };
}

console.log(await crewOf(1));
%%check
T.same(await crewOf(1), { ship: "Orion", crew: ["Ада", "Чен"] });
T.same(await crewOf(3), { ship: "Lyra", crew: [] }, "Корабль без экипажа — пустой список");
T.same(await crewOf(99), null, "Корабля 99 нет: ответ 404 → null");
const real = window.fetch;
let active = 0, peak = 0;
window.fetch = async (...a) => { active++; peak = Math.max(peak, active); try { return await real(...a); } finally { active--; } };
await crewOf(2);
assert(peak === 2, "Запросы независимы — отправь их вместе: Promise.all");
window.fetch = async () => { throw new TypeError("Failed to fetch"); };
const threw = await T.throws(() => crewOf(1), TypeError);
window.fetch = real;
assert(threw, "Обрыв связи должен дойти до вызывающего");
%%hint const [a, b] = await Promise.all([fetch(…), fetch(…)])
%%hint Проверь status === 404 до чтения JSON.
=== Модуль 4. Страница
== dom | Дерево страницы
Браузер превращает HTML в дерево объектов — DOM. Меняешь дерево — меняется страница.

```
const box = document.querySelector(".box");       // первый или null
const all = document.querySelectorAll(".item");   // все
box.textContent = "Готов";                        // текст, безопасно
box.classList.add("on");  box.classList.toggle("on", isOn);
box.dataset.id;                                   // атрибут data-id
box.hidden = true;
```

Создание:

```
const li = document.createElement("li");
li.textContent = name;
list.append(li);
list.replaceChildren(...items);      // заменить всё содержимое
```

**Опасность**: `innerHTML = "<b>" + name + "</b>"` с чужим текстом — дыра. Имя `<img src=x onerror="…">` выполнит чужой код: это **XSS**. Для текста — всегда `textContent`.

Внешний вид меняй **классами**, а не `style`: оформление останется в CSS.

Если `querySelector` вернул `null`, либо селектор неверен, либо скрипт выполнился раньше разметки (`defer`).

## Дорогие операции
Каждое изменение может заставить браузер пересчитать раскладку. Собирай пачкой: `list.replaceChildren(...items)` вставит всё за раз.

Чтение размеров (`offsetHeight`) сразу после записи заставляет считать немедленно. В цикле «запись — чтение» страница тормозит: сначала прочитай всё, потом меняй.

Данные элемента храни в `data-id="7"`, в коде это `el.dataset.id` — всегда строка.
? Показать на странице имя, которое ввёл пользователь. Чем?
( ) innerHTML
(*) textContent
( ) document.write
! textContent не превратит введённое в теги.
>> Список кораблей | 30
`render(ships)` заполняет `#list` пунктами `li`: текст — имя, `data-id` — номер, у кораблей с `fuel < 20` класс `low`. Повторный вызов **заменяет** список. Имена бывают с символами `<` и `&` — они должны показаться как есть. Пустой массив — один пункт `Кораблей нет`.
%%page
<ul id="list"></ul>
%%start
function render(ships) {
}

render([{ id: 1, name: "Орион", fuel: 80 }, { id: 2, name: "Вега", fuel: 9 }]);
%%solution
function render(ships) {
  const list = document.querySelector("#list");
  if (!ships.length) {
    const li = document.createElement("li");
    li.textContent = "Кораблей нет";
    list.replaceChildren(li);
    return;
  }
  list.replaceChildren(...ships.map((ship) => {
    const li = document.createElement("li");
    li.textContent = ship.name;
    li.dataset.id = ship.id;
    li.classList.toggle("low", ship.fuel < 20);
    return li;
  }));
}

render([{ id: 1, name: "Орион", fuel: 80 }, { id: 2, name: "Вега", fuel: 9 }]);
%%check
const rows = () => $$("#list > li").map((li) => [li.textContent, li.dataset.id, li.classList.contains("low")]);
render([{ id: 7, name: "Орион", fuel: 80 }, { id: 8, name: "Вега", fuel: 19 }, { id: 9, name: "Лира", fuel: 20 }]);
T.same(rows(), [["Орион", "7", false], ["Вега", "8", true], ["Лира", "9", false]], "Текст, data-id и класс low");
render([{ id: 1, name: "<b>Рысь</b> & Ко", fuel: 50 }]);
T.same(rows(), [["<b>Рысь</b> & Ко", "1", false]], "Имя показывай через textContent, старые пункты убирай");
render([]);
T.same($$("#list > li").map((li) => li.textContent), ["Кораблей нет"], "Пустой массив");
%%hint list.replaceChildren(...пункты) убирает старое и ставит новое.
%%hint classList.toggle("low", условие)
== events | События
```
button.addEventListener("click", (event) => {
  event.preventDefault();       // отменить действие браузера
  event.target;                 // где произошло
  event.currentTarget;          // на ком висит обработчик
});
```

Событие **всплывает**: от кнопки к списку, к body. Поэтому на список из ста строк хватает **одного** обработчика — это делегирование:

```
list.addEventListener("click", (e) => {
  const button = e.target.closest("[data-del]");
  if (!button) return;
  remove(button.dataset.del);
});
```

`closest` нужен потому, что щёлкнуть могли по значку внутри кнопки. Новые строки работают сами, без новых обработчиков.

- `input` — каждое изменение поля, `change` — когда закончили;
- `keydown` — `event.key`: `"Enter"`, `"Escape"`;
- снять обработчик: та же функция в `removeEventListener` или `{ signal }`; `{ once: true }` — сработает один раз.

`stopPropagation()` без крайней нужды не вызывай: сломаешь чужие обработчики выше.

## Три шага события
Событие идёт сверху вниз (погружение), достигает цели и всплывает обратно. Обычные обработчики слушают всплытие, `{ capture: true }` — погружение.

`event.target` — где случилось, `event.currentTarget` — где слушаем. `preventDefault()` отменяет действие браузера, но не всплытие.

Не всё всплывает: `focus` и `blur` — нет, для делегирования есть `focusin` и `focusout`. Прокрутку и движение мыши слушай с `{ passive: true }`.
? В списке 500 строк с кнопкой «удалить», строки добавляются. Как лучше?
(*) Один обработчик на списке
( ) Обработчик на каждую кнопку
( ) onclick в HTML
! Делегирование: клик всплывёт до списка.
? Зачем в делегировании closest?
( ) Чтобы найти ближайший экран
(*) Щелчок мог попасть в элемент внутри кнопки
( ) Чтобы остановить всплытие
! event.target — самый глубокий элемент под курсором.
>> Удаление и выбор | 30
Один обработчик на `#list`: щелчок по кнопке `.del` (или по значку внутри неё) удаляет строку; щелчок по остальной строке переключает её класс `on`. Добавленные позже строки тоже работают. В `#count` — число оставшихся строк, обновляется после удаления.
%%page
<ul id="list">
  <li>Орион <button class="del"><i>✕</i></button></li>
  <li>Вега <button class="del"><i>✕</i></button></li>
  <li>Лира <button class="del"><i>✕</i></button></li>
</ul>
<p>Всего: <b id="count">3</b></p>
%%solution
const list = document.querySelector("#list");
const count = document.querySelector("#count");

list.addEventListener("click", (event) => {
  const row = event.target.closest("li");
  if (!row) return;
  if (event.target.closest(".del")) {
    row.remove();
    count.textContent = list.children.length;
  } else {
    row.classList.toggle("on");
  }
});
%%check
const names = () => $$("#list li").map((li) => li.textContent.replace("✕", "").trim());
T.click($$(".del i")[1]);
T.same(names(), ["Орион", "Лира"], "Щелчок по значку внутри кнопки тоже удаляет строку");
T.same($("#count").textContent, "2", "Счётчик");
T.click($$("#list li")[0]);
assert($$("#list li")[0].classList.contains("on"), "Щелчок по строке включает класс on");
T.click($$("#list li")[0]);
assert(!$$("#list li")[0].classList.contains("on"), "Второй щелчок выключает");
$("#list").insertAdjacentHTML("beforeend", '<li>Денеб <button class="del"><i>✕</i></button></li>');
T.click($$("#list li")[2]);
assert($$("#list li")[2].classList.contains("on"), "Новая строка должна работать: повесь обработчик на список");
T.click($$(".del")[2]);
T.same(names(), ["Орион", "Лира"], "Новая строка удаляется");
T.click("#list");
T.same($$("#list li").length, 2, "Щелчок мимо строк ничего не делает");
%%hint event.target.closest(".del") — удаление, иначе closest("li") — выбор.
%%hint classList.toggle("on")
== forms | Формы
Слушай `submit` **формы**, а не `click` кнопки: форму отправляют и клавишей `Enter`.

```
form.addEventListener("submit", (event) => {
  event.preventDefault();                  // не перезагружать страницу
  const data = new FormData(form);
  const name = data.get("name").trim();
  const all = Object.fromEntries(data);    // объект из всех полей
});
```

- значения полей — **всегда строки**: число получай через `Number()` или `input.valueAsNumber`;
- флажок — `input.checked`; несколько с одним именем — `data.getAll("tag")`;
- `form.reset()` очищает.

Свою ошибку вместе со встроенными показывает `input.setCustomValidity("Занято")`; пустая строка снимает её.

Ошибку пиши **рядом с полем** словами и помечай поле `aria-invalid="true"`. На время отправки отключай кнопку, чтобы не отправить дважды.

## Полный путь отправки
1. `event.preventDefault()`;
2. собрать `new FormData(form)`;
3. проверить, показать ошибки, поставить фокус на первое неверное поле;
4. отключить кнопку, показать ход;
5. отправить;
6. удача — сообщить и очистить; ошибка — **сохранить введённое** и объяснить.

`Object.fromEntries(new FormData(form))` удобен, но из полей с одним именем оставит последнее.
? Почему слушают submit, а не click кнопки?
( ) click срабатывает раньше загрузки
( ) submit быстрее
(*) Форму отправляют и клавишей Enter
! Обработчик на кнопке отправку с клавиатуры пропустит.
?= Поле number содержит 5. Что даст input.value + 1? (без кавычек)
= 51
! value — строка "5", и плюс склеивает.
>> Запись на борт | 35
При отправке `#form`: страница не перезагружается. Имя (без пробелов по краям) не короче 2 букв, иначе в `#error` — `Имя слишком короткое` и ничего не добавляется. Возраст от 18, иначе `Только с 18 лет`. Всё верно — в `#list` пункт `Ада, 30`, ошибка очищается, форма сбрасывается.
%%page
<form id="form" novalidate>
  <input name="name" aria-label="Имя">
  <input name="age" type="number" aria-label="Возраст">
  <button>Записать</button>
  <p id="error" role="alert"></p>
</form>
<ul id="list"></ul>
%%solution
const form = document.querySelector("#form");
const error = document.querySelector("#error");
const list = document.querySelector("#list");

function problem(name, age) {
  if (name.length < 2) return "Имя слишком короткое";
  if (!(age >= 18)) return "Только с 18 лет";
  return "";
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const data = new FormData(form);
  const name = data.get("name").trim();
  const age = Number(data.get("age"));
  error.textContent = problem(name, age);
  if (error.textContent) return;
  const li = document.createElement("li");
  li.textContent = `${name}, ${age}`;
  list.append(li);
  form.reset();
});
%%check
const send = (n, a) => { $("[name=name]").value = n; $("[name=age]").value = a; return T.submit("#form"); };
const rows = () => $$("#list li").map((x) => x.textContent);
assert(send(" А ", "30") === true, "Отмени перезагрузку: event.preventDefault() в обработчике submit");
T.same([$("#error").textContent, rows()], ["Имя слишком короткое", []], "Имя из одной буквы и пробелов");
T.same($("[name=age]").value, "30", "При ошибке введённое не стирай");
send("Ада", "17");
T.same([$("#error").textContent, rows()], ["Только с 18 лет", []], "Возраст 17");
send("Ада", "");
T.same([$("#error").textContent, rows()], ["Только с 18 лет", []], "Пустой возраст");
send(" Ада ", "18");
T.same([$("#error").textContent, rows()], ["", ["Ада, 18"]], "Верные данные: 18 лет — можно");
T.same($("[name=name]").value, "", "После записи форма сбрасывается");
send("<i>Боб</i>", "40");
T.same(rows()[1], "<i>Боб</i>, 40", "Имя — чужой текст: вставляй через textContent");
%%hint new FormData(form) и form.reset().
%%hint Возраст — строка: Number(data.get("age")); пустая строка даст 0.
== state | Состояние и хранение
Пока экран простой, меняют элементы по месту. Дальше начинается путаница: счётчик обновили, список забыли. Надёжнее одно правило:

**данные → отрисовка**. Есть одно состояние; действие меняет состояние и вызывает `render()`, а `render` строит экран **только** по нему.

```
let state = { ships: [], filter: "" };
function set(patch) {
  state = { ...state, ...patch };
  render();
}
```

Так работают React, Vue и Svelte — они лишь обновляют изменившиеся места сами. **Выводимое** (количество, отфильтрованный список) в состоянии не храни: вычисли в `render`.

**localStorage** хранит строки между посещениями:

```
localStorage.setItem("state", JSON.stringify(state));
const saved = JSON.parse(localStorage.getItem("state") ?? "null");
```

- содержимое могло устареть или сломаться — читай осторожно;
- не место для паролей и токенов: их прочитает любой скрипт страницы;
- общие ссылкой вещи (фильтр, страница) храни в адресе: `URLSearchParams`.

## Одно направление
```
действие → новое состояние → render → экран → действие …
```

Не читай состояние с экрана: текст в счётчике — следствие, а не источник. Если два места хранят одно и то же, однажды они разойдутся.

Отменить действие легко, если состояние не меняют, а заменяют новым: старое остаётся в истории. О правке в другой вкладке расскажет событие `storage`.
? Хранить ли в состоянии количество кораблей, если есть их список?
(*) Нет, это ships.length
( ) Да, так быстрее
! Два места с одним знанием однажды разойдутся.
>> Счётчик с памятью | 35
`#plus` и `#minus` меняют число в `#value` на 1, ниже нуля нельзя: при нуле `#minus` отключена (`disabled`). Число хранится в `localStorage` под ключом `count`. Функция `start()` читает сохранённое (мусор или ничего — 0) и рисует экран; вызови её в конце.
%%page
<button id="minus">−</button>
<output id="value"></output>
<button id="plus">+</button>
%%start
function start() {
}

start();
%%solution
const value = document.querySelector("#value");
const minus = document.querySelector("#minus");
let count = 0;

function render() {
  value.textContent = count;
  minus.disabled = count === 0;
}

function change(step) {
  count = Math.max(0, count + step);
  localStorage.setItem("count", count);
  render();
}

function start() {
  const saved = Number(localStorage.getItem("count"));
  count = Number.isInteger(saved) && saved > 0 ? saved : 0;
  render();
}

document.querySelector("#plus").addEventListener("click", () => change(1));
minus.addEventListener("click", () => change(-1));
start();
%%check
const v = () => [$("#value").textContent, $("#minus").disabled];
T.same(v(), ["0", true], "Сначала 0, «минус» отключён");
T.click("#plus"); T.click("#plus");
T.same(v(), ["2", false], "Два раза «плюс»");
T.same(localStorage.getItem("count"), "2", "Число сохраняется под ключом count");
T.click("#minus"); T.click("#minus");
T.same(v(), ["0", true], "Вернулись к нулю");
localStorage.setItem("count", "7"); start();
T.same(v(), ["7", false], "start() читает сохранённое");
T.click("#plus");
T.same(v(), ["8", false], "После start() один щелчок — это +1: обработчики вешай один раз");
localStorage.setItem("count", "мусор"); start();
T.same(v(), ["0", true], "Мусор в хранилище — 0");
localStorage.clear(); start();
T.same(v(), ["0", true], "Пустое хранилище — 0");
%%hint Одна функция render рисует число и состояние кнопки.
%%hint Number("мусор") — NaN; Number(null) — 0.
=== Модуль 5. Проект
== modules | Модули, инструменты, TypeScript
Файл — модуль: наружу видно только то, что он отдал.

```
// fuel.js
export const LIMIT = 100;
export function refuel() { … }
export default class Tank { … }

// app.js
import Tank, { LIMIT, refuel } from "./fuel.js";
const { draw } = await import("./chart.js");   // загрузить, когда понадобится
```

В HTML: `<script type="module" src="app.js">`. Модуль выполняется один раз, строгий режим в нём включён, переменные не попадают в `window`.

Что вокруг языка:

- **npm** — библиотеки; `package.json` — список, `package-lock.json` — точные версии, его хранят в git;
- **Vite** — сервер разработки и сборка;
- **ESLint** — находит ошибки, **Prettier** — оформляет;
- **Vitest** — тесты, **Playwright** — проверка в настоящем браузере;
- **Node.js** — JavaScript вне браузера: там нет `document`, зато есть файлы.

**TypeScript** добавляет типы и ловит ошибки до запуска:

```
type Ship = { id: number; name: string; fuel?: number };
function title(ship: Ship): string { return ship.name; }
```

Типы исчезают при сборке: данные с сервера всё равно нужно проверять во время работы.

Рамку — React, Vue, Svelte — учи **после** самого языка: без замыканий, промисов и событий она останется магией.

## Как выбирать библиотеку
Сначала проверь, не умеет ли этого браузер: даты форматирует `Intl`, окна — `<dialog>`, копирование — `structuredClone`. Потом смотри на размер, дату последнего выпуска, число открытых ошибок и лицензию.

`import()` загружает модуль по требованию: тяжёлый редактор придёт, только когда его откроют. Уязвимости в зависимостях покажет `npm audit`, точные версии поставит `npm ci`.
? Проверит ли TypeScript, что сервер прислал верные данные?
( ) Да, типы проверяются всегда
(*) Нет, во время работы типов уже нет
! Нужна проверка в коде: вручную или библиотекой вроде Zod.
? Зачем хранить package-lock.json в git?
(*) Чтобы у всех стояли одинаковые версии библиотек
( ) Чтобы ускорить сайт
( ) Не нужно, это временный файл
! Без него завтрашняя установка может отличаться от сегодняшней.
>> Свой модуль событий | 30
До модулей данные прятали функцией. Сделай `createBus()`, возвращающий `{ on, emit }`: `on(name, fn)` подписывает и возвращает функцию отписки, `emit(name, data)` вызывает подписчиков по порядку. Ошибка одного не мешает остальным: `emit` возвращает массив ошибок.
%%start
function createBus() {
}
%%solution
function createBus() {
  const subs = new Map();
  return {
    on(name, fn) {
      if (!subs.has(name)) subs.set(name, new Set());
      subs.get(name).add(fn);
      return () => subs.get(name).delete(fn);
    },
    emit(name, data) {
      const errors = [];
      for (const fn of [...(subs.get(name) ?? [])]) {
        try {
          fn(data);
        } catch (error) {
          errors.push(error);
        }
      }
      return errors;
    },
  };
}
%%check
const bus = createBus(), got = [];
const off = bus.on("start", (d) => got.push(["a", d]));
bus.on("start", () => { throw new Error("сбой"); });
bus.on("start", (d) => got.push(["b", d]));
const errors = bus.emit("start", 1);
T.same(got, [["a", 1], ["b", 1]], "Событие получают все по порядку, несмотря на сбой");
assert(errors.length === 1 && errors[0].message === "сбой", "emit возвращает массив ошибок");
off();
bus.emit("start", 2);
T.same(got.slice(2), [["b", 2]], "После отписки первый молчит");
T.same(bus.emit("нет такого", 1), [], "Без подписчиков — пустой массив");
T.same(createBus().emit("start", 3).length + got.length, 3, "Шины независимы");
T.same(Object.keys(bus).sort(), ["emit", "on"], "Наружу — только on и emit");
%%hint Map: имя события → Set функций.
%%hint try/catch — вокруг каждого вызова fn.
== exam | Экзамен: список задач
Небольшое приложение, в котором есть всё: состояние, отрисовка, события, форма, хранение.

Порядок: сначала `state` и `render()`, потом добавление, потом отметка и удаление, в конце — фильтр и хранение. После каждого шага нажимай «Выполнить» и пробуй руками.

Проверяется **поведение**, а не устройство кода: пиши как удобно.
>> Логика отдельно от экрана | 25
Начни с чистых функций, которые не меняют исходный массив задач `{ id, text, done }`: `add(tasks, text)` — новая задача в конце, `id` на 1 больше наибольшего (первая — 1), пустой текст не добавляется; `toggle(tasks, id)`; `remove(tasks, id)`; `view(tasks, filter)` — `"all"`, `"open"` или `"done"`.
%%start
const add = (tasks, text) => tasks;
const toggle = (tasks, id) => tasks;
const remove = (tasks, id) => tasks;
const view = (tasks, filter) => tasks;
%%solution
function add(tasks, text) {
  const clean = text.trim();
  if (!clean) return tasks;
  const id = Math.max(0, ...tasks.map((t) => t.id)) + 1;
  return [...tasks, { id, text: clean, done: false }];
}

const toggle = (tasks, id) => tasks.map((t) => (t.id === id ? { ...t, done: !t.done } : t));
const remove = (tasks, id) => tasks.filter((t) => t.id !== id);
const view = (tasks, filter) => tasks.filter((t) => filter === "all" || t.done === (filter === "done"));
%%check
const a = add([], " Заправить ");
T.same(a, [{ id: 1, text: "Заправить", done: false }], "Первая задача: id 1, текст без пробелов по краям");
const b = add([{ id: 5, text: "x", done: true }, { id: 2, text: "y", done: false }], "z");
T.same(b.at(-1), { id: 6, text: "z", done: false }, "id на 1 больше наибольшего");
T.same(add(a, "   "), a, "Пустой текст не добавляется");
const copy = structuredClone(b);
T.same(toggle(b, 2).map((t) => t.done), [true, true, false], "toggle меняет одну задачу");
T.same(toggle(b, 5)[0].done, false, "toggle снимает отметку");
T.same(remove(b, 5).map((t) => t.id), [2, 6]);
T.same(b, copy, "Исходный массив и задачи в нём не меняй");
T.same([view(b, "all"), view(b, "open"), view(b, "done")].map((x) => x.map((t) => t.id)), [[5, 2, 6], [2, 6], [5]]);
%%hint Math.max(0, ...ids) + 1 работает и на пустом списке.
%%hint toggle: map и { ...t, done: !t.done }
>> Приложение целиком | 50
- Отправка `#form` добавляет задачу из поля `text`; поле очищается, пустое не добавляется.
- Каждая задача — `li` в `#list`: флажок, текст и кнопка `.del`. Выполненная — с классом `done`.
- `#left` — число **невыполненных** задач.
- Кнопки `[data-filter]` (`all`, `open`, `done`) фильтруют; у выбранной `aria-pressed="true"`, у остальных `"false"`.
- Список хранится в `localStorage` под ключом `tasks`; `start()` загружает его и рисует.
%%page
<form id="form"><input name="text" aria-label="Задача"><button>Добавить</button></form>
<div>
  <button data-filter="all">Все</button>
  <button data-filter="open">Открытые</button>
  <button data-filter="done">Готовые</button>
</div>
<ul id="list"></ul>
<p>Осталось: <b id="left"></b></p>
%%start
function start() {
}

start();
%%solution
const form = document.querySelector("#form");
const list = document.querySelector("#list");
const filters = [...document.querySelectorAll("[data-filter]")];
let tasks = [];
let filter = "all";

function row(task) {
  const li = document.createElement("li");
  li.dataset.id = task.id;
  li.classList.toggle("done", task.done);
  const box = document.createElement("input");
  box.type = "checkbox";
  box.checked = task.done;
  const label = document.createElement("label");
  label.append(box, " " + task.text);
  const del = document.createElement("button");
  del.className = "del";
  del.textContent = "✕";
  del.setAttribute("aria-label", "Удалить");
  li.append(label, del);
  return li;
}

function render() {
  list.replaceChildren(...tasks.filter((t) => filter === "all" || t.done === (filter === "done")).map(row));
  document.querySelector("#left").textContent = tasks.filter((t) => !t.done).length;
  for (const b of filters) b.setAttribute("aria-pressed", b.dataset.filter === filter);
}

function save(next) {
  tasks = next;
  localStorage.setItem("tasks", JSON.stringify(tasks));
  render();
}

function start() {
  try {
    const saved = JSON.parse(localStorage.getItem("tasks"));
    tasks = Array.isArray(saved) ? saved : [];
  } catch {
    tasks = [];
  }
  render();
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = new FormData(form).get("text").trim();
  if (!text) return;
  form.reset();
  save([...tasks, { id: Math.max(0, ...tasks.map((t) => t.id)) + 1, text, done: false }]);
});

const idOf = (el) => Number(el.closest("li").dataset.id);

list.addEventListener("change", (event) => {
  const id = idOf(event.target);
  save(tasks.map((t) => (t.id === id ? { ...t, done: event.target.checked } : t)));
});

list.addEventListener("click", (event) => {
  const del = event.target.closest(".del");
  if (del) save(tasks.filter((t) => t.id !== idOf(del)));
});

for (const b of filters) {
  b.addEventListener("click", () => {
    filter = b.dataset.filter;
    render();
  });
}

start();
%%check
const add = (v) => { $("#form [name=text]").value = v; T.submit("#form"); };
const texts = () => $$("#list > li").map((li) => li.textContent.replace("✕", "").trim());
const left = () => $("#left").textContent;
T.same([texts(), left()], [[], "0"], "Сначала список пуст");
add("Заправить"); add("  "); add("<b>Взлететь</b>"); add("Сесть");
T.same([texts(), left()], [["Заправить", "<b>Взлететь</b>", "Сесть"], "3"], "Добавлены три задачи, пустая — нет, текст показан как есть");
T.same($("#form [name=text]").value, "", "Поле очищается");
T.click($$("#list input[type=checkbox]")[1]);
T.same([left(), $$("#list li").map((x) => x.classList.contains("done"))], ["2", [false, true, false]], "Отметка: класс done и счётчик");
T.click("[data-filter=open]");
T.same(texts(), ["Заправить", "Сесть"], "Фильтр «Открытые»");
T.same($$("[data-filter]").map((b) => b.getAttribute("aria-pressed")), ["false", "true", "false"], "aria-pressed у кнопок фильтра");
T.click($$("#list .del")[1]);
T.same([texts(), left()], [["Заправить"], "1"], "Удаление в отфильтрованном списке убирает именно эту задачу");
T.click("[data-filter=done]");
T.same(texts(), ["<b>Взлететь</b>"], "Фильтр «Готовые»");
T.click("[data-filter=all]");
const before = texts();
$("#list").replaceChildren(); start();
T.same([texts(), left()], [before, "1"], "start() восстанавливает список из localStorage");
T.same($$("#list li").map((x) => x.classList.contains("done")), [false, true], "Отметки тоже сохраняются");
add("Ещё");
T.same(texts().length, 3, "После start() отправка добавляет одну задачу: обработчики вешай один раз");
localStorage.setItem("tasks", "{сломано"); start();
T.same(texts(), [], "Сломанное хранилище — пустой список, а не ошибка");
%%hint Одно состояние и одна функция render, которая рисует всё.
%%hint Обработчики щелчков повесь на #list один раз — строки перерисовываются.
