"""Read models for the planner pages. All writes go through POST /tools/execute."""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Query

from app.middlewares.auth import CurrentUser, DbSession
from app.services.pages import (
    calendar,
    goals,
    health,
    journal,
    lifestyle,
    people,
    reading,
    review,
    wallet,
)

router = APIRouter(prefix="/pages")
_Day = Annotated[date, Query(ge=date(2000, 1, 1), le=date(2100, 1, 1))]


@router.get("/health")
async def health_page(db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return await health.page(db, user)


@router.get("/wallet")
async def wallet_page(db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return await wallet.page(db, user)


@router.get("/calendar")
async def calendar_page(db: DbSession, user: CurrentUser, start: _Day, end: _Day) -> dict[str, Any]:
    return await calendar.page(db, user, start, end)


@router.get("/goals")
async def goals_page(db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return await goals.page(db, user)


@router.get("/reading")
async def reading_page(db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return await reading.page(db, user)


@router.get("/journal")
async def journal_page(db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return await journal.page(db, user)


@router.get("/review")
async def review_page(
    db: DbSession, user: CurrentUser, weeks_back: Annotated[int, Query(ge=0, le=1)] = 0
) -> dict[str, Any]:
    return await review.page(db, user, weeks_back)


@router.get("/people")
async def people_page(db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return await people.page(db, user)


@router.get("/lifestyle")
async def lifestyle_page(db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return await lifestyle.page(db, user)
