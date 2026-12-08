"""Репозиторій доступу до даних шахових партій, лобі, статистики та історії."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.game import Game, GameResult, GameStatus


class GameRepository:
    """Інкапсулює ORM-запити до таблиці `games`."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    @staticmethod
    def _game_load_options() -> tuple[Any, ...]:
        """Повертає опції жадібного завантаження гравців партії."""
        return (
            joinedload(Game.white_player),
            joinedload(Game.black_player),
            joinedload(Game.created_by),
        )

    async def get_by_id(self, game_id: UUID) -> Game | None:
        """Шукає партію за UUID із підвантаженням профілів учасників."""
        stmt = (
            select(Game)
            .options(*self._game_load_options())
            .execution_options(populate_existing=True)
            .where(Game.id == game_id)
        )
        return (await self._db.execute(stmt)).scalar_one_or_none()

    async def get_by_invite_code(self, invite_code: str) -> Game | None:
        """Шукає партію за кодом запрошення."""
        stmt = (
            select(Game)
            .options(*self._game_load_options())
            .where(Game.invite_code == invite_code.strip())
        )
        return (await self._db.execute(stmt)).scalar_one_or_none()

    async def create_game(
        self,
        *,
        created_by_id: UUID,
        white_player_id: UUID | None,
        black_player_id: UUID | None,
        is_public: bool,
        time_control: str | None,
        initial_time_seconds: int | None,
        increment_seconds: int,
        white_time_left_ms: int | None,
        black_time_left_ms: int | None,
    ) -> Game:
        """Створює нову кімнату очікування партії та повертає завантажену модель."""
        game = Game(
            created_by_id=created_by_id,
            white_player_id=white_player_id,
            black_player_id=black_player_id,
            is_public=is_public,
            status=GameStatus.WAITING,
            time_control=time_control,
            initial_time_seconds=initial_time_seconds,
            increment_seconds=increment_seconds,
            white_time_left_ms=white_time_left_ms,
            black_time_left_ms=black_time_left_ms,
        )
        self._db.add(game)
        await self._db.commit()
        loaded = await self.get_by_id(game.id)
        assert loaded is not None
        return loaded

    async def get_public_lobby(self, limit: int, offset: int) -> tuple[list[Game], int]:
        """Повертає пагінований список відкритих публічних кімнат у статусі waiting."""
        base_filter = (
            Game.status == GameStatus.WAITING,
            Game.is_public.is_(True),
        )
        count_stmt = select(func.count(Game.id)).where(*base_filter)
        total = int((await self._db.execute(count_stmt)).scalar_one() or 0)
        if total == 0:
            return [], 0

        items_stmt = (
            select(Game)
            .options(*self._game_load_options())
            .where(*base_filter)
            .order_by(Game.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        games = list((await self._db.execute(items_stmt)).scalars().all())
        return games, total

    async def join_game(self, game: Game, user_id: UUID, started_at: datetime) -> Game:
        """Приєднує другого гравця на вільний колір та переводить партію в статус active."""
        game_id = game.id
        if game.white_player_id is None:
            game.white_player_id = user_id
        elif game.black_player_id is None:
            game.black_player_id = user_id

        game.status = GameStatus.ACTIVE
        game.started_at = started_at
        game.last_move_at = started_at
        await self._db.commit()
        loaded = await self.get_by_id(game_id)
        assert loaded is not None
        return loaded

    async def update_game_state(self, game: Game, **fields: Any) -> Game:
        """Оновлює стан партії в базі даних та повертає актуальний об'єкт."""
        game_id = game.id
        for key, value in fields.items():
            setattr(game, key, value)
        await self._db.commit()
        loaded = await self.get_by_id(game_id)
        assert loaded is not None
        return loaded

    async def delete_game(self, game: Game) -> None:
        """Видаляє кімнату партії з бази даних."""
        await self._db.delete(game)
        await self._db.commit()

    async def get_user_stats(self, user_id: UUID) -> dict[str, int]:
        """Агрегує кількість партій, перемог, поразок і нічиїх для гравця."""
        win_condition = or_(
            and_(Game.white_player_id == user_id, Game.result == GameResult.WHITE_WIN),
            and_(Game.black_player_id == user_id, Game.result == GameResult.BLACK_WIN),
        )
        loss_condition = or_(
            and_(Game.white_player_id == user_id, Game.result == GameResult.BLACK_WIN),
            and_(Game.black_player_id == user_id, Game.result == GameResult.WHITE_WIN),
        )
        draw_condition = Game.result == GameResult.DRAW

        stmt = select(
            func.count(Game.id).label("total_games"),
            func.coalesce(func.sum(case((win_condition, 1), else_=0)), 0).label("wins"),
            func.coalesce(func.sum(case((loss_condition, 1), else_=0)), 0).label("losses"),
            func.coalesce(func.sum(case((draw_condition, 1), else_=0)), 0).label("draws"),
        ).where(
            Game.status == GameStatus.FINISHED,
            or_(Game.white_player_id == user_id, Game.black_player_id == user_id),
        )

        row = (await self._db.execute(stmt)).one()
        return {
            "total_games": int(row.total_games or 0),
            "wins": int(row.wins or 0),
            "losses": int(row.losses or 0),
            "draws": int(row.draws or 0),
        }

    async def get_finished_games_for_user(
        self,
        user_id: UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[Game], int]:
        """Повертає пагінований список завершених партій гравця та їх загальну кількість."""
        base_filter = (
            Game.status == GameStatus.FINISHED,
            or_(Game.white_player_id == user_id, Game.black_player_id == user_id),
        )

        count_stmt = select(func.count(Game.id)).where(*base_filter)
        total = int((await self._db.execute(count_stmt)).scalar_one() or 0)

        if total == 0:
            return [], 0

        items_stmt = (
            select(Game)
            .options(
                joinedload(Game.white_player),
                joinedload(Game.black_player),
            )
            .where(*base_filter)
            .order_by(Game.finished_at.desc().nulls_last(), Game.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        games = list((await self._db.execute(items_stmt)).scalars().all())
        return games, total
