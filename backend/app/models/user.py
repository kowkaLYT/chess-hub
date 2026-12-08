"""ORM-модель користувача системи Chess Hub."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.game import Game


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Модель облікового запису гравця."""

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        index=True,
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )

    games_as_white: Mapped[list[Game]] = relationship(
        "Game",
        back_populates="white_player",
        foreign_keys="Game.white_player_id",
        lazy="select",
    )
    games_as_black: Mapped[list[Game]] = relationship(
        "Game",
        back_populates="black_player",
        foreign_keys="Game.black_player_id",
        lazy="select",
    )

    def __repr__(self) -> str:
        """Повертає коротке текстове представлення користувача."""
        return f"<User id={self.id} username={self.username!r}>"
