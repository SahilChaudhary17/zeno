"""goal and trip completion

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-29 00:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Existing goals and trips stay open: null means not completed."""
    op.add_column("goals", sa.Column("completed_on", sa.Date(), nullable=True))
    op.add_column("events", sa.Column("completed_on", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("events", "completed_on")
    op.drop_column("goals", "completed_on")
