"""planner pages: health, wallet, calendar, goals, reading, journal, review, people, lifestyle

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-26 19:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def _col(name: str, kind: sa.types.TypeEngine, null: bool = False, **kw: object) -> sa.Column:  # type: ignore[type-arg]
    return sa.Column(name, kind, nullable=null, **kw)  # type: ignore[arg-type]


def _table(
    table: str,
    *columns: sa.Column,  # type: ignore[type-arg]
    parent: tuple[str, str] | None = None,
    unique: tuple[str, ...] | None = None,
    index: tuple[str, ...] | None = None,
    index_name: str | None = None,
) -> None:
    constraints: list[sa.schema.SchemaItem] = [
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f(f"fk_{table}_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{table}")),
    ]
    if parent:
        column, target = parent
        constraints.append(
            sa.ForeignKeyConstraint(
                [column],
                [f"{target}.id"],
                name=op.f(f"fk_{table}_{column}_{target}"),
                ondelete="CASCADE",
            )
        )
    if unique:
        constraints.append(sa.UniqueConstraint(*unique, name=index_name))
    op.create_table(
        table, *columns, _col("id", _ID), _col("user_id", sa.BigInteger()), *constraints
    )
    if index:
        op.create_index(index_name or f"ix_{table}_user_id_date", table, list(index))


def upgrade() -> None:
    s, i, big, d, t, dt, flag = (
        sa.String,
        sa.Integer,
        sa.BigInteger,
        sa.Date,
        sa.Time,
        sa.DateTime,
        sa.Boolean,
    )
    by_date = ("user_id", "date")

    op.add_column("books", _col("status", s(10), server_default="reading"))
    op.add_column("books", _col("rating", i(), True))
    op.add_column("books", _col("notes", s(1000), True))
    op.add_column("books", _col("queue_position", i(), server_default="0"))
    op.add_column("books", _col("finished_on", d(), True))
    op.add_column("books", _col("deleted_at", dt(), True))
    op.add_column("bills", _col("repeats_monthly", flag(), server_default=sa.text("0")))
    op.add_column("bills", _col("deleted_at", dt(), True))
    op.add_column("events", _col("start", t(), True))
    op.add_column("events", _col("end", t(), True))
    op.add_column("events", _col("category", s(10), True))
    op.add_column("events", _col("budget_minor", big(), True))

    _table(
        "workout_sets",
        _col("date", d()),
        _col("exercise", s(60)),
        _col("muscle", s(10)),
        _col("reps", i()),
        _col("done", flag()),
        _col("deleted_at", dt(), True),
        index=by_date,
    )
    _table(
        "sleep_logs",
        _col("date", d()),
        _col("bed", t()),
        _col("wake", t()),
        unique=by_date,
        index_name="uq_sleep_logs_user_id_date",
    )
    _table("food_portions", _col("date", d()), _col("food_group", s(10)), index=by_date)
    _table(
        "meals",
        _col("date", d()),
        _col("title", s(80)),
        _col("deleted_at", dt(), True),
        index=by_date,
    )
    _table(
        "jars",
        _col("name", s(60)),
        _col("target_minor", big()),
        _col("saved_minor", big()),
        _col("monthly_minor", big(), True),
        _col("deleted_at", dt(), True),
        index=("user_id",),
        index_name="ix_jars_user_id",
    )
    _table(
        "goals",
        _col("name", s(80)),
        _col("why", s(300), True),
        _col("target_date", d(), True),
        _col("notes", s(1000), True),
        _col("jar_id", big(), True),
        _col("habit_id", big(), True),
        _col("created_at", dt()),
        _col("deleted_at", dt(), True),
        index=("user_id",),
        index_name="ix_goals_user_id",
    )
    _table(
        "milestones",
        _col("goal_id", big()),
        _col("title", s(120)),
        _col("position", i()),
        _col("done", flag()),
        _col("done_on", d(), True),
        _col("deleted_at", dt(), True),
        parent=("goal_id", "goals"),
        index=("user_id", "goal_id"),
        index_name="ix_milestones_user_id_goal_id",
    )
    _table(
        "list_items",
        _col("list_name", s(10)),
        _col("text", s(120)),
        _col("person_id", big(), True),
        _col("event_id", big(), True),
        _col("meal_id", big(), True),
        _col("subject_id", big(), True),
        _col("done", flag()),
        _col("deleted_at", dt(), True),
        index=("user_id", "list_name"),
        index_name="ix_list_items_user_id_list",
    )
    _table(
        "cards",
        _col("deck", s(10)),
        _col("subject_id", big(), True),
        _col("front", s(200)),
        _col("back", s(300)),
        _col("level", i()),
        _col("xp", i()),
        _col("deleted_at", dt(), True),
        index=("user_id", "deck"),
        index_name="ix_cards_user_id_deck",
    )
    _table(
        "reviews",
        _col("week_start", d()),
        _col("went_well", s(500), True),
        _col("change_next", s(500), True),
        _col("highlights_json", sa.JSON()),
        _col("stats_json", sa.JSON()),
        _col("created_at", dt()),
        unique=("user_id", "week_start"),
        index_name="uq_reviews_user_id_week",
    )
    _table(
        "people",
        _col("name", s(60)),
        _col("relation", s(40), True),
        _col("birthday", d(), True),
        _col("call_every_days", i(), True),
        _col("last_called", d(), True),
        _col("deleted_at", dt(), True),
        index=("user_id",),
        index_name="ix_people_user_id",
    )
    _table(
        "chores",
        _col("title", s(80)),
        _col("member_ids", sa.JSON()),
        _col("turn", i()),
        _col("deleted_at", dt(), True),
        index=("user_id",),
        index_name="ix_chores_user_id",
    )
    _table(
        "chore_logs",
        _col("chore_id", big()),
        _col("person_id", big()),
        _col("date", d()),
        parent=("chore_id", "chores"),
        index=by_date,
    )
    _table(
        "plants",
        _col("kind", s(10)),
        _col("name", s(60)),
        _col("every_days", i()),
        _col("last_watered", d(), True),
        _col("planted_on", d(), True),
        _col("harvest_days", i(), True),
        _col("bed_no", i(), True),
        _col("deleted_at", dt(), True),
        index=("user_id",),
        index_name="ix_plants_user_id",
    )
    _table("practices", _col("date", d()), _col("kind", s(10)), _col("minutes", i()), index=by_date)
    _table(
        "prefs",
        _col("key", s(20)),
        _col("value_json", sa.JSON()),
        unique=("user_id", "key"),
        index_name="uq_prefs_user_id_key",
    )
    _table(
        "subjects",
        _col("name", s(60)),
        _col("exam_date", d(), True),
        _col("weekday", i(), True),
        _col("class_time", t(), True),
        _col("deleted_at", dt(), True),
        index=("user_id",),
        index_name="ix_subjects_user_id",
    )
    _table(
        "stops",
        _col("event_id", big()),
        _col("day_no", i()),
        _col("position", i()),
        _col("name", s(80)),
        _col("stay_minutes", i()),
        _col("x", i()),
        _col("y", i()),
        _col("mode", s(10)),
        _col("deleted_at", dt(), True),
        parent=("event_id", "events"),
        index=("user_id", "event_id"),
        index_name="ix_stops_user_id_event_id",
    )


def downgrade() -> None:
    for table in (
        "stops",
        "subjects",
        "prefs",
        "practices",
        "plants",
        "chore_logs",
        "chores",
        "people",
        "reviews",
        "cards",
        "list_items",
        "milestones",
        "goals",
        "jars",
        "meals",
        "food_portions",
        "sleep_logs",
        "workout_sets",
    ):
        op.drop_table(table)
    for table, columns in (
        ("events", ("budget_minor", "category", "end", "start")),
        ("bills", ("deleted_at", "repeats_monthly")),
        (
            "books",
            ("deleted_at", "finished_on", "queue_position", "notes", "rating", "status"),
        ),
    ):
        for column in columns:
            op.drop_column(table, column)
