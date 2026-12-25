from datetime import date
from typing import Annotated

from fastapi import APIRouter, Path

from app.custom_types.day import DaySnapshot
from app.middlewares.auth import CurrentUser, DbSession
from app.services.day import service

router = APIRouter()


@router.get("/day/{day}")
async def get_day(
    day: Annotated[date, Path(ge=date(2000, 1, 1), le=date(2100, 1, 1))],
    db: DbSession,
    user: CurrentUser,
) -> DaySnapshot:
    return await service.snapshot(db, user, day)
