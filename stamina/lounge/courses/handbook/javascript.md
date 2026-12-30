== engine | Как выполняется JavaScript
Движок (V8, SpiderMonkey, JavaScriptCore) разбирает код, сразу запускает его, а часто повторяемые места переводит в машинный код. Он любит однообразие: объекты с одинаковыми полями в одном порядке и числа, которые не превращаются в строки.

У каждого вызова функции — **контекст**: её переменные, `this` и ссылка на внешнюю область. Из ссылок складывается цепочка, по ней ищут имена, и она же держит переменные живыми для замыканий.

Память чистит сборщик: объект исчезает, когда до него нельзя добраться. Утечки в браузере почти всегда из четырёх мест: забытый `setInterval`, обработчик на `window`, растущий кеш и ссылки на удалённые элементы страницы.
== prototypes | Прототипы и классы
Обращаясь к `ship.fly`, движок ищет поле в самом объекте, затем в его прототипе, затем в прототипе прототипа — до `null`.

```
ship  →  Ship.prototype  →  Object.prototype  →  null
name     fly()              toString()
```

`class` — удобная запись того же: методы кладутся в `prototype` и существуют в одном экземпляре. `extends` связывает две цепочки, `super` обращается к верхней.

Проверить своё поле, а не унаследованное: `Object.hasOwn(o, "x")`. Менять чужие прототипы (`Array.prototype.my = …`) нельзя: столкнёшься с библиотекой или будущей версией языка.
== async_deep | Асинхронность глубже
`async`-функция работает как обычная до первого `await`. Там она отдаёт управление, а продолжение ставится в очередь микрозадач.

- `await` разворачивает промис и бросает его ошибку в этом месте, поэтому работает обычный `try`;
- `return await` внутри `try` нужен, если хочешь поймать ошибку здесь, без `await` она уйдёт наружу;
- `for await (const part of stream)` читает поток по частям;
- генератор `async function*` отдаёт значения по мере готовности.

**Гонка ответов**: запрос A ушёл раньше, а вернулся позже B и затёр свежие данные. Лечат отменой прежнего через `AbortController` или номером запроса: пришёл не последний — выбросить.
== platform | Что умеет браузер
| Нужно | Есть |
|---|---|
| хранить настройки | `localStorage` |
| хранить много данных, файлы | IndexedDB, OPFS |
| работать без сети | Service Worker, Cache API |
| узнать, что элемент виден | `IntersectionObserver` |
| узнать, что размер изменился | `ResizeObserver` |
| тяжёлый расчёт | Web Worker |
| живой обмен | WebSocket, `EventSource` |
| дата, число, множественное число | `Intl.DateTimeFormat`, `NumberFormat`, `PluralRules` |
| скопировать, поделиться | `navigator.clipboard`, `navigator.share` |
| рисовать | Canvas, SVG, WebGL, WebGPU |

Многое требует HTTPS и действия человека: буфер обмена, звук, уведомления. Проверяй наличие: `if ("share" in navigator)`.
== typescript | TypeScript за десять минут
```
type Ship = { id: number; name: string; captain?: string };
type State = { kind: "loading" } | { kind: "ok"; ships: Ship[] } | { kind: "error"; text: string };

function title(s: State): string {
  switch (s.kind) {
    case "loading": return "Загрузка…";
    case "ok":      return `Кораблей: ${s.ships.length}`;
    case "error":   return s.text;      // text виден только здесь
  }
}
```

Объединение с меткой (`kind`) — самый полезный приём: невозможные сочетания просто не записать.

- `unknown` вместо `any`: заставляет проверить перед использованием;
- `Partial<T>`, `Pick<T, "id">`, `Record<string, T>` — готовые преобразования;
- `as T` — обещание компилятору, а не проверка;
- включи `strict` с первого дня.
== cheat | Шпаргалка
```
const { a, b = 1, ...rest } = obj     const [x, , z] = arr     f?.()   o?.a ?? "нет"
arr.map .filter .find .some .every .reduce .flatMap .at(-1) .includes .toSorted((a, b) => a - b)
Object.entries(o)  Object.fromEntries(p)  Object.groupBy(a, f)  structuredClone(o)
new Set(a)  new Map(p)  [...new Set(a)]
str.split .trim .slice .replaceAll .padStart(2, "0") .includes

const res = await fetch(url, { signal: AbortSignal.timeout(5000) });
if (!res.ok) throw new Error(`HTTP ${res.status}`);
const data = await res.json();

$ = document.querySelector   el.textContent  el.classList.toggle("on", cond)
el.addEventListener("click", (e) => { const b = e.target.closest("button"); … })
```

| Ложные | Истинные, хотя пусты |
|---|---|
| `false 0 "" null undefined NaN 0n` | `[] {} "0" "false"` |
== terms | Словарик
- **Замыкание** — функция вместе с переменными места создания.
- **Поднятие** — объявление `function` доступно до своей строки.
- **Прототип** — объект, у которого берут недостающие поля.
- **Промис** — обещание будущего результата.
- **Микрозадача** — продолжение промиса; идёт раньше таймеров.
- **Делегирование** — один обработчик на общем предке.
- **Всплытие** — путь события от цели к корню.
- **XSS** — внедрение чужого скрипта на страницу.
- **CORS** — правило, кому можно читать ответ чужого сайта.
- **Debounce** — ждать паузы перед действием; **throttle** — не чаще раза в N мс.
- **Транспиляция** — перевод нового синтаксиса в старый.
- **Tree shaking** — удаление неиспользуемого кода при сборке.
