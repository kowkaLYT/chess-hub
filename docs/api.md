# REST API та JWT-автентифікація

Усі бізнес-ендпоінти доступні під префіксом `/api/v1`. Інтерактивна документація OpenAPI доступна за адресами `/api/v1/docs` (Swagger UI) та `/api/v1/redoc`.

## 1. Механізм JWT-автентифікації

- Під час реєстрації або входу бекенд видає пару токенів:
  - **`access_token`** — короткоживучий токен (за замовчуванням `30` хв, claim `type: "access"`), використовується в заголовку `Authorization: Bearer <access_token>`.
  - **`refresh_token`** — довгоживучий токен (за замовчуванням `7` днів, claim `type: "refresh"`), використовується лише на ендпоінті `POST /api/v1/auth/refresh`.
- Кожен токен містить claims: `sub` (UUID користувача), `type`, `iat`, `exp`, `jti`.
- Використання `refresh_token` як Bearer-токена (і навпаки — `access_token` на `/refresh`) суворо заборонено та повертає `401 Unauthorized`.
- Паролі хешуються алгоритмом **Argon2** (`pwdlib`).

---

## 2. Системний ендпоінт

### `GET /health`
Перевіряє стан FastAPI-застосунку та виконання тестового запиту `SELECT 1` у БД.

- **200 OK**:
  ```json
  { "status": "ok", "database": "connected" }
  ```
- **503 Service Unavailable**:
  ```json
  { "status": "degraded", "database": "disconnected" }
  ```

---

## 3. Автентифікація (`/api/v1/auth`)

| Метод і шлях | Авторизація | Код успіху | Опис |
| --- | --- | --- | --- |
| `POST /api/v1/auth/register` | Ні | `201` | Реєстрація (`username`, `email`, `password`) |
| `POST /api/v1/auth/login` | Ні | `200` | Вхід за `identifier` (email або username) та `password` |
| `POST /api/v1/auth/refresh` | Ні | `200` | Оновлення пари токенів за `refresh_token` |
| `POST /api/v1/auth/logout` | Bearer | `200` | Підтвердження завершення сесії |
| `GET /api/v1/auth/me` | Bearer | `200` | Профіль поточного авторизованого користувача |

### Валідація облікових даних
- `username`: від 3 до 32 символів, дозволено латинські літери, цифри, `_` та `-`.
- `email`: коректна адреса, автоматично нормалізується в нижній регістр.
- `password`: від 8 до 128 символів, обов'язково містить щонайменше одну літеру та одну цифру.

### Приклад відповіді `POST /api/v1/auth/register` (`201 Created`)
```json
{
  "access_token": "<jwt>",
  "refresh_token": "<jwt>",
  "token_type": "bearer",
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "username": "MagnusCarlsen",
    "email": "magnus@example.com",
    "is_active": true,
    "created_at": "2026-12-08T18:00:00Z"
  }
}
```

---

## 4. Профілі, статистика та історія (`/api/v1/users`)

| Метод і шлях | Авторизація | Код успіху | Опис |
| --- | --- | --- | --- |
| `GET /api/v1/users/me` | Bearer | `200` | Приватний профіль поточного користувача |
| `PATCH /api/v1/users/me` | Bearer | `200` | Оновлення `username` та/або `email` |
| `PUT /api/v1/users/me/password` | Bearer | `204` | Зміна пароля (`current_password`, `new_password`) |
| `DELETE /api/v1/users/me` | Bearer | `204` | Деактивація акаунту (`is_active = false`) |
| `GET /api/v1/users/me/stats` | Bearer | `200` | Статистика завершених партій поточного гравця |
| `GET /api/v1/users/me/games` | Bearer | `200` | Пагінована історія завершених партій поточного гравця |
| `GET /api/v1/users/by-username/{username}` | Ні | `200` | Публічний профіль гравця за username |
| `GET /api/v1/users/{user_id}` | Ні | `200` | Публічний профіль гравця за UUID |
| `GET /api/v1/users/{user_id}/stats` | Ні | `200` | Статистика завершених партій обраного гравця |
| `GET /api/v1/users/{user_id}/games` | Ні | `200` | Пагінована історія завершених партій гравця |

### Параметри пагінації для `/games`
- `limit` (за замовчуванням `20`, діапазон `1..100`)
- `offset` (за замовчуванням `0`, мінімум `0`)

