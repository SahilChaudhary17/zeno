"""The snapshot the model sees: mostly today and tomorrow, with handles instead of ids.

Tasks reach further: late ones, and today plus the next week, since people move them by weekday
("move Friday's gym to Monday"). A weekday name means the next such day, at most a week ahead.
Events too: all of the coming week's ("what meetings do I have tomorrow?"), then the next ones.
"""

from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm import day_queries as queries
from app.orm.models import (
    Bill,
    Block,
    Book,
    Chore,
    Event,
    Expense,
    Goal,
    Habit,
    Jar,
    ListItem,
    Meal,
    Milestone,
    Person,
    Plant,
    Reminder,
    Subject,
    Task,
    User,
    WorkoutSet,
)
from app.services.day import focus_timer
from app.services.day import service as day_service
from app.services.google_calendar import companion as google_calendar
from app.services.pages import goals as goals_page
from app.services.pages.common import owned
from app.services.tools.context import now_utc
from app.services.tools.handlers.goals import MAX_GOALS
from app.services.tools.refs import RefMap

TASK_DAYS_AHEAD = 7
EVENT_DAYS_AHEAD = 7
MAX_EVENTS = 40  # a busy week of meetings and the next few after it
RECENT_DONE = 5  # completed goals and trips shown, so "that wasn't done after all" finds them
TRIP_DAYS_BACK = 30  # a trip this recent and not marked done can still be completed


async def build(db: AsyncSession, user: User) -> tuple[dict[str, Any], RefMap]:
    now = datetime.now(ZoneInfo(user.timezone))
    today = now.date()
    stamp = now_utc()
    await focus_timer.settle(db, user, stamp)  # committed with the turn
    day = await day_service.snapshot(db, user, today)
    spent = await queries.expenses(db, user.id, today)
    refs = RefMap()

    blocks = [
        {
            "ref": refs.add(Block, b.id),
            "title": b.title,
            "date": b.date.isoformat(),
            "start": b.start.strftime("%H:%M"),
            "end": b.end.strftime("%H:%M"),
        }
        for b in [*day.blocks, *day.tomorrow]
    ]
    # Midnight today, the user's clock, as stored (naive UTC): a late task ticked today can
    # still be reopened ("actually I didn't finish that").
    midnight = datetime.combine(today, time(), now.tzinfo).astimezone(UTC).replace(tzinfo=None)
    week = await queries.tasks_between(
        db, user.id, today, today + timedelta(days=TASK_DAYS_AHEAD), done_since=midnight
    )
    late = await queries.overdue_tasks(db, user.id, today)  # open ones; `week` adds done ones
    coming = await queries.events_between(
        db, user.id, today, today + timedelta(days=EVENT_DAYS_AHEAD)
    )
    later = await queries.upcoming_events(db, user.id, today + timedelta(days=EVENT_DAYS_AHEAD + 1))
    tasks = [
        {
            "ref": refs.add(Task, t.id),
            "title": t.title,
            "date": t.date.isoformat(),
            "done": t.completed_at is not None,
            "top_three": t.top_three,
            "minutes": t.estimate_minutes,
            "category": t.category,
        }
        for t in sorted([*late, *week], key=lambda t: t.date)
    ]
    book = day.book
    snapshot: dict[str, Any] = {
        "name": user.nickname or user.display_name,
        "today": today.isoformat(),
        "weekday": today.strftime("%A"),
        "now": now.strftime("%H:%M"),
        "currency": user.currency,
        "blocks": blocks,
        "tasks": tasks,
        "habits": [
            {
                "ref": refs.add(Habit, h.id),
                "name": h.name,
                "done_today": today in h.done_dates,
                "target_per_week": h.target_per_week,
                "weekdays": h.weekdays or "any",
                "due_today": h.due,
                # Monday to today: enough for "did I run yesterday?" and "am I on track?"
                "done_this_week": [d.isoformat() for d in h.done_dates],
                "left_this_week": max(h.target_per_week - len(h.done_dates), 0),
                "streak_days": h.streak,
            }
            for h in day.habits
        ],
        "book": book
        and {
            "ref": refs.add(Book, book.id),
            "title": book.title,
            "page": book.current_page,
            "pages": book.total_pages,
        },
        "bills": [
            {
                "ref": refs.add(Bill, b.id),
                "name": b.name,
                "amount_minor": b.amount_minor,
                "due": b.due_date.isoformat(),
            }
            for b in day.bills[:10]
        ],
        "events": [
            {
                "ref": refs.add(Event, e.id),
                "title": e.title,
                "date": e.date.isoformat(),
                **({"start": e.start.strftime("%H:%M")} if e.start else {}),
                **({"end": e.end.strftime("%H:%M")} if e.end else {}),
                **({"category": e.category} if e.category else {}),
                # Imported from Google Calendar; its title was written by others.
                **({"from_google": True} if e.source == "google" else {}),
            }
            for e in [*coming, *later][:MAX_EVENTS]
        ],
        "google_calendar": await google_calendar.for_model(db, user),
        "expenses_today": [
            {"ref": refs.add(Expense, x.id), "label": x.label, "amount_minor": x.amount_minor}
            for x in spent
        ],
        # Oldest first, today last; null: no mood recorded that day.
        "moods": {h.date.isoformat(): h.mood for h in day.history if h.date <= today},
        "water_glasses": day.water.model_dump(),
        "steps": day.steps.model_dump(),
        "focus_today": {"minutes": day.focus.minutes, "sessions": day.focus.sessions},
        # null: no focus timer going
        "focus_timer": focus_timer.for_model(
            await focus_timer.current(db, user.id), stamp, now.tzinfo
        ),
        "money": day.money.model_dump(),
    }
    zone = ZoneInfo(user.timezone)
    upcoming = await owned(db, Reminder, user.id, Reminder.fired_at.is_(None), order=(Reminder.at,))
    snapshot["reminders"] = [
        {
            "ref": refs.add(Reminder, r.id),
            "text": r.text,
            "at": r.at.replace(tzinfo=UTC).astimezone(zone).strftime("%Y-%m-%d %H:%M"),
        }
        for r in upcoming[:15]
    ]
    snapshot |= await _planner(db, user, today, refs)
    return snapshot, refs


