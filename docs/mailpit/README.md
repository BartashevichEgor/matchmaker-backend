# Локальная проверка почты через Mailpit

Mailpit — локальный SMTP-почтовый ящик для разработки Matchmaker. Он принимает
письма подтверждения и восстановления пароля, не отправляя их на реальные адреса.

В текущей конфигурации Compose используются:

- SMTP-хост API: `mailpit`
- SMTP-порт внутри Compose: `1025`
- Веб-интерфейс Mailpit: <http://localhost:8025>
- Адрес API: <http://127.0.0.1:8000>
- Адрес отправителя для разработки: `noreply@example.com`

Уведомления о совпадениях, отметках «нравится», вступлении в проект и сообщениях
чата в MVP показываются внутри приложения и не попадают в Mailpit. Mailpit
используется для подтверждения аккаунта и восстановления пароля.

## Запуск локального стенда

Откройте PowerShell в родительском каталоге репозитория и выполните:

```powershell
Set-Location backend
Copy-Item .env.example .env
```

Откройте `backend/.env` и задайте локальные значения. Compose требует пароль
основной базы данных, пароль базы чата и секрет JWT:

```dotenv
POSTGRES_PASSWORD=local-dev-only
CHAT_POSTGRES_PASSWORD=local-chat-dev-only
JWT_SECRET=local-dev-secret-change-me-12345678901234567890
```

Do not commit `.env` or use these values in production.

Start the database, Redis, Mailpit and backend API:

```powershell
docker compose --env-file .env -f deploy/docker-compose.yml up -d --wait
docker compose --env-file .env -f deploy/docker-compose.yml ps
```

Откройте почтовый ящик:

```powershell
Start-Process http://localhost:8025
```

Контейнер backend настроен на `MAIL_MODE=smtp`, `MAIL_SERVER=mailpit` и
`MAIL_PORT=1025`. В браузере для интерфейса Mailpit используется порт `8025`;
это не SMTP-порт.

## Проверка нового аккаунта

Используйте тестовый адрес. Он не обязан быть настоящим почтовым ящиком:
Mailpit перехватывает письмо локально.

```powershell
$registration = @{
  username = "mailpit-user"
  email = "mailpit-user@example.test"
  password = "LocalTest123!"
  mode = "developer"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/auth/register `
  -ContentType "application/json" `
  -Body $registration
```

В Mailpit:

1. Найдите `mailpit-user@example.test`.
2. Откройте последнее письмо Matchmaker.
3. Убедитесь, что отправитель — `noreply@example.com`.
4. Скопируйте из письма шестизначный код подтверждения.

Подтвердите код через API:

```powershell
$verification = @{
  email = "mailpit-user@example.test"
  code = "123456"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/auth/verify-email `
  -ContentType "application/json" `
  -Body $verification
```

Замените `123456` кодом из Mailpit. Для проверки первичной настройки проекта
укажите `mode = "project"`. После успешного ответа аккаунт сможет войти, а
пользователь будет перенаправлен к выбранной форме настройки.

## Проверка подтверждения по ссылке

Этап 1 предусматривает в письме шестизначный код и ссылку подтверждения. Токен
ссылки одноразовый и действует 24 часа. Он находится во фрагменте URL и поэтому
не передаётся в HTTP-запросах или заголовках Referer. Код действует 10 минут;
допускается не более пяти неверных попыток.

Проверьте обработку ссылки:

1. Зарегистрируйте новый тестовый аккаунт.
2. Откройте последнее письмо в Mailpit.
3. Перейдите по ссылке подтверждения или скопируйте её токен в форму.
4. Убедитесь, что повторное использование ссылки отклоняется.
5. Дождитесь истечения срока действия или смоделируйте его и проверьте отказ.

## Повторная отправка и сброс пароля

Повторно отправьте письмо для неподтверждённого аккаунта:

```powershell
$email = @{ email = "mailpit-user@example.test" } | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/auth/resend-verification `
  -ContentType "application/json" `
  -Body $email
```

Последнее письмо должно содержать действующие данные подтверждения. После
повторной отправки старые данные больше не работают.

Запросите код сброса пароля:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/auth/forgot-password `
  -ContentType "application/json" `
  -Body $email
```

Письмо для сброса пароля появится в том же почтовом ящике Mailpit. Независимо от
того, существует ли адрес, API должен возвращать ответ, не раскрывающий наличие
аккаунта.

## Устранение неполадок

### В почтовом ящике нет писем

Проверьте, что все сервисы запущены:

```powershell
docker compose --env-file .env -f deploy/docker-compose.yml ps
docker compose --env-file .env -f deploy/docker-compose.yml logs backend --tail 100
docker compose --env-file .env -f deploy/docker-compose.yml logs mailpit --tail 100
```

Внутри Compose backend должен использовать `MAIL_SERVER=mailpit` и
`MAIL_PORT=1025`. Адрес `localhost:1025` неверен для backend-контейнера.

### API недоступен

Проверьте <http://127.0.0.1:8000/health> и журналы API. Запуск API зависит от
готовности PostgreSQL, Redis и Mailpit.

### В письме указаны неверный получатель или отправитель

Получатель — значение `email`, переданное при регистрации. Отправитель задаётся
переменной `MAIL_FROM` в backend-контейнере. В конфигурации Compose по умолчанию
это `noreply@example.com`.

### Остановка локального стенда

```powershell
docker compose --env-file .env -f deploy/docker-compose.yml stop
```

Используйте `docker compose --env-file .env -f deploy/docker-compose.yml down`,
только если нужно удалить контейнеры. Не применяйте `down --volumes`, если
локальные данные базы и почты нужно сохранить.
