# Matchmaker — серверная часть

[![Backend checks](https://github.com/BartashevichEgor/matchmaker-backend/actions/workflows/backend.yml/badge.svg)](https://github.com/BartashevichEgor/matchmaker-backend/actions/workflows/backend.yml)

Серверная часть Matchmaker — сервиса для поиска участников в проектные команды.
Репозиторий содержит REST API и сервер чата; Web и iOS/KMP находятся в
[отдельном репозитории клиентской части](https://github.com/BartashevichEgor/matchmaker-frontend).

**Стек:** Python 3.13, FastAPI, SQLAlchemy, PostgreSQL 17; чат — Node.js 24 и
Fastify. Подробности и версии — в [ADR-0001](docs/adr/ADR-0001-technology-stack.md).

## Быстрый старт

Нужны Docker Desktop/Engine и Docker Compose 2.20 или новее. Клонируйте оба
репозитория рядом:

```powershell
git clone https://github.com/BartashevichEgor/matchmaker-backend.git
git clone https://github.com/BartashevichEgor/matchmaker-frontend.git
```

Из корня `matchmaker-backend`:

```powershell
Set-Location matchmaker-backend
Copy-Item deploy/.env.example .env
# Задайте в .env локальные пароли и JWT_SECRET.
docker compose --env-file .env up --build -d --wait
```

Откройте `http://localhost:8080`. Страница состояния —
`http://localhost:8080/health-check.html`, Swagger UI — `http://localhost:8080/docs`.
Проверка API: `http://localhost:8080/api/health` должна вернуть HTTP 200 и
`"status":"UP"`. Остановка без удаления данных: `docker compose --env-file .env down`.

## Структура репозитория

| Каталог | Содержимое |
| --- | --- |
| `api/` | OpenAPI-контракт REST API. |
| `core-api/` | FastAPI, модели, миграции и тесты. |
| `chat-service/` | WebSocket/HTTP сервер чата и его миграции. |
| `deploy/` | Docker Compose и пример переменных окружения. |
| `docs/` | Проектная документация и [оглавление](docs/README.md). |

## Разработка

Локальные команды, тесты и статический анализ описаны в [README основного API](core-api/README.md).
Состав команды и правила работы — в [CONTRIBUTING.md](CONTRIBUTING.md).

| Участник | Область |
| --- | --- |
| Егор Барташевич | Руководитель команды, серверная часть, базы данных и DevOps. |
| Роман Онисимов | Web, чат и авторизация. |
| Алина Цыбулькина | iOS/KMP и интеграция API. |
| Вероника Соболь | UI/UX, Figma и технические материалы. |

## Документация

- [Оглавление проекта](docs/README.md)
- [Спецификация API](api/openapi.yaml)
- [Развёртывание](docs/deployment.md)
- [Журнал изменений](CHANGELOG.md)
