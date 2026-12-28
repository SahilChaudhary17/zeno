from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Path

from app.custom_types.close_day import CloseDayAnswer, CloseDayReply, CloseDayStart, Postcard
from app.errors.exceptions import BadRangeError, RateLimitedError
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
    closing = close.closing_date(user.timezone)
    if not closing - timedelta(days=1) <= data.date <= closing + timedelta(days=1):
        raise BadRangeError
    await limits.check_calls(db, user_id, "text")
    # Only these can ask a model.
    if data.text and (data.step in ("leftovers", "tomorrow") or close.ASIDE.search(data.text)):
        if not await limits.take_companion_call(db):
            raise RateLimitedError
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
