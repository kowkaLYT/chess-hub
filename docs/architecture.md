# Архітектура застосунку та інфраструктури

## 1. Архітектура бекенду (`backend/app/`)

Бекенд побудований на **FastAPI (Async)** з використанням **SQLAlchemy 2.0 (Async)**, **Pydantic v2**, **python-chess** та **Poetry**. Структура поєднує предметно-орієнтовані модулі з чітким винесенням ORM-моделей і API-роутерів:

- `app/core/` — базова інфраструктура:
  - `config.py` — налаштування застосунку (`Settings` на базі `pydantic-settings`).
  - `database.py` — асинхронний двигун `create_async_engine`, фабрика сесій `async_session_factory`, базовий клас `Base` з єдиною `naming_convention`, залежність `get_db` та перевірка `check_db_connection`.
  - `security.py` — Argon2-хешування паролів (`pwdlib`) та генерація/валідація `access` і `refresh` JWT-токенів (`pyjwt`).
  - `exceptions.py` — ієрархія доменних винятків (`AppError`, `BadRequestError`, `UnauthorizedError`, `ForbiddenError`, `NotFoundError`, `ConflictError`) і централізовані обробники FastAPI.
  - `dependencies.py` — фабрики залежностей (DI) для репозиторіїв, сервісів, `ws_manager` і `session_factory`, перевірка поточного користувача (`get_current_user`, `get_current_active_user`) та автентифікація WebSocket (`authenticate_ws_token`).
- `app/models/` — **ізольований шар усіх ORM-моделей** (`User`, `Game`, міксини `UUIDPrimaryKeyMixin`, `TimestampMixin`, переліки `GameStatus`, `GameResult`, `TerminationReason`).
- `app/routers/` — **ізольований шар усіх HTTP- та WebSocket-роутерів**:
  - `health.py`, `auth.py`, `users.py`, `games.py` — об'єднані в `api_v1_router` під префіксом `/api/v1`.
  - `ws.py` — WebSocket-роутер `/ws/games/{game_id}`, підключений на кореневому рівні застосунку (сумісно з проксі `/ws/` у Nginx і Vite).
- `app/modules/<domain>/` — **предметні пакети**:
  - `auth/` — реєстрація, вхід, оновлення токенів, вихід (`schemas.py`, `service.py`, `utils.py`).
  - `users/` — профіль, зміна пароля, деактивація, статистика та історія (`schemas.py`, `repository.py`, `service.py`).
  - `games/` — кімнати, лобі, серверна валідація ходів і мультиплеєр у реальному часі:
    - `schemas.py` — схеми історії партій, створення/приєднання/стану кімнати, лобі та вхідних WebSocket-команд.
    - `repository.py` — ORM-операції над `games` (статистика, історія, створення/пошук кімнат, публічне лобі, приєднання, оновлення стану).
    - `chess_engine.py` — інкапсуляція `python-chess`: парсинг `time_control`, відновлення `Board` з PGN, валідація ходів ФІДЕ, генерація SAN/FEN/PGN, визначення мату/пату/нічиї та перерахунок таймерів.
    - `ws_manager.py` — `RoomConnectionManager`: зберігання активних WebSocket-з'єднань по кімнатах, пер-кімнатні блокування (`asyncio.Lock`), керування фоновими задачами таймерів (`asyncio.Task`) і коректне очищення у `lifespan`.
    - `service.py` — `GameService`: бізнес-логіка REST- та WebSocket-дій (створення, приєднання, хід, здача, пропозиція/прийняття/відхилення нічиєї, авто-завершення за таймаутом).

### Напрямок залежностей

Залежності всередині бекенду строго однонаправлені:

```text
Router (app/routers/*)
   │
   ▼  (викликає через FastAPI Depends)
Service (app/modules/*/service.py)
   │
   ▼  (делегує роботу з БД)
Repository (app/modules/*/repository.py)
   │
   ▼  (формує ORM-запити)
ORM Models (app/models/*)
```

Роутери не працюють напряму з `AsyncSession`, не виконують SQL/ORM-запити і не містять бізнес-логіки.

### Життєвий цикл WebSocket-кімнат, блокувань і таймерів

- У довгоживучих WebSocket-з'єднаннях та фонових задачах таймерів **не утримується одна відкрита `AsyncSession`** на весь час партії — кожна ігрова дія або таймаут відкриває короткоживучу сесію через `session_factory()` і одразу її закриває після `commit()`/`rollback()`.
- Усі конкурентні дії в межах однієї кімнати (хід, приєднання, здача, нічия, спрацювання фонового таймера) серіалізуються пер-кімнатним `asyncio.Lock` із `RoomConnectionManager`.
- Для партій із контролем часу планується одна фонова `asyncio.Task` на поточний хід активного гравця; при кожному легальному ході попередній таймер скасовується і планується новий для суперника, а при зупинці сервера `lifespan` викликає `ws_manager.shutdown()`.

---

## 2. Інфраструктура Docker Compose

Усі сервіси об'єднані в ізольовану мережу `chess-hub-network`:

```text
  Браузер користувача
          │
          ▼  (порт 3000)
┌─────────────────────────────────────────┐
│  client (nginx:1.27-alpine)             │
│  - Статика SPA (/usr/share/nginx/html)  │
│  - /api/  ──► http://backend:8000       │
│  - /health ─► http://backend:8000/health│
│  - /ws/   ──► http://backend:8000 (WS)  │
└─────────────────────────────────────────┘
          │
          ▼  (внутрішня мережа, порт 8000)
┌─────────────────────────────────────────┐
│  backend (python:3.14-slim + Uvicorn)   │
│  - entrypoint.sh: очікування db +       │
│    alembic upgrade head + uvicorn       │
└─────────────────────────────────────────┘
          │
          ▼  (внутрішня мережа, порт 5432)
┌─────────────────────────────────────────┐
│  db (postgres:16-alpine)                │
│  - volume: postgres_data                │
│  - healthcheck: pg_isready              │
└─────────────────────────────────────────┘
```

- Контейнер `backend` запускається лише після переходу `db` у стан `healthy`.
- Контейнер `client` запускається лише після переходу `backend` у стан `healthy` (`GET /health`).
- У `client/nginx.conf` і `client/vite.config.ts` налаштовано проксіювання `/ws/` до бекенду з підтримкою заголовків `Upgrade` і `Connection`.
