"""Read queries behind DaySnapshot. Every one filters by user_id."""

from collections.abc import Sequence
from datetime import date, datetime

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import (
    Bill,
    Block,
    Book,
    Day,
    DayClose,
    Event,
    Expense,
    FocusSession,
    Gratitude,
    Habit,
    HabitLog,
    Note,
    StepsEntry,
    Task,
    UserStreak,
    WaterLog,
)


async def blocks(db: AsyncSession, user_id: int, day: date) -> Sequence[Block]:
    query = (
        select(Block)
        .where(Block.user_id == user_id, Block.date == day, Block.deleted_at.is_(None))
        .order_by(Block.start)
    )
    return (await db.scalars(query)).all()


async def tasks(db: AsyncSession, user_id: int, day: date) -> Sequence[Task]:
    query = (
        select(Task)
        .where(Task.user_id == user_id, Task.date == day, Task.deleted_at.is_(None))
        .order_by(Task.top_three.desc(), Task.id)
    )
    return (await db.scalars(query)).all()


async def tasks_between(
    db: AsyncSession, user_id: int, first: date, last: date, *, done_since: datetime | None = None
) -> Sequence[Task]:
    """Tasks dated `first` to `last`, by day; with `done_since`, also earlier ones done since."""
    when: ColumnElement[bool] = Task.date.between(first, last)
    if done_since is not None:
        when = or_(when, and_(Task.date < first, Task.completed_at >= done_since))
    query = (
        select(Task)
        .where(Task.user_id == user_id, Task.deleted_at.is_(None), when)
        .order_by(Task.date, Task.top_three.desc(), Task.id)
    )
    return (await db.scalars(query)).all()


async def overdue_tasks(db: AsyncSession, user_id: int, day: date) -> Sequence[Task]:
    query = (
        select(Task)
        .where(
            Task.user_id == user_id,
            Task.date < day,
            Task.completed_at.is_(None),
            Task.deleted_at.is_(None),
        )
        .order_by(Task.date.desc(), Task.id)
        .limit(10)
    )
    return (await db.scalars(query)).all()


async def habits(db: AsyncSession, user_id: int) -> Sequence[Habit]:
    query = (
        select(Habit)
        .where(Habit.user_id == user_id, Habit.archived_at.is_(None))
        .order_by(Habit.id)
    )
    return (await db.scalars(query)).all()


async def habit_logs(db: AsyncSession, user_id: int, start: date, end: date) -> Sequence[HabitLog]:
    query = select(HabitLog).where(
        HabitLog.user_id == user_id, HabitLog.date >= start, HabitLog.date <= end
    )
    return (await db.scalars(query)).all()


async def water_glasses(db: AsyncSession, user_id: int, day: date) -> int:
    query = select(func.sum(WaterLog.glasses)).where(
        WaterLog.user_id == user_id, WaterLog.date == day
    )
    return int(await db.scalar(query) or 0)


async def step_count(db: AsyncSession, user_id: int, day: date) -> int:
    query = select(StepsEntry.count).where(StepsEntry.user_id == user_id, StepsEntry.date == day)
    return await db.scalar(query) or 0


async def focus_sessions(
    db: AsyncSession, user_id: int, start: date, end: date
) -> Sequence[FocusSession]:
    query = select(FocusSession).where(
        FocusSession.user_id == user_id, FocusSession.date >= start, FocusSession.date <= end
    )
    return (await db.scalars(query)).all()


async def day_rows(db: AsyncSession, user_id: int, start: date, end: date) -> Sequence[Day]:
    query = select(Day).where(Day.user_id == user_id, Day.date >= start, Day.date <= end)
    return (await db.scalars(query)).all()


async def current_book(db: AsyncSession, user_id: int) -> Book | None:
    query = (
        select(Book)
        .where(Book.user_id == user_id, Book.is_current.is_(True), Book.deleted_at.is_(None))
        .order_by(Book.id.desc())
        .limit(1)
    )
    return await db.scalar(query)


async def spent_minor(db: AsyncSession, user_id: int, day: date, currency: str) -> int:
    query = select(func.sum(Expense.amount_minor)).where(
        Expense.user_id == user_id,
        Expense.date == day,
        Expense.currency == currency,
        Expense.deleted_at.is_(None),
    )
    return int(await db.scalar(query) or 0)


async def expenses(db: AsyncSession, user_id: int, day: date) -> Sequence[Expense]:
    query = (
        select(Expense)
        .where(Expense.user_id == user_id, Expense.date == day, Expense.deleted_at.is_(None))
        .order_by(Expense.id)
    )
    return (await db.scalars(query)).all()


async def unpaid_bills(db: AsyncSession, user_id: int) -> Sequence[Bill]:
    query = (
        select(Bill)
        .where(Bill.user_id == user_id, Bill.paid_at.is_(None), Bill.deleted_at.is_(None))
        .order_by(Bill.due_date, Bill.id)
        .limit(10)
    )
    return (await db.scalars(query)).all()


async def upcoming_events(db: AsyncSession, user_id: int, day: date) -> Sequence[Event]:
    query = (
        select(Event)
        .where(Event.user_id == user_id, Event.date >= day, Event.deleted_at.is_(None))
        .order_by(Event.date, Event.id)
        .limit(10)
    )
    return (await db.scalars(query)).all()


async def recent_notes(db: AsyncSession, user_id: int) -> Sequence[Note]:
    query = (
        select(Note)
        .where(Note.user_id == user_id, Note.deleted_at.is_(None))
        .order_by(Note.created_at.desc(), Note.id.desc())
        .limit(10)
    )
    return (await db.scalars(query)).all()


async def gratitude(db: AsyncSession, user_id: int, day: date) -> Sequence[Gratitude]:
    query = (
        select(Gratitude)
        .where(Gratitude.user_id == user_id, Gratitude.date == day)
        .order_by(Gratitude.id)
    )
    return (await db.scalars(query)).all()


async def day_closed(db: AsyncSession, user_id: int, day: date) -> bool:
    query = select(DayClose.id).where(DayClose.user_id == user_id, DayClose.date == day)
    return await db.scalar(query) is not None


async def streak_row(db: AsyncSession, user_id: int) -> UserStreak | None:
    return await db.get(UserStreak, user_id)


async def events_between(db: AsyncSession, user_id: int, start: date, end: date) -> Sequence[Event]:
    query = (
        select(Event)
        .where(
            Event.user_id == user_id,
            Event.date >= start,
            Event.date <= end,
            Event.deleted_at.is_(None),
        )
        .order_by(Event.date, Event.start, Event.id)
    )
    return (await db.scalars(query)).all()
