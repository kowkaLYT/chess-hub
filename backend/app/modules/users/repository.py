"""Репозиторій доступу до даних користувачів у базі даних."""

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    """Інкапсулює CRUD- та пошукові запити до таблиці `users`."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_by_id(self, user_id: UUID) -> User | None:
        """Шукає користувача за первинним ключем UUID."""
        stmt = select(User).where(User.id == user_id)
        return (await self._db.execute(stmt)).scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        """Шукає користувача за email (у нижньому регістрі)."""
        stmt = select(User).where(func.lower(User.email) == email.strip().lower())
        return (await self._db.execute(stmt)).scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        """Шукає користувача за іменем без урахування регістру."""
        stmt = select(User).where(func.lower(User.username) == username.strip().lower())
        return (await self._db.execute(stmt)).scalar_one_or_none()

    async def get_by_identifier(self, identifier: str) -> User | None:
        """Шукає користувача за email або username."""
        cleaned = identifier.strip()
        if "@" in cleaned:
            return await self.get_by_email(cleaned)
        return await self.get_by_username(cleaned)

    async def exists_by_email(self, email: str, exclude_user_id: UUID | None = None) -> bool:
        """Перевіряє, чи зайнятий email іншим користувачем."""
        stmt = select(User.id).where(func.lower(User.email) == email.strip().lower())
        if exclude_user_id is not None:
            stmt = stmt.where(User.id != exclude_user_id)
        return (await self._db.execute(stmt)).scalar_one_or_none() is not None

    async def exists_by_username(
        self,
        username: str,
        exclude_user_id: UUID | None = None,
    ) -> bool:
        """Перевіряє, чи зайняте ім'я користувача іншим акаунтом."""
        stmt = select(User.id).where(func.lower(User.username) == username.strip().lower())
        if exclude_user_id is not None:
            stmt = stmt.where(User.id != exclude_user_id)
        return (await self._db.execute(stmt)).scalar_one_or_none() is not None

    async def create(self, username: str, email: str, hashed_password: str) -> User:
        """Створює нового користувача та фіксує запис у БД."""
        user = User(
            username=username,
            email=email,
            hashed_password=hashed_password,
        )
        self._db.add(user)
        await self._db.commit()
        await self._db.refresh(user)
        return user

    async def update(self, user: User, **fields: Any) -> User:
        """Оновлює вказані поля користувача та зберігає зміни в БД."""
        for key, value in fields.items():
            setattr(user, key, value)
        await self._db.commit()
        await self._db.refresh(user)
        return user

    async def deactivate(self, user: User) -> User:
        """Деактивує обліковий запис користувача (is_active = False)."""
        user.is_active = False
        await self._db.commit()
        await self._db.refresh(user)
        return user
