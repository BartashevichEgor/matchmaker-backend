# Развёртывание Matchmaker

## 1. Системные требования

Для ручного запуска FastAPI нужен Python 3.13 или новее, Web — Node.js 20 или
новее, chat-service — Node.js 24 или новее. Единый Docker запуск требует Docker
Desktop/Engine и Docker Compose v2.20+ (директива `include`). Web/iOS/KMP остаются
в отдельном репозитории; для Compose Web репозиторий должен быть клонирован
рядом с backend, см. раздел 2.

## 2. Структура репозиториев

```text
C:\ФПМИ\ТП\matchmaker-backend-new\
  core-api\       FastAPI, SQLAlchemy, Alembic и тесты
  chat-service\   Node.js/Fastify, WebSocket и отдельная база переписок
  deploy\         Compose и пример конфигурации контейнеров
  api\            экспортированная OpenAPI-схема
  docs\           архитектура, база, запуск и отчёты

C:\ФПМИ\ТП\matchmaker-frontend\
  web\            React + TypeScript + Vite
  ios\            Kotlin Multiplatform / Compose Multiplatform
```

Для Compose оба репозитория должны располагаться как соседние каталоги под одной
родительской директорией. По умолчанию сборка ожидает frontend в
`../../matchmaker-frontend` относительно `deploy/docker-compose.yml`. Если путь
другой, задайте `FRONTEND_CONTEXT` абсолютным путём в backend `.env`.

