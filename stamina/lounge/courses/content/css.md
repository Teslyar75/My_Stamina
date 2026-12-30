=== Модуль 1. Основы
== selectors | Селекторы
Правило CSS: **кого** оформляем и **как**.

```
.note {              /* селектор */
  color: navy;       /* свойство: значение */
}
```

- `p` — все абзацы, `.note` — класс, `#main` — id;
- `nav a` — ссылки внутри nav на любой глубине, `nav > a` — только прямые дети;
- `h2 + p` — абзац сразу после h2, `h2 ~ p` — все последующие соседи;
- `[type="email"]` — по атрибуту;
- `a, button` — и те и другие.

Псевдоклассы — состояние или место: `:hover`, `:first-child`, `:nth-child(2n)` (чётные), `:not(.off)`.

Псевдоэлементы — часть или добавка: `::before`, `::after` (нужно свойство `content`), `::placeholder`.

Подключают стили файлом: `<link rel="stylesheet" href="style.css">`. Стиль в атрибуте `style="…"` трудно переопределить — его избегают.

Оформляй по **классам**: теги меняются вместе с разметкой, а id слишком сильны.

## Как читать длинный селектор
Справа налево: `.menu li > a:hover` — ссылка под курсором, лежащая прямо в `li`, который где-то внутри `.menu`. Последнее слово говорит, **кого** оформляем, остальное уточняет место.

Чем длиннее цепочка, тем крепче стиль привязан к разметке: перенёс блок — вид пропал. Один-два класса почти всегда хватает.
? Кого выберет ul > li?
(*) Прямых детей ul
( ) Все li на странице
( ) Все li внутри ul, включая вложенные списки
! Знак > — только непосредственный ребёнок.
?= Какой селектор выбирает элементы с классом card внутри элемента main? (через пробел)
= main .card
! Пробел — «где угодно внутри».
>> Выбрать нужных | 20
Одними селекторами, не меняя страницу:

- у всех `li` цвет `gray`;
- у **чётных** `li` фон `lightyellow`;
- у элемента с классом `now` цвет `red`;
- абзац **сразу после** `h2` — жирный (`font-weight: bold`), остальные нет.
%%page
<h2>Рейсы</h2>
<p>Сегодня</p>
<p>Подробности ниже</p>
<ul>
  <li>Орион</li>
  <li>Вега</li>
  <li class="now">Лира</li>
  <li>Альтаир</li>
</ul>
%%solution
li { color: gray; }
li:nth-child(even) { background-color: lightyellow; }
.now { color: red; }
h2 + p { font-weight: bold; }
%%check
const li = $$("li"), p = $$("p");
T.same(li.map((x) => T.css(x, "color")), ["rgb(128, 128, 128)", "rgb(128, 128, 128)", "rgb(255, 0, 0)", "rgb(128, 128, 128)"], "Цвет пунктов: серый, у .now — красный");
T.same(li.map((x) => T.css(x, "background-color") === "rgb(255, 255, 224)"), [false, true, false, true], "Фон lightyellow — у второго и четвёртого");
assert(T.css(p[0], "font-weight") === "700", "Абзац сразу после h2 должен быть жирным");
assert(T.css(p[1], "font-weight") === "400", "Второй абзац — обычный: нужен селектор h2 + p");
%%hint Чётные: li:nth-child(even) или 2n.
%%hint Соседний элемент — знак +.
== cascade | Каскад, специфичность, наследование
На один элемент действуют несколько правил. Кто победит:

1. `!important` (почти всегда — признак беды);
2. **специфичность**: `id` > класс, атрибут, псевдокласс > тег;
3. при равенстве — то, что **ниже** в коде.

Считают тройкой: `#menu .item a` → (1, 1, 1), `.item a:hover` → (0, 2, 1). Сравнивают слева направо; десять классов не перевесят один id.

`:where(…)` специфичности не добавляет, `:is(…)` берёт сильнейшую из своих.

**Наследование**: `color`, `font`, `line-height` переходят детям; `margin`, `border`, `background` — нет. Поэтому шрифт задают на `body`. `inherit` заставит унаследовать.

**Переменные**:

```
:root { --accent: #0a84ff; }
.btn  { background: var(--accent); }
.danger { --accent: crimson; }     /* меняем только переменную */
```

Переменные наследуются и работают вживую — на них строят темы.

Не можешь победить чужое правило? Прежде чем писать `!important`, посмотри в инспекторе, какое сильнее и почему.

## Посмотреть глазами
Инспектор показывает все правила элемента от сильного к слабому; проигравшие зачёркнуты. Вкладка «Computed» говорит итоговое значение и откуда оно.

Полезные слова: `initial` — значение по умолчанию, `inherit` — как у родителя, `unset` — одно из двух по смыслу, `revert` — как задумал браузер.

У переменной может быть запасное значение: `var(--gap, 16px)`.
? Что победит: .btn { color: red } или button { color: blue }, если второе ниже в коде?
( ) button — оно ниже
(*) .btn — класс сильнее тега
( ) Ничего: ошибка
! Порядок важен только при равной специфичности.
?= Специфичность селектора nav .item.active a — запиши тройкой через запятую
= 0,2,2
= (0,2,2)
! Нет id, два класса, два тега: nav и a.
>> Тема кнопок | 25
Кнопки `.btn` берут фон из переменной `--accent`, заданной на `:root` как `rgb(0, 100, 200)`; текст белый. Кнопка `.danger` меняет **только** переменную на `rgb(200, 0, 0)`. Кнопка внутри `.panel` должна получить текст `yellow`, хотя правило для неё стоит раньше — подбери специфичность, без `!important`.
%%page
<button class="btn">Старт</button>
<button class="btn danger">Стоп</button>
<div class="panel"><button class="btn">Связь</button></div>
%%start
/* правило для .panel оставь первым */

.btn { color: white; }
%%solution
.panel .btn { color: yellow; }

