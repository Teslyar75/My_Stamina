=== Модуль 1. SOLID
== why | Зачем нужны принципы и паттерны
Код чаще читают и меняют, чем пишут. Хороший дизайн делает **следующую** правку дешёвой.

Два слова, на которых держится остальное:

- **связность** (cohesion) — насколько части одного модуля заняты общим делом. Чем выше, тем лучше;
- **зацепление** (coupling) — насколько модули зависят от внутренностей друг друга. Чем ниже, тем лучше.

Признаки, что дизайн мешает:

- одна правка тянет за собой изменения в десяти файлах;
- исправил здесь — сломалось там;
- класс нельзя проверить без базы, сети и часов;
- функция принимает флаг, чтобы делать две разные вещи.

**SOLID** — пять принципов, как резать код на части. **Паттерн** — проверенное решение типовой задачи с общим именем: сказал «здесь стратегия» — и коллега понял схему.

Главное правило: сначала проблема, потом паттерн. Паттерн, поставленный «на вырост», добавляет классы, но не пользу.

В этом курсе код на Python. Интерфейс здесь — `ABC` с `@abstractmethod` или `Protocol`; часто хватает обычной функции.

```
from abc import ABC, abstractmethod

class Engine(ABC):
    @abstractmethod
    def thrust(self) -> int: ...

Engine()      # TypeError: абстрактный класс создать нельзя
```

## Как понять, что стало лучше
Представь три ближайшие правки, о которых уже говорят: новый способ оплаты, другой формат, ещё одна проверка. Сколько файлов придётся тронуть для каждой? Хороший дизайн уменьшает это число, а не увеличивает количество классов.

Рефакторинг делают под защитой тестов и маленькими шагами: сначала изменить форму, не меняя поведения, потом добавить новое.
? Какой код легче менять?
(*) Слабое зацепление, высокая связность
( ) Сильное зацепление, низкая связность
( ) Сильное зацепление, высокая связность
! Модуль занят одним делом и мало знает о чужих внутренностях — правка остаётся внутри него.
? Когда стоит вводить паттерн?
( ) В начале проекта, чтобы был запас
(*) Когда видна проблема, которую он решает
( ) Когда класс длиннее 50 строк
! Лишняя абстракция тоже стоит денег: её читают, поддерживают и обходят.
>> Первый интерфейс | 15
Сделай абстрактный класс `Engine` с абстрактным методом `thrust()` и два двигателя: `IonEngine` (тяга 5) и `PlasmaEngine` (тяга 40). Функция `total_thrust(engines)` складывает тягу всех двигателей и не спрашивает, какого они типа.
%%start
from abc import ABC, abstractmethod

class Engine:
    ...

def total_thrust(engines):
    ...
%%solution
from abc import ABC, abstractmethod

class Engine(ABC):
    @abstractmethod
    def thrust(self):
        ...

class IonEngine(Engine):
    def thrust(self):
        return 5

class PlasmaEngine(Engine):
    def thrust(self):
        return 40

def total_thrust(engines):
    return sum(e.thrust() for e in engines)
%%check
try:
    Engine()
except TypeError:
    pass
else:
    raise AssertionError("Engine должен быть абстрактным: создать его нельзя")
assert issubclass(IonEngine, Engine) and issubclass(PlasmaEngine, Engine), "Двигатели наследуют Engine"
assert total_thrust([IonEngine(), PlasmaEngine()]) == 45, "Ионный и плазменный вместе дают 45"
class _New(Engine):
    def thrust(self):
        return 100
