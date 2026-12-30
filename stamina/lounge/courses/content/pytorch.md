=== Модуль 1. Тензоры и градиенты
== tensors | Тензоры
PyTorch — библиотека для нейросетей: тензоры, автоматические градиенты, готовые слои, расчёт на видеокарте. `Tensor` похож на массив NumPy:

```
import torch
x = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
x.shape, x.dtype, x.device
torch.zeros(2, 3); torch.randn(4, 5); torch.arange(6).reshape(2, 3)
x @ x.T, x.mean(dim=0)          # dim — то же, что axis
```

- дробные по умолчанию `float32`, а не `float64`, как в NumPy: `torch.from_numpy(a).float()`;
- метки классов — `int64` (`long`);
- перенос на видеокарту: `device = "cuda" if torch.cuda.is_available() else "cpu"`, `x = x.to(device)`. Модель и данные обязаны быть на **одном** устройстве;
- `x.item()` — число Python из тензора с одним элементом; `x.detach().cpu().numpy()` — в NumPy.

Самая частая ошибка — форма. Печатай `x.shape` после каждого шага, пока не привыкнешь.

Задания с кодом требуют библиотеку `torch` (сотни мегабайт). Если её нет, проходи теорию и короткие вопросы.

## Форма под контролем
`reshape` и `view` меняют форму без копирования, `permute` переставляет оси. Это разные действия: картинку из «высота, ширина, каналы» в «каналы, высота, ширина» переводит `permute(2, 0, 1)`, а `reshape` перемешает пиксели.

`unsqueeze(0)` добавляет ось батча к одному примеру, `squeeze` убирает единичные оси. Операции с `_` в конце (`add_`) меняют тензор на месте.
? Какой dtype у torch.tensor([1.0, 2.0])?
( ) float64
(*) float32
( ) int64
! float32 вдвое экономнее, а точности для обучения хватает.
?= Каким методом превратить тензор loss с одним элементом в обычное число Python? Напиши вызов целиком.
= loss.item()
= float(loss)
! item() копирует значение на процессор и отрывает от графа.
>> Первые тензоры | 20
Создай `x` — тензор 2×3 с числами 0..5 типа float32. Получи `m` — среднее по каждому столбцу.
%%need torch
%%solution
import torch
x = torch.arange(6, dtype=torch.float32).reshape(2, 3)
m = x.mean(dim=0)
print(x, m)
%%check
import torch
assert x.shape == (2, 3) and x.dtype == torch.float32, "x: форма (2, 3), тип float32"
assert torch.allclose(m, torch.tensor([1.5, 2.5, 3.5])), "m — среднее по dim=0"
%%hint torch.arange(6, dtype=torch.float32).reshape(2, 3)
== autograd | Autograd
PyTorch запоминает операции над тензорами с `requires_grad=True` и сам находит производные:

```
w = torch.tensor(2.0, requires_grad=True)
loss = (w * 3 - 9) ** 2
loss.backward()        # посчитать градиенты
w.grad                 # tensor(-18.)
```

- градиенты **накапливаются**: перед новым шагом их обнуляют. Забытое обнуление — классическая ошибка;
- параметры меняют внутри `with torch.no_grad():`, иначе шаг спуска тоже попадёт в граф;
- `no_grad` включают и при предсказании: меньше памяти, быстрее;
- `x.detach()` отрывает тензор от графа.

После `backward()` граф освобождается: второй вызов даст ошибку. Сохраняя историю, пиши `losses.append(loss.item())`: сам `loss` держал бы в памяти граф.

## Что происходит внутри
Каждый результат помнит, из чего получен (`grad_fn`). `backward()` идёт по этой цепочке назад и складывает производные в `.grad` тех тензоров, которые создал ты.

`.grad` равен `None`? Значит, тензор не участвовал в расчёте, цепочка порвана через `detach`, `item` или NumPy, либо это промежуточный результат: у них градиент по умолчанию не хранится.
? Что будет, если не обнулять градиенты?
( ) Ничего
(*) Новые прибавятся к старым, и шаги станут неверными
( ) PyTorch выдаст ошибку
! Накопление бывает и полезно: так имитируют большой батч.
?= В каком контекстном менеджере выполняют предсказание, чтобы не строить граф? Напиши выражение после with (без двоеточия).
= torch.no_grad()
= torch.inference_mode()
! inference_mode чуть быстрее и строже, но no_grad подходит всегда.
>> Спуск на autograd | 35
Найди минимум `f(w) = (w − 4)² + 1` градиентным спуском: 100 шагов, шаг 0.1, градиент — через `backward()`. Итог — `w`.
%%need torch
%%start
import torch
w = torch.tensor(0.0, requires_grad=True)

