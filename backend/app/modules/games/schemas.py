"""Pydantic-схеми для історії завершених шахових партій."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.game import GameResult, TerminationReason


class GameHistoryItem(BaseModel):
    """Елемент списку завершених партій конкретного гравця."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    player_color: Literal["white", "black"]
    opponent_id: UUID | None
    opponent_username: str | None
    result: GameResult | None
    outcome: Literal["win", "loss", "draw"] | None
    termination_reason: TerminationReason | None
    time_control: str | None
    created_at: datetime
    finished_at: datetime | None


class PaginatedGameHistoryResponse(BaseModel):
    """Пагінована відповідь зі списком завершених партій."""

    items: list[GameHistoryItem]
    total: int
    limit: int
    offset: int
