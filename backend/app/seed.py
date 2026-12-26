"""Demo data.

`python -m app.seed` resets and refills the demo user Alex around today. The password is read
from SEED_PASSWORD or prompted for, so it never lands in the repo.

`python -m app.seed EMAIL` fills an existing account instead, keeping its login, name, timezone
and currency. It REPLACES all of that account's day data.
"""

import argparse
import asyncio
import os
from datetime import date, datetime, time, timedelta
from getpass import getpass
from zoneinfo import ZoneInfo

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.auth import SignupRequest
from app.custom_types.onboarding import OnboardingRequest
from app.orm import auth_queries
from app.orm.models import (
    Bill,
    Block,
    Book,
    DailyActivity,
    Day,
    DayClose,
    Event,
    Expense,
    FocusSession,
    Gratitude,
    Habit,
    HabitLog,
    JournalEntry,
    Note,
    ReadingLog,
    Reminder,
    StepsEntry,
    Task,
    UserStreak,
    WaterLog,
    utcnow,
)
from app.orm.session import SessionLocal, engine
from app.services.auth import service as auth
from app.services.onboarding import service as onboarding

EMAIL = "alex@example.com"
TIMEZONE = "America/New_York"
# Rough scale so demo amounts look sensible outside dollar-sized currencies.
_AMOUNT_SCALE = {"INR": 50, "AED": 4}
_CONTENT = (
    ReadingLog,
    HabitLog,
    Habit,
    Book,
    Day,
    Block,
    Task,
    FocusSession,
    WaterLog,
    StepsEntry,
    Expense,
    Bill,
    Event,
    Note,
    Gratitude,
    JournalEntry,
    DayClose,
    Reminder,
    DailyActivity,
    UserStreak,
)


