"""Shared by the page read services. Every query filters by the signed-in user's id."""

from collections.abc import Iterable
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.base import Base
from app.orm.models import User

_HIDDEN = {"user_id", "deleted_at"}


async def owned[M: Base](
    db: AsyncSession, model: type[M], user_id: int, *where: Any, order: Any = None
) -> list[M]:
    """The user's live rows of one table."""
    query = select(model).where(model.user_id == user_id, *where)  # type: ignore[attr-defined]
    if hasattr(model, "deleted_at"):
        query = query.where(model.deleted_at.is_(None))  # type: ignore[attr-defined]
    query = query.order_by(*(order if order is not None else (model.id,)))  # type: ignore[attr-defined]
    return list(await db.scalars(query))


def plain(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, time):
        return value.strftime("%H:%M")
    return value


def out(row: Base, **extra: Any) -> dict[str, Any]:
    columns = (c.name for c in row.__table__.columns)
    data = {name: plain(getattr(row, name)) for name in columns if name not in _HIDDEN}
    return data | extra


def outs(rows: Iterable[Base]) -> list[dict[str, Any]]:
    return [out(r) for r in rows]


def today_of(user: User) -> date:
    return datetime.now(ZoneInfo(user.timezone)).date()


def days(start: date, count: int) -> list[date]:
    return [start + timedelta(days=i) for i in range(count)]


def local_date(value: datetime, user: User) -> date:
    return value.replace(tzinfo=UTC).astimezone(ZoneInfo(user.timezone)).date()


def next_yearly(born: date, today: date) -> date:
    """The next anniversary; 29 February falls on 1 March in other years."""
    for year in (today.year, today.year + 1):
        try:
            coming = born.replace(year=year)
        except ValueError:
            coming = date(year, 3, 1)
        if coming >= today:
            return coming
    raise AssertionError("unreachable")
