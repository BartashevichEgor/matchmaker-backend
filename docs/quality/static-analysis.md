# Статический анализ backend

Проверка 21.12.2026 охватывает Python-код Core API. Для SonarQube подготовлены
исходники Core API и TypeScript-код chat-service.

## Ruff

Из `core-api` выполнены команды

```powershell
..\.venv\Scripts\python.exe -m ruff check .
..\.venv\Scripts\python.exe -m ruff format --check .
```

Обе проверки завершились успешно. Форматирование проверено для 68 файлов.
Правила заданы в `core-api/pyproject.toml` и проверяются в CI.

## SonarQube for IDE

В VS Code установлено расширение SonarSource `sonarlint-vscode` версии 6.5.0.
Оно отключено в Restricted Mode, поскольку рабочее окно не имеет доверия VS Code.
Анализ SonarQube не завершён, количество замечаний неизвестно.

Для завершения проверки владелец рабочего пространства может проверить содержимое
папки и самостоятельно подтвердить доверие в VS Code. Затем следует открыть
Python- и TypeScript-файлы, дождаться анализа и посмотреть панель **Problems**
с фильтром SonarQube. Анализ расширения по умолчанию относится к открытым файлам.
Сохраните снимок панели с перечнем проверенных файлов и результатами.

Инструкция по режиму анализа находится в [документации Sonar](https://docs.sonarsource.com/sonarqube-for-vs-code/using/scan-my-project).

## Checkstyle

В backend нет Java-исходников. Checkstyle проверяет Java-код, поэтому для Python
в проекте используется Ruff. При необходимости согласуйте с преподавателем
применение Ruff для этого критерия. [Checkstyle](https://checkstyle.org/summary.html)
