# Trainer Terra — desktop → web сверка

Сверено по desktop commit `084520a` (3.9.32), 2026-12-16.

| id | Desktop-файлы | Web-файлы | Текущее отличие |
|---|---|---|---|
| `trainer-terra-strategy` | `stamina/terraformer_strategy.py`, `stamina/terraformer_trainer.py` | `frontend/src/terraformer/isoEngine.ts` | Веб использует отдельную, упрощённую реализацию; данные и проверки не общие с desktop. |
| `trainer-terra-trainer` | `stamina/lounge/trainer.py`, `stamina/terraformer_trainer.py` | `frontend/src/terraformer/TerraformerStrategy.tsx`, запускается из `frontend/src/lounge/LoungePanel.tsx` | Web-карточка Lounge открывает существующую стратегию; состояние сохраняется в `localStorage`. |
| `trainer-terra-models` | `stamina/terraformer_models.py` | `frontend/src/terraformer/robots.ts`, `TerraformerBay.tsx` | Модели показаны в веб-ангаре; способ отрисовки — web/Canvas, не Tk. |
| `trainer-terra-iso` | `stamina/lounge/iso.py`, `stamina/lounge/trainer.py` | Canvas-проекция в `TerraformerStrategy.tsx` | Изометрический интерфейс веба имеет собственную реализацию. |

Desktop-карточка Lounge открывает `TrainerGame` (стратегию). Web-карточка Lounge теперь запускает `TerraformerStrategy` напрямую; ангар роботов остаётся отдельным отсеком. Тексты и задания Терраформера пока не загружаются из общей content-БД.
