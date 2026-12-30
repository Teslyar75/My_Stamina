=== Модуль 1. Основа страницы
== document | Документ и теги
HTML описывает **смысл** и структуру страницы: это заголовок, это абзац, это кнопка. За внешний вид отвечает CSS, за поведение — JavaScript.

```
<p class="note">Полёт в <strong>12:00</strong></p>
```

- `<p>` — открывающий тег, `</p>` — закрывающий, всё вместе — **элемент**;
- `class="note"` — **атрибут**;
- элементы вкладывают целиком: `<b><i>…</i></b>`, а не `<b><i>…</b></i>`;
- `<br>`, `<img>`, `<input>`, `<meta>` — пустые: закрывающего тега нет.

Скелет страницы:

```
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Орион</title>
</head>
<body>
  <h1>Станция Орион</h1>
</body>
</html>
```

`<!doctype html>` включает современный режим браузера. `lang` нужен программам чтения с экрана и переводчикам. `charset` — чтобы русские буквы не стали кракозябрами. `viewport` — чтобы телефон не показывал уменьшенную страницу.

Браузер прощает ошибки и достраивает недостающее — поэтому неверный HTML часто «работает», но устроен не так, как ты думаешь.

## Как браузер строит страницу
Он читает текст сверху вниз и собирает дерево: `html` → `body` → `main` → `p`. По дереву работают и стили, и скрипты, и программы чтения с экрана.

Комментарий `<!-- … -->` на странице не виден, но в исходном коде его прочитает любой: пароли и заметки о клиентах там не оставляют. Проверить разметку можно на validator.w3.org.
? За что отвечает HTML?
( ) За внешний вид
( ) За поведение
(*) За смысл и структуру
! Вид — это CSS, поведение — JavaScript.
? Что случится без meta viewport?
(*) На телефоне страница будет мелкой, как уменьшенная копия настольной
( ) Страница не откроется
( ) Пропадут картинки
! Телефон сделает вид, что экран шириной около 980 пикселей.
>> Скелет страницы | 20
Собери полный документ: русский язык страницы, кодировка `utf-8`, viewport с `width=device-width`, заголовок вкладки `Станция Орион`. В теле — `h1` с тем же текстом и абзац `Добро пожаловать на борт`.
%%start
<h1>Станция Орион</h1>
%%solution
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Станция Орион</title>
</head>
<body>
  <h1>Станция Орион</h1>
  <p>Добро пожаловать на борт</p>
</body>
</html>
%%check
const d = T.doc;
assert(d.doctype?.name === "html", "Начни с <!doctype html>");
assert(d.documentElement.lang === "ru", "Укажи язык: <html lang=\"ru\">");
assert(d.querySelector("head meta[charset]")?.getAttribute("charset").toLowerCase() === "utf-8", "Нужен <meta charset=\"utf-8\"> внутри head");
assert(d.querySelector("meta[name=viewport]")?.content.includes("width=device-width"), "Нужен meta viewport с width=device-width");
assert(d.title === "Станция Орион", "Заголовок вкладки: <title>Станция Орион</title>");
assert(d.querySelectorAll("body h1").length === 1 && $("h1").textContent.trim() === "Станция Орион", "В теле один h1 «Станция Орион»");
assert($$("p").some((p) => p.textContent.trim() === "Добро пожаловать на борт"), "Нужен абзац «Добро пожаловать на борт»");
%%hint Всё служебное — в head, всё видимое — в body.
%%hint title — внутри head, h1 — внутри body.
== text | Текст и заголовки
Заголовки `h1`–`h6` — это **оглавление**, а не размеры шрифта. Один `h1` на страницу, уровни не пропускают: после `h2` идёт `h3`.

- `<p>` — абзац. Пустые абзацы для отступа не ставят, отступ — дело CSS;
- `<strong>` — важно, `<em>` — смысловое ударение. `<b>` и `<i>` — лишь вид;
- `<br>` — перенос там, где он часть содержания: стихи, адрес;
- `<blockquote>` — цитата, `<code>` — код, `<pre>` — текст с сохранением пробелов;
- `<time datetime="2026-12-25">25 декабря</time>` — дата, понятная и программе.

Несколько пробелов и переносов строки браузер показывает как **один пробел**.

Символы `<`, `>` и `&` в тексте пишут кодами: `&lt;`, `&gt;`, `&amp;`. Неразрывный пробел — `&nbsp;`: «10&nbsp;км» не разорвётся на две строки.

## Проверить структуру
Выпиши только заголовки по порядку. Если по ним понятно, о чём страница, структура верна. Так же по странице ходит человек с программой чтения: клавишей от заголовка к заголовку.

