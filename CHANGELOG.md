# Журнал изменений

Формат основан на Keep a Changelog. Версии учебного MVP не являются production-релизами.

## [Unreleased] — подготовка v0.6.0

### Planned
- Upload аватара пользователя (не реализован на backend).
- Интеграция web-клиента с каталогом, профилем и chat-service; проверка на второй машине.

## [0.4.0] — Sprint 5–6 (изменения кода; GitHub release не подтверждён)

### Added
- Отдельный HTTP/WebSocket chat-service с сохранением приватных сообщений и проверкой доступа через core API.
- Health endpoint и миграция отдельной PostgreSQL-базы чата.
- План рисков и Docs-as-Code структура.

### Changed
- Единый монорепозиторный запуск и документация API/деплоя.

### Documentation
- Обновлены документация проекта и план версии 0.2.0; описанные изменения не
  меняют статус незавершённых функций.

## [0.2.0] — Выпущен 04.12.2026

### Added
- Регистрация, подтверждение e-mail, JWT-сессия, Swagger, миграции и backend-тесты.
- Единый Docker Compose стенд Web, core API, chat-service, PostgreSQL, Redis и Mailpit.
- Same-origin проксирование API и WebSocket, проверка готовности `/api/health` и страница статуса.
- Публикация Docker-образов `matchmaker-backend-api`, `matchmaker-backend-chat` и `matchmaker-frontend-web` с тегом `v0.2.0`.

GitHub Releases: [backend](https://github.com/BartashevichEgor/matchmaker-backend/releases/tag/v0.2.0), [frontend](https://github.com/BartashevichEgor/matchmaker-frontend/releases/tag/v0.2.0).
