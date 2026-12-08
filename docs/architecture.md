# Архітектура застосунку та інфраструктури

## 1. Архітектура бекенду (`backend/app/`)

Бекенд побудований на **FastAPI (Async)** з використанням **SQLAlchemy 2.0 (Async)**, **Pydantic v2** та **Poetry**. Структура поєднує предметно-орієнтовані модулі з чітким винесенням ORM-моделей і API-роутерів:

- `app/core/` — базова інфраструктура:
  - `config.py` — налаштування застосунку (`Settings` на базі `pydantic-settings`).
  - `database.py` — асинхронний двигун `create_async_engine`, фабрика сесій `async_session_factory`, базовий клас `Base` з єдиною `naming_convention`, залежність `get_db` та перевірка `check_db_connection`.
  - `security.py` — Argon2-хешування паролів (`pwdlib`) та генерація/валідація `access` і `refresh` JWT-токенів (`pyjwt`).
  - `exceptions.py` — ієрархія доменних винятків (`AppError`, `BadRequestError`, `UnauthorizedError`, `ForbiddenError`, `NotFoundError`, `ConflictError`) і централізовані обробники FastAPI.
  - `dependencies.py` — фабрики залежностей (DI) для репозиторіїв і сервісів, а також перевірка поточного користувача (`get_current_user`, `get_current_active_user`).
- `app/models/` — **ізольований шар усіх ORM-моделей** (`User`, `Game`, міксини `UUIDPrimaryKeyMixin`, `TimestampMixin`, переліки `GameStatus`, `GameResult`, `TerminationReason`).
- `app/routers/` — **ізольований шар усіх HTTP-роутерів** (`health.py`, `auth.py`, `users.py`), об'єднаних у `api_v1_router`.
- `app/modules/<domain>/` — **предметні пакети**:
  - `auth/` — реєстрація, вхід, оновлення токенів, вихід (`schemas.py`, `service.py`, `utils.py`).
  - `users/` — профіль, зміна пароля, деактивація, статистика та історія (`schemas.py`, `repository.py`, `service.py`).
  - `games/` — агрегація статистики та вибірка завершених партій (`schemas.py`, `repository.py`). У Етапі 3 модуль буде розширено сервісами кімнат, WebSocket-менеджером і `python-chess`.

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
- У конфігураціях `client/nginx.conf` і `client/vite.config.ts` вже закладено проксіювання `/ws/` для WebSocket-мультиплеєра наступного етапу.
