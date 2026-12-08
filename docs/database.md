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

Призначена для зберігання онлайн-кімнат, активних і завершених шахових партій, їхнього стану, таймерів, нотації та підсумків.

| Колонка | Тип у БД | Обмеження / Індекси | Опис |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `uuid4` | Унікальний ідентифікатор партії |
| `white_player_id` | `UUID` | `FK -> users.id (ON DELETE SET NULL)`, `NULL`, `INDEX` | Гравець білими фігурами |
| `black_player_id` | `UUID` | `FK -> users.id (ON DELETE SET NULL)`, `NULL`, `INDEX` | Гравець чорними фігурами |
| `created_by_id` | `UUID` | `FK -> users.id (ON DELETE SET NULL)`, `NULL`, `INDEX` | Користувач, який створив кімнату |
| `invite_code` | `VARCHAR(16)` | `NOT NULL`, `UNIQUE`, `INDEX` | Унікальний код запрошення для приєднання за посиланням |
| `is_public` | `BOOLEAN` | `NOT NULL`, `INDEX`, default `true` | Чи відображається кімната в публічному лобі |
| `status` | `game_status` | `NOT NULL`, `INDEX`, default `'waiting'` | Поточний стан партії |
| `result` | `game_result` | `NULL` | Підсумок завершеної партії |
| `termination_reason` | `termination_reason` | `NULL` | Причина завершення партії |
| `fen` | `TEXT` | `NOT NULL`, default стартова позиція FEN | Поточна позиція на шахівниці у форматі FEN |
| `pgn` | `TEXT` | `NOT NULL`, default `""` | Історія ходів у форматі PGN |
| `time_control` | `VARCHAR(32)` | `NULL` | Контроль часу (наприклад, `"5+0"`, `"3+2"`, `"unlimited"`) |
| `initial_time_seconds` | `INTEGER` | `NULL` | Початковий час на партію у секундах (`NULL` без таймера) |
| `increment_seconds` | `INTEGER` | `NOT NULL`, default `0` | Інкремент у секундах за кожен зроблений хід |
| `white_time_left_ms` | `BIGINT` | `NULL` | Залишок часу білих у мілісекундах на момент останнього оновлення |
| `black_time_left_ms` | `BIGINT` | `NULL` | Залишок часу чорних у мілісекундах на момент останнього оновлення |
| `draw_offered_by` | `VARCHAR(10)` | `NULL` | Сторона з активною пропозицією нічиєї (`"white"` / `"black"`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, default `now()` | Час створення партії (UTC) |
| `started_at` | `TIMESTAMPTZ` | `NULL` | Час початку активної партії після приєднання суперника (UTC) |
| `last_move_at` | `TIMESTAMPTZ` | `NULL` | Точка відліку поточного ходу для серверного розрахунку часу (UTC) |
| `finished_at` | `TIMESTAMPTZ` | `NULL` | Час завершення партії (UTC) |

### Enum-типи PostgreSQL

1. **`game_status`**: `waiting`, `active`, `finished`.
2. **`game_result`**: `white_win`, `black_win`, `draw`.
3. **`termination_reason`**: `checkmate`, `resign`, `timeout`, `stalemate`, `insufficient_material`, `fifty_move_rule`, `threefold_repetition`, `agreement`.

### Зв'язки ORM

- `User.games_as_white` ↔ `Game.white_player` (явний `foreign_keys=[Game.white_player_id]`).
- `User.games_as_black` ↔ `Game.black_player` (явний `foreign_keys=[Game.black_player_id]`).
- `Game.created_by` → `User` (явний `foreign_keys=[Game.created_by_id]`).
- При видаленні запису користувача в БД посилання в партіях встановлюються в `NULL` (`ondelete="SET NULL"`), щоб не втрачати історію суперника.

---

## 3. Робота з міграціями Alembic

Актуальний ланцюжок міграцій:
1. `0001_initial_users_and_games` — базові таблиці `users`, `games`, індекси та Enum-типи.
2. `0002_add_multiplayer_fields_to_games` — поля кімнат (`created_by_id`, `invite_code`, `is_public`), таймерів (`initial_time_seconds`, `increment_seconds`, `white_time_left_ms`, `black_time_left_ms`, `started_at`, `last_move_at`) та `draw_offered_by`.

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