async def _planner(db: AsyncSession, user: User, today: date, refs: RefMap) -> dict[str, Any]:
    """The planner pages, briefly: enough for the model to name what it means."""
    uid = user.id

    async def some(model: Any, *where: Any, limit: int = 15) -> list[Any]:
        rows = await owned(db, model, uid, *where, order=(model.id.desc(),))
        return rows[:limit]

    # Every open goal (there are at most MAX_GOALS), and the latest reached, to reopen one.
    open_goals = await some(Goal, Goal.completed_on.is_(None), limit=MAX_GOALS)
    reached = await owned(
        db, Goal, uid, Goal.completed_on.is_not(None), order=(Goal.completed_on.desc(),)
    )
    jars = {j.id: j for j in await owned(db, Jar, uid)}
    goals = []
    for goal in [*open_goals, *reached[:RECENT_DONE]]:
        steps = await owned(
            db, Milestone, uid, Milestone.goal_id == goal.id, order=(Milestone.position,)
        )
        goals.append(
            {
                "ref": refs.add(Goal, goal.id),
                "name": goal.name,
                "why": goal.why,
                "target_date": goal.target_date and goal.target_date.isoformat(),
                # null: still being worked on
                "completed_on": goal.completed_on and goal.completed_on.isoformat(),
                "percent": goals_page.progress(goal, steps, jars.get(goal.jar_id or 0)),
                "steps_done": sum(s.done for s in steps),
                "open_steps": [
                    {"ref": refs.add(Milestone, s.id), "title": s.title}
                    for s in steps
                    if not s.done
                ][:5],
            }
        )
    # Trips to come, those just over and not yet marked done, and the latest completed.
    trip = Event.kind == "trip"
    since = today - timedelta(days=TRIP_DAYS_BACK)
    current = await owned(
        db, Event, uid, trip, Event.completed_on.is_(None), Event.date >= since, order=(Event.date,)
    )
    finished = await owned(
        db, Event, uid, trip, Event.completed_on.is_not(None), order=(Event.completed_on.desc(),)
    )
    trips = [
        {
            "ref": refs.add(Event, e.id),
            "title": e.title,
            "date": e.date.isoformat(),
            "completed_on": e.completed_on and e.completed_on.isoformat(),
        }
        for e in [*current[:15], *finished[:RECENT_DONE]]
    ]
    return {
        "goals": goals,
        "jars": [{"ref": refs.add(Jar, j.id), "name": j.name} for j in await some(Jar)],
        "list_items": [
            {"ref": refs.add(ListItem, i.id), "list": i.list_name, "text": i.text}
            for i in await some(ListItem, ListItem.done.is_(False), limit=30)
        ],
        "people": [{"ref": refs.add(Person, p.id), "name": p.name} for p in await some(Person)],
        "chores": [{"ref": refs.add(Chore, c.id), "title": c.title} for c in await some(Chore)],
        "plants": [{"ref": refs.add(Plant, p.id), "name": p.name} for p in await some(Plant)],
        "books": [
            {"ref": refs.add(Book, b.id), "title": b.title, "status": b.status}
            for b in await some(Book)
        ],
        "trips": trips,
        "subjects": [{"ref": refs.add(Subject, s.id), "name": s.name} for s in await some(Subject)],
        "meals": [
            {"ref": refs.add(Meal, m.id), "title": m.title, "date": m.date.isoformat()}
            for m in await some(Meal, Meal.date >= today)
        ],
        "workout_today": [
            {"ref": refs.add(WorkoutSet, w.id), "exercise": w.exercise, "done": w.done}
            for w in await some(WorkoutSet, WorkoutSet.date == today, limit=30)
        ],
    }
