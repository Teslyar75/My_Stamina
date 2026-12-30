=== Модуль 1. Основы языка
== hello | Программа, пакеты, вывод
Go — компилируемый язык со строгими типами и простым синтаксисом. На нём написаны Docker и Kubernetes.

```
package main          // исполняемая программа

import "fmt"          // пакет форматированного вывода

func main() {         // с неё начинается работа
	fmt.Println("Orion", 42)
}
```

- `fmt.Println` ставит пробелы и перевод строки, `fmt.Printf` — по шаблону: `%d` — целое, `%s` — строка, `%.2f` — дробное, `%v` — любое, `%+v` — структура с именами полей, `%T` — тип, `\n` — перевод строки;
- неиспользованный импорт или переменная — **ошибка компиляции**;
- имя с заглавной буквы видно из других пакетов (`Println`), со строчной — только внутри своего.

## Настоящий Go
```
go mod init ship     # создать модуль
go run .             # собрать и запустить
go build             # собрать исполняемый файл
go test ./...        # тесты
gofmt -w .           # единый стиль для всех
```

Здесь работает учебный движок: он проверяет типы и исполняет основное подмножество языка, но без дженериков, файлов и сети.

## Почему Go выбирают
Программа собирается в один файл без зависимостей: скопировал на сервер — и работает. Сборка быстрая, код у всех выглядит одинаково благодаря `gofmt`, а параллельность встроена в язык.

Собрать для другой системы можно одной командой: `GOOS=linux GOARCH=amd64 go build`. Строгость компилятора поначалу раздражает, но находит ошибки раньше пользователя.
? Почему Println пишется с заглавной буквы?
( ) Так красивее
(*) Заглавная буква делает имя доступным из других пакетов
( ) Это встроенная функция
! В Go нет слов public/private — видимость решает первая буква.
>> Первый запуск | 10
Напечатай две строки: `Hello, Orion!` и `fuel: 80%` (вторую — через `Printf`; знак процента в шаблоне пишется `%%`).
%%start
package main

import "fmt"

func main() {
	fuel := 80

}
%%solution
package main

import "fmt"

func main() {
	fuel := 80
	fmt.Println("Hello, Orion!")
	fmt.Printf("fuel: %d%%\n", fuel)
}
%%require Printf :: Вторую строку выведи через Printf
%%hint Целое подставляет %d.
== vars | Переменные, типы, константы
```
var speed int = 7     // полная форма
var name string       // нулевое значение: ""
ratio := 0.75         // тип выводится сам, только внутри функций
const Limit = 100
```

У каждой переменной есть **нулевое значение**: `0`, `0.0`, `""`, `false`, `nil`. Мусора в памяти не бывает.

Go не смешивает типы сам:

```
n := 3
half := float64(n) / 2     // 1.5
n / 2                      // 1: деление целых
n * 1.5                    // ошибка компиляции
```

- `int` — 64 бита на обычных машинах, есть `int8 … uint64`; при переполнении число «заворачивается»;
- `byte` — это `uint8`, `rune` — символ Unicode (`int32`);
- `iota` нумерует константы: `const ( Low = iota; Mid; High )` → 0, 1, 2.

`:=` объявляет, `=` присваивает. Внутри блока `:=` создаст **новую** переменную, даже если имя уже есть снаружи — это затенение, частый источник ошибок.

## Затенение на примере
```
err := first()
if ok {
	x, err := second()   // это ДРУГАЯ err, внешняя не изменилась
	use(x, err)
}
return err               // ошибка second потеряна
```

Лекарство — объявить `x` заранее и писать `=`. Находит такое `go vet` с дополнительной проверкой и линтеры.

Константа без типа гибка: `const k = 2` подойдёт и к `int`, и к `float64`.
? Что выведет fmt.Println(7 / 2)?
( ) 3.5
(*) 3
( ) 4
! Оба операнда целые, поэтому дробная часть отбрасывается.
>> Средняя скорость | 15
Даны целые `km` и `hours`. Напечатай среднюю скорость с одним знаком после точки: `37.5`.
%%start
package main

import "fmt"

func main() {
	km, hours := 150, 4

}
%%solution
package main

import "fmt"

func main() {
	km, hours := 150, 4
	fmt.Printf("%.1f\n", float64(km)/float64(hours))
}
%%require float64 :: Приведи к float64 до деления
%%hint Приводить нужно до деления: float64(km) / float64(hours).
== control | if, for, switch
Цикл в Go один — `for`:

```
for i := 0; i < 3; i++ { }      // со счётчиком
for fuel > 0 { fuel-- }         // как while
for { break }                   // бесконечный
for i := range 5 { }            // 0..4, с Go 1.22
```