assert total_thrust([_New(), IonEngine()]) == 105, "Новый двигатель должен работать без правки total_thrust"
%%forbid isinstance|type\( :: Не спрашивай тип — вызови метод
%%hint Наследуй Engine от ABC и пометь thrust декоратором @abstractmethod.
%%hint sum(e.thrust() for e in engines)
== srp | S — единственная ответственность
**Single Responsibility**: у модуля одна причина для изменения. Причина — это *люди и требования*, а не «одна функция на класс».

```
class Report:
    def total(self): ...         # меняет бухгалтерия
    def to_html(self): ...       # меняет дизайнер
    def save(self, path): ...    # меняет администратор
```

Три заказчика правят один класс и мешают друг другу. Разделим: расчёт, оформление и хранение живут отдельно, а собирает их короткая функция сверху.

Проверка на словах: опиши класс одним предложением. Если в нём есть «и», «а также» — вероятно, обязанностей две.

Перегиб тоже бывает: десять классов по одной строке, между которыми надо прыгать, хуже одного понятного.

## Как делить уже написанное
Выпиши методы класса и поля, которыми пользуется каждый. Если методы распались на две группы с **разными** полями, это два класса, случайно живущие вместе.

Полезный вопрос: кто придёт с просьбой изменить этот код? Два разных человека — две обязанности.
? Что означает «одна ответственность»?
( ) В классе один публичный метод
( ) Класс не длиннее одного экрана
(*) У класса одна причина для изменения
! У класса может быть много методов, если все они меняются по одной и той же причине.
? Класс User хранит имя, проверяет пароль и отправляет письма. Что вынести первым?
( ) Имя
(*) Отправку писем
( ) Ничего
! Почта меняется вместе с почтовым сервисом и не связана с данными пользователя.
>> Раздели отчёт | 25
Класс `FuelReport` и считает, и оформляет, и сохраняет. Раздели его:

- `fuel_total(entries)` — сумма литров из пар `(корабль, литры)`;
- `format_report(entries)` — текст: строки `Orion: 30`, последней — `Всего: 42`;
- `save_text(text, write)` — передаёт текст функции `write`.
%%start
class FuelReport:
    def __init__(self, entries):
        self.entries = entries

    def make(self, path):
        total = 0
        lines = []
        for ship, litres in self.entries:
            total += litres
            lines.append(f"{ship}: {litres}")
        lines.append(f"Всего: {total}")
        with open(path, "w") as f:
            f.write("\n".join(lines))
%%solution
def fuel_total(entries):
    return sum(litres for _ship, litres in entries)

def format_report(entries):
    lines = [f"{ship}: {litres}" for ship, litres in entries]
    lines.append(f"Всего: {fuel_total(entries)}")
    return "\n".join(lines)

def save_text(text, write):
    write(text)
%%check
data = [("Orion", 30), ("Vega", 12)]
assert fuel_total(data) == 42, "Сумма должна быть 42"
assert fuel_total([]) == 0, "Пустой список → 0"
assert format_report(data) == "Orion: 30\nVega: 12\nВсего: 42", "Проверь вид отчёта"
box = []
save_text("текст", box.append)
assert box == ["текст"], "save_text вызывает write один раз и передаёт ему текст"
%%forbid open\( :: Файл открывает вызывающий код: save_text получает готовую функцию write
%%hint format_report может вызвать fuel_total: расчёт остаётся в одном месте.
%%hint save_text(text, write) — это одна строка: write(text).
%%after Теперь расчёт проверяется без диска, а сохранить можно в файл, в сеть или в список.
== ocp | O — открытость и закрытость
**Open/Closed**: добавляем новое поведение **новым кодом**, а не правкой старого.

```
def price(kind, base):
    if kind == "student":
        return base * 0.5
    elif kind == "veteran":
        return base * 0.7
    ...                          # каждая скидка — правка этой функции
```

Точка расширения вместо цепочки:

```
DISCOUNTS = {"student": 0.5, "veteran": 0.7}     # данные
def price(kind, base):
    return base * DISCOUNTS.get(kind, 1)
```

Если различается не число, а поведение, точкой расширения станет функция или класс с общим методом.

Закрыть код от всех изменений невозможно. Закрываем от тех, которые **уже повторялись**: первый раз пишем просто, на втором-третьем похожем `elif` выделяем точку расширения.

## Где точка расширения живёт
Словарь или реестр «имя → обработчик» — самая дешёвая точка: новое поведение добавляется строкой, а не правкой условия. Дальше по цене идут функции-параметры, затем классы с общим интерфейсом, затем подключаемые модули.

Проверка: можно ли добавить вариант, ни разу не открыв старый файл с логикой?
? Главный признак нарушения OCP?
( ) В классе есть приватные поля
( ) Функция возвращает None
(*) Каждый новый вид требует ещё одной ветки в старой функции
! Растущая цепочка if/elif по типу — место для точки расширения.
>> Расширяемые фигуры | 25
Функция `total_area(shapes)` знает все фигуры в лицо. Перенеси расчёт в сами фигуры: у `Square(side)` и `Rect(w, h)` будет метод `area()`, а `total_area` просто сложит. Проверка добавит свою фигуру, не трогая твой код.
%%start
class Square:
    def __init__(self, side):
        self.side = side

class Rect:
    def __init__(self, w, h):
        self.w, self.h = w, h

def total_area(shapes):
    total = 0
    for s in shapes:
        if isinstance(s, Square):
            total += s.side ** 2
        elif isinstance(s, Rect):
            total += s.w * s.h
    return total
%%solution
class Square:
    def __init__(self, side):
        self.side = side

    def area(self):
        return self.side ** 2

class Rect:
    def __init__(self, w, h):
        self.w, self.h = w, h

    def area(self):
        return self.w * self.h

def total_area(shapes):
    return sum(s.area() for s in shapes)
%%check
assert total_area([Square(3), Rect(2, 5)]) == 19, "Квадрат 3 и прямоугольник 2×5 дают 19"
class _Triangle:
    def area(self):
        return 6
assert total_area([_Triangle(), Square(1)]) == 7, "Новая фигура должна работать без правки total_area"
%%forbid isinstance|type\( :: Пусть фигура сама знает свою площадь
%%hint Каждой фигуре — метод area().
%%hint return sum(s.area() for s in shapes)
== lsp | L — подстановка Лисков
**Liskov Substitution**: наследник можно поставить вместо родителя, и вызывающий код **не заметит** разницы.

Наследник обязан:

- принимать всё, что принимал родитель (не ужесточать требования);
- обещать не меньше (не возвращать `None` там, где было число);
- не бросать новых неожиданных исключений;
- сохранять правила родителя.

Знаменитый пример: квадрат — прямоугольник?

```
class Rect:
    def set_width(self, w): self.w = w
    def set_height(self, h): self.h = h

class Square(Rect):
    def set_width(self, w): self.w = self.h = w     # меняет и высоту!

def stretch(r):
    r.set_width(5); r.set_height(4)
    assert r.w * r.h == 20        # на Square падает
```

В геометрии — да, а в коде — нет: изменяемый `Rect` обещал, что стороны независимы. Решения: сделать фигуры неизменяемыми или дать им общий интерфейс `area()` без наследования друг от друга.

Запах нарушения: `raise NotImplementedError` в наследнике и проверки `isinstance` у вызывающего.

## Проверить тестом
Напиши набор тестов для родителя и прогони его для каждого наследника. Упал хоть один — подстановка нарушена.

Частый случай в работе: список «только для чтения», унаследованный от обычного, бросает ошибку в `append`. Вызывающий об этом не просил и не знает. Честнее дать ему меньший интерфейс, где `append` просто нет.
? Penguin наследует Bird и в fly() бросает исключение. Что не так?
(*) Код, который работает с любой Bird, упадёт на пингвине
( ) Исключения нельзя бросать в методах
( ) У пингвина нет крыльев
! Bird обещал уметь летать. Умение летать стоит вынести в отдельный интерфейс.
? Метод родителя принимает любое целое, а наследник — только положительное. Это нарушение?
( ) Нет, наследник вправе уточнять
(*) Да, требования к входу ужесточились
! Вызывающий код передаст -1, как разрешал родитель, и сломается.
>> Честная иерархия | 25
`Probe` не умеет перевозить людей, но унаследовал `board` и бросает исключение. Перестрой: у базового `Ship` остаётся только `fly()`, а `board(n)` появляется у `CrewShip(Ship)`. `Shuttle` — пилотируемый, `Probe` — нет. `board_all(ships, n)` получает только пилотируемые корабли и возвращает общее число мест, занятых людьми.
%%start
class Ship:
    def fly(self):
        return "в пути"

    def board(self, n):
        return n

class Shuttle(Ship):
    pass

class Probe(Ship):
    def board(self, n):
        raise NotImplementedError("зонд без экипажа")

def board_all(ships, n):
    return sum(s.board(n) for s in ships)
%%solution
class Ship:
    def fly(self):
        return "в пути"

class CrewShip(Ship):
    def board(self, n):
        return n

class Shuttle(CrewShip):
    pass

class Probe(Ship):
    pass

def board_all(ships, n):
    return sum(s.board(n) for s in ships)
%%check
assert not hasattr(Ship, "board"), "Базовый Ship не должен обещать board"
assert not hasattr(Probe, "board"), "У Probe не должно быть board"
assert issubclass(CrewShip, Ship) and issubclass(Shuttle, CrewShip), "Shuttle → CrewShip → Ship"
assert issubclass(Probe, Ship) and not issubclass(Probe, CrewShip), "Probe — корабль, но не пилотируемый"
assert Probe().fly() == Shuttle().fly() == "в пути", "Летать умеют все"
assert board_all([Shuttle(), Shuttle()], 3) == 6, "Два шаттла по 3 человека — 6"
%%forbid NotImplementedError|isinstance :: Наследник не должен отказываться от обещаний родителя
%%hint Вынеси board в промежуточный класс CrewShip.
%%hint class Shuttle(CrewShip), class Probe(Ship).
== isp | I — разделение интерфейсов
**Interface Segregation**: клиент не должен зависеть от методов, которыми не пользуется.

```
class Machine(ABC):          # «толстый» интерфейс
    def print(self, doc): ...
    def scan(self): ...
    def fax(self, doc): ...

class SimplePrinter(Machine):
    def fax(self, doc): raise NotImplementedError      # вынужденная заглушка
```

Режем по ролям: `Printer`, `Scanner`, `Fax`. Многофункциональное устройство реализует несколько.

В Python удобен `Protocol`: он описывает, **что нужно функции**, и класс не обязан его наследовать.

```
from typing import Protocol

class CanScan(Protocol):
    def scan(self) -> str: ...

def archive(device: CanScan): ...      # подойдёт любой, у кого есть scan
```

Интерфейс принадлежит тому, кто им пользуется, а не тому, кто его реализует.

## Признак раздутого интерфейса
Чтобы проверить одну функцию, ты пишешь подделку из десяти методов, девять из которых пустые. Функции нужен был один: опиши его отдельным `Protocol`.

То же правило для данных: функция, которой нужен адрес почты, должна получить адрес, а не весь объект пользователя.
? Что подсказывает, что интерфейс «толстый»?
( ) У него длинное имя
(*) Реализации вынуждены писать пустые методы-заглушки
( ) Его реализуют больше трёх классов
! Заглушка означает: класс обещал то, чего не умеет.
>> Роли вместо комбайна | 25
Раздели `Machine` на два абстрактных класса: `Printer` с `print_doc(doc)` и `Scanner` с `scan()`. Затем сделай `LaserPrinter` (только печать: возвращает `"печать: <doc>"`) и `Combo` (печатает так же и сканирует: `"скан"`).
%%start
from abc import ABC, abstractmethod

class Machine(ABC):
    @abstractmethod
    def print_doc(self, doc): ...
    @abstractmethod
    def scan(self): ...
%%solution
from abc import ABC, abstractmethod

class Printer(ABC):
    @abstractmethod
    def print_doc(self, doc): ...

class Scanner(ABC):
    @abstractmethod
    def scan(self): ...

class LaserPrinter(Printer):
    def print_doc(self, doc):
        return f"печать: {doc}"

class Combo(Printer, Scanner):
    def print_doc(self, doc):
        return f"печать: {doc}"

    def scan(self):
        return "скан"
%%check
for cls in (Printer, Scanner):
    try:
        cls()
    except TypeError:
        pass
    else:
        raise AssertionError(f"{cls.__name__} должен быть абстрактным")
assert LaserPrinter().print_doc("карта") == "печать: карта", "LaserPrinter печатает"
assert not hasattr(LaserPrinter, "scan"), "LaserPrinter не должен уметь scan"
c = Combo()
assert isinstance(c, Printer) and isinstance(c, Scanner), "Combo играет обе роли"
assert c.scan() == "скан" and c.print_doc("x") == "печать: x", "Combo печатает и сканирует"
%%hint Два класса ABC, в каждом по одному абстрактному методу.
%%hint class Combo(Printer, Scanner)
== dip | D — инверсия зависимостей
**Dependency Inversion**: правила бизнеса не зависят от деталей (базы, почты, часов). И те и другие зависят от абстракции.

```
class Orders:
    def __init__(self):
        self.db = MySql("10.0.0.5")       # деталь зашита внутрь
```

Проверить `Orders` без живой базы нельзя, сменить базу — переписать класс. Переворачиваем: `Orders` говорит, **что ему нужно**, а деталь дают снаружи.

```
class Orders:
    def __init__(self, store):            # всё, у чего есть save()
        self.store = store

Orders(MySqlStore())     # в работе
Orders(FakeStore())      # в тесте
```

- **Внедрение зависимостей** (DI) — приём: передать готовый объект через конструктор.
- **Инверсия зависимостей** (DIP) — принцип: интерфейс задаёт верхний слой, нижний подстраивается.

Собирают всё в одном месте — в **корне композиции**, обычно в `main()`. Контейнер зависимостей для этого не обязателен.

## Как это выглядит в тесте
```
class FakeClock:
    def now(self): return 1000

orders = Orders(repo=MemoryRepo(), clock=FakeClock())
```

Ни базы, ни ожидания: тест идёт миллисекунды и всегда даёт один ответ. Если для проверки правила приходится подменять модули хитрыми способами, зависимость спрятана, её пора вынести в конструктор.
? Чем DI отличается от DIP?
( ) Это одно и то же
( ) DI — для Java, DIP — для Python
(*) DI — способ передать зависимость, DIP — правило, куда смотрят зависимости
! Можно внедрить через конструктор конкретный MySql — DI есть, а инверсии нет.
? Где создавать конкретные объекты (базу, почту)?
(*) В одном месте на входе в программу
( ) В каждом классе, где они нужны
( ) В глобальных переменных модулей
! Корень композиции знает все детали, поэтому остальному коду знать их не нужно.
>> Часы снаружи | 25
`Greeter` сам смотрит на часы, поэтому проверить его можно только в нужное время суток. Передай ему в конструктор функцию `clock`, которая возвращает час (0–23). `greet()` отвечает `"Доброе утро"` до 12 часов и `"Добрый день"` — начиная с 12.
%%start
import datetime

class Greeter:
    def greet(self):
        hour = datetime.datetime.now().hour
        return "Доброе утро" if hour < 12 else "Добрый день"
%%solution
class Greeter:
    def __init__(self, clock):
        self.clock = clock

    def greet(self):
        return "Доброе утро" if self.clock() < 12 else "Добрый день"
%%check
assert Greeter(lambda: 8).greet() == "Доброе утро", "В 8 часов — утро"
assert Greeter(lambda: 12).greet() == "Добрый день", "В 12 часов — уже день"
hours = iter([9, 15])
g = Greeter(lambda: next(hours))
assert (g.greet(), g.greet()) == ("Доброе утро", "Добрый день"), "Спрашивай часы при каждом greet(), а не один раз в конструкторе"
%%forbid datetime|time\. :: Время приходит снаружи — из clock
%%hint def __init__(self, clock): self.clock = clock
%%hint В greet() вызови self.clock().
>> Сервис без деталей | 30
`Alarm(sensor, notifiers, limit)`: `check()` берёт `sensor.read()`; если значение **больше** `limit`, каждому из `notifiers` вызывает `send("Перегрев: <значение>")` и возвращает `True`, иначе `False`. Никаких конкретных датчиков и почты внутри.
%%start
class Alarm:
    ...
%%solution
class Alarm:
    def __init__(self, sensor, notifiers, limit):
        self.sensor = sensor
        self.notifiers = notifiers
        self.limit = limit

    def check(self):
        value = self.sensor.read()
        if value <= self.limit:
            return False
        for n in self.notifiers:
            n.send(f"Перегрев: {value}")
        return True
%%check
class _S:
    def __init__(self, v): self.v, self.calls = v, 0
    def read(self):
        self.calls += 1
        return self.v
class _N:
    def __init__(self): self.got = []
    def send(self, text): self.got.append(text)
a, b, s = _N(), _N(), _S(90)
assert Alarm(s, [a, b], 80).check() is True, "90 > 80 — тревога"
assert a.got == b.got == ["Перегрев: 90"], "Сообщение получает каждый"
assert s.calls == 1, "Читай датчик один раз: второе чтение может дать другое число"
c = _N()
assert Alarm(_S(80), [c], 80).check() is False and c.got == [], "Ровно на границе тревоги нет"
%%hint Сохрани все три зависимости в конструкторе.
%%hint Прочитай датчик один раз в переменную value.
=== Модуль 2. Порождающие паттерны
== factory_method | Фабричный метод
**Factory Method**: базовый класс описывает общий ход работы, а **какой объект создать**, решает наследник.

```
class Logistics(ABC):
    @abstractmethod
    def create_transport(self): ...        # фабричный метод

    def deliver(self, cargo):              # общий ход работы
        return self.create_transport().carry(cargo)

class SeaLogistics(Logistics):
    def create_transport(self):
        return Ship()
```

Когда нужен: общий алгоритм есть, а тип создаваемого объекта заранее неизвестен.

В Python часто достаточно **простой фабрики** — функции или словаря «имя → класс». Класс сам по себе вызываемый, его можно хранить и передавать.

```
PARSERS = {"json": JsonParser, "csv": CsvParser}
parser = PARSERS[kind]()
```

## Где встречается
Рамки для тестов создают объекты проверки, наследники страницы в веб-рамке решают, какую форму показать, `logging` позволяет подменить класс записи.

Не путай с простой функцией-фабрикой: у фабричного метода вокруг создания есть **общий ход работы**, который не меняется. Если хода нет, наследование не нужно.
? Кто решает, какой объект создать, в фабричном методе?
( ) Вызывающий код, передавая флаг
(*) Наследник, переопределяя метод
( ) Глобальная переменная
! Базовый класс вызывает create_...(), не зная конкретного типа.
>> Реестр парсеров | 25
Сделай простую фабрику с регистрацией: `register(name, cls)` запоминает класс, `create(name)` возвращает **новый** объект. На незнакомое имя — `ValueError` с этим именем в тексте.
%%start
def register(name, cls):
    ...

def create(name):
    ...
%%solution
_registry = {}

def register(name, cls):
    _registry[name] = cls

def create(name):
    if name not in _registry:
        raise ValueError(f"Неизвестный тип: {name}")
    return _registry[name]()
%%check
class _A: pass
class _B: pass
register("a", _A)
register("b", _B)
assert isinstance(create("a"), _A) and isinstance(create("b"), _B), "create возвращает объект нужного класса"
assert create("a") is not create("a"), "Каждый вызов create — новый объект"
try:
    create("zzz")
except ValueError as e:
    assert "zzz" in str(e), "Назови в ошибке незнакомое имя"
else:
    raise AssertionError("На незнакомое имя нужен ValueError")
%%forbid \bif\b.*==|elif :: Без цепочки сравнений: храни классы в словаре
%%hint Словарь: имя → класс.
%%hint _registry[name]() — достать класс и вызвать его.
>> Логистика | 25
Базовый `Logistics` уже умеет `deliver`. Допиши `Truck` и `Ship` (метод `carry(cargo)` возвращает `"грузовик везёт <cargo>"` и `"корабль везёт <cargo>"`) и наследников `RoadLogistics`, `SeaLogistics`, которые переопределяют только `create_transport`.
%%start
from abc import ABC, abstractmethod

class Logistics(ABC):
    @abstractmethod
    def create_transport(self): ...

    def deliver(self, cargo):
        return self.create_transport().carry(cargo)
%%solution
from abc import ABC, abstractmethod

class Logistics(ABC):
    @abstractmethod
    def create_transport(self): ...

    def deliver(self, cargo):
        return self.create_transport().carry(cargo)

class Truck:
    def carry(self, cargo):
        return f"грузовик везёт {cargo}"

class Ship:
    def carry(self, cargo):
        return f"корабль везёт {cargo}"

class RoadLogistics(Logistics):
    def create_transport(self):
        return Truck()

class SeaLogistics(Logistics):
    def create_transport(self):
        return Ship()
%%check
assert RoadLogistics().deliver("руду") == "грузовик везёт руду", "Дорога — грузовик"
assert SeaLogistics().deliver("руду") == "корабль везёт руду", "Море — корабль"
for c in (RoadLogistics, SeaLogistics):
    assert issubclass(c, Logistics), "Наследуй Logistics"
    assert "deliver" not in vars(c), "deliver остаётся общим — переопредели только create_transport"
%%hint Наследник возвращает объект: return Truck().
%%hint deliver трогать не нужно.
== abstract_factory | Абстрактная фабрика
**Abstract Factory** создаёт **семейство** согласованных объектов: все детали из одного набора.

```
class UiFactory(ABC):
    def button(self): ...
    def checkbox(self): ...

class DarkUi(UiFactory): ...       # тёмная кнопка и тёмный флажок
class LightUi(UiFactory): ...

def build_form(ui: UiFactory):     # не знает, какая тема
    return [ui.button(), ui.checkbox()]
```

Смысл — **нельзя перемешать**: тёмная кнопка не встретится со светлым флажком.

- Легко добавить новое семейство: один новый класс.
- Трудно добавить новый вид изделия: правка во всех фабриках.

Отличие от фабричного метода: там один метод и наследование, здесь — отдельный объект с набором методов.

## Пример из жизни
Программа умеет работать с двумя облаками. Фабрика каждого создаёт хранилище, очередь и журнал, которые подходят друг другу. Код выше говорит «дай очередь» и не знает, чьё это облако. В тестах подставляют третью фабрику — всё в памяти.

Если семейство одно и второго не предвидится, это лишний слой.
? Что даёт абстрактная фабрика?
(*) Гарантию, что объекты взяты из одного семейства
( ) Один объект на всю программу
( ) Пошаговую сборку сложного объекта
! Клиент получает одну фабрику и берёт все детали у неё.
>> Два флота | 30
Сделай фабрики `HumanFleet` и `RobotFleet` с методами `pilot()` и `ship()`: у людей — `"человек"` и `"Orion"`, у роботов — `"робот"` и `"Vega"`. Функция `launch(fleet)` возвращает строку `"<пилот> ведёт <корабль>"`.
%%start
class HumanFleet:
    ...

def launch(fleet):
    ...
%%solution
class HumanFleet:
    def pilot(self):
        return "человек"

    def ship(self):
        return "Orion"

class RobotFleet:
    def pilot(self):
        return "робот"

    def ship(self):
        return "Vega"

def launch(fleet):
    return f"{fleet.pilot()} ведёт {fleet.ship()}"
%%check
assert launch(HumanFleet()) == "человек ведёт Orion", "Люди ведут Orion"
assert launch(RobotFleet()) == "робот ведёт Vega", "Роботы ведут Vega"
class _Alien:
    def pilot(self): return "гость"
    def ship(self): return "НЛО"
assert launch(_Alien()) == "гость ведёт НЛО", "Новое семейство должно работать без правки launch"
%%forbid isinstance|\bif\b :: launch не выясняет, какая фабрика ему досталась
%%hint У обеих фабрик одинаковые методы.
%%hint f"{fleet.pilot()} ведёт {fleet.ship()}"
== builder | Строитель
**Builder** собирает сложный объект по шагам. Нужен, когда у объекта много необязательных частей или порядок сборки важен.

```
q = (Query("crew")
     .where("age > 30")
     .order_by("name")
     .limit(10)
     .build())
```

Каждый шаг возвращает `self` — получается цепочка (*fluent interface*). `build()` проверяет, что всё согласовано, и отдаёт готовый объект.

В Python длинный список необязательных параметров закрывают именованные аргументы и `dataclass`. Строитель оправдан, когда:

- шаги повторяются (много `where`);
- нужна проверка всего набора сразу;
- один процесс сборки даёт разные представления.

## Обязательное и необязательное
Обязательное проси в конструкторе строителя, остальное — методами. Тогда забыть главное нельзя.

Проверяй согласованность в `build()`: «скидка без цены» — ошибка здесь, а не через неделю при печати счёта. Полезно, если `build()` отдаёт **неизменяемый** объект: строитель можно менять дальше, а готовое не испортится.
? Почему методы строителя возвращают self?
( ) Чтобы объект нельзя было изменить
( ) Этого требует Python
(*) Чтобы шаги записывались цепочкой
! Следующий вызов идёт у того же строителя.
? Обычный объект с тремя необязательными полями. Что взять в Python?
( ) Строитель
(*) Именованные аргументы со значениями по умолчанию
( ) Абстрактную фабрику
! Строитель здесь — лишний класс: язык решает задачу сам.
>> Строитель запросов | 30
Класс `Query(table)`: `where(cond)` можно вызывать много раз, `order_by(col)` и `limit(n)` — по желанию. Все трое возвращают строитель. `build()` даёт строку SQL:

`SELECT * FROM crew WHERE age > 30 AND active = 1 ORDER BY name LIMIT 5`

Чего не задавали, того в строке нет.
%%start
class Query:
    def __init__(self, table):
        ...
%%solution
class Query:
    def __init__(self, table):
        self.table = table
        self.conds = []
        self.order = None
        self.max = None

    def where(self, cond):
        self.conds.append(cond)
        return self

    def order_by(self, col):
        self.order = col
        return self

    def limit(self, n):
        self.max = n
        return self

    def build(self):
        sql = f"SELECT * FROM {self.table}"
        if self.conds:
            sql += " WHERE " + " AND ".join(self.conds)
        if self.order is not None:
            sql += f" ORDER BY {self.order}"
        if self.max is not None:
            sql += f" LIMIT {self.max}"
        return sql
%%check
assert Query("crew").build() == "SELECT * FROM crew", "Без шагов — простой запрос"
q = Query("crew").limit(5).where("age > 30").order_by("name").where("active = 1")
assert q.build() == "SELECT * FROM crew WHERE age > 30 AND active = 1 ORDER BY name LIMIT 5", "Порядок частей в SQL не зависит от порядка вызовов"
assert Query("a").where("x").build() == "SELECT * FROM a WHERE x", "Строители не должны делить условия"
assert Query("a").limit(0).build() == "SELECT * FROM a LIMIT 0", "limit(0) — это тоже заданный предел"
%%hint Копи условия в списке, а строку собирай только в build().
%%hint " AND ".join(self.conds)
== prototype | Прототип
**Prototype** — новый объект получают **копированием** готового, а не сборкой с нуля. Удобно, когда настройка объекта дорогая или длинная, а отличия малы.

В Python всё готово в модуле `copy`:

```
import copy
b = copy.copy(a)          # поверхностная: вложенные списки общие
c = copy.deepcopy(a)      # глубокая: копируется всё внутри
```

Главная ловушка — именно общие вложенные объекты:

```
a = {"tags": ["x"]}
b = copy.copy(a)
b["tags"].append("y")
a["tags"]                 # ['x', 'y'] — изменился и оригинал
```

Для неизменяемых `dataclass` есть `dataclasses.replace(obj, поле=значение)`.

## Где пригодится
Игры: образцовый враг настроен один раз, на карту ставят копии. Документы: «создать на основе этого». Настройки: базовый набор и отличия для теста.

Копируя, реши заранее, что **не** копируется: номер, время создания, открытые соединения. Обычно им нужны новые значения, и копирование прячут в метод `clone()`.
? После b = copy.copy(a) выполнили b.items.append(1). Что с a.items?
(*) Тоже изменится: список общий
( ) Не изменится
( ) Будет ошибка
! Поверхностная копия копирует ссылку на список, а не сам список.
>> Клон корабля | 25
Добавь классу `Ship` метод `clone(**changes)`: независимая копия, в которой указанные поля заменены. Правка груза у копии не должна задевать оригинал.
%%start
class Ship:
    def __init__(self, name, cargo):
        self.name = name
        self.cargo = cargo
%%solution
import copy

class Ship:
    def __init__(self, name, cargo):
        self.name = name
        self.cargo = cargo

    def clone(self, **changes):
        new = copy.deepcopy(self)
        for key, value in changes.items():
            setattr(new, key, value)
        return new
%%check
a = Ship("Orion", ["вода"])
b = a.clone(name="Vega")
assert (b.name, b.cargo) == ("Vega", ["вода"]), "Имя заменено, груз скопирован"
b.cargo.append("руда")
assert a.cargo == ["вода"], "Груз оригинала изменился — нужна глубокая копия"
assert a.name == "Orion", "Оригинал сохраняет имя"
class _Tug(Ship): pass
assert type(_Tug("T", []).clone()) is _Tug, "Клон наследника — того же класса"
%%hint copy.deepcopy(self) сохранит класс и скопирует вложенное.
%%hint Замены: setattr(new, key, value) в цикле по changes.items().
== singleton | Одиночка и почему его ругают
**Singleton** гарантирует один экземпляр класса и общий доступ к нему.

В Python модуль и так загружается один раз, поэтому обычный «одиночка» — объект на уровне модуля:

```
# config.py
settings = Settings()
# другой файл
from config import settings
```

Почему паттерн критикуют:

- это **глобальное состояние**: любой код меняет его, и концов не найти;
- зависимость скрыта: по конструктору не видно, что класс ходит в базу;
- тесты влияют друг на друга через общий объект.

Лучше разделить два желания: «создать **один раз**» — забота `main()`, «передать всем, кому нужно» — обычное внедрение зависимости.

```
db = Database()              # один — потому что создали один раз
orders = Orders(db)
```

Часто встречается отложенное создание: `functools.lru_cache` на функции без аргументов.

## Как выбраться из одиночки
1. Оставь глобальный объект, но добавь параметр в конструктор: `def __init__(self, db=None): self.db = db or default_db`.
2. Передавай объект явно в новых местах и в тестах.
3. Когда обращений к глобальному не останется, убери значение по умолчанию.

Разумные одиночки всё же есть: журнал, настройки, прочитанные при старте и больше не меняющиеся.
? Главный недостаток одиночки?
( ) Он занимает много памяти
( ) Его нельзя создать в Python
(*) Это глобальное состояние и скрытая зависимость
! По сигнатуре не видно, от чего зависит класс, а тесты делят общий объект.
>> Один раз по требованию | 25
Функция `get_db()` создаёт `Database()` при **первом** вызове и дальше возвращает тот же объект. До первого вызова база не создаётся. Функция `reset_db()` забывает объект — она нужна тестам.
%%start
class Database:
    created = 0
    def __init__(self):
        Database.created += 1

def get_db():
    ...

def reset_db():
    ...
%%solution
class Database:
    created = 0
    def __init__(self):
        Database.created += 1

_db = None

def get_db():
    global _db
    if _db is None:
        _db = Database()
    return _db

def reset_db():
    global _db
    _db = None
%%check
assert Database.created == 0, "До первого get_db() база создаваться не должна"
a, b = get_db(), get_db()
assert isinstance(a, Database) and a is b, "Оба вызова возвращают один объект"
assert Database.created == 1, "База создана ровно один раз"
reset_db()
assert get_db() is not a and Database.created == 2, "После reset_db() — новый объект"
%%hint Храни объект в переменной модуля, сначала там None.
%%hint Можно короче: @functools.lru_cache над get_db и get_db.cache_clear() в reset_db.
=== Модуль 3. Структурные паттерны
== adapter | Адаптер
**Adapter** — переходник: превращает чужой интерфейс в тот, которого ждёт твой код.

```
class OldSensor:                    # чужая библиотека, менять нельзя
    def read_fahrenheit(self): ...

class SensorAdapter:                # наш интерфейс: celsius()
    def __init__(self, old):
        self.old = old
    def celsius(self):
        return (self.old.read_fahrenheit() - 32) * 5 / 9
```

Где применять: чужие библиотеки, старый код, два поставщика одной услуги. Адаптер ещё и **защищает**: сменится библиотека — поправишь один класс.

Адаптер меняет форму, а не смысл. Если внутри появилась новая логика — это уже другой паттерн.

## Что ещё прячет адаптер
Чужие ошибки, единицы и форматы. Библиотека бросает `HTTPError`, отдаёт центы и время строкой; адаптер превращает это в твои исключения, рубли и `datetime`. Иначе чужие правила расползутся по всей программе.

Адаптер проверяют отдельно, на записанных настоящих ответах: он — место, где чаще всего ломается после обновления.
? Зачем оборачивать платёжную библиотеку адаптером?
( ) Чтобы она работала быстрее
(*) Чтобы её смена затронула один класс
( ) Чтобы скрыть ошибки
! Весь остальной код знает только наш интерфейс.
>> Переходник для оплаты | 25
Магазин ждёт метод `pay(rubles)`, который возвращает `True` или `False`. Чужой класс `BankApi` умеет `send_payment(kopecks)` и отвечает `{"status": "OK"}` или `{"status": "FAIL"}`. Напиши `BankAdapter(api)`. `BankApi` не меняй.
%%start
class BankApi:
    def send_payment(self, kopecks):
        return {"status": "OK" if kopecks <= 100_000 else "FAIL"}

class BankAdapter:
    ...
%%solution
class BankApi:
    def send_payment(self, kopecks):
        return {"status": "OK" if kopecks <= 100_000 else "FAIL"}

class BankAdapter:
    def __init__(self, api):
        self.api = api

    def pay(self, rubles):
        answer = self.api.send_payment(round(rubles * 100))
        return answer["status"] == "OK"
%%check
assert BankAdapter(BankApi()).pay(1000) is True, "1000 рублей проходит"
assert BankAdapter(BankApi()).pay(1001) is False, "1001 рубль банк отклоняет — верни False"
class _Spy:
    def send_payment(self, k):
        self.k = k
        return {"status": "OK"}
s = _Spy()
BankAdapter(s).pay(19.99)
assert s.k == 1999 and isinstance(s.k, int), "19.99 рубля — это ровно 1999 копеек, целым числом"
%%hint Рубли в копейки: умножить на 100 и округлить round().
%%hint Верни сравнение: answer["status"] == "OK".
%%after 19.99 * 100 в дробных числах — 1998.9999…, и int() потерял бы копейку. Поэтому round().
== bridge | Мост
**Bridge** разделяет два независимых направления изменений, чтобы они не перемножались.

Есть виды сообщений (обычное, срочное) и каналы (почта, чат, SMS). Наследованием получится 2 × 3 = 6 классов: `UrgentEmail`, `UrgentChat`… Мост оставляет 2 + 3 = 5: сообщение **держит** канал.

```
class Message:
    def __init__(self, channel):      # мост к другой иерархии
        self.channel = channel
    def send(self, text):
        self.channel.deliver(text)

class Urgent(Message):
    def send(self, text):
        self.channel.deliver("!!! " + text)
```

Принцип шире паттерна: **композиция вместо наследования**. Наследование — самая жёсткая связь из возможных.

От адаптера отличается замыслом: адаптер мирит готовое, мост проектируют заранее.

## Как заметить
Имена классов состоят из двух слов, и оба меняются: `RedCircle`, `BlueCircle`, `RedSquare`. Каждый новый цвет требует столько классов, сколько есть фигур. Значит, цвет — отдельная ось: его нужно держать внутри, а не в имени.

Осей может быть и три. Главное, чтобы они действительно менялись независимо.
?= Виды фигур: 4, способы отрисовки: 5. Сколько классов нужно с мостом (без общих базовых)?
= 9
! 4 + 5 = 9, а наследованием вышло бы 4 × 5 = 20.
>> Пульт и устройства | 30
Устройства `Tv` и `Radio` имеют поле `volume` (сначала 10) и метод `set_volume(v)`. `Remote(device)` умеет `up()` — громкость +1, а `ProRemote(Remote)` ещё и `mute()` — громкость 0. Любой пульт работает с любым устройством.
%%start
class Tv:
    ...
%%solution
class Device:
    def __init__(self):
        self.volume = 10

    def set_volume(self, v):
        self.volume = v

class Tv(Device):
    pass

class Radio(Device):
    pass

class Remote:
    def __init__(self, device):
        self.device = device

    def up(self):
        self.device.set_volume(self.device.volume + 1)

class ProRemote(Remote):
    def mute(self):
        self.device.set_volume(0)
%%check
tv, radio = Tv(), Radio()
Remote(tv).up()
assert tv.volume == 11 and radio.volume == 10, "Пульт меняет только своё устройство"
p = ProRemote(radio)
p.up(); p.up()
assert radio.volume == 12, "ProRemote умеет и up()"
p.mute()
assert radio.volume == 0, "mute() — громкость 0"
assert not hasattr(Remote, "mute"), "Обычный пульт не умеет mute"
class _Siren:
    volume = 1
    def set_volume(self, v): self.volume = v
s = _Siren()
Remote(s).up()
assert s.volume == 2, "Новое устройство должно работать со старым пультом"
%%hint Пульт хранит устройство в поле и вызывает set_volume.
%%hint ProRemote наследует Remote и добавляет только mute.
== composite | Компоновщик
**Composite** — дерево, где с одним предметом и с целой группой обращаются **одинаково**.

```
class File:
    def size(self): return self._size

class Folder:
    def __init__(self, *items): self.items = list(items)
    def size(self): return sum(i.size() for i in self.items)
```

`Folder` не выясняет, кто внутри: файл или другая папка. Рекурсия получается сама собой.

Где встречается: файлы и папки, меню с подменю, элементы интерфейса, арифметические выражения, состав заказа с наборами внутри наборов.

## Решение, которое придётся принять
Где объявить `add()`? Если в общем интерфейсе, лист вынужден отвечать «я так не умею» — нарушение подстановки. Если только у группы, перед добавлением надо знать, что перед тобой группа. Обычно выбирают второе: безопасность важнее.

Следи, чтобы дерево не замкнулось: папка внутри самой себя даёт бесконечную рекурсию.
? Что общего у «листа» и «ветки» в компоновщике?
( ) Одинаковое число полей
( ) Один и тот же класс
(*) Одинаковый интерфейс
! Клиент вызывает size() и не проверяет, лист это или группа.
>> Груз в контейнерах | 30
`Box(weight)` — ящик, `Container(own, *items)` — контейнер: сам весит `own` и держит ящики и другие контейнеры. У обоих есть `weight()` — полный вес и `count()` — число ящиков внутри (у ящика 1). У контейнера есть `add(item)`.
%%start
class Box:
    ...

class Container:
    ...
%%solution
class Box:
    def __init__(self, weight):
        self._weight = weight

    def weight(self):
        return self._weight

    def count(self):
        return 1

class Container:
    def __init__(self, own, *items):
        self.own = own
        self.items = list(items)

    def add(self, item):
        self.items.append(item)

    def weight(self):
        return self.own + sum(i.weight() for i in self.items)

    def count(self):
        return sum(i.count() for i in self.items)
%%check
assert (Box(5).weight(), Box(5).count()) == (5, 1), "Ящик: свой вес и счёт 1"
c = Container(2, Box(5), Container(1, Box(3), Box(4)))
assert c.weight() == 15, "2 + 5 + (1 + 3 + 4) = 15"
assert c.count() == 3, "Ящиков три, контейнеры не считаем"
c.add(Box(10))
assert (c.weight(), c.count()) == (25, 4), "add добавляет груз"
assert Container(2).weight() == 2 and Container(2).count() == 0, "Пустой контейнер весит own"
%%forbid isinstance|type\( :: Ящик и контейнер отвечают на одни и те же вопросы — тип не нужен
%%hint У контейнера: own + сумма weight() всех вложенных.
%%hint Вложенный контейнер сам посчитает своё содержимое — это и есть рекурсия.
== decorator | Декоратор
**Decorator** добавляет поведение, **оборачивая** объект, и сохраняет его интерфейс. Обёртки складываются одна на другую в любом порядке.

```
class Compressed:
    def __init__(self, inner): self.inner = inner
    def write(self, data): self.inner.write(zip(data))

out = Encrypted(Compressed(File("a.bin")))
```

Наследованием понадобился бы класс на каждое сочетание.

Синтаксис `@decorator` в Python — тот же приём для функций:

```
import functools

def timed(fn):
    @functools.wraps(fn)              # сохранить имя и описание
    def wrapper(*args, **kwargs):
        start = perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(perf_counter() - start)
    return wrapper
```

Порядок важен: `cache` поверх `retry` и `retry` поверх `cache` ведут себя по-разному.

## Порядок решает
```
Cache(Retry(Http))    удачный ответ запомнили, повторы — только при промахе
Retry(Cache(Http))    каждый повтор снова заглядывает в кеш
Log(Cache(Http))      в журнале все запросы
Cache(Log(Http))      в журнале только те, что дошли до сети
```

Собирай обёртки в одном месте, где порядок виден целиком.
? Чем декоратор отличается от адаптера?
(*) Декоратор сохраняет интерфейс и добавляет поведение, адаптер меняет интерфейс
( ) Декоратор работает только с функциями
( ) Ничем
! Обёрнутый декоратором объект можно подставить на место исходного.
>> Кофе с добавками | 25
Есть `Coffee` с `cost()` = 100 и `name()` = `"кофе"`. Сделай обёртки `Milk` (+30, `" + молоко"`) и `Syrup` (+20, `" + сироп"`). Добавки складываются в любом порядке и повторяются.
%%start
class Coffee:
    def cost(self):
        return 100

    def name(self):
        return "кофе"
%%solution
class Coffee:
    def cost(self):
        return 100

    def name(self):
        return "кофе"

class Extra:
    price = 0
    label = ""

    def __init__(self, inner):
        self.inner = inner

    def cost(self):
        return self.inner.cost() + self.price

    def name(self):
        return f"{self.inner.name()} + {self.label}"

class Milk(Extra):
    price = 30
    label = "молоко"

class Syrup(Extra):
    price = 20
    label = "сироп"
%%check
assert Milk(Coffee()).cost() == 130 and Milk(Coffee()).name() == "кофе + молоко", "Кофе с молоком: 130"
x = Syrup(Milk(Syrup(Coffee())))
assert x.cost() == 170, "Два сиропа и молоко: 170"
assert x.name() == "кофе + сироп + молоко + сироп", "Имя собирается в порядке добавления"
class _Tea:
    def cost(self): return 50
    def name(self): return "чай"
assert Milk(_Tea()).cost() == 80, "Молоко подходит и к чаю — обёртка не должна знать про кофе"
%%hint Обёртка хранит inner и спрашивает у него cost() и name().
%%hint return self.inner.cost() + 30
>> Декоратор повтора | 30
Напиши `retry(times)`: функция под `@retry(3)` при исключении вызывается снова, всего не больше `times` раз. Если не вышло ни разу — последнее исключение летит наружу. Имя функции сохрани.
%%start
def retry(times):
    ...
%%solution
import functools

def retry(times):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(times):
                try:
                    return fn(*args, **kwargs)
                except Exception:
                    if attempt == times - 1:
                        raise
        return wrapper
    return deco
%%check
calls = []
@retry(3)
def dock(port, *, speed=1):
    calls.append(port)
    if len(calls) < 3:
        raise ConnectionError("нет связи")
    return port, speed
assert dock("A", speed=2) == ("A", 2), "Третья попытка удачна — верни её результат"
assert len(calls) == 3, "Должно быть ровно три вызова"
assert dock.__name__ == "dock", "Сохрани имя функции: functools.wraps"
n = []
@retry(2)
def bad():
    n.append(1)
    raise KeyError("x")
try:
    bad()
except KeyError:
    pass
else:
    raise AssertionError("После всех неудач исключение должно вылететь наружу")
assert len(n) == 2, "retry(2) — не больше двух вызовов"
%%hint Три уровня: retry(times) → deco(fn) → wrapper(*args, **kwargs).
%%hint На последней попытке сделай raise без аргументов.
== facade | Фасад
**Facade** — одна простая дверь в сложную подсистему.

```
class Autopilot:
    def takeoff(self):
        self.fuel.check()
        self.engines.warm_up()
        self.tower.request_clearance()
        self.engines.thrust(100)
```

Клиенту не нужно знать порядок из четырёх вызовов и трёх классов. Подсистема при этом остаётся доступной тем, кому нужны детали.

Отличия: адаптер **меняет** интерфейс одного объекта, фасад **упрощает** работу со многими.

Опасность — «божественный объект»: если фасад обрастает собственной логикой, раздели его.

## Хороший фасад — тонкий
Он знает **порядок** вызовов, но не правила предметной области. Удобно начинать с него при работе со старым кодом: спрячь запутанное за простым интерфейсом, переведи на него всех, а потом спокойно меняй внутренности.

Фасадов может быть несколько — под разные задачи клиента, а не один на всю систему.
? Что делает фасад?
(*) Даёт простой вход в сложную подсистему
( ) Добавляет объекту новое поведение
( ) Создаёт семейство объектов
! Внутри фасада — только порядок вызовов.
>> Запуск одной кнопкой | 25
Напиши `Launcher(tank, engine, radio)` с методом `launch()`. Порядок: `tank.fill()`, `engine.warm_up()`, `radio.say("старт")`, `engine.start()`. Если `tank.fill()` вернул `False`, не делай больше ничего и верни `False`; при успехе верни `True`.
%%start
class Launcher:
    ...
%%solution
class Launcher:
    def __init__(self, tank, engine, radio):
        self.tank = tank
        self.engine = engine
        self.radio = radio

    def launch(self):
        if not self.tank.fill():
            return False
        self.engine.warm_up()
        self.radio.say("старт")
        self.engine.start()
        return True
%%check
log = []
class _T:
    def __init__(self, ok): self.ok = ok
    def fill(self): log.append("fill"); return self.ok
class _E:
    def warm_up(self): log.append("warm")
    def start(self): log.append("start")
class _R:
    def say(self, t): log.append(t)
assert Launcher(_T(True), _E(), _R()).launch() is True, "Успешный запуск возвращает True"
assert log == ["fill", "warm", "старт", "start"], "Проверь порядок шагов"
log.clear()
assert Launcher(_T(False), _E(), _R()).launch() is False, "Нет топлива — False"
assert log == ["fill"], "Без топлива остальные шаги не выполняются"
%%hint Сохрани три части в конструкторе.
%%hint if not self.tank.fill(): return False
== flyweight | Приспособленец
**Flyweight** экономит память: одинаковую неизменяемую часть тысяч объектов хранят **один раз**.

- **внутреннее** состояние — общее: картинка, цвет, шрифт;
- **внешнее** — у каждого своё: координаты, размер.

```
class Tree:                      # миллион таких
    def __init__(self, x, y, kind):
        self.x, self.y = x, y    # своё
        self.kind = kind         # ссылка на общий TreeKind
```

Общая часть обязана быть **неизменяемой**: правка в одном месте изменит всех.

Python сам так делает с короткими строками (`sys.intern`) и малыми целыми. Готовый инструмент — `functools.lru_cache` на фабрике. Ещё меньше памяти дают `__slots__`.

## Сначала измерь
Приём оправдан, когда объектов сотни тысяч и память действительно кончается. Посчитай: миллион деревьев по 1 КБ — гигабайт; общая картинка и по 16 байт координат — 16 МБ.

Плата — код сложнее: внешнее состояние приходится передавать в каждый вызов.
? Каким должно быть общее состояние?
( ) Закрытым
( ) Глобальным
(*) Неизменяемым
! Иначе изменение «одного» объекта тихо поменяет все остальные.
>> Лес из одного дерева | 30
`get_kind(name, color)` возвращает объект `Kind` и для одинаковых параметров отдаёт **тот же самый** объект. `plant(points, name, color)` строит список кортежей `(x, y, kind)`.
%%start
class Kind:
    created = 0
    def __init__(self, name, color):
        Kind.created += 1
        self.name, self.color = name, color

def get_kind(name, color):
    return Kind(name, color)

def plant(points, name, color):
    ...
%%solution
class Kind:
    created = 0
    def __init__(self, name, color):
        Kind.created += 1
        self.name, self.color = name, color

_kinds = {}

def get_kind(name, color):
    key = (name, color)
    if key not in _kinds:
        _kinds[key] = Kind(name, color)
    return _kinds[key]

def plant(points, name, color):
    kind = get_kind(name, color)
    return [(x, y, kind) for x, y in points]
%%check
forest = plant([(i, i) for i in range(1000)], "дуб", "зелёный") + plant([(1, 2)], "дуб", "зелёный")
assert len(forest) == 1001 and forest[5][:2] == (5, 5), "plant возвращает список (x, y, kind)"
assert Kind.created == 1, f"Kind создан {Kind.created} раз, а хватит одного"
assert forest[0][2] is forest[-1][2], "Одинаковые деревья делят один Kind"
assert get_kind("дуб", "жёлтый") is not get_kind("дуб", "зелёный"), "Другой цвет — другой Kind"
%%hint Ключ словаря — кортеж (name, color).
%%hint Подойдёт и @functools.lru_cache(maxsize=None) над get_kind.
== proxy | Заместитель
**Proxy** стоит вместо объекта с **тем же интерфейсом** и управляет доступом к нему:

- **ленивый** — создаёт тяжёлый объект при первом обращении;
- **защитный** — проверяет права;
- **кеширующий** — помнит ответы;
- **удалённый** — прячет сеть.

```
class LazyImage:
    def __init__(self, path):
        self.path, self._img = path, None
    def draw(self):
        if self._img is None:
            self._img = Image(self.path)       # дорого — только когда нужно
        return self._img.draw()
```

На декоратор похож устройством, но цель другая: декоратор **добавляет** поведение, заместитель решает, **дойдёт ли вызов** до объекта. Декоратор получает объект снаружи, заместитель часто создаёт его сам.

## Опасность незаметности
Удалённый заместитель выглядит как обычный объект, но за строчкой `user.name` может стоять запрос по сети. Сто таких строк в цикле — сто запросов. Поэтому дорогие вызовы называют честно: `fetch_name()`.

Ленивое создание не забудь защитить, если к объекту обращаются из нескольких потоков.
? Объект проверяет права и лишь потом вызывает настоящий сервис с тем же методом. Это…
( ) Фасад
(*) Защитный заместитель
( ) Адаптер
! Интерфейс тот же, а доступ контролируется.
>> Кеширующий заместитель | 30
Напиши `CachedMap(service)` с методом `route(a, b)`: повторный запрос не доходит до `service.route(a, b)`. Маршрут `None` («нет пути») — тоже ответ, его надо запомнить. Метод `clear()` очищает кеш.
%%start
class CachedMap:
    ...
%%solution
class CachedMap:
    def __init__(self, service):
        self.service = service
        self.cache = {}

    def route(self, a, b):
        key = (a, b)
        if key not in self.cache:
            self.cache[key] = self.service.route(a, b)
        return self.cache[key]

    def clear(self):
        self.cache.clear()
%%check
class _Svc:
    def __init__(self): self.calls = []
    def route(self, a, b):
        self.calls.append((a, b))
        return None if b == "?" else a + b
s = _Svc()
m = CachedMap(s)
assert m.route("A", "B") == "AB" and m.route("A", "B") == "AB", "Ответ тот же, что у сервиса"
assert s.calls == [("A", "B")], "Второй раз сервис вызывать не нужно"
assert m.route("B", "A") == "BA", "Обратный путь — другой запрос"
assert m.route("A", "?") is None and m.route("A", "?") is None, "None — тоже ответ"
assert s.calls.count(("A", "?")) == 1, "Ответ None тоже нужно запомнить: проверяй ключ через in"
m.clear(); m.route("A", "B")
assert s.calls.count(("A", "B")) == 2, "После clear() запрос снова идёт в сервис"
%%hint Ключ — кортеж (a, b).
%%hint Проверяй «key not in cache», а не «cache.get(key) is None».
=== Модуль 4. Поведенческие паттерны
== strategy | Стратегия
**Strategy** — взаимозаменяемые алгоритмы с общим интерфейсом. Выбор алгоритма отделён от его использования.

```
def cheapest(options): return min(options, key=price)
def fastest(options):  return min(options, key=time)

class Navigator:
    def __init__(self, strategy): self.strategy = strategy
    def go(self, options): return self.strategy(options)
```

В Python стратегией чаще всего служит **обычная функция**: `sorted(items, key=...)` — тот самый паттерн. Класс нужен, если у стратегии есть настройки или несколько методов.

Стратегия — самое частое лекарство от `if mode == ... elif mode == ...` и прямое воплощение OCP.

## Кто выбирает
Стратегия не должна сама решать, подходит ли она: выбор — забота того, кто собирает объект. Часто выбор приходит из настроек: `STRATEGIES[config["shipping"]]`.

Если стратегиям нужны разные данные, не передавай каждой всё подряд. Дай настройки при создании, а в вызов — только общее.
? Что в sorted(crew, key=by_age) играет роль стратегии?
(*) by_age
( ) sorted
( ) crew
! Алгоритм сравнения приходит снаружи, а сортировка остаётся той же.
>> Скидки | 25
`Cart(discount)` хранит стратегию — функцию «сумма → сумма после скидки». Методы: `add(price)`, `total()`. Напиши стратегии `no_discount`, фабрику `percent(p)` (скидка p процентов) и `over(limit, minus)` (минус `minus`, если сумма не меньше `limit`).
%%start
class Cart:
    ...

def no_discount(total):
    ...

def percent(p):
    ...

def over(limit, minus):
    ...
%%solution
class Cart:
    def __init__(self, discount):
        self.discount = discount
        self.prices = []

    def add(self, price):
        self.prices.append(price)

    def total(self):
        return self.discount(sum(self.prices))

def no_discount(total):
    return total

def percent(p):
    return lambda total: total * (100 - p) / 100

def over(limit, minus):
    return lambda total: total - minus if total >= limit else total
%%check
def _cart(d, *ps):
    c = Cart(d)
    for p in ps: c.add(p)
    return c.total()
assert _cart(no_discount, 100, 200) == 300, "Без скидки — 300"
assert _cart(percent(10), 100, 200) == 270, "10% от 300 → 270"
assert _cart(over(300, 50), 100, 200) == 250, "300 — уже «не меньше 300», скидка действует"
assert _cart(over(301, 50), 100, 200) == 300, "Порог не достигнут — без скидки"
assert _cart(lambda t: 1, 5) == 1, "Cart должен принять любую функцию"
%%hint percent(p) возвращает функцию от суммы.
%%hint total() — это self.discount(sum(self.prices)).
== observer | Наблюдатель
**Observer**: объект сообщает подписчикам о событии и **не знает**, кто они и что сделают.

```
class Event:
    def __init__(self): self._subs = []
    def subscribe(self, fn): self._subs.append(fn)
    def emit(self, *args):
        for fn in list(self._subs):      # копия: подписчик может отписаться
            fn(*args)
```

Где встречается: кнопки интерфейса, реактивные рамки, сигналы Django, вебхуки.

Ловушки:

- **утечка**: забытый подписчик живёт, пока жив издатель. Нужна отписка;
- изменение списка подписчиков **во время** рассылки;
- ошибка одного подписчика не должна лишать события остальных;
- цепочки событий трудно отлаживать: из кода не видно, кто сработает.

## Сразу или потом
Прямой вызов подписчиков прост, но медленный подписчик задержит издателя. Если работа долгая (письмо, отчёт), в обработчике только ставят задачу в очередь.

Называй событие прошедшим временем и клади в него данные, а не ссылку на живой объект: к моменту обработки объект мог измениться.
? Зачем в emit перебирают копию списка подписчиков?
( ) Так быстрее
(*) Подписчик может отписаться прямо во время рассылки
( ) Чтобы вызвать подписчиков в обратном порядке
! Удаление из списка во время перебора пропускает соседний элемент.
>> Событие с отпиской | 30
Класс `Event`: `subscribe(fn)` возвращает функцию без аргументов, которая отписывает `fn`; `emit(*args)` вызывает подписчиков в порядке подписки. Отписка прямо во время рассылки не должна лишить события соседа. Повторная отписка — не ошибка.
%%start
class Event:
    ...
%%solution
class Event:
    def __init__(self):
        self._subs = []

    def subscribe(self, fn):
        self._subs.append(fn)

        def cancel():
            if fn in self._subs:
                self._subs.remove(fn)
        return cancel

    def emit(self, *args):
        for fn in list(self._subs):
            fn(*args)
%%check
e, got = Event(), []
e.subscribe(lambda x: got.append(("a", x)))
off = e.subscribe(lambda x: got.append(("b", x)))
e.emit(1)
assert got == [("a", 1), ("b", 1)], "Событие получают все, в порядке подписки"
off(); off()
e.emit(2)
assert got[2:] == [("a", 2)], "После отписки b молчит; повторная отписка не ошибка"
e2, log = Event(), []
def once():
    log.append("once"); cancel()
cancel = e2.subscribe(once)
e2.subscribe(lambda: log.append("next"))
e2.emit()
assert log == ["once", "next"], "Отписка во время рассылки не должна лишать события соседа — перебирай копию"
Event().emit()
%%hint Подписчики — список; subscribe создаёт внутри функцию cancel и возвращает её.
%%hint for fn in list(self._subs): fn(*args)
== command | Команда
**Command** превращает действие в **объект**. Его можно отложить, поставить в очередь, записать в журнал и отменить.

```
class AddText:
    def __init__(self, doc, text): self.doc, self.text = doc, text
    def do(self):   self.doc.body += self.text
    def undo(self): self.doc.body = self.doc.body[:-len(self.text)]
```

История отмены — два стека:

- выполнили команду → в `undo`, а `redo` **очистили**;
- отменили → из `undo` в `redo`;
- вернули → обратно.

Кнопка, пункт меню и горячая клавиша запускают одну и ту же команду. Очереди задач (Celery и подобные) — это команды, которые едут по сети.

## Что ещё даёт объект-действие
Журнал команд — это история: её можно проиграть заново, показать пользователю, отправить на другой компьютер. **Макрос** — команда, которая хранит список команд и отменяет их в обратном порядке.

Не всё отменяется: отправленное письмо не вернуть. Такие команды либо подтверждают заранее, либо отменяют другим действием — «отправить извинение».
? Почему после новой команды стек redo очищают?
( ) Для экономии памяти
( ) Чтобы нельзя было отменить новую команду
(*) Отменённые действия относились к состоянию, которого больше нет
! Возврат старого действия поверх нового изменения дал бы бессмыслицу.
>> Отмена и возврат | 35
`History` с методами `run(cmd)`, `undo()`, `redo()`. У команд есть `do()` и `undo()`. Новая команда очищает возврат. На пустом стеке `undo()` и `redo()` ничего не делают. Команду `Add(box, n)` тоже напиши: она прибавляет `n` к `box["value"]`.
%%start
class Add:
    ...

class History:
    ...
%%solution
class Add:
    def __init__(self, box, n):
        self.box, self.n = box, n

    def do(self):
        self.box["value"] += self.n

    def undo(self):
        self.box["value"] -= self.n

class History:
    def __init__(self):
        self.done = []
        self.undone = []

    def run(self, cmd):
        cmd.do()
        self.done.append(cmd)
        self.undone.clear()

    def undo(self):
        if self.done:
            cmd = self.done.pop()
            cmd.undo()
            self.undone.append(cmd)

    def redo(self):
        if self.undone:
            cmd = self.undone.pop()
            cmd.do()
            self.done.append(cmd)
%%check
b, h = {"value": 0}, History()
h.undo(); h.redo()
assert b["value"] == 0, "На пустой истории ничего не происходит"
h.run(Add(b, 5)); h.run(Add(b, 3))
assert b["value"] == 8, "5 + 3 = 8"
h.undo()
assert b["value"] == 5, "Отмена последнего"
h.redo()
assert b["value"] == 8, "Возврат"
h.undo(); h.undo()
assert b["value"] == 0, "Две отмены подряд"
h.run(Add(b, 100)); h.redo()
assert b["value"] == 100, "После новой команды возвращать нечего"
h.undo()
assert b["value"] == 0, "Новая команда тоже отменяется"
%%hint Два списка: выполненные и отменённые.
%%hint run: do(), добавить в done, очистить undone.
== state | Состояние
**State**: поведение объекта зависит от его состояния, а каждое состояние — отдельный объект, который знает свои переходы.

```
if self.state == "draft": ...
elif self.state == "review": ...       # и так в каждом методе
```

Когда состояний больше трёх и условия повторяются в нескольких методах, пора выделять классы. Простую машину удобнее описать **таблицей переходов**:

```
TRANSITIONS = {
    ("draft", "submit"): "review",
    ("review", "approve"): "published",
    ("review", "reject"): "draft",
}
```

Чего нет в таблице — запрещено. Невозможные переходы видны сразу.

Отличие от стратегии: стратегию выбирают снаружи, и стратегии не знают друг о друге; состояния **сами** переключают объект.

## Нарисуй схему
Прежде чем писать, нарисуй кружки и стрелки: из какого состояния куда можно перейти и по какому событию. Сразу видны тупики и забытые переходы: что будет, если отменить уже отправленный заказ?

Храни состояние одним полем с понятными значениями, а не тремя флагами: `paid`, `shipped`, `cancelled` дают восемь сочетаний, половина которых бессмысленна.
? Чем состояние отличается от стратегии?
(*) Состояния сами меняют друг друга, стратегию задают снаружи
( ) Состояние хранится в базе
( ) Стратегия быстрее
! Устройство похоже, замысел разный: смена режимов против выбора алгоритма.
>> Документ по таблице | 30
Класс `Document` начинает в `"draft"`. Метод `fire(event)` меняет `state` по таблице: `submit` — draft → review; `approve` — review → published; `reject` — review → draft. Недопустимое событие — `ValueError`, состояние не меняется.
%%start
class Document:
    ...
%%solution
class Document:
    TRANSITIONS = {
        ("draft", "submit"): "review",
        ("review", "approve"): "published",
        ("review", "reject"): "draft",
    }

    def __init__(self):
        self.state = "draft"

    def fire(self, event):
        key = (self.state, event)
        if key not in self.TRANSITIONS:
            raise ValueError(f"{event} недопустимо в {self.state}")
        self.state = self.TRANSITIONS[key]
%%check
d = Document()
assert d.state == "draft", "Начало — draft"
d.fire("submit"); assert d.state == "review", "submit → review"
d.fire("reject"); assert d.state == "draft", "reject → draft"
for bad in ("approve", "reject", "чепуха"):
    try:
        d.fire(bad)
    except ValueError:
        assert d.state == "draft", "Ошибка не должна менять состояние"
    else:
        raise AssertionError(f"{bad} из draft недопустимо — нужен ValueError")
d.fire("submit"); d.fire("approve")
assert d.state == "published", "approve → published"
assert Document().state == "draft", "Новый документ не зависит от старого"
%%forbid elif :: Опиши переходы таблицей, а не цепочкой условий
%%hint Ключ словаря — пара (состояние, событие).
%%hint Нет ключа — raise ValueError.
== template_method | Шаблонный метод
**Template Method**: базовый класс задаёт скелет алгоритма, наследники заполняют шаги.

```
class Export(ABC):
    def run(self):                # скелет, его не переопределяют
        rows = self.load()
        rows = self.filter(rows)  # крючок: по умолчанию ничего не делает
        return self.render(rows)

    @abstractmethod
    def load(self): ...
    def filter(self, rows): return rows
    @abstractmethod
    def render(self, rows): ...
```

- абстрактный шаг — заполнить обязательно;
- **крючок** (hook) — можно переопределить, есть поведение по умолчанию.

Это «принцип Голливуда»: не звоните нам, мы сами вам позвоним — базовый класс вызывает наследника.

Стратегия решает ту же задачу композицией: шаги передают снаружи функциями. Если меняется один шаг, стратегия обычно проще.

## Хрупкий родитель
Наследник зависит от того, **когда** и сколько раз родитель вызывает шаг. Изменили порядок в базовом классе — сломались все наследники. Поэтому шагов делают мало, описывают их обещания, а сам скелет не переопределяют.

Больше двух-трёх крючков — знак, что пора передавать поведение снаружи.
? Что такое крючок (hook)?
( ) Абстрактный метод
( ) Обработчик ошибок
(*) Шаг с поведением по умолчанию, который можно переопределить
! Абстрактный шаг обязателен, крючок — по желанию.
>> Скелет отчёта | 25
Допиши `Report.build()`: строка из `title()`, затем каждая строка `rows()`, затем `footer()` — но только если он не пустой. Всё через перевод строки. `title` и `rows` — абстрактные, `footer` — крючок, по умолчанию `""`. Сделай `CrewReport` с заголовком `Экипаж` и строками `Ада`, `Чен`.
%%start
from abc import ABC, abstractmethod

class Report(ABC):
    def build(self):
        ...
%%solution
from abc import ABC, abstractmethod

class Report(ABC):
    def build(self):
        lines = [self.title(), *self.rows()]
        if self.footer():
            lines.append(self.footer())
        return "\n".join(lines)

    @abstractmethod
    def title(self): ...

    @abstractmethod
    def rows(self): ...

    def footer(self):
        return ""

class CrewReport(Report):
    def title(self):
        return "Экипаж"

    def rows(self):
        return ["Ада", "Чен"]
%%check
assert CrewReport().build() == "Экипаж\nАда\nЧен", "Без подвала — три строки"
assert "build" not in vars(CrewReport), "build остаётся в Report"
class _F(CrewReport):
    def footer(self): return "конец"
assert _F().build() == "Экипаж\nАда\nЧен\nконец", "Переопределённый footer появляется в конце"
class _Half(Report):
    def title(self): return "x"
try:
    _Half()
except TypeError:
    pass
else:
    raise AssertionError("rows должен быть абстрактным")
%%hint build собирает список строк и склеивает "\n".join.
%%hint footer в базовом классе возвращает "".
== chain | Цепочка обязанностей
**Chain of Responsibility**: запрос идёт по цепочке обработчиков, пока кто-то не обработает его или не остановит.

```
class Handler:
    def __init__(self, next=None): self.next = next
    def handle(self, req):
        if self.can(req): return self.process(req)
        if self.next:     return self.next.handle(req)
```

Самый живой потомок — **middleware** в веб-рамках: журнал → вход → права → обработчик. Каждый слой может пропустить дальше, изменить запрос или ответить сам.

```
def auth(req, next):
    if not req.get("user"):
        return {"status": 401}      # дальше не идём
    return next(req)
```

Порядок важен: проверку прав ставят **до** дорогой работы.

## Если никто не обработал
Реши заранее, что стоит в конце: ошибка, запись в журнал или обработчик по умолчанию. Молчаливая потеря запроса — самая неприятная поломка цепочки.

Отлаживать легче, когда каждый слой пишет в журнал имя и номер запроса: видно, где он остановился.
? Что может сделать звено middleware?
( ) Только записать запрос в журнал
(*) Ответить само или передать дальше
( ) Только передать дальше
! Поэтому проверка входа может остановить запрос до основного обработчика.
>> Свой middleware | 35
Функция `pipeline(middlewares, handler)` возвращает функцию от запроса. Каждое звено — `mw(req, next)`: оно может вызвать `next(req)` или ответить само. Первое звено в списке — внешнее.
%%start
def pipeline(middlewares, handler):
    ...
%%solution
def pipeline(middlewares, handler):
    call = handler
    for mw in reversed(middlewares):
        call = _wrap(mw, call)
    return call

def _wrap(mw, nxt):
    return lambda req: mw(req, nxt)
%%check
log = []
def _a(req, nxt):
    log.append("a>"); r = nxt(req); log.append("<a"); return r
def _b(req, nxt):
    log.append("b>"); r = nxt(req + 1); log.append("<b"); return r
app = pipeline([_a, _b], lambda req: log.append("h") or req * 10)
assert app(1) == 20, "b прибавил 1, обработчик умножил на 10"
assert log == ["a>", "b>", "h", "<b", "<a"], "Первое звено — внешнее: a, b, обработчик, b, a"
log.clear()
stop = pipeline([lambda r, n: "нет", _a], lambda r: log.append("h"))
assert stop(1) == "нет" and log == [], "Звено может ответить само, дальше запрос не идёт"
assert pipeline([], lambda r: r)(7) == 7, "Без звеньев остаётся обработчик"
%%hint Оборачивай с конца: reversed(middlewares).
%%hint lambda в цикле запомнит последнее значение переменной — вынеси обёртку в отдельную функцию.
%%after Замыкание хранит переменную, а не значение. Поэтому «lambda req: mw(req, call)» прямо в цикле зациклится на последнем звене.
== iterator | Итератор
**Iterator** перебирает элементы, не раскрывая, как они хранятся.

В Python паттерн встроен в язык: `for` вызывает `iter(obj)`, затем `next()` до `StopIteration`. Писать класс-итератор вручную почти не нужно — есть генераторы.

```
class Fleet:
    def __iter__(self):
        for squad in self.squads:
            yield from squad          # вложенность скрыта
```

- **итерируемый** объект даёт новый итератор на каждый `iter()` — его можно обойти дважды;
- **итератор** одноразовый: прошёл и закончился.

Ленивость — вторая польза: элементы считаются по одному, и можно перебирать бесконечное или то, что не влезет в память.

## Свой обход
Одну структуру можно обойти по-разному: дерево — вглубь, вширь, только листья. Сделай несколько генераторов с понятными именами вместо одного с флагами.

Готовое в `itertools`: `chain` склеивает, `islice` берёт первые, `groupby` группирует **соседние** (поэтому сначала сортируй), `batched` режет на пачки.
? Почему __iter__ лучше сделать генератором, чем вернуть self?
( ) Генератор короче и поэтому быстрее
(*) Каждый for получит свой независимый обход
( ) Вернуть self нельзя
! С return self два вложенных цикла делили бы одну позицию.
>> Обход дерева | 30
Класс `Node(value, *children)`. Сделай его итерируемым: сначала значение узла, затем значения детей слева направо, вглубь. Дерево должно обходиться сколько угодно раз.
%%start
class Node:
    def __init__(self, value, *children):
        self.value = value
        self.children = children
%%solution
class Node:
    def __init__(self, value, *children):
        self.value = value
        self.children = children

    def __iter__(self):
        yield self.value
        for child in self.children:
            yield from child
%%check
t = Node(1, Node(2, Node(3)), Node(4))
assert list(t) == [1, 2, 3, 4], "Сначала узел, потом дети вглубь: 1 2 3 4"
assert list(t) == [1, 2, 3, 4], "Второй обход должен дать то же самое"
assert [(a, b) for a in Node(1, Node(2)) for b in Node(1, Node(2))] == [(1, 1), (1, 2), (2, 1), (2, 2)]
pairs = [(a, b) for a in t for b in t]
assert len(pairs) == 16, "Вложенный обход одного дерева: 4 × 4 пары"
it = iter(t)
assert next(it) == 1 and not isinstance(it, (list, tuple)), "Нужен итератор"
%%hint __iter__ с yield — уже готовый итератор.
%%hint yield from child обойдёт поддерево: у ребёнка тот же __iter__.
== mediator | Посредник
**Mediator** убирает связи «каждый с каждым»: участники говорят только с посредником, а он решает, кому передать.

Самолёты не договариваются между собой — все говорят с диспетчером. При N участниках вместо N·(N−1)/2 связей остаётся N.

Где встречается: диалоговое окно (галочка включает кнопку), чат-комната, контроллер, шина сообщений.

Отличие от наблюдателя: наблюдатель просто оповещает, посредник **содержит правила** взаимодействия. Риск тот же, что у фасада, — раздуться в «божественный объект».

## Проверка на пользу
До: каждая кнопка знает про три других. После: кнопка сообщает «меня нажали», а форма решает. Кнопку можно взять в другой проект, правила лежат в одном месте.

Если посредник вырос, раздели его по сценариям: один отвечает за вход, другой за оплату.
?= Сколько связей «каждый с каждым» у 6 участников без посредника?
= 15
! 6 · 5 / 2 = 15, а с посредником остаётся 6.
>> Диспетчер полосы | 30
`Tower` управляет одной полосой. `Plane(name, tower)` вызывает `tower.request(self)`: полоса свободна — ответ `True`, и самолёт её занимает; занята — `False`, самолёт встаёт в очередь (один раз). `tower.release()` освобождает полосу и отдаёт её первому в очереди: у него вызывается `cleared()`.
%%start
class Plane:
    def __init__(self, name, tower):
        self.name, self.tower = name, tower
        self.landing = False

    def land(self):
        self.landing = self.tower.request(self)

    def cleared(self):
        self.landing = True

class Tower:
    ...
%%solution
class Plane:
    def __init__(self, name, tower):
        self.name, self.tower = name, tower
        self.landing = False

    def land(self):
        self.landing = self.tower.request(self)

    def cleared(self):
        self.landing = True

class Tower:
    def __init__(self):
        self.current = None
        self.queue = []

    def request(self, plane):
        if self.current is None or self.current is plane:
            self.current = plane
            return True
        if plane not in self.queue:
            self.queue.append(plane)
        return False

    def release(self):
        self.current = self.queue.pop(0) if self.queue else None
        if self.current:
            self.current.cleared()
%%check
t = Tower()
a, b, c = (Plane(n, t) for n in "ABC")
a.land(); b.land(); b.land(); c.land()
assert (a.landing, b.landing, c.landing) == (True, False, False), "Полосу занял первый"
t.release()
assert b.landing and not c.landing, "После release полосу получает B"
t.release()
assert c.landing, "Затем C: B должен стоять в очереди один раз"
t.release(); t.release()
d = Plane("D", t); d.land()
assert d.landing, "Полоса свободна — D садится сразу"
%%hint Tower хранит current и очередь.
%%hint release: взять первого из очереди и вызвать у него cleared().
== memento | Хранитель
**Memento** — снимок состояния, по которому объект можно вернуть назад. Снаружи снимок непрозрачен: хранят, но не разглядывают.

```
class Editor:
    def save(self):          return Snapshot(self._text, self._cursor)
    def restore(self, snap): self._text, self._cursor = snap._text, snap._cursor
```

Команда или хранитель для отмены?

- **команда** хранит действие и обратное действие: мало памяти, но `undo` надо написать для каждой;
- **хранитель** хранит всё состояние: проще, но дороже по памяти.

Снимок обязан быть **независимым**: если внутри общий список, он изменится вместе с объектом.

## Экономия места
Снимок после каждой буквы — расточительство. Объединяют мелкие правки за секунду, ограничивают глубину истории, хранят только разницу или используют неизменяемые структуры, где новое состояние делит старые части с прежним.

Снимок, сохранённый на диск, должен знать свою версию: через год формат объекта изменится.
? Когда хранитель удобнее команды?
( ) Когда состояние занимает гигабайты
( ) Когда действий всего одно
(*) Когда обратное действие сложно выразить
! Например, после размытия картинки обратного действия нет — помогает только снимок.
>> Снимки игры | 25
Класс `Game` хранит `level` (сначала 1) и список `items`. `save()` возвращает снимок, `restore(snap)` возвращает состояние. Снимок не должен меняться вместе с игрой, и восстановиться из него можно несколько раз.
%%start
class Game:
    def __init__(self):
        self.level = 1
        self.items = []
%%solution
class Game:
    def __init__(self):
        self.level = 1
        self.items = []

    def save(self):
        return (self.level, tuple(self.items))

    def restore(self, snap):
        self.level = snap[0]
        self.items = list(snap[1])
%%check
g = Game()
g.items.append("ключ")
s = g.save()
g.level = 5
g.items.append("меч")
g.restore(s)
assert (g.level, g.items) == (1, ["ключ"]), "Состояние должно вернуться целиком"
g.items.append("щит")
g.restore(s)
assert g.items == ["ключ"], "Снимок испортился: при сохранении и восстановлении нужна копия списка"
assert isinstance(g.items, list), "items остаётся списком"
%%hint Кортеж внутри снимка не изменится случайно.
%%hint При restore снова сделай list(...), иначе игра и снимок разделят один список.
== visitor | Посетитель
**Visitor** добавляет операции к набору классов, **не меняя** их. Узлы стабильны, операций становится больше.

```
class Num:
    def accept(self, v): return v.visit_num(self)
class Add:
    def accept(self, v): return v.visit_add(self)

class Printer:
    def visit_num(self, n): return str(n.value)
    def visit_add(self, a): return f"{a.left.accept(self)} + {a.right.accept(self)}"
```

Типично для деревьев: компиляторы, документы, `ast.NodeVisitor` в самом Python.

Обратная сторона: новый вид узла требует правки **всех** посетителей.

- часто появляются новые операции → посетитель;
- часто появляются новые классы → обычный метод в классе.

В Python то же даёт `functools.singledispatch` или `match`.

## Как это работает
Узел не знает операции, а только говорит, кто он: `accept(v)` вызывает `v.visit_number(self)`. Посетитель по имени метода понимает, что делать. Два выбора сразу — по типу узла и по типу операции — называют двойной диспетчеризацией.

`ast.NodeVisitor` избавляет узлы даже от `accept`: ищет метод `visit_ИмяКласса` сам.
? Когда посетитель невыгоден?
(*) Когда часто добавляются новые виды узлов
( ) Когда операций много
( ) Когда узлы образуют дерево
! Каждый новый узел — правка каждого посетителя.
>> Две операции над деревом | 35
Узлы `Num(value)`, `Add(left, right)`, `Mul(left, right)` уже умеют `accept`. Напиши посетителей `Evaluate` (считает значение) и `Show` (строка со скобками: `(2 + (3 * 4))`).
%%start
class Num:
    def __init__(self, value): self.value = value
    def accept(self, v): return v.visit_num(self)

class Add:
    def __init__(self, left, right): self.left, self.right = left, right
    def accept(self, v): return v.visit_add(self)

class Mul:
    def __init__(self, left, right): self.left, self.right = left, right
    def accept(self, v): return v.visit_mul(self)
%%solution
class Num:
    def __init__(self, value): self.value = value
    def accept(self, v): return v.visit_num(self)

class Add:
    def __init__(self, left, right): self.left, self.right = left, right
    def accept(self, v): return v.visit_add(self)

class Mul:
    def __init__(self, left, right): self.left, self.right = left, right
    def accept(self, v): return v.visit_mul(self)

class Evaluate:
    def visit_num(self, n): return n.value
    def visit_add(self, n): return n.left.accept(self) + n.right.accept(self)
    def visit_mul(self, n): return n.left.accept(self) * n.right.accept(self)

class Show:
    def visit_num(self, n): return str(n.value)
    def visit_add(self, n): return f"({n.left.accept(self)} + {n.right.accept(self)})"
    def visit_mul(self, n): return f"({n.left.accept(self)} * {n.right.accept(self)})"
%%check
e = Add(Num(2), Mul(Num(3), Num(4)))
assert e.accept(Evaluate()) == 14, "2 + 3 * 4 = 14"
assert e.accept(Show()) == "(2 + (3 * 4))", "Нужны скобки вокруг каждой операции"
assert Num(7).accept(Show()) == "7", "Число — без скобок"
%%forbid isinstance|type\( :: Узел сам выбирает метод через accept
%%hint В visit_add вычисли обе стороны: n.left.accept(self).
%%hint Show отличается только тем, что собирает строку.
== interpreter | Интерпретатор
**Interpreter**: правила маленького языка представлены классами или функциями, а выражение — деревом из них.

```
rule = And(Role("капитан"), Not(Banned()))
rule.check(user)
```

Уместен для крошечных языков: фильтры, правила доступа, формулы. Для настоящей грамматики берут готовый разборщик.

Разбор обычно идёт в два шага: текст → **дерево** → выполнение. Дерево можно выполнить много раз, показать или упростить.

`eval()` вместо интерпретатора — дыра: он выполнит любой код из строки пользователя.

## Безопасность маленького языка
Разрешай по списку: какие операции и поля существуют. Всё остальное — ошибка с понятным текстом. Ограничь глубину вложенности и длину выражения, иначе один запрос займёт сервер надолго.

Сообщение об ошибке с местом («символ 14: ожидается число») экономит больше времени, чем новые возможности языка.
? Почему нельзя вычислять формулу пользователя через eval()?
( ) eval() не умеет складывать
(*) Пользователь сможет выполнить любой код
( ) Он работает только с числами
! Свой маленький язык разрешает только то, что в нём описано.
>> Обратная запись | 30
Функция `rpn(text)` вычисляет выражение в обратной польской записи: `"3 4 + 2 *"` → `14`. Операции: `+ - *`. Операции держи в словаре. Если выражение неполное или лишнее — `ValueError`.
%%start
def rpn(text):
    ...
%%solution
OPS = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
}

def rpn(text):
    stack = []
    for token in text.split():
        if token in OPS:
            if len(stack) < 2:
                raise ValueError("не хватает чисел")
            b = stack.pop()
            a = stack.pop()
            stack.append(OPS[token](a, b))
        else:
            stack.append(int(token))
    if len(stack) != 1:
        raise ValueError("выражение неполное")
    return stack[0]
%%check
assert rpn("3 4 + 2 *") == 14, "(3 + 4) * 2 = 14"
assert rpn("10 3 -") == 7, "10 - 3 = 7: первым снимается правый операнд"
assert rpn("5") == 5 and rpn("-5 2 *") == -10, "Числа бывают и отрицательными"
for bad in ("1 +", "1 2", "", "+"):
    try:
        rpn(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"{bad!r} — неверное выражение, нужен ValueError")
%%forbid eval|exec :: Обойдись без eval: он выполнит любой чужой код
%%hint Число — в стек, операция снимает два верхних и кладёт результат.
%%hint Сначала снимается правый операнд b, потом левый a.
=== Модуль 5. Современные паттерны
== repository | Репозиторий и единица работы
**Repository** делает хранилище похожим на коллекцию: `add`, `get`, `list`. Бизнес-код не видит SQL.

```
class CrewRepo(Protocol):
    def get(self, id): ...
    def add(self, member): ...

class SqlCrewRepo: ...          # в работе
class MemoryCrewRepo: ...       # в тестах: обычный словарь
```

**Unit of Work** собирает изменения в одну транзакцию: всё или ничего.

```
with UnitOfWork() as uow:
    uow.crew.add(ada)
    uow.ships.add(orion)
    uow.commit()               # без commit — откат
```

Не нужен, если приложение — тонкая обёртка над таблицами: ORM уже даёт и репозиторий, и единицу работы (`Session` в SQLAlchemy).

## Каким ему быть
Методы называют словами дела: `find_overdue()`, а не `query(sql)`. Возвращает он объекты предметной области, не строки таблицы.

Для тестов пишут второй репозиторий — на словаре. Чтобы они не разошлись, один набор тестов гоняют против обоих.

Отчёты с десятком соединений не обязаны проходить через репозиторий: для чтения удобнее отдельный прямой запрос.
? Главная польза репозитория?
(*) Бизнес-правила можно проверить без базы
( ) Запросы становятся быстрее
( ) Не нужно знать SQL
! В тест подставляют хранилище в памяти.
>> Хранилище в памяти | 30
`MemoryRepo`: `add(item)` хранит словарь по ключу `item["id"]` (повтор id — `ValueError`), `get(id)` — словарь или `None`, `list()` — всё по возрастанию id. Правка полученного словаря не должна менять хранилище, как и с настоящей базой.
%%start
class MemoryRepo:
    ...
%%solution
import copy

class MemoryRepo:
    def __init__(self):
        self._rows = {}

    def add(self, item):
        if item["id"] in self._rows:
            raise ValueError(f"id {item['id']} уже есть")
        self._rows[item["id"]] = copy.deepcopy(item)

    def get(self, id):
        return copy.deepcopy(self._rows.get(id))

    def list(self):
        return [copy.deepcopy(self._rows[k]) for k in sorted(self._rows)]
%%check
r = MemoryRepo()
ada = {"id": 2, "name": "Ада"}
r.add(ada); r.add({"id": 1, "name": "Чен"})
assert r.get(2) == {"id": 2, "name": "Ада"} and r.get(9) is None, "get возвращает словарь или None"
assert [x["id"] for x in r.list()] == [1, 2], "list — по возрастанию id"
ada["name"] = "?"
assert r.get(2)["name"] == "Ада", "Правка исходного словаря изменила хранилище — сохраняй копию"
r.get(2)["name"] = "?"; r.list()[0]["name"] = "?"
assert r.get(2)["name"] == "Ада" and r.get(1)["name"] == "Чен", "Отдавай наружу копии"
try:
    r.add({"id": 1})
except ValueError:
    pass
else:
    raise AssertionError("Повторный id — ValueError")
assert MemoryRepo().list() == [], "Хранилища не должны делить данные"
%%hint Внутри — словарь id → копия записи.
%%hint copy.deepcopy(None) вернёт None, поэтому get можно написать одной строкой.
>> Единица работы | 35
Контекстный менеджер `UnitOfWork(store)`: внутри `with` вызовы `add(key, value)` копятся; `commit()` записывает их в словарь `store`. Выход без `commit()` или по исключению ничего не записывает; исключение не глушится.
%%start
class UnitOfWork:
    ...
%%solution
class UnitOfWork:
    def __init__(self, store):
        self.store = store
        self.pending = {}

    def __enter__(self):
        self.pending = {}
        return self

    def add(self, key, value):
        self.pending[key] = value

    def commit(self):
        self.store.update(self.pending)
        self.pending = {}

    def __exit__(self, exc_type, exc, tb):
        self.pending = {}
        return False
%%check
db = {}
with UnitOfWork(db) as u:
    u.add("a", 1); u.add("b", 2)
    assert db == {}, "До commit() в хранилище пусто"
    u.commit()
assert db == {"a": 1, "b": 2}, "commit() записывает всё сразу"
with UnitOfWork(db) as u:
    u.add("c", 3)
assert "c" not in db, "Без commit() изменения пропадают"
try:
    with UnitOfWork(db) as u:
        u.add("d", 4)
        raise RuntimeError("сбой")
except RuntimeError:
    pass
else:
    raise AssertionError("Исключение не должно пропадать: __exit__ возвращает False")
assert "d" not in db, "При сбое ничего не записано"
%%hint __enter__ возвращает self, __exit__ принимает три аргумента.
%%hint commit: self.store.update(self.pending)
== null_result | Null Object и Result
**Null Object** — «пустой» объект с тем же интерфейсом вместо `None`. Проверки `if x is not None` исчезают.

```
class NullLogger:
    def info(self, text): pass          # делать ничего — тоже поведение

class Service:
    def __init__(self, logger=None):
        self.log = logger or NullLogger()
```

Опасность: молчание может скрыть ошибку. Хорош для журнала и метрик, плох для оплаты.

**Result** — функция возвращает «успех со значением» или «ошибку» явно, а не бросает исключение. Основа Rust, популярен в TypeScript и Kotlin.

```
@dataclass(frozen=True)
class Ok:  value: object
@dataclass(frozen=True)
class Err: error: str
```

Ожидаемые отказы (неверный ввод, нет мест) удобно возвращать; поломки (нет связи с базой) — бросать.

## Не выбрасывай ошибку молча
Result удобен, пока его проверяют. Если вызывающий может его проигнорировать, ошибка пропадёт тише, чем исключение. Поэтому в языках с этим подходом компилятор предупреждает о неиспользованном результате.

Договорись в команде об одном стиле: `None`, исключения и Result вперемешку — худший вариант.
? Где Null Object опасен?
( ) В журнале событий
( ) В сборе метрик
(*) В модуле оплаты: сбой пройдёт незаметно
! «Ничего не сделать» допустимо, только если об этом не нужно знать.
>> Цепочка результатов | 35
Есть `Ok(value)` и `Err(error)`. Напиши `parse_age(text)`: не число → `Err("не число")`, вне 0–150 → `Err("вне диапазона")`, иначе `Ok(число)`. И `chain(result, *steps)`: передаёт значение по шагам, каждый возвращает `Ok` или `Err`; первая ошибка останавливает цепочку.
%%start
from dataclasses import dataclass

@dataclass(frozen=True)
class Ok:
    value: object

@dataclass(frozen=True)
class Err:
    error: str

def parse_age(text):
    ...

def chain(result, *steps):
    ...
%%solution
from dataclasses import dataclass

@dataclass(frozen=True)
class Ok:
    value: object

@dataclass(frozen=True)
class Err:
    error: str

def parse_age(text):
    try:
        age = int(text)
    except ValueError:
        return Err("не число")
    if not 0 <= age <= 150:
        return Err("вне диапазона")
    return Ok(age)

def chain(result, *steps):
    for step in steps:
        if isinstance(result, Err):
            return result
        result = step(result.value)
    return result
%%check
assert parse_age("42") == Ok(42), "'42' → Ok(42)"
assert parse_age("сорок") == Err("не число"), "Не число → Err"
assert parse_age("151") == Err("вне диапазона") and parse_age("-1") == Err("вне диапазона"), "Проверь границы"
assert parse_age("0") == Ok(0) and parse_age("150") == Ok(150), "0 и 150 допустимы"
seen = []
plus = lambda v: Ok(v + 1)
fail = lambda v: Err("стоп")
spy = lambda v: seen.append(v) or Ok(v)
assert chain(Ok(1), plus, plus) == Ok(3), "Значение идёт по шагам"
assert chain(Ok(1), fail, spy) == Err("стоп") and seen == [], "После ошибки шаги не выполняются"
assert chain(Err("x"), spy) == Err("x") and seen == [], "Начальная ошибка тоже останавливает цепочку"
assert chain(Ok(5)) == Ok(5), "Без шагов — тот же результат"
%%hint int(text) бросит ValueError — поймай его.
%%hint В цикле: если result — Err, сразу верни его.
== specification | Спецификация
**Specification** — правило как объект, который можно **складывать**: `active & (captain | veteran)`.

```
class Spec:
    def __init__(self, fn): self.fn = fn
    def __call__(self, x): return self.fn(x)
    def __and__(self, other): return Spec(lambda x: self(x) and other(x))

can_fly = is_licensed & ~is_banned
[c for c in crew if can_fly(c)]
```

Правило получает имя, живёт в одном месте и проверяется отдельно. Те же правила можно превратить в условие запроса к базе — так устроены `Q` в Django и выражения SQLAlchemy.

Для одного условия паттерн избыточен: хватит функции.

## Объяснить отказ
Правило может не только отвечать «да/нет», но и говорить **почему**: «нужен стаж от 3 лет». Составное правило собирает причины всех частей, и человек видит полный список сразу.

Одни и те же спецификации показывают на экране, проверяют при сохранении и превращают в запрос: правило не расходится в трёх местах.
? Что даёт спецификация по сравнению с длинным if?
( ) Более быструю проверку
(*) Именованные правила, которые комбинируются и проверяются по отдельности
( ) Меньше кода при одном условии
! Польза появляется, когда правил много и они повторяются.
>> Складываемые правила | 30
Класс `Spec(fn)`: вызов `spec(x)` возвращает `bool`; операции `&`, `|`, `~` создают новые правила. Как и в обычном `and`, правая часть не вычисляется, если всё решила левая.
%%start
class Spec:
    ...
%%solution
class Spec:
    def __init__(self, fn):
        self.fn = fn

    def __call__(self, x):
        return bool(self.fn(x))

    def __and__(self, other):
        return Spec(lambda x: self(x) and other(x))

    def __or__(self, other):
        return Spec(lambda x: self(x) or other(x))

    def __invert__(self):
        return Spec(lambda x: not self(x))
%%check
even, big = Spec(lambda n: n % 2 == 0), Spec(lambda n: n > 10)
assert even(4) is True and even(3) is False, "spec(x) возвращает bool"
assert [n for n in (4, 11, 12) if (even & big)(n)] == [12], "& — оба правила"
assert [n for n in (4, 11, 12, 3) if (even | big)(n)] == [4, 11, 12], "| — хотя бы одно"
assert [n for n in (4, 11) if (~even)(n)] == [11], "~ — отрицание"
assert [n for n in range(9, 14) if (even & ~big | (big & ~even))(n)] == [10, 11, 13], "Правила складываются в выражения"
hits = []
spy = Spec(lambda n: hits.append(n) or True)
(big & spy)(1); (even | spy)(2)
assert hits == [], "Правая часть не должна вычисляться без нужды"
%%hint Нужны методы __call__, __and__, __or__, __invert__.
%%hint Spec(lambda x: self(x) and other(x))
== resilience | Повтор, предохранитель, идемпотентность
Сеть ломается всегда. Паттерны устойчивости не дают одному сбою уронить всё.

**Timeout** — без него зависший сосед повесит и тебя.

**Retry с задержкой**: 1 с, 2 с, 4 с… плюс случайная добавка (*jitter*), чтобы тысячи клиентов не ударили одновременно. Повторяют только **временные** ошибки: 503 — да, 404 — нет.

**Circuit Breaker** — предохранитель. Три состояния:

- *закрыт* — запросы идут, считаем сбои;
- *открыт* — после N сбоев подряд отвечаем ошибкой сразу, даём соседу отдохнуть;
- *полуоткрыт* — по истечении паузы пробуем один запрос: удача закрывает, сбой открывает снова.

**Idempotency** — повтор не меняет результат. Клиент шлёт ключ операции; сервер помнит ответ и не спишет деньги дважды. Без этого повторять оплату нельзя.

## Считай повторы по всей цепочке
Три слоя, каждый повторяет по три раза, — и один запрос превращается в 27. Повторяй на одном уровне, а всей операции дай общий срок: истёк — прекращай.

**Bulkhead** (переборка): отдельный запас соединений для каждого соседа. Завис один — остальным места хватает, как отсекам корабля.

Тайм-аут без повода не ставят «побольше»: возьми p99 обычного ответа и прибавь запас.
? Какую ошибку имеет смысл повторять?
(*) 503 — сервис временно недоступен
( ) 404 — не найдено
( ) 400 — неверный запрос
! 400 и 404 повторятся с тем же результатом.
? Зачем к задержке добавляют случайность?
( ) Чтобы задержка была короче
( ) Для защиты от взлома
(*) Чтобы клиенты не повторяли запросы одновременно
! Иначе после сбоя все вернутся в одну и ту же секунду и уронят сервис снова.
>> Предохранитель | 40
`Breaker(limit, pause, clock)`, метод `call(fn)`:

- после `limit` сбоев **подряд** предохранитель открыт: `call` бросает `RuntimeError("открыт")`, не вызывая `fn`;
- когда с последнего сбоя прошло не меньше `pause`, пропускает пробный вызов: удача закрывает, сбой снова открывает;
- исключение `fn` летит наружу; удача обнуляет счёт сбоев. Время даёт `clock()`.
%%start
class Breaker:
    ...
%%solution
class Breaker:
    def __init__(self, limit, pause, clock):
        self.limit, self.pause, self.clock = limit, pause, clock
        self.fails = 0
        self.last = None

    def call(self, fn):
        if self.fails >= self.limit and self.clock() - self.last < self.pause:
            raise RuntimeError("открыт")
        try:
            result = fn()
        except Exception:
            self.fails += 1
            self.last = self.clock()
            raise
        self.fails = 0
        return result
%%check
now, calls = [0], []
def _bad():
    calls.append(1); raise ConnectionError("нет связи")
def _ok(): return "ок"
def _err(b, f):
    try: b.call(f)
    except Exception as e: return type(e).__name__
    return None
b = Breaker(2, 10, lambda: now[0])
assert b.call(_ok) == "ок", "Удачный вызов возвращает результат"
assert _err(b, _bad) == "ConnectionError", "Исключение fn летит наружу"
b.call(_ok)
assert _err(b, _bad) == "ConnectionError" and b.call(_ok) == "ок", "Удача обнуляет счёт: сбои должны идти подряд"
_err(b, _bad); _err(b, _bad)
n = len(calls)
assert _err(b, _bad) == "RuntimeError" and len(calls) == n, "Открыт — fn не вызывается"
now[0] = 10
assert _err(b, _bad) == "ConnectionError" and len(calls) == n + 1, "Пауза прошла — один пробный вызов"
assert _err(b, _ok) == "RuntimeError", "Пробный вызов не удался — снова открыт"
now[0] = 20
assert b.call(_ok) == "ок" and _err(b, _bad) == "ConnectionError" and b.call(_ok) == "ок", "Удачная проба закрывает предохранитель"
%%hint Достаточно двух полей: число сбоев подряд и время последнего.
%%hint Открыт, если fails >= limit и пауза ещё не прошла.
>> Оплата один раз | 25
`Payments(charge)`: метод `pay(key, amount)` списывает деньги через `charge(amount)` и помнит ответ по ключу. Повтор с тем же ключом возвращает прежний ответ без списания. Если `charge` бросил исключение, ответ не запоминается — повтор разрешён.
%%start
class Payments:
    ...
%%solution
class Payments:
    def __init__(self, charge):
        self.charge = charge
        self.done = {}

    def pay(self, key, amount):
        if key not in self.done:
            self.done[key] = self.charge(amount)
        return self.done[key]
%%check
log = []
def _charge(a):
    log.append(a)
    if len(log) == 1:
        raise ConnectionError
    return f"чек {len(log)}"
p = Payments(_charge)
try:
    p.pay("k1", 50)
except ConnectionError:
    pass
r = p.pay("k1", 50)
assert r == "чек 2", "После сбоя повтор разрешён"
assert p.pay("k1", 50) == r and log == [50, 50], "Повтор с тем же ключом не списывает деньги"
assert p.pay("k2", 50) != r and len(log) == 3, "Другой ключ — другая оплата"
%%hint Словарь ключ → ответ.
%%hint Если charge бросит исключение, строка присваивания не выполнится — ответ не запомнится сам.
== events | Издатель, подписчик, Outbox
**Pub/Sub** — наблюдатель через посредника: издатель пишет в **тему**, подписчики читают из неё. Стороны не знают друг о друге и могут жить в разных программах (Kafka, RabbitMQ, Redis).

Доставка «хотя бы один раз» — обычное дело: сообщение может прийти **дважды**. Поэтому обработчик делают идемпотентным — помнят номера обработанных.

**Outbox** решает частую беду: заказ записали в базу, а событие отправить не успели — упали. Событие кладут в таблицу `outbox` **в той же транзакции**, а отдельный процесс рассылает и помечает отправленные.

**Producer/Consumer** — очередь между тем, кто создаёт работу, и тем, кто делает. Очередь сглаживает всплески; ограниченная очередь тормозит производителя (*backpressure*).

## Что положить в событие
Номер события (чтобы узнать повтор), время, вид, номер объекта и данные, нужные большинству подписчиков. Слишком худое событие заставит всех идти с вопросами обратно к издателю, слишком толстое свяжет их с его внутренностями.

Сообщения, которые не удалось обработать несколько раз, откладывают в отдельную очередь (dead letter) и разбирают руками, чтобы одно плохое не остановило остальные.
? Почему обработчик сообщений делают идемпотентным?
( ) Так быстрее
( ) Иначе очередь переполнится
(*) Одно сообщение может прийти повторно
! Большинство очередей обещает «не меньше одного раза», а не «ровно один».
? Какую проблему решает Outbox?
(*) Данные записаны, а событие потерялось из-за сбоя между двумя действиями
( ) Очередь работает слишком медленно
( ) Подписчиков слишком много
! Запись и событие сохраняются одной транзакцией.
>> Шина с темами | 30
`Bus`: `subscribe(topic, fn)`, `publish(topic, message)`. Тема `"*"` получает всё. Ошибка одного подписчика не мешает остальным: `publish` возвращает список пойманных исключений.
%%start
class Bus:
    ...
%%solution
class Bus:
    def __init__(self):
        self.subs = {}

    def subscribe(self, topic, fn):
        self.subs.setdefault(topic, []).append(fn)

    def publish(self, topic, message):
        errors = []
        for fn in [*self.subs.get(topic, []), *self.subs.get("*", [])]:
            try:
                fn(message)
            except Exception as exc:
                errors.append(exc)
        return errors
%%check
b, got = Bus(), []
def _boom(m): raise ValueError(m)
b.subscribe("order", _boom)
b.subscribe("order", lambda m: got.append(("order", m)))
b.subscribe("*", lambda m: got.append(("all", m)))
errs = b.publish("order", 1)
assert got == [("order", 1), ("all", 1)], "Сбой первого не должен мешать остальным; «*» получает всё"
assert len(errs) == 1 and isinstance(errs[0], ValueError), "Верни список исключений"
got.clear()
assert b.publish("other", 2) == [] and got == [("all", 2)], "В чужой теме отзовётся только «*»"
%%hint Словарь: тема → список функций.
%%hint try/except вокруг каждого вызова, а не вокруг всего цикла.
>> Обработать один раз | 25
`dedupe(handler)` возвращает функцию от сообщения `{"id": …, …}`: повтор с тем же `id` пропускается и даёт `False`, новое обрабатывается и даёт `True`. Если `handler` упал, сообщение считается необработанным.
%%start
def dedupe(handler):
    ...
%%solution
def dedupe(handler):
    seen = set()

    def on_message(msg):
        if msg["id"] in seen:
            return False
        handler(msg)
        seen.add(msg["id"])
        return True
    return on_message
%%check
log = []
def _h(m):
    log.append(m["id"])
    if m["id"] == 7 and log.count(7) == 1:
        raise RuntimeError
on = dedupe(_h)
assert on({"id": 1}) is True and on({"id": 1}) is False and log == [1], "Повтор пропускается"
try:
    on({"id": 7})
except RuntimeError:
    pass
assert on({"id": 7}) is True, "После сбоя сообщение обрабатывается снова — запоминай id после handler"
assert dedupe(_h)({"id": 1}) is True, "У каждого обработчика своя память"
%%hint Храни множество обработанных id.
%%hint seen.add — после успешного handler(msg), а не до него.
=== Модуль 6. Практикум
== choose | Какой паттерн выбрать
Идём от боли, а не от каталога:

- цепочка `if/elif` по виду → **стратегия**, реестр или словарь;
- `if self.state == …` в каждом методе → **состояние**;
- чужой неудобный интерфейс → **адаптер**;
- сложный запуск из пяти классов → **фасад**;
- нужно добавить кеш, журнал, повтор, не трогая класс → **декоратор** или **заместитель**;
- один изменился — должны узнать другие → **наблюдатель**, шина;
- нужна отмена → **команда** или **хранитель**;
- дерево из частей и групп → **компоновщик**;
- много необязательных шагов сборки → **строитель**;
- бизнес-код не проверить без базы → **репозиторий** и внедрение зависимостей.

Похожие пары:

- адаптер меняет интерфейс, декоратор сохраняет, фасад упрощает, заместитель контролирует доступ;
- стратегию выбирают снаружи, состояние переключается само;
- фабричный метод — один объект через наследование, абстрактная фабрика — семейство через объект.

## Три вопроса перед паттерном
1. Какая правка сейчас дорога? Назови её.
2. Станет ли она дешевле и насколько?
3. Поймёт ли это новый человек без объяснений?

Нет ясного ответа на первый — оставь простой код. Паттерны чаще **появляются** при рефакторинге, чем закладываются заранее.
? Нужно добавить журнал к любому из десяти сервисов с одинаковым интерфейсом. Что взять?
( ) Строитель
(*) Декоратор
( ) Прототип
! Одна обёртка с тем же интерфейсом подойдёт ко всем десяти.
? Заказ проходит «новый → оплачен → отправлен», в каждом методе проверяется текущий этап. Что взять?
( ) Адаптер
( ) Приспособленец
(*) Состояние
! Переходы и поведение этапов собираются в одном месте.
? Папка и файл должны отвечать на size() одинаково. Это…
( ) Мост
(*) Компоновщик
( ) Посредник
! Лист и группа с одним интерфейсом.
? Две службы доставки с разными методами нужно вызывать одинаково. Что взять?
(*) Адаптеры к общему интерфейсу
( ) Одиночку
( ) Хранителя
! По адаптеру на службу — и дальше можно выбирать их как стратегии.
? Окно, где пять элементов влияют друг на друга. Что взять?
( ) Прототип
( ) Интерпретатор
(*) Посредник
! Правила взаимодействия собираются в одном объекте.
== antipatterns | Антипаттерны
Узнавать плохое не менее полезно:

- **Божественный объект** — класс `Manager` на 3000 строк, который знает всё. Лечение: SRP.
- **Лапша** — управление скачет, порядок понять нельзя.
- **Золотой молоток** — любимый паттерн везде: «у меня есть фабрика, где бы её применить».
- **Преждевременная оптимизация** — усложнили то, что не тормозило. Сначала измерь.
- **Преждевременная абстракция** — интерфейс с единственной реализацией «на будущее».
- **Копипаста** — одну и ту же ошибку чинят в пяти местах.
- **Волшебные числа** — `if status == 7`. Дай имя.
- **Анемичная модель** — объекты без поведения, вся логика в «сервисах».

Помощники: **DRY** (знание живёт в одном месте), **KISS** (проще), **YAGNI** (не пиши, пока не понадобилось).

Осторожнее с DRY: похожий код не всегда одно и то же знание. Два правила совпали случайно — завтра разойдутся. Неверная абстракция дороже повторения.

## Как лечить без переписывания
Не останавливай работу ради большой уборки. Правило бойскаута: оставь место чуть чище, чем нашёл. Перед правкой напиши тест на текущее поведение, пусть даже странное: он покажет, что ты сломал.

**Технический долг** — не ругательство, а сознательный заём: запиши, что упростили, почему и когда вернёмся.
? Два метода случайно одинаковы, но меняются по разным причинам. Объединять?
(*) Нет, это разные знания
( ) Да, DRY требует
! После объединения первая же правка потребует флага, и код запутается.
? Интерфейс с одной реализацией, сделанный «на будущее», — это…
( ) Хорошая практика
(*) Преждевременная абстракция
( ) Нарушение LSP
! YAGNI: выделить интерфейс нетрудно и тогда, когда появится вторая реализация.
>> Волшебные числа | 20
Приведи `can_enter` в порядок: вместо чисел — `Enum` с именем `Role` и значениями `GUEST = 1`, `CREW = 2`, `CAPTAIN = 3`. Входить может капитан всегда, а экипаж — если `shift` истинно. Функция возвращает `bool`.
%%start
def can_enter(role, shift):
    if role == 3:
        return True
    if role == 2:
        if shift == True:
            return True
        else:
            return False
    return False
%%solution
from enum import Enum

class Role(Enum):
    GUEST = 1
    CREW = 2
    CAPTAIN = 3

def can_enter(role, shift):
    return role is Role.CAPTAIN or (role is Role.CREW and bool(shift))
%%check
from enum import Enum as _E
assert issubclass(Role, _E), "Role должен быть перечислением Enum"
assert [r.name for r in Role] == ["GUEST", "CREW", "CAPTAIN"] and [r.value for r in Role] == [1, 2, 3], "GUEST, CREW, CAPTAIN = 1, 2, 3"
assert can_enter(Role.CAPTAIN, False) is True, "Капитан входит всегда"
assert can_enter(Role.CREW, True) is True and can_enter(Role.CREW, False) is False, "Экипаж — только в смену"
assert can_enter(Role.GUEST, True) is False, "Гость не входит"
%%hint from enum import Enum; class Role(Enum): …
%%hint Условие умещается в одну строку с or и and.
== final | Экзамен: сервис уведомлений
Соберём несколько паттернов в небольшой системе:

- каналы доставки — **стратегии** с методом `send(user, text)`;
- повтор при сбое — **декоратор** канала;
- запасной путь — **цепочка**: не вышло через первый, пробуем следующий;
- сервис получает всё **снаружи** (DIP) и не меняется при появлении нового канала (OCP).

Начни с малого: сначала один канал, потом обёртка, потом цепочка. Каждая часть проверяется отдельно — это и есть награда за хороший дизайн.
>> Канал с повтором | 30
`Retrying(channel, times)` — декоратор канала: `send(user, text)` пробует до `times` раз. Если все попытки неудачны, последнее исключение летит наружу. Возвращает то, что вернул канал.
%%start
class Retrying:
    ...
%%solution
class Retrying:
    def __init__(self, channel, times):
        self.channel = channel
        self.times = times

    def send(self, user, text):
        for attempt in range(1, self.times + 1):
            try:
                return self.channel.send(user, text)
            except Exception:
                if attempt == self.times:
                    raise
%%check
class _Ch:
    def __init__(self, fails): self.fails, self.n = fails, 0
    def send(self, user, text):
        self.n += 1
        if self.n <= self.fails: raise ConnectionError(self.n)
        return f"{user}:{text}"
c = _Ch(2)
assert Retrying(c, 3).send("Ада", "привет") == "Ада:привет" and c.n == 3, "Третья попытка удачна"
c = _Ch(0)
Retrying(c, 5).send("a", "b")
assert c.n == 1, "После удачи повторять не нужно"
c = _Ch(9)
try:
    Retrying(c, 2).send("a", "b")
except ConnectionError as e:
    assert e.args == (2,) and c.n == 2, "Наружу летит последнее исключение, попыток ровно две"
else:
    raise AssertionError("Все попытки неудачны — нужно исключение")
assert Retrying(Retrying(_Ch(3), 2), 2).send("a", "b") == "a:b", "Обёртки складываются"
%%hint Тот же метод send, что у канала, — поэтому обёртку можно подставить вместо него.
%%hint raise без аргументов в except отправит наружу то же исключение.
>> Сервис уведомлений | 45
`Notifier(channels)` — `channels` это список пар `(имя, канал)`. `notify(user, text)` пробует каналы по порядку и возвращает имя сработавшего; если не сработал ни один — `None`. Метод `on_sent(fn)` подписывает на успех: вызывается `fn(user, имя)`. Ошибка подписчика не отменяет отправку.
%%start
class Notifier:
    ...
%%solution
class Notifier:
    def __init__(self, channels):
        self.channels = list(channels)
        self.listeners = []

    def on_sent(self, fn):
        self.listeners.append(fn)

    def notify(self, user, text):
        for name, channel in self.channels:
            try:
                channel.send(user, text)
            except Exception:
                continue
            self._tell(user, name)
            return name
        return None

    def _tell(self, user, name):
        for fn in list(self.listeners):
            try:
                fn(user, name)
            except Exception:
                pass
%%check
class _Good:
    def __init__(self): self.got = []
    def send(self, u, t): self.got.append((u, t))
class _Bad:
    def send(self, u, t): raise ConnectionError
sms, mail = _Good(), _Good()
n, seen = Notifier([("push", _Bad()), ("sms", sms), ("mail", mail)]), []
n.on_sent(lambda u, ch: 1 / 0)
n.on_sent(lambda u, ch: seen.append((u, ch)))
assert n.notify("Ада", "старт") == "sms", "push сломан — сообщение уходит через sms"
assert sms.got == [("Ада", "старт")] and mail.got == [], "После удачи остальные каналы не нужны, и сбой подписчика не должен вызвать вторую отправку"
assert seen == [("Ада", "sms")], "Подписчики узнают об успехе, даже если один из них упал"
m = Notifier([("push", _Bad())]); m.on_sent(lambda *a: seen.append(a))
assert m.notify("Чен", "x") is None and len(seen) == 1, "Ничего не сработало — None, без события"
%%forbid sms|mail|push :: Сервис не должен знать названия конкретных каналов
%%hint Оповещай подписчиков вне try, который ловит сбой канала.
%%hint for name, channel in self.channels: … return name; после цикла return None.
