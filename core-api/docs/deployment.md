# Развёртывание Matchmaker

Локальный запуск и VPS — разные этапы. Публичный VPS не настроен: адрес сервера, SSH-доступ, домен и SMTP-учётные данные не предоставлены. Наличие Dockerfile не означает выполненный деплой.

## Подготовка сервера

На Linux-сервере нужны Docker Engine, Compose plugin, DNS-запись домена и HTTPS reverse proxy (например, Caddy). Скопируйте репозиторий и настройте корневой `.env`. Используйте отдельные случайные JWT_SECRET и POSTGRES_PASSWORD. Введите SMTP-настройки в окружение API и установите ENVIRONMENT=production, CORS_ORIGINS на точные адреса клиентов.

Compose в репозитории — демонстрационное окружение: Mailpit не отправляет внешние письма. Для VPS уберите Mailpit и направьте API на ваш SMTP. Порты PostgreSQL/Redis не публикуйте. Порт API остаётся привязан к loopback, reverse proxy публикует HTTPS. При нескольких API-процессах Redis должен быть общим. Миграции выполняет один процесс до запуска остальных реплик.

Для Uvicorn задайте `FORWARDED_ALLOW_IPS` в `.env` как список точных IP-адресов доверенных reverse proxy, разделённых запятыми. По умолчанию разрешены только `127.0.0.1,::1`; замените их адресом своего proxy. Не задавайте `*`: forwarded headers от любого другого клиента не должны менять IP, используемый лимитами.

## Последовательность

1. Получить исходники и заполнить переменные.
2. Запустить `docker compose up --build -d`.
3. Проверить `docker compose ps`, `/health` и доступность `/docs`.
4. Настроить HTTPS и точные `FORWARDED_ALLOW_IPS` для reverse proxy; не использовать `*`.
5. Пройти регистрацию с настоящей почтой и убедиться в приходе письма.
6. Проверить веб- и мобильный клиенты, CORS и запрет доступа к чужому match.
7. Настроить регулярный запуск `scripts/backup-db.sh` с защищённым `PGPASSFILE` и отдельным хранилищем дампов.
8. Периодически запускать `scripts/restore-check.sh` для проверки дампа в изолированном временном контейнере.
9. Передать комиссии URL и инструкцию демонстрации, не включающую административные секреты.

## Локальный чат

Скопируйте .env.example в корневой .env и задайте отдельный длинный случайный
CHAT_POSTGRES_PASSWORD. Для простого локального запуска используйте пароль из
букв и цифр: Compose подставляет его в URL отдельной базы чата. Чат слушает
127.0.0.1:${CHAT_PORT:-3000}; внутренний порт контейнера — 3000. Запуск и
остановка выполняются вместе с остальными сервисами через docker compose up -d
и docker compose down. База чата сохраняется отдельно в chat_data.
CHAT_ALLOWED_ORIGINS задаёт точные browser origins, которым разрешён REST и
WebSocket; оставьте только реальные origins вашего web клиента. Нативный
клиент может подключаться без Origin header.

Проверка: docker compose ps должен показывать chat-db и chat как healthy;
GET http://localhost:3000/health сообщает состояние базы и FastAPI. Не
публикуйте порт PostgreSQL и не используйте CHAT_POSTGRES_PASSWORD от основной
базы.

У этого проекта нет доступа к реальному VPS в текущей сессии. Фактическую публикацию и её проверку нельзя отметить завершёнными до выполнения этих действий.

## Изолированные PostgreSQL-проверки

Эти команды предназначены только для PowerShell 7 и локального Phase D. Они создают два временных контейнера PostgreSQL, привязанных только к loopback: `matchmaker-test-pg` на `127.0.0.1:55432` и `matchmaker-chat-test-pg` на `127.0.0.1:55433`. Используются отдельные базы `matchmaker_test_core`, `matchmaker_test_api` и `matchmaker_chat_test`. Обычные базы Docker Compose не затрагиваются.

Запускайте из корня репозитория backend. Если контейнер с одним из этих имён уже существует, остановитесь и разберитесь с ним вручную; не удаляйте чужой контейнер. Пароль генерируется только в текущей PowerShell-сессии, не выводите его и не сохраняйте в `.env` или репозитории:

```powershell
$testPassword = ('{0}{1}' -f [guid]::NewGuid().ToString('N'), [guid]::NewGuid().ToString('N'))
$env:POSTGRES_PASSWORD = $testPassword
$existingContainers = docker ps -a --format '{{.Names}}'
if ($existingContainers -contains 'matchmaker-test-pg' -or $existingContainers -contains 'matchmaker-chat-test-pg') {
  throw 'A named test container already exists; inspect it before proceeding.'
}

docker run --detach --rm --name matchmaker-test-pg --publish 127.0.0.1:55432:5432 --env POSTGRES_PASSWORD --health-cmd "pg_isready -U postgres" --health-interval 1s --health-timeout 3s --health-retries 30 postgres:16
docker run --detach --rm --name matchmaker-chat-test-pg --publish 127.0.0.1:55433:5432 --env POSTGRES_PASSWORD --health-cmd "pg_isready -U postgres" --health-interval 1s --health-timeout 3s --health-retries 30 postgres:16

foreach ($name in 'matchmaker-test-pg', 'matchmaker-chat-test-pg') {
  $deadline = (Get-Date).AddMinutes(1)
  do {
    $health = docker inspect --format '{{.State.Health.Status}}' $name
    if ($health -eq 'healthy') { break }
    Start-Sleep -Seconds 1
  } while ((Get-Date) -lt $deadline)
  if ($health -ne 'healthy') { throw "Temporary PostgreSQL container did not become healthy: $name" }
}

docker exec matchmaker-test-pg psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE matchmaker_test_core"
docker exec matchmaker-test-pg psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE matchmaker_test_api"
docker exec matchmaker-chat-test-pg psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE matchmaker_chat_test"

$urlPassword = [uri]::EscapeDataString($testPassword)
$env:MATCHMAKER_TEST_DATABASE_URL = "postgresql+psycopg://postgres:$urlPassword@127.0.0.1:55432/matchmaker_test_core"
$env:MATCHMAKER_API_DATABASE_URL = "postgresql+psycopg://postgres:$urlPassword@127.0.0.1:55432/matchmaker_test_api"
$env:CHAT_TEST_DATABASE_URL = "postgresql://postgres:$urlPassword@127.0.0.1:55433/matchmaker_chat_test"
$env:PYTHON = (Resolve-Path '.\.venv\Scripts\python.exe').Path
```

From the backend repository root, run the complete core suite; the four PostgreSQL row-lock tests are skipped if the suite falls back to SQLite:

```powershell
.\.venv\Scripts\pytest.exe core-api -q
```

Then run the chat repository tests with the same PowerShell session and variables:

```powershell
Set-Location chat-service
npm test
npm run typecheck
npm run build
Set-Location ..
```

Without `CHAT_TEST_DATABASE_URL`, chat persistence, unread-state and migration tests are intentionally skipped. The matching-to-chat E2E test is intentionally skipped unless both `CHAT_TEST_DATABASE_URL` and `MATCHMAKER_API_DATABASE_URL` point to the isolated databases above. Chat tests truncate only `matchmaker_chat_test`; core tests truncate only `matchmaker_test_core` or a UUID-named database created by `scripts.test_postgres.py` (`matchmaker_test_<32 lowercase hex>`). Every destructive test URL must use a loopback PostgreSQL host; alternate `host`, `hostaddr` and `service` query parameters are rejected. An unset `MATCHMAKER_TEST_DATABASE_URL` uses a temporary SQLite file. Guards run before migrations or truncation. Never point these variables at normal Compose databases or production.

The matching-to-chat E2E test accepts only the exact API database name `matchmaker_test_api`; it applies Alembic migrations and the standard seed to that database before starting the test API. Its outbox is created under the operating-system temporary directory and removed by the test.

After all acceptance checks, stop only the two temporary containers. `--rm` removes each container after it stops; the named test databases live only inside those temporary containers:

```powershell
docker stop matchmaker-test-pg matchmaker-chat-test-pg
Remove-Item Env:POSTGRES_PASSWORD, Env:MATCHMAKER_TEST_DATABASE_URL, Env:MATCHMAKER_API_DATABASE_URL, Env:CHAT_TEST_DATABASE_URL, Env:PYTHON -ErrorAction SilentlyContinue
Remove-Variable testPassword, urlPassword -ErrorAction SilentlyContinue
```

### Phase D verification record — 3 December 2026

- `.venv/Scripts/pytest.exe core-api -q`: 78 passed against `matchmaker_test_core`; the four PostgreSQL row-lock tests also passed explicitly (4 passed, 0 skipped).
- `chat-service/npm test`: 8 files, 30 passed. Database-backed message, unread, migration and matching-to-chat E2E tests all executed with the isolated URLs. The E2E test now migrates and seeds only `matchmaker_test_api` before starting its local API process.
- `chat-service/npm run typecheck` and `npm run build`: passed. `.venv/Scripts/ruff.exe check core-api`: passed.
- Web browser acceptance, password/session flow, membership, chat and responsive results are recorded in `frontend/web/README.md` in the standalone frontend repository.
- No database-backed tests were skipped with the three isolated database URLs set. When the URLs are absent, core concurrency tests intentionally skip on SQLite; chat database suites and matching-to-chat E2E intentionally skip, as described above.

The core test run emitted one existing Starlette deprecation warning about the `httpx` integration with `TestClient`; it did not fail tests.
