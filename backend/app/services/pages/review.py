from datetime import date, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import (
    Day,
    Expense,
    FocusSession,
    Goal,
    Gratitude,
    Habit,
    HabitLog,
    Milestone,
    Review,
    SleepLog,
    StepsEntry,
    Task,
    User,
)
from app.services.pages.common import days, outs, owned, today_of


async def week_stats(db: AsyncSession, uid: int, currency: str, monday: date) -> dict[str, Any]:
    """The numbers of one week, computed from stored rows only."""
    sunday = monday + timedelta(days=6)

    async def rows(model: Any, *extra: Any) -> list[Any]:
        return await owned(db, model, uid, model.date >= monday, model.date <= sunday, *extra)

    tasks = await rows(Task)
    habits = await owned(db, Habit, uid, Habit.archived_at.is_(None))
    logs = await rows(HabitLog)
    steps = await rows(StepsEntry)
    sleep = await rows(SleepLog)
    wanted = sum(h.target_per_week for h in habits)
    hit = sum(min(sum(x.habit_id == h.id for x in logs), h.target_per_week) for h in habits)
    slept = [((s.wake.hour - s.bed.hour) * 60 + s.wake.minute - s.bed.minute) % 1440 for s in sleep]
    return {
        "tasks_done": sum(t.completed_at is not None for t in tasks),
        "tasks_total": len(tasks),
        "focus_minutes": sum(f.minutes for f in await rows(FocusSession)),
        "habits_percent": round(hit * 100 / wanted) if wanted else 0,
        "avg_steps": round(sum(s.count for s in steps) / len(steps)) if steps else 0,
        "avg_sleep_minutes": round(sum(slept) / len(slept)) if slept else 0,
        "spent_minor": sum(
            e.amount_minor for e in await rows(Expense, Expense.currency == currency)
        ),
    }


async def page(db: AsyncSession, user: User, weeks_back: int) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    monday = today - timedelta(days=today.weekday() + 7 * weeks_back)
    week = days(monday, 7)
    habits = await owned(db, Habit, uid, Habit.archived_at.is_(None))
    logs = await owned(db, HabitLog, uid, HabitLog.date >= monday, HabitLog.date <= week[-1])
    moods = await owned(db, Day, uid, Day.date >= monday, Day.date <= week[-1])
    thanks = await owned(db, Gratitude, uid, Gratitude.date >= monday, Gratitude.date <= week[-1])
    steps = await owned(db, Milestone, uid, order=(Milestone.position, Milestone.id))
    goals = []
    for goal in await owned(db, Goal, uid, Goal.completed_on.is_(None)):
        mine = [s for s in steps if s.goal_id == goal.id]
        upcoming = next((s for s in mine if not s.done), None)
        goals.append(
            {
                "id": goal.id,
                "name": goal.name,
                "next_step_id": upcoming.id if upcoming else None,
                "next_step": upcoming.title if upcoming else None,
            }
        )
    return {
        "week_start": monday.isoformat(),
        "stats": await week_stats(db, uid, user.currency, monday),
        "previous": await week_stats(db, uid, user.currency, monday - timedelta(days=7)),
        "currency": user.currency,
        "days": [d.isoformat() for d in week],
        "habits": [
            {
                "name": h.name,
                "done": [x.date.isoformat() for x in logs if x.habit_id == h.id],
            }
            for h in habits
        ],
        "moods": {m.date.isoformat(): m.mood for m in moods if m.mood},
        "gratitude": [g.text for g in thanks],
        "goals": goals,
        "saved": outs(await owned(db, Review, uid, order=(Review.week_start.desc(),))),
    }
