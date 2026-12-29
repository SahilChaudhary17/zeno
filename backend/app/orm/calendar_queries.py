from collections.abc import Sequence
from datetime import date, datetime

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import Event, GoogleCalendar, GoogleConnection


async def connection(db: AsyncSession, user_id: int) -> GoogleConnection | None:
    return await db.scalar(select(GoogleConnection).where(GoogleConnection.user_id == user_id))


async def calendars(db: AsyncSession, connection_id: int) -> Sequence[GoogleCalendar]:
    query = (
        select(GoogleCalendar)
        .where(GoogleCalendar.connection_id == connection_id)
        .order_by(GoogleCalendar.primary.desc(), GoogleCalendar.name, GoogleCalendar.id)
    )
    return (await db.scalars(query)).all()


async def calendar_events(
    db: AsyncSession, calendar_row_id: int, first: date | None = None, last: date | None = None
) -> Sequence[Event]:
    """This calendar's imported events, deleted ones too (they keep a deletion from coming
    back), optionally only those on days `first` to `last` in Google."""
    query = select(Event).where(Event.google_calendar_id == calendar_row_id)
    if first is not None and last is not None:
        query = query.where(Event.google_date >= first, Event.google_date <= last)
    return (await db.scalars(query)).all()


async def lock(db: AsyncSession, connection_id: int, now: datetime, stale: datetime) -> bool:
    """Mark a sync as running, unless one already is (one started before `stale` has died).
    Commits. One conditional UPDATE, so two requests can't both take it."""
    result = await db.execute(
        update(GoogleConnection)
        .where(
            GoogleConnection.id == connection_id,
            or_(
                GoogleConnection.sync_started_at.is_(None), GoogleConnection.sync_started_at < stale
            ),
        )
        .values(sync_started_at=now)
    )
    await db.commit()
    return bool(result.rowcount)  # type: ignore[attr-defined]


async def finish(
    db: AsyncSession,
    connection_id: int,
    *,
    synced_at: datetime | None,
    error: str | None,
    status: str,
) -> None:
    """End a sync: free the lock and record how it went. Commits."""
    values: dict[str, object] = {"sync_started_at": None, "last_error": error, "status": status}
    if synced_at is not None:
        values["last_synced_at"] = synced_at
    await db.execute(
        update(GoogleConnection).where(GoogleConnection.id == connection_id).values(**values)
    )
    await db.commit()


async def due_connections(
    db: AsyncSession, before: datetime, limit: int
) -> Sequence[GoogleConnection]:
    """Working connections not synced since `before`, longest-waiting first."""
    query = (
        select(GoogleConnection)
        .where(
            GoogleConnection.status == "active",
            or_(
                GoogleConnection.last_synced_at.is_(None), GoogleConnection.last_synced_at < before
            ),
        )
        .order_by(GoogleConnection.last_synced_at.is_not(None), GoogleConnection.last_synced_at)
        .limit(limit)
    )
    return (await db.scalars(query)).all()
