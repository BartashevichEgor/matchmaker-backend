| Операция | Гость | Пользователь | Владелец | Админ | Тест |
|---|---|---|---|---|---|
| POST /auth/register, /auth/login, /auth/refresh, /auth/verify-email | да | да | да | да | core-api tests/auth |
| GET /auth/session, /auth/sessions | 401 | да (свои) | да | да | access #9 |
| DELETE /auth/sessions/{id} | 401 | только свои | только свои | да | access #10 (чужая — 404) |
| GET /profiles, /profiles/{id}, /profiles/{id}/avatar | 401 | только published | да | да | core-api tests |
| PATCH /profiles/me, PUT /profiles/me/skills, PUT/DELETE /profiles/me/avatar | 401 | только свой | — | да | core-api tests |
| GET /projects | 401 | published+open или mine | да | да | access #5 |
| POST /projects | 401 | да (один на аккаунт, 409) | — | да | access #3 |
| GET /projects/{id} | 401 | published или 404 | да | да | access #4, #12 |
| PUT /projects/{id}, PATCH /projects/{id}/status | 401 | 403/404 | да | да | access #6, #7 |
| PATCH /admin/projects/{id}/status | 401 | 403 | 403 | да | access #8 |
| GET /catalogs/*, /recommendations, POST /swipes | 401 | да | — | да | core-api tests |
| GET /matches, /matches/{id}/chat-access, POST /matches/{id}/join | 401 | только участник | только участник | да | ws.test.ts, e2e |
| GET /notifications*, PATCH .../read | 401 | только свои | только свои | да | core-api tests |
| GET /chat/conversations, GET/POST .../messages, POST .../read | 401 | только участник | только участник | — | chat tests |
| WS /chat/ws authenticate/send | 4401 | только свой match | только свой match | — | ws.test.ts |
