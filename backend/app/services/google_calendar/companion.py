"""Google Calendar as the companion sees and uses it: the connection in a few words for the
model, and a sync asked for in conversation, answered in a sentence.

Connecting, reconnecting, choosing calendars and disconnecting stay in Settings: they need
Google's consent screen or a choice the person makes there.
"""

from datetime import UTC
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.google_calendar import SyncOut
from app.errors.exceptions import GoogleCalendarError, RateLimitedError
from app.orm import calendar_queries as queries
from app.orm.models import User
from app.services.google_calendar import connection as calendar_connection
from app.services.google_calendar import sync
from app.services.limits import service as limits

NOT_SET_UP = "Google Calendar isn't set up on this server."
NOT_CONNECTED = "Your Google Calendar isn't connected. You can connect it in Settings."
RECONNECT = "Zeno lost access to your Google Calendar. Reconnect it in Settings."
RUNNING = "Your Google Calendar is syncing already. Try again in a minute."
UP_TO_DATE = "Your Google Calendar is up to date."
NO_ANSWER = "Google Calendar didn't answer. Try again in a while."
TOO_OFTEN = "That's a lot of syncing. Try again in a minute."


async def for_model(db: AsyncSession, user: User) -> dict[str, Any]:
    """What the model may say about the connection. No account details."""
    connection = await queries.connection(db, user.id)
    if connection is None:
        return {"connected": False, "can_connect": calendar_connection.available()}
    synced = connection.last_synced_at
    zone = ZoneInfo(user.timezone)
    return {
        "connected": True,
        "needs_reconnect": connection.status == "reconnect",
        # The user's clock; null: not synced yet
        "last_synced": synced
        and synced.replace(tzinfo=UTC).astimezone(zone).strftime("%Y-%m-%d %H:%M"),
        "last_sync_failed": connection.last_error == "failed",
        # Google names the primary calendar after the account's email: never sent.
        "calendars": [
            "Primary" if c.primary else c.name
            for c in await queries.calendars(db, connection.id)
            if c.selected
        ],
        "sorts_new_events": connection.auto_categorise,
    }


def _changes(result: SyncOut) -> str:
    said = [
        f"{n} {what}"
        for n, what in (
            (result.added, "new"),
            (result.updated, "updated"),
            (result.removed, "removed"),
        )
        if n
    ]
    return f"Synced your Google Calendar: {', '.join(said)}." if said else UP_TO_DATE


async def sync_reply(db: AsyncSession, user: User) -> str:
    """Sync now, as "Sync now" in Settings does, and say what happened."""
    if not calendar_connection.available():
        return NOT_SET_UP
    try:
        await limits.check_calls(db, user.id, "google_calendar")
        result = await sync.sync(db, user, force=True)
    except RateLimitedError:
        return TOO_OFTEN
    except GoogleCalendarError:
        return NO_ANSWER
    if result.skipped == "not_connected":
        return NOT_CONNECTED
    if result.skipped == "reconnect":
        return RECONNECT
    if result.skipped == "running":
        return RUNNING
    return _changes(result)
