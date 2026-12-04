# Матрица трассируемости

## Источники и ограничения

Приложенный файл `08-Техническое-задание.md` — незаполненный шаблон: в нём нет
утверждённых BR, US, UC, FR, критериев приёмки или TC. Поэтому таблица ниже
сопоставляет проверяемые функции с кодом и тестами, но не выдаёт рабочие номера
US за утверждённую трассировку. Формальные ID и ссылки на задачи Jira нужно
добавить после заполнения и согласования ТЗ. До этого неизвестные связи имеют
статус **не определено**, а не «выполнено».

## Сквозные связи, проверяемые по текущим исходникам

| Функция (рабочее имя) | API / клиент | Проверка в репозитории | Результат по исходникам |
| --- | --- | --- | --- |
| Регистрация и вход | `core-api/app/api/auth.py`; Web `web/src/shared/lib/auth/` | `core-api/tests/test_auth.py`; Web `web/src/pages/auth-pages.test.tsx` | API и Web auth реализованы; сквозной сценарий зависит от окружения почты. |
| Профиль и навыки | `core-api/app/api/profiles.py`, `core-api/app/api/catalogs.py` | `core-api/tests/test_cards.py`, `core-api/tests/test_onboarding.py` | Backend CRUD есть; Web-профиль хранит черновик в `localStorage`, сохранение в API не подтверждено. |
| Каталог проектов | `core-api/app/api/projects.py`; Web `web/src/pages/catalog/` | `core-api/tests/test_cards.py`; Web `web/src/pages/catalog/CatalogPage.api.test.tsx` | Web читает каталог; фильтры и отображение специалистов не полностью динамические. |
| Избранное | `core-api/app/api/favorites.py` | `core-api/tests/test_favorites.py` | Backend API и тесты есть; клиентский поток отдельно не подтверждён. |
| Рекомендации, свайп и мэтч | `core-api/app/api/recommendations.py`, `core-api/app/api/swipes.py` | `core-api/tests/test_matching.py`, `core-api/tests/test_concurrency.py` | Backend логика и конкурентные проверки есть; полный клиентский путь не подтверждён. |
| Уведомления | `core-api/app/api/notifications.py` | `core-api/tests/test_notifications.py` | Backend endpoint-ы есть; клиентская доставка и каналы ограничены текущей реализацией. |
| Личные переписки | `chat-service/src/routes/conversations.ts`, `chat-service/src/ws.ts`; Web `web/src/pages/chat/` | `chat-service/tests/messages.test.ts`, `chat-service/tests/ws.test.ts`, `chat-service/tests/e2e.test.ts` | Backend проверяет доступ; WebSocket-контракт маршрутизируется через `/chat/ws`. Compose E2E требует запуска Docker. |
| Аватар | поле `avatar_url` профиля; upload endpoint отсутствует | Нет теста upload/download | Загрузка файла не реализована. |
| Health / готовность | `core-api/app/api/health.py`; Compose frontend proxy `/api/health` | `core-api/tests/test_config.py`; Compose `up --wait` и HTTP smoke на `/api/health` и `/health-check.html` | Все Compose health checks и HTTP smoke прошли; полный пользовательский auth/chat E2E отдельно не запускался. |

## Классы нефункциональных требований из шаблона ТЗ

В шаблоне заданы только классы NFR, без конкретных измеримых целей. Следующая
таблица фиксирует соответствующие доказательства и пробелы, но не является
подтверждением выполнения критерия без числового/проверяемого значения.

| ID из шаблона | Класс | Свидетельства в проекте | Что требуется для приёмки |
| --- | --- | --- | --- |
| NFR-01 | Производительность | Есть точечные индексы и тесты конкурентного matching | Зафиксировать нагрузку, p95/throughput и целевую среду; выполнить нагрузочный тест. |
| NFR-02 | Надёжность | Health endpoints, DB migrations, CI и тесты | Утвердить доступность, backup/recovery цели и проверить восстановление. |
| NFR-03 | Безопасность | JWT, проверки доступа, ограничения запросов, безопасные ошибки | Заполнить угрозы/критерии, проверить конфигурацию production и негативные сценарии. |
| NFR-04 | Совместимость | OpenAPI и отдельные Web/iOS репозитории | Указать поддерживаемые клиенты/версии и прогнать contract/integration tests. |
| NFR-05 | Сопровождаемость | ADR, разделение сервисов, lint/typecheck/test в CI | Установить обязательные quality gates и подтверждать их успешный запуск на PR. |
| NFR-06 | Расширяемость | Отдельные модули API и сервис чата | Зафиксировать ожидаемые точки расширения и критерии приёмки; сейчас они не заданы. |

## Недостающие звенья

После утверждения требований добавьте по каждой строке цепочку
`BR → US → UC → FR/NFR → Jira issue → PR/commit → TC → результат запуска`.
Ссылку на PR/commit и тестовый запуск указывайте по факту. Jira issue key
назначается через согласованную доску; он не выводится из названия файла или
порядкового номера в этом документе. До появления исходных ID нельзя достоверно
посчитать покрытие или заявить полную трассируемость.
