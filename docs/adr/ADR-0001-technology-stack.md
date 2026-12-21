# ADR-0001: Стек технологий Matchmaker

**Статус:** принято. **Дата и контекст:** сентябрь 2026 года, инициализация
учебного MVP с REST API, web- и мобильным клиентами, реляционными данными и
необходимостью повторяемого локального запуска.

## Решение и версии

Версии сверены с манифестами текущих репозиториев и lock-файлами. Для
зависимостей с диапазоном в `package.json` указана версия, с которой проект
собран/зафиксирован; обновление требует проверки lock-файла.

| Область | Технология и версия | Источник |
| --- | --- | --- |
| Backend runtime | Python 3.13+ | `core-api/Dockerfile`, `core-api/pyproject.toml` (`py313`). |
| REST API | FastAPI 0.142.2, Pydantic 2.13.5 | `core-api/requirements.txt`. |
| ORM и миграции | SQLAlchemy 2.0.54, Alembic 1.20.0 | `core-api/requirements.txt`. |
| Основная СУБД | PostgreSQL 17 (`postgres:17-alpine`); SQLite для локальных тестов | `deploy/docker-compose.yml`, `core-api/app/core/config.py`. |
| Chat runtime | Node.js 24, Fastify 5.12.8 | `chat-service/package.json`, `chat-service/Dockerfile`. |
| Chat transport | `@fastify/websocket` 11.3.7, `pg` 8.23.1 | `chat-service/package-lock.json`. |
| Web | React 18.3.1, TypeScript 5.9.3, Vite 8.4.1 | `matchmaker-frontend/web/package.json` и lock-файл. |
| iOS/KMP | Kotlin 2.4.20, Compose Multiplatform 1.12.0, Ktor 3.6.0 | `matchmaker-frontend/ios/gradle/libs.versions.toml`. |
| Контейнеры | Docker Compose, закреплённые версии PostgreSQL, Redis и Mailpit | `deploy/docker-compose.yml`. |

Backend — модульный монолит на FastAPI; Web и iOS/KMP — отдельные клиенты;
чат выделен в Node.js/Fastify сервис с собственной базой переписок.

## Рассмотренные варианты

| Вариант | Плюсы | Минусы | Решение |
| --- | --- | --- | --- |
| FastAPI + SQLAlchemy + PostgreSQL | Типизированные запросы и схемы, OpenAPI из кода, транзакции для карточек и мэтчей. | Нужно синхронизировать схемы и миграции. | Выбран для core API. |
| Django REST Framework + PostgreSQL | Зрелая админка, аутентификация и готовые CRUD-компоненты. | Для небольшого API добавляет больше встроенных слоёв, чем требуется; OpenAPI требует отдельной настройки. | Не выбран для текущего MVP. |
| Spring Boot + PostgreSQL | Зрелый enterprise-стек, развитая экосистема. | Более тяжёлый старт и сборка для команды с существующим Python/React кодом. | Не выбран для текущего MVP. |
| Документная БД вместо PostgreSQL | Гибкая форма отдельных документов. | Связи пользователь–профиль–навыки–проект–мэтч требуют транзакций и ограничений, естественных для реляционной модели. | Не выбрана. |

## Последствия

FastAPI публикует OpenAPI; клиентские репозитории используют единый контракт.
Alembic версионирует схему. PostgreSQL применяется в контейнерной проверке и
целевом серверном окружении; SQLite ускоряет локальный старт и тесты. Чат
выделен отдельно из-за длительных WebSocket-соединений и отдельной модели
переписки. Разница версий в коде должна разрешаться через PR и обновление этого
ADR, а не исправляться здесь вручную.
