"""Серверний шаховий рушій на базі python-chess та утиліти контролю часу."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

import chess
import chess.pgn

from app.core.exceptions import BadRequestError
from app.models.game import INITIAL_FEN, GameResult, GameStatus, TerminationReason

_TIME_CONTROL_PATTERN = re.compile(r"^(\d+)\+(\d+)$")


@dataclass(frozen=True, slots=True)
class BoardInfo:
    """Зведена інформація про поточний стан шахівниці та список ходів."""

    moves_san: list[str]
    last_move_san: str | None
    last_move_uci: str | None
    turn: Literal["white", "black"]
    is_check: bool


@dataclass(frozen=True, slots=True)
class MoveEvaluation:
    """Результат валідації та застосування одного ходу на сервері."""

    uci: str
    san: str
    fen: str
    pgn: str
    moves_san: list[str]
    turn: Literal["white", "black"]
    is_check: bool
    is_game_over: bool
    result: GameResult | None
    termination_reason: TerminationReason | None


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Нормалізує об'єкт datetime до часового поясу UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def parse_time_control(time_control: str | None) -> tuple[str | None, int | None, int]:
    """Розбирає рядок контролю часу ('5+0', '3+2', 'unlimited' або None).

    Повертає кортеж: (нормалізований рядок, початковий час у секундах, інкремент у секундах).
    """
    if time_control is None:
        return None, None, 0

    cleaned = time_control.strip().lower()
    if not cleaned:
        return None, None, 0

    if cleaned == "unlimited":
        return "unlimited", None, 0

    match = _TIME_CONTROL_PATTERN.match(cleaned)
    if match is None:
        raise ValueError(
            "Некоректний формат контролю часу. Використовуйте 'M+I' (наприклад '5+0', '3+2') "
            "або 'unlimited'."
        )

    minutes = int(match.group(1))
    increment = int(match.group(2))
    if minutes < 1 or minutes > 180:
        raise ValueError("Базовий час контролю має бути від 1 до 180 хвилин.")
    if increment < 0 or increment > 60:
        raise ValueError("Інкремент контролю часу має бути від 0 до 60 секунд.")

    return f"{minutes}+{increment}", minutes * 60, increment


def reconstruct_board(
    pgn_text: str,
    fallback_fen: str = INITIAL_FEN,
) -> tuple[chess.Board, list[str]]:
    """Відновлює дошку chess.Board зі збереженням історії ходів (move_stack) із PGN."""
    if pgn_text and pgn_text.strip():
        game_node = chess.pgn.read_game(io.StringIO(pgn_text))
        if game_node is not None:
            board = game_node.board()
            moves_san: list[str] = []
            for move in game_node.mainline_moves():
                moves_san.append(board.san(move))
                board.push(move)
            return board, moves_san

    return chess.Board(fallback_fen), []


def build_pgn_text(
    board: chess.Board,
    *,
    white_username: str | None = None,
    black_username: str | None = None,
    result: GameResult | None = None,
) -> str:
    """Формує канонічний текст PGN з історії ходів дошки та заголовків партії."""
    pgn_game = chess.pgn.Game()
    pgn_game.headers["Event"] = "Chess Hub Online"
    pgn_game.headers["Site"] = "Chess Hub"
    pgn_game.headers["White"] = white_username or "?"
    pgn_game.headers["Black"] = black_username or "?"
    pgn_game.headers["Result"] = game_result_to_pgn(result)

    # Якщо партія стартувала з нестандартної позиції, зберігаємо початковий FEN
    root_board = board.root()
    root_fen = root_board.fen()
    if root_fen != INITIAL_FEN:
        pgn_game.setup(root_board)

    node: chess.pgn.GameNode = pgn_game
    for move in board.move_stack:
        node = node.add_variation(move)

    exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
    return pgn_game.accept(exporter).strip()


def game_result_to_pgn(result: GameResult | None) -> str:
    """Перетворює GameResult на стандартний маркер результату PGN."""
    if result == GameResult.WHITE_WIN:
        return "1-0"
    if result == GameResult.BLACK_WIN:
        return "0-1"
    if result == GameResult.DRAW:
        return "1/2-1/2"
    return "*"


def extract_board_info(pgn_text: str, fen: str) -> BoardInfo:
    """Повертає зведену інформацію про поточну позицію, чергу ходу та останній хід."""
    board, moves_san = reconstruct_board(pgn_text=pgn_text, fallback_fen=fen)
    last_move_san = moves_san[-1] if moves_san else None
    last_move_uci = board.move_stack[-1].uci() if board.move_stack else None
    turn: Literal["white", "black"] = "white" if board.turn == chess.WHITE else "black"
    return BoardInfo(
        moves_san=moves_san,
        last_move_san=last_move_san,
        last_move_uci=last_move_uci,
        turn=turn,
        is_check=board.is_check(),
    )


def finalize_pgn_result(
    pgn_text: str,
    fen: str,
    *,
    white_username: str | None,
    black_username: str | None,
    result: GameResult,
) -> str:
    """Оновлює заголовок Result у PGN при достроковому завершенні партії."""
    board, _ = reconstruct_board(pgn_text=pgn_text, fallback_fen=fen)
    return build_pgn_text(
        board,
        white_username=white_username,
        black_username=black_username,
        result=result,
    )


def evaluate_and_apply_move(
    pgn_text: str,
    fen: str,
    *,
    move_uci: str,
    player_color: Literal["white", "black"],
    white_username: str | None = None,
    black_username: str | None = None,
) -> MoveEvaluation:
    """Валідує хід за правилами ФІДЕ, застосовує його та перевіряє завершення партії."""
    board, moves_san = reconstruct_board(pgn_text=pgn_text, fallback_fen=fen)
    current_turn_color: Literal["white", "black"] = (
        "white" if board.turn == chess.WHITE else "black"
    )

    if current_turn_color != player_color:
        raise BadRequestError("Зараз не ваша черга робити хід.")

    try:
        move = chess.Move.from_uci(move_uci.strip().lower())
    except ValueError as exc:
        raise BadRequestError("Некоректний формат ходу UCI.") from exc

    if move not in board.legal_moves:
        raise BadRequestError("Нелегальний хід за правилами шахів.")

    # SAN-нотацію необхідно обчислювати до застосування ходу на дошці
    san = board.san(move)
    board.push(move)
    updated_moves_san = [*moves_san, san]

    result: GameResult | None = None
    termination_reason: TerminationReason | None = None

    if board.is_checkmate():
        result = GameResult.WHITE_WIN if player_color == "white" else GameResult.BLACK_WIN
        termination_reason = TerminationReason.CHECKMATE
    elif board.is_stalemate():
        result = GameResult.DRAW
        termination_reason = TerminationReason.STALEMATE
    elif board.is_insufficient_material():
        result = GameResult.DRAW
        termination_reason = TerminationReason.INSUFFICIENT_MATERIAL
    elif board.is_fifty_moves():
        result = GameResult.DRAW
        termination_reason = TerminationReason.FIFTY_MOVE_RULE
    elif board.is_repetition(3):
        result = GameResult.DRAW
        termination_reason = TerminationReason.THREEFOLD_REPETITION

    is_game_over = result is not None
    next_turn: Literal["white", "black"] = "white" if board.turn == chess.WHITE else "black"
    updated_pgn = build_pgn_text(
        board,
        white_username=white_username,
        black_username=black_username,
        result=result,
    )

    return MoveEvaluation(
        uci=move.uci(),
        san=san,
        fen=board.fen(),
        pgn=updated_pgn,
        moves_san=updated_moves_san,
        turn=next_turn,
        is_check=board.is_check(),
        is_game_over=is_game_over,
        result=result,
        termination_reason=termination_reason,
    )


def compute_live_clocks(
    *,
    status: GameStatus,
    initial_time_seconds: int | None,
    white_time_left_ms: int | None,
    black_time_left_ms: int | None,
    last_move_at: datetime | None,
    turn: Literal["white", "black"],
    now: datetime,
) -> tuple[int | None, int | None]:
    """Обчислює актуальні залишки часу для обох гравців на поточний момент UTC."""
    if initial_time_seconds is None or white_time_left_ms is None or black_time_left_ms is None:
        return white_time_left_ms, black_time_left_ms

    white_ms = max(0, int(white_time_left_ms))
    black_ms = max(0, int(black_time_left_ms))

    if status != GameStatus.ACTIVE or last_move_at is None:
        return white_ms, black_ms

    reference_time = ensure_utc(last_move_at)
    current_time = ensure_utc(now)
    assert reference_time is not None and current_time is not None

    elapsed_ms = max(0, int((current_time - reference_time).total_seconds() * 1000))
    if turn == "white":
        white_ms = max(0, white_ms - elapsed_ms)
    else:
        black_ms = max(0, black_ms - elapsed_ms)

    return white_ms, black_ms