Скобок вокруг условия нет, фигурные обязательны, `{` — на той же строке. У `if` может быть короткое объявление, живущее только внутри:

```
if n := len(name); n > 5 {
	fmt.Println("длинное", n)
}
```

`switch` не требует `break`: выполняется одна ветка. Без выражения он заменяет цепочку `if`:

```
switch {
case fuel < 10:
	fmt.Println("тревога")
case fuel < 50:
	fmt.Println("мало")
default:
	fmt.Println("хватит")
}
```

## Полезные мелочи
Выйти сразу из двух циклов помогает метка: `outer:` перед внешним и `break outer` внутри. Обычный `break` внутри `switch` прерывает только `switch`, а не цикл вокруг него.

В `case` можно перечислить несколько значений: `case "sat", "sun":`. Провалиться в следующую ветку — только явно, словом `fallthrough`; нужно это редко.
? Нужен ли break в конце case?
( ) Да, иначе выполнится следующий
(*) Нет, ветка заканчивается сама
! Проваливаться дальше нужно явно — словом fallthrough.
>> Сумма кратных | 20
Напечатай сумму чисел от 1 до 100, которые делятся на 3 или на 5.
%%start
package main

import "fmt"

func main() {

}
%%solution
package main

import "fmt"

func main() {
	sum := 0
	for i := 1; i <= 100; i++ {
		if i%3 == 0 || i%5 == 0 {
			sum += i
		}
	}
	fmt.Println(sum)
}
%%require \bfor\b :: Посчитай циклом
%%hint «или» — это ||, остаток — %.
>> Градусы тревоги | 20
Для каждого значения из `[]int{5, 30, 80}` напечатай строку `5 тревога`, `30 мало`, `80 хватит` (до 10, до 50, иначе) через `switch`.
%%start
package main

import "fmt"

func main() {
	for _, f := range []int{5, 30, 80} {

	}
}
%%solution
package main

import "fmt"

func main() {
	for _, f := range []int{5, 30, 80} {
		switch {
		case f < 10:
			fmt.Println(f, "тревога")
		case f < 50:
			fmt.Println(f, "мало")
		default:
			fmt.Println(f, "хватит")
		}
	}
}
%%require switch :: Используй switch
%%hint switch без выражения проверяет условия сверху вниз.
== funcs | Функции и ошибки
Функция может вернуть несколько значений. Последним обычно идёт **ошибка**:

```
func divide(a, b float64) (float64, error) {
	if b == 0 {
		return 0, errors.New("деление на ноль")
	}
	return a / b, nil
}

res, err := divide(1, 0)
if err != nil {
	fmt.Println("ошибка:", err)
	return
}
```

В Go нет исключений: ошибка — обычное значение, и её проверяют сразу. Это многословно, зато видно каждое место, где может сломаться.

- `_` отбрасывает ненужное значение. Не отбрасывай так ошибки;
- `func sum(nums ...int)` принимает сколько угодно; срез передают как `sum(list...)`;
- `defer f.Close()` выполнится при выходе из функции, даже при панике; несколько `defer` идут в обратном порядке;
- функция — значение: её можно хранить и передавать, внутри она помнит внешние переменные (замыкание).

## Как писать обработку ошибок
Сначала проверяют плохое и выходят, а основной путь идёт без отступа, сверху вниз. Так функция читается как рассказ.

Текст ошибки пишут со строчной буквы и без точки: его вложат в другой. Добавляй, **что делал**: «чтение настроек: файл не найден» полезнее, чем просто «файл не найден».

Аргументы `defer` вычисляются сразу, а вызов — в конце.
? Когда выполнится defer?
( ) Сразу
(*) При выходе из функции
( ) В конце программы
! Аргументы вычисляются сразу, а сам вызов — при выходе из функции.
>> Безопасный корень | 25
Напиши `safeSqrt(x float64) (float64, error)`: для отрицательного — ошибка с текстом `отрицательное число`. В `main` вызов уже есть.
%%start
package main

import (
	"errors"
	"fmt"
	"math"
)

func main() {
	for _, x := range []float64{16, -1} {
		r, err := safeSqrt(x)
		if err != nil {
			fmt.Println("ошибка:", err)
			continue
		}
		fmt.Println(r)
	}
}
%%solution
package main

import (
	"errors"
	"fmt"
	"math"
)

func safeSqrt(x float64) (float64, error) {
	if x < 0 {
		return 0, errors.New("отрицательное число")
	}
	return math.Sqrt(x), nil
}

