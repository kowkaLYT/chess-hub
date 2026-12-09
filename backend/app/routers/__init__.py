"""Агрегація API-роутерів застосунку Chess Hub."""

from fastapi import APIRouter

from app.routers.auth import router as auth_router
from app.routers.games import router as games_router
from app.routers.health import router as health_router
from app.routers.users import router as users_router
from app.routers.ws import router as ws_router

# Об'єднаний роутер першої версії REST API (/api/v1)
api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(games_router)

__all__ = ["api_v1_router", "health_router", "ws_router"]
