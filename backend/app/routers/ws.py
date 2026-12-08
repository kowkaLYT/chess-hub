"""WebSocket-роутер для шахових партій у реальному часі (/ws/games/{game_id})."""

from json import JSONDecodeError
from uuid import UUID

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.dependencies import (
    authenticate_ws_token,
    get_session_factory,
    get_ws_manager,
)
from app.core.exceptions import AppError
from app.models.base import utc_now
from app.modules.games.schemas import WSIncomingMessage
from app.modules.games.service import GameService
from app.modules.games.ws_manager import RoomConnectionManager

router = APIRouter(tags=["WebSocket"])


def _extract_bearer_token(websocket: WebSocket, query_token: str | None) -> str | None:
    """Отримує access-токен із query-параметра або заголовка Authorization."""
    if query_token and query_token.strip():
        return query_token.strip()
    auth_header = websocket.headers.get("authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return None


@router.websocket("/ws/games/{game_id}")
async def game_websocket(
    websocket: WebSocket,
    game_id: UUID,
    token: str | None = Query(default=None),
    manager: RoomConnectionManager = Depends(get_ws_manager),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> None:
    """Обслуговує WebSocket-з'єднання гравця в кімнаті партії."""
    await websocket.accept()

    raw_token = _extract_bearer_token(websocket, token)
    try:
        user = await authenticate_ws_token(raw_token, session_factory)
    except AppError as exc:
        await websocket.close(code=4001, reason=exc.detail)
        return

    game_service = GameService(
        game_repository=None,
        ws_manager=manager,
        session_factory=session_factory,
    )

    is_allowed, close_code, close_reason = await game_service.verify_ws_participant(
        game_id=game_id,
        user_id=user.id,
    )
    if not is_allowed:
        await websocket.close(code=close_code, reason=close_reason)
        return

    player_color = await game_service.get_player_color_in_game(game_id=game_id, user_id=user.id)

    try:
        sync_payload = await game_service.build_state_sync_event(game_id=game_id)
        if player_color in ("white", "black"):
            sync_payload["connected_players"][player_color] = True

        await manager.connect(game_id=game_id, user_id=user.id, websocket=websocket)
        await manager.send_personal(websocket, sync_payload)

        await manager.broadcast(
            game_id,
            {
                "type": "player_connected",
                "user_id": str(user.id),
                "username": user.username,
                "color": player_color,
                "server_time": utc_now().isoformat(),
            },
            exclude_user_id=user.id,
        )

        while True:
            try:
                raw_data = await websocket.receive_json()
            except (JSONDecodeError, ValueError):
                await manager.send_personal(
                    websocket,
                    {"type": "error", "detail": "Некоректний формат JSON-повідомлення."},
                )
                continue

            if not isinstance(raw_data, dict):
                await manager.send_personal(
                    websocket,
                    {"type": "error", "detail": "Повідомлення має бути JSON-об'єктом."},
                )
                continue

            try:
                command = WSIncomingMessage.model_validate(raw_data)
            except ValidationError as exc:
                await manager.send_personal(
                    websocket,
                    {
                        "type": "error",
                        "detail": f"Некоректна команда WebSocket: {exc.errors()[0]['msg']}",
                    },
                )
                continue

            try:
                if command.type == "ping":
                    await manager.send_personal(
                        websocket,
                        {"type": "pong", "server_time": utc_now().isoformat()},
                    )
                elif command.type == "sync":
                    payload = await game_service.build_state_sync_event(game_id=game_id)
                    await manager.send_personal(websocket, payload)
                elif command.type == "make_move":
                    await game_service.handle_make_move(
                        game_id=game_id,
                        user_id=user.id,
                        move_uci=command.extract_uci(),
                    )
                elif command.type == "resign":
                    await game_service.handle_resign(game_id=game_id, user_id=user.id)
                elif command.type == "offer_draw":
                    await game_service.handle_offer_draw(game_id=game_id, user_id=user.id)
                elif command.type == "accept_draw":
                    await game_service.handle_accept_draw(game_id=game_id, user_id=user.id)
                elif command.type == "decline_draw":
                    await game_service.handle_decline_draw(game_id=game_id, user_id=user.id)
            except AppError as exc:
                await manager.send_personal(
                    websocket,
                    {"type": "error", "detail": exc.detail},
                )

    except WebSocketDisconnect:
        pass
    finally:
        fully_disconnected = manager.disconnect(
            game_id=game_id,
            user_id=user.id,
            websocket=websocket,
        )
        if fully_disconnected:
            await manager.broadcast(
                game_id,
                {
                    "type": "player_disconnected",
                    "user_id": str(user.id),
                    "username": user.username,
                    "color": player_color,
                    "server_time": utc_now().isoformat(),
                },
            )
