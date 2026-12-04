# Отчёт 5/5 — структура репозитория и документация проекта

Срез обновлён 4 декабря 2026 года. Спринт 5 проходил 26 октября — 8 ноября
2026 года; этот документ описывает состояние артефактов сейчас и не меняет
историю спринта. Отчёт не заменяет Jira history/worklog, реальные скриншоты
доски, подтверждение преподавателю в Google Drive или командную проверку.

## Результат по заданиям

| Область | Артефакт | Результат и ограничение доказательств |
| --- | --- | --- |
| README и навигация | [`README.md`](../../README.md), [`docs/README.md`](../README.md) | Описаны два отдельных репозитория и единая точка запуска Docker; запуск образов проверен только частично без Docker Engine. |
| Правила команды | [`CONTRIBUTING.md`](../../CONTRIBUTING.md) | Описаны PR/review, RC, GitHub Releases, перенос hotfix и рекомендуемая branch protection. Настройки защиты GitHub отдельно не подтверждены. |
| REST API | [`api/openapi.yaml`](../../api/openapi.yaml) | Схема экспортируется из FastAPI; `/api/health` включён. YAML разобран парсером; число путей зависит от runtime экспорта. |
| Архитектура и база | [`ADR`](../adr/), [`C4`](../c4/), [`database.md`](../database.md) | Документы и исходники диаграмм находятся в backend-репозитории; внешняя публикация SVG/рендеров отдельно не перепроверялась в этом срезе. |
| Docker и клиент-сервер | [`deployment.md`](../deployment.md), [`deploy/docker-compose.yml`](../../deploy/docker-compose.yml), frontend Dockerfile/nginx | Compose собирает frontend из соседнего frontend-репозитория; наружу опубликован пользовательский вход `8080`, `/api/health` и страница статуса. Docker Compose build/up не выполнен в среде проверки. |
| Трассируемость | [`traceability.md`](../requirements/traceability.md) | Связаны фактические исходники и тесты; формальные BR/US/UC/FR/TC и Jira keys не выдуманы, поскольку приложенное ТЗ — незаполненный шаблон. Полнота матрицы пока не может быть подтверждена. |
| Релизы и изменения | [`release-plan.md`](../release-plan.md), [`CHANGELOG.md`](../../CHANGELOG.md) | Добавлены даты исходного графика, критерии freeze/RC/релиза, сценарии отказа и сроки решений. История CHANGELOG остаётся фактической; план не доказывает выпуск. |

## Исправления по результатам проверки отчёта

1. Добавлена сборка Web-контейнера, same-origin прокси для REST и WebSocket,
   `GET /api/health` и страница проверки состояния. Изменения разделены между
   backend PR #8 и frontend веткой, потому что репозитории независимы.
2. Корневой Compose включает `deploy/docker-compose.yml`, чтобы не содержать
   вторую независимую конфигурацию. Старые PostgreSQL 16 volumes не удаляются и
   не мигрируются автоматически; для существующих данных документирован backup
   и перенос в PostgreSQL 17.
3. `/api/health` больше не исключён из OpenAPI; YAML перегенерирован из runtime.
4. Матрица отличает классы NFR из шаблона ТЗ от конкретных измеримых критериев и
   явно оставляет неподтверждённые связи как пробелы.
5. План релизов дополнен датами freeze/release, criteria, RC, Jira scope
   placeholder-правилом и DEC-владельцами/сроками. Просроченные даты отмечены.
6. CONTRIBUTING описывает review, branch protection как требование процесса,
   GitHub Releases в обоих репозиториях и перенос исправлений; фактические
   настройки GitHub не заявлены без проверки.
7. Дата среза и статусы отчёта обновлены на 4 декабря; плановые даты не выдаются
   за состоявшиеся релизы, E2E или внешнее подтверждение.

## Проверки этого среза

- Frontend: Vitest — 54 passed; production `npm run build` прошёл.
- Backend: pytest — 66 passed, 4 skipped; Ruff check прошёл.
- OpenAPI экспортирован; YAML валиден, `GET /api/health` присутствует.
- `docker compose config --quiet` прошёл; все backend/chat/frontend образы
  собраны; `docker compose up --build -d --wait` дождался health всех сервисов.
  Через `http://127.0.0.1:8080` получены успешные ответы Web и `/api/health`,
  а `/health-check.html` отдал HTTP 200. Полный пользовательский браузерный
  сценарий регистрации и переписки отдельно не проходил.
- Автоматическая миграция прежних PostgreSQL volumes и публикация образов в
  registry не проверялись.
- Наличие RC/tags/GitHub Releases, GitHub branch protection, merge и Jira
  screenshots должно подтверждаться ссылками на внешние фактические артефакты.

## Что ещё требуется для сдачи

Заполнить и согласовать ТЗ; добавить утверждённые Jira issue keys, критерии и
тестовые результаты в матрицу; приложить реальные скриншоты Jira и worklog.
Перед заявлением о готовности релиза выполнить Docker Compose smoke/E2E, решить
просроченные DEC-02–04 и сверить branch protection в GitHub Settings.

## Текст ответа для Moodle

> Документация Matchmaker оформлена в backend-репозитории в формате Docs as
> Code; Web и iOS/KMP находятся в отдельном frontend-репозитории. Обновлены
> Docker-связка клиента и сервера, OpenAPI, матрица трассируемости, правила
> релизов и отчёт состояния. В отчёте отделены проверенные исходники/тесты от
> пунктов, которые требуют заполнения ТЗ, Jira доказательств и запуска Docker.
> Командные скриншоты и worklog приложены отдельно из реальной доски.

Ссылки на репозитории: [backend](https://github.com/BartashevichEgor/matchmaker-backend),
[frontend](https://github.com/BartashevichEgor/matchmaker-frontend),
[папка документации команды в Drive](https://drive.google.com/drive/u/0/folders/1Amm7irYx93f7Hjw_lVNumPYQJOZDVs1Z).
