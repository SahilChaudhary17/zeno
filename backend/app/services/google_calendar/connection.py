"""Connecting a Google account's calendars, choosing which to import, and disconnecting."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.google_calendar import CalendarOut, CalendarStatusOut, SyncOut
from app.errors.exceptions import GoogleCalendarError, NotConnectedError
from app.orm import calendar_queries as queries
from app.orm.models import GoogleCalendar, GoogleConnection, User
from app.services.auth import google
from app.services.google_calendar import sync, tokens

log = logging.getLogger("zeno.google")


def available() -> bool:
    return google.configured() and tokens.configured()


async def connect(db: AsyncSession, user: User, grant: google.GoogleGrant) -> str | None:
    """Store the read-only grant and import once. Returns an error code for the browser, or
    None. Reconnecting must use the same Google account: another one needs a disconnect."""
    if google.CALENDAR_SCOPE not in grant.scopes:
        return "calendar_denied"  # the person unticked calendar access on Google's screen
    if grant.refresh_token is None:
        return "failed"
    connection = await queries.connection(db, user.id)
    if connection and connection.subject != grant.account.subject:
        await google.revoke(grant.refresh_token)
        return "other_account"
    sealed = tokens.seal(grant.refresh_token)
    if connection is None:
        db.add(
            GoogleConnection(
                user_id=user.id,
                subject=grant.account.subject,
                email=grant.account.email,
                refresh_token_enc=sealed,
            )
        )
    else:
        old = tokens.unseal(connection.refresh_token_enc)
        connection.refresh_token_enc, connection.email = sealed, grant.account.email
        connection.status, connection.last_error = "active", None
        if old != grant.refresh_token:
            await google.revoke(old)
    await db.commit()
    try:
        await sync.sync(db, user, force=True)
    except GoogleCalendarError:
        pass  # connected; Settings shows the failed sync and offers Sync now
    return None


async def status(db: AsyncSession, user: User) -> CalendarStatusOut:
    connection = await queries.connection(db, user.id)
    if connection is None:
        return CalendarStatusOut(available=available(), connected=False)
    return CalendarStatusOut(
        available=available(),
        connected=True,
        email=connection.email,
        status=connection.status,
        auto_categorise=connection.auto_categorise,
        last_synced_at=connection.last_synced_at,
        failed=connection.last_error == "failed",
        calendars=[
            CalendarOut(
                id=c.id,
                name=c.name,
                address=c.calendar_id,
                color=c.color,
                primary=c.primary,
                selected=c.selected,
            )
            for c in await queries.calendars(db, connection.id)
        ],
    )


async def settings(db: AsyncSession, user: User, *, auto_categorise: bool) -> CalendarStatusOut:
    """Turn Sarvam's sorting of new imports on or off. Events already sorted keep theirs."""
    connection = await queries.connection(db, user.id)
    if connection is None:
        raise NotConnectedError
    connection.auto_categorise = auto_categorise
    await db.commit()
    return await status(db, user)


async def select(db: AsyncSession, user: User, calendar_row_id: int, selected: bool) -> SyncOut:
    """Tick or untick one calendar. Unticking removes its imported events, except ones edited
    in Zeno; ticking imports it now."""
    connection = await queries.connection(db, user.id)
    calendar = await db.get(GoogleCalendar, calendar_row_id)
    if connection is None or calendar is None or calendar.connection_id != connection.id:
        raise NotConnectedError
    if calendar.selected == selected:
        return SyncOut()
    calendar.selected = selected
    removed = 0 if selected else await sync.drop_imports(db, calendar, keep_all=False)
    await db.commit()
    if selected:
        return await sync.sync(db, user, force=True)
    return SyncOut(removed=removed)


async def close(db: AsyncSession, user: User) -> None:
    """On account deletion: withdraw Google access, keeping events. The caller commits."""
    if await queries.connection(db, user.id) is not None:
        await _withdraw(db, user, remove_events=False)


async def disconnect(db: AsyncSession, user: User, *, remove_events: bool) -> None:
    """Withdraw Zeno's access at Google and forget the connection. Imported events are kept
    as ordinary events, or removed; ones edited in Zeno are always kept."""
    if await queries.connection(db, user.id) is None:
        raise NotConnectedError
    await _withdraw(db, user, remove_events=remove_events)
    await db.commit()


async def _withdraw(db: AsyncSession, user: User, *, remove_events: bool) -> None:
    connection = await queries.connection(db, user.id)
    assert connection is not None
    try:
        await google.revoke(tokens.unseal(connection.refresh_token_enc))
    except tokens.TokenKeyError:
        log.warning("google token unreadable at disconnect; left to expire")
    for calendar in await queries.calendars(db, connection.id):
        await sync.drop_imports(db, calendar, keep_all=not remove_events)
        await db.delete(calendar)
    await db.delete(connection)
