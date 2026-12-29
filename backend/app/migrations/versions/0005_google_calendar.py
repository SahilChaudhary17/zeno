"""import from Google Calendar

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-29 00:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Existing events are Zeno's own: source "zeno", no Google link."""
    op.create_table(
        "google_connections",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "user_id",
            sa.BigInteger(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("refresh_token_enc", sa.Text(), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(), nullable=True),
        sa.Column("sync_started_at", sa.DateTime(), nullable=True),
        sa.Column("last_error", sa.String(40), nullable=True),
        sa.Column("auto_categorise", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("user_id", name="uq_google_connections_user_id"),
    )
    op.create_table(
        "google_calendars",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "user_id",
            sa.BigInteger(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "connection_id",
            sa.BigInteger(),
            sa.ForeignKey("google_connections.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("calendar_id", sa.String(255), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("color", sa.String(9), nullable=True),
        sa.Column("primary", sa.Boolean(), nullable=False),
        sa.Column("selected", sa.Boolean(), nullable=False),
        sa.UniqueConstraint(
            "connection_id", "calendar_id", name="uq_google_calendars_connection_calendar"
        ),
    )
    op.create_index("ix_google_calendars_connection_id", "google_calendars", ["connection_id"])
    op.add_column(
        "events", sa.Column("source", sa.String(10), nullable=False, server_default="zeno")
    )
    op.add_column(
        "events",
        sa.Column(
            "google_calendar_id",
            sa.BigInteger(),
            sa.ForeignKey(
                "google_calendars.id", ondelete="SET NULL", name="fk_events_google_calendar_id"
            ),
            nullable=True,
        ),
    )
    op.add_column("events", sa.Column("external_id", sa.String(1024), nullable=True))
    op.add_column("events", sa.Column("google_date", sa.Date(), nullable=True))
    op.add_column("events", sa.Column("edited_at", sa.DateTime(), nullable=True))
    op.create_unique_constraint(
        "uq_events_google_event_day",
        "events",
        ["google_calendar_id", "external_id", "google_date"],
    )


def downgrade() -> None:
    """Imported events become ordinary events: their Google link is dropped."""
    op.drop_constraint("uq_events_google_event_day", "events", type_="unique")
    op.drop_constraint("fk_events_google_calendar_id", "events", type_="foreignkey")
    op.drop_column("events", "edited_at")
    op.drop_column("events", "google_date")
    op.drop_column("events", "external_id")
    op.drop_column("events", "google_calendar_id")
    op.drop_column("events", "source")
    op.drop_index("ix_google_calendars_connection_id", "google_calendars")
    op.drop_table("google_calendars")
    op.drop_table("google_connections")