async def seed(db: AsyncSession, password: str, today: date, email: str = EMAIL) -> None:
    user = await auth_queries.get_user_by_email(db, email)
    if user is None:
        if email != EMAIL:
            raise LookupError(f"No account with email {email}")
        signup = SignupRequest(
            email=EMAIL,
            password=password,
            display_name="Alex",
            country="US",
            timezone=TIMEZONE,
            accept_terms=True,
            age_confirmed=True,
        )
        user = (await auth.signup(db, signup)).user
    uid = user.id
    for model in _CONTENT:
        await db.execute(delete(model).where(model.user_id == uid))
    currency = user.currency
    scale = _AMOUNT_SCALE.get(currency, 1)
    budget = 6000 * scale
    if not user.onboarded:
        await onboarding.complete(
            db,
            user,
            OnboardingRequest(
                display_name=user.display_name,
                timezone=user.timezone,
                daily_budget_minor=budget,
            ),
        )
    settings = await auth_queries.get_settings_row(db, uid)
    if not settings.targets_json.get("daily_budget_minor"):
        settings.targets_json = {**settings.targets_json, "daily_budget_minor": budget}

    def ago(days: int) -> date:
        return today - timedelta(days=days)

    def ahead(days: int) -> date:
        return today + timedelta(days=days)

    for start, end, title, kind in [
        (time(7), time(7, 45), "Morning run", "habit"),
        (time(9), time(11), "Deep work: trip budget", "focus"),
        (time(12, 30), time(13, 30), "Lunch with Ana", "event"),
        (time(14), time(15, 30), "Errands and email", "free"),
        (time(18), time(19), "Yoga", "habit"),
        (time(21), time(22), "Read and wind down", "free"),
    ]:
        db.add(Block(user_id=uid, date=today, start=start, end=end, title=title, kind=kind))
    for start, end, title, kind in [
        (time(8), time(8, 45), "Run by the river", "habit"),
        (time(10), time(10, 30), "Team stand-up", "event"),
        (time(17), time(17, 30), "Pick up Ana's gift", "free"),
    ]:
        db.add(Block(user_id=uid, date=ahead(1), start=start, end=end, title=title, kind=kind))

    done = utcnow()
    for title, top, completed, day, est, cat in [
        ("Book flights to Lisbon", True, done, today, 30, "life"),
        ("Choose Ana's birthday gift", True, None, today, 20, "life"),
        ("Send the May invoice", True, None, today, 15, "money"),
        ("Water the plants", False, done, today, 10, "home"),
        ("Reply to Leo about the trip", False, None, today, 10, "life"),
        ("Order printer ink", False, None, today, 5, "home"),
        ("Call the dentist", False, None, ago(1), 10, "health"),
    ]:
        db.add(
            Task(
                user_id=uid,
                date=day,
                title=title,
                top_three=top,
                completed_at=completed,
                estimate_minutes=est,
                category=cat,
            )
        )

    monday = ago(today.weekday())
    for name, per_week, days in [("Move", 4, 3), ("Read", 7, 5), ("Stretch", 5, 2)]:
        habit = Habit(user_id=uid, name=name, target_per_week=per_week)
        db.add(habit)
        await db.flush()
        for offset in range(min(days, today.weekday() + 1)):
            db.add(HabitLog(user_id=uid, habit_id=habit.id, date=monday + timedelta(days=offset)))

    for offset, minutes in enumerate([50, 120, 75, 150, 45, 100, 90]):
        db.add(FocusSession(user_id=uid, date=ago(offset), minutes=minutes))
    for offset, mood in enumerate(["good", "okay", "good", "low", "okay", "good", "good"]):
        db.add(Day(user_id=uid, date=ago(offset), mood=mood))
    db.add(WaterLog(user_id=uid, date=today, glasses=3))
    db.add(StepsEntry(user_id=uid, date=today, count=4280))

    book = Book(user_id=uid, title="Pride and Prejudice", total_pages=432, current_page=142)
    db.add(book)
    await db.flush()
    db.add(ReadingLog(user_id=uid, book_id=book.id, date=today, pages=20))

    for label, amount, category in [("Lunch", 1200, "food"), ("Train", 600, "transport")]:
        db.add(
            Expense(
                user_id=uid,
                date=today,
                amount_minor=amount * scale,
                currency=currency,
                label=label,
                category=category,
            )
        )
    for name, amount, due in [("Electricity", 6400, ahead(2)), ("Spotify", 1199, ahead(6))]:
        db.add(
            Bill(
                user_id=uid,
                name=name,
                amount_minor=amount * scale,
                currency=currency,
                due_date=due,
            )
        )
    for title, kind, day in [
        ("Ana's birthday", "birthday", ahead(4)),
        ("Lisbon", "trip", ahead(16)),
    ]:
        db.add(Event(user_id=uid, date=day, title=title, kind=kind))
    for hours, text in [
        (5, "Ana's birthday: maybe the ceramics class voucher?"),
        (3, "Lisbon: check the tram pass before we go."),
        (1, "Ask Leo which museum he meant."),
    ]:
        db.add(Note(user_id=uid, text=text, created_at=utcnow() - timedelta(hours=hours)))
    db.add(Gratitude(user_id=uid, date=today, text="Coffee in the sun this morning"))
    db.add(Gratitude(user_id=uid, date=ago(1), text="Finished reading a whole chapter"))
    db.add(
        JournalEntry(
            user_id=uid,
            date=ago(1),
            text="Good steady day. Got through the morning block without checking messages.",
            updated_at=utcnow() - timedelta(days=1),
        )
    )
    db.add(DayClose(user_id=uid, date=ago(1), closed_at=utcnow() - timedelta(days=1)))
    db.add(
        Reminder(
            user_id=uid,
            text="Check tram pass before Lisbon",
            at=utcnow() + timedelta(days=1),
        )
    )
    for offset in range(1, 5):
        db.add(DailyActivity(user_id=uid, date=ago(offset), kept=True, actions_count=4))
    db.add(DailyActivity(user_id=uid, date=today, kept=False, actions_count=2))
    db.add(UserStreak(user_id=uid, current=4, longest=7, level="3–6", updated_at=utcnow()))
    await db.commit()


async def _run(email: str) -> None:
    async with SessionLocal() as db:
        user = await auth_queries.get_user_by_email(db, email)
        if user is None and email != EMAIL:
            raise SystemExit(f"No account with email {email}")
        password = ""
        if user is None:
            password = os.environ.get("SEED_PASSWORD") or getpass("Password for Alex (8+): ")
        zone = user.timezone if user else TIMEZONE
        await seed(db, password, datetime.now(ZoneInfo(zone)).date(), email)
    await engine.dispose()
    print(f"Seeded {email}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill an account with demo data.")
    parser.add_argument("email", nargs="?", default=EMAIL, help="existing account to overwrite")
    asyncio.run(_run(parser.parse_args().email.strip().lower()))


if __name__ == "__main__":
    main()
