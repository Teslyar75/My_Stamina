=== Модуль 1. Чтение данных
== select | Таблица, строка, SELECT
Реляционная база хранит данные в таблицах. Строка — один факт («Чен — пилот»), столбец — его свойство. У каждой строки есть **первичный ключ** (`PRIMARY KEY`): значение, которое не повторяется и по которому строку находят другие таблицы.

SQL — декларативный язык: ты описываешь, ЧТО хочешь получить, а КАК это достать, решает сама база.

```
SELECT name, salary      -- какие столбцы
FROM crew;               -- из какой таблицы
```

`SELECT *` берёт все столбцы. В консоли это удобно, но в программах столбцы перечисляют явно: таблица изменится, а код не сломается.

В `SELECT` можно считать: `salary * 12 AS yearly`. `AS` даёт столбцу имя.

## Учебная база
- `ships` (id, name, class, capacity, launched)
- `crew` (id, name, role, salary, ship_id, boss_id, hired)
- `planets` (id, name, distance, habitable)
- `missions` (id, title, ship_id, planet_id, status, started, cost)
- `mission_crew` (mission_id, crew_id, hours) — кто в какой миссии летал

Это настоящий SQLite в памяти: каждый запуск получает свежую копию, сломать ничего нельзя. Синтаксис заданий, кроме отмеченных мест, одинаков и в PostgreSQL.

## Как читать запрос
Начинай с `FROM`: откуда берём строки. Потом смотри `SELECT`: что из них показать. База выполняет запрос в том же порядке, поэтому имя, придуманное через `AS`, в `WHERE` того же запроса ещё не существует.

Точка с запятой завершает команду, регистр ключевых слов не важен: `select` и `SELECT` — одно и то же. Большими буквами их пишут, чтобы запрос легче читался.
? Чем гарантируется, что строку можно найти однозначно?
( ) Порядком строк в таблице
(*) Первичным ключом
( ) Именем таблицы
! Строки в таблице не упорядочены: «пятая строка» ничего не значит. Однозначно строку определяет только ключ.
>> Имена и роли | 10
Выведи имя и роль каждого члена экипажа (столбцы `name`, `role` из таблицы `crew`).
%%solution
SELECT name, role FROM crew;
%%hint Столбцы перечисляют после SELECT через запятую, таблицу — после FROM.
>> Годовой оклад | 15
Выведи имя и годовой оклад (12 месяцев) каждого. Назови второй столбец `yearly`.
%%solution
SELECT name, salary * 12 AS yearly FROM crew;
%%require \bas\s+yearly\b :: Дай столбцу имя: выражение AS yearly
%%hint В списке SELECT можно писать арифметику.
%%hint Имя результату даёт AS.
== where | WHERE: отбор строк
`WHERE` оставляет только строки, для которых условие истинно.

```
SELECT name FROM crew WHERE role = 'pilot' AND salary >= 7000;
```

- строки пишут в **одинарных** кавычках: `'pilot'`; двойные — для имён столбцов;
- сравнения: `=`, `<>`, `<`, `>`, `<=`, `>=`;
- `AND` выполняется раньше `OR`, поэтому смешивая их, ставь скобки;
- `IN ('pilot', 'medic')` — одно из списка;
- `BETWEEN 6000 AND 7000` — включая обе границы;
- `LIKE 'A%'` — шаблон: `%` — сколько угодно символов, `_` — ровно один.

## Частая ошибка
`WHERE role = 'pilot' OR 'medic'` не значит «пилот или медик»: справа от `OR` стоит не сравнение. Нужно `role IN ('pilot','medic')`.

## Как работает отбор
Условие проверяется для каждой строки отдельно и даёт «да», «нет» или «неизвестно». В результат попадает только «да». Поэтому `WHERE cost <> 100` потеряет и строки, где `cost` не задан.

`LIKE` в SQLite не различает регистр латинских букв, а в PostgreSQL различает: там для поиска без регистра есть `ILIKE`. Даты в виде `'2026-01-31'` сравниваются как строки правильно: год стоит первым.
? Что вернёт условие `a = 1 OR a = 2 AND b = 3`?
( ) (a = 1 OR a = 2) AND b = 3
(*) a = 1 OR (a = 2 AND b = 3)
! AND связывает сильнее, как умножение сильнее сложения. Скобки избавляют читателя от догадок.
>> Высокие оклады | 15
Имена и оклады тех, кто получает больше 7000.
%%solution
SELECT name, salary FROM crew WHERE salary > 7000;
%%hint Условие пишут после FROM: WHERE столбец > число.
>> Инженеры и медики подешевле | 20
Имена (`name`) инженеров (`engineer`) и медиков (`medic`) с окладом до 6200 включительно.
%%solution
SELECT name FROM crew WHERE role IN ('engineer', 'medic') AND salary <= 6200;
%%hint Две роли удобно проверить через IN (...).
%%hint Второе условие присоединяет AND, «включительно» — это <=.
>> Поиск по шаблону | 15
Все столбцы миссий, в названии которых (`title`) есть слово `lake` или `drill` (на любом месте).
%%solution
SELECT * FROM missions WHERE title LIKE '%lake%' OR title LIKE '%drill%';
%%hint «На любом месте» — это % с обеих сторон.
%%hint LIKE нужно повторить для каждого слова: title LIKE ... OR title LIKE ...
== order | Сортировка, LIMIT, DISTINCT
Без `ORDER BY` порядок строк **не определён**: сегодня один, после обновления базы другой.

```
SELECT name, salary FROM crew
ORDER BY salary DESC, name   -- по убыванию оклада, при равенстве — по имени
LIMIT 3;
```

