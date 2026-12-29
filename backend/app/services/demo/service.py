"""Keeps the shared demo account worth visiting.

It is refilled when a new day has started (its dates are relative to today), or when someone
signs in after the last visitor's changes have sat untouched for a while.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.demo import DEMO_EMAIL, DEMO_PASSWORD
from app.errors.exceptions import EmailTakenError
from app.orm.models import CompanionTurn, Pref, User, utcnow
from app.seed import SEEDED, TIMEZONE, seed

QUIET = timedelta(minutes=30)


async def _stale(db: AsyncSession, user_id: int, today: str) -> bool:
    marker = await db.scalar(
        select(Pref.value_json).where(Pref.user_id == user_id, Pref.key == SEEDED)
    )
    if marker is None or marker.get("date") != today:
        return True
    # Every change, by voice or by button, leaves a turn; refilling removes them.
    last = await db.scalar(
        select(func.max(CompanionTurn.created_at)).where(CompanionTurn.user_id == user_id)
    )
    return last is not None and utcnow() - last >= QUIET


async def prepare(db: AsyncSession) -> None:
    """Make the demo account if there is none, and refill it if it needs it. Commits."""
    today = datetime.now(ZoneInfo(TIMEZONE)).date()
    # Locked until the commit, so two visitors arriving together don't both refill it.
    user_id = await db.scalar(select(User.id).where(User.email == DEMO_EMAIL).with_for_update())
    if user_id is not None and not await _stale(db, user_id, today.isoformat()):
        await db.commit()
        return
    try:
        await seed(db, DEMO_PASSWORD, today)
    except EmailTakenError:  # another first visitor is making it
        await db.rollback()
