"""Модульні тести серверного шахового рушія на базі python-chess."""

import chess
import pytest

from app.core.exceptions import BadRequestError
from app.models.game import INITIAL_FEN, GameResult, TerminationReason
from app.modules.games.chess_engine import (
    build_pgn_text,
    evaluate_and_apply_move,
    parse_time_control,
)


def test_parse_time_control_variants() -> None:
    """Перевіряє коректний розбір форматів контролю часу та помилки валідації."""
    assert parse_time_control("5+0") == ("5+0", 300, 0)
    assert parse_time_control(" 3+2 ") == ("3+2", 180, 2)
    assert parse_time_control("unlimited") == ("unlimited", None, 0)
    assert parse_time_control(None) == (None, None, 0)

    with pytest.raises(ValueError):
        parse_time_control("0+5")
    with pytest.raises(ValueError):
        parse_time_control("blitz")


def test_legal_illegal_moves_and_turn_validation() -> None:
    """Перевіряє валідацію легальних, нелегальних ходів та черговості ходу."""
    step1 = evaluate_and_apply_move(
        "",
        INITIAL_FEN,
        move_uci="e2e4",
        player_color="white",
        white_username="White",
        black_username="Black",
    )
    assert step1.san == "e4"
    assert step1.turn == "black"
    assert not step1.is_game_over

    # Повторний хід білих у хід чорних має бути відхилений
    with pytest.raises(BadRequestError):
        evaluate_and_apply_move(
            step1.pgn,
            step1.fen,
            move_uci="d2d4",
            player_color="white",
        )

    # Нелегальний хід конем на зайняту чи недоступну клітинку має бути відхилений
    with pytest.raises(BadRequestError):
        evaluate_and_apply_move(
            step1.pgn,
            step1.fen,
            move_uci="g8g6",
            player_color="black",
        )


def test_castling_en_passant_and_pawn_promotion() -> None:
    """Перевіряє спеціальні правила ФІДЕ: рокірування, en passant і перетворення пішака."""
    # Рокірування білих у короткий бік (e1g1)
    castling_fen = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
    castling = evaluate_and_apply_move(
        "",
        castling_fen,
        move_uci="e1g1",
        player_color="white",
    )
    assert castling.san == "O-O"
    assert "RK1" in castling.fen

    # Взяття на проході (en passant)
    ep_fen = "rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3"
    ep = evaluate_and_apply_move(
        "",
        ep_fen,
        move_uci="e5d6",
        player_color="white",
    )
    assert ep.san == "exd6"

    # Перетворення пішака у ферзя з оголошенням шаху
    promo_fen = "7k/4P3/8/8/8/8/8/4K3 w - - 0 1"
    promo = evaluate_and_apply_move(
        "",
        promo_fen,
        move_uci="e7e8q",
        player_color="white",
    )
    assert promo.san.startswith("e8=Q")
    assert promo.is_check is True


def test_checkmate_and_stalemate_detection() -> None:
    """Перевіряє автоматичне визначення мату та пату."""
    # Дитячий мат на 4-му ході білих (Qxf7#)
    pgn = ""
    fen = INITIAL_FEN
    moves = [
        ("white", "e2e4"),
        ("black", "e7e5"),
        ("white", "f1c4"),
        ("black", "b8c6"),
        ("white", "d1h5"),
        ("black", "g8f6"),
        ("white", "h5f7"),
    ]
    last_eval = None
    for color, uci in moves:
        last_eval = evaluate_and_apply_move(pgn, fen, move_uci=uci, player_color=color)
        pgn = last_eval.pgn
        fen = last_eval.fen

    assert last_eval is not None
    assert last_eval.is_game_over is True
    assert last_eval.result == GameResult.WHITE_WIN
    assert last_eval.termination_reason == TerminationReason.CHECKMATE
    assert last_eval.san == "Qxf7#"
    assert '[Result "1-0"]' in last_eval.pgn

    # Пат: чорний король на h8, білий король на f7, білий ферзь іде на g6
    stalemate_fen = "7k/5K2/8/8/8/8/8/6Q1 w - - 0 1"
    stalemate_eval = evaluate_and_apply_move(
        "",
        stalemate_fen,
        move_uci="g1g6",
        player_color="white",
    )
    assert stalemate_eval.is_game_over is True
    assert stalemate_eval.result == GameResult.DRAW
    assert stalemate_eval.termination_reason == TerminationReason.STALEMATE


def test_insufficient_material_and_fifty_move_rule() -> None:
    """Перевіряє нічию через недостатність матеріалу та правило 50 ходів."""
    # Після взяття останнього пішака залишаються лише королі
    insuff_fen = "k7/8/8/8/8/8/4p3/4K3 w - - 0 1"
    insuff_eval = evaluate_and_apply_move(
        "",
        insuff_fen,
        move_uci="e1e2",
        player_color="white",
    )
    assert insuff_eval.is_game_over is True
    assert insuff_eval.result == GameResult.DRAW
    assert insuff_eval.termination_reason == TerminationReason.INSUFFICIENT_MATERIAL

    # На 100-му півході (halfmove_clock == 99 -> 100) спрацьовує правило 50 ходів
    fifty_fen = "4k3/8/8/8/8/8/8/R3K3 w - - 99 60"
    fifty_eval = evaluate_and_apply_move(
        "",
        fifty_fen,
        move_uci="a1a2",
        player_color="white",
    )
    assert fifty_eval.is_game_over is True
    assert fifty_eval.result == GameResult.DRAW
    assert fifty_eval.termination_reason == TerminationReason.FIFTY_MOVE_RULE


def test_threefold_repetition_via_pgn_reconstruction() -> None:
    """Перевіряє фіксацію триразового повторення позиції при відновленні з PGN."""
    board = chess.Board()
    # Повторюємо маневр конями так, щоб стартова позиція виникла 3 рази
    pgn = build_pgn_text(board, white_username="W", black_username="B")
    fen = board.fen()

    cycle = [
        ("white", "g1f3"),
        ("black", "g8f6"),
        ("white", "f3g1"),
        ("black", "f6g8"),
        ("white", "g1f3"),
        ("black", "g8f6"),
        ("white", "f3g1"),
        ("black", "f6g8"),
    ]

    result_eval = None
    for color, uci in cycle:
        result_eval = evaluate_and_apply_move(
            pgn,
            fen,
            move_uci=uci,
            player_color=color,
            white_username="W",
            black_username="B",
        )
        pgn = result_eval.pgn
        fen = result_eval.fen

    assert result_eval is not None
    assert result_eval.is_game_over is True
    assert result_eval.result == GameResult.DRAW
    assert result_eval.termination_reason == TerminationReason.THREEFOLD_REPETITION
