# Розгортання та запуск системи

Проєкт **Chess Hub** підтримує два сценарії запуску: повний контейнерний стек через **Docker Compose** та локальну розробку.

---

## 1. Запуск через Docker Compose (рекомендовано)

### Попередні вимоги
- Docker Engine / Docker Desktop із підтримкою `docker compose`.

### Кроки запуску
1. У кореневій директорії проєкту `chess-hub/` створіть файл `.env` на основі шаблону:
   ```bash
   cp .env.example .env
   ```
   Обов'язково замініть `SECRET_KEY` у `.env` перед розгортанням у production.
2. Зберіть образи та запустіть усі сервіси у фоновому режимі:
   ```bash
   docker compose up -d --build
   ```
3. Перевірте статус контейнерів та здоров'я сервісів:
   ```bash
   docker compose ps
   ```
4. Застосунок буде доступний за адресами:
   - **Фронтенд (Nginx + SPA + проксі `/api/` та `/ws/`):** `http://localhost:3000`
   - **Бекенд (Swagger UI):** `http://localhost:8000/api/v1/docs`
   - **Healthcheck бекенду:** `http://localhost:8000/health` (або `http://localhost:3000/health`)
   - **PostgreSQL:** `localhost:5432`
5. Для зупинки системи виконайте:
   ```bash
   docker compose down
   ```
   Щоб видалити також дані бази даних (`postgres_data`), додайте прапорець `-v`.

---

## 2. Локальний запуск для розробки (без Docker для app)

### 2.1. Бекенд (`backend/`)
**Вимоги:** Python `3.14+`, Poetry `2.2+`, запущений екземпляр PostgreSQL.

1. Перейдіть до директорії `backend/` і скопіюйте змінні середовища:
   ```bash
   cd backend
   cp .env.example .env
   ```
2. Встановіть залежності у локальне середовище `.venv`:
   ```bash
   poetry install
   ```
3. Застосуйте міграції бази даних:
   ```bash
   poetry run alembic upgrade head
   ```
4. Запустіть сервер розробки з автоперезавантаженням:
   ```bash
   poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
5. Запуск лінтера та автотестів (тести використовують ізольовану SQLite in-memory БД і не потребують запущеного PostgreSQL):
   ```bash
   poetry run ruff check .
   poetry run pytest -v
   ```

### 2.2. Фронтенд (`client/`)
**Вимоги:** Node.js `22+`.

1. Перейдіть до директорії `client/` і встановіть залежності:
   ```bash
   cd client
   npm install
   ```
2. Запустіть Vite dev-сервер (проксі `/api` -> `http://localhost:8000` та `/ws` -> `ws://localhost:8000` вже налаштовано у `client/vite.config.ts`):
   ```bash
   npm run dev
   ```

---

## 3. Довідник змінних середовища

### Кореневий `.env` (для Docker Compose)

| Змінна | Значення за замовчуванням | Опис |
| --- | --- | --- |
| `POSTGRES_USER` | `chess_user` | Користувач бази даних PostgreSQL |
| `POSTGRES_PASSWORD` | `chess_password` | Пароль користувача PostgreSQL |
| `POSTGRES_DB` | `chess_hub` | Назва бази даних |
| `POSTGRES_PORT` | `5432` | Порт PostgreSQL на хості |
| `BACKEND_PORT` | `8000` | Порт API на хості |
| `CLIENT_PORT` | `3000` | Порт вебклієнта Nginx на хості |
| `SECRET_KEY` | `change-me...` | Секретний ключ підпису JWT |
| `JWT_ALGORITHM` | `HS256` | Алгоритм підпису JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Час життя access-токена (хвилини) |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Час життя refresh-токена (дні) |
| `CORS_ORIGINS` | `["http://localhost:3000","http://localhost:5173"]` | Дозволені джерела CORS |
| `VITE_API_URL` | `/api/v1` | Базовий URL API, який вбудовується під час збірки фронтенду |