- `ASC` — по возрастанию (по умолчанию), `DESC` — по убыванию;
- `LIMIT 10 OFFSET 20` — третья страница по 10 строк; на больших таблицах `OFFSET` медленный, потому что пропущенные строки всё равно читаются;
- `DISTINCT` убирает повторы целых строк результата, а не одного столбца.

Второй ключ сортировки важен: если оклады равны, без него «первая тройка» может меняться от запуска к запуску.

## Где порядок обманывает
Сортировать можно по выражению и по имени из `AS`: `ORDER BY salary * 12 DESC`. Числа, записанные текстом, встают как слова: `'10'` раньше `'9'`.

NULL базы ставят по-разному: SQLite — первым при возрастании, PostgreSQL — последним. Нужно точно — пиши `NULLS LAST`.

Для длинных лент вместо `OFFSET` запоминают последнюю показанную строку: `WHERE id > 120 ORDER BY id LIMIT 20`. Скорость не падает с номером страницы.
? Запрос с LIMIT 3 без ORDER BY вернёт…
( ) три последние добавленные строки
( ) три строки с наименьшим id
(*) три какие-то строки — порядок не гарантирован
! Часто это будут первые по id, но полагаться на это нельзя: база вправе вернуть любые.
>> Три самых дорогих специалиста | 15
Имя и оклад трёх самых высокооплачиваемых. При равном окладе — по имени по алфавиту.
%%solution
SELECT name, salary FROM crew ORDER BY salary DESC, name LIMIT 3;
%%hint Сначала ORDER BY, в самом конце LIMIT.
>> Какие бывают роли | 10
Список ролей экипажа без повторов, по алфавиту.
%%solution
SELECT DISTINCT role FROM crew ORDER BY role;
%%hint DISTINCT ставят сразу после SELECT.
== null | NULL, CASE и функции
`NULL` — «значение неизвестно». Это не ноль и не пустая строка. Любое сравнение с ним даёт не «да» и не «нет», а снова «неизвестно», и `WHERE` такую строку отбрасывает.

```
SELECT name FROM crew WHERE ship_id = NULL;    -- всегда пусто!
SELECT name FROM crew WHERE ship_id IS NULL;   -- правильно
```

- `COALESCE(cost, 0)` — первое не-NULL значение;
- `CASE WHEN условие THEN … ELSE … END` — «если» внутри запроса;
- функции: `UPPER(s)`, `LENGTH(s)`, `ROUND(x, 1)`, `SUBSTR(s, 1, 4)`.

## Ловушка NOT IN
Если в списке `NOT IN (…)` есть хоть один `NULL`, результат будет пустым: база не может доказать, что значение ему не равно.

## Откуда берутся NULL
Значение не ввели, оно ещё не наступило (дата возвращения) или `LEFT JOIN` не нашёл пары. Складывая с NULL, получишь NULL: одна пустая ячейка «съедает» всю сумму строки `a + b`.

`NULLIF(x, 0)` делает обратное: превращает ноль в NULL. Так защищаются от деления на ноль: `total / NULLIF(n, 0)`.
? Чему равно `NULL = NULL`?
( ) TRUE
( ) FALSE
(*) NULL (неизвестно)
! Два неизвестных не обязаны совпадать. Проверяют через IS NULL / IS NOT NULL.
>> Кто без корабля | 10
Имена членов экипажа, не приписанных к кораблю (`ship_id` не задан).
%%solution
SELECT name FROM crew WHERE ship_id IS NULL;
%%hint Для NULL есть отдельная проверка: IS NULL.
>> Стоимость с заглушкой | 15
Название миссии и стоимость; если стоимость неизвестна — 0. Столбцы: `title`, `cost`.
%%solution
SELECT title, COALESCE(cost, 0) AS cost FROM missions;
%%hint Первое не-NULL значение возвращает COALESCE.
>> Уровень оплаты | 20
Имя и столбец `grade`: `high` при окладе от 8000, `mid` — от 6500, иначе `base`.
%%solution
SELECT name, CASE WHEN salary >= 8000 THEN 'high' WHEN salary >= 6500 THEN 'mid' ELSE 'base' END AS grade FROM crew;
%%hint CASE WHEN … THEN … WHEN … THEN … ELSE … END AS grade
%%hint Ветки проверяются сверху вниз, поэтому начни с самого большого порога.
=== Модуль 2. Итоги
== agg | COUNT, SUM, AVG, MIN, MAX
Агрегатные функции сворачивают много строк в одно значение.

```
SELECT COUNT(*) AS people, AVG(salary) AS average FROM crew;
```

- `COUNT(*)` — число строк;
- `COUNT(cost)` — число строк, где `cost` не NULL;
- `COUNT(DISTINCT role)` — число разных значений;
- `SUM`, `AVG`, `MIN`, `MAX` пропускают NULL. Поэтому `AVG(cost)` делит на число **известных** стоимостей, а не на все миссии.

В `WHERE` агрегаты писать нельзя: отбор строк идёт раньше подсчёта.

## Что такое агрегат
Агрегат сворачивает много строк в одно число. Без `GROUP BY` весь результат — одна группа и одна строка, даже если в таблице пусто: `COUNT(*)` вернёт 0, а `SUM` — NULL.