:root { --accent: rgb(0, 100, 200); }
.btn { color: white; background-color: var(--accent); }
.danger { --accent: rgb(200, 0, 0); }
%%check
const [a, b, c] = $$(".btn");
assert(T.css(document.documentElement, "--accent").replace(/\s/g, "") === "rgb(0,100,200)", "Переменная --accent — на :root");
assert(T.css(a, "background-color") === "rgb(0, 100, 200)" && T.css(a, "color") === "rgb(255, 255, 255)", "Обычная кнопка: фон из --accent, текст белый");
assert(T.css(b, "background-color") === "rgb(200, 0, 0)", "У .danger красный фон");
assert(!T.rule(".danger") || [...T.rule(".danger").style].every((p) => p.startsWith("--")), ".danger меняет только переменную");
assert(T.css(c, "color") === "rgb(255, 255, 0)", "Кнопка в .panel — жёлтый текст");
document.documentElement.style.setProperty("--accent", "rgb(1, 2, 3)");
assert(T.css(a, "background-color") === "rgb(1, 2, 3)", "Фон должен зависеть от переменной: var(--accent)");
%%forbid !important :: Победи специфичностью, а не !important
%%hint .panel .btn — два класса против одного.
%%hint background-color: var(--accent)
== box | Блочная модель
Каждый элемент — коробка: содержимое → `padding` (внутри) → `border` → `margin` (снаружи).

По умолчанию `width` — это только содержимое, и рамка с отступом прибавляются. Поэтому почти все начинают стили так:

```
*, *::before, *::after { box-sizing: border-box; }
```

Теперь `width: 300px` — это ширина вместе с рамкой.

- `margin: 10px 20px` — сверху и снизу 10, по бокам 20; четыре значения — по часовой стрелке от верха;
- `margin: 0 auto` ставит блок с заданной шириной по центру;
- вертикальные `margin` соседей **схлопываются**: между 20 и 30 будет 30, а не 50. В flex и grid этого нет;
- `block` занимает всю ширину, `inline` течёт в тексте и не слушает `width`, `inline-block` — и то и другое.

Логические свойства не зависят от направления письма: `padding-inline` — по бокам, `margin-block` — сверху и снизу.

`max-width` почти всегда лучше, чем `width`: на узком экране блок сожмётся.

## Посчитать вместе
```
width: 200px; padding: 20px; border: 2px;
content-box:  200 + 40 + 4 = 244 на экране
border-box:   200 на экране, на содержимое остаётся 156
```

`margin` в размер блока не входит никогда. Отрицательный `margin` тянет блок наружу: так картинка выходит за поля текста. Рамка сдвигает соседей, а `outline` и `box-shadow` — нет.
?= width: 200px, padding: 20px, border: 5px, box-sizing по умолчанию. Какой видимой ширины блок?
= 250
= 250px
! 200 + 20·2 + 5·2 = 250. С border-box было бы 200.
? Почему два абзаца с margin 20px и 30px разделяет 30px?
( ) Браузер ошибся
( ) margin работает только сверху
(*) Вертикальные margin схлопываются в больший
! Во flex-контейнере отступы сложились бы.
>> Карточка | 25
`.card`: видимая ширина ровно `300px` вместе с отступом `20px` и рамкой `2px solid black`; блок стоит по центру страницы. Расстояние от абзаца до верхней границы — только `padding`.
%%page
<div class="card">
  <p>Орион готов к старту</p>
</div>
%%start
.card {
  width: 300px;
}
%%solution
.card {
  box-sizing: border-box;
  width: 300px;
  padding: 20px;
  border: 2px solid black;
  margin: 0 auto;
}
.card p { margin: 0; }
%%check
const b = T.box(".card"), p = T.box(".card p"), page = T.box(document.body);
assert(T.css(".card", "border-top-width") === "2px" && T.css(".card", "border-left-style") === "solid", "Рамка 2px solid");
assert(T.css(".card", "padding-left") === "20px" && T.css(".card", "padding-top") === "20px", "Отступ внутри — 20px");
assert(Math.round(b.width) === 300, `Видимая ширина должна быть 300px, а сейчас ${Math.round(b.width)}: вспомни box-sizing`);
assert(Math.abs((b.left - page.left) - (page.right - b.right)) <= 1, "Поставь блок по центру: margin с auto");
assert(Math.round(p.top - b.top) === 22, "Над абзацем должно быть 22px (рамка 2 + отступ 20): убери у абзаца margin");
%%hint box-sizing: border-box
%%hint У абзаца есть собственный margin браузера.
== units | Единицы, шрифты, цвет
Единицы:

- `px` — точка; рамки и мелочи;
- `rem` — размер шрифта страницы (обычно 16px). Лучший выбор для текста: уважает настройки человека;
- `em` — размер шрифта **самого элемента**: отступ кнопки растёт вместе с текстом;
- `%` — от родителя; `vw`, `vh` — от окна; `dvh` — высота с учётом панелей телефона;
- `ch` — ширина символа: `max-width: 65ch` даёт удобную строку.

Текст:

```
body {
  font-family: system-ui, sans-serif;   /* запасной шрифт — последним */
  font-size: 1rem;
  line-height: 1.5;                     /* без единиц: множитель */
}
```

`line-height: 1.5` без единиц наследуется как множитель. `24px` унаследуются числом, и крупный заголовок слипнется.

Цвет: `#0a84ff`, `rgb(10 132 255)`, с прозрачностью `rgb(10 132 255 / 50%)`, `hsl(210 100% 52%)`. Современный `oklch(65% 0.2 250)` меняет яркость равномерно для глаза.

`opacity` делает прозрачным **весь** элемент с текстом, а прозрачный фон — только фон.

## Как выбрать
Шрифт и отступы текста — `rem`. Отступы внутри кнопки — `em`. Тонкая рамка — `px`. Ширина колонки — `%`, `fr` или `ch`. Проверка простая: увеличь шрифт в настройках браузера вдвое — ничего не должно обрезаться.

Шрифт подключают с `font-display: swap`: текст виден сразу, пока файл грузится. В конце списка всегда ставь общий вид: `font-family: Inter, system-ui, sans-serif`.
?= Шрифт страницы 16px. Сколько пикселей в 1.5rem?
= 24
= 24px
! 16 × 1,5 = 24.
? Нужен полупрозрачный фон с чётким текстом. Что взять?
(*) background: rgb(0 0 0 / 50%)
( ) opacity: 0.5
! opacity сделает прозрачным и текст.
>> Читаемая статья | 25
Для `.article`: строка не длиннее `60ch`, размер текста `1.125rem`, межстрочный `1.6` множителем. Заголовок внутри — `2em` от текста статьи. Фон статьи — чёрный с прозрачностью 10%, сам текст непрозрачный.
%%page
<div class="article">
  <h2>Старт</h2>
  <p>Корабль вышел на орбиту точно по расписанию. Экипаж чувствует себя хорошо, системы работают в обычном режиме, связь устойчивая.</p>
