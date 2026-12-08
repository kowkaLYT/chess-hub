"""Сервісний шар для керування профілем, паролем, статистикою та історією партій."""

from typing import Any, Literal
from uuid import UUID

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.security import hash_password, verify_password
from app.models.game import Game, GameResult
from app.models.user import User
from app.modules.games.repository import GameRepository
from app.modules.games.schemas import GameHistoryItem, PaginatedGameHistoryResponse
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import (
    ChangePasswordRequest,
    UserMeResponse,
    UserPublicResponse,
    UserStatsResponse,
    UserUpdateRequest,
)


class UserService:
    """Бізнес-логіка роботи з акаунтами користувачів, статистикою та історією."""

    def __init__(
        self,
        user_repository: UserRepository,
        game_repository: GameRepository,
    ) -> None:
        self._user_repo = user_repository
        self._game_repo = game_repository

    def get_me(self, current_user: User) -> UserMeResponse:
        """Повертає приватний профіль поточного користувача."""
        return UserMeResponse.model_validate(current_user)

    async def update_me(self, current_user: User, payload: UserUpdateRequest) -> UserMeResponse:
        """Оновлює username або email поточного користувача з перевіркою унікальності."""
        updates: dict[str, Any] = {}

        if (
            payload.username is not None
            and payload.username.lower() != current_user.username.lower()
        ):
            if await self._user_repo.exists_by_username(
                payload.username,
                exclude_user_id=current_user.id,
            ):
                raise ConflictError("Користувач із таким іменем вже існує.")
            updates["username"] = payload.username
        elif payload.username is not None and payload.username != current_user.username:
            # Дозволяємо зміну регістру власного імені користувача без конфлікту
            updates["username"] = payload.username

        if payload.email is not None and payload.email != current_user.email:
            if await self._user_repo.exists_by_email(
                payload.email,
                exclude_user_id=current_user.id,
            ):
                raise ConflictError("Користувач із таким email вже існує.")
            updates["email"] = payload.email

        if not updates:
            return UserMeResponse.model_validate(current_user)

        updated_user = await self._user_repo.update(current_user, **updates)
        return UserMeResponse.model_validate(updated_user)

    async def change_password(
        self,
        current_user: User,
        payload: ChangePasswordRequest,
    ) -> None:
        """Змінює пароль користувача після перевірки поточного пароля."""
        if not verify_password(payload.current_password, current_user.hashed_password):
            raise BadRequestError("Поточний пароль вказано невірно.")

        if verify_password(payload.new_password, current_user.hashed_password):
            raise BadRequestError("Новий пароль має відрізнятися від поточного.")

        new_hashed_password = hash_password(payload.new_password)
        await self._user_repo.update(current_user, hashed_password=new_hashed_password)

    async def deactivate_me(self, current_user: User) -> None:
        """Деактивує обліковий запис поточного користувача."""
        await self._user_repo.deactivate(current_user)

    async def _get_active_user_or_404(self, user_id: UUID) -> User:
        """Повертає активного користувача за UUID або підіймає 404 NotFoundError."""
        user = await self._user_repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise NotFoundError("Користувача не знайдено.")
        return user

    async def get_public_profile_by_id(self, user_id: UUID) -> UserPublicResponse:
        """Повертає публічний профіль гравця за його UUID."""
        user = await self._get_active_user_or_404(user_id)
        return UserPublicResponse.model_validate(user)

    async def get_public_profile_by_username(self, username: str) -> UserPublicResponse:
        """Повертає публічний профіль гравця за його іменем користувача."""
        user = await self._user_repo.get_by_username(username)
        if user is None or not user.is_active:
            raise NotFoundError("Користувача не знайдено.")
        return UserPublicResponse.model_validate(user)

    async def get_stats(self, user_id: UUID) -> UserStatsResponse:
        """Обчислює статистику завершених партій та відсоток перемог гравця."""
        await self._get_active_user_or_404(user_id)
        raw_stats = await self._game_repo.get_user_stats(user_id)
        total_games = raw_stats["total_games"]
        wins = raw_stats["wins"]
        win_rate = round((wins / total_games) * 100, 2) if total_games > 0 else 0.0

        return UserStatsResponse(
            user_id=user_id,
            total_games=total_games,
            wins=wins,
            losses=raw_stats["losses"],
            draws=raw_stats["draws"],
            win_rate=win_rate,
        )

    async def get_games(
        self,
        user_id: UUID,
        limit: int,
        offset: int,
    ) -> PaginatedGameHistoryResponse:
        """Повертає пагіновану історію завершених партій гравця."""
        await self._get_active_user_or_404(user_id)
        games, total = await self._game_repo.get_finished_games_for_user(
            user_id=user_id,
            limit=limit,
            offset=offset,
        )
        items = [self._map_game_to_history_item(game=game, user_id=user_id) for game in games]
        return PaginatedGameHistoryResponse(
            items=items,
            total=total,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def _map_game_to_history_item(game: Game, user_id: UUID) -> GameHistoryItem:
        """Перетворює ORM-модель партії на елемент історії відносно обраного гравця."""
        is_white = game.white_player_id == user_id
        player_color: Literal["white", "black"] = "white" if is_white else "black"
        opponent = game.black_player if is_white else game.white_player
        opponent_id = game.black_player_id if is_white else game.white_player_id

        outcome: Literal["win", "loss", "draw"] | None = None
        if game.result == GameResult.DRAW:
            outcome = "draw"
        elif game.result == GameResult.WHITE_WIN:
            outcome = "win" if is_white else "loss"
        elif game.result == GameResult.BLACK_WIN:
            outcome = "loss" if is_white else "win"

        return GameHistoryItem(
            id=game.id,
            player_color=player_color,
            opponent_id=opponent_id,
            opponent_username=opponent.username if opponent is not None else None,
            result=game.result,
            outcome=outcome,
            termination_reason=game.termination_reason,
            time_control=game.time_control,
            created_at=game.created_at,
            finished_at=game.finished_at,
        )
