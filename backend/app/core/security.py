"""Засоби безпеки: хешування паролів Argon2 та робота з JWT-токенами."""

from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID, uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.exceptions import UnauthorizedError

TokenType = Literal["access", "refresh"]

# Використовуємо рекомендований Argon2-хешер pwdlib (сумісний з Python 3.14)
_password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Повертає Argon2-хеш для відкритого пароля."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Перевіряє відповідність відкритого пароля збереженому Argon2-хешу."""
    return _password_hasher.verify(plain_password, hashed_password)


def _create_token(
    subject: str | UUID,
    token_type: TokenType,
    expires_delta: timedelta,
) -> str:
    """Створює підписаний JWT-токен із типом, ідентифікатором і часом життя."""
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        "jti": str(uuid4()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: str | UUID) -> str:
    """Генерує короткоживучий access-токен для користувача."""
    return _create_token(
        subject=user_id,
        token_type="access",
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(user_id: str | UUID) -> str:
    """Генерує довгоживучий refresh-токен для оновлення сесії."""
    return _create_token(
        subject=user_id,
        token_type="refresh",
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    """Валідує JWT-токен, перевіряє підпис, термін дії та очікуваний тип токена."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "type", "exp", "iat"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Термін дії токена вичерпано.") from exc
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Недійсний токен автентифікації.") from exc

    if payload.get("type") != expected_type:
        raise UnauthorizedError("Невідповідний тип токена автентифікації.")

    return payload
