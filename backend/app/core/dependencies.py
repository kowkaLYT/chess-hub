"""Залежності FastAPI (DI) для сервісів, репозиторіїв і поточного користувача."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import check_db_connection, get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token

if TYPE_CHECKING:
    from app.models.user import User
    from app.modules.auth.service import AuthService
    from app.modules.games.repository import GameRepository
    from app.modules.users.repository import UserRepository
    from app.modules.users.service import UserService

# Необов'язкова автоперевірка заголовка дозволяє повертати єдину локалізовану помилку 401
bearer_scheme = HTTPBearer(auto_error=False)


def get_user_repository(db: AsyncSession = Depends(get_db)) -> UserRepository:
    """Створює репозиторій користувачів для поточної сесії БД."""
    from app.modules.users.repository import UserRepository

    return UserRepository(db)


def get_game_repository(db: AsyncSession = Depends(get_db)) -> GameRepository:
    """Створює репозиторій шахових партій для поточної сесії БД."""
    from app.modules.games.repository import GameRepository

    return GameRepository(db)


def get_auth_service(
    user_repository: UserRepository = Depends(get_user_repository),
) -> AuthService:
    """Створює сервіс автентифікації з інжектованим репозиторієм користувачів."""
    from app.modules.auth.service import AuthService

    return AuthService(user_repository)


def get_user_service(
    user_repository: UserRepository = Depends(get_user_repository),
    game_repository: GameRepository = Depends(get_game_repository),
) -> UserService:
    """Створює сервіс користувачів із репозиторіями профілів і партій."""
    from app.modules.users.service import UserService

    return UserService(user_repository=user_repository, game_repository=game_repository)


async def verify_db_health(db: AsyncSession = Depends(get_db)) -> bool:
    """Перевіряє стан підключення до бази даних для healthcheck-ендпоінта."""
    return await check_db_connection(db)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    user_repository: UserRepository = Depends(get_user_repository),
) -> User:
    """Отримує користувача за валідним Bearer access-токеном."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Необхідний Bearer-токен доступу.")

    payload = decode_token(credentials.credentials, expected_type="access")
    subject = payload.get("sub")
    if not subject:
        raise UnauthorizedError("У токені відсутній ідентифікатор користувача.")

    try:
        user_id = UUID(str(subject))
    except ValueError as exc:
        raise UnauthorizedError("Некоректний ідентифікатор користувача в токені.") from exc

    user = await user_repository.get_by_id(user_id)
    if user is None:
        raise UnauthorizedError("Користувача не знайдено.")

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Перевіряє, що автентифікований користувач є активним."""
    if not current_user.is_active:
        raise ForbiddenError("Акаунт користувача деактивовано.")
    return current_user
