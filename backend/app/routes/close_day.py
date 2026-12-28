from datetime import date
from typing import Annotated

from fastapi import APIRouter, Path

from app.custom_types.close_day import CloseDayAnswer, CloseDayReply, CloseDayStart, Postcard
from app.middlewares.auth import CurrentUser, DbSession
from app.services.day import close
from app.services.limits import service as limits
from app.services.sarvam import usage

router = APIRouter(prefix="/close-day")


@router.post("/start")
async def start(data: CloseDayStart, db: DbSession, user: CurrentUser) -> CloseDayReply:
    await limits.check_calls(db, user.id, "text")
    return await close.start(db, user, data.request_id)


@router.post("/answer")
async def answer(data: CloseDayAnswer, db: DbSession, user: CurrentUser) -> CloseDayReply:
    user_id = user.id
    await limits.check_calls(db, user_id, "text")
    usage.start()
    reply = await close.answer(db, user, data)
    await usage.save(db, user_id)
    return reply


@router.get("/{day}")
async def postcard(
    day: Annotated[date, Path(ge=date(2000, 1, 1), le=date(2100, 1, 1))],
    db: DbSession,
    user: CurrentUser,
) -> Postcard:
    return await close.postcard(db, user, day)
