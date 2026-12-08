"""Інтеграційні тести REST API кімнат, лобі, запрошень і стану партії (/api/v1/games/*)."""

from uuid import uuid4

from httpx import AsyncClient

from tests.conftest import auth_headers, register_user


async def test_create_public_and_private_games_and_lobby_filtering(client: AsyncClient) -> None:
    """Перевіряє створення кімнат, валідацію time_control та фільтрацію публічного лобі."""
    player1 = await register_user(
        client,
        username="CreatorOne",
        email="creator1@example.com",
        password="Password123",
    )
    headers1 = auth_headers(player1["access_token"])

    # Невалідний формат контролю часу повертає 422
    bad_tc = await client.post(
        "/api/v1/games",
        headers=headers1,
        json={"time_control": "invalid", "color": "white", "is_public": True},
    )
    assert bad_tc.status_code == 422

    # Публічна кімната за білих
    public_resp = await client.post(
        "/api/v1/games",
        headers=headers1,
        json={"time_control": "3+2", "color": "white", "is_public": True},
    )
    assert public_resp.status_code == 201
    pub_game = public_resp.json()
    assert pub_game["status"] == "waiting"
    assert pub_game["is_public"] is True
    assert pub_game["white_player"]["username"] == "CreatorOne"
    assert pub_game["black_player"] is None
    assert pub_game["initial_time_seconds"] == 180
    assert pub_game["increment_seconds"] == 2
    assert pub_game["white_time_left_ms"] == 180_000
    assert pub_game["invite_code"]

    # Приватна кімната за чорних без таймера
    private_resp = await client.post(
        "/api/v1/games",
        headers=headers1,
        json={"time_control": "unlimited", "color": "black", "is_public": False},
    )
    assert private_resp.status_code == 201
    priv_game = private_resp.json()
    assert priv_game["is_public"] is False
    assert priv_game["black_player"]["username"] == "CreatorOne"
    assert priv_game["white_player"] is None
    assert priv_game["initial_time_seconds"] is None
    assert priv_game["white_time_left_ms"] is None

    # У лобі має відображатися лише публічна кімната
    lobby_resp = await client.get("/api/v1/games/lobby?limit=10&offset=0")
    assert lobby_resp.status_code == 200
    lobby_data = lobby_resp.json()
    assert lobby_data["total"] == 1
    assert len(lobby_data["items"]) == 1
    assert lobby_data["items"][0]["id"] == pub_game["id"]
    assert lobby_data["items"][0]["available_color"] == "black"
    assert lobby_data["items"][0]["creator"]["username"] == "CreatorOne"


async def test_join_by_id_and_invite_code_and_error_cases(client: AsyncClient) -> None:
    """Перевіряє приєднання по UUID та invite_code, а також заборони і 404/409."""
    p1 = await register_user(
        client,
        username="HostPlayer",
        email="host@example.com",
        password="Password123",
    )
    p2 = await register_user(
        client,
        username="GuestPlayer",
        email="guest@example.com",
        password="Password123",
    )
    p3 = await register_user(
        client,
        username="ThirdPlayer",
        email="third@example.com",
        password="Password123",
    )

    h1 = auth_headers(p1["access_token"])
    h2 = auth_headers(p2["access_token"])
    h3 = auth_headers(p3["access_token"])

    # Створюємо публічну кімнату
    g1 = (
        await client.post(
            "/api/v1/games",
            headers=h1,
            json={"time_control": "5+0", "color": "white", "is_public": True},
        )
    ).json()

    # Не можна приєднатися до власної партії
    self_join = await client.post(f"/api/v1/games/{g1['id']}/join", headers=h1)
    assert self_join.status_code == 400

    # Другий гравець приєднується за game_id
    join_ok = await client.post(f"/api/v1/games/{g1['id']}/join", headers=h2)
    assert join_ok.status_code == 200
    joined = join_ok.json()
    assert joined["status"] == "active"
    assert joined["white_player"]["username"] == "HostPlayer"
    assert joined["black_player"]["username"] == "GuestPlayer"
    assert joined["started_at"] is not None

    # Третій гравець отримує 409 Conflict при спробі зайти у заповнену гру
    full_join = await client.post(f"/api/v1/games/{g1['id']}/join", headers=h3)
    assert full_join.status_code == 409

    # Приватна кімната та вхід за invite_code
    g2 = (
        await client.post(
            "/api/v1/games",
            headers=h1,
            json={"time_control": "10+0", "color": "black", "is_public": False},
        )
    ).json()

    invite_join = await client.post(
        f"/api/v1/games/join/{g2['invite_code']}",
        headers=h2,
    )
    assert invite_join.status_code == 200
    assert invite_join.json()["status"] == "active"
    assert invite_join.json()["white_player"]["username"] == "GuestPlayer"

    # Перевірка стану партії та 404 для неіснуючих
    state_resp = await client.get(f"/api/v1/games/{g2['id']}")
    assert state_resp.status_code == 200
    assert state_resp.json()["turn"] == "white"

    missing_state = await client.get(f"/api/v1/games/{uuid4()}")
    assert missing_state.status_code == 404

    missing_invite = await client.post("/api/v1/games/join/unknowncode", headers=h2)
    assert missing_invite.status_code == 404


async def test_cancel_waiting_game_permissions(client: AsyncClient) -> None:
    """Перевіряє скасування кімнати очікування творцем, заборону іншим і заборону для active."""
    p1 = await register_user(
        client,
        username="OwnerUser",
        email="owner@example.com",
        password="Password123",
    )
    p2 = await register_user(
        client,
        username="OtherUser",
        email="other@example.com",
        password="Password123",
    )
    h1 = auth_headers(p1["access_token"])
    h2 = auth_headers(p2["access_token"])

    game = (
        await client.post(
            "/api/v1/games",
            headers=h1,
            json={"time_control": "5+0", "color": "white", "is_public": True},
        )
    ).json()

    # Інший користувач не може видалити чужу кімнату
    forbidden_del = await client.delete(f"/api/v1/games/{game['id']}", headers=h2)
    assert forbidden_del.status_code == 403

    # Творець може видалити очікуючу кімнату
    ok_del = await client.delete(f"/api/v1/games/{game['id']}", headers=h1)
    assert ok_del.status_code == 204

    after_del = await client.get(f"/api/v1/games/{game['id']}")
    assert after_del.status_code == 404

    # Активну партію видалити неможливо (409)
    active_game = (
        await client.post(
            "/api/v1/games",
            headers=h1,
            json={"time_control": "5+0", "color": "white", "is_public": True},
        )
    ).json()
    await client.post(f"/api/v1/games/{active_game['id']}/join", headers=h2)

    active_del = await client.delete(f"/api/v1/games/{active_game['id']}", headers=h1)
    assert active_del.status_code == 409
