"""ORM-модель шахової партії та переліки її станів і результатів."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPrimaryKeyMixin, utc_now

if TYPE_CHECKING:
    from app.models.user import User

# Початкова шахова позиція у форматі FEN
INITIAL_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


class GameStatus(StrEnum):
    """Можливі стани життєвого циклу шахової партії."""

    WAITING = "waiting"
    ACTIVE = "active"
    FINISHED = "finished"


class GameResult(StrEnum):
    """Підсумковий результат завершеної партії."""

    WHITE_WIN = "white_win"
    BLACK_WIN = "black_win"
    DRAW = "draw"


class TerminationReason(StrEnum):
    """Причина завершення шахової партії згідно з правилами ФІДЕ та регламентом."""

    CHECKMATE = "checkmate"
    RESIGN = "resign"
    TIMEOUT = "timeout"
    STALEMATE = "stalemate"
    INSUFFICIENT_MATERIAL = "insufficient_material"
    FIFTY_MOVE_RULE = "fifty_move_rule"
    THREEFOLD_REPETITION = "threefold_repetition"
    AGREEMENT = "agreement"


def _enum_values(enum_cls: type[StrEnum]) -> list[str]:
    """Повертає рядкові значення переліку для збереження в БД."""
    return [member.value for member in enum_cls]


class Game(UUIDPrimaryKeyMixin, Base):
    """Модель шахової партії між двома гравцями."""

    __tablename__ = "games"

    white_player_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    black_player_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[GameStatus] = mapped_column(
        SAEnum(
            GameStatus,
            name="game_status",
            values_callable=_enum_values,
        ),
        default=GameStatus.WAITING,
        index=True,
        nullable=False,
    )
    result: Mapped[GameResult | None] = mapped_column(
        SAEnum(
            GameResult,
            name="game_result",
            values_callable=_enum_values,
        ),
        nullable=True,
    )
    termination_reason: Mapped[TerminationReason | None] = mapped_column(
        SAEnum(
            TerminationReason,
            name="termination_reason",
            values_callable=_enum_values,
        ),
        nullable=True,
    )
    fen: Mapped[str] = mapped_column(
        Text,
        default=INITIAL_FEN,
        nullable=False,
    )
    pgn: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False,
    )
    time_control: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    white_player: Mapped[User | None] = relationship(
        "User",
        back_populates="games_as_white",
        foreign_keys=[white_player_id],
        lazy="select",
    )
    black_player: Mapped[User | None] = relationship(
        "User",
        back_populates="games_as_black",
        foreign_keys=[black_player_id],
        lazy="select",
    )

    def __repr__(self) -> str:
        """Повертає коротке текстове представлення партії."""
        return f"<Game id={self.id} status={self.status}>"