Условный подсчёт делают через `CASE`: `SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END)` посчитает неудачи рядом с общим числом в одном запросе. В PostgreSQL и новых SQLite короче: `COUNT(*) FILTER (WHERE status = 'failed')`.
? В таблице 6 миссий, у одной cost = NULL. Чему равен COUNT(cost)?
( ) 6
(*) 5
( ) NULL
! COUNT(столбец) считает только известные значения; все строки считает COUNT(*).
>> Сводка по миссиям | 15
Одной строкой: сколько всего миссий (`total`), у скольких известна стоимость (`priced`) и сумма стоимостей (`spent`).
%%solution
SELECT COUNT(*) AS total, COUNT(cost) AS priced, SUM(cost) AS spent FROM missions;
%%hint Три агрегата можно перечислить в одном SELECT.
%%hint COUNT(*) и COUNT(cost) дают разные числа.
>> Средний оклад пилотов | 15
Средний оклад пилотов, округлённый до целых (`ROUND`), столбец `avg_salary`.
%%solution
SELECT ROUND(AVG(salary)) AS avg_salary FROM crew WHERE role = 'pilot';
%%hint Функции вкладываются: ROUND(AVG(...)).
== group | GROUP BY и HAVING
`GROUP BY` делит строки на группы и считает агрегат для каждой.

```
SELECT role, COUNT(*) AS n, AVG(salary) AS avg_salary
FROM crew
WHERE hired >= '2018-01-01'   -- отбор строк ДО группировки
GROUP BY role
HAVING COUNT(*) >= 2          -- отбор групп ПОСЛЕ
ORDER BY n DESC;
```

## Порядок выполнения
`FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT`

Отсюда правила: в `WHERE` нет агрегатов, а в `SELECT` рядом с агрегатом могут стоять только столбцы из `GROUP BY`. PostgreSQL за нарушение выдаст ошибку, SQLite молча подставит случайную строку группы — это опаснее.

## WHERE или HAVING
Условие на строку ставь в `WHERE`: лишнее отсеется раньше, и группировать придётся меньше. В `HAVING` оставляй только то, что известно после подсчёта.

Группировать можно по нескольким столбцам: `GROUP BY ship_id, role` — отдельная строка на каждую пару. Все NULL при этом попадают в одну группу.
? Где отсеять корабли, на которых меньше трёх человек?
( ) WHERE COUNT(*) >= 3
(*) HAVING COUNT(*) >= 3
( ) LIMIT 3
! Число людей известно только после группировки, а WHERE работает раньше неё.
>> Сколько людей в каждой роли | 15
Роль и число людей (`n`), от большего числа к меньшему, при равенстве — по роли.
%%solution
SELECT role, COUNT(*) AS n FROM crew GROUP BY role ORDER BY n DESC, role;
%%hint Группируй по role и считай COUNT(*).
>> Дорогие роли | 20
Роли, где средний оклад больше 6500. Столбцы: `role` и `avg_salary`.
%%solution
SELECT role, AVG(salary) AS avg_salary FROM crew GROUP BY role HAVING AVG(salary) > 6500;
%%hint Условие на среднее — это условие на группу: HAVING.
>> Миссии по годам | 25
Сколько миссий начато в каждом году. Столбцы: `year` (первые 4 символа `started`) и `n`, по возрастанию года.
%%solution
SELECT SUBSTR(started, 1, 4) AS year, COUNT(*) AS n FROM missions GROUP BY SUBSTR(started, 1, 4) ORDER BY year;
%%hint Год — это SUBSTR(started, 1, 4).
%%hint Группировать можно по выражению, а не только по столбцу.
=== Модуль 3. Связи между таблицами
== join | INNER JOIN
Данные разложены по таблицам, чтобы не повторяться: в `crew` лежит не название корабля, а `ship_id` — **внешний ключ**. `JOIN` собирает их обратно.

```
SELECT c.name, s.name AS ship
FROM crew AS c
JOIN ships AS s ON s.id = c.ship_id;
```

Для каждой строки слева база ищет строки справа, где условие `ON` истинно. Нет пары — строка в `INNER JOIN` **пропадает**: Юна без корабля в результате не будет.

- `c` и `s` — псевдонимы; без них непонятно, чьё `name`;
- если пар несколько, строка слева **размножится**. Поэтому `SUM` после соединения «один ко многим» легко считает лишнее;
- без `ON` получится декартово произведение: каждая с каждой.

## Представить соединение
```
crew                 ships
Ada   ship 1   ───   1 Orion
Chen  ship 1   ───   1 Orion
Yuna  NULL           2 Vega      (пары нет — в результат не попали)
```

Проверяй себя числом строк. Соединил 12 людей с кораблями, а получил 30 строк — ключ справа повторяется. `SELECT DISTINCT` спрячет симптом, но не исправит причину.
? В crew 10 строк, у одной ship_id = NULL. Сколько строк даст INNER JOIN с ships?
( ) 10
(*) 9
( ) 50
! NULL не равен ни одному id, поэтому строка без пары выпадает.
>> Экипаж и корабли | 20
Имя члена экипажа и название его корабля (`ship`).
%%solution
SELECT c.name, s.name AS ship FROM crew c JOIN ships s ON s.id = c.ship_id;
%%hint JOIN ships s ON s.id = c.ship_id
>> Полёты к пригодным планетам | 25
Название миссии и планеты (`planet`) для миссий к обитаемым планетам (`habitable = 1`).
%%solution
SELECT m.title, p.name AS planet FROM missions m JOIN planets p ON p.id = m.planet_id WHERE p.habitable = 1;
%%hint Сначала соедини missions и planets по planet_id.
%%hint Отбор по планете добавь в WHERE.
== leftjoin | LEFT JOIN: сохранить всех
`LEFT JOIN` оставляет все строки левой таблицы. Где пары нет, столбцы правой заполняются NULL.

```
SELECT s.name, COUNT(c.id) AS people
FROM ships s
LEFT JOIN crew c ON c.ship_id = s.id
GROUP BY s.id, s.name;
```

Здесь два тонких места:
- `COUNT(c.id)`, а не `COUNT(*)`: у корабля без людей есть одна строка с NULL, и `COUNT(*)` насчитает 1;
- условие на правую таблицу пиши в `ON`. В `WHERE` оно отбросит строки с NULL и превратит `LEFT JOIN` в обычный.

