# База данных

## СУБД и подключение

В Compose и целевом окружении используется PostgreSQL 17 (`postgres:17-alpine`).
Для локальной разработки без контейнера приложение также поддерживает SQLite;
тесты используют изолированную SQLite-базу. SQLite не заменяет проверку
PostgreSQL перед релизом.

Настройки FastAPI читаются из `core-api/.env`; Compose получает значения из
корневого `.env`, который создаётся из `deploy/.env.example`. `DATABASE_URL` —
SQLAlchemy URL: локальный пример `sqlite:///./local.db`, Compose формирует
`postgresql+psycopg://…@db:5432/matchmaker`. Пароль не записывают в Git.

## Соглашения об именах и сущности

Таблицы и поля именуются `snake_case` во множественном числе для таблиц
(`users`, `projects`, `refresh_sessions`) и в единственном для полей
(`created_at`, `owner_id`). Первичные ключи обычно называются `id`; внешние
ключи — `<сущность>_id`. Пары связей many-to-many представлены отдельными
таблицами `profile_skills`, `project_skills` и `project_roles`. Это правило
множественного числа применяется к таблицам core-api; в отдельной схеме
chat-service таблицы из миграции названы в единственном числе.

Основные таблицы: `users`, `profiles`, `skills`, `roles`, `profile_skills`,
`projects`, `project_skills`, `project_roles`, `swipes`, `matches`,
`project_members`, `saved_profiles`, `saved_projects`, `notifications`, `email_codes` и
`refresh_sessions`. Схема охватывает регистрацию, карточки, подбор,
уведомления и сессии. Chat-service хранит `conversation`, `message` и
`conversation_read_state` отдельно в своей базе; см.
`chat-service/src/migrations/001_chat_schema.sql`.

В моделях используются уникальные ограничения на e-mail, имя пользователя,
один профиль на аккаунт и одну проектную карточку на владельца. Составные
ключи защищают связующие таблицы от повторов. Внешние ключи и каскадные
удаления определены в SQLAlchemy-моделях; SQLite-тесты включают
`foreign_keys=ON`.

## Миграции

Изменение схемы API выполняется миграцией Alembic из
`core-api/migrations/versions/`:

```powershell
Set-Location 'C:\ФПМИ\ТП\matchmaker-backend-new\core-api'
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
```

Новую ревизию можно создать командой
`..\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "описание"`.
Сгенерированный файл нужно проверить вручную и покрыть миграционным тестом.
Нельзя удалять или пересоздавать общую базу ради применения миграции.

## Диаграмма

- [Редактируемый PlantUML-исходник](uml/schema.puml)
- [SVG-схема](uml/schema.svg), автоматически собранная из SQLAlchemy metadata и SQL миграции chat-service.
- Регенерация SVG: `..\.venv\Scripts\python.exe scripts\export_erd.py` из `core-api/`.
