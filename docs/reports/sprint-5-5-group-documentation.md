# Отчёт 5/5 — структура репозитория и документация проекта

Срез подготовлен 1 декабря 2026 года по текущему содержимому backend-репозитория.
Спринт 5 проходил 26 октября — 8 ноября 2026 года. Документ описывает найденные
артефакты и состояние репозитория на дату проверки; он не заменяет историю Jira,
скриншоты доски, подтверждение преподавателю в Google Drive или командную
проверку.

## Результат по требованиям

| Требование | Артефакт | Статус на дату проверки |
| --- | --- | --- |
| Понятный README: назначение, быстрый запуск, навигация | [`README.md`](../../README.md) | Готов: описаны FastAPI/chat-service и отдельный frontend-репозиторий. |
| Правила работы команды | [`CONTRIBUTING.md`](../../CONTRIBUTING.md) | Готов как командное соглашение; Jira-статусы и фактические worklog всё ещё должны обновляться командой. |
| Структура репозитория и документация | [`docs/README.md`](../README.md) | Готова навигация по артефактам backend и внешнему frontend. |
| Контракт REST API | [`api/openapi.yaml`](../../api/openapi.yaml) | Экспортирован из FastAPI; YAML валиден, 53 маршрута, включая `POST /matches/{match_id}/chat-send-access`, добавлены DTO и примеры ошибок/запросов. |
| Архитектурные решения | [`ADR-0001`](../adr/ADR-0001-technology-stack.md), [`ADR-0002`](../adr/ADR-0002-modular-monolith.md) | Содержат стек и сравнение вариантов, включая отказоустойчивость и последствия выбора. |
| C4 уровни 1 и 2 | [`C4 source и SVG`](../c4/) | Исходники и переносимые SVG показывают текущие границы и незавершённые связи клиентов. |
| Схема базы данных | [`database.md`](../database.md), [`ERD source`](../uml/schema.puml), [`ERD SVG`](../uml/schema.svg) | SVG строится по SQLAlchemy metadata и миграции chat-service; базы показаны отдельно. |
| Развёртывание | [`deployment.md`](../deployment.md), [`Docker Compose`](../../deploy/docker-compose.yml) | Инструкции и Compose обновлены; Docker CLI в среде проверки отсутствует, поэтому сборка контейнеров не подтверждена. |
| Трассировка требований | [`traceability.md`](../requirements/traceability.md) | Указывает реальные модули/проверки и незавершённые интеграции. |
| Изменения и план релизов | [`CHANGELOG`](../../CHANGELOG.md), [`release plan`](../release-plan.md) | Содержат факт отдельно от плана; версии в таблице не означают, что опубликованы GitHub-релизы. |

## Фактическая структура репозиториев

```text
matchmaker-backend-new/       # backend-репозиторий
├── core-api/                 # FastAPI, SQLAlchemy, Alembic, тесты
├── chat-service/             # Node.js/Fastify, HTTP/WebSocket и своя БД
├── deploy/                   # Docker Compose и пример env
├── api/                      # версия OpenAPI в YAML
└── docs/                     # ADR, C4, ERD, планы, отчёты

matchmaker-frontend/          # отдельный GitHub-репозиторий
├── web/                      # React + TypeScript + Vite
└── ios/                      # Kotlin Multiplatform / Compose
```

Web и мобильный код не выдаются за часть backend-репозитория. В текущем Web
подключены auth и GET каталога проектов; профиль сохраняется как локальный
черновик. Страница/клиент чата присутствуют, но `VITE_CHAT_WS_URL` в frontend
указывает на другой host/route, чем Compose chat-service, поэтому чат ещё не
подтверждён end-to-end. Chat-service имеет собственные HTTP/WebSocket-маршруты,
миграцию PostgreSQL и тесты. Загрузка аватара backend не реализована.

## Проверки и ограничения доказательств

В рамках подготовки этой версии: backend — 66 passed, 4 skipped; chat-service —
24 passed, 6 skipped; YAML OpenAPI и Compose читаются парсером, OpenAPI содержит
53 маршрута. Ruff для двух экспортных скриптов прошёл. React- и iOS-код не
менялись в документационных PR; frontend PR меняет только ссылку в README.
Android/iOS сборка, реальный `docker compose config/up` и сетевой запуск на
второй машине не подтверждены: Docker CLI отсутствует в среде проверки.

Для сдачи отдельно приложить фактический скриншот Jira для нужного спринта и
недельных Scrum meeting-ов; заполнять story points, время план/факт и метрики
можно только по реальным карточкам и worklog. Скриншоты не создаются из макета.
Папка командных документов: [Google Drive — Matchmaker](https://drive.google.com/drive/u/0/folders/1Amm7irYx93f7Hjw_lVNumPYQJOZDVs1Z).

## Что завершить перед окончательной сдачей

| Действие | Ответственный | Срок-ориентир |
| --- | --- | --- |
| Исправить `VITE_CHAT_WS_URL` на URL/route запущенного chat-service и провести браузерный тест с двумя участниками | Рома + Егор | 2 декабря 2026 года |
| Запустить `docker compose config/up`, проверить три health URL и регистрацию на чистом PostgreSQL | Егор | 3 декабря 2026 года или до первой проверки на компьютере с Docker |
| Получить ревью и merge обоих документационных PR | Рома или Алина как reviewer | до 3 декабря 2026 года |
| Приложить оригинальные недельные скриншоты Jira и сверить метрики с реальными SP/worklog | Team Lead | перед загрузкой в Moodle; точный срок Moodle в материалах не указан |

## Текст ответа для Moodle

> Групповой отчёт 5/5: в backend-репозитории оформлена документация проекта в
> формате Docs as Code. Она включает краткий README и инструкцию запуска,
> CONTRIBUTING, OpenAPI-контракт, ADR по стеку и архитектуре, C4 и схему данных,
> инструкции Docker Compose, трассировку требований и план релизов. Web/iOS
> находятся в отдельном frontend-репозитории. Статус каждого артефакта и
> ограничения проверки перечислены в приложенном отчёте. Jira-скриншоты и
> командные метрики необходимо приложить из реальной доски.

Ссылки на исходники: [backend](https://github.com/BartashevichEgor/matchmaker-backend),
[frontend](https://github.com/BartashevichEgor/matchmaker-frontend),
[папка документации команды в Drive](https://drive.google.com/drive/u/0/folders/1Amm7irYx93f7Hjw_lVNumPYQJOZDVs1Z).
