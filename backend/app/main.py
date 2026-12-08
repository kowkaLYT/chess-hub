"""Точка входу та фабрика FastAPI-застосунку Chess Hub."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import engine
from app.core.exceptions import register_exception_handlers
from app.modules.games.ws_manager import ws_manager
from app.routers import api_v1_router, health_router, ws_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    """Керує життєвим циклом застосунку та зупиняє фонові таймери і пул БД."""
    yield
    await ws_manager.shutdown()
    await engine.dispose()


def create_app() -> FastAPI:
    """Створює та налаштовує екземпляр FastAPI-застосунку."""
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
        docs_url=f"{settings.API_V1_PREFIX}/docs",
        redoc_url=f"{settings.API_V1_PREFIX}/redoc",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    application.include_router(health_router)
    application.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)
    application.include_router(ws_router)

    return application


app = create_app()
