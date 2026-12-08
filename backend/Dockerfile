# Багатоетапний Dockerfile для асинхронного бекенду Chess Hub
FROM python:3.14-slim AS runtime

# Забороняємо створення .pyc, увімкнюємо небуферизований вивід і встановлюємо залежності у системний Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VERSION=2.2.1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_VIRTUALENVS_IN_PROJECT=false \
    POETRY_NO_INTERACTION=1

WORKDIR /app

# Встановлюємо Poetry без кешу
RUN pip install --no-cache-dir "poetry==${POETRY_VERSION}"

# Спочатку копіюємо файли залежностей для ефективного кешування шарів Docker
COPY pyproject.toml poetry.lock ./

# Встановлюємо лише production-залежності без dev-пакетів
RUN poetry install --only main --no-root --no-ansi

# Копіюємо код застосунку, конфігурацію Alembic та скрипт запуску
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
COPY entrypoint.sh ./entrypoint.sh

# Нормалізуємо закінчення рядків у скрипті запуску та створюємо непривілейованого користувача
RUN sed -i 's/\r$//' /app/entrypoint.sh \
    && chmod +x /app/entrypoint.sh \
    && addgroup --system appuser \
    && adduser --system --ingroup appuser appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
