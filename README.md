# Matchmaker — backend

## Что это

Учебный проект для подбора участников в проектные команды. Этот репозиторий
содержит FastAPI API и сервер чата. React Web и iOS/KMP находятся в отдельном
[репозитории frontend](https://github.com/BartashevichEgor/matchmaker-frontend).
Документация проекта централизована в `docs/` этого backend-репозитория.

## Как запустить

Требуются Python 3.13+ и Node.js 24+ для чата. Для единого Docker стенда нужен
Docker Desktop/Engine с Compose v2.20+; backend и frontend репозитории должны
быть клонированы рядом.

Быстрый локальный запуск API (SQLite):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r core-api/requirements-dev.txt
Copy-Item core-api/.env.example core-api/.env
# В core-api/.env задайте JWT_SECRET длиной не менее 32 символов.
Set-Location core-api
..\.venv\Scripts\python.exe -m app.cli bootstrap
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Для полного контейнерного стенда скопируйте `deploy/.env.example` в `.env`,
задайте случайные пароли и запустите из корня:

```powershell
Copy-Item deploy/.env.example .env
docker compose --env-file .env up --build -d --wait
```

Приложение открывается на `http://127.0.0.1:8080`, health UI —
`http://127.0.0.1:8080/health-check.html`, Swagger UI —
`http://127.0.0.1:8080/docs`. Подробности и старые PostgreSQL volumes описаны в
[руководстве развёртывания](docs/deployment.md).

## Где узнать больше

- [Оглавление документации](docs/README.md)
- [Спецификация API](api/openapi.yaml)
- [Развёртывание](docs/deployment.md)
- [Правила разработки и Pull Request](CONTRIBUTING.md)