func main() {
	for _, x := range []float64{16, -1} {
		r, err := safeSqrt(x)
		if err != nil {
			fmt.Println("ошибка:", err)
			continue
		}
		fmt.Println(r)
	}
}
%%hint При успехе вторым значением верни nil.
%%hint errors.New("…") создаёт ошибку.
>> Замыкание-счётчик | 25
Функция `counter()` возвращает функцию, которая при каждом вызове отдаёт 1, 2, 3… У каждого счётчика своё число.
%%start
package main

import "fmt"

func main() {
	a, b := counter(), counter()
	fmt.Println(a(), a(), b(), a())
}
%%solution
package main

import "fmt"

func counter() func() int {
	n := 0
	return func() int {
		n++
		return n
	}
}

func main() {
	a, b := counter(), counter()
	fmt.Println(a(), a(), b(), a())
}
%%hint Тип результата — func() int.
%%hint Переменная n живёт во внешней функции, внутренняя её увеличивает.
=== Модуль 2. Данные
== slices | Массивы и срезы
Массив `[3]int` имеет фиксированную длину и копируется целиком. На практике используют **срез** `[]int` — окно в массив: указатель, длина `len`, ёмкость `cap`.

```
s := []int{1, 2, 3}
s = append(s, 4)          // результат обязательно присвоить
part := s[1:3]            // [2 3] — тот же массив!
for i, v := range s { }
buf := make([]int, 0, 100)   // длина 0, место под 100
```

## Общая память
`part` смотрит в тот же массив. `part[0] = 99` изменит и `s`. А `append(part, …)` запишет поверх `s`, если хватает ёмкости, или создаст новый массив, если нет. Нужна независимая копия — скопируй:

```
cp := make([]int, len(s))
copy(cp, s)
```

- `v` в `range` — копия: чтобы изменить элемент, пиши `s[i] = …`;
- нулевой срез `nil` пуст и готов к `append`;
- выход за границу — паника во время работы.

## Как растёт срез
Когда ёмкость кончилась, `append` выделяет массив побольше и копирует туда всё. Если размер известен заранее, `make([]T, 0, n)` избавит от лишних копий.

Удалить элемент: `s = append(s[:i], s[i+1:]...)` или `slices.Delete`. Пакет `slices` умеет сортировать, искать и сравнивать, писать это руками не нужно.

Маленький срез от огромного массива держит в памяти весь массив. Нужен кусочек надолго — скопируй.
? s := []int{1,2,3}; p := s[:2]; p[0] = 9. Чему равно s[0]?
( ) 1
(*) 9
! Срез не копирует данные: p и s смотрят в один массив.
>> Фильтр | 20
Напиши `evens(nums []int) []int`: только чётные числа, исходный срез не меняй.
%%start
package main

import "fmt"

func main() {
	src := []int{4, 7, 10, 3, 8}
	fmt.Println(evens(src), src)
}
%%solution
package main

import "fmt"

func evens(nums []int) []int {
	var out []int
	for _, n := range nums {
		if n%2 == 0 {
			out = append(out, n)
		}
	}
	return out
}

func main() {
	src := []int{4, 7, 10, 3, 8}
	fmt.Println(evens(src), src)
}
%%hint Начни с var out []int и добавляй через append.
>> Независимая копия | 25
`reversed` портит исходный срез. Исправь: верни новый срез в обратном порядке, `src` должен остаться `[1 2 3 4]`.
%%start
package main

import "fmt"

func reversed(s []int) []int {
	for i, j := 0, len(s)-1; i < j; i, j = i+1, j-1 {
		s[i], s[j] = s[j], s[i]
	}
	return s
}

func main() {
	src := []int{1, 2, 3, 4}
	fmt.Println(reversed(src), src)
}
%%solution
package main

import "fmt"

func reversed(s []int) []int {
	out := make([]int, len(s))
	copy(out, s)
	for i, j := 0, len(out)-1; i < j; i, j = i+1, j-1 {
		out[i], out[j] = out[j], out[i]
	}
	return out
}

func main() {
	src := []int{1, 2, 3, 4}
	fmt.Println(reversed(src), src)
}
%%hint make([]int, len(s)) и copy(out, s) дадут отдельный массив.
== maps | Словари и строки
```
fuel := map[string]int{"Orion": 80, "Vega": 35}
fuel["Lyra"] = 60
delete(fuel, "Vega")

amount, ok := fuel["Nova"]    // 0, false
if !ok { fmt.Println("нет такого") }
```

- чтение отсутствующего ключа даёт нулевое значение, поэтому `counts[word]++` работает сразу;
- `var m map[string]int` — это `nil`: читать можно, запись вызовет панику. Создавай через `make` или литерал;
- порядок обхода **случайный** и меняется намеренно. Нужен порядок — собери ключи в срез и отсортируй: `sort.Strings(keys)`.

