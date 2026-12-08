"""Тести ендпоінта перевірки працездатності сервісу."""

from httpx import AsyncClient

from app.core.dependencies import verify_db_health
from app.main import app


async def test_health_check_ok(client: AsyncClient) -> None:
    """Перевіряє повернення статусу 200 та стану підключеної БД."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


async def test_health_check_degraded_when_db_unavailable(client: AsyncClient) -> None:
    """Перевіряє повернення 503 Service Unavailable за недоступної БД."""

    async def broken_db_health() -> bool:
        return False

    app.dependency_overrides[verify_db_health] = broken_db_health
    try:
        response = await client.get("/health")
        assert response.status_code == 503
        assert response.json() == {"status": "degraded", "database": "disconnected"}
    finally:
        app.dependency_overrides.pop(verify_db_health, None)
