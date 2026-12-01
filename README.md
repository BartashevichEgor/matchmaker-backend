# Matchmaker — backend

## Что это

Учебный проект для подбора участников в проектные команды. Этот репозиторий
содержит FastAPI API и сервер чата. React Web и iOS/KMP находятся в отдельном
[репозитории frontend](https://github.com/BartashevichEgor/matchmaker-frontend).
Документация проекта централизована в `docs/` этого backend-репозитория.

## Как запустить

Требуются Python 3.13+ и Node.js 24+ для чата. Для полного серверного стенда
нужен Docker Desktop.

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

Для контейнерного backend-стенда скопируйте `deploy/.env.example` в `.env`,
задайте случайные пароли и запустите из корня:

```powershell
Copy-Item deploy/.env.example .env
docker compose --env-file .env -f deploy/docker-compose.yml up --build -d --wait
```

Frontend запускается из соседнего репозитория по его README. Swagger UI API:
`http://127.0.0.1:8000/docs`.

## Где узнать больше

- [Оглавление документации](docs/README.md)
- [Спецификация API](api/openapi.yaml)
- [Развёртывание](docs/deployment.md)
- [Правила разработки и Pull Request](CONTRIBUTING.md)
