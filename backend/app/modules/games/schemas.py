"""Pydantic-схеми для історії партій, лобі, кімнат і WebSocket-повідомлень."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.game import GameResult, GameStatus, TerminationReason
from app.modules.games.chess_engine import parse_time_control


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


class GamePlayerInfo(BaseModel):
    """Короткі публічні дані гравця у кімнаті або лобі."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str


class CreateGameRequest(BaseModel):
    """Запит на створення нової ігрової кімнати."""

    time_control: str | None = Field(default="5+0", max_length=32)
    color: Literal["white", "black", "random"] = "random"
    is_public: bool = True

    @field_validator("time_control")
    @classmethod
    def validate_time_control(cls, value: str | None) -> str | None:
        """Перевіряє та нормалізує формат контролю часу."""
        normalized, _, _ = parse_time_control(value)
        return normalized


class LobbyGameItem(BaseModel):
    """Елемент списку відкритих кімнат у публічному лобі."""

    id: UUID
    invite_code: str
    creator: GamePlayerInfo | None
    available_color: Literal["white", "black"]
    time_control: str | None
    initial_time_seconds: int | None
    increment_seconds: int
    created_at: datetime


class PaginatedLobbyResponse(BaseModel):
    """Пагінована відповідь зі списком відкритих кімнат лобі."""

    items: list[LobbyGameItem]
    total: int
    limit: int
    offset: int


class GameStateResponse(BaseModel):
    """Повний поточний стан шахової партії для клієнта та reconnect."""

    id: UUID
    invite_code: str
    invite_path: str
    is_public: bool
    status: GameStatus
    white_player: GamePlayerInfo | None
    black_player: GamePlayerInfo | None
    created_by_id: UUID | None
    fen: str
    pgn: str
    moves_san: list[str]
    last_move_san: str | None
    last_move_uci: str | None
    turn: Literal["white", "black"]
    is_check: bool
    time_control: str | None
    initial_time_seconds: int | None
    increment_seconds: int
    white_time_left_ms: int | None
    black_time_left_ms: int | None
    draw_offered_by: Literal["white", "black"] | None
    result: GameResult | None
    termination_reason: TerminationReason | None
    created_at: datetime
    started_at: datetime | None
    last_move_at: datetime | None
    finished_at: datetime | None
    server_time: datetime


class WSIncomingMessage(BaseModel):
    """Вхідна WebSocket-команда від підключеного гравця."""

    type: Literal[
        "make_move",
        "resign",
        "offer_draw",
        "accept_draw",
        "decline_draw",
        "ping",
        "sync",
    ]
    uci: str | None = None
    from_square: str | None = Field(default=None, min_length=2, max_length=2)
    to_square: str | None = Field(default=None, min_length=2, max_length=2)
    promotion: Literal["q", "r", "b", "n", "Q", "R", "B", "N"] | None = None

    @model_validator(mode="after")
    def validate_move_fields(self) -> WSIncomingMessage:
        """Перевіряє наявність координат ходу для команди make_move."""
        if self.type == "make_move":
            has_uci = bool(self.uci and self.uci.strip())
            has_squares = bool(self.from_square and self.to_square)
            if not has_uci and not has_squares:
                raise ValueError(
                    "Для команди make_move потрібно передати uci або пару from_square/to_square."
                )
        return self

    def extract_uci(self) -> str:
        """Повертає нормалізований рядок ходу у форматі UCI."""
        if self.uci and self.uci.strip():
            return self.uci.strip().lower()
        assert self.from_square is not None and self.to_square is not None
        promotion_part = self.promotion.lower() if self.promotion else ""
        return f"{self.from_square.lower()}{self.to_square.lower()}{promotion_part}"
