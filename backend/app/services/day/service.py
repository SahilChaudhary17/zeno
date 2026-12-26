from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.day import (
    BillOut,
    BlockOut,
    BookOut,
    DaySnapshot,
    EventOut,
    FocusOut,
    HabitOut,
    HistoryDay,
    MoneyOut,
    NoteOut,
    Progress,
    TaskOut,
)
from app.custom_types.onboarding import DEFAULT_STEPS, DEFAULT_WATER_GLASSES
from app.orm import auth_queries
from app.orm import day_queries as queries
from app.orm.models import Task, User


def _task(task: Task) -> TaskOut:
    return TaskOut(
        id=task.id,
        date=task.date,
        title=task.title,
        top_three=task.top_three,
        done=task.completed_at is not None,
    )


async def snapshot(db: AsyncSession, user: User, day: date) -> DaySnapshot:
    uid = user.id
    targets = (await auth_queries.get_settings_row(db, uid)).targets_json
    monday = day - timedelta(days=day.weekday())
    sunday = monday + timedelta(days=6)
    history_start = day - timedelta(days=6)
    history = [history_start + timedelta(days=i) for i in range((sunday - history_start).days + 1)]

    logs = await queries.habit_logs(db, uid, monday, sunday)
    focus = await queries.focus_sessions(db, uid, history_start, sunday)
    moods = {row.date: row.mood for row in await queries.day_rows(db, uid, history_start, sunday)}
    today_focus = [s.minutes for s in focus if s.date == day]
    book = await queries.current_book(db, uid)

    return DaySnapshot(
        date=day,
        blocks=[BlockOut.model_validate(b) for b in await queries.blocks(db, uid, day)],
        tomorrow=[
            BlockOut.model_validate(b)
            for b in await queries.blocks(db, uid, day + timedelta(days=1))
        ],
        tasks=[_task(t) for t in await queries.tasks(db, uid, day)],
        overdue_tasks=[_task(t) for t in await queries.overdue_tasks(db, uid, day)],
        habits=[
            HabitOut(
                id=h.id,
                name=h.name,
                target_per_week=h.target_per_week,
                done_dates=sorted(log.date for log in logs if log.habit_id == h.id),
            )
            for h in await queries.habits(db, uid)
        ],
        water=Progress(
            value=await queries.water_glasses(db, uid, day),
            target=targets.get("water_glasses") or DEFAULT_WATER_GLASSES,
        ),
        steps=Progress(
            value=await queries.step_count(db, uid, day),
            target=targets.get("steps", DEFAULT_STEPS),
        ),
        focus=FocusOut(minutes=sum(today_focus), sessions=len(today_focus)),
        book=BookOut.model_validate(book) if book else None,
        money=MoneyOut(
            currency=user.currency,
            budget_minor=targets.get("daily_budget_minor"),
            spent_minor=await queries.spent_minor(db, uid, day, user.currency),
        ),
        bills=[BillOut.model_validate(b) for b in await queries.unpaid_bills(db, uid)],
        events=[EventOut.model_validate(e) for e in await queries.upcoming_events(db, uid, day)],
        notes=[NoteOut.model_validate(n) for n in await queries.recent_notes(db, uid)],
        mood=moods.get(day),
        history=[
            HistoryDay(
                date=d,
                focus_minutes=sum(s.minutes for s in focus if s.date == d),
                mood=moods.get(d),
            )
            for d in history
        ],
    )
