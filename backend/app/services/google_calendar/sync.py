"""Bring the selected Google calendars' events into Zeno, one way.

Each sync reads the whole window (7 days back, 90 ahead) and reconciles it with what was
imported before: new events are added, changed ones updated, and ones gone from Google removed.
An event edited in Zeno is never changed or removed by Google again, and one deleted in Zeno
stays deleted. Google's incremental sync tokens can't be combined with a time window, so the
window is read in full; it is small.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.google_calendar import SyncOut
from app.errors.exceptions import GoogleCalendarError
from app.orm import calendar_queries as queries
from app.orm.models import Event, GoogleCalendar, GoogleConnection, User, utcnow
from app.services.auth import google
from app.services.google_calendar import api, categorise, tokens
from app.services.google_calendar.mapping import Imported, to_imports

DAYS_BACK = 7
DAYS_AHEAD = 90
MIN_INTERVAL = timedelta(minutes=5)  # between syncs nobody asked for
LOCK_FOR = timedelta(minutes=2)  # a sync running longer than this has died
CRON_EVERY = timedelta(hours=12)
CRON_BATCH = 50  # connections per cron run, to stay inside a serverless time limit


@dataclass(frozen=True)
class Window:
    first: date  # the user's days
    last: date
    time_min: datetime  # the same days as instants, for Google
    time_max: datetime


def window(user: User, now: datetime) -> Window:
    tz = ZoneInfo(user.timezone)
    today = now.replace(tzinfo=ZoneInfo("UTC")).astimezone(tz).date()
    first, last = today - timedelta(days=DAYS_BACK), today + timedelta(days=DAYS_AHEAD)
    return Window(
        first,
        last,
        datetime.combine(first, time(), tz),
        datetime.combine(last + timedelta(days=1), time(), tz),
    )


def forget(rows: Iterable[Event]) -> list[Event]:
    """Detach imported events from Google, as ordinary Zeno events. Returns them."""
    detached = []
    for row in rows:
        row.source, row.google_calendar_id = "zeno", None
        row.external_id, row.google_date = None, None
        detached.append(row)
    return detached


async def drop_imports(db: AsyncSession, calendar: GoogleCalendar, *, keep_all: bool) -> int:
    """Stop importing this calendar. Events edited in Zeno stay, as ordinary events; the rest
    are removed, unless `keep_all`. Returns how many were removed. The caller commits."""
    removed = 0
    for row in await queries.calendar_events(db, calendar.id):
        if keep_all or row.edited_at:
            forget([row])
        else:
            removed += row.deleted_at is None
            await db.delete(row)
    return removed


def _same(row: Event, want: Imported) -> bool:
    return (row.title, row.kind, row.start, row.end) == (
        want.title,
        want.kind,
        want.start,
        want.end,
    )


async def _reconcile(
    db: AsyncSession,
    user: User,
    calendar: GoogleCalendar,
    items: list[dict[str, Any]],
    span: Window,
    added: list[Event],
) -> SyncOut:
    """Make this calendar's imports match Google's events. New rows go in `added` too."""
    tz = ZoneInfo(user.timezone)
    wanted: dict[tuple[str, date], Imported] = {}
    for item in items:
        for imported in to_imports(item, tz, span.first, span.last):
            wanted[(imported.external_id, imported.date)] = imported
    have = {  # by Google's day, so an event moved in Zeno is still found
        (row.external_id or "", row.google_date or row.date): row
        for row in await queries.calendar_events(db, calendar.id, span.first, span.last)
    }
    result = SyncOut()
    for key, want in wanted.items():
        row = have.pop(key, None)
        if row is None:
            new = Event(
                user_id=user.id,
                date=want.date,
                title=want.title,
                kind=want.kind,
                start=want.start,
                end=want.end,
                source="google",
                google_calendar_id=calendar.id,
                external_id=want.external_id,
                google_date=want.date,
            )
            db.add(new)
            added.append(new)
            result.added += 1
        elif row.edited_at or row.deleted_at or _same(row, want):
            continue  # Zeno's edit or deletion wins; or nothing changed
        else:
            row.title, row.kind, row.start, row.end = want.title, want.kind, want.start, want.end
            result.updated += 1
    for row in have.values():  # gone from Google
        if row.edited_at:
            continue
        result.removed += row.deleted_at is None
        await db.delete(row)
    return result


async def _refresh_calendars(db: AsyncSession, connection: GoogleConnection, token: str) -> None:
    """Match the stored list to Google's: new calendars start unticked (Primary ticked), and
    ones that are gone stop being imported."""
    remote = {c.calendar_id: c for c in await api.calendars(token)}
    for calendar in await queries.calendars(db, connection.id):
        found = remote.pop(calendar.calendar_id, None)
        if found is None:
            await drop_imports(db, calendar, keep_all=False)
            await db.delete(calendar)
        else:
            calendar.name, calendar.color, calendar.primary = found.name, found.color, found.primary
    for found in remote.values():
        db.add(
            GoogleCalendar(
                user_id=connection.user_id,
                connection_id=connection.id,
                calendar_id=found.calendar_id,
                name=found.name,
                color=found.color,
                primary=found.primary,
                selected=found.primary,
            )
        )
    await db.flush()


async def sync(db: AsyncSession, user: User, *, force: bool = False) -> SyncOut:
    """Import now, unless there is nothing to import from, a sync ran in the last 5 minutes
    (`force` skips that wait) or one is running."""
    connection = await queries.connection(db, user.id)
    if connection is None:
        return SyncOut(skipped="not_connected")
    if connection.status != "active":
        return SyncOut(skipped="reconnect")
    now = utcnow()
    recent = connection.last_synced_at and now - connection.last_synced_at < MIN_INTERVAL
    if recent and not force:
        return SyncOut(skipped="recent")
    connection_id = connection.id
    if not await queries.lock(db, connection_id, now, now - LOCK_FOR):
        return SyncOut(skipped="running")
    try:
        token = await google.access_token(tokens.unseal(connection.refresh_token_enc))
        await _refresh_calendars(db, connection, token)
        span = window(user, now)
        results = []
        added: list[Event] = []
        for calendar in await queries.calendars(db, connection_id):
            if calendar.selected:
                items = await api.events(token, calendar.calendar_id, span.time_min, span.time_max)
                results.append(await _reconcile(db, user, calendar, items, span, added))
        if connection.auto_categorise:
            await categorise.categorise(db, user.id, added)
        await db.commit()
    except google.GrantRevokedError:
        await db.rollback()  # nothing half-imported is kept
        await queries.finish(db, connection_id, synced_at=None, error="revoked", status="reconnect")
        return SyncOut(skipped="reconnect")
    except BaseException as exc:
        await db.rollback()
        await queries.finish(db, connection_id, synced_at=None, error="failed", status="active")
        if isinstance(exc, google.GoogleError | tokens.TokenKeyError):
            raise GoogleCalendarError from exc
        raise
    await queries.finish(db, connection_id, synced_at=now, error=None, status="active")
    return SyncOut(
        added=sum(r.added for r in results),
        updated=sum(r.updated for r in results),
        removed=sum(r.removed for r in results),
    )


async def sync_due(db: AsyncSession) -> int:
    """For the cron job: sync connections not synced for 12 hours. Returns how many synced."""
    synced = 0
    # Only IDs: a failed sync rolls back, which expires loaded rows.
    due = [c.user_id for c in await queries.due_connections(db, utcnow() - CRON_EVERY, CRON_BATCH)]
    for user_id in due:
        user = await db.get(User, user_id)
        if user is None or user.deleted_at:
            continue
        try:
            result = await sync(db, user, force=True)
        except GoogleCalendarError:
            continue  # recorded on the connection; the next run tries again
        synced += result.skipped is None
    return synced
