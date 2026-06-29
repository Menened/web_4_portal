# Лабораторная работа №4 — Middleware и расширенная логика Django

Приложение **«Корпоративный портал заявок»**: пользователи создают заявки на внутренние
сервисы, прикладывают файлы, комментируют и меняют статусы. Роли: пользователь, модератор,
администратор. Реализованы модели заявок, комментариев, истории изменений, профилей и
журнала аудита; HTML-интерфейс (список с фильтрами, карточка, создание/редактирование,
панель модератора) и **REST API**. Основная часть — набор **middleware**.

## Запуск

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate          # БД + демо-данные (пользователи, сервисы, заявки)
python manage.py runserver
```

Открыть http://127.0.0.1:8000/ . Демо-пользователи (пароль у всех `portal123`):

| Логин | Роль          |
|-------|---------------|
| admin | администратор |
| moder | модератор     |
| ivan  | пользователь  |
| olga  | пользователь  |

## Middleware (tickets/middleware.py) — основная часть

1. **RequestIDMiddleware** — генерирует/принимает `X-Request-ID`, кладёт в контекст и в заголовок ответа.
2. **CurrentUserMiddleware** — определяет текущего пользователя и кладёт его в contextvar.
3. **AuditMiddleware** — пишет в `AuditLog` метод, путь, IP, User-Agent, код ответа и request_id.
4. **RateLimitMiddleware** — ограничивает частоту запросов к endpoint из `RATE_LIMIT_RULES` (429).
5. **WorkingHoursMiddleware** — запрещает опасные операции (DELETE) вне рабочих часов для не-админов (403).

## REST API

- `/api/tickets/`, `/api/services/`, `/api/comments/` (DRF ViewSets + router).
- Доступ — по роли и владельцу объекта.

## Доступ к действиям (tickets/permissions_logic.py)

Зависит от роли, владельца, статуса заявки и времени последнего изменения.