## Найти то, чего нет
`LEFT JOIN … WHERE правая.id IS NULL` — строки без пары («корабли без миссий»).

## Как выбрать вид соединения
Прочитай задачу вслух. «Корабли **и** их экипаж» — `INNER JOIN`. «**Все** корабли, даже пустые» — `LEFT JOIN`, и таблица «все» стоит слева.

`RIGHT JOIN` — то же, но всё сохраняется справа; его почти всегда переписывают на `LEFT`, поменяв таблицы местами. `FULL JOIN` сохраняет обе стороны и нужен для сверки двух списков.
? Почему для пустого корабля нельзя писать COUNT(*)?
(*) Он посчитает строку с NULL, и выйдет 1 вместо 0
( ) COUNT(*) не работает с LEFT JOIN
( ) Он вернёт NULL
! COUNT(*) считает строки результата, а у корабля без экипажа одна строка есть.
>> Людей на каждом корабле | 25
Название корабля и число людей на нём (`people`), включая корабли без экипажа.
%%solution
SELECT s.name, COUNT(c.id) AS people FROM ships s LEFT JOIN crew c ON c.ship_id = s.id GROUP BY s.id, s.name;
%%hint Слева должны стоять ships: их нужно сохранить все.
%%hint Считай COUNT(c.id): он не учитывает NULL.
>> Корабли без миссий | 25
Названия кораблей, у которых нет ни одной миссии.
%%solution
SELECT s.name FROM ships s LEFT JOIN missions m ON m.ship_id = s.id WHERE m.id IS NULL;
%%hint LEFT JOIN с missions, затем оставь строки, где пары не нашлось.
== manyjoin | Многие-ко-многим и связь с собой
Один человек летает во многих миссиях, в миссии много людей. Такую связь хранит **таблица-связка** `mission_crew` с составным ключом `(mission_id, crew_id)`. Чтобы пройти от миссии к людям, нужны два соединения:

```
SELECT m.title, c.name, mc.hours
FROM missions m
JOIN mission_crew mc ON mc.mission_id = m.id
JOIN crew c          ON c.id = mc.crew_id;
```

Таблицу можно соединить с самой собой: `boss_id` ссылается на ту же `crew`. Псевдонимы здесь обязательны.

```
SELECT w.name AS worker, b.name AS boss
FROM crew w JOIN crew b ON b.id = w.boss_id;
```

## Что ещё хранит таблица-связка
У связи бывают собственные свойства: часы в миссии, дата вступления, роль в проекте. Они принадлежат паре, а не человеку и не миссии, поэтому лежат именно в связке.

Соединяя таблицу с собой, помни о крайних: у капитана начальника нет, и `JOIN` его потеряет. Нужны все — бери `LEFT JOIN`.
? Зачем нужна таблица mission_crew?
( ) Чтобы ускорить запросы
(*) Чтобы хранить связь «многие ко многим» и её свойства (часы)
( ) Чтобы не писать JOIN
! Список id внутри одной ячейки нельзя ни проверить внешним ключом, ни нормально искать.
>> Налёт часов | 30
Имя и суммарные часы (`total`) каждого, кто участвовал в миссиях, от большего к меньшему.
%%solution
SELECT c.name, SUM(mc.hours) AS total FROM crew c JOIN mission_crew mc ON mc.crew_id = c.id GROUP BY c.id, c.name ORDER BY total DESC;
%%hint Соедини crew с mission_crew и сгруппируй по человеку.
%%hint Группируй по c.id: имена могут совпасть.
>> Кто чей начальник | 25
Имя сотрудника (`worker`) и имя начальника (`boss`). Тех, у кого начальника нет, тоже покажи (boss будет NULL).
%%solution
SELECT w.name AS worker, b.name AS boss FROM crew w LEFT JOIN crew b ON b.id = w.boss_id;
%%hint Соедини crew с crew под двумя псевдонимами.
%%hint «Тоже покажи» означает LEFT JOIN.
== subquery | Подзапросы и EXISTS
Запрос можно вложить в другой запрос:

- одно значение: `WHERE salary > (SELECT AVG(salary) FROM crew)`;
- список: `WHERE id IN (SELECT ship_id FROM missions)`;
- проверка существования: `WHERE EXISTS (SELECT 1 FROM missions m WHERE m.ship_id = s.id)`.

Подзапрос, который ссылается на внешнюю строку (`s.id`), называется **коррелированным**: он вычисляется для каждой строки. `EXISTS` останавливается на первом совпадении и не боится NULL, в отличие от `NOT IN`.

Результаты двух запросов складывают `UNION` (без повторов), `UNION ALL` (с повторами, быстрее), `INTERSECT`, `EXCEPT`.

## Подзапрос или JOIN
Оба часто решают одну задачу, и база нередко строит для них одинаковый план. Нужны столбцы второй таблицы — `JOIN`. Нужно только проверить «есть или нет» — `EXISTS`: строки не размножатся.

Подзапрос, стоящий на месте одного значения, обязан вернуть одну строку. PostgreSQL на лишние строки ответит ошибкой, а SQLite молча возьмёт первую.
? Чем заменить NOT IN, если в подзапросе возможны NULL?
( ) DISTINCT
(*) NOT EXISTS
( ) UNION ALL
! NOT IN со списком, где есть NULL, не вернёт ни одной строки. NOT EXISTS проверяет наличие строк и работает верно.
>> Выше среднего | 20
Имя и оклад тех, кто получает больше среднего по всему экипажу.
%%solution
SELECT name, salary FROM crew WHERE salary > (SELECT AVG(salary) FROM crew);
%%hint Среднее посчитай подзапросом в скобках.
>> Лучший в своей роли | 35
Роль, имя и оклад человека с максимальным окладом в каждой роли (если таких несколько — всех).
%%solution
SELECT role, name, salary FROM crew c WHERE salary = (SELECT MAX(salary) FROM crew WHERE role = c.role);
%%hint Для каждой строки сравни оклад с максимумом по той же роли.
%%hint Подзапрос коррелированный: WHERE role = c.role.
=== Модуль 4. Изменение и устройство базы
== dml | INSERT, UPDATE, DELETE
```
INSERT INTO planets (name, distance, habitable) VALUES ('Io', 628, 0);
UPDATE crew SET salary = salary + 300 WHERE role = 'pilot';
DELETE FROM missions WHERE status = 'failed';
```

