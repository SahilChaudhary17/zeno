"""Streak and day score (AGENTS.md §7.3). Counts only: safe for admin views."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import DailyActivity, DayClose, UserStreak, utcnow

KEPT_ACTIONS = 3
LEVELS = ((30, "30+"), (14, "14–29"), (7, "7–13"), (3, "3–6"), (1, "1–2"))


def level_for(current: int) -> str:
    return next((label for floor, label in LEVELS if current >= floor), "0")


async def current_streak(db: AsyncSession, user_id: int, today: date) -> int:
    rows = await db.scalars(
        select(DailyActivity.date).where(
            DailyActivity.user_id == user_id,
            DailyActivity.kept.is_(True),
            DailyActivity.date <= today,
            DailyActivity.date >= today - timedelta(days=400),
        )
    )
    kept = set(rows)
    cursor = today if today in kept else today - timedelta(days=1)
    streak = 0
    while cursor in kept:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


async def record_activity(db: AsyncSession, user_id: int, day: date, actions: int) -> None:
    """Call after an executed tool batch. Counts actions, keeps the day, refreshes the streak."""
    row = await db.get(DailyActivity, (user_id, day))
    if row is None:
        row = DailyActivity(user_id=user_id, date=day, kept=False, actions_count=0)
        db.add(row)
    row.actions_count += actions
    closed = await db.scalar(
        select(DayClose.id).where(DayClose.user_id == user_id, DayClose.date == day)
    )
    row.kept = row.actions_count >= KEPT_ACTIONS or closed is not None
    await db.flush()

    streak = await db.get(UserStreak, user_id)
    if streak is None:
        streak = UserStreak(user_id=user_id, current=0, longest=0, level="0")
        db.add(streak)
    streak.current = await current_streak(db, user_id, day)
    streak.longest = max(streak.longest, streak.current)
    streak.level = level_for(streak.current)
    streak.updated_at = utcnow()
    await db.flush()