</div>
%%solution
.article {
  max-width: 60ch;
  font-size: 1.125rem;
  line-height: 1.6;
  background-color: rgb(0 0 0 / 10%);
}
.article h2 { font-size: 2em; }
%%check
const r = T.rule(".article")?.style;
assert(r?.maxWidth === "60ch", "max-width: 60ch");
assert(r.fontSize === "1.125rem" && T.css(".article", "font-size") === "18px", "Размер текста — 1.125rem");
assert(T.css(".article h2", "font-size") === "36px", "Заголовок — 2em: 36px");
assert(Math.abs(parseFloat(T.css(".article h2", "line-height")) - 57.6) < 0.2, "line-height — множителем без единиц: тогда у заголовка он свой");
assert(T.css(".article", "opacity") === "1", "opacity сделает прозрачным и текст");
assert(/^rgba\(0, 0, 0, 0\.1\d*\)$/.test(T.css(".article", "background-color")), "Фон: rgb(0 0 0 / 10%)");
%%hint line-height: 1.6 — без px и em.
%%hint Прозрачность только у фона: rgb(0 0 0 / 10%).
=== Модуль 2. Раскладка
== flex | Flexbox
Flex раскладывает элементы **в одну линию**: строку или столбец.

```
.row {
  display: flex;
  justify-content: space-between;  /* вдоль главной оси */
  align-items: center;             /* поперёк */
  gap: 16px;                       /* расстояние между элементами */
}
```

- `flex-direction: column` поворачивает оси: `justify-content` станет вертикальным;
- `flex-wrap: wrap` — переносить на новую строку;
- `justify-content`: `flex-start`, `center`, `flex-end`, `space-between`;
- `align-items`: `stretch` (по умолчанию), `center`, `flex-start`, `baseline`.

Центр по обеим осям — три строки: `display: flex; justify-content: center; align-items: center`. В grid и того короче: `place-items: center`.

`margin-left: auto` у одного элемента прижмёт его и всех за ним вправо: свободное место уходит в auto-отступ.

## Две оси
```
row:     главная →   justify-content двигает вдоль →
                     align-items — поперёк ↕
column:  главная ↓   justify-content двигает вдоль ↓
                     align-items — поперёк ↔
```

Не центрируется по высоте? Проверь, есть ли у контейнера высота: блок по росту содержимого, двигать внутри него некуда. `gap` ставит промежутки только **между** элементами, без лишних по краям.
? flex-direction: column. Что центрирует элементы по горизонтали?
(*) align-items: center
( ) justify-content: center
( ) text-align: center
! Главная ось теперь вертикальная, поперечная — горизонтальная.
>> Шапка сайта | 25
`.bar` — строка: логотип слева, ссылки следом, кнопка прижата к правому краю. Всё выровнено по вертикальному центру, расстояние между элементами `12px`. Высота шапки `60px` уже задана.
%%page
<header class="bar">
  <strong class="logo">Орион</strong>
  <a href="#a">Рейсы</a>
  <a href="#b">Экипаж</a>
  <button class="login">Войти</button>
</header>
%%start
.bar {
  height: 60px;
}
%%solution
.bar {
  height: 60px;
  display: flex;
  align-items: center;
  gap: 12px;
}
.login { margin-left: auto; }
%%check
assert(T.css(".bar", "display") === "flex", "display: flex у .bar");
const bar = T.box(".bar"), k = $$(".bar > *").map((e) => T.box(e));
assert(Math.round(k[1].left - k[0].right) === 12 && Math.round(k[2].left - k[1].right) === 12, "Между элементами 12px: gap");
assert(Math.abs(k[0].left - bar.left) < 1, "Логотип — у левого края");
assert(Math.abs(bar.right - k[3].right) < 1, "Кнопка — у правого края: margin-left: auto");
for (const x of k) assert(Math.abs((x.top + x.bottom) / 2 - (bar.top + bar.bottom) / 2) < 1.5, "Выровняй по вертикальному центру: align-items");
%%hint Свободное место заберёт margin-left: auto у кнопки.
%%hint gap задаёт расстояние между детьми.
== flex2 | Гибкость элементов
Сколько места получит элемент, решают три свойства:

```
flex: 1 1 200px;
/*    │ │ └ flex-basis: начальный размер
      │ └── flex-shrink: сжиматься ли, если тесно
      └──── flex-grow: доля свободного места */
```

- `flex: 1` — поделить всё место поровну;
- `flex: none` — размер по содержимому, не сжимать: значки, кнопки;
- один `flex: 1` среди остальных займёт всё свободное.

**Главная ловушка**: элемент не сжимается меньше своего содержимого, и длинное слово или таблица ломает раскладку. Лечит `min-width: 0`.

Карточки, которые сами переносятся:

```
.cards { display: flex; flex-wrap: wrap; gap: 16px; }
.card  { flex: 1 1 200px; }
```

`order` меняет порядок только на экране: клавиша `Tab` идёт по порядку в HTML. Поэтому порядок лучше менять в разметке.

## Как делится место
Контейнер 600, элементы с основой 100 и 200. Свободно 300. При `flex-grow` 1 и 2 первый получит ещё 100, второй — 200: станет 200 и 400.

При нехватке места работает `flex-shrink`, и крупные сжимаются сильнее. Поэтому значок рядом с длинным текстом сплющивается, пока не поставишь ему `flex: none`.

`flex: 1` — это основа 0, а `flex: auto` — основа по содержимому: колонки получатся разными.
? Длинный текст распирает flex-элемент, и страница прокручивается вбок. Что добавить элементу?
( ) order: 1
( ) width: 100%
(*) min-width: 0
! По умолчанию min-width равен auto — размеру содержимого.
?= Свободно 300px. У трёх элементов flex-grow 1, 1 и 2. Сколько пикселей прибавится третьему?
= 150
= 150px
! Всего 4 доли по 75px, у третьего две.
>> Чат | 25
Строка сообщения: значок `.ava` всегда `40px` и не сжимается, `.text` занимает всё остальное, `.time` — по содержимому и не сжимается. Длинный текст обрезается многоточием, ничего не вылезает за `.msg`.
%%page
<div class="msg">
  <div class="ava">А</div>
  <div class="text">Очень длинное сообщение о состоянии двигателей, запасах топлива, погоде на трассе и планах экипажа на ближайшие дни</div>
  <div class="time">09:30</div>
