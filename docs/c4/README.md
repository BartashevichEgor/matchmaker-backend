# C4-диаграммы

- [`c4-context.puml`](c4-context.puml) и [`c4-context.svg`](c4-context.svg) —
  уровень 1: пользователи, Matchmaker как единая система и почтовая зависимость.
- [`c4-container.puml`](c4-container.puml) и [`c4-container.svg`](c4-container.svg) —
  уровень 2: React Web, KMP, core API, chat-service, две базы, Redis и SMTP.

PlantUML-файлы — редактируемый источник истины; SVG — экспорт для просмотра и
учебных материалов. Обновляйте оба уровня при изменении границ системы или
потоков данных. Диаграмма контейнеров показывает текущие серверные контейнеры
и явно помечает незавершённые связи клиентов: Web auth и получение проектов
подключены; профиль пока хранит черновик локально. WebSocket-страница чата есть,
но URL в `web/.env.example` не совпадает с Compose URL/route chat-service.
Мобильный клиент меняется в отдельном frontend-репозитории и требует проверки
сборкой.

Экспорт можно сделать PlantUML-совместимой версией:

```powershell
java -jar plantuml.jar -tsvg docs/c4/c4-context.puml docs/c4/c4-container.puml
```
