"""Інтеграційні тести модуля автентифікації (/api/v1/auth/*)."""

from httpx import AsyncClient

from tests.conftest import auth_headers, register_user


async def test_register_success_and_normalizes_email(client: AsyncClient) -> None:
    """Перевіряє успішну реєстрацію, приведення email до нижнього регістру та видачу JWT."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "username": "BobbyFischer",
            "email": "Bobby@Example.COM",
            "password": "Password123",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["user"]["username"] == "BobbyFischer"
    assert data["user"]["email"] == "bobby@example.com"
    assert data["user"]["is_active"] is True
    assert "hashed_password" not in data["user"]


async def test_register_duplicate_email_or_username_returns_409(client: AsyncClient) -> None:
    """Перевіряє повернення 409 Conflict при спробі повторної реєстрації."""
    await register_user(
        client,
        username="Kasparov",
        email="garry@example.com",
        password="Password123",
    )

    dup_email = await client.post(
        "/api/v1/auth/register",
        json={
            "username": "OtherUser",
            "email": "GARRY@example.com",
            "password": "Password123",
        },
    )
    assert dup_email.status_code == 409

    dup_username = await client.post(
        "/api/v1/auth/register",
        json={
            "username": "kasparov",
            "email": "other@example.com",
            "password": "Password123",
        },
    )
    assert dup_username.status_code == 409


async def test_register_validation_errors_return_422(client: AsyncClient) -> None:
    """Перевіряє валідацію слабкого пароля та некоректного username."""
    weak_password = await client.post(
        "/api/v1/auth/register",
        json={
            "username": "ValidName",
            "email": "valid@example.com",
            "password": "onlyletters",
        },
    )
    assert weak_password.status_code == 422

    bad_username = await client.post(
        "/api/v1/auth/register",
        json={
            "username": "ab",
            "email": "valid2@example.com",
            "password": "Password123",
        },
    )
    assert bad_username.status_code == 422


async def test_login_with_email_and_username(client: AsyncClient) -> None:
    """Перевіряє можливість входу як за email, так і за username."""
    await register_user(
        client,
        username="TalMikhail",
        email="tal@example.com",
        password="Password123",
    )

    login_by_email = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "TAL@example.com", "password": "Password123"},
    )
    assert login_by_email.status_code == 200
    assert login_by_email.json()["user"]["username"] == "TalMikhail"

    login_by_username = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "talmikhail", "password": "Password123"},
    )
    assert login_by_username.status_code == 200
    assert login_by_username.json()["access_token"]


async def test_login_invalid_credentials_returns_401(client: AsyncClient) -> None:
    """Перевіряє повернення 401 Unauthorized при хибному паролі або відсутному логіні."""
    await register_user(
        client,
        username="Anand",
        email="anand@example.com",
        password="Password123",
    )

    wrong_password = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "anand@example.com", "password": "WrongPassword1"},
    )
    assert wrong_password.status_code == 401

    unknown_user = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "unknown_player", "password": "Password123"},
    )
    assert unknown_user.status_code == 401


async def test_refresh_token_and_reject_access_token_on_refresh(client: AsyncClient) -> None:
    """Перевіряє оновлення токенів за refresh-токеном та відхилення access-токена."""
    auth_data = await register_user(client)

    refresh_resp = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": auth_data["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    refreshed = refresh_resp.json()
    assert refreshed["access_token"] != auth_data["access_token"]
    assert refreshed["refresh_token"] != auth_data["refresh_token"]

    # Спроба передати access-токен замість refresh-токена має бути відхилена
    wrong_type = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": auth_data["access_token"]},
    )
    assert wrong_type.status_code == 401


async def test_auth_me_and_logout(client: AsyncClient) -> None:
    """Перевіряє /auth/me та /auth/logout, а також відхилення refresh-токена як access."""
    auth_data = await register_user(client)

    me_resp = await client.get(
        "/api/v1/auth/me",
        headers=auth_headers(auth_data["access_token"]),
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "magnus@example.com"

    # Refresh-токен не може використовуватися замість Bearer access-токена
    forbidden_type = await client.get(
        "/api/v1/auth/me",
        headers=auth_headers(auth_data["refresh_token"]),
    )
    assert forbidden_type.status_code == 401

    unauth_me = await client.get("/api/v1/auth/me")
    assert unauth_me.status_code == 401

    logout_resp = await client.post(
        "/api/v1/auth/logout",
        headers=auth_headers(auth_data["access_token"]),
    )
    assert logout_resp.status_code == 200

    unauth_logout = await client.post("/api/v1/auth/logout")
    assert unauth_logout.status_code == 401
