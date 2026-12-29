"""habit weekdays

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-29 00:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Existing habits keep no schedule: any days, as before."""
    op.add_column("habits", sa.Column("weekdays_mask", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("habits", "weekdays_mask")
