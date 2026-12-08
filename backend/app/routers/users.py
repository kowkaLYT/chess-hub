"""API-роутер керування профілями, статистикою та історією партій (/api/v1/users/*)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import get_current_active_user, get_user_service
from app.models.user import User
from app.modules.games.schemas import PaginatedGameHistoryResponse
from app.modules.users.schemas import (
    ChangePasswordRequest,
    UserMeResponse,
    UserPublicResponse,
    UserStatsResponse,
    UserUpdateRequest,
)
from app.modules.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Приватний профіль поточного користувача",
)
async def get_my_profile(
    current_user: User = Depends(get_current_active_user),
    user_service: UserService = Depends(get_user_service),
) -> UserMeResponse:
    """Повертає повний профіль авторизованого користувача без пароля."""
    return user_service.get_me(current_user)


@router.patch(
    "/me",
    response_model=UserMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Редагування профілю поточного користувача",
)
async def update_my_profile(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    user_service: UserService = Depends(get_user_service),
) -> UserMeResponse:
    """Оновлює username або email поточного користувача."""
    return await user_service.update_me(current_user, payload)


@router.put(
    "/me/password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Зміна пароля поточного користувача",
)
async def change_my_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    user_service: UserService = Depends(get_user_service),
) -> None:
    """Оновлює пароль після перевірки поточного пароля."""
    await user_service.change_password(current_user, payload)


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Деактивація поточного акаунту",
)
async def delete_my_account(
    current_user: User = Depends(get_current_active_user),
    user_service: UserService = Depends(get_user_service),
) -> None:
    """Деактивує акаунт поточного користувача."""
    await user_service.deactivate_me(current_user)


@router.get(
    "/me/stats",
    response_model=UserStatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Статистика партій поточного користувача",
)
async def get_my_stats(
    current_user: User = Depends(get_current_active_user),
    user_service: UserService = Depends(get_user_service),
) -> UserStatsResponse:
    """Повертає статистику завершених партій поточного користувача."""
    return await user_service.get_stats(current_user.id)


@router.get(
    "/me/games",
    response_model=PaginatedGameHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Історія завершених партій поточного користувача",
)
async def get_my_games(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    user_service: UserService = Depends(get_user_service),
) -> PaginatedGameHistoryResponse:
    """Повертає пагінований список завершених партій поточного користувача."""
    return await user_service.get_games(user_id=current_user.id, limit=limit, offset=offset)


@router.get(
    "/by-username/{username}",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
    summary="Публічний профіль гравця за username",
)
async def get_user_by_username(
    username: str,
    user_service: UserService = Depends(get_user_service),
) -> UserPublicResponse:
    """Повертає публічний профіль гравця за його іменем користувача."""
    return await user_service.get_public_profile_by_username(username)


@router.get(
    "/{user_id}",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
    summary="Публічний профіль гравця за UUID",
)
async def get_user_by_id(
    user_id: UUID,
    user_service: UserService = Depends(get_user_service),
) -> UserPublicResponse:
    """Повертає публічний профіль гравця за ідентифікатором UUID."""
    return await user_service.get_public_profile_by_id(user_id)


@router.get(
    "/{user_id}/stats",
    response_model=UserStatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Статистика завершених партій гравця",
)
async def get_user_stats(
    user_id: UUID,
    user_service: UserService = Depends(get_user_service),
) -> UserStatsResponse:
    """Повертає агреговану статистику завершених партій для обраного гравця."""
    return await user_service.get_stats(user_id)


@router.get(
    "/{user_id}/games",
    response_model=PaginatedGameHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Історія завершених партій гравця",
)
async def get_user_games(
    user_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_service: UserService = Depends(get_user_service),
) -> PaginatedGameHistoryResponse:
    """Повертає пагіновану історію завершених партій для обраного гравця."""
    return await user_service.get_games(user_id=user_id, limit=limit, offset=offset)