</div>
%%start
.msg { display: flex; width: 320px; }
.text { white-space: nowrap; }
%%solution
.msg { display: flex; width: 320px; }
.ava { flex: none; width: 40px; }
.text {
  flex: 1;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.time { flex: none; }
%%check
const m = T.box(".msg"), a = T.box(".ava"), x = T.box(".text"), t = T.box(".time");
assert(Math.round(a.width) === 40, `Значок должен быть 40px, а сейчас ${Math.round(a.width)}: запрети сжатие`);
assert(t.right <= m.right + 0.5, "Время вылезает за край: дай .text сжаться (min-width: 0)");
assert($(".time").scrollWidth <= Math.ceil(t.width), "Время не должно сжиматься");
assert(Math.abs(x.width - (m.width - a.width - t.width)) < 1.5, ".text занимает всё оставшееся место");
assert(T.css(".text", "text-overflow") === "ellipsis" && T.css(".text", "overflow-x") === "hidden", "Многоточие: overflow: hidden и text-overflow: ellipsis");
$(".text").textContent = "Да";
assert(Math.abs(T.box(".time").right - T.box(".msg").right) < 1.5, "И с коротким текстом время должно быть справа: .text растягивается");
%%hint .text: flex: 1; min-width: 0
%%hint Многоточие требует трёх свойств: nowrap, hidden, ellipsis.
== grid | Grid
Grid раскладывает **по строкам и столбцам сразу**.

```
.layout {
  display: grid;
  grid-template-columns: 200px 1fr;   /* 1fr — доля свободного */
  gap: 16px;
}
```

- `repeat(3, 1fr)` — три равных;
- `minmax(200px, 1fr)` — не уже 200, но может расти;
- `grid-column: 1 / 3` или `span 2` — занять два столбца; `1 / -1` — всю ширину.

Самая полезная строка в CSS — карточки, которые сами решают, сколько их в ряду:

```
grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
```

**Именованные области** рисуют раскладку прямо в коде:

```
grid-template-areas:
  "head head"
  "menu main"
  "foot foot";
```

Каждый ребёнок получает `grid-area: menu`.

Flex или grid? Одна линия, размер диктует содержимое — flex. Сетка, размер диктует раскладка — grid. Их спокойно вкладывают друг в друга.

## fr и минимумы
`1fr` — доля **свободного** места, но не меньше содержимого. Длинное слово распирает колонку; лечит `minmax(0, 1fr)`.

`auto-fit` растягивает карточки на всю строку, `auto-fill` оставляет пустые места под новые. Разница видна, когда карточек мало.

**Subgrid** позволяет вложенным карточкам равняться на строки родителя: заголовки и кнопки соседей встанут на одной линии.
? Что значит 1fr?
( ) Один процент
(*) Одна доля свободного места
( ) Один кадр анимации
! Остаётся после фиксированных столбцов и промежутков.
? repeat(auto-fit, minmax(200px, 1fr)) — сколько столбцов?
( ) Всегда три
(*) Столько, сколько влезет по 200px
( ) Один
! Число меняется вместе с шириной без единого @media.
>> Каркас страницы | 30
`.app`: шапка и подвал на всю ширину, между ними меню `150px` и содержимое на всё остальное; промежутки `10px`. Содержимое тянется, чтобы вся сетка была высотой `300px`, а шапка и подвал — по содержимому.
%%page
<div class="app">
  <header>Шапка</header>
  <nav>Меню</nav>
  <main>Содержимое</main>
  <footer>Подвал</footer>
</div>
%%start
.app {
  height: 300px;
}
%%solution
.app {
  height: 300px;
  display: grid;
  gap: 10px;
  grid-template-columns: 150px 1fr;
  grid-template-rows: auto 1fr auto;
  grid-template-areas:
    "head head"
    "menu main"
    "foot foot";
}
header { grid-area: head; }
nav { grid-area: menu; }
main { grid-area: main; }
footer { grid-area: foot; }
%%check
const a = T.box(".app"), h = T.box("header"), n = T.box("nav"), m = T.box("main"), f = T.box("footer");
const near = (x, y) => Math.abs(x - y) < 1.5;
assert(T.css(".app", "display") === "grid", "display: grid");
assert(near(h.width, a.width) && near(f.width, a.width), "Шапка и подвал — на всю ширину");
assert(near(n.width, 150) && near(m.left - n.right, 10) && near(m.right, a.right), "Меню 150px, промежуток 10px, содержимое — до правого края");
assert(near(n.top, m.top) && near(n.top - h.bottom, 10) && near(f.top - m.bottom, 10), "Меню и содержимое в одной строке, между строками 10px");
assert(near(f.bottom, a.bottom) && h.height < 60 && f.height < 60 && m.height > 150, "Строки: auto 1fr auto — тянется только середина");
%%hint grid-template-rows: auto 1fr auto
%%hint Шапке можно дать grid-column: 1 / -1 — области не обязательны.
>> Витрина без @media | 20
`.cards`: карточки не уже `140px`, в ряду столько, сколько влезет, и вместе они заполняют всю ширину. Промежуток `12px`. Карточка `.wide` занимает два столбца.
%%page
<div class="cards">
  <div class="wide">Орион</div>
  <div>Вега</div>
  <div>Лира</div>
  <div>Альтаир</div>
  <div>Денеб</div>
</div>
%%solution
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 12px;
}
.wide { grid-column: span 2; }
%%check
const cols = (w) => { $(".cards").style.width = w + "px"; return T.css(".cards", "grid-template-columns").split(" ").map(parseFloat); };
const c3 = cols(460), c4 = cols(600);
assert(T.css(".cards", "display") === "grid", "display: grid");
assert(c3.length === 3 && c4.length === 4, `В 460px помещаются 3 столбца, в 600px — 4; сейчас ${c3.length} и ${c4.length}`);
assert(Math.abs(c4.reduce((a, b) => a + b, 0) + 36 - 600) < 2, "Столбцы заполняют ширину: minmax(140px, 1fr), промежуток 12px");
assert(Math.abs(T.box(".wide").width - (c4[0] * 2 + 12)) < 2, ".wide занимает два столбца: grid-column: span 2");
%%hint repeat(auto-fit, minmax(…, 1fr))
%%hint grid-column: span 2
== position | Позиционирование и слои
- `static` — обычный поток;
- `relative` — сдвиг от своего места; место остаётся занятым. Чаще служит **точкой отсчёта** для детей;
- `absolute` — вынут из потока, отсчёт от ближайшего предка с `position` не `static`;
- `fixed` — относительно окна;
- `sticky` — течёт в потоке, а у края прилипает. Нужно указать `top`. Не липнет, если у предка `overflow: hidden`.

`inset: 0` — то же, что `top: 0; right: 0; bottom: 0; left: 0`.

