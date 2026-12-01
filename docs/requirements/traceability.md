# Матрица трассируемости требований

Статус относится к фактическому коду в проверенных репозиториях, а не только к
макету или карточке Jira. Web исходники находятся отдельно в
[`matchmaker-frontend`](https://github.com/BartashevichEgor/matchmaker-frontend).

| Требование | Реализация | Проверка | Статус / оговорка |
| --- | --- | --- | --- |
| US-01 Регистрация и вход | `core-api/app/api/auth.py`; `web/src/shared/lib/auth/api-auth-service.ts` | `core-api/tests/test_auth.py`; `web/src/pages/auth-pages.test.tsx` | Реализованы API и Web auth; email confirmation в API использует локальный outbox или SMTP. |
| US-02 Подтверждение e-mail и сессия | `core-api/app/api/auth.py`, `core-api/app/services/mail.py`; Web auth client | `core-api/tests/test_auth.py`; `web/src/pages/auth-pages.test.tsx` | API и формы регистрации/подтверждения/входа присутствуют; OAuth не заявлен. |
| US-03 Заполнение профиля и навыков | `core-api/app/api/profiles.py`, `core-api/app/api/catalogs.py` | `core-api/tests/test_cards.py`, `core-api/tests/test_onboarding.py` | Backend CRUD есть. Web профиль и форма редактирования пока хранят черновик в `localStorage`, не сохраняют его в API. |
| US-04 Карточка проекта и каталог | `core-api/app/api/projects.py`; `core-api/app/api/catalogs.py`; `web/src/pages/catalog/projects-api.ts` | `core-api/tests/test_cards.py`, `core-api/tests/test_onboarding.py`; `web/src/pages/catalog/CatalogPage.api.test.tsx` | Web загружает проекты из API и показывает loading/empty/error. Фильтры/специалисты ещё не полностью динамические. Seed-проекты создаются как draft и не видны в публичном каталоге. |
| US-05 Избранное | `core-api/app/api/favorites.py` | `core-api/tests/test_favorites.py` | Реализовано на backend; пользовательский Web поток нужно подтвердить отдельно. |
| US-06 Рекомендации, свайп и мэтч | `core-api/app/api/recommendations.py`, `core-api/app/api/swipes.py` | `core-api/tests/test_matching.py`, `core-api/tests/test_concurrency.py` | Backend считает рекомендации и сохраняет мэтчи с защитой от гонок; полный Web сценарий не подтверждён. |
| US-07 Уведомления | `core-api/app/api/notifications.py` | `core-api/tests/test_notifications.py` | Backend API есть; канал уведомлений ограничен текущими endpoint-ами. |
| US-08 Личные переписки | `chat-service/src/routes/conversations.ts`, `chat-service/src/ws.ts`, `core-api/app/api/swipes.py`; Web `pages/chat/ChatPage.tsx` | `chat-service/tests/messages.test.ts`, `chat-service/tests/ws.test.ts`, `chat-service/tests/e2e.test.ts` | Backend chat-service и WebSocket-страница существуют. Web `.env.example` указывает `ws://127.0.0.1:8010/ws`, а backend Compose по умолчанию слушает `ws://127.0.0.1:3000/chat/ws`; адреса нужно согласовать до E2E-приёмки. PostgreSQL-интеграционные тесты чата могут пропускаться без тестовой БД. |
| US-09 Аватар | Сейчас только поле `avatar_url` в ответах профиля; upload endpoint отсутствует | Нет теста upload/download | Не реализовано на backend; Web показывает инициалы. |
| NFR-01 Авторизация и ограничение доступа | `core-api/app/core/security.py`, `core-api/app/api/deps.py`, `chat-service/src/backend-client.ts` | `core-api/tests/test_auth.py`, `chat-service/tests/backend-client.test.ts` | Bearer JWT и проверка доступа к беседе реализованы; требуется E2E-проверка клиент–сервер на Compose. |
| NFR-02 Валидация и безопасные ошибки | `core-api/app/main.py`, Pydantic-схемы и error handlers | `core-api/tests/`; `chat-service/tests/` | Backend форматирует ошибки и санитизирует сообщения; спецификацию OpenAPI следует держать синхронной. |
| NFR-03 Готовность зависимостей | `core-api/app/api/health.py`, `chat-service/src/server.ts` | `core-api/tests/test_config.py`, `chat-service/tests/health.test.ts` | Есть health endpoints с проверкой БД; проверка Docker Compose зависит от наличия Docker Desktop. |
| NFR-04 Воспроизводимая схема БД | `core-api/migrations/`, `chat-service/src/migrations/` | `core-api/tests/test_migrations.py`, `chat-service/tests/migrations.test.ts` | Миграции двух сервисов разделены; PostgreSQL smoke-test обязателен перед релизом. |

Идентификаторы US — рабочая карта требований проекта; при изменении Jira/TЗ
обновляйте ссылки и критерии приёмки. Не помечайте интеграцию как Done по
наличию страницы или API по отдельности: нужен проверенный пользовательский
сценарий и тест.
