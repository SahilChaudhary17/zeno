"""Shared handler helpers."""

from datetime import date, datetime, time, timedelta
from typing import Annotated, Any

from pydantic import AfterValidator, WithJsonSchema

from app.custom_types.tools import HandlerResult
from app.orm.base import Base
from app.services.tools import undo
from app.services.tools.context import ToolContext


def _wall_clock(value: time) -> time:
    """Times are the user's local clock. Models like to add a `Z`, which would mean UTC."""
    return value.replace(tzinfo=None, second=0, microsecond=0)


LocalTime = Annotated[
    time,
    AfterValidator(_wall_clock),
    WithJsonSchema({"type": "string", "description": "Local time, 24 hour, HH:MM"}),
]


def add_minutes(value: time, minutes: int) -> time | None:
    """`value` plus minutes, or None if that crosses midnight."""
    total = value.hour * 60 + value.minute + minutes
    if not 0 <= total < 24 * 60:
        return None
    return time(total // 60, total % 60)


def minutes_of(value: time) -> int:
    return value.hour * 60 + value.minute


def hhmm(value: time) -> str:
    return value.strftime("%H:%M")


async def soft_delete(
    ctx: ToolContext, row: Any, table: str, summary: dict[str, Any]
) -> HandlerResult:
    """Tier 2: hide the row; undo shows it again, unless it changed since."""
    stamp = ctx.now
    row.deleted_at = stamp
    await ctx.db.flush()
    inverse = [undo.update_op(table, row.id, {"deleted_at": None}, {"deleted_at": stamp})]
    return HandlerResult(summary, inverse)


_BOOKKEEPING = frozenset({"id", "user_id", "created_at", "updated_at"})


async def create(
    ctx: ToolContext,
    row: Base,
    table: str,
    summary: dict[str, Any],
    *,
    reused: bool = False,
) -> HandlerResult:
    """Add a row; undo removes it. `reused`: later calls write into this same row (the day's
    steps, mood, journal), so undo is refused once it holds something else."""
    ctx.db.add(row)
    await ctx.db.flush()
    expect = None
    if reused:
        columns = (c.name for c in row.__table__.columns if c.name not in _BOOKKEEPING)
        expect = {name: getattr(row, name) for name in columns}
    return HandlerResult(summary, [undo.delete_op(table, row.id, expect)])  # type: ignore[attr-defined]


async def update(
    ctx: ToolContext, row: Any, table: str, summary: dict[str, Any], **changes: Any
) -> HandlerResult:
    """Set columns; undo puts them back unless they changed since."""
    before = {name: getattr(row, name) for name in changes}
    for name, value in changes.items():
        setattr(row, name, value)
    await ctx.db.flush()
    return HandlerResult(summary, [undo.update_op(table, row.id, before, changes)])


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def stamp(value: datetime) -> str:
    return value.isoformat()
