"""Quotas and rate limits, per user and across all users, counted in the database.

A unit is taken before the work it pays for, in one conditional UPDATE, so parallel requests
can't all pass the same check.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.demo import DEMO_ALLOWANCE
from app.configs.settings import get_settings
from app.errors.exceptions import DemoLimitError, RateLimitedError, SignupsFullError
from app.orm.models import GlobalLimit, RateLimit, User, utcnow
from app.orm.upsert import insert_if_missing


async def _take(
    db: AsyncSession,
    model: type[RateLimit] | type[GlobalLimit],
    owner: dict[str, Any],
    window: datetime,
    amount: int,
    limit: int,
) -> bool:
    """Add `amount` to the window's counter unless that passes `limit`. Commits."""
    mine = [getattr(model, name) == value for name, value in owner.items()]
    key = (*mine, model.window_start == window)
    if await db.scalar(select(model.count).where(*key)) is None:
        # Older windows are finished with.
        await db.execute(delete(model).where(*mine, model.window_start < window))
        # A parallel request may make the row first. Skipping it needs no rollback, which
        # would expire the caller's loaded objects.
        await insert_if_missing(db, model, **owner, window_start=window, count=0)
        await db.commit()
    result = await db.execute(
        update(model).where(*key, model.count + amount <= limit).values(count=model.count + amount)
    )
    await db.commit()
    return bool(result.rowcount)  # type: ignore[attr-defined]


async def _give_back(
    db: AsyncSession,
    model: type[RateLimit] | type[GlobalLimit],
    owner: dict[str, Any],
    window: datetime,
    amount: int,
) -> None:
    mine = [getattr(model, name) == value for name, value in owner.items()]
    await db.execute(
        update(model).where(*mine, model.window_start == window).values(count=model.count - amount)
    )
    await db.commit()


def over_limit(user: User) -> RateLimitedError:
    """What to raise when a user's own allowance is used up."""
    return DemoLimitError() if user.demo else RateLimitedError()


def _allowance(user: User, limit: int) -> int:
    return limit * DEMO_ALLOWANCE if user.demo else limit


async def check_calls(db: AsyncSession, user: User, bucket: str) -> None:
    """Count one call in this minute, or refuse it."""
    minute = utcnow().replace(second=0, microsecond=0)
    limit = _allowance(user, get_settings().companion_calls_per_minute)
    owner = {"user_id": user.id, "bucket": bucket}
    # Made now: taking a unit commits, and the caller's `user` may not be readable after.
    refusal = over_limit(user)
    if not await _take(db, RateLimit, owner, minute, 1, limit):
        raise refusal


def _utc_midnight() -> datetime:
    """The quota day is UTC, so changing the profile's timezone can't start a new one."""
    return utcnow().replace(hour=0, minute=0, second=0, microsecond=0)


async def reserve_voice(db: AsyncSession, user: User, seconds: int) -> datetime | None:
    """Take voice time from today. Returns the day charged, or None if not enough is left."""
    day = _utc_midnight()
    limit = _allowance(user, get_settings().voice_seconds_per_day)
    owner = {"user_id": user.id, "bucket": "voice"}
    return day if await _take(db, RateLimit, owner, day, seconds, limit) else None


async def refund_voice(db: AsyncSession, user_id: int, day: datetime, seconds: int) -> None:
    await _give_back(db, RateLimit, {"user_id": user_id, "bucket": "voice"}, day, seconds)


async def reserve_speech(db: AsyncSession, user: User, chars: int) -> bool:
    """Take characters to be spoken from today's allowance, the user's and everyone's."""
    day, settings = _utc_midnight(), get_settings()
    owner = {"user_id": user.id, "bucket": "speech"}
    limit = _allowance(user, settings.speech_chars_per_day)
    if not await _take(db, RateLimit, owner, day, chars, limit):
        return False
    everyone = settings.global_speech_chars_per_day
    if await _take(db, GlobalLimit, {"bucket": "speech"}, day, chars, everyone):
        return True
    await _give_back(db, RateLimit, owner, day, chars)
    return False


# Across all users.


async def take_companion_call(db: AsyncSession) -> bool:
    limit = get_settings().global_companion_calls_per_day
    return await _take(db, GlobalLimit, {"bucket": "companion"}, _utc_midnight(), 1, limit)


async def reserve_global_voice(db: AsyncSession, day: datetime, seconds: int) -> bool:
    limit = get_settings().global_voice_seconds_per_day
    return await _take(db, GlobalLimit, {"bucket": "voice"}, day, seconds, limit)


async def refund_global_voice(db: AsyncSession, day: datetime, seconds: int) -> None:
    await _give_back(db, GlobalLimit, {"bucket": "voice"}, day, seconds)


async def take_telemetry(db: AsyncSession, count: int) -> bool:
    """The endpoints are public, so what they may write in a day is capped."""
    limit = get_settings().global_telemetry_per_day
    return await _take(db, GlobalLimit, {"bucket": "telemetry"}, _utc_midnight(), count, limit)


async def take_signup(db: AsyncSession) -> None:
    """Count one new account today, or refuse it."""
    limit = get_settings().signups_per_day
    if not await _take(db, GlobalLimit, {"bucket": "signup"}, _utc_midnight(), 1, limit):
        raise SignupsFullError