**z-index** работает у позиционированных элементов и внутри своего **контекста наложения**. Новый контекст создают `z-index` с position, `opacity` меньше 1, `transform`. Поэтому `z-index: 9999` иногда не помогает: его родитель целиком лежит ниже соседа.

Окна `<dialog>` и `popover` живут в **верхнем слое** — над всем, без z-index.

## Sticky не липнет?
Проверь по порядку: указан ли `top`; нет ли `overflow` у предков; хватает ли высоты у **родителя** — элемент липнет только в его пределах.

Для порядка в `z-index` заведи переменные: `--z-menu: 10; --z-toast: 20`. Когда слои названы, гонка девяток не начинается. `isolation: isolate` создаёт отдельный контекст без побочных эффектов.
? Абсолютный элемент улетел в угол страницы, а не карточки. Что забыли?
(*) position: relative у карточки
( ) z-index у элемента
( ) display: block
! Без позиционированного предка отсчёт идёт от страницы.
? z-index: 9999 не поднимает окно над шапкой. Почему?
( ) Максимум z-index — 100
( ) z-index работает только с flex
(*) Оно внутри контекста наложения, который целиком ниже шапки
! Сравниваются контексты, а не числа внутри них.
>> Значок на карточке | 25
Значок `.badge` стоит в правом верхнем углу `.card`, на `8px` от краёв. Затемнение `.shade` накрывает всю карточку, но значок остаётся **над** ним.
%%page
<div class="card">
  <span class="badge">3</span>
  <p>Орион</p>
  <div class="shade"></div>
</div>
%%start
.card { width: 200px; height: 120px; }
.shade { background: rgb(0 0 0 / 40%); }
%%solution
.card { position: relative; width: 200px; height: 120px; }
.badge { position: absolute; top: 8px; right: 8px; z-index: 1; }
.shade { position: absolute; inset: 0; background: rgb(0 0 0 / 40%); }
%%check
const c = T.box(".card"), b = T.box(".badge"), s = T.box(".shade");
assert(Math.round(b.top - c.top) === 8 && Math.round(c.right - b.right) === 8, "Значок — 8px от верха и правого края карточки");
assert(T.css(".card", "position") !== "static", "Точка отсчёта — карточка: position: relative");
assert([["left", s.left - c.left], ["top", s.top - c.top], ["right", s.right - c.right], ["bottom", s.bottom - c.bottom]].every(([, d]) => Math.abs(d) < 1), "Затемнение накрывает всю карточку: inset: 0");
const top = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2);
assert(top === $(".badge"), "Значок должен лежать над затемнением: z-index");
%%hint .card — relative, .badge и .shade — absolute.
%%hint .shade позже в HTML, поэтому лежит выше, пока у значка нет z-index.
=== Модуль 3. Адаптивность
== responsive | Экраны и @media
Начинай с **узкого** экрана и добавляй раскладку для широких (*mobile first*): телефону достанется простое, без отмены лишнего.

```
.cards { display: grid; gap: 1rem; }

@media (min-width: 600px) {
  .cards { grid-template-columns: 1fr 1fr; }
}
```

Точку перелома выбирают там, где **ломается содержание**, а не по модели телефона.

Кроме ширины:

- `(prefers-color-scheme: dark)` — тёмная тема системы;
- `(prefers-reduced-motion: reduce)` — человеку плохо от движения;
- `(hover: hover)` — есть мышь: не прячь важное под наведение, на телефоне его нет.

Чтобы ничего не вылезало:

```
img { max-width: 100%; height: auto; }
```

Часто @media вовсе не нужен: `auto-fit`, `flex-wrap`, `max-width` и `clamp()` подстраиваются сами.

## Как проверять
Медленно сужай окно и смотри, где вид начинает разваливаться: там и нужна точка перелома. Обязательно проверь 320 пикселей, увеличение до 200% и поворот телефона.

Область нажатия — не меньше 44×44 пикселей. Тёмную тему делай через переменные: меняются десяток значений в одном месте, а не каждое правило.
? Что значит mobile first?
(*) Основные стили — для узкого экрана, @media добавляет широкие
( ) Сначала рисуют приложение для телефона
( ) Сайт работает только на телефоне
! Поэтому условия пишут через min-width.
? Кнопка «Удалить» появляется только при наведении. Что не так?
( ) Наведение работает медленно
(*) На сенсорном экране до неё не добраться
( ) Ничего
! Нужен видимый вариант; под наведение прячут лишь необязательное.
>> Меню и содержимое | 30
Узкий экран: `.page` в один столбец, меню сверху. От `700px`: меню `180px` слева, содержимое справа. В тёмной теме фон `.page` — `rgb(20, 20, 30)`, текст белый; в светлой фон белый. Пиши mobile first.
%%page
<div class="page">
  <nav>Меню</nav>
  <main>Содержимое</main>
</div>
%%solution
.page { display: grid; background-color: white; }

@media (min-width: 700px) {
  .page { grid-template-columns: 180px 1fr; }
}

@media (prefers-color-scheme: dark) {
  .page { background-color: rgb(20, 20, 30); color: white; }
}
%%check
T.screen({ width: 400 });
let n = T.box("nav"), m = T.box("main");
assert(m.top >= n.bottom - 1, "На 400px содержимое — под меню");
assert(T.css(".page", "background-color") === "rgb(255, 255, 255)", "В светлой теме фон белый");
T.screen({ width: 700 });
n = T.box("nav"); m = T.box("main");
assert(Math.abs(n.top - m.top) < 1 && Math.round(n.width) === 180 && m.left >= n.right - 1, "От 700px включительно меню 180px слева, содержимое справа");
T.screen({ width: 699 });
assert(T.box("main").top >= T.box("nav").bottom - 1, "На 699px ещё один столбец");
T.screen({ width: 400, dark: true });
assert(T.css(".page", "background-color") === "rgb(20, 20, 30)" && T.css("main", "color") === "rgb(255, 255, 255)", "Тёмная тема: фон rgb(20, 20, 30), текст белый");
assert(T.box("main").top >= T.box("nav").bottom - 1, "Тема не должна менять раскладку");
%%require min-width|width\s*>= :: Пиши mobile first: условие через min-width
%%hint Сначала стили без @media — для узкого экрана.
%%hint @media (prefers-color-scheme: dark) { … }
== fluid | clamp и контейнерные запросы
**clamp(мин, желаемое, макс)** — размер растёт с экраном, но в границах:

```
h1 { font-size: clamp(1.5rem, 1rem + 3vw, 3rem); }
```