`UPDATE` и `DELETE` **без WHERE** затронут всю таблицу. Привычка, которая спасает: сначала напиши `SELECT` с тем же `WHERE`, посмотри на строки и только потом замени на `UPDATE`.

- столбцы в `INSERT` перечисляют явно;
- `INSERT … ON CONFLICT (id) DO UPDATE SET …` — «вставить или обновить» (upsert), есть в SQLite и PostgreSQL;
- `RETURNING id` сразу отдаёт изменённые строки.

## Безопасная правка данных
```
BEGIN;
UPDATE crew SET salary = salary * 1.1 WHERE role = 'medic';
SELECT name, salary FROM crew WHERE role = 'medic';   -- посмотрели
ROLLBACK;   -- или COMMIT, если всё верно
```

Много строк вставляй одной командой или в одной транзакции: тысяча отдельных `INSERT` тысячу раз дождётся диска. Удаляя строки, на которые ссылаются другие, получишь ошибку внешнего ключа, и это хорошо: база не дала оставить «висячие» ссылки.
? Что сделает `UPDATE crew SET salary = 0`?
( ) Ничего: без WHERE это ошибка
(*) Обнулит оклады всему экипажу
( ) Обнулит оклад первой строке
! База выполнит ровно то, что написано. Отмена возможна только внутри транзакции.
>> Новый специалист | 15
Добавь в `crew` человека: id 11, имя `Kira`, роль `medic`, оклад 6000, корабль 5, принята `2025-02-01`.
%%solution
INSERT INTO crew (id, name, role, salary, ship_id, hired) VALUES (11, 'Kira', 'medic', 6000, 5, '2025-02-01');
%%check
SELECT id, name, role, salary, ship_id, boss_id, hired FROM crew ORDER BY id;
%%hint INSERT INTO crew (столбцы) VALUES (значения);
>> Прибавка инженерам | 20
Подними оклад инженерам на 10% и только им. Результат должен остаться целым: используй `salary * 110 / 100`.
%%solution
UPDATE crew SET salary = salary * 110 / 100 WHERE role = 'engineer';
%%check
SELECT id, salary FROM crew ORDER BY id;
%%hint UPDATE таблица SET столбец = выражение WHERE условие
>> Списать провалы | 20
Удали проваленные миссии (`failed`). На них ссылаются строки `mission_crew`, поэтому сначала удали эти строки.
%%solution
DELETE FROM mission_crew WHERE mission_id IN (SELECT id FROM missions WHERE status = 'failed');
DELETE FROM missions WHERE status = 'failed';
%%check
SELECT id FROM missions ORDER BY id; SELECT mission_id, crew_id FROM mission_crew ORDER BY 1, 2;
%%hint Внешний ключ не даст удалить миссию, пока на неё ссылаются.
%%hint Нужные строки связки найди подзапросом: mission_id IN (SELECT id …).
== ddl | CREATE TABLE и ограничения
Структура таблицы — первая линия защиты данных. Что запретила база, то не испортит ни одна программа.

```
CREATE TABLE modules (
  id      INTEGER PRIMARY KEY,
  ship_id INTEGER NOT NULL REFERENCES ships(id),
  name    TEXT    NOT NULL,
  power   INTEGER NOT NULL CHECK (power >= 0),
  status  TEXT    NOT NULL DEFAULT 'ok',
  UNIQUE (ship_id, name)
);
```

- `NOT NULL` — значение обязательно;
- `UNIQUE` — без повторов;
- `CHECK` — своё условие;
- `REFERENCES` — внешний ключ: нельзя сослаться на то, чего нет;
- `ON DELETE CASCADE` — вместе с родителем удалить зависимые строки.

`ALTER TABLE crew ADD COLUMN email TEXT` меняет существующую таблицу. В проектах такие изменения хранят файлами — **миграциями**.

SQLite проверяет внешние ключи только после `PRAGMA foreign_keys = ON` (здесь включено) и нестрог к типам; PostgreSQL строг всегда.

## Как выбирать типы
- деньги — целое число копеек или `NUMERIC`, но не дробное с плавающей точкой;
- дата и время — тип времени с часовым поясом, а в SQLite — текст вида `2026-01-31T10:00:00Z`;
- телефон и почтовый индекс — текст: в начале бывают нули.