## Строки
Строка — неизменяемые байты в UTF-8. `len("Привет")` — 12 байт, а не 6 букв. `range` идёт по символам (`rune`), `s[i]` — байт.

Пакет `strings`: `Split`, `Join`, `Fields`, `Contains`, `ToUpper`, `TrimSpace`, `Repeat`. Числа: `strconv.Atoi("42")`, `strconv.Itoa(42)`.

## Словарь как множество
Отдельного типа для множества нет, берут `map[string]bool`: `if seen[name]` читается естественно, отсутствие ключа даёт `false`.

Ключом может быть всё, что сравнивается через `==`: числа, строки, структуры из них. Срез — нельзя. Писать в словарь из нескольких горутин без замка запрещено: программа аварийно завершится.

Строку по частям собирай через `strings.Builder`, а не сложением в цикле.
? Чему равно len("Мир")?
( ) 3
(*) 6
! Кириллические буквы занимают в UTF-8 по два байта. Число символов — len([]rune(s)).
>> Подсчёт слов | 30
Посчитай слова в `text` и напечатай по алфавиту строками вида `ship: 2`.
%%start
package main

import (
	"fmt"
	"sort"
	"strings"
)

func main() {
	text := "red ship blue ship red ship"

}
%%solution
package main

import (
	"fmt"
	"sort"
	"strings"
)

func main() {
	text := "red ship blue ship red ship"
	counts := map[string]int{}
	for _, w := range strings.Fields(text) {
		counts[w]++
	}
	var keys []string
	for k := range counts {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		fmt.Printf("%s: %d\n", k, counts[k])
	}
}
%%require sort\. :: Порядок обхода map случаен: отсортируй ключи
%%hint strings.Fields(text) делит по пробелам.
%%hint Ключи собери в срез, отсортируй и иди по нему.
== structs | Структуры, методы, указатели
```
type Ship struct {
	Name string
	Fuel int
}

func (s Ship) Status() string {      // получатель — копия
	return fmt.Sprintf("%s: %d", s.Name, s.Fuel)
}

func (s *Ship) Refuel(n int) {       // получатель — указатель: меняет оригинал
	s.Fuel += n
}
```

Всё в Go передаётся **по значению**: функция получает копию. Чтобы изменить оригинал, передают адрес: `&ship` — взять адрес, `*p` — значение по адресу; к полям Go обращается сам: `p.Fuel`.

- метод меняет объект или объект большой → получатель `*T`;
- у одного типа не смешивай получателей без причины;
- «конструктор» — обычная функция: `func NewShip(name string) *Ship`. Вернуть адрес локальной переменной безопасно;
- обращение через `nil`-указатель — паника.

**Встраивание** вместо наследования: `type Scout struct { Ship; Range int }` — у `Scout` доступны поля и методы `Ship`.

## Значение или указатель
Передача по значению — это безопасность: функция не испортит чужое. Указатель нужен, чтобы менять оригинал, не копировать большое или выразить «может не быть» через `nil`.

Структуры сравниваются через `==`, если сравнимы все поля. Метки у полей управляют переводом в JSON, и попадают туда только поля с заглавной буквы:

```
Name string `json:"name"`
```
? Метод func (s Ship) Burn() { s.Fuel-- } вызвали у корабля. Что с топливом?
( ) Уменьшилось
(*) Не изменилось
! Метод уменьшил топливо копии. Нужен получатель *Ship.
>> Счёт экипажа | 30
Опиши `Account` с полем `Balance int` и методами `Deposit(n int)` и `Withdraw(n int) error` (если не хватает — ошибка `недостаточно средств`, баланс не меняется).
%%start
package main

import (
	"errors"
	"fmt"
)

func main() {
	a := &Account{}
	a.Deposit(100)
	fmt.Println(a.Withdraw(30), a.Balance)
	fmt.Println(a.Withdraw(500), a.Balance)
}
%%solution
package main

import (
	"errors"
	"fmt"
)

type Account struct {
	Balance int
}

func (a *Account) Deposit(n int) { a.Balance += n }

func (a *Account) Withdraw(n int) error {
	if n > a.Balance {
		return errors.New("недостаточно средств")
	}
	a.Balance -= n
	return nil
}

func main() {
	a := &Account{}
	a.Deposit(100)
	fmt.Println(a.Withdraw(30), a.Balance)
	fmt.Println(a.Withdraw(500), a.Balance)
}
%%hint Методы меняют счёт, значит, получатель — *Account.
== interfaces | Интерфейсы
Интерфейс — набор методов. Тип реализует его **сам собой**, если методы есть; слова `implements` нет.

