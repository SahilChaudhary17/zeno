from datetime import date, time, timedelta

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
    MeetingOut,
    MoneyOut,
    NoteOut,
    Progress,
    StreakOut,
    TaskOut,
)
from app.custom_types.onboarding import DEFAULT_STEPS, DEFAULT_WATER_GLASSES
from app.orm import auth_queries
from app.orm import day_queries as queries
from app.orm.models import Event, Task, User
from app.services.day import focus_timer
from app.services.day.score import day_score
from app.services.day.weekdays import from_mask, scheduled
from app.services.streaks.service import current_streak
from app.services.tools.context import now_utc
from app.services.tools.handlers.events import MEETING_MINUTES

STREAK_LOOKBACK = 91  # days of habit logs read for a streak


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


def _meeting(event: Event) -> MeetingOut:
    """A timed event as the timeline draws it: one with no end lasts the default meeting
    length, stopping at the end of the day."""
    assert event.start
    end = event.end
    if not end or end <= event.start:
        total = min(event.start.hour * 60 + event.start.minute + MEETING_MINUTES, 23 * 60 + 59)
        end = time(total // 60, total % 60)
    fields = ("id", "date", "start", "title", "kind", "category", "source")
    return MeetingOut.model_validate({f: getattr(event, f) for f in fields} | {"end": end})


def _habit_streak(dates: set[date], today: date, mask: int | None = None) -> int:
    """Ticked days in a row, counting only the days the habit is for. Today may still be open;
    a tick on a day off neither counts nor breaks the run."""
    streak = 0
    cursor = today
    for _ in range(STREAK_LOOKBACK):
        if scheduled(mask, cursor):
            if cursor in dates:
                streak += 1
            elif cursor != today:
                break
        cursor -= timedelta(days=1)
    return streak


async def snapshot(db: AsyncSession, user: User, day: date) -> DaySnapshot:
    uid = user.id
    targets = (await auth_queries.get_settings_row(db, uid)).targets_json
    monday = day - timedelta(days=day.weekday())
    sunday = monday + timedelta(days=6)
    history_start = day - timedelta(days=6)
    history = [history_start + timedelta(days=i) for i in range((sunday - history_start).days + 1)]

    logs = await queries.habit_logs(db, uid, day - timedelta(days=STREAK_LOOKBACK - 1), sunday)
    habits = list(await queries.habits(db, uid))
    done_today = {log.habit_id for log in logs if log.date == day}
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
                streak=_habit_streak(
                    {log.date for log in logs if log.habit_id == h.id}, day, h.weekdays_mask
                ),
                weekdays=from_mask(h.weekdays_mask),
                due=scheduled(h.weekdays_mask, day),
            )
            for h in habits
        ],
        water=water,
        steps=steps,
        focus=FocusOut(
            minutes=sum(today_focus),
            sessions=len(today_focus),
            timer=focus_timer.out(await focus_timer.current(db, uid), now_utc()),
        ),
        book=BookOut.model_validate(book) if book else None,
        money=MoneyOut(
            currency=user.currency,
            budget_minor=targets.get("daily_budget_minor"),
            spent_minor=await queries.spent_minor(db, uid, day, user.currency),
        ),
        bills=[BillOut.model_validate(b) for b in await queries.unpaid_bills(db, uid)],
        events=[EventOut.model_validate(e) for e in await queries.upcoming_events(db, uid, day)],
        meetings=[_meeting(e) for e in await queries.events_between(db, uid, day, day) if e.start],
        notes=[NoteOut.model_validate(n) for n in await queries.recent_notes(db, uid)],
        mood=moods.get(day),
        gratitude=[GratitudeOut.model_validate(g) for g in await queries.gratitude(db, uid, day)],
        closed=closed,
        score=day_score(
            top_three_done=sum(1 for t in tasks if t.top_three and t.done),
            habits_done=sum(1 for h in habits if h.id in done_today),
            # A habit counts on the days it is for, or when it was done anyway.
            habits_total=sum(
                1 for h in habits if scheduled(h.weekdays_mask, day) or h.id in done_today
            ),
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
