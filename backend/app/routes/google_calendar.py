"""Google Calendar import: status, sync, choosing calendars, disconnecting. Connecting starts
at /auth/google/start?intent=calendar, because Google's consent is the same flow."""

from fastapi import APIRouter, status

from app.custom_types.google_calendar import (
    CalendarSelect,
    CalendarSettings,
    CalendarStatusOut,
    DisconnectRequest,
    SyncOut,
    SyncRequest,
)
from app.middlewares.auth import CurrentUser, DbSession
from app.services.google_calendar import connection, sync
from app.services.limits import service as limits

router = APIRouter(prefix="/calendar/google")


@router.get("")
async def get_status(db: DbSession, user: CurrentUser) -> CalendarStatusOut:
    return await connection.status(db, user)


@router.patch("")
async def change_settings(
    data: CalendarSettings, db: DbSession, user: CurrentUser
) -> CalendarStatusOut:
    return await connection.settings(db, user, auto_categorise=data.auto_categorise)


@router.post("/sync")
async def sync_now(data: SyncRequest, db: DbSession, user: CurrentUser) -> SyncOut:
    """Opening Home or Calendar asks for one (at most every 5 minutes); "Sync now" forces it,
    within the per-minute call limit."""
    if data.force:
        await limits.check_calls(db, user.id, "google_calendar")
    return await sync.sync(db, user, force=data.force)


@router.patch("/calendars/{calendar_id}")
async def select_calendar(
    calendar_id: int, data: CalendarSelect, db: DbSession, user: CurrentUser
) -> SyncOut:
    return await connection.select(db, user, calendar_id, data.selected)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect(data: DisconnectRequest, db: DbSession, user: CurrentUser) -> None:
    await connection.disconnect(db, user, remove_events=data.remove_events)