```
type Shape interface {
	Area() float64
}

func total(shapes []Shape) float64 {
	sum := 0.0
	for _, s := range shapes {
		sum += s.Area()
	}
	return sum
}
```

Маленькие интерфейсы лучше больших. Самые известные — из одного метода: `error` (`Error() string`), `fmt.Stringer` (`String() string` — как печатать себя), `io.Reader`.

`any` — пустой интерфейс: подходит любое значение. Достают его проверкой типа:

```
n, ok := v.(int)
switch x := v.(type) {
case int:    fmt.Println("целое", x)
case string: fmt.Println("строка", x)
}
```

Совет: принимай интерфейсы, возвращай конкретные типы.

## Ловушка nil
Интерфейс хранит пару: тип и значение. Если положить в него нулевой указатель, пара уже не пустая, и `err != nil` окажется истиной. Поэтому функция возвращает `error` и явный `nil`, а не переменную своего типа ошибки.

Интерфейс объявляют там, где им **пользуются**: функция говорит, что ей нужно, а тип об этом может даже не знать. Для теста достаточно маленькой подделки с одним методом.
? Как тип объявляет, что реализует интерфейс?
( ) implements Shape
( ) Наследованием
(*) Никак: достаточно нужных методов
! Интерфейс можно описать позже и для чужого типа.
>> Фигуры | 35
Добавь типы `Rect{W, H}` и `Circle{R}` (поля `float64`), чтобы оба подходили под `Shape`. Площадь круга — `math.Pi * R * R`.
%%start
package main

import (
	"fmt"
	"math"
)

type Shape interface {
	Area() float64
}

func main() {
	for _, s := range []Shape{Rect{2, 3}, Circle{1}} {
		fmt.Printf("%.2f\n", s.Area())
	}
}
%%solution
package main

import (
	"fmt"
	"math"
)

type Shape interface {
	Area() float64
}

type Rect struct{ W, H float64 }
type Circle struct{ R float64 }

func (r Rect) Area() float64   { return r.W * r.H }
func (c Circle) Area() float64 { return math.Pi * c.R * c.R }

func main() {
	for _, s := range []Shape{Rect{2, 3}, Circle{1}} {
		fmt.Printf("%.2f\n", s.Area())
	}
}
%%hint Метод с точной сигнатурой Area() float64 у каждого типа.
>> Научи печатать себя | 25
Сделай так, чтобы `fmt.Println(l)` для типа `Level` печатал `low`, `mid`, `high`, а не число.
%%start
package main

import "fmt"

type Level int

const (
	Low Level = iota
	Mid
	High
)

func main() {
	for _, l := range []Level{Low, Mid, High} {
		fmt.Println(l)
	}
}
%%solution
package main

import "fmt"

type Level int

const (
	Low Level = iota
	Mid
	High
)

func (l Level) String() string {
	return []string{"low", "mid", "high"}[l]
}

func main() {
	for _, l := range []Level{Low, Mid, High} {
		fmt.Println(l)
	}
}
%%hint fmt ищет у значения метод String() string.
== errs | Ошибки глубже: обёртка, Is, As, panic
Ошибку дополняют контекстом, не теряя причины — через `%w`:

```
var ErrNoFuel = errors.New("нет топлива")

func launch() error {
	return fmt.Errorf("запуск Orion: %w", ErrNoFuel)
}

err := launch()
errors.Is(err, ErrNoFuel)     // true — причина найдена внутри цепочки
err == ErrNoFuel              // false — это уже другая ошибка
```

Свой тип ошибки хранит данные, а `errors.As` достаёт его из цепочки:

```
type CodeError struct{ Code int }
func (e *CodeError) Error() string { return fmt.Sprintf("код %d", e.Code) }

var ce *CodeError
if errors.As(err, &ce) { fmt.Println(ce.Code) }
```

`panic` — для ошибок программиста (выход за границу), а не для «файл не найден». `recover()` ловит панику и работает только внутри `defer`.

## Когда что использовать
- вызывающему всё равно, какая ошибка, — обычный текст;
- он должен отличить один случай — именованная переменная и `errors.Is`;
- ему нужны данные (код, поле) — свой тип и `errors.As`.

Ошибку либо обрабатывают, либо передают выше, но не делают то и другое: иначе в журнале окажется пять записей об одном сбое.
? Почему err == ErrNoFuel не сработает после обёртки?
(*) Errorf создал новую ошибку, исходная лежит внутри
( ) Ошибки нельзя сравнивать
( ) Нужен %v
! errors.Is проходит по всей цепочке обёрток.
>> Причина внутри | 35
Допиши `load(name string) error`: для `"Orion"` — `nil`, иначе ошибка с текстом `load Vega: not found`, внутри которой лежит `ErrNotFound`.
%%start
package main

