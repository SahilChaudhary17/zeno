from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.day import (
    BillOut,
    BlockOut,
    BookOut,
    DaySnapshot,
    EventOut,
    FocusOut,
    GratitudeOut,
    HabitOut,
    HistoryDay,
    MoneyOut,
    NoteOut,
    Progress,
    StreakOut,
    TaskOut,
)
from app.custom_types.onboarding import DEFAULT_STEPS, DEFAULT_WATER_GLASSES
from app.orm import auth_queries
from app.orm import day_queries as queries
from app.orm.models import Task, User
from app.services.day.score import day_score
from app.services.streaks.service import current_streak


def _task(task: Task) -> TaskOut:
    return TaskOut(
        id=task.id,
        date=task.date,
        title=task.title,
        top_three=task.top_three,
        done=task.completed_at is not None,
        estimate_minutes=task.estimate_minutes,
        category=task.category,
    )


def _habit_streak(dates: set[date], today: date) -> int:
    cursor = today if today in dates else today - timedelta(days=1)
    streak = 0
    while cursor in dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


async def snapshot(db: AsyncSession, user: User, day: date) -> DaySnapshot:
    uid = user.id
    targets = (await auth_queries.get_settings_row(db, uid)).targets_json
    monday = day - timedelta(days=day.weekday())
    sunday = monday + timedelta(days=6)
    history_start = day - timedelta(days=6)
    history = [history_start + timedelta(days=i) for i in range((sunday - history_start).days + 1)]

    logs = await queries.habit_logs(db, uid, day - timedelta(days=90), sunday)
    habits = list(await queries.habits(db, uid))
    tasks = [_task(t) for t in await queries.tasks(db, uid, day)]
    water = Progress(
        value=await queries.water_glasses(db, uid, day),
        target=targets.get("water_glasses") or DEFAULT_WATER_GLASSES,
    )
    steps = Progress(
        value=await queries.step_count(db, uid, day),
        target=targets.get("steps", DEFAULT_STEPS),
    )
    closed = await queries.day_closed(db, uid, day)
    streak = await queries.streak_row(db, uid)
    live_streak = await current_streak(db, uid, day)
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
        tasks=tasks,
        overdue_tasks=[_task(t) for t in await queries.overdue_tasks(db, uid, day)],
        habits=[
            HabitOut(
                id=h.id,
                name=h.name,
                target_per_week=h.target_per_week,
                done_dates=sorted(
                    log.date
                    for log in logs
                    if log.habit_id == h.id and monday <= log.date <= sunday
                ),
                streak=_habit_streak({log.date for log in logs if log.habit_id == h.id}, day),
            )
            for h in habits
        ],
        water=water,
        steps=steps,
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
        gratitude=[GratitudeOut.model_validate(g) for g in await queries.gratitude(db, uid, day)],
        closed=closed,
        score=day_score(
            top_three_done=sum(1 for t in tasks if t.top_three and t.done),
            habits_done=sum(
                1 for h in habits if any(log.habit_id == h.id and log.date == day for log in logs)
            ),
            habits_total=len(habits),
            focus_sessions=len(today_focus),
            water=(water.value, water.target),
            steps=(steps.value, steps.target),
            closed=closed,
        ),
        streak=StreakOut(
            current=live_streak, longest=max(streak.longest if streak else 0, live_streak)
        ),
        history=[
            HistoryDay(
                date=d,
                focus_minutes=sum(s.minutes for s in focus if s.date == d),
                mood=moods.get(d),
            )
            for d in history
        ],
    )
