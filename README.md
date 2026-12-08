# Chess Hub

Chess Hub – вебзастосунок, призначений для гри в шахи, збереження історії зіграних партій, перегляду статистики та профілів користувачів.


## Команда проєкту

Розробка проєкту здійснюється командою з п'яти учасників.  
Федорченко Дар'я - Team Lead  
Брагіна Альона  
Свириденко Тетяна  
Трясков Данило  
Шебаніц Максим  


## Запланований функціонал MVP

- Реєстрація та авторизація користувачів.
- Інтерактивна шахова дошка.
- Можливість гри за обидві сторони одним користувачем.
- Перевірка коректності шахових ходів.
- Створення нової партії.
- Збереження завершених партій.
- Особистий профіль користувача.
- Перегляд історії зіграних партій.
- Відображення статистики користувача.


## Технологічний стек

- **Frontend:** React 19 + TypeScript, збірка Vite 8, стилізація CSS Modules, лінтери ESLint / Prettier / Stylelint
- **Backend:** Python 3.14, FastAPI (Async), Uvicorn, Poetry, Ruff, Pytest
- **Database:** PostgreSQL 16, SQLAlchemy 2.0 (Async), Alembic
- **Безпека:** JWT (`pyjwt`), хешування паролів Argon2 (`pwdlib`)
- **Інфраструктура:** Docker, Docker Compose, Nginx (reverse proxy для `/api/` і `/ws/`)
- **Система контролю версій:** Git, GitHub (Issues, Projects, Pull Requests, Git Branches)


## Документація

Детальна технічна документація проєкту зібрана в директорії [`docs/`](./docs/README.md):

- [Архітектура застосунку та Docker Compose](./docs/architecture.md)
- [Схема бази даних та міграції Alembic](./docs/database.md)
- [Специфікація REST API та JWT-автентифікації](./docs/api.md)
- [Інструкція з локального запуску та розгортання](./docs/deployment.md)


## Швидкий старт через Docker Compose

1. Клонувати репозиторій та перейти в корінь проєкту:

   `git clone https://github.com/kowkaLYT/chess-hub && cd chess-hub`

2. Створити кореневий файл `.env` на основі шаблону:

   `cp .env.example .env`

3. Зібрати та запустити базу даних, бекенд (з автоматичним застосуванням міграцій Alembic) і фронтенд:

   `docker compose up -d --build`

4. Відкрити сервіси в браузері:
   - Вебклієнт (Nginx): `http://localhost:3000`
   - Документація API (Swagger UI): `http://localhost:8000/api/v1/docs`
   - Перевірка стану бекенду: `http://localhost:8000/health`


## Локальний запуск (без Docker)

### Бекенд (`backend/`)

1. Перейти до директорії бекенду та скопіювати конфігурацію:

   `cd backend && cp .env.example .env`

2. Встановити залежності через Poetry:

   `poetry install`

3. Застосувати міграції до локального PostgreSQL:

   `poetry run alembic upgrade head`

4. Запустити API-сервер розробки:

   `poetry run uvicorn app.main:app --reload`

5. Запустити перевірку лінтера та тести:

   `poetry run ruff check .`  
   `poetry run pytest -v`

### Фронтенд (`client/`)

1. Перейти до директорії клієнта:

   `cd client`

2. Встановити залежності:

   `npm install`

3. Запустити сервер розробки (проксі `/api` і `/ws` на порт `8000` вже налаштовано у `vite.config.ts`):

   `npm run dev`

4. Виконати перевірку якості коду, типізацію та production-збірку:

   `npm run lint`  
   `npm run build`  
   `npm run preview`
