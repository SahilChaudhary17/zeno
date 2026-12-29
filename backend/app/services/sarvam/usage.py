"""Counts each Sarvam call for quotas and cost. Never holds content."""

import json
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from time import perf_counter
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import SarvamUsage

# The request logger, so timings show in the host's logs. No content.
log = logging.getLogger("zeno.request")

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
    latency = int((perf_counter() - since) * 1000) if since else 0
    if since:
        log.info(json.dumps({"sarvam": product, "ms": latency, "status": status}))
    if (calls := _calls.get()) is not None:
        calls.append(
            {
                "product": product,
                "model": model,
                "operation": operation,
                "units": units,
                "unit_type": unit_type,
                "latency_ms": latency,
                "status": status,
            }
        )


@contextmanager
def counted(db: AsyncSession, user_id: int) -> Iterator[None]:
    """Count the calls made inside with `db`'s transaction, for work outside a request that
    collects them already (a calendar sync from the cron job or a page). Inside one, its own
    collection counts them."""
    if _calls.get() is not None:
        yield
        return
    token = _calls.set([])
    try:
        yield
    finally:
        calls = _calls.get() or []
        _calls.reset(token)
        db.add_all(SarvamUsage(user_id=user_id, **c) for c in calls)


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
