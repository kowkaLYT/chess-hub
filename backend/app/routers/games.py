"""API-роутер керування шаховими кімнатами, лобі та станом партій (/api/v1/games/*)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import get_current_active_user, get_game_service
from app.models.user import User
from app.modules.games.schemas import (
    CreateGameRequest,
    GameStateResponse,
    PaginatedLobbyResponse,
)
from app.modules.games.service import GameService

router = APIRouter(prefix="/games", tags=["Games"])


@router.post(
    "",
    response_model=GameStateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Створення нової ігрової кімнати",
)
async def create_game(
    payload: CreateGameRequest,
    current_user: User = Depends(get_current_active_user),
    game_service: GameService = Depends(get_game_service),
) -> GameStateResponse:
    """Створює публічну або приватну кімнату очікування з обраним контролем часу."""
    return await game_service.create_game(current_user=current_user, payload=payload)


@router.get(
    "/lobby",
    response_model=PaginatedLobbyResponse,
    status_code=status.HTTP_200_OK,
    summary="Список відкритих публічних кімнат у лобі",
)
async def get_lobby(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    game_service: GameService = Depends(get_game_service),
) -> PaginatedLobbyResponse:
    """Повертає пагінований перелік відкритих кімнат, що очікують на суперника."""
    return await game_service.get_lobby(limit=limit, offset=offset)


@router.post(
    "/join/{invite_code}",
    response_model=GameStateResponse,
    status_code=status.HTTP_200_OK,
    summary="Приєднання до партії за кодом запрошення",
)
async def join_game_by_invite_code(
    invite_code: str,
    current_user: User = Depends(get_current_active_user),
    game_service: GameService = Depends(get_game_service),
) -> GameStateResponse:
    """Приєднує гравця до кімнати за унікальним кодом запрошення."""
    return await game_service.join_by_invite_code(
        invite_code=invite_code,
        current_user=current_user,
    )


@router.post(
    "/{game_id}/join",
    response_model=GameStateResponse,
    status_code=status.HTTP_200_OK,
    summary="Приєднання до партії за її UUID",
)
async def join_game_by_id(
    game_id: UUID,
    current_user: User = Depends(get_current_active_user),
    game_service: GameService = Depends(get_game_service),
) -> GameStateResponse:
    """Приєднує другого гравця до кімнати за її ідентифікатором UUID."""
    return await game_service.join_by_id(game_id=game_id, current_user=current_user)


@router.get(
    "/{game_id}",
    response_model=GameStateResponse,
    status_code=status.HTTP_200_OK,
    summary="Отримання актуального стану партії",
)
async def get_game_state(
    game_id: UUID,
    game_service: GameService = Depends(get_game_service),
) -> GameStateResponse:
    """Повертає поточну позицію FEN, PGN, ходи, таймери та статус партії."""
    return await game_service.get_game_state(game_id=game_id)


@router.delete(
    "/{game_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Скасування кімнати очікування",
)
async def cancel_game(
    game_id: UUID,
    current_user: User = Depends(get_current_active_user),
    game_service: GameService = Depends(get_game_service),
) -> None:
    """Видаляє кімнату в статусі waiting, якщо запит надсилає її творець."""
    await game_service.cancel_game(game_id=game_id, current_user=current_user)