import (
	"errors"
	"fmt"
)

var ErrNotFound = errors.New("not found")

func main() {
	fmt.Println(load("Orion"))
	err := load("Vega")
	fmt.Println(err)
	fmt.Println(errors.Is(err, ErrNotFound))
}
%%solution
package main

import (
	"errors"
	"fmt"
)

var ErrNotFound = errors.New("not found")

func load(name string) error {
	if name != "Orion" {
		return fmt.Errorf("load %s: %w", name, ErrNotFound)
	}
	return nil
}

func main() {
	fmt.Println(load("Orion"))
	err := load("Vega")
	fmt.Println(err)
	fmt.Println(errors.Is(err, ErrNotFound))
}
%%require %w :: Оберни причину через %w
%%hint fmt.Errorf("load %s: %w", name, ErrNotFound)
>> Поймать панику | 35
Функция `safeDiv(a, b int) (res int, err error)` не должна ронять программу при делении на ноль: поймай панику и верни ошибку `сбой: …` с её текстом.
%%start
package main

import "fmt"

func safeDiv(a, b int) (res int, err error) {
	return a / b, nil
}

func main() {
	fmt.Println(safeDiv(7, 2))
	fmt.Println(safeDiv(1, 0))
}
%%solution
package main

import "fmt"

func safeDiv(a, b int) (res int, err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("сбой: %v", r)
		}
	}()
	return a / b, nil
}

func main() {
	fmt.Println(safeDiv(7, 2))
	fmt.Println(safeDiv(1, 0))
}
%%require recover :: Здесь нужны defer и recover
%%hint recover() вызывают внутри defer func() { … }().
%%hint Именованный результат err можно изменить прямо в defer.
=== Модуль 3. Параллельность
== goroutines | Горутины и WaitGroup
`go f()` запускает функцию одновременно с остальными. Горутина дешёвая: их запускают тысячами.

Программа заканчивается вместе с `main` и **не ждёт** горутин. Ждёт их `sync.WaitGroup`:

```
var wg sync.WaitGroup
for _, name := range ships {
	wg.Add(1)               // до запуска
	go func() {
		defer wg.Done()     // при любом выходе
		check(name)
	}()
}
wg.Wait()
```

## Гонка данных
Если две горутины меняют одну переменную, результат непредсказуем: `n++` — это чтение, сложение и запись. Защищает `sync.Mutex`:

```
mu.Lock()
n++
mu.Unlock()
```

Гонки ищет `go run -race`. В учебном движке горутины переключаются только на каналах, `sync` и `time.Sleep`, поэтому гонку здесь не увидеть — привыкай защищать общие данные сразу.

## Кто отвечает за горутину
Запуская её, сразу ответь: когда она закончится и кто об этом узнает? Нет ответа — будет утечка.

Паника в горутине роняет **всю** программу, поймать её можно только внутри самой горутины. Для группы задач, где важна первая ошибка, есть пакет `errgroup`.

Для простого счётчика вместо замка хватает `sync/atomic`.
? Что будет, если не вызвать wg.Wait()?
( ) Ошибка компиляции
(*) main может закончиться раньше, и работа горутин пропадёт
( ) Ничего
! Никто не обещал, что горутины успеют.
>> Параллельная сумма | 35
Для каждого `n` от 1 до 100 запусти горутину, прибавляющую `n` к общей `sum`. Дождись всех, защити `sum` мьютексом, напечатай результат.
%%start
package main

import (
	"fmt"
	"sync"
)

func main() {
	sum := 0
	var wg sync.WaitGroup
	var mu sync.Mutex

	wg.Wait()
	fmt.Println(sum)
}
%%solution
package main

import (
	"fmt"
	"sync"
)