%%solution
import torch
w = torch.tensor(0.0, requires_grad=True)
for _ in range(100):
    loss = (w - 4) ** 2 + 1
    loss.backward()
    with torch.no_grad():
        w -= 0.1 * w.grad
    w.grad.zero_()
print(w.item())
%%check
assert abs(float(w) - 4) < 1e-3, f"Минимум в точке 4, а получено {float(w)}. Обнуляешь градиент?"
%%require backward\( :: Градиент посчитай через loss.backward()
%%hint Шаг: with torch.no_grad(): w -= 0.1 * w.grad
%%hint После шага: w.grad.zero_()
=== Модуль 2. Обучение сети
== modules | nn.Module
Модель — класс, который хранит слои и описывает прямой проход:

```
import torch.nn as nn

class Net(nn.Module):
    def __init__(self, n_in, n_hidden, n_out):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(n_in, n_hidden), nn.ReLU(),
            nn.Linear(n_hidden, n_out),
        )

    def forward(self, x):
        return self.net(x)

model = Net(4, 32, 3)
out = model(x)              # не model.forward(x)
```

Слои, присвоенные в `self`, регистрируются: их параметры видны в `model.parameters()`. Список слоёв храни в `nn.ModuleList`: обычный список PyTorch не заметит.

## Функции ошибки
- `nn.CrossEntropyLoss()` — классы. Принимает **сырые оценки** (логиты) и номера классов `long`. Softmax внутри! Свой softmax перед ней — частая ошибка, обучение станет вялым;
- `nn.BCEWithLogitsLoss()` — да/нет, тоже логиты;
- `nn.MSELoss()` — регрессия.

## Проверить модель до обучения
```
print(model)                                          # слои
sum(p.numel() for p in model.parameters())            # число параметров
model(torch.randn(2, 4)).shape                        # форма ответа на двух примерах
```

Три строки ловят большинство ошибок с размерами. То, что должно сохраняться вместе с моделью, но не обучаться (среднее, маска), регистрируют через `register_buffer`: иначе оно не переедет на видеокарту.
? Что подать в CrossEntropyLoss?
( ) Вероятности после softmax
(*) Логиты — выход последнего Linear
( ) Номер наибольшего класса
! Softmax уже внутри, в численно устойчивом виде.
?= Какой слой связывает 10 входов с 5 выходами? Напиши выражение с nn.
= nn.Linear(10, 5)
= torch.nn.Linear(10, 5)
= nn.Linear(in_features=10, out_features=5)
! У него 55 параметров: 50 весов и 5 сдвигов.
>> Собери модель | 35
Класс `Net` со слоями 4 → 16 → 3 и ReLU между ними. Напечатай число обучаемых параметров `n`.
%%need torch
%%start
import torch
import torch.nn as nn

class Net(nn.Module):
    ...

model = Net()
%%solution
import torch
import torch.nn as nn

class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(4, 16), nn.ReLU(), nn.Linear(16, 3))

    def forward(self, x):
        return self.net(x)

model = Net()
n = sum(p.numel() for p in model.parameters())
print(n)
%%check
assert model(torch.randn(2, 4)).shape == (2, 3), "Для входа (2, 4) выход должен быть (2, 3)"
assert n == 131 and sum(p.numel() for p in model.parameters()) == 131, "Параметров должно быть 131: 4·16+16 + 16·3+3"
assert any(isinstance(m, nn.ReLU) for m in model.modules()) or "relu" in _code, "Нужна ReLU между слоями"
%%hint Не забудь super().__init__() первой строкой.
%%hint sum(p.numel() for p in model.parameters())
== loop | Цикл обучения
Пять строк, которые нужно знать наизусть:

