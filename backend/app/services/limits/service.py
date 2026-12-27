"""Per-user quotas and rate limits, counted in the database (AGENTS.md §3 G4).

A unit is taken before the work it pays for, in one conditional UPDATE, so parallel requests
can't all pass the same check.
"""

from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.settings import get_settings
from app.errors.exceptions import RateLimitedError
from app.orm.models import RateLimit, User, utcnow


def _key(user_id: int, bucket: str, window: datetime) -> tuple[Any, ...]:
    return (
        RateLimit.user_id == user_id,
        RateLimit.bucket == bucket,
        RateLimit.window_start == window,
    )


async def _take(
    db: AsyncSession, user_id: int, bucket: str, window: datetime, amount: int, limit: int
) -> bool:
    """Add `amount` to the window's counter unless that passes `limit`. Commits."""
    if await db.scalar(select(RateLimit.count).where(*_key(user_id, bucket, window))) is None:
        await db.execute(  # older windows are finished with
            delete(RateLimit).where(
                RateLimit.user_id == user_id,
                RateLimit.bucket == bucket,
                RateLimit.window_start < window,
            )
        )
        db.add(RateLimit(user_id=user_id, bucket=bucket, window_start=window, count=0))
        try:
            await db.commit()
        except IntegrityError:  # a parallel request made it
            await db.rollback()
    result = await db.execute(
        update(RateLimit)
        .where(*_key(user_id, bucket, window), RateLimit.count + amount <= limit)
        .values(count=RateLimit.count + amount)
    )
    await db.commit()
    return bool(result.rowcount)  # type: ignore[attr-defined]


async def check_calls(db: AsyncSession, user_id: int, bucket: str) -> None:
    """Count one call in this minute, or refuse it."""
    minute = utcnow().replace(second=0, microsecond=0)
    limit = get_settings().companion_calls_per_minute
    if not await _take(db, user_id, bucket, minute, 1, limit):
        raise RateLimitedError


def _local_midnight(user: User) -> datetime:
    midnight = datetime.now(ZoneInfo(user.timezone)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return midnight.astimezone(UTC).replace(tzinfo=None)


async def reserve_voice(db: AsyncSession, user: User, seconds: int) -> datetime | None:
    """Take voice time from today. Returns the day charged, or None if not enough is left."""
    day = _local_midnight(user)
    limit = get_settings().voice_seconds_per_day
    return day if await _take(db, user.id, "voice", day, seconds, limit) else None


async def refund_voice(db: AsyncSession, user_id: int, day: datetime, seconds: int) -> None:
    await db.execute(
        update(RateLimit)
        .where(*_key(user_id, "voice", day))
        .values(count=RateLimit.count - seconds)
    )
    await db.commit()
