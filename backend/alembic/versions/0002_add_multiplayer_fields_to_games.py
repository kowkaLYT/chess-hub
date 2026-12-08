"""Додавання полів мультиплеєра, лобі, таймерів та пропозиції нічиєї до таблиці games.

Ідентифікатор ревізії: 0002_add_multiplayer_fields_to_games
Батьківська ревізія: 0001_initial_users_and_games
Дата створення: 2026-12-08 21:20:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# Ідентифікатори ревізії, які використовує Alembic
revision: str = "0002_add_multiplayer_fields_to_games"
down_revision: str | Sequence[str] | None = "0001_initial_users_and_games"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Додає колонки кімнат, таймерів і пропозиції нічиєї до таблиці games."""
    op.add_column("games", sa.Column("created_by_id", sa.Uuid(), nullable=True))
    op.add_column("games", sa.Column("invite_code", sa.String(length=16), nullable=True))
    op.add_column(
        "games",
        sa.Column("is_public", sa.Boolean(), server_default=sa.text("true"), nullable=False),
    )
    op.add_column("games", sa.Column("initial_time_seconds", sa.Integer(), nullable=True))
    op.add_column(
        "games",
        sa.Column("increment_seconds", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column("games", sa.Column("white_time_left_ms", sa.BigInteger(), nullable=True))
    op.add_column("games", sa.Column("black_time_left_ms", sa.BigInteger(), nullable=True))
    op.add_column("games", sa.Column("draw_offered_by", sa.String(length=10), nullable=True))
    op.add_column("games", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("games", sa.Column("last_move_at", sa.DateTime(timezone=True), nullable=True))

    # Заповнюємо унікальний код запрошення для наявних записів перед обмеженням NOT NULL
    op.execute(
        "UPDATE games SET invite_code = substr(md5(id::text), 1, 12) WHERE invite_code IS NULL"
    )
    op.alter_column(
        "games",
        "invite_code",
        existing_type=sa.String(length=16),
        nullable=False,
    )

    op.create_foreign_key(
        op.f("fk_games_created_by_id_users"),
        "games",
        "users",
        ["created_by_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(op.f("ix_games_created_by_id"), "games", ["created_by_id"], unique=False)
    op.create_index(op.f("ix_games_invite_code"), "games", ["invite_code"], unique=True)
    op.create_index(op.f("ix_games_is_public"), "games", ["is_public"], unique=False)


def downgrade() -> None:
    """Видаляє поля мультиплеєра, індекси та зовнішній ключ із таблиці games."""
    op.drop_index(op.f("ix_games_is_public"), table_name="games")
    op.drop_index(op.f("ix_games_invite_code"), table_name="games")
    op.drop_index(op.f("ix_games_created_by_id"), table_name="games")
    op.drop_constraint(op.f("fk_games_created_by_id_users"), "games", type_="foreignkey")

    op.drop_column("games", "last_move_at")
    op.drop_column("games", "started_at")
    op.drop_column("games", "draw_offered_by")
    op.drop_column("games", "black_time_left_ms")
    op.drop_column("games", "white_time_left_ms")
    op.drop_column("games", "increment_seconds")
    op.drop_column("games", "initial_time_seconds")
    op.drop_column("games", "is_public")
    op.drop_column("games", "invite_code")
    op.drop_column("games", "created_by_id")
