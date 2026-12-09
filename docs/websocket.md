# WebSocket-протокол мультиплеєра

Онлайн-гра в реальному часі працює через WebSocket-ендпоінт FastAPI:

```text
ws://<host>/ws/games/{game_id}?token=<access_token>
```

У Docker Compose (Nginx) та при локальному запуску Vite (`vite.config.ts`) усі запити на `/ws/` автоматично проксіюються до бекенду з підтримкою `Upgrade: websocket`.

---

## 1. Підключення та автентифікація

- Клієнт передає JWT **`access_token`** у query-параметрі `?token=<access_token>` (або в заголовку `Authorization: Bearer <access_token>`).
- Сервер приймає з'єднання (`accept()`) і перевіряє токен, активність користувача (`is_active == true`), існування партії та участь гравця (`white_player_id` або `black_player_id`).
- При відмові з'єднання закривається з кастомним WebSocket-кодом:

| Код закриття | Причина |
| --- | --- |
| `4001` | Відсутній, прострочений або недійсний JWT `access_token`, чи деактивований акаунт |
| `4003` | Користувач не є учасником цієї партії |
| `4004` | Партію з таким `game_id` не знайдено |

Одразу після успішного підключення сервер гарантовано надсилає першим повідомленням подію `state_sync` самому клієнту, а іншому гравцю у кімнаті — `player_connected`.

---

## 2. Вхідні команди клієнта

Усі повідомлення клієнта надсилаються у форматі JSON з обов'язковим полем `type`.

### `make_move` — зробити хід
Підтримується передача ходу у вигляді рядка UCI (`uci`) або через поля `from_square`, `to_square` та опціонально `promotion` (`"q"`, `"r"`, `"b"`, `"n"`):

```json
{
  "type": "make_move",
  "uci": "e2e4"
}
```
або
```json
{
  "type": "make_move",
  "from_square": "e7",
  "to_square": "e8",
  "promotion": "q"
}
```

### `resign` — здатися
```json
{ "type": "resign" }
```

### `offer_draw` — запропонувати нічию
```json
{ "type": "offer_draw" }
```

### `accept_draw` — прийняти пропозицію нічиєї від суперника
```json
{ "type": "accept_draw" }
```

### `decline_draw` — відхилити пропозицію нічиєї від суперника
```json
{ "type": "decline_draw" }
```

### `ping` та `sync` — перевірка з'єднання і примусова синхронізація
```json
{ "type": "ping" }
```
```json
{ "type": "sync" }
```

---

## 3. Вихідні події сервера

### `state_sync` — повний стан партії (при підключенні, reconnect і `sync`)
```json
{
  "type": "state_sync",
  "game": { "...": "повний об'єкт GameStateResponse" },
  "connected_players": { "white": true, "black": false },
  "server_time": "2026-12-08T19:05:00Z"
}
```

### `game_started` — приєднання другого гравця та старт партії
Надсилається в кімнату, коли суперник приєднується через REST (`POST /join`):
```json
{
  "type": "game_started",
  "game": { "...": "об'єкт GameStateResponse зі статусом active" },
  "server_time": "2026-12-08T19:00:15Z"
}
```

### `move_made` — підтверджений сервером хід
```json
{
  "type": "move_made",
  "move": { "uci": "e2e4", "san": "e4", "by": "white" },
  "fen": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
  "pgn": "[Event \"Chess Hub Online\"]\n...",
  "moves_san": ["e4"],
  "turn": "black",
  "is_check": false,
  "white_time_left_ms": 300000,
  "black_time_left_ms": 300000,
  "draw_offered_by": null,
  "server_time": "2026-12-08T19:01:02Z"
}
```

### `game_over` — завершення партії та фіксація результату в БД
Надсилається при мате, паті, недостатності матеріалу, правилі 50 ходів, триразовому повторенні, здачі, угоді про нічию або вичерпанні часу:
```json
{
  "type": "game_over",
  "game": { "...": "фінальний об'єкт GameStateResponse" },
  "result": "white_win",
  "termination_reason": "checkmate",
  "server_time": "2026-12-08T19:04:10Z"
}
```

### `draw_offered` та `draw_declined`
```json
{ "type": "draw_offered", "by": "white", "server_time": "2026-12-08T19:02:00Z" }
```
```json
{ "type": "draw_declined", "by": "black", "server_time": "2026-12-08T19:02:05Z" }
```

### `player_connected` та `player_disconnected`
```json
{
  "type": "player_connected",
  "user_id": "9a1c3f44-2d1b-4444-99aa-0123456789ab",
  "username": "GuestPlayer",
  "color": "black",
  "server_time": "2026-12-08T19:00:20Z"
}
```

### `game_cancelled` — скасування кімнати очікування творцем
```json
{
  "type": "game_cancelled",
  "game_id": "c7a6b312-90f1-4a7d-8f95-1b3a1c5e7d90",
  "server_time": "2026-12-08T19:00:30Z"
}
```

### `pong` та `error`
`error` надсилається **лише відправнику** некоректної команди (наприклад, при нелегальному ході або ході не в свою чергу):
```json
{ "type": "pong", "server_time": "2026-12-08T19:01:00Z" }
```
```json
{ "type": "error", "detail": "Нелегальний хід за правилами шахів." }
```

---

## 4. Синхронізація таймерів та відновлення з'єднання (Reconnect)

- **Авторитетність сервера:** при активному ході залишок часу гравця обчислюється на основі різниці між поточним часом UTC і `last_move_at`. Після валідного ходу витрачений час віднімається, а якщо час > 0 — додається `increment_seconds * 1000` мс.
- **Контроль таймауту:** сервер тримає фонову асинхронну задачу (`asyncio.Task`) для активної кімнати; у момент вичерпання часу сервер самостійно завершує гру зі статусом `finished`, причиною `timeout`, зберігає результат у БД та розсилає `game_over`.
- **Reconnect:** стан партії (`fen`, `pgn`, `white_time_left_ms`, `black_time_left_ms`, `last_move_at`, `draw_offered_by`) зберігається в PostgreSQL. При перезавантаженні сторінки клієнт повторно відкриває `/ws/games/{game_id}?token=...` і отримує актуальну подію `state_sync` з перерахованими таймерами.
