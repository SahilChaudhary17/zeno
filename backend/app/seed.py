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
from typing import Any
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
    Card,
    Chore,
    ChoreLog,
    DailyActivity,
    Day,
    DayClose,
    Event,
    Expense,
    FocusSession,
    FoodPortion,
    Goal,
    Gratitude,
    Habit,
    HabitLog,
    Jar,
    JournalEntry,
    ListItem,
    Meal,
    Milestone,
    Note,
    Person,
    Plant,
    Practice,
    Pref,
    ReadingLog,
    Reminder,
    Review,
    SleepLog,
    StepsEntry,
    Stop,
    Subject,
    Task,
    UserStreak,
    WaterLog,
    WorkoutSet,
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
    Stop,
    Subject,
    Pref,
    Practice,
    Plant,
    ChoreLog,
    Chore,
    Person,
    Review,
    Card,
    ListItem,
    Milestone,
    Goal,
    Jar,
    Meal,
    FoodPortion,
    SleepLog,
    WorkoutSet,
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
    await _planner(db, uid, today, currency, scale)
    await db.commit()


async def _planner(db: AsyncSession, uid: int, today: date, currency: str, scale: int) -> None:
    """Demo rows for the planner pages."""

    def ago(n: int) -> date:
        return today - timedelta(days=n)

    def ahead(n: int) -> date:
        return today + timedelta(days=n)

    async def add(row: Any) -> int:
        db.add(row)
        await db.flush()
        return int(row.id)

    for offset, (bed, wake) in enumerate(
        [(time(23, 10), time(6, 50)), (time(23, 45), time(7)), (time(22, 40), time(6, 30))]
    ):
        await add(SleepLog(user_id=uid, date=ago(offset), bed=bed, wake=wake))
    for offset, steps in enumerate([7600, 9100, 5200, 8800, 6400, 10200], start=1):
        await add(StepsEntry(user_id=uid, date=ago(offset), count=steps))
    for exercise, muscle, done in [("Squats", "legs", True), ("Plank", "core", False)]:
        for _ in range(3):
            await add(
                WorkoutSet(
                    user_id=uid, date=today, exercise=exercise, muscle=muscle, reps=12, done=done
                )
            )
    for group in ("vegetables", "vegetables", "fruit", "grains", "protein"):
        await add(FoodPortion(user_id=uid, date=today, food_group=group))
    meal = await add(Meal(user_id=uid, date=today, title="Lentil soup"))
    for text in ("Red lentils", "Carrots"):
        await add(ListItem(user_id=uid, list_name="groceries", text=text, meal_id=meal))
    jar = await add(
        Jar(
            user_id=uid,
            name="Lisbon fund",
            target_minor=120000 * scale,
            saved_minor=45000 * scale,
            monthly_minor=15000 * scale,
        )
    )
    goal = await add(
        Goal(
            user_id=uid,
            name="Run a 10K",
            why="More energy for long days",
            target_date=ahead(90),
        )
    )
    for position, (title, done) in enumerate(
        [("Run 3 km without stopping", True), ("Run 5 km", False), ("Sign up for a race", False)], 1
    ):
        await add(
            Milestone(
                user_id=uid,
                goal_id=goal,
                title=title,
                position=position,
                done=done,
                done_on=ago(3) if done else None,
            )
        )
    await add(Goal(user_id=uid, name="See Lisbon", jar_id=jar, target_date=ahead(16)))
    ana = await add(
        Person(
            user_id=uid,
            name="Ana",
            relation="Friend",
            birthday=ahead(4).replace(year=1994),
            call_every_days=7,
            last_called=ago(9),
        )
    )
    leo = await add(
        Person(user_id=uid, name="Leo", relation="Brother", call_every_days=14, last_called=ago(3))
    )
    await add(ListItem(user_id=uid, list_name="gift", text="Ceramics class", person_id=ana))
    await add(Chore(user_id=uid, title="Dishes", member_ids=[ana, leo], turn=0))
    await add(ListItem(user_id=uid, list_name="chores", text="Take out recycling", person_id=leo))
    for name, every, last in [("Fern", 3, ago(4)), ("Basil", 2, ago(1))]:
        await add(Plant(user_id=uid, kind="house", name=name, every_days=every, last_watered=last))
    for bed_no, name, every, harvest, planted in [
        (1, "Tomatoes", 2, 80, 30),
        (2, "Lettuce", 1, 45, 40),
    ]:
        await add(
            Plant(
                user_id=uid,
                kind="bed",
                name=name,
                every_days=every,
                harvest_days=harvest,
                bed_no=bed_no,
                planted_on=ago(planted),
                last_watered=ago(2),
            )
        )
    shelf: list[tuple[str, int, str, dict[str, Any]]] = [
        ("Walden", 320, "want", {"queue_position": 1}),
        ("Frankenstein", 280, "want", {"queue_position": 2}),
        ("Emma", 474, "read", {"rating": 4, "finished_on": ago(20), "current_page": 474}),
    ]
    for title, pages, status, extra in shelf:
        await add(
            Book(
                user_id=uid,
                title=title,
                total_pages=pages,
                status=status,
                is_current=False,
                **extra,
            )
        )
    for front, back in [("Bom dia", "Good morning"), ("Obrigado", "Thank you")]:
        await add(Card(user_id=uid, deck="language", front=front, back=back))
    await add(
        Card(user_id=uid, deck="phrase", front="Where is the tram?", back="Onde é o elétrico?")
    )
    maths = await add(
        Subject(user_id=uid, name="Statistics", exam_date=ahead(12), weekday=1, class_time=time(17))
    )
    for front, back, level in [("Mean", "Sum divided by count", 2), ("Median", "Middle value", 0)]:
        await add(
            Card(user_id=uid, deck="study", subject_id=maths, front=front, back=back, level=level)
        )
    await add(ListItem(user_id=uid, list_name="homework", text="Problem set 4", subject_id=maths))
    trip = Event(
        user_id=uid,
        date=ahead(16),
        title="Lisbon",
        kind="trip",
        category="trips",
        budget_minor=9000 * scale,
    )
    trip_id = await add(trip)
    for position, (name, x, y, mode) in enumerate(
        [
            ("Hotel", 200, 500, "walk"),
            ("Old quarter", 700, 450, "transit"),
            ("Market", 300, 560, "transit"),
            ("Viewpoint", 750, 300, "walk"),
        ],
        1,
    ):
        await add(
            Stop(
                user_id=uid,
                event_id=trip_id,
                day_no=1,
                position=position,
                name=name,
                stay_minutes=60,
                x=x,
                y=y,
                mode=mode,
            )
        )
    for text in ("Passport", "Comfortable shoes"):
        await add(ListItem(user_id=uid, list_name="packing", text=text, event_id=trip_id))
    await add(ListItem(user_id=uid, list_name="booking", text="Flight, 16:40", event_id=trip_id))
    for offset, kind, minutes in [(1, "yoga", 16), (2, "run", 30), (4, "breathing", 5)]:
        await add(Practice(user_id=uid, date=ago(offset), kind=kind, minutes=minutes))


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
