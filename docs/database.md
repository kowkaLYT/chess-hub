# База даних та міграції

Проєкт використовує **PostgreSQL** (у Docker — `postgres:16-alpine`) з асинхронним драйвером `asyncpg` та **SQLAlchemy 2.0 (Async)**. Для керування схемою використовується асинхронна конфігурація **Alembic** (`backend/alembic/env.py`).

## 1. Таблиця `users`

Призначена для зберігання облікових записів гравців.

| Колонка | Тип у БД | Обмеження / Індекси | Опис |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `uuid4` | Унікальний ідентифікатор користувача |
| `username` | `VARCHAR(32)` | `NOT NULL`, `UNIQUE`, `INDEX` | Публічний нікнейм гравця |
| `email` | `VARCHAR(255)` | `NOT NULL`, `UNIQUE`, `INDEX` | Електронна пошта (зберігається в нижньому регістрі) |
| `hashed_password` | `VARCHAR(255)` | `NOT NULL` | Хеш пароля (Argon2 через `pwdlib`) |
| `is_active` | `BOOLEAN` | `NOT NULL`, default `true` | Ознака активності акаунту (`false` після деактивації) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, default `now()` | Час створення запису (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL`, default `now()` | Час останнього оновлення запису (UTC) |

## 2. Таблиця `games`

Призначена для зберігання шахових партій, їхнього стану, нотації та підсумків.

| Колонка | Тип у БД | Обмеження / Індекси | Опис |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `uuid4` | Унікальний ідентифікатор партії |
| `white_player_id` | `UUID` | `FK -> users.id (ON DELETE SET NULL)`, `NULL`, `INDEX` | Гравець білими фігурами |
| `black_player_id` | `UUID` | `FK -> users.id (ON DELETE SET NULL)`, `NULL`, `INDEX` | Гравець чорними фігурами |
| `status` | `game_status` | `NOT NULL`, `INDEX`, default `'waiting'` | Поточний стан партії |
| `result` | `game_result` | `NULL` | Підсумок завершеної партії |
| `termination_reason` | `termination_reason` | `NULL` | Причина завершення партії |
| `fen` | `TEXT` | `NOT NULL`, default стартова позиція FEN | Поточна позиція на шахівниці у форматі FEN |
| `pgn` | `TEXT` | `NOT NULL`, default `""` | Історія ходів у форматі PGN |
| `time_control` | `VARCHAR(32)` | `NULL` | Контроль часу (наприклад, `"5+0"`, `"3+2"`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, default `now()` | Час створення партії (UTC) |
| `finished_at` | `TIMESTAMPTZ` | `NULL` | Час завершення партії (UTC) |

### Enum-типи PostgreSQL

1. **`game_status`**: `waiting`, `active`, `finished`.
2. **`game_result`**: `white_win`, `black_win`, `draw`.
3. **`termination_reason`**: `checkmate`, `resign`, `timeout`, `stalemate`, `insufficient_material`, `fifty_move_rule`, `threefold_repetition`, `agreement`.

### Зв'язки ORM

- `User.games_as_white` ↔ `Game.white_player` (явний `foreign_keys=[Game.white_player_id]`).
- `User.games_as_black` ↔ `Game.black_player` (явний `foreign_keys=[Game.black_player_id]`).
- При видаленні запису користувача в БД посилання в партіях встановлюються в `NULL` (`ondelete="SET NULL"`), щоб не втрачати історію суперника.

---

## 3. Робота з міграціями Alembic

Усі команди виконуються з директорії `backend/`:

- Застосувати всі міграції до останньої версії:
  ```bash
  poetry run alembic upgrade head
  ```
- Перевірити поточну версію БД:
  ```bash
  poetry run alembic current
  ```
- Згенерувати нову міграцію після зміни моделей в `app/models/`:
  ```bash
  poetry run alembic revision --autogenerate -m "Опис змін"
  ```
- Відкотити останню міграцію:
  ```bash
  poetry run alembic downgrade -1
  ```

Під час запуску контейнера `backend` команда `alembic upgrade head` виконується автоматично скриптом `backend/entrypoint.sh`.