Имена выбирай сразу и одинаково: таблицы во множественном числе, ключ `id`, ссылка `ship_id`. Переименовывать потом придётся во всех программах.
? Что произойдёт при вставке модуля с ship_id = 99, если такого корабля нет?
( ) Вставится с NULL
( ) Корабль создастся
(*) Ошибка внешнего ключа
! База не позволит появиться «осиротевшей» строке.
>> Таблица топлива | 30
Создай таблицу `fuel_log`: `id` — первичный ключ; `ship_id` — обязательная ссылка на `ships(id)`; `amount` — обязательное целое, строго больше 0; `note` — текст, необязательный. Затем вставь запись: id 1, корабль 2, количество 50.
%%solution
CREATE TABLE fuel_log (
  id INTEGER PRIMARY KEY,
  ship_id INTEGER NOT NULL REFERENCES ships(id),
  amount INTEGER NOT NULL CHECK (amount > 0),
  note TEXT
);
INSERT INTO fuel_log (id, ship_id, amount) VALUES (1, 2, 50);
%%check
SELECT id, ship_id, amount, note FROM fuel_log; SELECT name, "notnull" FROM pragma_table_info('fuel_log') WHERE name <> 'id' ORDER BY name; SELECT "table", "from", "to" FROM pragma_foreign_key_list('fuel_log');
%%require check\s*\( :: Добавь CHECK (amount > 0)
%%hint Ограничения пишут после типа столбца.
%%hint Ссылка: ship_id INTEGER NOT NULL REFERENCES ships(id)
== design | Нормализация и ключи
Плохая таблица хранит один факт в нескольких местах:

```
заказ | клиент | телефон клиента | товары
1     | Ada    | 111             | болт, гайка
2     | Ada    | 111             | болт
```

Телефон сменился — нужно исправить все строки, а пропустив одну, получить две «правды». Нормальные формы убирают такие ошибки:

- **1НФ** — в ячейке одно значение, а не список («болт, гайка» → отдельные строки);
- **2НФ** — столбцы зависят от **всего** составного ключа, а не от его части;
- **3НФ** — столбцы зависят только от ключа, а не друг от друга (телефон зависит от клиента, а не от заказа).

Коротко: «каждый факт — в одном месте». Связи: один-ко-многим — внешний ключ на стороне «многих»; многие-ко-многим — таблица-связка; один-к-одному — внешний ключ с `UNIQUE`.

Денормализуют осознанно и позже: когда измерили, что чтение стало узким местом.

## Как это выглядит после исправления
```
clients            orders                 order_items
id | name | phone  id | client_id | date  order_id | product | qty
1  | Ada  | 111    1  | 1         | …     1        | болт    | 10
                   2  | 1         | …     1        | гайка   | 10
```

Телефон теперь записан один раз. Естественные ключи (паспорт, email) меняются и бывают введены с ошибкой, поэтому первичным ключом обычно делают отдельный номер, а на email ставят `UNIQUE`.
? В таблице orders лежит customer_phone. Какая форма нарушена?
( ) Первая
( ) Вторая
(*) Третья: телефон зависит от клиента, а не от заказа
! Между ключом заказа и телефоном стоит клиент — это транзитивная зависимость.
? Где хранить внешний ключ в связи «корабль — много членов экипажа»?
( ) В ships списком id
(*) В crew: ship_id
( ) В отдельной базе
! Ключ хранит сторона «многих»: у каждого человека один корабль.
>> Связь многие-ко-многим | 30
Экипаж осваивает навыки. Создай `skills` (`id` — первичный ключ, `name` — обязательный и уникальный) и связку `crew_skills` (`crew_id` → `crew(id)`, `skill_id` → `skills(id)`, составной первичный ключ из обоих). Добавь навык 1 `welding` и запиши его Борису (crew_id 2).
%%solution
CREATE TABLE skills (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE crew_skills (
  crew_id INTEGER NOT NULL REFERENCES crew(id),
  skill_id INTEGER NOT NULL REFERENCES skills(id),
  PRIMARY KEY (crew_id, skill_id)
);
INSERT INTO skills VALUES (1, 'welding');
INSERT INTO crew_skills VALUES (2, 1);
%%check
SELECT * FROM skills; SELECT crew_id, skill_id FROM crew_skills; SELECT name, pk FROM pragma_table_info('crew_skills') ORDER BY name; SELECT "table" FROM pragma_foreign_key_list('crew_skills') ORDER BY 1;
%%require unique :: Имя навыка должно быть UNIQUE
%%hint Составной ключ пишут отдельной строкой: PRIMARY KEY (crew_id, skill_id).
== transactions | Транзакции и ACID
Перевод денег — это два `UPDATE`. Если между ними пропадёт питание, деньги исчезнут. **Транзакция** делает группу команд неделимой.

```
BEGIN;
UPDATE accounts SET sum = sum - 100 WHERE id = 1;
UPDATE accounts SET sum = sum + 100 WHERE id = 2;
COMMIT;      -- зафиксировать; ROLLBACK отменит всё
```

- **A** (атомарность) — всё или ничего;
- **C** (согласованность) — ограничения соблюдены до и после;
- **I** (изоляция) — параллельные транзакции не видят недоделанного;
- **D** (долговечность) — после `COMMIT` данные переживут сбой.

## Уровни изоляции
`READ COMMITTED` (обычный в PostgreSQL) не показывает чужих незафиксированных изменений, но два чтения подряд могут отличаться. `REPEATABLE READ` даёт снимок на всю транзакцию. `SERIALIZABLE` ведёт себя так, будто транзакции шли по очереди; за это некоторые придётся повторять.

Держи транзакции короткими: пока одна открыта, другие могут ждать её блокировок.

## Что бывает без изоляции
- **грязное чтение** — увидел то, что потом отменили;
- **неповторяемое чтение** — прочитал строку дважды и получил разное;
- **фантом** — при повторном запросе появились новые строки;
- **потерянное обновление** — двое прочитали 100, оба записали своё, одно пропало.

**Взаимная блокировка**: первая транзакция держит строку A и ждёт B, вторая держит B и ждёт A. База прервёт одну из них. Лечение — менять строки всегда в одном порядке и быть готовым повторить.
? Что увидит другая сессия до COMMIT?
( ) Новые значения
(*) Старые значения
( ) Половину изменений
! Незафиксированные изменения видны только самой транзакции — это изоляция.
>> Перевод бюджета | 25
Одной транзакцией перенеси 200 стоимости с миссии 1 на миссию 5 (уменьши `cost` у первой, увеличь у пятой) и зафиксируй.
%%solution
BEGIN;
UPDATE missions SET cost = cost - 200 WHERE id = 1;
UPDATE missions SET cost = cost + 200 WHERE id = 5;
COMMIT;
%%check
SELECT id, cost FROM missions ORDER BY id;
%%require begin.*commit :: Оберни оба UPDATE в BEGIN … COMMIT
%%hint BEGIN; два UPDATE; COMMIT;
=== Модуль 5. Продвинутые запросы
== cte | WITH: запрос по шагам
`WITH` (CTE) даёт подзапросу имя. Большой запрос читается сверху вниз, как программа:

```
WITH pay AS (
  SELECT ship_id, SUM(salary) AS total FROM crew GROUP BY ship_id
)
SELECT s.name, pay.total
FROM ships s JOIN pay ON pay.ship_id = s.id;
```

Частей может быть несколько через запятую, и каждая видит предыдущие.

`WITH RECURSIVE` ссылается сам на себя и обходит деревья: начальные строки, `UNION ALL`, затем шаг, который повторяется, пока даёт новые строки.

```
WITH RECURSIVE n(x) AS (
  SELECT 1
  UNION ALL
  SELECT x + 1 FROM n WHERE x < 5
)
SELECT x FROM n;
```

## Как разбирать рекурсию
Запиши словами: «начинаю с капитана; на каждом шаге добавляю тех, чей начальник уже найден». Первая фраза — запрос до `UNION ALL`, вторая — после.

Если в данных есть круг (A начальник B, B начальник A), рекурсия не остановится. Поставь предел глубины: заведи столбец `level` и условие `level < 20`. Обычный `UNION` вместо `UNION ALL` отбросит повторы и тоже остановит круг.
? Что остановит рекурсивный CTE?
( ) LIMIT внутри WITH обязателен
(*) Шаг, который не вернул новых строк
( ) COMMIT
! Поэтому в шаге нужно условие выхода, иначе запрос будет идти бесконечно.
>> Фонд оплаты кораблей | 30
Через `WITH` посчитай сумму окладов по кораблям и выведи название корабля и `total` там, где сумма больше 15000.
%%solution
WITH pay AS (SELECT ship_id, SUM(salary) AS total FROM crew GROUP BY ship_id)
SELECT s.name, pay.total FROM ships s JOIN pay ON pay.ship_id = s.id WHERE pay.total > 15000;
%%require \bwith\b :: Используй WITH
%%hint Внутри WITH сгруппируй crew по ship_id.
%%hint Снаружи соедини с ships и отфильтруй обычным WHERE.
>> Подчинённые Ады | 40
Рекурсивно найди всех прямых и косвенных подчинённых Ады (id 1), без неё самой. Выведи `name` по алфавиту.
%%solution
WITH RECURSIVE team(id, name) AS (
  SELECT id, name FROM crew WHERE boss_id = 1
  UNION ALL
  SELECT c.id, c.name FROM crew c JOIN team t ON c.boss_id = t.id
)
SELECT name FROM team ORDER BY name;
%%require recursive :: Нужен WITH RECURSIVE: глубина подчинения заранее неизвестна
%%hint Начальные строки: boss_id = 1.
%%hint Шаг: соедини crew с team по boss_id = team.id.
== window | Оконные функции
`GROUP BY` сворачивает строки. **Оконная функция** считает по группе, но каждую строку оставляет.

```
SELECT name, role, salary,
       AVG(salary) OVER (PARTITION BY role) AS role_avg,
       RANK() OVER (PARTITION BY role ORDER BY salary DESC) AS place
FROM crew;
```

- `PARTITION BY` — на какие группы делить;
- `ORDER BY` внутри `OVER` — порядок в окне;
- `ROW_NUMBER()` — 1, 2, 3, 4; `RANK()` — 1, 2, 2, 4; `DENSE_RANK()` — 1, 2, 2, 3;
- `LAG(x)` / `LEAD(x)` — значение из предыдущей / следующей строки;
- `SUM(x) OVER (ORDER BY d)` — накопительный итог.

Окна считаются после `WHERE` и `GROUP BY`, поэтому отфильтровать по `place` можно только снаружи — через `WITH`.

## Рамка окна
Если в `OVER` есть `ORDER BY`, агрегат считается от начала группы **до текущей строки** — отсюда накопительный итог. Нужны только три последние строки — укажи рамку:

```
AVG(cost) OVER (ORDER BY started ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
```

Типичные задачи окон: первая тройка в каждой группе, доля строки в итоге группы, разница с прошлым днём, нумерация повторов перед удалением.
? Чем RANK отличается от ROW_NUMBER при равных значениях?
(*) RANK даёт равным одно место
( ) RANK работает только с числами
( ) Ничем
! ROW_NUMBER нумерует подряд, и порядок равных случаен, если не добавить ключ сортировки.
>> Место по окладу | 30
Имя, роль и `place` — место по окладу внутри своей роли (равным — одинаковое место, `RANK`).
%%solution
SELECT name, role, RANK() OVER (PARTITION BY role ORDER BY salary DESC) AS place FROM crew;
%%hint RANK() OVER (PARTITION BY … ORDER BY … DESC)
>> Накопительные расходы | 30
Миссии с известной стоимостью по дате начала: `started`, `cost` и накопленная сумма `running`. Отсортируй по `started`.
%%solution
SELECT started, cost, SUM(cost) OVER (ORDER BY started) AS running FROM missions WHERE cost IS NOT NULL ORDER BY started;
%%hint SUM(cost) OVER (ORDER BY started)
>> По одному с корабля | 40
Самый высокооплачиваемый человек каждого корабля: `ship_id`, `name`. Людей без корабля пропусти. Используй `ROW_NUMBER`.
%%solution
WITH r AS (
  SELECT ship_id, name, ROW_NUMBER() OVER (PARTITION BY ship_id ORDER BY salary DESC) AS rn
  FROM crew WHERE ship_id IS NOT NULL
)
SELECT ship_id, name FROM r WHERE rn = 1;
%%require row_number :: Пронумеруй строки через ROW_NUMBER()
%%hint Пронумеруй людей внутри корабля по убыванию оклада.
%%hint Фильтр rn = 1 ставь снаружи, в запросе к WITH.
== index | Индексы и план запроса
Без индекса база читает таблицу целиком. **Индекс** — отсортированная структура (B-дерево), где значение находится за несколько шагов даже среди миллионов.

```
CREATE INDEX idx_crew_role ON crew(role);
EXPLAIN QUERY PLAN SELECT * FROM crew WHERE role = 'pilot';
```

- `SCAN crew` — читает всё; `SEARCH crew USING INDEX` — нашла по индексу. В PostgreSQL — `EXPLAIN ANALYZE`, `Seq Scan` и `Index Scan`;
- составной индекс `(role, salary)` помогает условиям на `role` и на `role + salary`, но не на один `salary` — как телефонная книга не помогает искать по имени без фамилии;
- функция вокруг столбца (`UPPER(name) = …`) обычный индекс отключает;
- `LIKE '%abc'` индекс не использует: неизвестно начало.

Индексы не бесплатны: каждый замедляет вставку и занимает место. Сначала измеряй план, потом добавляй.

## Когда индекс не помогает
Если условию подходит половина таблицы, читать её подряд дешевле, чем прыгать по индексу. Поэтому индекс на столбце «да/нет» почти бесполезен, а на email — отличный.

**Покрывающий** индекс содержит все нужные запросу столбцы, и база вообще не заглядывает в таблицу. Первичный ключ индексируется сам, а внешний в PostgreSQL и SQLite — **нет**: на `ship_id`, по которому соединяешь, индекс создают руками.
? Есть индекс (role, salary). Какому условию он НЕ поможет?
( ) role = 'pilot'
( ) role = 'pilot' AND salary > 7000
(*) salary > 7000
! Индекс упорядочен сначала по role; без неё нужные строки разбросаны по всему индексу.
>> Ускорить поиск | 30
Создай индекс `idx_missions_status` на столбец `status` таблицы `missions`, затем покажи план запроса `SELECT * FROM missions WHERE status = 'active'`.
%%solution
CREATE INDEX idx_missions_status ON missions(status);
EXPLAIN QUERY PLAN SELECT * FROM missions WHERE status = 'active';
%%check
SELECT name, tbl_name FROM sqlite_master WHERE type = 'index' AND name = 'idx_missions_status'; SELECT name FROM pragma_index_info('idx_missions_status');
%%require explain\s+query\s+plan :: Добавь EXPLAIN QUERY PLAN перед SELECT
%%hint CREATE INDEX имя ON таблица(столбец);
== practice | VIEW, инъекции и работа из кода
**Представление** — сохранённый запрос, к которому обращаются как к таблице:

```
CREATE VIEW active_missions AS SELECT id, title FROM missions WHERE status = 'active';
```

## SQL-инъекция
Склеивать запрос из строк нельзя:

```
sql = "SELECT * FROM users WHERE name = '" + name + "'"
```

Имя `' OR '1'='1` превратит условие в всегда истинное. Значения передают **параметрами** — драйвер отправляет их отдельно от текста:

```
cur.execute("SELECT * FROM users WHERE name = ?", (name,))
```

Имена таблиц параметром передать нельзя — их выбирают из заранее известного списка.

## Проблема N+1
Запросить 100 кораблей и в цикле сделать ещё 100 запросов за экипажем — 101 обращение вместо одного `JOIN`. Это самая частая причина медленных страниц.

## Чек-лист запроса для программы
- столбцы перечислены, а не `*`;
- значения переданы параметрами;
- у списка есть `ORDER BY` и `LIMIT`;
- запрос проверен через `EXPLAIN` на данных, похожих на настоящие;
- у программы свой пользователь базы, и лишних прав у него нет.

Обычное представление ничего не хранит и каждый раз выполняется заново. **Материализованное** (PostgreSQL) хранит готовый результат, его обновляют командой.
? Как защититься от SQL-инъекции?
( ) Удалять кавычки из ввода
(*) Передавать значения параметрами запроса
( ) Использовать только SELECT
! Ручная чистка всегда что-то пропускает. Параметр никогда не становится частью команды.
>> Экзамен: отчёт по кораблям | 60
Для **каждого** корабля выведи: `name`; `people` — сколько людей приписано; `missions` — сколько миссий; `spent` — сумма стоимостей миссий (0, если нет). Отсортируй по `spent` по убыванию, затем по имени. Осторожно: два соединения «один ко многим» сразу размножат строки.
%%solution
WITH p AS (SELECT ship_id, COUNT(*) AS people FROM crew GROUP BY ship_id),
     m AS (SELECT ship_id, COUNT(*) AS missions, SUM(cost) AS spent FROM missions GROUP BY ship_id)
SELECT s.name, COALESCE(p.people, 0) AS people, COALESCE(m.missions, 0) AS missions, COALESCE(m.spent, 0) AS spent
FROM ships s LEFT JOIN p ON p.ship_id = s.id LEFT JOIN m ON m.ship_id = s.id
ORDER BY spent DESC, s.name;
%%hint Посчитай людей и миссии в двух отдельных CTE — тогда строки не размножатся.
%%hint Присоедини оба к ships через LEFT JOIN и замени NULL на 0 через COALESCE.
%%after Так устроены почти все отчёты: каждый показатель считают отдельно до одной строки на объект и только потом соединяют.