Добавка в `rem` нужна, чтобы текст рос и при увеличении страницы: на чистых `vw` масштаб не действует.

`min(100%, 600px)` — «600, но не шире родителя». `calc(100% - 40px)` — расчёт с разными единицами.

**Контейнерные запросы**: блок подстраивается под **своё место**, а не под окно. Одна и та же карточка хорошо смотрится и в широкой колонке, и в узкой врезке.

```
.slot { container-type: inline-size; }

@container (min-width: 400px) {
  .card { display: flex; }
}
```

Запрос смотрит на **предка** с `container-type`: сам себя элемент спросить не может.

`aspect-ratio: 16 / 9` держит пропорции, `object-fit: cover` заполняет рамку картинкой без искажений.

## Посчитать clamp
Хочу 16 пикселей на экране 320 и 24 на 1280. Рост: 8 пикселей на 960 — это 0,833 на каждые 100 пикселей ширины, то есть `0.833vw`. Начало: 16 − 320 × 0,00833 ≈ 13,3 пикселя, или `0.833rem`.

```
font-size: clamp(1rem, 0.833rem + 0.833vw, 1.5rem);
```

Единицы `cqi` работают как `vw`, но от ширины контейнера.
? Карточка стоит то в узкой врезке, то в широкой колонке. Чем менять её вид?
( ) @media
( ) JavaScript
(*) @container
! Важна ширина места, а не окна.
?= Чему равно clamp(10px, 50px, 30px)? (в px)
= 30
= 30px
! Желаемое 50 больше максимума — берётся максимум.
>> Карточка по месту | 30
Карточка `.card` — столбец; если её место `.slot` шириной от `400px`, становится строкой. Картинка `.pic` всегда с пропорциями 16 : 9. Ширина `.slot` — `500px`, но не шире родителя: через `min()`.
%%page
<div class="wrap">
  <div class="slot">
    <div class="card">
      <div class="pic">фото</div>
      <div class="info">Орион</div>
    </div>
  </div>
</div>
%%start
.card { display: flex; flex-direction: column; }
.pic { width: 160px; background: lightblue; }
%%solution
.slot { width: min(100%, 500px); container-type: inline-size; }
.card { display: flex; flex-direction: column; }
.pic { width: 160px; aspect-ratio: 16 / 9; background: lightblue; }

@container (min-width: 400px) {
  .card { flex-direction: row; }
}
%%check
const at = (w) => { $(".wrap").style.width = w + "px"; return [T.box(".slot").width, T.css(".card", "flex-direction")]; };
T.same(at(600), [500, "row"], "Родитель 600px: место 500px, карточка — строка");
T.same(at(300), [300, "column"], "Родитель 300px: место сжимается, карточка — столбец");
T.same(at(400), [400, "row"], "Ровно 400px — уже строка");
assert(Math.abs(T.box(".pic").height - 90) < 1, "Пропорции 16 / 9: при ширине 160 высота 90");
%%forbid @media :: Условие зависит от места карточки, а не от окна
%%hint container-type: inline-size — у .slot, а не у .card.
%%hint width: min(100%, 500px)
=== Модуль 4. Состояния и движение
== states | Состояния и фокус
```
.btn:hover         { … }   /* мышь над кнопкой */
.btn:active        { … }   /* нажата */
.btn:focus-visible { … }   /* фокус с клавиатуры */
.btn:disabled      { … }
```

`:focus-visible` показывает рамку тем, кто идёт с клавиатуры, и не мешает мыши. **Никогда** не пиши `outline: none` без замены: человек с клавиатурой потеряет место на странице.

Поля: `:checked`, `:required`, `:user-invalid` — неверно **и** человек уже что-то ввёл (в отличие от `:invalid`, который краснеет сразу), `:placeholder-shown`.

**`:has()`** — «если внутри есть…». Наконец-то можно выбрать родителя:

```
.field:has(input:checked) { background: honeydew; }
form:has(:user-invalid) .hint { display: block; }
```

`accent-color: teal` красит флажки и ползунки одной строкой.

## Все состояния кнопки
Обычная, под курсором, нажатая, в фокусе, отключённая, «идёт загрузка». Продумай их сразу: забытая обнаружится у человека.

Порядок правил важен, потому что специфичность одинакова: `:hover`, затем `:focus-visible`, затем `:active`. Неактивной кнопке мало серого цвета: рядом нужно объяснение, почему она не работает.
? Как правильно убрать рамку фокуса у кнопки?
( ) outline: none
(*) Не убирать, а оформить через :focus-visible
( ) tabindex="-1"
! Без видимого фокуса страницей нельзя пользоваться с клавиатуры.
? Что выбирает .card:has(img)?
( ) Картинки внутри .card
( ) Соседей картинки
(*) Карточки, внутри которых есть картинка
! Оформляется сама карточка.
>> Выбор тарифа | 30
- `.plan` с выбранным переключателем получает рамку `rgb(0, 128, 0)`; у остальных рамка `rgb(200, 200, 200)`, обе `2px solid`.
- `.btn` при наведении — фон `rgb(0, 80, 160)`, обычный — `rgb(0, 100, 200)`.
- При фокусе с клавиатуры у `.btn` контур `3px solid` любого цвета.
- Недоступная кнопка — `opacity: 0.5`.
%%page
<label class="plan"><input type="radio" name="p" value="a" checked> Эконом</label>
<label class="plan"><input type="radio" name="p" value="b"> Люкс</label>
<button class="btn">Дальше</button>
<button class="btn" disabled>Оплатить</button>
%%solution
.plan { border: 2px solid rgb(200, 200, 200); }
.plan:has(:checked) { border-color: rgb(0, 128, 0); }
.btn { background-color: rgb(0, 100, 200); }
.btn:hover { background-color: rgb(0, 80, 160); }
.btn:focus-visible { outline: 3px solid orange; }
.btn:disabled { opacity: 0.5; }
%%check
const colors = () => $$(".plan").map((p) => T.css(p, "border-top-color"));
const G = "rgb(0, 128, 0)", S = "rgb(200, 200, 200)";
assert($$(".plan").every((p) => T.css(p, "border-top-width") === "2px" && T.css(p, "border-top-style") === "solid"), "Рамка 2px solid у обоих");
T.same(colors(), [G, S], "Выбран первый");
$$("input")[1].checked = true;
T.same(colors(), [S, G], "Выбрали второй — рамка переходит к нему");
const [a, b] = $$(".btn");
assert(T.css(a, "background-color") === "rgb(0, 100, 200)", "Обычный фон кнопки");
assert(T.rule(".btn:hover")?.style.backgroundColor === "rgb(0, 80, 160)", "Нужно правило .btn:hover с новым фоном");
const f = T.rule(".btn:focus-visible")?.style;
assert(f && f.outlineWidth === "3px" && f.outlineStyle === "solid", "Нужно правило .btn:focus-visible с outline: 3px solid …");
assert(T.css(b, "opacity") === "0.5" && T.css(a, "opacity") === "1", "Полупрозрачна только недоступная кнопка");
%%forbid outline:\s*(none|0) :: Не убирай контур фокуса
%%hint .plan:has(:checked)
%%hint .btn:disabled { opacity: 0.5; }
== motion | Переходы и анимация
**Переход** — плавная смена значения при изменении состояния:

```
.btn { transition: transform 150ms ease; }
.btn:hover { transform: scale(1.05); }
```

Пиши его на обычном состоянии, а не в `:hover`: тогда плавно и туда, и обратно.

**Анимация** — свой сценарий, запускается сама:

```
@keyframes pulse {
  50% { opacity: 0.4; }
}
.dot { animation: pulse 1s infinite; }
```

Плавно двигаются `transform` и `opacity`: их рисует видеокарта. `width`, `top`, `margin` заставляют пересчитывать раскладку — будет дёргаться.

Длительность 100–300 мс: дольше — кажется, что сайт тормозит.

Уважай настройку человека: от движения некоторым физически плохо.

```
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
```

Это редкий случай, где `!important` уместен.

## Движение со смыслом
Анимация отвечает на вопрос: откуда появилось, куда делось, что изменилось. Появление — `ease-out` (быстро начать, мягко остановиться), уход — `ease-in`.

Появление элемента, который был `display: none`, делают через `@starting-style`. Анимацию, привязанную к прокрутке, — через `animation-timeline`. Проверяй поддержку: без них страница должна остаться понятной.
? Что анимировать, чтобы двигалось плавно?
(*) transform
( ) left и top
( ) width
! transform не трогает раскладку остальных элементов.
? Где писать transition?
(*) На обычном состоянии элемента
( ) Только внутри :hover
( ) На body
! Иначе обратно элемент вернётся рывком.
>> Живая кнопка | 30
- `.btn` при наведении поднимается: `transform: translateY(-2px)`, переход `transform` за `200ms`, плавно в обе стороны.
- `.dot` бесконечно мигает анимацией `blink` за `1s`: в середине `opacity: 0.2`.
- При `prefers-reduced-motion: reduce` нет ни анимации, ни перехода.
%%page
<button class="btn">Старт</button>
<span class="dot">●</span>
%%solution
.btn { transition: transform 200ms ease; }
.btn:hover { transform: translateY(-2px); }

@keyframes blink { 50% { opacity: 0.2; } }
.dot { animation: blink 1s infinite; }

@media (prefers-reduced-motion: reduce) {
  .btn { transition: none; }
  .dot { animation: none; }
}
%%check
T.screen({ reduced: false });
assert(["transform", "all"].includes(T.css(".btn", "transition-property")) && T.css(".btn", "transition-duration") === "0.2s", "transition: transform 200ms — у .btn, а не в :hover");
assert(T.rule(".btn:hover")?.style.transform === "translateY(-2px)", ".btn:hover { transform: translateY(-2px) }");
assert(T.css(".dot", "animation-name") === "blink" && T.css(".dot", "animation-duration") === "1s" && T.css(".dot", "animation-iteration-count") === "infinite", ".dot: animation blink 1s infinite");
const k = T.rules().find((r) => r instanceof CSSKeyframesRule && r.name === "blink");
assert(k && [...k.cssRules].some((r) => r.keyText === "50%" && r.style.opacity === "0.2"), "@keyframes blink: на 50% opacity 0.2");
T.screen({ reduced: true });
assert(T.css(".dot", "animation-name") === "none", "При reduce анимации быть не должно");
assert(T.css(".btn", "transition-property") === "none" || parseFloat(T.css(".btn", "transition-duration")) < 0.02, "При reduce не нужен и переход");
%%hint @keyframes blink { 50% { opacity: 0.2; } }
%%hint @media (prefers-reduced-motion: reduce) — после обычных правил.
== modern | Современный CSS
**Вложенность** — прямо в браузере, без препроцессора:

```
.card {
  padding: 1rem;
  &:hover { background: whitesmoke; }
  .title { font-weight: bold; }
  @media (min-width: 600px) { padding: 2rem; }
}
```

**Слои** управляют каскадом явно: слой, названный позже, сильнее — **независимо от специфичности**. Стили вне слоёв сильнее всех.

```
@layer reset, base, components;
@layer base { #app a { color: navy; } }
@layer components { .link { color: teal; } }   /* победит */
```

Так чужую библиотеку кладут в слой пониже и переопределяют без борьбы.

Ещё полезное:

- `color-mix(in srgb, var(--accent) 80%, black)` — оттенок без отдельной переменной;
- `light-dark(white, #111)` вместе с `color-scheme: light dark`;
- `text-wrap: balance` — ровные строки заголовка;
- `@supports (display: grid) { … }` — если браузер умеет.

**Методики имён**: БЭМ — `card__title`, `card--big`; Tailwind — мелкие служебные классы; CSS-модули — имена уникальны в пределах компонента. Важен не выбор, а единообразие.

Поддержку свойств смотрят на caniuse и по отметке Baseline в MDN.

## Порядок в большом проекте
```
@layer reset, base, components, utilities;
```

Одна строка в начале задаёт силу слоёв раз и навсегда. Дальше файлы можно подключать в любом порядке.

**`@scope`** ограничивает стили куском страницы: правила карточки не вытекут наружу. А неиспользуемые стили найдёт вкладка Coverage в инструментах браузера.
? Слой components объявлен после base. Правило #app a в base против .link в components — кто победит?
( ) #app a: у него id
(*) .link: его слой сильнее
! Порядок слоёв важнее специфичности.
>> Слои и вложенность | 30
Правило в слое `lib` для ссылок уже есть, его не меняй. Добавь слой `app`, который сильнее `lib`, и в нём `.card` **с вложенными** правилами: отступ `16px`; ссылка внутри — цвет `rgb(0, 128, 128)`; `.card.big` — отступ `32px`. Без `!important`.
%%page
<div id="root">
  <div class="card"><a href="#x">Орион</a></div>
  <div class="card big">Вега</div>
</div>
%%start
@layer lib {
  #root .card a { color: red; }
}
%%solution
@layer lib, app;

