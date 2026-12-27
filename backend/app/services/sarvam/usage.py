"""Counts each Sarvam call for quotas and cost (AGENTS.md §9). Never holds content."""

from contextvars import ContextVar
from time import perf_counter
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import SarvamUsage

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


def any_succeeded() -> bool:
    return any(call["status"] != "error" for call in _calls.get() or [])


async def save(db: AsyncSession, user_id: int) -> None:
    """Call after the turn is done: whatever it did not commit is dropped first."""
    calls = _calls.get()
    await db.rollback()
    if calls:
        db.add_all(SarvamUsage(user_id=user_id, **c) for c in calls)
        await db.commit()
        calls.clear()
