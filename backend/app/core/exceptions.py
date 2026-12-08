"""Доменні винятки застосунку та централізовані обробники помилок FastAPI."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Базовий доменний виняток із HTTP-статусом та додатковими заголовками."""

    def __init__(
        self,
        detail: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.detail = detail
        self.status_code = status_code
        self.headers = headers or {}
        super().__init__(detail)


class BadRequestError(AppError):
    """Помилка некоректного запиту або бізнес-валідації (HTTP 400)."""

    def __init__(self, detail: str = "Некоректний запит.") -> None:
        super().__init__(detail=detail, status_code=status.HTTP_400_BAD_REQUEST)


class UnauthorizedError(AppError):
    """Помилка автентифікації або недійсного токена (HTTP 401)."""

    def __init__(self, detail: str = "Необхідна автентифікація.") -> None:
        super().__init__(
            detail=detail,
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ForbiddenError(AppError):
    """Помилка доступу до забороненого ресурсу або неактивного акаунту (HTTP 403)."""

    def __init__(self, detail: str = "Доступ заборонено.") -> None:
        super().__init__(detail=detail, status_code=status.HTTP_403_FORBIDDEN)


class NotFoundError(AppError):
    """Помилка відсутності запитаного ресурсу (HTTP 404)."""

    def __init__(self, detail: str = "Ресурс не знайдено.") -> None:
        super().__init__(detail=detail, status_code=status.HTTP_404_NOT_FOUND)


class ConflictError(AppError):
    """Помилка конфлікту унікальності або стану ресурсу (HTTP 409)."""

    def __init__(self, detail: str = "Конфлікт даних.") -> None:
        super().__init__(detail=detail, status_code=status.HTTP_409_CONFLICT)


def register_exception_handlers(app: FastAPI) -> None:
    """Реєструє глобальні обробники доменних винятків у FastAPI-застосунку."""

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        """Перетворює доменні винятки AppError на структуровану JSON-відповідь."""
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers or None,
        )