@layer lib {
  #root .card a { color: red; }
}

@layer app {
  .card {
    padding: 16px;
    a { color: rgb(0, 128, 128); }
    &.big { padding: 32px; }
  }
}
%%check
assert(T.rules().some((r) => r instanceof CSSLayerBlockRule && r.name === "lib" && /#root/.test(r.cssText)), "Правило слоя lib оставь как было");
const app = T.rules().find((r) => r instanceof CSSLayerBlockRule && r.name === "app");
assert(app, "Нужен слой: @layer app { … }");
const nested = (r) => [...(r.cssRules ?? [])].some((x) => (x instanceof CSSStyleRule && x.cssRules.length > 0) || nested(x));
assert(nested(app), "Используй вложенность: правила внутри .card { … }");
assert(T.css(".card a", "color") === "rgb(0, 128, 128)", "Ссылка — rgb(0, 128, 128): слой app должен быть сильнее lib");
const [a, b] = $$(".card");
assert(T.css(a, "padding-top") === "16px" && T.css(b, "padding-top") === "32px", "Отступы: 16px, у .big — 32px");
%%forbid !important :: Порядок слоёв решит без !important
%%hint Слой, который назван позже, сильнее.
%%hint Внутри .card: a { … } и &.big { … }
=== Модуль 5. Практикум
== exam | Экзамен
Два задания на всё сразу. Порядок, который экономит время: раскладка → размеры → цвета → состояния → узкий экран.

Не выходит — открой инспектор браузера: он показывает, какое правило победило, и рисует отступы.
>> Окно по центру | 25
`.overlay` закрывает всё окно (`fixed`) с полупрозрачным чёрным фоном. `.modal` — точно по центру, ширина `400px`, но на узком экране — не шире `90%`; отступ `24px` входит в ширину; скругление `12px`; фон белый.
%%page
<div class="overlay">
  <div class="modal"><h2>Старт?</h2><button>Да</button></div>
</div>
%%solution
.overlay {
  position: fixed;
  inset: 0;
  display: grid;
  place-items: center;
  background-color: rgb(0 0 0 / 50%);
}
.modal {
  box-sizing: border-box;
  width: min(400px, 90%);
  padding: 24px;
  border-radius: 12px;
  background-color: white;
}
%%check
const o = T.box(".overlay"), m = T.box(".modal");
assert(T.css(".overlay", "position") === "fixed" && o.top === 0 && o.left === 0 && Math.abs(o.width - innerWidth) < 1 && Math.abs(o.height - innerHeight) < 1, ".overlay — position: fixed на всё окно: inset: 0");
assert(/^rgba\(0, 0, 0, 0?\.\d+\)$/.test(T.css(".overlay", "background-color")), "Фон — полупрозрачный чёрный");
assert(Math.round(m.width) === 400, `Ширина окна 400px вместе с отступом, а сейчас ${Math.round(m.width)}`);
assert(Math.abs((m.left + m.right) / 2 - innerWidth / 2) < 1.5 && Math.abs((m.top + m.bottom) / 2 - innerHeight / 2) < 1.5, ".modal — точно по центру");
assert(T.css(".modal", "padding-left") === "24px" && T.css(".modal", "border-top-left-radius") === "12px" && T.css(".modal", "background-color") === "rgb(255, 255, 255)", "Отступ 24px, скругление 12px, белый фон");
$(".overlay").style.right = "auto";
$(".overlay").style.width = "300px";
assert(Math.round(T.box(".modal").width) === 270, "На экране 300px окно — 90%: 270px");
%%hint display: grid; place-items: center
%%hint width: min(400px, 90%)
>> Витрина рейсов | 45
- `.shop` на узком экране — один столбец; от `600px` — три равных столбца; промежуток `16px` всегда.
- `.item` — столбец: цена `.price` прижата к низу карточки, даже если тексты разной длины; отступ `12px`, рамка `1px solid`.
- `.item.sale .price` — цвет `rgb(200, 0, 0)`.
- Перед ценой со скидкой — текст `−20% ` через псевдоэлемент (сначала знак «минус» `−`).
%%page
<div class="shop">
  <article class="item"><h3>Вега</h3><p>Короткий рейс.</p><b class="price">100</b></article>
  <article class="item sale"><h3>Лира</h3><p>Длинное описание рейса, которое занимает несколько строк и делает карточку заметно выше соседних.</p><b class="price">80</b></article>
  <article class="item"><h3>Денеб</h3><p>Ещё рейс.</p><b class="price">120</b></article>
</div>
%%solution
.shop { display: grid; gap: 16px; }

@media (min-width: 600px) {
  .shop { grid-template-columns: repeat(3, 1fr); }
}

.item {
  display: flex;
  flex-direction: column;
  padding: 12px;
  border: 1px solid gray;
}
.price { margin-top: auto; }
.sale .price { color: rgb(200, 0, 0); }
.sale .price::before { content: "−20% "; }
%%check
const near = (a, b) => Math.abs(a - b) < 1.5;
T.screen({ width: 400 });
let c = $$(".item").map((e) => T.box(e));
assert(near(c[1].top - c[0].bottom, 16) && near(c[0].left, c[1].left), "Узкий экран: один столбец, промежуток 16px");
T.screen({ width: 800 });
c = $$(".item").map((e) => T.box(e));
assert(near(c[0].top, c[2].top) && near(c[0].width, c[1].width) && near(c[1].width, c[2].width), "От 600px — три равных столбца");
assert(near(c[1].left - c[0].right, 16), "Промежуток между столбцами 16px");
const p = $$(".price").map((e) => T.box(e));
assert(near(p[0].bottom, p[1].bottom) && near(p[1].bottom, p[2].bottom) && near(c[0].bottom - p[0].bottom, 13), "Цены на одной линии у низа карточек: margin-top: auto");
assert(T.css(".item", "padding-top") === "12px" && T.css(".item", "border-top-width") === "1px", "Отступ 12px и рамка 1px");
T.same($$(".price").map((e) => T.css(e, "color") === "rgb(200, 0, 0)"), [false, true, false], "Красная — только цена со скидкой");
assert(T.css(".sale .price", "content", "::before").includes("−20%"), "Псевдоэлемент ::before с content: \"−20% \"");
assert(T.css($$(".price")[0], "content", "::before") === "none", "У обычной цены добавки нет");
%%hint Чтобы цена ушла вниз, карточка — flex-столбец, а у цены margin-top: auto.
%%hint .sale .price::before { content: "−20% "; }
