"""Інтеграційні WebSocket-тести мультиплеєра, таймерів, здачі, нічиєї та reconnect."""

import asyncio
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from starlette.websockets import WebSocketDisconnect

from app.core.database import get_db
from app.core.dependencies import get_session_factory
from app.main import app
from app.models import Base
from app.models.base import utc_now
from app.modules.games.repository import GameRepository


@pytest.fixture
def ws_env(tmp_path: Path):
    """Створює окрему файлову SQLite БД і TestClient для реальних WebSocket-сценаріїв."""
    db_file = tmp_path / "ws_test.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"

    engine = create_async_engine(
        db_url,
        echo=False,
        poolclass=NullPool,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async def _init_tables() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init_tables())

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    async def override_get_db() -> AsyncGenerator[AsyncSession]:
        async with session_factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_factory] = lambda: session_factory

    with TestClient(app) as client:
        yield client, session_factory

    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def _register_sync(
    client: TestClient,
    *,
    username: str,
    email: str,
    password: str = "Password123",
) -> dict[str, Any]:
    """Реєструє тестового користувача через синхронний TestClient."""
    resp = client.post(
        "/api/v1/auth/register",
        json={"username": username, "email": email, "password": password},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _create_and_start_game(
    client: TestClient,
    white_token: str,
    black_token: str,
    *,
    time_control: str = "5+0",
) -> dict[str, Any]:
    """Створює партію за білих і приєднує другого гравця за чорних."""
    create_resp = client.post(
        "/api/v1/games",
        headers={"Authorization": f"Bearer {white_token}"},
        json={"time_control": time_control, "color": "white", "is_public": True},
    )
    assert create_resp.status_code == 201, create_resp.text
    game = create_resp.json()

    join_resp = client.post(
        f"/api/v1/games/{game['id']}/join",
        headers={"Authorization": f"Bearer {black_token}"},
    )
    assert join_resp.status_code == 200, join_resp.text
    return join_resp.json()


def test_ws_auth_and_participant_rejection(ws_env) -> None:
    """Перевіряє коди закриття WS при відсутності/невалідності токена та для сторонніх."""
    client, _ = ws_env
    white = _register_sync(client, username="WhiteAuth", email="w_auth@example.com")
    black = _register_sync(client, username="BlackAuth", email="b_auth@example.com")
    stranger = _register_sync(client, username="StrangerAuth", email="s_auth@example.com")
    game = _create_and_start_game(client, white["access_token"], black["access_token"])

    # Без токена -> 4001
    with (
        pytest.raises(WebSocketDisconnect) as exc_no_token,
        client.websocket_connect(f"/ws/games/{game['id']}") as ws,
    ):
        ws.receive_json()
    assert exc_no_token.value.code == 4001

    # Невалідний токен -> 4001
    with (
        pytest.raises(WebSocketDisconnect) as exc_bad_token,
        client.websocket_connect(f"/ws/games/{game['id']}?token=invalid.jwt.token") as ws,
    ):
        ws.receive_json()
    assert exc_bad_token.value.code == 4001

    # Сторонній користувач -> 4003
    with (
        pytest.raises(WebSocketDisconnect) as exc_stranger,
        client.websocket_connect(
            f"/ws/games/{game['id']}?token={stranger['access_token']}"
        ) as ws,
    ):
        ws.receive_json()
    assert exc_stranger.value.code == 4003

    # Неіснуюча партія -> 4004
    with (
        pytest.raises(WebSocketDisconnect) as exc_missing,
        client.websocket_connect(
            f"/ws/games/{uuid4()}?token={white['access_token']}"
        ) as ws,
    ):
        ws.receive_json()
    assert exc_missing.value.code == 4004


def test_ws_checkmate_updates_db_stats_and_history(ws_env) -> None:
    """Перевіряє гру по WS до дитячого мату, помилки ходів і оновлення статистики/історії."""
    client, _ = ws_env
    white = _register_sync(client, username="WhiteMat", email="w_mat@example.com")
    black = _register_sync(client, username="BlackMat", email="b_mat@example.com")
    game = _create_and_start_game(
        client,
        white["access_token"],
        black["access_token"],
        time_control="unlimited",
    )

    with client.websocket_connect(
        f"/ws/games/{game['id']}?token={white['access_token']}"
    ) as ws_w:
        sync_w = ws_w.receive_json()
        assert sync_w["type"] == "state_sync"
        assert sync_w["game"]["status"] == "active"

        with client.websocket_connect(
            f"/ws/games/{game['id']}?token={black['access_token']}"
        ) as ws_b:
            conn_msg = ws_w.receive_json()
            assert conn_msg["type"] == "player_connected"
            assert conn_msg["color"] == "black"

            sync_b = ws_b.receive_json()
            assert sync_b["type"] == "state_sync"
            assert sync_b["connected_players"] == {"white": True, "black": True}

            # Ping / Pong
            ws_w.send_json({"type": "ping"})
            pong = ws_w.receive_json()
            assert pong["type"] == "pong"

            # Спроба чорних походити не в свою чергу має повернути error лише чорним
            ws_b.send_json({"type": "make_move", "uci": "e7e5"})
            err_turn = ws_b.receive_json()
            assert err_turn["type"] == "error"

            # Нелегальний хід білих
            ws_w.send_json({"type": "make_move", "from_square": "e2", "to_square": "e5"})
            err_illegal = ws_w.receive_json()
            assert err_illegal["type"] == "error"

            # Програємо дитячий мат
            sequence = [
                (ws_w, {"type": "make_move", "uci": "e2e4"}),
                (ws_b, {"type": "make_move", "uci": "e7e5"}),
                (ws_w, {"type": "make_move", "uci": "f1c4"}),
                (ws_b, {"type": "make_move", "uci": "b8c6"}),
                (ws_w, {"type": "make_move", "uci": "d1h5"}),
                (ws_b, {"type": "make_move", "uci": "g8f6"}),
                (ws_w, {"type": "make_move", "from_square": "h5", "to_square": "f7"}),
            ]
            for sender_ws, payload in sequence:
                sender_ws.send_json(payload)
                msg_w = ws_w.receive_json()
                msg_b = ws_b.receive_json()
                assert msg_w["type"] == "move_made"
                assert msg_b["type"] == "move_made"

            over_w = ws_w.receive_json()
            over_b = ws_b.receive_json()
            assert over_w["type"] == "game_over"
            assert over_b["type"] == "game_over"
            assert over_w["result"] == "white_win"
            assert over_w["termination_reason"] == "checkmate"

    # Перевіряємо, що статистика та історія Етапу 2 одразу враховують зіграну партію
    w_stats = client.get(
        "/api/v1/users/me/stats",
        headers={"Authorization": f"Bearer {white['access_token']}"},
    ).json()
    assert w_stats["total_games"] == 1
    assert w_stats["wins"] == 1
    assert w_stats["win_rate"] == 100.0

    b_history = client.get(
        "/api/v1/users/me/games",
        headers={"Authorization": f"Bearer {black['access_token']}"},
    ).json()
    assert b_history["total"] == 1
    assert b_history["items"][0]["player_color"] == "black"
    assert b_history["items"][0]["outcome"] == "loss"
    assert b_history["items"][0]["termination_reason"] == "checkmate"
    assert b_history["items"][0]["opponent_username"] == "WhiteMat"


def test_ws_resign_and_draw_workflow(ws_env) -> None:
    """Перевіряє здачу (resign), відхилення та прийняття нічиєї через WebSocket."""
    client, _ = ws_env
    white = _register_sync(client, username="WhiteDraw", email="w_draw@example.com")
    black = _register_sync(client, username="BlackDraw", email="b_draw@example.com")

    # Сценарій 1: Пропозиція нічиєї -> відхилення -> прийняття нової пропозиції
    game1 = _create_and_start_game(client, white["access_token"], black["access_token"])
    with client.websocket_connect(
        f"/ws/games/{game1['id']}?token={white['access_token']}"
    ) as ws_w:
        assert ws_w.receive_json()["type"] == "state_sync"
        with client.websocket_connect(
            f"/ws/games/{game1['id']}?token={black['access_token']}"
        ) as ws_b:
            assert ws_w.receive_json()["type"] == "player_connected"
            assert ws_b.receive_json()["type"] == "state_sync"

            ws_w.send_json({"type": "offer_draw"})
            assert ws_w.receive_json()["type"] == "draw_offered"
            assert ws_b.receive_json()["type"] == "draw_offered"

            # Гравець не може прийняти власну пропозицію нічиєї
            ws_w.send_json({"type": "accept_draw"})
            assert ws_w.receive_json()["type"] == "error"

            # Чорний відхиляє нічию
            ws_b.send_json({"type": "decline_draw"})
            assert ws_w.receive_json()["type"] == "draw_declined"
            assert ws_b.receive_json()["type"] == "draw_declined"

            # Чорний пропонує нічию, білий приймає
            ws_b.send_json({"type": "offer_draw"})
            assert ws_w.receive_json()["type"] == "draw_offered"
            assert ws_b.receive_json()["type"] == "draw_offered"

            ws_w.send_json({"type": "accept_draw"})
            over_w = ws_w.receive_json()
            over_b = ws_b.receive_json()
            assert over_w["type"] == "game_over"
            assert over_b["type"] == "game_over"
            assert over_w["result"] == "draw"
            assert over_w["termination_reason"] == "agreement"

    # Сценарій 2: Здача білого гравця
    game2 = _create_and_start_game(client, white["access_token"], black["access_token"])
    with client.websocket_connect(
        f"/ws/games/{game2['id']}?token={white['access_token']}"
    ) as ws_w:
        assert ws_w.receive_json()["type"] == "state_sync"
        with client.websocket_connect(
            f"/ws/games/{game2['id']}?token={black['access_token']}"
        ) as ws_b:
            assert ws_w.receive_json()["type"] == "player_connected"
            assert ws_b.receive_json()["type"] == "state_sync"

            ws_w.send_json({"type": "resign"})
            over_w = ws_w.receive_json()
            over_b = ws_b.receive_json()
            assert over_w["type"] == "game_over"
            assert over_w["result"] == "black_win"
            assert over_w["termination_reason"] == "resign"
            assert over_b["termination_reason"] == "resign"


def test_ws_reconnect_restores_state(ws_env) -> None:
    """Перевіряє відключення та повторне підключення гравця зі збереженням позиції і таймерів."""
    client, _ = ws_env
    white = _register_sync(client, username="WhiteReconn", email="w_rec@example.com")
    black = _register_sync(client, username="BlackReconn", email="b_rec@example.com")
    game = _create_and_start_game(
        client,
        white["access_token"],
        black["access_token"],
        time_control="3+2",
    )

    with client.websocket_connect(
        f"/ws/games/{game['id']}?token={white['access_token']}"
    ) as ws_w:
        assert ws_w.receive_json()["type"] == "state_sync"

        # Чорний підключається, робить хід після білих, а потім перепідключається
        with client.websocket_connect(
            f"/ws/games/{game['id']}?token={black['access_token']}"
        ) as ws_b:
            assert ws_w.receive_json()["type"] == "player_connected"
            assert ws_b.receive_json()["type"] == "state_sync"

            ws_w.send_json({"type": "make_move", "uci": "e2e4"})
            assert ws_w.receive_json()["type"] == "move_made"
            assert ws_b.receive_json()["type"] == "move_made"

        # Після закриття сокета чорних білий отримує player_disconnected
        disconn_msg = ws_w.receive_json()
        assert disconn_msg["type"] == "player_disconnected"
        assert disconn_msg["color"] == "black"

        # Повторне підключення чорних повертає актуальний стан і хід e4
        with client.websocket_connect(
            f"/ws/games/{game['id']}?token={black['access_token']}"
        ) as ws_b_reconnected:
            assert ws_w.receive_json()["type"] == "player_connected"
            sync_again = ws_b_reconnected.receive_json()
            assert sync_again["type"] == "state_sync"
            assert sync_again["game"]["moves_san"] == ["e4"]
            assert sync_again["game"]["turn"] == "black"
            assert sync_again["game"]["increment_seconds"] == 2


def test_ws_server_timeout_auto_finishes_game(ws_env) -> None:
    """Перевіряє автоматичне завершення партії сервером при вичерпанні часу (timeout)."""
    client, session_factory = ws_env
    white = _register_sync(client, username="WhiteTime", email="w_time@example.com")
    black = _register_sync(client, username="BlackTime", email="b_time@example.com")
    game = _create_and_start_game(
        client,
        white["access_token"],
        black["access_token"],
        time_control="1+0",
    )

    # Встановлюємо короткий залишок часу білим (200 мс) для швидкого тестування таймера
    async def _shorten_white_clock() -> None:
        async with session_factory() as session:
            repo = GameRepository(session)
            db_game = await repo.get_by_id(UUID(game["id"]))
            assert db_game is not None
            await repo.update_game_state(
                db_game,
                white_time_left_ms=200,
                last_move_at=utc_now(),
            )

    asyncio.run(_shorten_white_clock())

    with client.websocket_connect(
        f"/ws/games/{game['id']}?token={white['access_token']}"
    ) as ws_w:
        sync_msg = ws_w.receive_json()
        assert sync_msg["type"] == "state_sync"

        # Серверний фоновий таймер має автоматично надіслати game_over з timeout
        timeout_msg = ws_w.receive_json()
        assert timeout_msg["type"] == "game_over"
        assert timeout_msg["result"] == "black_win"
        assert timeout_msg["termination_reason"] == "timeout"
        assert timeout_msg["game"]["white_time_left_ms"] == 0

    # Перевіряємо, що таймаут збережено у БД та відображено в статистиці чорного гравця
    b_stats = client.get(
        "/api/v1/users/me/stats",
        headers={"Authorization": f"Bearer {black['access_token']}"},
    ).json()
    assert b_stats["total_games"] == 1
    assert b_stats["wins"] == 1
