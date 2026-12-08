"""Pydantic-схеми запитів і відповідей для модуля автентифікації."""

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.modules.auth.utils import (
    normalize_email,
    normalize_identifier,
    normalize_username,
    validate_password_strength,
    validate_username,
)
from app.modules.users.schemas import UserMeResponse


class RegisterRequest(BaseModel):
    """Запит на реєстрацію нового користувача."""

    username: str = Field(min_length=3, max_length=32)
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def check_username(cls, value: str) -> str:
        """Нормалізує та валідує ім'я користувача."""
        return validate_username(normalize_username(value))

    @field_validator("email")
    @classmethod
    def check_email(cls, value: EmailStr) -> str:
        """Приводить email до нижнього регістру."""
        return normalize_email(str(value))

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        """Перевіряє складність пароля."""
        return validate_password_strength(value)


class LoginRequest(BaseModel):
    """Запит на вхід за email або іменем користувача."""

    identifier: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("identifier")
    @classmethod
    def check_identifier(cls, value: str) -> str:
        """Нормалізує ідентифікатор перед пошуком у БД."""
        return normalize_identifier(value)


class RefreshRequest(BaseModel):
    """Запит на оновлення пари JWT-токенів за refresh-токеном."""

    refresh_token: str = Field(min_length=1)


class TokenResponse(BaseModel):
    """Відповідь із парою JWT-токенів."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthResponse(TokenResponse):
    """Відповідь після успішної реєстрації або входу з даними користувача."""

    user: UserMeResponse


class LogoutResponse(BaseModel):
    """Підтвердження завершення сесії користувача."""

    detail: str
