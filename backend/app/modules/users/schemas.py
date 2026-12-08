"""Pydantic-схеми профілю користувача, оновлення акаунту та статистики."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.modules.auth.utils import (
    normalize_email,
    normalize_username,
    validate_password_strength,
    validate_username,
)


class UserMeResponse(BaseModel):
    """Приватна інформація про профіль поточного користувача."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    email: EmailStr
    is_active: bool
    created_at: datetime


class UserPublicResponse(BaseModel):
    """Публічний профіль гравця без конфіденційних полів."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """Запит на оновлення імені користувача або email."""

    username: str | None = Field(default=None, min_length=3, max_length=32)
    email: EmailStr | None = Field(default=None, max_length=255)

    @field_validator("username")
    @classmethod
    def check_username(cls, value: str | None) -> str | None:
        """Нормалізує та перевіряє формат нового імені користувача."""
        if value is None:
            return None
        normalized = normalize_username(value)
        return validate_username(normalized)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: EmailStr | None) -> str | None:
        """Нормалізує email у нижній регістр."""
        if value is None:
            return None
        return normalize_email(str(value))

    @model_validator(mode="after")
    def check_at_least_one_field(self) -> UserUpdateRequest:
        """Перевіряє, що передано хоча б одне поле для оновлення."""
        if self.username is None and self.email is None:
            raise ValueError("Необхідно вказати хоча б одне поле: username або email.")
        return self


class ChangePasswordRequest(BaseModel):
    """Запит на зміну пароля поточного користувача."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_new_password(cls, value: str) -> str:
        """Валідує складність нового пароля."""
        return validate_password_strength(value)


class UserStatsResponse(BaseModel):
    """Агрегована статистика завершених партій гравця."""

    user_id: UUID
    total_games: int
    wins: int
    losses: int
    draws: int
    win_rate: float