```
opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
loss_fn = nn.CrossEntropyLoss()

model.train()
for epoch in range(epochs):
    for xb, yb in loader:
        opt.zero_grad()               # 1. обнулить
        loss = loss_fn(model(xb), yb) # 2. прямой проход и ошибка
        loss.backward()               # 3. градиенты
        opt.step()                    # 4. шаг
```

Проверка:
```
model.eval()                          # dropout и BatchNorm — в режим предсказания
with torch.no_grad():
    acc = (model(X_val).argmax(1) == y_val).float().mean()
```

`model.eval()` и `no_grad()` — разные вещи: первое меняет поведение слоёв, второе не строит граф. Нужны оба. После проверки верни `model.train()`.

`torch.manual_seed(0)` делает запуск повторяемым.

## Что записывать по ходу
Ошибку на train и на validation после каждой эпохи, метрику, шаг обучения и время. Сохраняй **лучшую** по validation модель, а не последнюю.

`loss.item()` возвращает число одного батча: для среднего по эпохе умножай на размер батча и дели на число примеров, ведь последний батч короче.

`clip_grad_norm_` ставят между `backward()` и `step()`.
? Чем model.eval() отличается от torch.no_grad()?
(*) eval переключает слои (dropout, BatchNorm), no_grad отключает граф
( ) Это одно и то же
( ) eval считает точность
! Забудешь eval — предсказания будут прыгать из-за dropout.
?= Какой метод оптимизатора применяет вычисленные градиенты? Напиши вызов для переменной opt.
= opt.step()
! Порядок: zero_grad → loss → backward → step.
>> Обучи классификатор | 60
Две дуги точек нельзя разделить прямой. Обучи любую сеть так, чтобы точность `acc` (число) на этих данных была выше 0.97.
%%need torch
%%start
import torch
import torch.nn as nn
torch.manual_seed(0)
t = torch.rand(400) * 3.14159
y = torch.arange(400) % 2
X = torch.stack([torch.cos(t) + y, torch.sin(t) * (1 - 2 * y) + 0.4 * y], dim=1) + 0.08 * torch.randn(400, 2)

%%solution
import torch
import torch.nn as nn
torch.manual_seed(0)
t = torch.rand(400) * 3.14159
y = torch.arange(400) % 2
X = torch.stack([torch.cos(t) + y, torch.sin(t) * (1 - 2 * y) + 0.4 * y], dim=1) + 0.08 * torch.randn(400, 2)
model = nn.Sequential(nn.Linear(2, 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 2))
opt = torch.optim.AdamW(model.parameters(), lr=0.01)
loss_fn = nn.CrossEntropyLoss()
for _ in range(400):
    opt.zero_grad()
    loss = loss_fn(model(X), y)
    loss.backward()
    opt.step()
with torch.no_grad():
    acc = (model(X).argmax(1) == y).float().mean().item()
