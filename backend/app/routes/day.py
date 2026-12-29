from datetime import date
from typing import Annotated

from fastapi import APIRouter, Path

from app.custom_types.day import DaySnapshot
from app.middlewares.auth import CurrentUser, DbSession
from app.services.day import focus_timer, service
from app.services.tools.context import now_utc

router = APIRouter()


@router.get("/day/{day}")
async def get_day(
    day: Annotated[date, Path(ge=date(2000, 1, 1), le=date(2100, 1, 1))],
    db: DbSession,
    user: CurrentUser,
) -> DaySnapshot:
    if await focus_timer.settle(db, user, now_utc()):
        await db.commit()  # a focus timer that has run out is logged before the day is read
    return await service.snapshot(db, user, day)
