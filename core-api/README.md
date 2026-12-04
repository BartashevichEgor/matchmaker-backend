# Matchmaker — основное API

Сервис FastAPI для регистрации и подтверждения электронной почты, авторизации,
профилей, навыков, проектов, рекомендаций, оценок и совпадений. API — основной
источник данных серверной части; клиентские приложения поддерживаются отдельно.

## Локальная настройка

Выполните команды из корня репозитория:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r core-api/requirements-dev.txt
Copy-Item core-api/.env.example core-api/.env
```

Задайте в `core-api/.env` случайное значение `JWT_SECRET` длиной не менее 32
символов, затем выполните команды из каталога `core-api`:

```powershell
..\.venv\Scripts\python.exe -m app.cli bootstrap
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Если `DATABASE_URL` не задан, локальный API использует SQLite. При необходимости
укажите PostgreSQL, Redis и SMTP/Mailpit в `core-api/.env`.

Адреса:

- Метаданные API: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI: `http://127.0.0.1:8000/openapi.json`
- Проверка доступности процесса: `http://127.0.0.1:8000/ping`
- Проверка готовности: `http://127.0.0.1:8000/health`

## Запуск через Docker Compose

Из корня репозитория скопируйте `.env.example` в `.env`, замените пример пароля
базы данных и секрет JWT, затем выполните:

```powershell
docker compose -f deploy/docker-compose.yml up --build -d
docker compose -f deploy/docker-compose.yml ps
docker compose -f deploy/docker-compose.yml logs backend
```

Compose запускает PostgreSQL и FastAPI. Остановите его командой
`docker compose -f deploy/docker-compose.yml down`. Параметр `-v` также удаляет
том базы данных.

## Миграции

Выполните из каталога `core-api`:

```powershell
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
```

Для каждого изменения схемы используйте Alembic. Не сбрасывайте общую базу данных.

## Тесты и статический анализ

Выполните из каталога `core-api`:

```powershell
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m ruff check .
..\.venv\Scripts\python.exe -m ruff format --check .
```

По умолчанию тесты используют изолированную SQLite. Проверки для PostgreSQL
доступны командой `python -m scripts.test_postgres`, если настроена тестовая база.

## Структура

- `app/api` — HTTP-маршруты.
- `app/core` — конфигурация, безопасность и ограничения запросов.
- `app/models.py` — модели базы данных.
- `app/schemas.py` — HTTP-схемы.
- `app/services` — почта, расчёт оценок и подготовка представлений.
- `migrations` — миграции Alembic.
- `tests` — тесты API и предметной логики.

См. [описание API](docs/api.md), [документацию базы данных](docs/database.md),
[руководство по развёртыванию](../docs/deployment.md) и [планы этапов серверной
разработки](../docs/plans/).
