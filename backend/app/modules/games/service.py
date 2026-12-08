"""Сервісний шар для онлайн-кімнат, лобі, ходів, таймерів, здачі та нічиєї."""

from __future__ import annotations

import secrets
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.models.base import utc_now
from app.models.game import Game, GameResult, GameStatus, TerminationReason
from app.models.user import User
from app.modules.games.chess_engine import (
    compute_live_clocks,
    evaluate_and_apply_move,
    extract_board_info,
    finalize_pgn_result,
    parse_time_control,
)
from app.modules.games.repository import GameRepository
from app.modules.games.schemas import (
    CreateGameRequest,
    GamePlayerInfo,
    GameStateResponse,
    LobbyGameItem,
    PaginatedLobbyResponse,
)
from app.modules.games.ws_manager import RoomConnectionManager


class GameService:
    """Бізнес-логіка керування кімнатами, правилами ФІДЕ, таймерами та WebSocket-подіями."""

    def __init__(
        self,
        game_repository: GameRepository | None,
        ws_manager: RoomConnectionManager,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        self._game_repo = game_repository
        self._ws_manager = ws_manager
        self._session_factory = session_factory

    def _require_repo(self) -> GameRepository:
        """Повертає інжектований репозиторій для REST-операцій."""
        assert self._game_repo is not None
        return self._game_repo

    async def create_game(
        self,
        current_user: User,
        payload: CreateGameRequest,
    ) -> GameStateResponse:
        """Створює нову кімнату очікування партії та ініціалізує таймери."""
        normalized_tc, initial_seconds, increment_seconds = parse_time_control(
            payload.time_control
        )

        chosen_color: Literal["white", "black"]
        if payload.color == "random":
            chosen_color = secrets.choice(["white", "black"])
        else:
            chosen_color = payload.color

        white_player_id = current_user.id if chosen_color == "white" else None
        black_player_id = current_user.id if chosen_color == "black" else None
        initial_ms = initial_seconds * 1000 if initial_seconds is not None else None

        game = await self._require_repo().create_game(
            created_by_id=current_user.id,
            white_player_id=white_player_id,
            black_player_id=black_player_id,
            is_public=payload.is_public,
            time_control=normalized_tc,
            initial_time_seconds=initial_seconds,
            increment_seconds=increment_seconds,
            white_time_left_ms=initial_ms,
            black_time_left_ms=initial_ms,
        )
        return self._build_game_state(game, now=utc_now())

    async def get_lobby(self, limit: int, offset: int) -> PaginatedLobbyResponse:
        """Повертає пагінований список відкритих кімнат у публічному лобі."""
        games, total = await self._require_repo().get_public_lobby(limit=limit, offset=offset)
        items: list[LobbyGameItem] = []

        for game in games:
            available_color: Literal["white", "black"] = (
                "white" if game.white_player_id is None else "black"
            )
            creator_user = game.created_by or game.white_player or game.black_player
            creator = (
                GamePlayerInfo.model_validate(creator_user)
                if creator_user is not None
                else None
            )
            items.append(
                LobbyGameItem(
                    id=game.id,
                    invite_code=game.invite_code,
                    creator=creator,
                    available_color=available_color,
                    time_control=game.time_control,
                    initial_time_seconds=game.initial_time_seconds,
                    increment_seconds=game.increment_seconds,
                    created_at=game.created_at,
                )
            )

        return PaginatedLobbyResponse(
            items=items,
            total=total,
            limit=limit,
            offset=offset,
        )

    async def join_by_id(self, game_id: UUID, current_user: User) -> GameStateResponse:
        """Приєднує гравця до кімнати очікування за її UUID."""
        game = await self._require_repo().get_by_id(game_id)
        if game is None:
            raise NotFoundError("Партію не знайдено.")
        return await self._join_game_locked(game.id, current_user)

    async def join_by_invite_code(
        self,
        invite_code: str,
        current_user: User,
    ) -> GameStateResponse:
        """Приєднує гравця до кімнати очікування за кодом запрошення."""
        game = await self._require_repo().get_by_invite_code(invite_code)
        if game is None:
            raise NotFoundError("Кімнату за цим кодом запрошення не знайдено.")
        return await self._join_game_locked(game.id, current_user)

    async def _join_game_locked(
        self,
        game_id: UUID,
        current_user: User,
    ) -> GameStateResponse:
        """Атомарно приєднує другого гравця під блокуванням кімнати та запускає гру."""
        async with self._ws_manager.get_room_lock(game_id):
            async with self._session_factory() as session:
                repo = GameRepository(session)
                game = await repo.get_by_id(game_id)
                if game is None:
                    raise NotFoundError("Партію не знайдено.")

                if (
                    game.white_player_id == current_user.id
                    or game.black_player_id == current_user.id
                ):
                    raise BadRequestError("Ви не можете приєднатися до власної партії.")

                if game.status != GameStatus.WAITING or (
                    game.white_player_id is not None and game.black_player_id is not None
                ):
                    raise ConflictError("До цієї партії вже неможливо приєднатися.")

                now = utc_now()
                joined_game = await repo.join_game(game, current_user.id, started_at=now)
                state = self._build_game_state(joined_game, now=now)

            self._schedule_timer_for_game(joined_game, turn=state.turn, now=now)
            await self._ws_manager.broadcast(
                game_id,
                {
                    "type": "game_started",
                    "game": state.model_dump(mode="json"),
                    "server_time": now.isoformat(),
                },
            )
            return state

    async def get_game_state(self, game_id: UUID) -> GameStateResponse:
        """Повертає повний актуальний стан партії (із перевіркою можливого таймаута)."""
        game = await self._require_repo().get_by_id(game_id)
        if game is None:
            raise NotFoundError("Партію не знайдено.")

        now = utc_now()
        if game.status == GameStatus.ACTIVE and game.initial_time_seconds is not None:
            info = extract_board_info(game.pgn, game.fen)
            white_ms, black_ms = compute_live_clocks(
                status=game.status,
                initial_time_seconds=game.initial_time_seconds,
                white_time_left_ms=game.white_time_left_ms,
                black_time_left_ms=game.black_time_left_ms,
                last_move_at=game.last_move_at,
                turn=info.turn,
                now=now,
            )
            active_ms = white_ms if info.turn == "white" else black_ms
            if active_ms is not None and active_ms <= 0:
                await self.handle_timeout(game_id)
                refreshed = await self._require_repo().get_by_id(game_id)
                if refreshed is not None:
                    game = refreshed
                now = utc_now()

        return self._build_game_state(game, now=now)

    async def cancel_game(self, game_id: UUID, current_user: User) -> None:
        """Скасовує та видаляє кімнату очікування її творцем."""
        async with self._ws_manager.get_room_lock(game_id):
            async with self._session_factory() as session:
                repo = GameRepository(session)
                game = await repo.get_by_id(game_id)
                if game is None:
                    raise NotFoundError("Партію не знайдено.")

                is_creator = game.created_by_id == current_user.id or (
                    game.created_by_id is None
                    and (
                        game.white_player_id == current_user.id
                        or game.black_player_id == current_user.id
                    )
                )
                if not is_creator:
                    raise ForbiddenError("Тільки творець кімнати може її скасувати.")

                if game.status != GameStatus.WAITING:
                    raise ConflictError(
                        "Можна скасувати лише кімнату в статусі очікування."
                    )

                await repo.delete_game(game)

            self._ws_manager.cancel_timeout(game_id)
            await self._ws_manager.broadcast(
                game_id,
                {
                    "type": "game_cancelled",
                    "game_id": str(game_id),
                    "server_time": utc_now().isoformat(),
                },
            )

    async def verify_ws_participant(
        self,
        game_id: UUID,
        user_id: UUID,
    ) -> tuple[bool, int, str]:
        """Перевіряє існування партії та право користувача на підключення до WS."""
        async with self._session_factory() as session:
            repo = GameRepository(session)
            game = await repo.get_by_id(game_id)
            if game is None:
                return False, 4004, "Партію не знайдено."
            if game.white_player_id != user_id and game.black_player_id != user_id:
                return False, 4003, "Ви не є учасником цієї партії."
            return True, 1000, ""

    async def build_state_sync_event(self, game_id: UUID) -> dict[str, Any]:
        """Формує подію state_sync з актуальним станом дошки, таймерів та підключень."""
        async with (
            self._ws_manager.get_room_lock(game_id),
            self._session_factory() as session,
        ):
            repo = GameRepository(session)
            game = await repo.get_by_id(game_id)
            if game is None:
                raise NotFoundError("Партію не знайдено.")

            now = utc_now()
            if game.status == GameStatus.ACTIVE and game.initial_time_seconds is not None:
                info = extract_board_info(game.pgn, game.fen)
                white_ms, black_ms = compute_live_clocks(
                    status=game.status,
                    initial_time_seconds=game.initial_time_seconds,
                    white_time_left_ms=game.white_time_left_ms,
                    black_time_left_ms=game.black_time_left_ms,
                    last_move_at=game.last_move_at,
                    turn=info.turn,
                    now=now,
                )
                active_ms = white_ms if info.turn == "white" else black_ms
                if active_ms is not None and active_ms <= 0:
                    game, _, _ = await self._finalize_timeout_in_session(
                        repo=repo,
                        game=game,
                        turn=info.turn,
                        white_ms=white_ms or 0,
                        black_ms=black_ms or 0,
                        now=now,
                    )
                    self._ws_manager.cancel_timeout(game_id)
                elif active_ms is not None:
                    self._schedule_timer_for_game(game, turn=info.turn, now=now)

            state = self._build_game_state(game, now=now)
            connected = self._ws_manager.get_connected_players(
                game_id,
                game.white_player_id,
                game.black_player_id,
            )
            return {
                "type": "state_sync",
                "game": state.model_dump(mode="json"),
                "connected_players": connected,
                "server_time": now.isoformat(),
            }

    async def get_player_color_in_game(
        self,
        game_id: UUID,
        user_id: UUID,
    ) -> Literal["white", "black"] | None:
        """Визначає колір гравця у вказаній партії."""
        async with self._session_factory() as session:
            repo = GameRepository(session)
            game = await repo.get_by_id(game_id)
            if game is None:
                return None
            if game.white_player_id == user_id:
                return "white"
            if game.black_player_id == user_id:
                return "black"
            return None

    async def handle_make_move(
        self,
        game_id: UUID,
        user_id: UUID,
        move_uci: str,
    ) -> None:
        """Обробляє хід гравця через WebSocket з валідацією ФІДЕ, таймерів і записом у БД."""
        async with self._ws_manager.get_room_lock(game_id):
            async with self._session_factory() as session:
                repo = GameRepository(session)
                game = await repo.get_by_id(game_id)
                if game is None:
                    raise NotFoundError("Партію не знайдено.")
                if game.status != GameStatus.ACTIVE:
                    raise BadRequestError("Партія ще не почалася або вже завершена.")

                player_color = self._resolve_player_color(game, user_id)
                now = utc_now()
                board_info = extract_board_info(game.pgn, game.fen)

                if board_info.turn != player_color:
                    raise BadRequestError("Зараз не ваша черга робити хід.")

                live_white_ms, live_black_ms = compute_live_clocks(
                    status=game.status,
                    initial_time_seconds=game.initial_time_seconds,
                    white_time_left_ms=game.white_time_left_ms,
                    black_time_left_ms=game.black_time_left_ms,
                    last_move_at=game.last_move_at,
                    turn=board_info.turn,
                    now=now,
                )

                # Перевіряємо, чи не вичерпався час активного гравця до моменту ходу
                if game.initial_time_seconds is not None:
                    active_ms = live_white_ms if player_color == "white" else live_black_ms
                    if active_ms is not None and active_ms <= 0:
                        finished_game, result, reason = await self._finalize_timeout_in_session(
                            repo=repo,
                            game=game,
                            turn=board_info.turn,
                            white_ms=live_white_ms or 0,
                            black_ms=live_black_ms or 0,
                            now=now,
                        )
                        self._ws_manager.cancel_timeout(game_id)
                        await self._broadcast_game_over(finished_game, result, reason, now)
                        raise BadRequestError("Час на хід вичерпано.")

                white_username = game.white_player.username if game.white_player else None
                black_username = game.black_player.username if game.black_player else None
                evaluation = evaluate_and_apply_move(
                    game.pgn,
                    game.fen,
                    move_uci=move_uci,
                    player_color=player_color,
                    white_username=white_username,
                    black_username=black_username,
                )

                updated_white_ms = live_white_ms
                updated_black_ms = live_black_ms
                if game.initial_time_seconds is not None:
                    increment_ms = game.increment_seconds * 1000
                    if player_color == "white" and updated_white_ms is not None:
                        updated_white_ms = updated_white_ms + increment_ms
                    elif player_color == "black" and updated_black_ms is not None:
                        updated_black_ms = updated_black_ms + increment_ms

                update_fields: dict[str, Any] = {
                    "fen": evaluation.fen,
                    "pgn": evaluation.pgn,
                    "white_time_left_ms": updated_white_ms,
                    "black_time_left_ms": updated_black_ms,
                    "last_move_at": now,
                    "draw_offered_by": None,
                }
                if evaluation.is_game_over:
                    update_fields.update(
                        {
                            "status": GameStatus.FINISHED,
                            "result": evaluation.result,
                            "termination_reason": evaluation.termination_reason,
                            "finished_at": now,
                        }
                    )

                updated_game = await repo.update_game_state(game, **update_fields)
                state = self._build_game_state(updated_game, now=now)

            if evaluation.is_game_over:
                self._ws_manager.cancel_timeout(game_id)
            else:
                self._schedule_timer_for_game(updated_game, turn=evaluation.turn, now=now)

            await self._ws_manager.broadcast(
                game_id,
                {
                    "type": "move_made",
                    "move": {
                        "uci": evaluation.uci,
                        "san": evaluation.san,
                        "by": player_color,
                    },
                    "fen": evaluation.fen,
                    "pgn": evaluation.pgn,
                    "moves_san": evaluation.moves_san,
                    "turn": evaluation.turn,
                    "is_check": evaluation.is_check,
                    "white_time_left_ms": updated_white_ms,
                    "black_time_left_ms": updated_black_ms,
                    "draw_offered_by": None,
                    "server_time": now.isoformat(),
                },
            )

            if evaluation.is_game_over and evaluation.result is not None:
                await self._ws_manager.broadcast(
                    game_id,
                    {
                        "type": "game_over",
                        "game": state.model_dump(mode="json"),
                        "result": evaluation.result,
                        "termination_reason": evaluation.termination_reason,
                        "server_time": now.isoformat(),
                    },
                )

    async def handle_resign(self, game_id: UUID, user_id: UUID) -> None:
        """Обробляє здачу гравця та фіксує перемогу суперника в БД."""
        async with self._ws_manager.get_room_lock(game_id):
            async with self._session_factory() as session:
                repo = GameRepository(session)
                game = await repo.get_by_id(game_id)
                if game is None:
                    raise NotFoundError("Партію не знайдено.")
                if game.status != GameStatus.ACTIVE:
                    raise BadRequestError("Здатися можна лише в активній партії.")

                player_color = self._resolve_player_color(game, user_id)
                now = utc_now()
                board_info = extract_board_info(game.pgn, game.fen)
                white_ms, black_ms = compute_live_clocks(
                    status=game.status,
                    initial_time_seconds=game.initial_time_seconds,
                    white_time_left_ms=game.white_time_left_ms,
                    black_time_left_ms=game.black_time_left_ms,
                    last_move_at=game.last_move_at,
                    turn=board_info.turn,
                    now=now,
                )

                result = GameResult.BLACK_WIN if player_color == "white" else GameResult.WHITE_WIN
                reason = TerminationReason.RESIGN
                updated_pgn = finalize_pgn_result(
                    game.pgn,
                    game.fen,
                    white_username=game.white_player.username if game.white_player else None,
                    black_username=game.black_player.username if game.black_player else None,
                    result=result,
                )

                finished_game = await repo.update_game_state(
                    game,
                    status=GameStatus.FINISHED,
                    result=result,
                    termination_reason=reason,
                    pgn=updated_pgn,
                    white_time_left_ms=white_ms,
                    black_time_left_ms=black_ms,
                    draw_offered_by=None,
                    finished_at=now,
                )

            self._ws_manager.cancel_timeout(game_id)
            await self._broadcast_game_over(finished_game, result, reason, now)

    async def handle_offer_draw(self, game_id: UUID, user_id: UUID) -> None:
        """Фіксує пропозицію нічиєї від одного з гравців та повідомляє кімнату."""
        async with self._ws_manager.get_room_lock(game_id):
            async with self._session_factory() as session:
                repo = GameRepository(session)
                game = await repo.get_by_id(game_id)
                if game is None:
                    raise NotFoundError("Партію не знайдено.")
                if game.status != GameStatus.ACTIVE:
                    raise BadRequestError("Нічию можна пропонувати лише в активній партії.")

                player_color = self._resolve_player_color(game, user_id)
                if game.draw_offered_by == player_color:
                    raise BadRequestError("Ви вже надіслали пропозицію нічиєї.")

                await repo.update_game_state(game, draw_offered_by=player_color)
                now = utc_now()

            await self._ws_manager.broadcast(
                game_id,
                {
                    "type": "draw_offered",
                    "by": player_color,
                    "server_time": now.isoformat(),
                },
            )

    async def handle_accept_draw(self, game_id: UUID, user_id: UUID) -> None:
        """Приймає пропозицію нічиєї від суперника та завершує партію."""
        async with self._ws_manager.get_room_lock(game_id):
            async with self._session_factory() as session:
                repo = GameRepository(session)
                game = await repo.get_by_id(game_id)
                if game is None:
                    raise NotFoundError("Партію не знайдено.")
                if game.status != GameStatus.ACTIVE:
                    raise BadRequestError("Партія не є активною.")

                player_color = self._resolve_player_color(game, user_id)
                opponent_color = "black" if player_color == "white" else "white"
                if game.draw_offered_by != opponent_color:
                    raise BadRequestError("Немає активної пропозиції нічиєї від суперника.")

                now = utc_now()
                board_info = extract_board_info(game.pgn, game.fen)
                white_ms, black_ms = compute_live_clocks(
                    status=game.status,
                    initial_time_seconds=game.initial_time_seconds,
                    white_time_left_ms=game.white_time_left_ms,
                    black_time_left_ms=game.black_time_left_ms,
                    last_move_at=game.last_move_at,
                    turn=board_info.turn,
                    now=now,
                )

                result = GameResult.DRAW
                reason = TerminationReason.AGREEMENT
                updated_pgn = finalize_pgn_result(
                    game.pgn,
                    game.fen,
                    white_username=game.white_player.username if game.white_player else None,
                    black_username=game.black_player.username if game.black_player else None,
                    result=result,
                )

                finished_game = await repo.update_game_state(
                    game,
                    status=GameStatus.FINISHED,
                    result=result,
                    termination_reason=reason,
                    pgn=updated_pgn,
                    white_time_left_ms=white_ms,
                    black_time_left_ms=black_ms,
                    draw_offered_by=None,
                    finished_at=now,
                )

            self._ws_manager.cancel_timeout(game_id)
            await self._broadcast_game_over(finished_game, result, reason, now)

    async def handle_decline_draw(self, game_id: UUID, user_id: UUID) -> None:
        """Відхиляє активну пропозицію нічиєї від суперника."""
        async with self._ws_manager.get_room_lock(game_id):
            async with self._session_factory() as session:
                repo = GameRepository(session)
                game = await repo.get_by_id(game_id)
                if game is None:
                    raise NotFoundError("Партію не знайдено.")
                if game.status != GameStatus.ACTIVE:
                    raise BadRequestError("Партія не є активною.")

                player_color = self._resolve_player_color(game, user_id)
                opponent_color = "black" if player_color == "white" else "white"
                if game.draw_offered_by != opponent_color:
                    raise BadRequestError("Немає активної пропозиції нічиєї від суперника.")

                await repo.update_game_state(game, draw_offered_by=None)
                now = utc_now()

            await self._ws_manager.broadcast(
                game_id,
                {
                    "type": "draw_declined",
                    "by": player_color,
                    "server_time": now.isoformat(),
                },
            )

    async def handle_timeout(self, game_id: UUID) -> None:
        """Фонові перевірка та фіналізація партії при вичерпанні часу активного гравця."""
        async with self._ws_manager.get_room_lock(game_id):
            async with self._session_factory() as session:
                repo = GameRepository(session)
                game = await repo.get_by_id(game_id)
                if (
                    game is None
                    or game.status != GameStatus.ACTIVE
                    or game.initial_time_seconds is None
                ):
                    return

                now = utc_now()
                board_info = extract_board_info(game.pgn, game.fen)
                white_ms, black_ms = compute_live_clocks(
                    status=game.status,
                    initial_time_seconds=game.initial_time_seconds,
                    white_time_left_ms=game.white_time_left_ms,
                    black_time_left_ms=game.black_time_left_ms,
                    last_move_at=game.last_move_at,
                    turn=board_info.turn,
                    now=now,
                )

                active_ms = white_ms if board_info.turn == "white" else black_ms
                if active_ms is not None and active_ms > 0:
                    # Якщо до моменту спрацювання задачі ще залишився час, переплановуємо таймер
                    self._schedule_timer_for_game(game, turn=board_info.turn, now=now)
                    return

                finished_game, result, reason = await self._finalize_timeout_in_session(
                    repo=repo,
                    game=game,
                    turn=board_info.turn,
                    white_ms=white_ms or 0,
                    black_ms=black_ms or 0,
                    now=now,
                )

            await self._broadcast_game_over(finished_game, result, reason, now)

    async def _finalize_timeout_in_session(
        self,
        *,
        repo: GameRepository,
        game: Game,
        turn: Literal["white", "black"],
        white_ms: int,
        black_ms: int,
        now: datetime,
    ) -> tuple[Game, GameResult, TerminationReason]:
        """Фіксує поразку по таймауту в межах поточної сесії БД."""
        result = GameResult.BLACK_WIN if turn == "white" else GameResult.WHITE_WIN
        reason = TerminationReason.TIMEOUT
        updated_pgn = finalize_pgn_result(
            game.pgn,
            game.fen,
            white_username=game.white_player.username if game.white_player else None,
            black_username=game.black_player.username if game.black_player else None,
            result=result,
        )
        finished_game = await repo.update_game_state(
            game,
            status=GameStatus.FINISHED,
            result=result,
            termination_reason=reason,
            pgn=updated_pgn,
            white_time_left_ms=0 if turn == "white" else white_ms,
            black_time_left_ms=0 if turn == "black" else black_ms,
            draw_offered_by=None,
            finished_at=now,
        )
        return finished_game, result, reason

    async def _broadcast_game_over(
        self,
        game: Game,
        result: GameResult,
        reason: TerminationReason,
        now: datetime,
    ) -> None:
        """Розсилає подію завершення партії всім підключеним учасникам кімнати."""
        state = self._build_game_state(game, now=now)
        await self._ws_manager.broadcast(
            game.id,
            {
                "type": "game_over",
                "game": state.model_dump(mode="json"),
                "result": result,
                "termination_reason": reason,
                "server_time": now.isoformat(),
            },
        )

    def _schedule_timer_for_game(
        self,
        game: Game,
        *,
        turn: Literal["white", "black"],
        now: datetime,
    ) -> None:
        """Запускає фоновий таймер для активного гравця, якщо партія має контроль часу."""
        if game.status != GameStatus.ACTIVE or game.initial_time_seconds is None:
            return

        white_ms, black_ms = compute_live_clocks(
            status=game.status,
            initial_time_seconds=game.initial_time_seconds,
            white_time_left_ms=game.white_time_left_ms,
            black_time_left_ms=game.black_time_left_ms,
            last_move_at=game.last_move_at,
            turn=turn,
            now=now,
        )
        delay_ms = white_ms if turn == "white" else black_ms
        if delay_ms is None:
            return

        async def _on_timeout(target_game_id: UUID) -> None:
            await self.handle_timeout(target_game_id)

        self._ws_manager.schedule_timeout(game.id, delay_ms=delay_ms, on_timeout=_on_timeout)

    @staticmethod
    def _resolve_player_color(game: Game, user_id: UUID) -> Literal["white", "black"]:
        """Повертає колір учасника партії або підіймає ForbiddenError для сторонніх."""
        if game.white_player_id == user_id:
            return "white"
        if game.black_player_id == user_id:
            return "black"
        raise ForbiddenError("Ви не є учасником цієї партії.")

    @staticmethod
    def _build_game_state(game: Game, *, now: datetime) -> GameStateResponse:
        """Перетворює ORM-модель Game на повну відповідь GameStateResponse."""
        board_info = extract_board_info(game.pgn, game.fen)
        white_ms, black_ms = compute_live_clocks(
            status=game.status,
            initial_time_seconds=game.initial_time_seconds,
            white_time_left_ms=game.white_time_left_ms,
            black_time_left_ms=game.black_time_left_ms,
            last_move_at=game.last_move_at,
            turn=board_info.turn,
            now=now,
        )

        white_player = (
            GamePlayerInfo.model_validate(game.white_player)
            if game.white_player is not None
            else None
        )
        black_player = (
            GamePlayerInfo.model_validate(game.black_player)
            if game.black_player is not None
            else None
        )

        draw_offer: Literal["white", "black"] | None = None
        if game.draw_offered_by in ("white", "black"):
            draw_offer = game.draw_offered_by  # type: ignore[assignment]

        return GameStateResponse(
            id=game.id,
            invite_code=game.invite_code,
            invite_path=f"/api/v1/games/join/{game.invite_code}",
            is_public=game.is_public,
            status=game.status,
            white_player=white_player,
            black_player=black_player,
            created_by_id=game.created_by_id,
            fen=game.fen,
            pgn=game.pgn,
            moves_san=board_info.moves_san,
            last_move_san=board_info.last_move_san,
            last_move_uci=board_info.last_move_uci,
            turn=board_info.turn,
            is_check=board_info.is_check,
            time_control=game.time_control,
            initial_time_seconds=game.initial_time_seconds,
            increment_seconds=game.increment_seconds,
            white_time_left_ms=white_ms,
            black_time_left_ms=black_ms,
            draw_offered_by=draw_offer,
            result=game.result,
            termination_reason=game.termination_reason,
            created_at=game.created_at,
            started_at=game.started_at,
            last_move_at=game.last_move_at,
            finished_at=game.finished_at,
            server_time=now,
        )
