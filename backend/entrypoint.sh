#!/usr/bin/env sh
# Скрипт запуску контейнера бекенду: очікування PostgreSQL, міграції та старт Uvicorn

set -e

echo "Очікування готовності бази даних PostgreSQL..."
python - <<'EOF'
import asyncio
import os
import sys
import asyncpg

database_url = os.environ.get("DATABASE_URL", "")
# Перетворюємо драйверний префікс SQLAlchemy у стандартний DSN для asyncpg
dsn = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)

async def wait_for_db() -> None:
    max_attempts = 30
    for attempt in range(1, max_attempts + 1):
        try:
            conn = await asyncpg.connect(dsn)
            await conn.close()
            print("Підключення до PostgreSQL успішно встановлено.")
            return
        except Exception as exc:
            print(f"Спроба {attempt}/{max_attempts}: очікування PostgreSQL ({exc})")
            await asyncio.sleep(1)
    print("Не вдалося дочекатися готовності PostgreSQL.", file=sys.stderr)
    sys.exit(1)

if dsn.startswith("postgresql://"):
    asyncio.run(wait_for_db())
EOF

echo "Застосування міграцій бази даних (alembic upgrade head)..."
alembic upgrade head

echo "Запуск ASGI-сервера Uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