Общая проектная документация находится в `matchmaker-backend-new/docs/`.
Frontend README должен ссылаться на
[документацию backend](https://github.com/BartashevichEgor/matchmaker-backend/tree/main/docs).

## 3. Переменные окружения

Compose-файл: `deploy/docker-compose.yml`. Пример: `deploy/.env.example`.
Скопируйте пример в `.env` в корне backend-репозитория и замените оба пароля и
JWT-secret локальными значениями. `.env` не коммитится.

| Переменная | Используется | Назначение и пример |
| --- | --- | --- |
| `ENVIRONMENT` | core-api | `local` или `production`; Compose использует `local`. |
| `POSTGRES_DB` | PostgreSQL/core-api | База API, обычно `matchmaker`. |
| `POSTGRES_USER` | PostgreSQL/core-api | Пользователь API, обычно `matchmaker`. |
| `POSTGRES_PASSWORD` | PostgreSQL/core-api | Случайный пароль; заменить пример. |
| `JWT_SECRET` | core-api | Случайный секрет не короче 32 символов. |
| `JWT_ISSUER` | core-api | Издатель JWT; локальное значение `matchmaker`. |
| `ACCESS_MINUTES` | core-api | Время жизни access token; по умолчанию 15 минут. |
| `REFRESH_DAYS` | core-api | Время жизни refresh session; по умолчанию 7 дней. |
| `MAX_REQUEST_BODY_BYTES` | core-api | Лимит тела HTTP-запроса; по умолчанию 2000000 байт. |
| `REDIS_URL` | core-api | Redis для общих лимитов, в Compose `redis://redis:6379/0`. |
| `CORS_ORIGINS` | core-api | JSON-массив разрешённых origin; Compose разрешает `localhost:8080` для Docker и `localhost:5173` для локального Vite. |
| `MAIL_MODE` | core-api | `smtp` для Compose, `outbox` для локального режима. |
| `MAIL_SERVER` | core-api | SMTP-хост; в Compose `mailpit`. |
| `MAIL_PORT` | core-api | SMTP-порт; в Compose 1025. |
| `MAIL_FROM` | core-api | Адрес отправителя, например `noreply@example.com`. |
| `MAIL_USERNAME` | core-api | SMTP-пользователь; пустой для локального Mailpit. |
| `MAIL_PASSWORD` | core-api | SMTP-пароль; секрет, пустой для локального Mailpit. |
| `MAIL_USE_CREDENTIALS` | core-api | Использовать SMTP credentials; Compose `false`. |
| `MAIL_STARTTLS` | core-api | STARTTLS; локальный Mailpit `false`. |
| `MAIL_SSL_TLS` | core-api | TLS сразу при подключении; локальный Mailpit `false`. |
| `OUTBOX_DIR` | core-api | Каталог локальных писем; по умолчанию `core-api/.local/outbox`. |
| `WEB_BASE_URL` | core-api | Адрес web-клиента для ссылок в письме; Compose по умолчанию `http://localhost:8080`. |
| `REFRESH_COOKIE_NAME` | core-api | Имя refresh-cookie; по умолчанию `matchmaker_refresh`. |
| `REFRESH_COOKIE_SECURE` | core-api | В production включить `true` вместе с HTTPS. |
| `REFRESH_COOKIE_SAMESITE` | core-api | `lax`, `strict` или `none`; для `none` требуется secure cookie. |
| `CHAT_POSTGRES_DB` | PostgreSQL/chat-service | Отдельная база переписок, обычно `matchmaker_chat`. |
| `CHAT_POSTGRES_USER` | PostgreSQL/chat-service | Пользователь базы чата. |
| `CHAT_POSTGRES_PASSWORD` | PostgreSQL/chat-service | Случайный пароль; заменить пример. |
| `CHAT_PORT` | chat-service | Порт HTTP/WebSocket сервиса; по умолчанию 3000. |
| `CHAT_DATABASE_URL` | chat-service | PostgreSQL DSN; в Compose собирается из CHAT_POSTGRES_* и имени `chat-db`. |
| `MATCHMAKER_API_URL` | chat-service | Базовый URL core-api; в Compose `http://backend:8000`. |
| `CHAT_ALLOWED_ORIGINS` | chat-service | Origin web-клиента через запятую; Compose разрешает `localhost:8080` и локальный Vite. |
| `CHAT_INTERNAL_TIMEOUT_MS` | chat-service | Тайм-аут проверки доступа в core-api; по умолчанию 3000 мс. |

Для локального Vite используются `VITE_API_BASE_URL` и `VITE_CHAT_WS_URL` в
frontend `web/.env`; по умолчанию API — `http://127.0.0.1:8000/api/v1`, а Vite
проксирует `/api` и `/chat` на backend и chat-service. В Docker браузер использует
относительный REST `/api/v1` и WebSocket `/chat/ws` через один origin.

## 4. Запуск, проверка и остановка

### Локальный API и React Web

Из корня backend-репозитория:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r core-api/requirements-dev.txt
Copy-Item core-api/.env.example core-api/.env
# В core-api/.env задайте JWT_SECRET (не менее 32 символов).
Set-Location core-api
..\.venv\Scripts\python.exe -m app.cli bootstrap
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Отдельное окно PowerShell:

```powershell
Set-Location 'C:\ФПМИ\ТП\matchmaker-frontend\web'
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm ci
npm run dev -- --host 127.0.0.1
```

Сценарий подтверждения e-mail при `MAIL_MODE=outbox`: открыть файл в
`core-api/.local/outbox/` и ввести код на экране подтверждения. Этот локальный
вариант запускает API и Web; для PostgreSQL и chat-service используйте Compose.
Остановить процессы — `Ctrl+C` в каждом окне.

### Полный стенд Docker Compose: Web, backend и chat-service

Из корня backend-репозитория:

```powershell
Copy-Item deploy/.env.example .env
# Отредактировать .env: задать POSTGRES_PASSWORD, CHAT_POSTGRES_PASSWORD и JWT_SECRET.
docker compose --env-file .env -f deploy/docker-compose.yml config
docker compose --env-file .env -f deploy/docker-compose.yml up --build -d --wait
docker compose --env-file .env -f deploy/docker-compose.yml ps
Invoke-WebRequest http://127.0.0.1:8080
Invoke-WebRequest http://127.0.0.1:8080/api/health
Invoke-WebRequest http://127.0.0.1:8080/health-check.html
```

Web, API и чат доступны через `http://127.0.0.1:8080`; Swagger UI —
`http://127.0.0.1:8080/docs`; Mailpit UI — `http://127.0.0.1:8080/mailpit/`.
Только frontend публикует порт хоста; backend, chat-service, БД, Redis и Mailpit
доступны внутри Compose-сети. `GET /api/health` возвращает 200 при готовности и
503 при недоступной обязательной зависимости. Статическая страница
`/health-check.html` показывает этот статус в браузере.

Корневой `docker-compose.yml` — совместимая точка входа, включающая канонический
`deploy/docker-compose.yml`; не поддерживайте две независимые конфигурации.
Старый Compose использовал PostgreSQL 16 и volumes `postgres_data`/`chat_data`,
новый использует PostgreSQL 17 и `db-data`/`chat-db-data`. Старые volumes
сохраняются и не удаляются, но новый запуск создаёт отдельные хранилища и не
импортирует данные автоматически. Если в прежнем стенде есть важные данные,
сделайте `pg_dump` и проверьте восстановление в PostgreSQL 17 до переключения.
Автоматическая миграция/перенос существующей базы этим заданием не проверялась.

Остановка без удаления данных:

```powershell
docker compose --env-file .env -f deploy/docker-compose.yml down
```

`down -v` удаляет тома PostgreSQL и Mailpit вместе с данными; используйте её
только если данные больше не нужны.

### Локальный запуск chat-service

Chat-service требует доступную PostgreSQL-базу и core-api. Установите
`CHAT_DATABASE_URL` (URL PostgreSQL), `MATCHMAKER_API_URL=http://127.0.0.1:8000`
и `CHAT_ALLOWED_ORIGINS`; затем из `chat-service/` выполните:

```powershell
npm ci
npm run build
npm start
```

Сервис выполняет миграцию своей базы при старте. В текущем Compose проще
запускать его вместе с зависимостями.

## 5. Сервисы и порты

| Сервис | Адрес/порт хоста | Назначение |
| --- | --- | --- |
| Единый Docker вход | `127.0.0.1:8080` | Web, REST `/api`, WebSocket `/chat`, health, Swagger и Mailpit UI. |
| React Web (локальный Vite) | `127.0.0.1:5173` | Отдельный dev-сервер; Compose не требуется для этой строки. |
| core-api / chat-service / Mailpit / БД / Redis | Только Compose-сеть | Не публикуются на хост в полном Docker стенде. |
| PostgreSQL для API | только сеть Compose, 5432 | Пользователи, карточки, мэтчи и сессии. |
| PostgreSQL для чата | только сеть Compose, 5432 | Сообщения и состояние переписок. |
| Redis | только сеть Compose, 6379 | Общие rate limits. |
| SMTP Mailpit | только сеть Compose, 1025 | Локальная отправка e-mail. |

Размеры образов после локальной сборки Compose (04.12.2026; вывод `docker images`):

| Compose-сервис | Размер |
| --- | ---: |
| `backend` | 372 MB |
| `chat-service` | 274 MB |
| `frontend` | 74.2 MB |

Это размеры локальных образов на указанную дату по `docker images`; имена тегов
зависят от имени Compose-проекта. Размер загруженного в registry образа может
отличаться.

`/api/health` выполняет проверки зависимостей, включая `SELECT 1` через
настроенную БД; `200` означает готовность, `503` — недоступную обязательную
зависимость. `/health` остаётся внутренней проверкой готовности core-api.

## 6. Запуск опубликованной версии

Релиз `v0.2.0` опубликован 04.12.2026 в обоих репозиториях. Тег прошёл CI;
образы backend API, chat-service и frontend скачаны из GHCR и проверены запуском
Compose: сервисы стали `healthy`, `/` и `/health-check.html` вернули HTTP 200,
а `/api/health` вернул `UP`. Ссылки: [backend GitHub Release](https://github.com/BartashevichEgor/matchmaker-backend/releases/tag/v0.2.0),
[frontend GitHub Release](https://github.com/BartashevichEgor/matchmaker-frontend/releases/tag/v0.2.0).

Для демонстрации используйте один и тот же тег в обоих репозиториях:

```powershell
Set-Location 'C:\ФПМИ\ТП\matchmaker-backend-new'
git fetch --tags
git checkout v0.2.0
```

Переключите frontend на тот же тег:

```powershell
Set-Location 'C:\ФПМИ\ТП\matchmaker-frontend'
git fetch --tags
git checkout v0.2.0
```

Checkout переводит Git в detached HEAD; не создавайте коммиты в этой позиции.
Для разработки от версии создайте отдельную `fix/...` ветку от release-ветки,
если она существует.
Контейнеры собираются из checkout:

```powershell
docker compose --env-file .env -f deploy/docker-compose.yml up --build -d --wait
```

Для запуска уже опубликованных образов вернитесь в backend и выберите тот же
номер версии. Публичный запуск требует, чтобы владельцы пакетов разрешили
анонимное чтение образов:

```powershell
Set-Location 'C:\ФПМИ\ТП\matchmaker-backend-new'
$env:RELEASE_VERSION = 'v0.2.0'
docker compose --env-file .env -f deploy/docker-compose.yml pull
docker compose --env-file .env -f deploy/docker-compose.yml up --no-build -d --wait
```

Без `RELEASE_VERSION` команда локальной разработки выше собирает образы из
текущего checkout.

## 7. Частые проблемы

| Симптом | Причина | Что проверить |
| --- | --- | --- |
| `/health` возвращает `503` | Недоступна БД, Redis или SMTP. | `docker compose ps`, `docker compose logs backend db redis mailpit`; проверьте env и healthcheck. |
| `Connection refused` к БД внутри контейнера | Использован `localhost` вместо имени сервиса. | В Compose API использует `db`, chat-service — `chat-db`. |
| Не открывается письмо | Mailpit не запущен или API настроен на SMTP не к `mailpit`. | Проверьте `MAIL_MODE=smtp`, `MAIL_SERVER=mailpit`, порт 1025 и UI на 8025. |
| Web сообщает CORS | Origin отсутствует в разрешённых списках. | Проверьте `CORS_ORIGINS`, `CHAT_ALLOWED_ORIGINS`, затем перезапустите сервисы. |
| Проектный каталог пуст | Карточки не опубликованы либо БД не заполнена. | Проверьте `visibility=published`, запуск `app.cli seed` и авторизацию запроса. |
| Чат не запускается | Нет chat-db или недоступен core-api. | Проверьте `CHAT_DATABASE_URL`, `MATCHMAKER_API_URL`, chat-db и логи. |
| Непонятно, какой Compose env загружен | Compose не читает `deploy/.env.example` автоматически. | Копируйте его в корневой `.env` и передавайте `--env-file .env`. |
| После `down -v` пропали данные | Команда удалила именованные тома. | Для обычной остановки используйте `down` без `-v`. |