Нужен маленький `h2` или крупный абзац — меняй размер в CSS, а не уровень заголовка. Кавычки и тире ставь настоящие: «ёлочки» и —.
? Нужен текст покрупнее внутри статьи. Взять h2?
(*) Нет, размер задают в CSS, а h2 — это раздел
( ) Да, он крупный
! Программа чтения с экрана объявит раздел, которого нет.
?= Каким кодом записать в тексте знак «<»?
= &lt;
= &#60;
! lt — less than, «меньше».
>> Статья | 20
Размети текст: заголовок страницы `Журнал полёта`, раздел `Старт` и подраздел `Погода` внутри него. В разделе «Старт» абзац, где слово `немедленно` важное. В подразделе — абзац с датой `25 декабря` в элементе времени (2026 год) и формулой `a < b` внутри `code`.
%%start
Журнал полёта
Старт
Связь установить немедленно.
Погода
Ясно на 25 декабря, проверка a < b.
%%solution
<h1>Журнал полёта</h1>
<h2>Старт</h2>
<p>Связь установить <strong>немедленно</strong>.</p>
<h3>Погода</h3>
<p>Ясно на <time datetime="2026-12-25">25 декабря</time>, проверка <code>a &lt; b</code>.</p>
%%check
const heads = $$("h1,h2,h3,h4,h5,h6").map((h) => `${h.localName} ${h.textContent.trim()}`);
T.same(heads, ["h1 Журнал полёта", "h2 Старт", "h3 Погода"], "Заголовки по уровням");
assert($("p strong")?.textContent.trim() === "немедленно", "Важное слово — в strong");
assert($("p time")?.getAttribute("datetime") === "2026-12-25", "Дата для программ: datetime=\"2026-12-25\"");
assert($("p code")?.textContent.trim() === "a < b", "Формула — в code");
assert(/&lt;|&#60;/.test(T.code), "Знак «меньше» запиши кодом &lt;");
%%hint Подраздел внутри h2 — это h3.
%%hint <time datetime="ГГГГ-ММ-ДД">текст</time>
== links | Ссылки и адреса
```
<a href="https://star.example/map">Карта</a>
<a href="/crew">Экипаж</a>             <!-- от корня сайта -->
<a href="photo.html">Фото</a>          <!-- рядом с этой страницей -->
<a href="#fuel">К топливу</a>          <!-- к элементу с id="fuel" -->
<a href="mailto:base@star.example">Письмо</a>
```

Текст ссылки должен быть понятен **сам по себе**: «Скачать карту (PDF, 2 МБ)», а не «нажмите сюда». Программы чтения показывают список ссылок без окружающего текста.

`target="_blank"` открывает новую вкладку. Современные браузеры сами добавляют `noopener`, но `rel="noopener"` пишут и явно: иначе новая страница могла бы управлять твоей.

**Ссылка или кнопка?** Ссылка ведёт на адрес. Кнопка что-то делает на странице. `<a href="#">` с обработчиком вместо кнопки — ошибка.

## Виды адресов
```
https://site.ru/a/b     полный: другой сайт
/a/b                    от корня этого сайта
c.html, ../c.html       от текущей страницы, на уровень выше
#prices                 место на этой странице с id="prices"
mailto:ada@site.ru      письмо
tel:+79001234567        звонок
```

Адреса не меняй без нужды: на них ссылаются. Переехала страница — ставь перенаправление 301. Атрибут `download` предложит сохранить файл, а не открыть.
? «Удалить запись» — это…
( ) Ссылка
(*) Кнопка
! Это действие, а не переход. К тому же поисковик прошёлся бы по ссылкам и всё удалил.
? Куда ведёт href="#fuel"?
( ) На страницу fuel
(*) К элементу с id="fuel" на этой странице
( ) В начало страницы
! После решётки идёт id элемента.
>> Навигация | 20
Сделай список ссылок внутри `nav`: `Карта` на `/map`, `Топливо` — к разделу этой страницы, `Справочник` на `https://docs.example` в новой вкладке с `rel="noopener"`. Раздел «Топливо» — `h2` с нужным `id="fuel"` ниже.
%%start
<nav>
</nav>
<h2>Топливо</h2>
%%solution
<nav>
  <ul>
    <li><a href="/map">Карта</a></li>
    <li><a href="#fuel">Топливо</a></li>
    <li><a href="https://docs.example" target="_blank" rel="noopener">Справочник</a></li>
  </ul>
</nav>
<h2 id="fuel">Топливо</h2>
%%check
const a = $$("nav li a");
T.same(a.map((x) => x.textContent.trim()), ["Карта", "Топливо", "Справочник"], "Ссылки внутри пунктов списка");
T.same(a.map((x) => x.getAttribute("href").replace(/\/$/, "")), ["/map", "#fuel", "https://docs.example"], "Адреса");
assert($("h2#fuel"), "У заголовка «Топливо» нужен id=\"fuel\"");
assert(a[2].target === "_blank" && a[2].relList.contains("noopener"), "Справочник: target=\"_blank\" и rel=\"noopener\"");
assert(!a[0].target && !a[1].target, "Остальные ссылки открываются в той же вкладке");
%%hint Ссылка внутри страницы: href="#fuel" и id="fuel" у цели.
%%hint nav → ul → li → a.
== lists | Списки
- `<ul>` — порядок не важен;
- `<ol>` — порядок важен: шаги, места;
- `<dl>` — пары «термин — описание»: `<dt>` и `<dd>`.

```
<ol start="3">
  <li>Проверить топливо
    <ul>
      <li>бак А</li>
      <li>бак Б</li>
    </ul>
  </li>
</ol>
```

Прямо внутри `ul` и `ol` могут быть только `li`. Вложенный список кладут **внутрь** пункта, а не между пунктами.

Меню сайта — тоже список: программа чтения скажет «список, 5 пунктов», и человек поймёт размер.

## Когда что выбрать
Можно переставить пункты без потери смысла — `ul`. Нельзя — `ol`. Пары «вопрос — ответ» или «свойство — значение» — `dl`.

Нумерацию меняют атрибуты: `start="5"` начинает с пяти, `reversed` считает назад. Точки списка убирают в CSS, но сам список оставляют: смысл важнее вида.
? Куда поместить вложенный список?
(*) Внутрь элемента li
( ) Сразу после li, внутри ul
( ) После закрывающего ul
! Прямые дети ul — только li.
>> Порядок запуска | 20
Нумерованный список из трёх шагов: `Проверить баки`, `Прогреть двигатель`, `Взлёт`. У первого шага — вложенный маркированный список: `Бак А`, `Бак Б`. Ниже — список определений: `Тяга` — `сила двигателя`.
%%start
<ol>
  <li>Проверить баки</li>
</ol>
%%solution
<ol>
  <li>Проверить баки
    <ul>
      <li>Бак А</li>
      <li>Бак Б</li>
    </ul>
  </li>
  <li>Прогреть двигатель</li>
  <li>Взлёт</li>
</ol>
<dl>
  <dt>Тяга</dt>
  <dd>сила двигателя</dd>
</dl>
%%check
const steps = $$("ol > li");
assert(steps.length === 3, "В нумерованном списке три шага");
assert(steps[1].textContent.trim() === "Прогреть двигатель" && steps[2].textContent.trim() === "Взлёт", "Второй шаг — прогрев, третий — взлёт");
T.same($$("ol > li:first-child > ul > li").map((x) => x.textContent.trim()), ["Бак А", "Бак Б"], "Баки — в ul внутри первого пункта");
assert($$("ol > :not(li), ul > :not(li)").length === 0, "Прямо внутри списка могут быть только li");
assert($("dl > dt")?.textContent.trim() === "Тяга" && $("dl > dt + dd")?.textContent.trim() === "сила двигателя", "Определение: dl → dt и dd");
%%hint Вложенный ul закрой до закрывающего </li>.
%%hint dt — термин, dd — описание.
== images | Картинки и медиа
```
<img src="orion.webp" alt="Корабль Орион у причала" width="800" height="450" loading="lazy">
```

- `alt` — **обязательно**. Описывает то, что важно на картинке. Украшение — пустой `alt=""`, и программа чтения его пропустит;
- `width` и `height` — чтобы браузер заранее оставил место и текст не прыгал при загрузке;
- `loading="lazy"` — грузить, когда докрутят. Для главной картинки сверху не ставят.

Подпись — `<figure>` с `<figcaption>`.

Разные картинки для разных экранов:

```
<picture>
  <source media="(max-width: 600px)" srcset="small.webp">
  <img src="big.webp" alt="…">
</picture>
```

Форматы: AVIF и WebP — фотографии, SVG — значки и схемы (чёткие в любом размере), PNG — когда нужна точность.

`<video controls>` и `<audio controls>` — без `controls` нет кнопок. Субтитры — `<track>`. Видео со звуком само не запустится: браузеры это запрещают.

## Как написать alt
Представь, что читаешь страницу по телефону: что скажешь вместо картинки? Для графика — вывод, а не «график». Для ссылки-картинки — куда она ведёт. Слова «изображение» и «фото» не нужны: программа скажет сама.

```
<img src="s.jpg" srcset="s.jpg 480w, m.jpg 960w" sizes="(max-width: 600px) 100vw, 480px" …>
```

`srcset` даёт выбор, `sizes` говорит, сколько места займёт картинка, а файл выбирает браузер.
? Какой alt у значка-украшения рядом с текстом «Настройки»?
( ) alt="значок шестерёнки"
(*) alt="" — пустой
( ) Не писать alt
! Смысл уже есть в тексте. А без alt программа может прочитать имя файла.
? Зачем указывать width и height?
( ) Иначе картинка не загрузится
( ) Для поисковиков
(*) Чтобы текст не прыгал, когда картинка загрузится
! Браузер вычислит пропорции и оставит место заранее.
>> Фото с подписью | 20
Картинка `orion.webp` 800 × 450 с описанием `Корабль Орион у причала` и отложенной загрузкой, подпись `Орион, 2026`. Подпись и картинка — единое целое.
%%start
<img src="orion.webp">
%%solution
<figure>
  <img src="orion.webp" alt="Корабль Орион у причала" width="800" height="450" loading="lazy">
  <figcaption>Орион, 2026</figcaption>
</figure>
%%check
const i = $("figure img");
assert(i, "Картинка — внутри figure");
assert(i.getAttribute("src") === "orion.webp", "src=\"orion.webp\"");
assert(i.alt === "Корабль Орион у причала", "Нужен alt с описанием");
assert(i.getAttribute("width") === "800" && i.getAttribute("height") === "450", "Размеры — числами без px: width=\"800\" height=\"450\"");
assert(i.loading === "lazy", "Отложенная загрузка: loading=\"lazy\"");
assert($("figure figcaption")?.textContent.trim() === "Орион, 2026", "Подпись — figcaption внутри figure");
%%hint figure объединяет img и figcaption.
%%hint В атрибутах width и height единицы не пишут.
=== Модуль 2. Структура
== semantic | Смысловая разметка
Страница из одних `<div>` для браузера — безликая груда. Смысловые элементы дают **ориентиры**: программа чтения прыгает прямо к содержанию.

- `<header>` — шапка, `<footer>` — подвал;
- `<nav>` — основные ссылки;
- `<main>` — главное содержимое, один на страницу;
- `<article>` — самостоятельный кусок: новость, карточка, комментарий;
- `<section>` — раздел **с заголовком**;
- `<aside>` — побочное: врезка, реклама.

```
<body>
  <header><nav>…</nav></header>
  <main>
    <article>
      <h2>Запуск перенесён</h2>
      <p>…</p>
    </article>
  </main>
  <footer>…</footer>
</body>
```

`<div>` и `<span>` не запрещены: это коробки **без смысла**, когда нужна только обёртка для CSS.

Проверка для `article`: понятен ли кусок сам по себе, если вынуть его со страницы?

## Типичный каркас
```
body
├─ header   логотип, nav
├─ main     h1
│  ├─ article   новость
│  └─ aside     похожее
└─ footer   контакты
```

Первой ссылкой на странице полезно сделать «Перейти к содержанию» на `#main`: человек с клавиатурой не будет каждый раз проходить всё меню. Если `nav` на странице два, назови их через `aria-label`.
? Обёртка нужна только для выравнивания. Что взять?
(*) div
( ) section
( ) article
! Смысла у неё нет — значит, div.
? Сколько видимых main может быть на странице?
( ) Сколько угодно
( ) По одному в каждом section
(*) Один
! main — главное содержимое страницы, к нему переходят одной командой.
>> Каркас новости | 25
Замени безликие `div` смысловыми элементами: шапка с навигацией, главное содержимое с одной самостоятельной статьёй, подвал. Тексты сохрани, `div` не оставляй.
%%start
<div class="top">
  <div class="menu"><a href="/">Главная</a></div>
</div>
<div class="content">
  <div class="news">
    <h1>Запуск перенесён</h1>
    <p>Новая дата — пятница.</p>
  </div>
</div>
<div class="bottom">База «Вега»</div>
%%solution
<header>
  <nav><a href="/">Главная</a></nav>
</header>
<main>
  <article>
    <h1>Запуск перенесён</h1>
    <p>Новая дата — пятница.</p>
  </article>
</main>
<footer>База «Вега»</footer>
%%check
assert($("header nav a[href='/']"), "Навигация — nav внутри header");
assert($$("main").length === 1, "Главное содержимое — один main");
assert($("main > article h1")?.textContent.trim() === "Запуск перенесён", "Статья — article внутри main, заголовок в ней");
assert($("main article p")?.textContent.includes("пятница"), "Сохрани текст статьи");
assert($("footer")?.textContent.includes("Вега") && !$("main footer"), "Подвал — footer после main");
assert($$("div").length === 0, "Все div здесь можно заменить");
%%hint header, nav, main, article, footer.
%%hint Меняй и открывающий, и закрывающий тег.
== tables | Таблицы
Таблица — для **данных** в строках и столбцах. Для расположения блоков её не используют: на это есть CSS Grid.

```
<table>
  <caption>Топливо на складе</caption>
  <thead>
    <tr><th scope="col">Корабль</th><th scope="col">Литры</th></tr>
  </thead>
  <tbody>
    <tr><th scope="row">Орион</th><td>30</td></tr>
  </tbody>
</table>
```

- `caption` — название;
- `th` — заголовок столбца или строки, `scope` говорит, чего именно. Программа чтения произнесёт «Орион, литры, 30»;
- `thead`, `tbody`, `tfoot` — части;
- `colspan` и `rowspan` объединяют ячейки: занятые места в строке пропускают.

## Широкая таблица на телефоне
Оберни её в блок с прокруткой: страница останется на месте, а двигаться будет только таблица. Числа выравнивай вправо, тогда разряды стоят друг под другом.

Пустую ячейку не оставляй без объяснения: тире или «нет данных» отличат ноль от неизвестного. Сложные объединения ячеек трудно слушать, две простые таблицы лучше одной хитрой.
? Когда таблица уместна?
( ) Чтобы поставить меню слева от текста
(*) Для расписания рейсов
( ) Для формы входа
! Расписание — это данные со строками и столбцами.
?= В строке таблицы из 5 столбцов стоит ячейка colspan="3". Сколько ещё обычных ячеек нужно?
= 2
! 3 + 2 = 5.
>> Склад топлива | 25
Таблица с названием `Топливо`: столбцы `Корабль` и `Литры`; строки `Орион` — `30`, `Вега` — `12`. Имена кораблей — заголовки строк. Последняя строка — в `tfoot`: `Всего` и `42`.
%%start
<table>
</table>
%%solution
<table>
  <caption>Топливо</caption>
  <thead>
    <tr><th scope="col">Корабль</th><th scope="col">Литры</th></tr>
  </thead>
  <tbody>
    <tr><th scope="row">Орион</th><td>30</td></tr>
    <tr><th scope="row">Вега</th><td>12</td></tr>
  </tbody>
  <tfoot>
    <tr><th scope="row">Всего</th><td>42</td></tr>
  </tfoot>
</table>
%%check
assert($("table > caption")?.textContent.trim() === "Топливо", "Название — caption внутри table");
T.same($$("thead th[scope=col]").map((x) => x.textContent.trim()), ["Корабль", "Литры"], "Заголовки столбцов: th scope=\"col\" в thead");
T.same($$("tbody tr").map((r) => [...r.children].map((c) => c.textContent.trim())), [["Орион", "30"], ["Вега", "12"]], "Строки tbody");
assert($$("tbody tr > th[scope=row]").length === 2, "Имя корабля — th scope=\"row\"");
T.same($$("tfoot tr > *").map((c) => c.textContent.trim()), ["Всего", "42"], "Итог — в tfoot");
%%hint Порядок: caption, thead, tbody, tfoot.
%%hint Первая ячейка строки — <th scope="row">.
=== Модуль 3. Формы
== forms | Формы
```
<form action="/crew" method="post">
  <label for="name">Имя</label>
  <input id="name" name="name" required>
  <button>Записать</button>
</form>
```

- `name` — под этим именем значение уйдёт на сервер. Без `name` поле **не отправится**;
- `label` обязателен: связан с полем через `for` и `id` или обёрткой. Щелчок по подписи ставит курсор в поле. `placeholder` подпись **не заменяет** — он исчезает при вводе;
- `method="get"` — данные в адресе (поиск), `post` — в теле запроса (запись, вход).

Типы полей дают удобную клавиатуру и проверку: `email`, `tel`, `number`, `date`, `password`, `search`, `file`, `checkbox`, `radio`.

`radio` с **одним** `name` — выбор одного из группы. Группу обнимает `<fieldset>` с `<legend>`.

`<select>` — список, `<textarea>` — длинный текст.

Кнопка в форме по умолчанию — **отправка**. Для остального пиши `type="button"`.

## Что увидит сервер
```
<input name="crew" value="Ада">  <input type="checkbox" name="medic" checked>
→ crew=%D0%90%D0%B4%D0%B0&medic=on
```

Снятый флажок не отправляется вообще, отключённое поле (`disabled`) — тоже, а `readonly` отправляется. Для файлов форме нужен `enctype="multipart/form-data"`, иначе уйдёт одно имя файла.

Спрашивай меньше: каждое лишнее поле уменьшает число заполнивших.
? Поле заполнено, но на сервер не пришло. Почему?
( ) У него нет placeholder
(*) У него нет атрибута name
( ) У него нет id
! id нужен для label и скриптов, а отправляется только name.
? Кнопка «Показать пароль» внутри формы отправляет форму. Как исправить?
( ) Убрать у неё текст
( ) Вынести в footer
(*) Добавить type="button"
! Без type кнопка в форме — submit.
>> Запись в экипаж | 30
Форма отправляется методом `post` на `/crew`:

- `Имя` — текстовое поле `name`;
- `Почта` — поле типа почты `email`;
- группа `Роль`: переключатели `role` со значениями `pilot` (подпись `Пилот`, выбран сразу) и `medic` (`Врач`);
- кнопка `Записать`.

У каждого поля — подпись `label`.
%%start
<form>
  Имя <input>
</form>
%%solution
<form action="/crew" method="post">
  <p><label for="name">Имя</label> <input id="name" name="name"></p>
  <p><label for="email">Почта</label> <input id="email" name="email" type="email"></p>
  <fieldset>
    <legend>Роль</legend>
    <label><input type="radio" name="role" value="pilot" checked> Пилот</label>
    <label><input type="radio" name="role" value="medic"> Врач</label>
  </fieldset>
  <button>Записать</button>
</form>
%%check
const f = $("form");
assert(f?.method === "post" && f.getAttribute("action") === "/crew", "Форма: method=\"post\" action=\"/crew\"");
const label = (el) => [...(el?.labels ?? [])].map((l) => l.textContent.trim()).join();
assert(label($("[name=name]")) === "Имя", "Поле name с подписью «Имя»: label for совпадает с id");
assert($("[name=email]")?.type === "email" && label($("[name=email]")) === "Почта", "Поле email: type=\"email\" и подпись «Почта»");
const r = $$("fieldset input[type=radio][name=role]");
T.same(r.map((x) => [x.value, label(x), x.defaultChecked]), [["pilot", "Пилот", true], ["medic", "Врач", false]], "Переключатели role внутри fieldset");
assert($("fieldset legend")?.textContent.trim() === "Роль", "Название группы — legend");
assert($$("button, input[type=submit]").some((b) => b.type === "submit" && (b.textContent.trim() || b.value) === "Записать"), "Нужна кнопка отправки «Записать»");
T.same([...new FormData(f)].map(([k]) => k), ["name", "email", "role"], "Что уйдёт на сервер");
%%hint label for="name" связан с input id="name".
%%hint Переключатели одной группы имеют одинаковый name и разные value.
== validation | Проверка и подсказки ввода
Браузер проверяет сам, без скриптов:

- `required` — обязательно;
- `minlength`, `maxlength` — длина;
- `min`, `max`, `step` — числа и даты;
- `type="email"`, `type="url"` — вид;
- `pattern="[A-Z]{2}\d{3}"` — регулярное выражение для **всего** значения; рядом пишут словами, чего ждём.

Удобство:

- `autocomplete="email"`, `"name"`, `"new-password"`, `"one-time-code"` — браузер подставит сам;
- `inputmode="numeric"` — цифровая клавиатура без стрелочек `number`. Для кодов и телефонов `number` не годится: это не числа, у них бывают нули спереди;
- `aria-describedby="id"` связывает поле с подсказкой.

Проверка в браузере — **удобство, а не защита**. Запрос можно послать и без страницы, поэтому сервер проверяет всё заново.

## Как помочь человеку
Объясни правило **до** ошибки, а не после. Принимай разные записи: телефон с пробелами, скобками и без них, а приводи к одному виду сам.

Сообщение отвечает на два вопроса: что не так и как исправить. «Неверный формат» — плохо, «Номер состоит из 11 цифр, у вас 10» — хорошо. Введённое не стирай никогда.
? Форма проверяет поля через required и pattern. Нужна ли проверка на сервере?
( ) Нет, браузер уже проверил
(*) Да, обязательно
! Любой отправит запрос напрямую, минуя страницу.
? Какой тип поля взять для почтового индекса?
(*) Текст с inputmode="numeric"
( ) type="number"
( ) type="tel" и pattern нельзя
! Индекс — не число: ведущий ноль number может потерять.
>> Код доступа | 25
Поле `code` с подписью `Код доступа`: обязательное, вид — две заглавные латинские буквы и три цифры (`AB123`). Поле `seats` с подписью `Мест`: число от 1 до 6, обязательное. Под кодом — подсказка `Две буквы и три цифры`, связанная с полем через `aria-describedby`.
%%start
<form>
  <label>Код доступа <input name="code"></label>
  <label>Мест <input name="seats"></label>
</form>
%%solution
<form>
  <label for="code">Код доступа</label>
  <input id="code" name="code" required pattern="[A-Z]{2}[0-9]{3}" aria-describedby="code-help">
  <p id="code-help">Две буквы и три цифры</p>
  <label for="seats">Мест</label>
  <input id="seats" name="seats" type="number" min="1" max="6" required>
  <button>Войти</button>
</form>
%%check
const c = $("[name=code]"), s = $("[name=seats]");
const ok = (el, v) => { el.value = v; return el.checkValidity(); };
assert(c?.labels[0]?.textContent.includes("Код доступа") && s?.labels[0]?.textContent.includes("Мест"), "У обоих полей нужны подписи");
assert(!ok(c, ""), "Код обязателен: required");
assert(ok(c, "AB123"), "AB123 должен подходить");
for (const bad of ["ab123", "AB12", "AB1234", "A1234"]) assert(!ok(c, bad), `Код ${bad} подходить не должен`);
assert(s.type === "number" && !ok(s, ""), "Мест: type=\"number\" и required");
assert(ok(s, "1") && ok(s, "6") && !ok(s, "0") && !ok(s, "7"), "Мест — от 1 до 6 включительно");
const tip = document.getElementById(c.getAttribute("aria-describedby"));
assert(tip?.textContent.trim() === "Две буквы и три цифры", "aria-describedby должен указывать на id подсказки");
%%hint pattern проверяет значение целиком: [A-Z]{2}[0-9]{3}
%%hint У подсказки id, у поля aria-describedby с тем же id.
=== Модуль 4. Доступность и готовые элементы
== a11y | Доступность
Сайтом пользуются с клавиатуры, с программой чтения, при плохом зрении, на ярком солнце. Верный HTML даёт почти всё бесплатно.

Что даёт настоящая кнопка `<button>`: встаёт в очередь `Tab`, нажимается `Enter` и пробелом, объявляется как «кнопка». `<div onclick>` не умеет **ничего** из этого.

Правила:

- всё, что можно мышью, можно и клавиатурой;
- фокус **видно**: не убирай `outline` без замены;
- у картинок `alt`, у полей `label`, у страницы `lang`;
- цвет — не единственный признак: рядом с красным полем нужен текст;
- контраст текста не ниже 4,5 : 1.

**ARIA** дополняет HTML, когда готового элемента нет. Первое правило ARIA: не используй ARIA, если есть подходящий тег.

- `aria-label="Закрыть"` — имя для кнопки-значка;
- `aria-expanded="false"` — открыто или закрыто;
- `aria-current="page"` — текущая страница в меню;
- `aria-live="polite"` — объявлять изменения;
- `aria-hidden="true"` — скрыть украшение от программы чтения.

Проверка за минуту: отложи мышь и пройди страницу клавишей `Tab`.

## Имя, роль, состояние
Про каждый элемент программа чтения сообщает три вещи: «Меню, кнопка, свёрнуто». Имя берётся из текста или подписи, роль — из тега, состояние — из атрибутов. Проверь их в инспекторе, вкладка «Accessibility».

Порядок фокуса повторяет порядок в разметке. `tabindex="0"` добавляет элемент в очередь, `-1` позволяет ставить фокус из кода, а числа больше нуля ломают порядок: не используй их.
? Чем плох <div onclick="…">Сохранить</div>?
(*) До него не добраться с клавиатуры, и он не назван кнопкой
( ) Он медленнее кнопки
( ) div нельзя нажать мышью
! Настоящая button умеет всё это сама.
? Первое правило ARIA?
( ) Добавлять role каждому элементу
(*) Не применять ARIA, если есть подходящий HTML-элемент
( ) Дублировать каждый текст в aria-label
! <button> лучше, чем <div role="button" tabindex="0">.
>> Панель управления | 25
Исправь панель:

- «кнопки» `Старт` и `✕` — настоящие `button` с `type="button"`;
- у кнопки `✕` имя для программы чтения — `Закрыть панель`;
- в меню ссылка на текущую страницу `Пульт` отмечена `aria-current="page"`;
- строка состояния `#status` объявляется при изменении.
%%start
<nav><a href="/panel">Пульт</a> <a href="/map">Карта</a></nav>
<div class="btn" onclick="start()">Старт</div>
<div class="btn" onclick="hide()">✕</div>
<p id="status">Готов</p>
%%solution
<nav><a href="/panel" aria-current="page">Пульт</a> <a href="/map">Карта</a></nav>
<button type="button" class="btn">Старт</button>
<button type="button" class="btn" aria-label="Закрыть панель">✕</button>
<p id="status" aria-live="polite">Готов</p>
%%check
const b = $$("button");
assert(b.length === 2 && b.every((x) => x.getAttribute("type") === "button"), "Две настоящие кнопки с type=\"button\"");
assert($$("div").length === 0, "div в роли кнопок больше не нужны");
assert(b[0].textContent.trim() === "Старт" && !b[0].hasAttribute("aria-label"), "У «Старт» текст уже понятен — aria-label лишний");
assert(b[1].textContent.trim() === "✕" && b[1].getAttribute("aria-label") === "Закрыть панель", "Кнопке ✕ нужно имя: aria-label=\"Закрыть панель\"");
assert($("a[href='/panel']").getAttribute("aria-current") === "page" && !$("a[href='/map']").hasAttribute("aria-current"), "aria-current=\"page\" — только у текущей страницы");
const st = $("#status");
assert(["polite", "assertive"].includes(st?.getAttribute("aria-live")) || ["status", "alert"].includes(st?.getAttribute("role")), "Строка состояния: aria-live=\"polite\" или role=\"status\"");
%%forbid onclick :: Обработчики подключают в JavaScript, а не в разметке
%%hint Замени div на button type="button".
%%hint aria-live="polite" дождётся паузы и прочитает новое состояние.
== native | Готовые интерактивные элементы
Многое, для чего раньше тянули библиотеку, браузер умеет сам.

**Раскрывающийся блок**:

```
<details>
  <summary>Подробнее</summary>
  <p>Скрытый текст</p>
</details>
```

`open` — открыт сразу. Одинаковый `name` у нескольких `details` — открыт только один (аккордеон).

**Окно** `<dialog>`: `dialog.showModal()` закрывает фон и держит фокус внутри, `Esc` закрывает. Кнопка в `<form method="dialog">` закрывает окно без скрипта.

**Всплывающий блок** — без единой строки JavaScript:

```
<button popovertarget="menu">Меню</button>
<div id="menu" popover>…</div>
```

Ещё: `<progress value="30" max="100">` — ход работы, `<meter>` — уровень (заряд), `<datalist>` — подсказки к полю ввода, `<output>` — результат расчёта.

## Почему готовое лучше
`<dialog>` сам возвращает фокус туда, откуда его открыли, закрывается по `Esc` и сообщает программе чтения, что это окно. Самодельное окно из `div` должно повторить всё это, и обычно что-то забывают.

Стилизовать готовое тоже можно: фон за окном — `::backdrop`, стрелка в `details` — `summary::marker`.
? Что умеет showModal() и не умеет простой div поверх страницы?
( ) Показывает картинки
( ) Работает без CSS
(*) Держит фокус внутри и закрывается по Esc
! Ручное окно обязано повторить всё это само, и обычно что-то забывают.
>> Справка без скриптов | 25
Без JavaScript:

- аккордеон из двух `details` с общим `name="faq"`: `Как взлететь?` (открыт сразу) и `Как сесть?`, в каждом по абзацу;
- кнопка `Меню` открывает всплывающий блок с `id="menu"`;
- полоса хода: 30 из 100, с подписью `Загрузка` через `label`.
%%start
<details>
  <summary>Как взлететь?</summary>
</details>
%%solution
<details name="faq" open>
  <summary>Как взлететь?</summary>
  <p>Нажми «Старт».</p>
</details>
<details name="faq">
  <summary>Как сесть?</summary>
  <p>Нажми «Посадка».</p>
</details>
<button type="button" popovertarget="menu">Меню</button>
<div id="menu" popover>Карта и экипаж</div>
<label for="load">Загрузка</label>
<progress id="load" value="30" max="100"></progress>
%%check
const d = $$("details");
T.same(d.map((x) => x.querySelector(":scope > summary")?.textContent.trim()), ["Как взлететь?", "Как сесть?"], "Два details с summary");
assert(d.every((x) => x.getAttribute("name") === "faq" && x.querySelector("p")), "У обоих name=\"faq\" и абзац внутри");
assert(d[0].open && !d[1].open, "Открыт только первый");
d[1].open = true;
await T.wait(20);
assert(!d[0].open, "С общим name второй закрывает первый");
const b = $("[popovertarget]");
assert(b?.localName === "button" && b.textContent.trim() === "Меню", "Кнопка «Меню» с popovertarget");
const m = document.getElementById(b.getAttribute("popovertarget"));
assert(m?.id === "menu" && m.hasAttribute("popover"), "Блок: id=\"menu\" и атрибут popover");
const p = $("progress");
assert(p?.value === 30 && p.max === 100, "progress value=\"30\" max=\"100\"");
assert(p.labels[0]?.textContent.trim() === "Загрузка", "Подпись label связана с progress");
%%forbid <script|onclick :: Здесь скрипты не нужны
%%hint popovertarget кнопки равен id блока с атрибутом popover.
%%hint progress — тоже поле: label for указывает на его id.
== head | Голова страницы, поиск и скорость
В `<head>` — всё для браузера, поисковика и соцсетей:

```
<title>Билеты на Орион — Космопорт</title>
<meta name="description" content="Расписание и цены рейсов.">
<link rel="canonical" href="https://star.example/tickets">
<link rel="icon" href="/icon.svg">
<link rel="stylesheet" href="/style.css">
<script src="/app.js" defer></script>
<meta property="og:title" content="…">      <!-- вид ссылки в мессенджерах -->
<meta property="og:image" content="https://…">
```

- `title` — самая важная строка для поиска: своя у каждой страницы;
- `canonical` — главный адрес, если страница открывается по нескольким.

**Скрипты**: простой `<script src>` останавливает разбор страницы, пока не загрузится. `defer` — грузить параллельно, выполнить **после** разбора и по порядку. `async` — выполнить сразу, как загрузился: для независимых счётчиков. `type="module"` ведёт себя как `defer`.

Стили тоже задерживают показ, поэтому их держат небольшими. Важный шрифт загружают заранее: `<link rel="preload" as="font" …>`.

## Три числа скорости
- **LCP** — когда появилось главное (хорошо до 2,5 с);
- **INP** — как быстро страница отвечает на нажатие (до 200 мс);
- **CLS** — насколько всё прыгает (до 0,1).

Их показывает Lighthouse в инструментах браузера. Обычные виновники: огромная картинка сверху, лишние скрипты и картинки без размеров.

Описание для соцсетей задают `og:title`, `og:description` и `og:image`: по ним строится карточка ссылки.
? Скрипт работает с элементами страницы и подключён в head. Что добавить?
(*) defer
( ) async
( ) loading="lazy"
! Он выполнится, когда страница уже разобрана, и найдёт элементы.
? Чем async отличается от defer?
( ) async быстрее загружается
(*) async выполняется сразу после загрузки и не соблюдает порядок
( ) Ничем
! Поэтому скриптам, зависящим друг от друга, async не подходит.
>> Голова для билетов | 20
Собери `head`: заголовок `Билеты на Орион`, описание `Расписание и цены рейсов`, стиль `/style.css`, скрипт `/app.js`, который выполнится после разбора страницы, и главный адрес `https://star.example/tickets`.
%%start
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
</head>
<body><h1>Билеты</h1></body>
</html>
%%solution
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>Билеты на Орион</title>
  <meta name="description" content="Расписание и цены рейсов">
  <link rel="canonical" href="https://star.example/tickets">
  <link rel="stylesheet" href="/style.css">
  <script src="/app.js" defer></script>
</head>
<body><h1>Билеты</h1></body>
</html>
%%check
const h = T.doc.head;
assert(T.doc.title === "Билеты на Орион", "title: Билеты на Орион");
assert(h.querySelector("meta[name=description]")?.content.trim() === "Расписание и цены рейсов", "meta name=\"description\" с content");
assert(h.querySelector("link[rel=stylesheet]")?.getAttribute("href") === "/style.css", "Стиль: link rel=\"stylesheet\"");
const s = h.querySelector("script[src='/app.js']");
assert(s, "Скрипт /app.js — в head");
assert(s.defer || s.type === "module", "Скрипту нужен defer");
assert(h.querySelector("link[rel=canonical]")?.getAttribute("href") === "https://star.example/tickets", "Главный адрес: link rel=\"canonical\"");
assert(T.doc.body.querySelector("h1"), "Тело страницы не трогай");
%%hint Описание — это meta с name и content.
%%hint У script нужен закрывающий тег: <script src="…" defer></script>
=== Модуль 5. Практикум
== exam | Экзамен: страница рейса
Соберём всё вместе: структура, картинка, таблица, форма и доступность. Работай сверху вниз и проверяй себя вопросом: понятна ли страница, если выключить стили?

Порядок: каркас из смысловых элементов → заголовки → содержание → форма → подписи и `alt`.
>> Карточка рейса | 30
Статья `article`: заголовок второго уровня `Орион — Вега`; картинка `/orion.webp` с непустым `alt`; список определений: `Вылет` — `09:30` (в элементе `time`), `Мест` — `4`; ссылка `Подробнее о рейсе Орион — Вега` на `/flights/7`.
%%start
<article>
</article>
%%solution
<article>
  <h2>Орион — Вега</h2>
  <img src="/orion.webp" alt="Корабль Орион в полёте" width="400" height="225">
  <dl>
    <dt>Вылет</dt>
    <dd><time datetime="09:30">09:30</time></dd>
    <dt>Мест</dt>
    <dd>4</dd>
  </dl>
  <a href="/flights/7">Подробнее о рейсе Орион — Вега</a>
</article>
%%check
const a = $("article");
assert(a?.querySelector("h2")?.textContent.trim() === "Орион — Вега", "h2 «Орион — Вега» внутри article");
assert(a.querySelector("img[src='/orion.webp']")?.alt.trim(), "Картинке нужен непустой alt");
T.same([...a.querySelectorAll("dl dt")].map((d) => [d.textContent.trim(), d.nextElementSibling?.textContent.trim()]), [["Вылет", "09:30"], ["Мест", "4"]], "Пары dt и dd");
assert(a.querySelector("dd time"), "Время вылета — в элементе time");
assert(a.querySelector("a[href='/flights/7']")?.textContent.trim() === "Подробнее о рейсе Орион — Вега", "Ссылка на /flights/7 с понятным текстом");
%%hint dl → dt и следом dd.
%%hint <time datetime="09:30">09:30</time>
>> Страница бронирования | 45
Полный документ на русском с заголовком вкладки `Бронирование`:

- шапка с навигацией из двух ссылок списком;
- `main` с `h1` `Бронирование` и формой `post` на `/book`;
- поля с подписями: `name` (обязательное, `autocomplete="name"`), `email` (почта, обязательное), `date` (тип даты), список `class` из `economy` и `lux` с подписью, флажок `agree` (обязательный);
- кнопка отправки; подвал.
%%start
<!doctype html>
<html>
<body>
</body>
</html>
%%solution
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Бронирование</title>
</head>
<body>
  <header>
    <nav>
      <ul>
        <li><a href="/">Главная</a></li>
        <li><a href="/flights">Рейсы</a></li>
      </ul>
    </nav>
  </header>
  <main>
    <h1>Бронирование</h1>
    <form action="/book" method="post">
      <p><label for="name">Имя</label> <input id="name" name="name" autocomplete="name" required></p>
      <p><label for="email">Почта</label> <input id="email" name="email" type="email" autocomplete="email" required></p>
      <p><label for="date">Дата</label> <input id="date" name="date" type="date"></p>
      <p><label for="class">Класс</label>
        <select id="class" name="class">
          <option value="economy">Эконом</option>
          <option value="lux">Люкс</option>
        </select></p>
      <p><label><input type="checkbox" name="agree" required> Согласен с правилами</label></p>
      <button>Забронировать</button>
    </form>
  </main>
  <footer>Космопорт «Вега»</footer>
</body>
</html>
%%check
assert(T.doc.doctype && T.doc.documentElement.lang === "ru" && T.doc.title === "Бронирование", "doctype, lang=\"ru\" и title «Бронирование»");
assert(T.doc.querySelector("meta[charset]") && T.doc.querySelector("meta[name=viewport]"), "Нужны charset и viewport");
assert($$("header nav li > a[href]").length === 2, "В шапке nav со списком из двух ссылок");
assert($$("main").length === 1 && $$("h1").length === 1 && $("main h1").textContent.trim() === "Бронирование", "Один main и один h1 в нём");
assert($("body > footer")?.textContent.trim(), "Подвал с текстом");
const f = $("main form");
assert(f?.method === "post" && f.getAttribute("action") === "/book", "Форма post на /book");
for (const n of ["name", "email", "date", "class", "agree"]) {
  const el = f.querySelector(`[name=${n}]`);
  assert(el, `Нет поля ${n}`);
  assert([...el.labels].some((l) => l.textContent.trim()), `У поля ${n} нет подписи label`);
}
const q = (n) => f.querySelector(`[name=${n}]`);
assert(q("name").required && q("name").getAttribute("autocomplete") === "name", "name: required и autocomplete=\"name\"");
assert(q("email").type === "email" && q("email").required, "email: тип почты, обязательное");
assert(q("date").type === "date", "date: type=\"date\"");
assert(q("class").localName === "select" && T.equal([...q("class").options].map((o) => o.value), ["economy", "lux"]), "class: select со значениями economy и lux");
assert(q("agree").type === "checkbox" && q("agree").required, "agree: обязательный флажок");
assert([...f.elements].some((b) => b.type === "submit"), "Нужна кнопка отправки");
assert(new Set($$("[id]").map((e) => e.id)).size === $$("[id]").length, "Повторяются id: каждый должен быть один на странице");
%%hint Начни с каркаса: header, main, footer.
%%hint Подпись связана с полем: for равен id, либо label обнимает поле.
