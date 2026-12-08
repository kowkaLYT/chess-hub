"""Інтеграційні тести профілів користувачів, статистики та історії партій."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.game import Game, GameResult, GameStatus, TerminationReason
from tests.conftest import auth_headers, register_user


async def test_get_and_update_my_profile(client: AsyncClient) -> None:
    """Перевіряє перегляд і редагування власного профілю, включно з конфліктом 409."""
    player1 = await register_user(
        client,
        username="PlayerOne",
        email="p1@example.com",
        password="Password123",
    )
    await register_user(
        client,
        username="PlayerTwo",
        email="p2@example.com",
        password="Password123",
    )

    me_resp = await client.get(
        "/api/v1/users/me",
        headers=auth_headers(player1["access_token"]),
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == "PlayerOne"
    assert "hashed_password" not in me_resp.json()

    # Успішне оновлення username та email
    patch_resp = await client.patch(
        "/api/v1/users/me",
        headers=auth_headers(player1["access_token"]),
        json={"username": "PlayerOneUpdated", "email": "NEW_P1@example.com"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["username"] == "PlayerOneUpdated"
    assert patch_resp.json()["email"] == "new_p1@example.com"

    # Конфлікт при спробі зайняти username чи email іншого гравця
    conflict_username = await client.patch(
        "/api/v1/users/me",
        headers=auth_headers(player1["access_token"]),
        json={"username": "playertwo"},
    )
    assert conflict_username.status_code == 409

    conflict_email = await client.patch(
        "/api/v1/users/me",
        headers=auth_headers(player1["access_token"]),
        json={"email": "p2@example.com"},
    )
    assert conflict_email.status_code == 409


async def test_change_password_and_deactivate_account(client: AsyncClient) -> None:
    """Перевіряє зміну пароля та деактивацію акаунту користувача."""
    user_data = await register_user(
        client,
        username="Capablanca",
        email="capa@example.com",
        password="OldPassword1",
    )
    headers = auth_headers(user_data["access_token"])

    # Хибний поточний пароль має повертати 400 Bad Request
    wrong_current = await client.put(
        "/api/v1/users/me/password",
        headers=headers,
        json={"current_password": "WrongPassword1", "new_password": "NewPassword2"},
    )
    assert wrong_current.status_code == 400

    # Успішна зміна пароля
    change_ok = await client.put(
        "/api/v1/users/me/password",
        headers=headers,
        json={"current_password": "OldPassword1", "new_password": "NewPassword2"},
    )
    assert change_ok.status_code == 204

    # Старий пароль більше не працює, а новий приймається
    old_login = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "capa@example.com", "password": "OldPassword1"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "capa@example.com", "password": "NewPassword2"},
    )
    assert new_login.status_code == 200

    # Деактивація акаунту
    delete_resp = await client.delete(
        "/api/v1/users/me",
        headers=auth_headers(new_login.json()["access_token"]),
    )
    assert delete_resp.status_code == 204

    # Повторний доступ і вхід для деактивованого акаунту заборонені (403)
    me_after_delete = await client.get(
        "/api/v1/users/me",
        headers=auth_headers(new_login.json()["access_token"]),
    )
    assert me_after_delete.status_code == 403

    login_after_delete = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "capa@example.com", "password": "NewPassword2"},
    )
    assert login_after_delete.status_code == 403


async def test_public_profiles_and_not_found(client: AsyncClient) -> None:
    """Перевіряє публічні ендпоінти профілю та приховування email."""
    user_data = await register_user(
        client,
        username="Nakamura",
        email="hikaru@example.com",
        password="Password123",
    )
    user_id = user_data["user"]["id"]

    by_id = await client.get(f"/api/v1/users/{user_id}")
    assert by_id.status_code == 200
    assert by_id.json()["username"] == "Nakamura"
    assert "email" not in by_id.json()

    by_username = await client.get("/api/v1/users/by-username/nakamura")
    assert by_username.status_code == 200
    assert by_username.json()["id"] == user_id
    assert "email" not in by_username.json()

    not_found_id = await client.get(f"/api/v1/users/{uuid4()}")
    assert not_found_id.status_code == 404

    not_found_username = await client.get("/api/v1/users/by-username/nonexistent")
    assert not_found_username.status_code == 404


async def test_user_stats_and_paginated_game_history(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """Перевіряє підрахунок статистики та пагіновану історію лише завершених партій."""
    alice = await register_user(
        client,
        username="AliceChess",
        email="alice@example.com",
        password="Password123",
    )
    bob = await register_user(
        client,
        username="BobChess",
        email="bob@example.com",
        password="Password123",
    )
    alice_id = UUID(alice["user"]["id"])
    bob_id = UUID(bob["user"]["id"])

    # При відсутності зіграних партій win_rate має дорівнювати 0.0
    empty_stats = await client.get(
        "/api/v1/users/me/stats",
        headers=auth_headers(alice["access_token"]),
    )
    assert empty_stats.status_code == 200
    assert empty_stats.json() == {
        "user_id": str(alice_id),
        "total_games": 0,
        "wins": 0,
        "losses": 0,
        "draws": 0,
        "win_rate": 0.0,
    }

    base_time = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

    # 3 завершені партії (2 перемоги, 1 нічия, 1 поразка -> усього 4 завершених) + 2 незавершені
    games = [
        Game(
            white_player_id=alice_id,
            black_player_id=bob_id,
            status=GameStatus.FINISHED,
            result=GameResult.WHITE_WIN,
            termination_reason=TerminationReason.CHECKMATE,
            time_control="5+0",
            created_at=base_time,
            finished_at=base_time + timedelta(minutes=10),
        ),
        Game(
            white_player_id=bob_id,
            black_player_id=alice_id,
            status=GameStatus.FINISHED,
            result=GameResult.BLACK_WIN,
            termination_reason=TerminationReason.RESIGN,
            time_control="3+2",
            created_at=base_time + timedelta(hours=1),
            finished_at=base_time + timedelta(hours=1, minutes=8),
        ),
        Game(
            white_player_id=alice_id,
            black_player_id=bob_id,
            status=GameStatus.FINISHED,
            result=GameResult.DRAW,
            termination_reason=TerminationReason.STALEMATE,
            time_control="10+0",
            created_at=base_time + timedelta(hours=2),
            finished_at=base_time + timedelta(hours=2, minutes=20),
        ),
        Game(
            white_player_id=alice_id,
            black_player_id=bob_id,
            status=GameStatus.FINISHED,
            result=GameResult.BLACK_WIN,
            termination_reason=TerminationReason.TIMEOUT,
            time_control="1+0",
            created_at=base_time + timedelta(hours=3),
            finished_at=base_time + timedelta(hours=3, minutes=2),
        ),
        # Активна та очікуюча партії не повинні враховуватися у статистиці та історії
        Game(
            white_player_id=alice_id,
            black_player_id=bob_id,
            status=GameStatus.ACTIVE,
            time_control="5+0",
            created_at=base_time + timedelta(hours=4),
        ),
        Game(
            white_player_id=alice_id,
            black_player_id=None,
            status=GameStatus.WAITING,
            time_control="5+0",
            created_at=base_time + timedelta(hours=5),
        ),
    ]
    db_session.add_all(games)
    await db_session.commit()

    stats_resp = await client.get(f"/api/v1/users/{alice_id}/stats")
    assert stats_resp.status_code == 200
    assert stats_resp.json() == {
        "user_id": str(alice_id),
        "total_games": 4,
        "wins": 2,
        "losses": 1,
        "draws": 1,
        "win_rate": 50.0,
    }

    # Перевіряємо пагінацію та сортування (спочатку найсвіжіші завершені)
    page_1 = await client.get(
        "/api/v1/users/me/games?limit=2&offset=0",
        headers=auth_headers(alice["access_token"]),
    )
    assert page_1.status_code == 200
    p1_data = page_1.json()
    assert p1_data["total"] == 4
    assert p1_data["limit"] == 2
    assert p1_data["offset"] == 0
    assert len(p1_data["items"]) == 2
    assert p1_data["items"][0]["outcome"] == "loss"
    assert p1_data["items"][0]["termination_reason"] == "timeout"
    assert p1_data["items"][0]["player_color"] == "white"
    assert p1_data["items"][0]["opponent_username"] == "BobChess"
    assert p1_data["items"][1]["outcome"] == "draw"

    page_2 = await client.get(
        f"/api/v1/users/{alice_id}/games?limit=2&offset=2",
    )
    assert page_2.status_code == 200
    p2_data = page_2.json()
    assert p2_data["total"] == 4
    assert len(p2_data["items"]) == 2
    assert p2_data["items"][0]["player_color"] == "black"
    assert p2_data["items"][0]["outcome"] == "win"
    assert p2_data["items"][1]["player_color"] == "white"
    assert p2_data["items"][1]["outcome"] == "win"