func main() {
	sum := 0
	var wg sync.WaitGroup
	var mu sync.Mutex
	for n := 1; n <= 100; n++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			mu.Lock()
			sum += n
			mu.Unlock()
		}()
	}
	wg.Wait()
	fmt.Println(sum)
}
%%require \bgo\s+func|\bgo\s+\w+\( :: Запусти горутины словом go
%%require \.Lock\( :: Защити sum мьютексом
%%hint wg.Add(1) — перед go, defer wg.Done() — первой строкой внутри.
== channels | Каналы
Канал передаёт значения между горутинами. Девиз Go: «не общайтесь через общую память — передавайте данные через общение».

```
ch := make(chan int)      // без буфера: отправка ждёт получателя
ch <- 5                   // отправить
v := <-ch                 // получить
v, ok := <-ch             // ok == false: канал закрыт и пуст
close(ch)                 // закрывает только отправитель
for v := range ch { }     // до закрытия
```

- `make(chan int, 10)` — с буфером: отправка ждёт, только когда он полон;
- запись в закрытый канал — паника;
- если все горутины ждут друг друга, Go завершит программу: `all goroutines are asleep - deadlock!`;
- `chan<- int` — только отправка, `<-chan int` — только приём: пиши это в параметрах.

## Канал или замок
Передаёшь данные или владение ими — канал. Защищаешь общую переменную на короткое время — `Mutex`. Замок проще, и стыдиться его не нужно.

Канал без буфера — ещё и точка встречи: отправитель знает, что значение забрали. Буфер развязывает стороны, но маскирует медленного получателя: он заполнится, и проблема вернётся.

Чтение из `nil`-канала ждёт вечно.
? Что сделает ch <- 1 в main для канала без буфера, если никто не читает?
( ) Положит значение и пойдёт дальше
(*) Остановится навсегда: deadlock
! Без буфера отправитель и получатель должны встретиться.
>> Конвейер | 35
Напиши `squares(in <-chan int) <-chan int`: возвращает канал с квадратами входных чисел и закрывает его, когда вход закончился.
%%start
package main

import "fmt"

func main() {
	in := make(chan int)
	go func() {
		for i := 1; i <= 4; i++ {
			in <- i
		}
		close(in)
	}()
	for v := range squares(in) {
		fmt.Println(v)
	}
}
%%solution
package main

import "fmt"

func squares(in <-chan int) <-chan int {
	out := make(chan int)
	go func() {
		defer close(out)
		for v := range in {
			out <- v * v
		}
	}()
	return out
}

func main() {
	in := make(chan int)
	go func() {
		for i := 1; i <= 4; i++ {
			in <- i
		}
		close(in)
	}()
	for v := range squares(in) {
		fmt.Println(v)
	}
}
%%hint Функция должна сразу вернуть канал, а писать в него — горутина внутри.
%%hint Без close(out) внешний range зависнет.
== select | select, таймауты, пул рабочих
`select` ждёт сразу несколько каналов и берёт готовый:

```
select {
case v := <-results:
	fmt.Println(v)
case <-time.After(2 * time.Second):
	fmt.Println("таймаут")
}
```

Ветка `default` делает проверку мгновенной, без ожидания.

**Пул рабочих** ограничивает нагрузку: несколько горутин читают один канал заданий.

```
for w := 0; w < 3; w++ {
	go func() {
		for job := range jobs { results <- work(job) }
	}()
}
```

В настоящих программах отмену и сроки передают через `context.Context` первым параметром: `ctx, cancel := context.WithTimeout(…)`, а горутина следит за `<-ctx.Done()`. Горутина, которую никто не остановил, — утечка.

## Отмена через context
```
ctx, cancel := context.WithTimeout(ctx, 2*time.Second)
defer cancel()               // освободить таймер в любом случае
select {
case v := <-work(ctx):
	use(v)
case <-ctx.Done():
	return ctx.Err()         // истёк срок или отменили сверху
}
```

Если готовы сразу несколько веток, `select` выбирает случайную: порядок `case` не даёт приоритета.
? Зачем ограничивать число рабочих?
( ) Горутины дорого стоят
(*) Чтобы не перегрузить базу, сеть или чужой сервис
( ) Их не может быть больше 100
! Сами горутины дёшевы, но тысяча одновременных запросов к базе — нет.
>> Кто быстрее | 30
Функция `fetch(ch)` ответит через 50 мс. Жди ответ не дольше 10 мс: если не успел, напечатай `таймаут`, иначе — ответ.
%%start
package main

import (
	"fmt"
	"time"
)

func fetch(ch chan string) {
	time.Sleep(50 * time.Millisecond)
	ch <- "ответ"
}

func main() {
	ch := make(chan string, 1)
	go fetch(ch)

}
%%solution
package main

import (
	"fmt"
	"time"
)

func fetch(ch chan string) {
	time.Sleep(50 * time.Millisecond)
	ch <- "ответ"
}

func main() {
	ch := make(chan string, 1)
	go fetch(ch)
	select {
	case s := <-ch:
		fmt.Println(s)
	case <-time.After(10 * time.Millisecond):
		fmt.Println("таймаут")
	}
}
%%require select :: Используй select
%%hint Второй случай: case <-time.After(10 * time.Millisecond):
=== Модуль 4. К настоящим проектам
== project | Модули, тесты, дженерики
```
ship/
  go.mod              // имя модуля и зависимости
  main.go
  internal/nav/nav.go // package nav: виден только внутри модуля
  internal/nav/nav_test.go
```

Тест лежит рядом с кодом. Принято писать его **таблицей**:

```
func TestAbs(t *testing.T) {
	cases := []struct{ in, want int }{{-2, 2}, {0, 0}, {3, 3}}
	for _, c := range cases {
		if got := Abs(c.in); got != c.want {
			t.Errorf("Abs(%d) = %d, нужно %d", c.in, got, c.want)
		}
	}
}
```

**Дженерики** — один код для разных типов:

```
func Max[T int | float64 | string](a, b T) T {
	if a > b { return a }
	return b
}
```

Они хороши для контейнеров и алгоритмов. Если нужны разные **действия**, подойдёт интерфейс.

HTTP-сервер есть в стандартной библиотеке:

```
http.HandleFunc("GET /ships/{id}", func(w http.ResponseWriter, r *http.Request) {
	fmt.Fprintln(w, "ship", r.PathValue("id"))
})
log.Fatal(http.ListenAndServe(":8080", nil))
```

## Как растёт проект
Начинай с одного `main.go`. Появилась самостоятельная часть — вынеси в пакет, названный по делу: `nav`, `store`, а не `utils`. Циклы между пакетами запрещены компилятором, и это подсказка: границу провели неверно.

Команды на каждый день: `go vet ./...` ищет подозрительное, `go test -race ./...` — гонки, `go mod tidy` убирает лишние зависимости, `go test -bench .` измеряет скорость.
? Где в Go принято хранить тесты?
( ) В отдельной папке tests
(*) Рядом с кодом, в файлах *_test.go
! go test сам находит функции TestXxx в этих файлах.
? Когда лучше интерфейс, а не дженерик?
(*) Когда у типов разное поведение за одним методом
( ) Всегда
( ) Когда нужен контейнер для любых типов
! Дженерик — одинаковый код для разных типов, интерфейс — разный код за одним именем.
== exam | Экзамен: пул проверок
Соединяем всё: структуры, ошибки, горутины, каналы, сортировку.

Порядок ответов от параллельных рабочих непредсказуем. Поэтому результаты собирают и сортируют или кладут по номеру задания.
? Почему нельзя просто печатать результат внутри горутин?
( ) Println не работает в горутинах
(*) Порядок строк будет каждый раз разным
! Собери всё, отсортируй и печатай в одном месте.
>> Проверка флота | 60
Есть `check(s Ship) error`. Запусти **3 рабочих**, которые берут корабли из канала `jobs`, и собери результаты. Напечатай по алфавиту: `Lyra ok` или `Vega ошибка: мало топлива`.
%%start
package main

import (
	"errors"
	"fmt"
	"sort"
	"sync"
)

type Ship struct {
	Name string
	Fuel int
}

type Result struct {
	Name string
	Err  error
}

func check(s Ship) error {
	if s.Fuel < 40 {
		return errors.New("мало топлива")
	}
	return nil
}

func main() {
	ships := []Ship{{"Vega", 35}, {"Orion", 80}, {"Lyra", 60}, {"Atlas", 10}, {"Nova", 90}}

}
%%solution
package main

import (
	"errors"
	"fmt"
	"sort"
	"sync"
)

type Ship struct {
	Name string
	Fuel int
}

type Result struct {
	Name string
	Err  error
}

func check(s Ship) error {
	if s.Fuel < 40 {
		return errors.New("мало топлива")
	}
	return nil
}

func main() {
	ships := []Ship{{"Vega", 35}, {"Orion", 80}, {"Lyra", 60}, {"Atlas", 10}, {"Nova", 90}}
	jobs := make(chan Ship)
	results := make(chan Result)
	var wg sync.WaitGroup
	for w := 0; w < 3; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for s := range jobs {
				results <- Result{s.Name, check(s)}
			}
		}()
	}
	go func() {
		for _, s := range ships {
			jobs <- s
		}
		close(jobs)
		wg.Wait()
		close(results)
	}()
	var all []Result
	for r := range results {
		all = append(all, r)
	}
	sort.Slice(all, func(i, j int) bool { return all[i].Name < all[j].Name })
	for _, r := range all {
		if r.Err != nil {
			fmt.Println(r.Name, "ошибка:", r.Err)
		} else {
			fmt.Println(r.Name, "ok")
		}
	}
}
%%require \bgo\b :: Проверки должны идти в горутинах
%%require chan :: Раздай задания через канал
%%hint Рабочий: for s := range jobs { results <- Result{s.Name, check(s)} }
%%hint Отправку заданий, close(jobs), wg.Wait() и close(results) вынеси в отдельную горутину, иначе main заблокируется.
%%after Этот каркас — «раздать, обработать параллельно, собрать» — встречается в Go повсюду. Попробуй в настоящем Go: сохрани в main.go и выполни go run main.go.