print(f"{acc:.3f}")
%%check
assert float(acc) > 0.97, f"Точность {float(acc):.3f}: добавь нейронов или шагов"
%%require backward\( :: Обучи сеть через backward()
%%hint nn.Sequential из двух скрытых слоёв по 32 нейрона с ReLU.
%%hint Метки y — уже long: CrossEntropyLoss их примет.
== data | Dataset и DataLoader
`Dataset` знает, сколько объектов и как взять один; `DataLoader` собирает батчи, перемешивает и читает параллельно.

```
from torch.utils.data import Dataset, DataLoader, TensorDataset

class Logs(Dataset):
    def __init__(self, rows): self.rows = rows
    def __len__(self): return len(self.rows)
    def __getitem__(self, i):
        x, y = self.rows[i]
        return torch.tensor(x, dtype=torch.float32), y

loader = DataLoader(Logs(rows), batch_size=64, shuffle=True)
```

Если данные уже в тензорах, хватит `TensorDataset(X, y)`.

- `shuffle=True` — только для обучения;
- загрузка картинок медленнее видеокарты? Добавь `num_workers`. В Windows код с ними должен быть под `if __name__ == "__main__":`;
- последний батч может быть меньше остальных.

## Узкое место — загрузка
Видеокарта простаивает, если данные готовятся медленно. Проверь просто: замерь время прохода по `loader` без модели. Помогают `num_workers`, `pin_memory=True` и заранее уменьшенные картинки.

Случайные преобразования (аугментация) применяют только к train. На проверке картинка каждый раз должна быть одинаковой, иначе результаты нельзя сравнить.
? Нужен ли shuffle для проверочных данных?
( ) Да, обязательно
(*) Нет: порядок не влияет на метрику
! Перемешивание важно при обучении, чтобы батчи были разнообразны.
?= 1000 объектов, batch_size=64. Сколько батчей за эпоху?
= 16
! 1000 / 64 = 15.6, последний неполный батч тоже считается.
>> Свой Dataset | 35
Класс `Squares(n)`: объект `i` — пара `(i, i²)` из тензоров float32 формы `(1,)`. Собери `loader` с батчем 4 без перемешивания и напечатай форму первого батча `xb`.
%%need torch
%%start
import torch
from torch.utils.data import Dataset, DataLoader

%%solution
import torch
from torch.utils.data import Dataset, DataLoader

class Squares(Dataset):
    def __init__(self, n):
        self.n = n

    def __len__(self):
        return self.n

    def __getitem__(self, i):
        return torch.tensor([float(i)]), torch.tensor([float(i * i)])

loader = DataLoader(Squares(10), batch_size=4)
xb, yb = next(iter(loader))
print(xb.shape)
%%check
d = Squares(5)
assert len(d) == 5
x, y = d[3]
assert x.shape == (1,) and x.item() == 3 and y.item() == 9 and x.dtype == torch.float32, "d[3] → ([3.], [9.])"
assert xb.shape == (4, 1), "Первый батч — (4, 1)"
%%hint Нужны методы __len__ и __getitem__.
=== Модуль 3. Практика
== vision | Свёртки, перенос обучения, сохранение
```
model = nn.Sequential(
    nn.Conv2d(3, 16, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
    nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool2d(1),
    nn.Flatten(), nn.Linear(32, 10),
)
```
Вход картинок — `(батч, каналы, высота, ширина)`. Полносвязный слой ждёт вектор, поэтому перед ним `Flatten`.

## Перенос обучения
```
from torchvision import models
net = models.resnet18(weights="DEFAULT")
for p in net.parameters():
    p.requires_grad = False                 # заморозить
net.fc = nn.Linear(net.fc.in_features, 5)   # новый последний слой
```

## Сохранение
```
torch.save(model.state_dict(), "model.pt")
model.load_state_dict(torch.load("model.pt", weights_only=True))
model.eval()
```
Сохраняют веса (`state_dict`), а не объект целиком. Чужой файл `.pt` без `weights_only=True` может выполнить произвольный код.

## Не хватает памяти видеокарты?
Меньше батч, смешанная точность `torch.autocast("cuda")`, накопление градиента.

## Сколько учить
Мало своих картинок — заморозь всё, кроме последнего слоя. Больше — разморозь верхние слои и учи их с шагом в 10–100 раз меньше, чем новый слой.

Картинки нормируй **теми же** числами, на которых училась исходная сеть: их хранит `weights.transforms()`. Замороженные BatchNorm-слои держи в режиме `eval`, иначе их статистика уплывёт.
? Картинки 3×32×32 в батче по 8. Какая форма у входа?
( ) (8, 32, 32, 3)
(*) (8, 3, 32, 32)
! PyTorch ставит каналы перед высотой и шириной.
?= Что сохраняют на диск вместо объекта модели? Напиши вызов для model.
= model.state_dict()
! Это словарь «имя параметра → тензор»: он не зависит от того, где лежит класс модели.
>> Свёрточная сеть | 40
Собери `model`: вход `(n, 1, 28, 28)`, выход `(n, 10)`. Нужны хотя бы одна `Conv2d` и `MaxPool2d`.
%%need torch
%%start
import torch
import torch.nn as nn

%%solution
import torch
import torch.nn as nn
model = nn.Sequential(
    nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
    nn.Flatten(), nn.Linear(8 * 14 * 14, 10),
)
print(model(torch.randn(2, 1, 28, 28)).shape)
%%check
kinds = {type(m).__name__ for m in model.modules()}
assert {"Conv2d", "MaxPool2d"} <= kinds, "Нужны Conv2d и MaxPool2d"
assert model(torch.randn(3, 1, 28, 28)).shape == (3, 10), "Выход должен быть (n, 10)"
%%hint После MaxPool2d(2) картинка 28×28 станет 14×14.
%%hint Вход Linear — каналы × 14 × 14.
== debug | Отладка обучения
Сеть редко падает с ошибкой — чаще она **молча** учится плохо. Список проверок:

1. Начальная ошибка близка к ожидаемой? Для 10 классов это `ln(10) ≈ 2.3`.
2. Сеть переобучается на одном батче почти до нуля? Нет — ошибка в коде.
3. Посмотри, что подаёшь: картинку и метку после всех преобразований.
4. Градиенты: нули — мёртвая сеть, огромные — уменьши шаг или обрежь `clip_grad_norm_`.
5. Меняй **одно** за раз.

Частые ошибки:
- нет `zero_grad()`;
- softmax перед `CrossEntropyLoss`;
- забыт `model.eval()` на проверке;
- метки не `long` или форма `(n, 1)` вместо `(n,)`;
- `(n, 1)` минус `(n,)` даёт матрицу `(n, n)` через broadcasting — и `MSELoss` считает чепуху;
- шаг: для AdamW начни с `1e-3`, для дообучения больших моделей — `1e-5`.

## Порядок поиска
Сначала данные, затем код модели, затем шаг обучения и только потом устройство сети. Новички идут наоборот и неделями меняют слои, хотя перепутаны метки.

`torch.autograd.set_detect_anomaly(True)` покажет операцию, где появился NaN (работает медленно, включай на время). Частые источники NaN: `log(0)`, деление на ноль, слишком большой шаг.
? Ошибка на 10 классах держится около 2.30. Что это значит?
(*) Сеть отвечает наугад: ln(10) ≈ 2.303
( ) Обучение закончено
( ) Переобучение
! Модель не вынесла из данных ничего: проверь шаг, метки и вход.
? С чего начать, если сеть не учится?
( ) Взять сеть побольше
(*) Попробовать переобучить её на одном батче
! Если и это не выходит, дело в коде, а не в размере или данных.
>> Найди четыре ошибки | 60
Сеть почти не учится. Исправь четыре ошибки в цикле, чтобы `acc` стала выше 0.95. Архитектуру и данные не меняй.
%%need torch
%%start
import torch
import torch.nn as nn
torch.manual_seed(1)
X = torch.randn(300, 2)
y = (X[:, 0] * X[:, 1] > 0).long()
model = nn.Sequential(nn.Linear(2, 32), nn.ReLU(), nn.Linear(32, 2), nn.Dropout(0.1))
opt = torch.optim.AdamW(model.parameters(), lr=10.0)
loss_fn = nn.CrossEntropyLoss()
model.train()
for _ in range(500):
    p = model(X).softmax(1)
    loss = loss_fn(p, y)
    loss.backward()
    opt.step()
with torch.no_grad():
    acc = (model(X).argmax(1) == y).float().mean().item()
print(acc)
%%solution
import torch
import torch.nn as nn
torch.manual_seed(1)
X = torch.randn(300, 2)
y = (X[:, 0] * X[:, 1] > 0).long()
model = nn.Sequential(nn.Linear(2, 32), nn.ReLU(), nn.Linear(32, 2), nn.Dropout(0.1))
opt = torch.optim.AdamW(model.parameters(), lr=0.01)
loss_fn = nn.CrossEntropyLoss()
model.train()
for _ in range(500):
    opt.zero_grad()
    loss = loss_fn(model(X), y)
    loss.backward()
    opt.step()
model.eval()
with torch.no_grad():
    acc = (model(X).argmax(1) == y).float().mean().item()
print(acc)
%%check
assert not model.training, "Перед проверкой переведи модель в режим предсказания: model.eval()"
assert float(acc) > 0.95, f"Точность {float(acc):.3f}. Проверь шаг, zero_grad и softmax"
%%require zero_grad :: Градиенты нужно обнулять
%%forbid softmax :: CrossEntropyLoss ждёт логиты, softmax лишний
%%hint Сверься со списком частых ошибок в теории.
%%hint Шаг 10 огромен; softmax лишний; не хватает zero_grad() и eval().
