"""Роутер перевірки стану сервісу та підключення до бази даних."""

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from app.core.dependencies import verify_db_health

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    """Схема відповіді ендпоінта перевірки працездатності."""

    status: str
    database: str


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Перевірка стану бекенду та бази даних",
)
async def health_check(
    response: Response,
    is_db_healthy: bool = Depends(verify_db_health),
) -> HealthResponse:
    """Повертає статус застосунку та результат перевірки підключення до БД."""
    if not is_db_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="degraded", database="disconnected")
    return HealthResponse(status="ok", database="connected")
