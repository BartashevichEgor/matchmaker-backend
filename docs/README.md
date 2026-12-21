# Оглавление документации Matchmaker

Общая проектная документация хранится в `docs/` backend-репозитория. Исходники
React Web и iOS/KMP находятся в отдельном
[репозитории frontend](https://github.com/BartashevichEgor/matchmaker-frontend).

## Документы репозитория

| Документ | Назначение |
| --- | --- |
| [Корневой README](../README.md) | Краткое описание и быстрый запуск backend. |
| [README frontend](https://github.com/BartashevichEgor/matchmaker-frontend/blob/main/README.md) | Запуск клиента и ссылка обратно на это оглавление и OpenAPI. |
| [CONTRIBUTING](../CONTRIBUTING.md) | Jira, роли, ветки, PR, ревью, релиз и Definition of Done. |
| [CHANGELOG](../CHANGELOG.md) | Фактически вошедшие изменения по версиям. |
| [OpenAPI](../api/openapi.yaml) | Схема REST API, сгенерированная FastAPI. |
| [Экспорт OpenAPI](../core-api/scripts/export_openapi.py) | Перегенерация YAML из runtime FastAPI. |
| [База данных](database.md) | СУБД, модели, соглашения и миграции. |
| [ER-диаграмма — исходник](uml/schema.puml) | Редактируемая схема сущностей и связей. |
| [ER-диаграмма — изображение](uml/schema.svg) | Просмотр схемы без PlantUML. |
| [Экспорт ERD](../core-api/scripts/export_erd.py) | Построение SVG из SQLAlchemy metadata и SQL-схемы чата. |
| [Развёртывание](deployment.md) | Локальный запуск, Docker Compose, сеть и устранение проблем. |
| [Общая рассылка](chat-broadcast.md) | Контракт HTTP/WebSocket и ограничения доставки. |
| [План релизов](release-plan.md) | График планируемых версий и сроков. |
| [Трассируемость требований](requirements/traceability.md) | Требования, модули, тесты и незакрытые интеграции. |
| [Статический анализ](quality/static-analysis.md) | Результаты Ruff, состояние проверки SonarQube и применимость Checkstyle. |
| [ADR-0001 — стек](adr/ADR-0001-technology-stack.md) | Версии технологий и причины выбора. |
| [ADR-0002 — архитектура](adr/ADR-0002-modular-monolith.md) | Сравнение архитектур, риски и границы сервисов. |
| [C4 — контекст](c4/c4-context.puml) | Уровень 1: акторы и внешние системы. |
| [C4 — контейнеры](c4/c4-container.puml) | Уровень 2: клиенты, API, чат и инфраструктура. |
| [C4 — README](c4/README.md) | Объяснение диаграмм и актуальности связей. |
| [План Phase 0](plans/phase-0-backend-cleanup.md) | Очистка и базовая надёжность backend. |
| [План Phase 1](plans/phase-1-auth-email.md) | Авторизация и подтверждение e-mail. |
| [План Phase 2](plans/phase-2-cards-catalog.md) | Карточки, профили и каталог. |
| [План Phase 3](plans/phase-3-matching-notifications.md) | Подбор, мэтчи и уведомления. |
| [План Phase 4](plans/phase-4-chat.md) | Отдельный сервис чата. |
| [План Phase 5](plans/phase-5-integration-hardening.md) | Интеграционное усиление и релизная проверка. |
| [Отчёт 5/5](reports/sprint-5-5-group-documentation.md) | Состояние документации и честный перечень оставшихся доказательств. |
| [Отчёты Sprint 2–6](reports/README.md) | Навигация по подготовленным текстам Scrum и Sprint Review. |
| [План auth hardening](superpowers/plans/2026-11-20-auth-hardening.md) | Технический план усиления регистрации и входа. |
| [Mailpit](mailpit/README.md) | Локальная почта и чтение кодов подтверждения. |
| [API reference backend](../core-api/docs/api.md) | Пояснения и примеры запросов к FastAPI. |
| [Docker Compose](../deploy/docker-compose.yml) | Полный стенд Web, backend, чат, БД, Redis и Mailpit; пользовательский вход через порт 8080. |
| [Пример Compose env](../deploy/.env.example) | Переменные окружения без секретов. |
| [Dockerfile core-api](../core-api/Dockerfile) | Сборка API-контейнера. |
| [Dockerfile chat-service](../chat-service/Dockerfile) | Сборка контейнера чата. |
| [CI workflow](../.github/workflows/backend.yml) | Автоматическая проверка backend. |
| [Шаблон Pull Request](../.github/PULL_REQUEST_TEMPLATE.md) | Обязательные сведения и проверки PR. |
| [Шаблон задачи](../.github/ISSUE_TEMPLATE/task.md) | Цель, требование, зависимости и критерии приёмки. |

## Документы в Google Drive

Папка команды: [Matchmaker — хранилище документов](https://drive.google.com/drive/u/0/folders/1Amm7irYx93f7Hjw_lVNumPYQJOZDVs1Z).
В ней следует хранить исходные учебные документы и снимки реальной Jira-доски;
в репозитории не создаются поддельные скриншоты или копии, которые выдают себя
за оригиналы.

| Артефакт | Где искать в папке |
| --- | --- |
| Устав проекта | [01-Устав-проекта-Matchmaker.docx](https://docs.google.com/document/d/1nQa80UPpPZIjAwAEELJztO3UJILXOJ25/edit) |
| План управления коммуникациями | [03-План-управления-коммуникациями-Matchmaker.docx](https://docs.google.com/document/d/1p8yifZoJC6Nx8o1lFxvbGi6eR5J7rwxB/edit) |
| План управления рисками | [05-План-управления-рисками-Matchmaker.docx](https://docs.google.com/document/d/1B1S5YlzKuFQLyYCSiHbZpt3kl7PInQrd/edit) |
| Scrum-метрики команды | [Scrum-Metriсs.xlsx](https://docs.google.com/spreadsheets/d/1_-2CrVY3-gM2r8BUVNa-sjPrnUMgYJwS/edit) — заполнять только по фактическим Jira estimates/worklog. |
| Документы Sprint 5 | [Sprint-5-Reports-Matchmaker.docx](https://docs.google.com/document/d/1AcWp4Yf436zro-clVF7VoTklvCBXheJq/edit) и [папка Sprint 5](https://drive.google.com/drive/folders/1YhaZWA46bstsvgsuekBIMaJ_FQbEnN24). |
| Документы Sprint 6 | [Отчёты Sprint 5 и Sprint 6](https://docs.google.com/document/d/1QM_O9FEHWvckL9J0gmTmY-86z_9P0TskdxR67gYWRA8/edit) и [папка Sprint 6](https://drive.google.com/drive/folders/1DLXZ6rWwe2voNJr57pDtRPA0oDWURoZ). |
| Скриншоты Jira | Ищите исходные скриншоты внутри [папок спринтов](https://drive.google.com/drive/u/0/folders/1Amm7irYx93f7Hjw_lVNumPYQJOZDVs1Z); этот список не подтверждает наличие полного комплекта по каждой неделе. |

Ссылки проверены по текущему содержимому Drive. Наличие папки/документа не
означает, что файл уже содержит все требуемые отчёты или скриншоты Jira.

## Внешние ресурсы

- [React Web и iOS/KMP](https://github.com/BartashevichEgor/matchmaker-frontend)
- [Figma — Project Matchmaker](https://www.figma.com/design/PQ2HmEr99bpWbDCxgcnMbe/Project-Matchmaker?node-id=0-1)
- [Jira board](https://dreamteamproject.atlassian.net/jira/software/projects/SCRUM/boards/1)
