"""Counts each Sarvam call for quotas and cost (AGENTS.md §9). Never holds content."""

from contextvars import ContextVar
from datetime import UTC, datetime
from time import perf_counter
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import SarvamUsage, User

_calls: ContextVar[list[dict[str, Any]] | None] = ContextVar("sarvam_calls", default=None)


def start() -> None:
    """Collect the calls of this request."""
    _calls.set([])


def record(
    product: str,
    model: str,
    operation: str,
    units: int,
    unit_type: str,
    *,
    since: float | None = None,
    status: str = "ok",
) -> None:
    if (calls := _calls.get()) is not None:
        calls.append(
            {
                "product": product,
                "model": model,
                "operation": operation,
                "units": units,
                "unit_type": unit_type,
                "latency_ms": int((perf_counter() - since) * 1000) if since else 0,
                "status": status,
            }
        )


async def save(db: AsyncSession, user_id: int) -> None:
    """Call after the turn is done: whatever it did not commit is dropped first."""
    calls = _calls.get()
    await db.rollback()
    if calls:
        db.add_all(SarvamUsage(user_id=user_id, **c) for c in calls)
        await db.commit()
        calls.clear()


async def voice_seconds_today(db: AsyncSession, user: User) -> int:
    zone = ZoneInfo(user.timezone)
    midnight = datetime.now(zone).replace(hour=0, minute=0, second=0, microsecond=0)
    used = await db.scalar(
        select(func.sum(SarvamUsage.units)).where(
            SarvamUsage.user_id == user.id,
            SarvamUsage.product == "stt",
            SarvamUsage.status != "error",
            SarvamUsage.created_at >= midnight.astimezone(UTC).replace(tzinfo=None),
        )
    )
    return int(used or 0)