### Приклад відповіді `GET /api/v1/users/{user_id}/stats` (`200 OK`)
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "total_games": 4,
  "wins": 2,
  "losses": 1,
  "draws": 1,
  "win_rate": 50.0
}
```
> При відсутності завершених партій (`total_games == 0`) значення `win_rate` дорівнює `0.0`.

### Приклад відповіді `GET /api/v1/users/{user_id}/games` (`200 OK`)
```json
{
  "items": [
    {
      "id": "b29a4f8b-4a8e-4c92-a2c7-1e8b345c8a10",
      "player_color": "white",
      "opponent_id": "9a1c3f44-2d1b-4444-99aa-0123456789ab",
      "opponent_username": "BobChess",
      "result": "white_win",
      "outcome": "win",
      "termination_reason": "checkmate",
      "time_control": "5+0",
      "created_at": "2026-12-01T12:00:00Z",
      "finished_at": "2026-12-01T12:10:00Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

---

## 5. Кімнати, лобі та стан онлайн-партії (`/api/v1/games`)

| Метод і шлях | Авторизація | Код успіху | Опис |
| --- | --- | --- | --- |
| `POST /api/v1/games` | Bearer | `201` | Створення нової кімнати (`time_control`, `color`, `is_public`) |
| `GET /api/v1/games/lobby` | Ні | `200` | Пагінований список відкритих публічних кімнат (`waiting`) |
| `POST /api/v1/games/join/{invite_code}` | Bearer | `200` | Приєднання до кімнати за кодом запрошення |
| `POST /api/v1/games/{game_id}/join` | Bearer | `200` | Приєднання до кімнати за UUID партії |
| `GET /api/v1/games/{game_id}` | Ні | `200` | Поточний стан партії (FEN, PGN, ходи, перераховані таймери) |
| `DELETE /api/v1/games/{game_id}` | Bearer | `204` | Скасування очікуючої кімнати її творцем |

### Створення кімнати (`POST /api/v1/games`)
```json
{
  "time_control": "5+0",
  "color": "random",
  "is_public": true
}
```
- `time_control`: формат `"M+I"` (`M` від `1` до `180` хвилин, `I` від `0` до `60` секунд), `"unlimited"` або `null`.
- `color`: `"white"`, `"black"` або `"random"`.
- `is_public`: `true` (відображається в лобі) або `false` (приватна кімната лише за `invite_code`).

### Приклад відповіді `GameStateResponse` (`201` / `200`)
```json
{
  "id": "c7a6b312-90f1-4a7d-8f95-1b3a1c5e7d90",
  "invite_code": "AbCdEf123456",
  "invite_path": "/api/v1/games/join/AbCdEf123456",
  "is_public": true,
  "status": "active",
  "white_player": { "id": "550e8400-e29b-41d4-a716-446655440000", "username": "HostPlayer" },
  "black_player": { "id": "9a1c3f44-2d1b-4444-99aa-0123456789ab", "username": "GuestPlayer" },
  "created_by_id": "550e8400-e29b-41d4-a716-446655440000",
  "fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
  "pgn": "",
  "moves_san": [],
  "last_move_san": null,
  "last_move_uci": null,
  "turn": "white",
  "is_check": false,
  "time_control": "5+0",
  "initial_time_seconds": 300,
  "increment_seconds": 0,
  "white_time_left_ms": 300000,
  "black_time_left_ms": 300000,
  "draw_offered_by": null,
  "result": null,
  "termination_reason": null,
  "created_at": "2026-12-08T19:00:00Z",
  "started_at": "2026-12-08T19:00:15Z",
  "last_move_at": "2026-12-08T19:00:15Z",
  "finished_at": null,
  "server_time": "2026-12-08T19:00:15Z"
}
```

### Приклад відповіді `GET /api/v1/games/lobby` (`200 OK`)
```json
{
  "items": [
    {
      "id": "c7a6b312-90f1-4a7d-8f95-1b3a1c5e7d90",
      "invite_code": "AbCdEf123456",
      "creator": { "id": "550e8400-e29b-41d4-a716-446655440000", "username": "HostPlayer" },
      "available_color": "black",
      "time_control": "5+0",
      "initial_time_seconds": 300,
      "increment_seconds": 0,
      "created_at": "2026-12-08T19:00:00Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

---

## 6. Типові коди помилок

| Код | Ситуація |
| --- | --- |
| `400 Bad Request` | Невірний поточний пароль, новий пароль збігається зі старим, спроба приєднатися до власної партії |
| `401 Unauthorized` | Відсутній, прострочений, некоректний або невідповідний за типом JWT-токен; невірний логін/пароль |
| `403 Forbidden` | Акаунт користувача деактивовано або спроба скасувати чужу кімнату |
| `404 Not Found` | Користувача, партію або код запрошення не знайдено |
| `409 Conflict` | Email/username зайняті; кімната вже заповнена, активна чи завершена |
| `422 Unprocessable Entity` | Помилка валідації вхідних даних (Pydantic, зокрема формат `time_control`) |
