"""Репозиторій доступу до даних шахових партій (статистика та історія)."""

from uuid import UUID

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.game import Game, GameResult, GameStatus


class GameRepository:
    """Інкапсулює ORM-запити до таблиці `games`."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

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
