# C4-диаграммы

- [`c4-context.puml`](c4-context.puml) и [`c4-context.svg`](c4-context.svg) —
  уровень 1: пользователи, Matchmaker как единая система и почтовая зависимость.
- [`c4-container.puml`](c4-container.puml) и [`c4-container.svg`](c4-container.svg) —
  уровень 2: React Web, KMP, core API, chat-service, две базы, Redis и SMTP.

PlantUML-файлы — редактируемые источники; SVG — схематичные версии для просмотра
и учебных материалов. Обновляйте оба уровня при изменении границ системы или
потоков данных. Web и KMP используют REST API и HTTP/WebSocket чата. В Compose
Nginx проксирует запросы Web к API и чату. Право доступа к беседе проверяет Core
API. Образование и курсы мобильного клиента хранятся на устройстве. Проверка
сборки iOS требует macOS и Xcode.

Экспорт можно сделать PlantUML-совместимой версией:

```powershell
java -jar plantuml.jar -tsvg docs/c4/c4-context.puml docs/c4/c4-container.puml
```
