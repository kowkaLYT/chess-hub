"""Початкова міграція: створення таблиць users та games і переліків статусів партії.

Ідентифікатор ревізії: 0001_initial_users_and_games
Батьківська ревізія: None
Дата створення: 2026-12-08 20:10:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# Ідентифікатори ревізії, які використовує Alembic
revision: str = "0001_initial_users_and_games"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Опис Enum-типів PostgreSQL без автоматичного повторного створення під час create_table
game_status_enum = postgresql.ENUM(
    "waiting",
    "active",
    "finished",
    name="game_status",
    create_type=False,
)
game_result_enum = postgresql.ENUM(
    "white_win",
    "black_win",
    "draw",
    name="game_result",
    create_type=False,
)
termination_reason_enum = postgresql.ENUM(
    "checkmate",
    "resign",
    "timeout",
    "stalemate",
    "insufficient_material",
    "fifty_move_rule",
    "threefold_repetition",
    "agreement",
    name="termination_reason",
    create_type=False,
)


def upgrade() -> None:
    """Створює переліки, таблиці users і games, а також усі необхідні індекси."""
    bind = op.get_bind()
    game_status_enum.create(bind, checkfirst=True)
    game_result_enum.create(bind, checkfirst=True)
    termination_reason_enum.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("username", sa.String(length=32), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)

    op.create_table(
        "games",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("white_player_id", sa.Uuid(), nullable=True),
        sa.Column("black_player_id", sa.Uuid(), nullable=True),
        sa.Column("status", game_status_enum, nullable=False),
        sa.Column("result", game_result_enum, nullable=True),
        sa.Column("termination_reason", termination_reason_enum, nullable=True),
        sa.Column("fen", sa.Text(), nullable=False),
        sa.Column("pgn", sa.Text(), nullable=False),
        sa.Column("time_control", sa.String(length=32), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["black_player_id"],
            ["users.id"],
            name=op.f("fk_games_black_player_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["white_player_id"],
            ["users.id"],
            name=op.f("fk_games_white_player_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_games")),
    )
    op.create_index(op.f("ix_games_black_player_id"), "games", ["black_player_id"], unique=False)
    op.create_index(op.f("ix_games_status"), "games", ["status"], unique=False)
    op.create_index(op.f("ix_games_white_player_id"), "games", ["white_player_id"], unique=False)


def downgrade() -> None:
    """Видаляє таблиці games та users, індекси й переліки Enum."""
    op.drop_index(op.f("ix_games_white_player_id"), table_name="games")
    op.drop_index(op.f("ix_games_status"), table_name="games")
    op.drop_index(op.f("ix_games_black_player_id"), table_name="games")
    op.drop_table("games")

    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

    bind = op.get_bind()
    termination_reason_enum.drop(bind, checkfirst=True)
    game_result_enum.drop(bind, checkfirst=True)
    game_status_enum.drop(bind, checkfirst=True)
