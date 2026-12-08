"""API-роутер автентифікації (/api/v1/auth/*)."""

from fastapi import APIRouter, Depends, status

from app.core.dependencies import get_auth_service, get_current_active_user
from app.models.user import User
from app.modules.auth.schemas import (
    AuthResponse,
    LoginRequest,
    LogoutResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.modules.auth.service import AuthService
from app.modules.users.schemas import UserMeResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Реєстрація нового користувача",
)
async def register(
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthResponse:
    """Створює новий акаунт і повертає пару JWT-токенів."""
    return await auth_service.register(payload)


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Вхід у систему за email або username",
)
async def login(
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthResponse:
    """Автентифікує користувача за логіном або email та паролем."""
    return await auth_service.login(payload)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Оновлення JWT-токенів",
)
async def refresh_tokens(
    payload: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Видає нову пару токенів на основі валідного refresh-токена."""
    return await auth_service.refresh(payload)


@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
    summary="Вихід із поточної сесії",
)
async def logout(
    current_user: User = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> LogoutResponse:
    """Підтверджує вихід авторизованого користувача із системи."""
    return auth_service.logout(current_user)


@router.get(
    "/me",
    response_model=UserMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Поточний авторизований користувач",
)
async def get_auth_me(
    current_user: User = Depends(get_current_active_user),
) -> UserMeResponse:
    """Повертає дані поточного активного користувача за access-токеном."""
    return UserMeResponse.model_validate(current_user)
