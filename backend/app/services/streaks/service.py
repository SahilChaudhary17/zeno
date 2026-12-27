"""Streak and day score (AGENTS.md §7.3). Counts only: safe for admin views."""

from collections.abc import Mapping
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import DailyActivity, DayClose, UserStreak, utcnow
from app.orm.upsert import insert_if_missing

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


async def _is_kept(db: AsyncSession, user_id: int, day: date, actions: int) -> bool:
    closed = await db.scalar(
        select(DayClose.id).where(DayClose.user_id == user_id, DayClose.date == day)
    )
    return actions >= KEPT_ACTIONS or closed is not None


async def _longest_streak(db: AsyncSession, user_id: int) -> int:
    rows = await db.scalars(
        select(DailyActivity.date)
        .where(DailyActivity.user_id == user_id, DailyActivity.kept.is_(True))
        .order_by(DailyActivity.date)
    )
    longest = run = 0
    previous: date | None = None
    for day in rows:
        run = run + 1 if previous == day - timedelta(days=1) else 1
        longest, previous = max(longest, run), day
    return longest


async def remove_activity(
    db: AsyncSession, user_id: int, taken: Mapping[date, int], today: date
) -> None:
    """Call after an undo: `taken` is how many actions were reverted on each day."""
    lost_a_day = False
    for day, actions in taken.items():
        if (row := await db.get(DailyActivity, (user_id, day))) is None:
            continue
        was_kept = row.kept
        row.actions_count = max(0, row.actions_count - actions)
        row.kept = await _is_kept(db, user_id, day, row.actions_count)
        lost_a_day = lost_a_day or (was_kept and not row.kept)
    await db.flush()

    if (streak := await db.get(UserStreak, user_id)) is None:
        return
    streak.current = await current_streak(db, user_id, today)
    if lost_a_day:  # the best run may have rested on that day
        streak.longest = await _longest_streak(db, user_id)
    streak.level = level_for(streak.current)
    streak.updated_at = utcnow()
    await db.flush()


async def record_activity(db: AsyncSession, user_id: int, day: date, actions: int) -> None:
    """Call after an executed tool batch. Counts actions, keeps the day, refreshes the streak."""
    # Locked until the commit, so parallel requests add up instead of colliding.
    await insert_if_missing(
        db, DailyActivity, user_id=user_id, date=day, kept=False, actions_count=0
    )
    row = await db.get_one(DailyActivity, (user_id, day), with_for_update=True)
    row.actions_count += actions
    row.kept = await _is_kept(db, user_id, day, row.actions_count)
    await db.flush()

    await insert_if_missing(db, UserStreak, user_id=user_id, current=0, longest=0, level="0")
    streak = await db.get_one(UserStreak, user_id, with_for_update=True)
    streak.current = await current_streak(db, user_id, day)
    streak.longest = max(streak.longest, streak.current)
    streak.level = level_for(streak.current)
    streak.updated_at = utcnow()
    await db.flush()
