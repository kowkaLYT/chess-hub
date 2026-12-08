"""${message}

Ідентифікатор ревізії: ${up_revision}
Батьківська ревізія: ${down_revision | comma,n}
Дата створення: ${create_date}
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

${imports if imports else ""}

# Ідентифікатори ревізії, які використовує Alembic
revision: str = ${repr(up_revision)}
down_revision: str | Sequence[str] | None = ${repr(down_revision)}
branch_labels: str | Sequence[str] | None = ${repr(branch_labels)}
depends_on: str | Sequence[str] | None = ${repr(depends_on)}


def upgrade() -> None:
    """Застосовує зміни схеми бази даних."""
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """Відкочує зміни схеми бази даних."""
    ${downgrades if downgrades else "pass"}
