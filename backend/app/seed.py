"""Demo data.

`python -m app.seed` makes or refills the shared demo account, Alex, around today.

`python -m app.seed EMAIL` fills an existing account instead, keeping its login, name, timezone
and currency. It REPLACES all of that account's day data.

The history is made up with a fixed random seed, so every refill looks the same.
"""

import argparse
import asyncio
import random
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.countries import COUNTRIES
from app.configs.demo import DEMO_EMAIL, DEMO_NAME, DEMO_PASSWORD
from app.custom_types.auth import SignupRequest
from app.custom_types.onboarding import (
    DEFAULT_STEPS,
    DEFAULT_WATER_GLASSES,
    OnboardingRequest,
)
from app.orm import auth_queries
from app.orm.models import (
    Bill,
    Block,
    Book,
    Card,
    Chore,
    ChoreLog,
    CompanionSession,
    CompanionTurn,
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
    Notification,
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
    ToolExecution,
    User,
    UserSettings,
    UserStreak,
    WaterLog,
    WorkoutSet,
    utcnow,
)
from app.orm.session import SessionLocal, engine
from app.services.auth import service as auth
from app.services.onboarding import service as onboarding

EMAIL = DEMO_EMAIL
COUNTRY, TIMEZONE = "IN", "Asia/Kolkata"
SEEDED = "demo_seeded"  # the `prefs` key that says which day the demo was filled for
# Amounts below are written for dollar-sized currencies and scaled for the others.
_AMOUNT_SCALE = {"INR": 50, "AED": 4}
_CONTENT = (
    # Chat, activity and inbox first: what they point at goes after.
    ToolExecution,
    CompanionTurn,
    CompanionSession,
    Notification,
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


def _at_noon(day: date) -> datetime:
    """A moment on that day, stored as naive UTC."""
    return datetime.combine(day, time(12))


async def _reset_profile(db: AsyncSession, user: User) -> None:
    """Put back anything a demo visitor changed about the account itself."""
    region = COUNTRIES[COUNTRY]
    user.display_name, user.nickname = DEMO_NAME, None
    user.country, user.timezone = COUNTRY, TIMEZONE
    user.currency, user.locale = region.currency, region.locale
    user.telemetry_consent = False
    user.onboarded_at = user.onboarded_at or utcnow()
    settings = await auth_queries.get_settings_row(db, user.id)
    for column in UserSettings.__table__.columns:
        if column.default is not None and not column.primary_key:
            default: Any = column.default
            value = default.arg(None) if default.is_callable else default.arg
            setattr(settings, column.name, value)


async def seed(db: AsyncSession, password: str, today: date, email: str = EMAIL) -> None:
    user = await auth_queries.get_user_by_email(db, email)
    if user is None:
        if email != EMAIL:
            raise LookupError(f"No account with email {email}")
        signup = SignupRequest(
            email=EMAIL,
            password=password or DEMO_PASSWORD,
            display_name=DEMO_NAME,
            country=COUNTRY,
            timezone=TIMEZONE,
            accept_terms=True,
            age_confirmed=True,
        )
        user = (await auth.signup(db, signup)).user
    uid = user.id
    for model in _CONTENT:
        await db.execute(delete(model).where(model.user_id == uid))
    if email == EMAIL:
        await _reset_profile(db, user)
    currency = user.currency
    scale = _AMOUNT_SCALE.get(currency, 1)
    if not user.onboarded:
        await onboarding.complete(
            db,
            user,
            OnboardingRequest(display_name=user.display_name, timezone=user.timezone),
        )
    settings = await auth_queries.get_settings_row(db, uid)
    defaults = {
        "water_glasses": DEFAULT_WATER_GLASSES,
        "steps": DEFAULT_STEPS,
        "daily_budget_minor": 6000 * scale,
        "monthly_budget_minor": 90000 * scale,
        "books_per_year": 12,
    }
    settings.targets_json = defaults | {k: v for k, v in settings.targets_json.items() if v}

    rng = random.Random(11)
    _day(db, uid, today, currency, scale)
    _history(db, rng, uid, today, currency, scale)
    await _habits(db, rng, uid, today)
    await _planner(db, rng, uid, today, currency, scale)
    if email == EMAIL:
        db.add(Pref(user_id=uid, key=SEEDED, value_json={"date": today.isoformat()}))
    await db.commit()


def _day(db: AsyncSession, uid: int, today: date, currency: str, scale: int) -> None:
    """Today and the days around it: what Home and Calendar show."""

    def ago(n: int) -> date:
        return today - timedelta(days=n)

    def ahead(n: int) -> date:
        return today + timedelta(days=n)

    blocks = [
        (0, time(7), time(7, 45), "Morning run", "habit"),
        (0, time(9), time(11), "Deep work: trip budget", "focus"),
        (0, time(12, 30), time(13, 30), "Lunch with Ana", "event"),
        (0, time(14), time(15, 30), "Errands and email", "free"),
        (0, time(18), time(19), "Yoga", "habit"),
        (0, time(21), time(22), "Read and wind down", "free"),
        (1, time(8), time(8, 45), "Run by the river", "habit"),
        (1, time(10), time(10, 30), "Team stand-up", "event"),
        (1, time(17), time(17, 30), "Pick up Ana's gift", "free"),
    ]
    for offset in (-6, -5, -4, -3, -2, -1, 2, 3, 4, 7, 9):
        blocks.append((offset, time(9), time(11), "Deep work", "focus"))
        blocks.append((offset, time(18), time(19), "Yoga" if offset % 2 else "Run", "habit"))
    for offset, start, end, title, kind in blocks:
        db.add(Block(user_id=uid, date=ahead(offset), start=start, end=end, title=title, kind=kind))

    done = utcnow()
    for title, top, completed, day, est, cat in [
        ("Book flights to Lisbon", True, done, today, 30, "life"),
        ("Choose Ana's birthday gift", True, None, today, 20, "life"),
        ("Send the monthly invoice", True, None, today, 15, "money"),
        ("Water the plants", False, done, today, 10, "home"),
        ("Reply to Leo about the trip", False, None, today, 10, "life"),
        ("Order printer ink", False, None, today, 5, "home"),
        ("Call the dentist", False, None, ago(1), 10, "health"),
        ("Get passport photos", False, None, ago(3), 20, "life"),
        ("Draft the project update", True, None, ahead(1), 45, "work"),
        ("Pay the phone bill", False, None, ahead(1), 5, "money"),
        ("Review the insurance renewal", False, None, ahead(2), 30, "money"),
        ("Plan the Lisbon walking route", False, None, ahead(3), 40, "life"),
        ("Clear the inbox", False, None, ahead(4), 30, "work"),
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

    for offset, title, begins, ends, category in [
        (0, "Call with the travel agent", time(16), time(16, 30), "life"),
        (1, "Sprint planning", time(11), time(12), "work"),
        (2, "Dentist check-up", time(16), time(16, 45), "health"),
        (3, "Design review", time(15), time(16), "work"),
        (5, "Dinner with Priya", time(20), time(21, 30), "life"),
        (8, "Quarterly demo", time(14), time(15), "work"),
        (12, "Parents visiting", None, None, "life"),
        (-2, "Team lunch", time(13), time(14), "work"),
        (-6, "Bank appointment", time(11), time(11, 30), "money"),
        (-11, "Cousin's wedding", None, None, "life"),
        (-15, "Car service", time(10), time(11, 30), "money"),
        (-19, "Book club", time(19), time(20), "life"),
        (-22, "Client workshop", time(10), time(13), "work"),
        (-26, "Eye test", time(17), time(17, 30), "health"),
    ]:
        db.add(
            Event(
                user_id=uid,
                date=ahead(offset),
                title=title,
                kind="other",
                start=begins,
                end=ends,
                category=category,
            )
        )
    db.add(Event(user_id=uid, date=ahead(4), title="Ana's birthday", kind="birthday"))

    for hours, text in [
        (30, "Gift idea for Mum: the blue pottery set."),
        (5, "Ana's birthday: maybe the ceramics class voucher?"),
        (3, "Lisbon: check the tram pass before we go."),
        (1, "Ask Leo which museum he meant."),
    ]:
        db.add(Note(user_id=uid, text=text, created_at=utcnow() - timedelta(hours=hours)))
    for delay, text in [
        (timedelta(hours=3), "Send the monthly invoice"),
        (timedelta(days=1), "Check tram pass before Lisbon"),
        (timedelta(days=3), "Order Ana's cake"),
    ]:
        db.add(Reminder(user_id=uid, text=text, at=utcnow() + delay))
    for kind, title, body, link, hours in [
        ("bill", "Electricity is due soon", "Pay it from Wallet when you're ready.", "/wallet", 2),
        ("streak", "Twelve days in a row", "One more action keeps today's streak.", "/", 14),
    ]:
        moment = utcnow() - timedelta(hours=hours)
        db.add(
            Notification(
                user_id=uid,
                kind=kind,
                title=title,
                body=body,
                link=link,
                dedupe_key=f"demo:{kind}",
                due_at=moment,
                created_at=moment,
            )
        )

    for label, amount, category in [("Lunch", 500, "food"), ("Metro", 120, "transport")]:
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
    for name, amount, due, paid, monthly in [
        ("Electricity", 2400, ahead(2), None, True),
        ("Spotify", 240, ahead(6), None, True),
        ("Broadband", 1600, ahead(11), None, True),
        ("Rent", 30000, ago(6), _at_noon(ago(6)), True),
        ("Phone", 700, ago(3), _at_noon(ago(3)), False),
    ]:
        db.add(
            Bill(
                user_id=uid,
                name=name,
                amount_minor=amount * scale,
                currency=currency,
                due_date=due,
                paid_at=paid,
                repeats_monthly=monthly,
            )
        )


def _history(
    db: AsyncSession,
    rng: random.Random,
    uid: int,
    today: date,
    currency: str,
    scale: int,
) -> None:
    """Months of ordinary days, so every chart, heat map and streak has something to show."""

    def ago(n: int) -> date:
        return today - timedelta(days=n)

    chores_done = [
        "Reply to client emails",
        "Grocery run",
        "Tidy the desk",
        "Review pull requests",
        "Back up photos",
        "Call the landlord",
        "Prepare meeting notes",
        "Stretch and walk",
        "File expense claims",
        "Read the newsletter",
    ]
    for offset in range(2, 36):
        for position, title in enumerate(rng.sample(chores_done, 3)):
            db.add(
                Task(
                    user_id=uid,
                    date=ago(offset),
                    title=title,
                    top_three=position == 0,
                    completed_at=_at_noon(ago(offset)),
                    estimate_minutes=rng.choice([10, 15, 30, 45]),
                    category=rng.choice(["work", "life", "home"]),
                )
            )

    db.add(FocusSession(user_id=uid, date=today, minutes=50))
    for offset in range(1, 30):
        for _ in range(rng.choice([1, 1, 2, 2, 3, 0])):
            db.add(
                FocusSession(user_id=uid, date=ago(offset), minutes=rng.choice([25, 45, 50, 90]))
            )

    # Today has no mood yet, so a visitor can set one.
    for offset in range(1, 151):
        if rng.random() < 0.9:
            mood = rng.choices(["good", "okay", "low", "rough"], [55, 30, 10, 5])[0]
            db.add(Day(user_id=uid, date=ago(offset), mood=mood))

    db.add(WaterLog(user_id=uid, date=today, glasses=3))
    db.add(StepsEntry(user_id=uid, date=today, count=4280))
    for offset in range(1, 91):
        db.add(WaterLog(user_id=uid, date=ago(offset), glasses=rng.randint(4, 9)))
        db.add(StepsEntry(user_id=uid, date=ago(offset), count=rng.randint(3500, 12000)))
    for offset in range(30):
        bed = time(rng.choice([22, 23]), rng.choice([0, 10, 20, 30, 45]))
        wake = time(rng.choice([6, 7]), rng.choice([0, 15, 30]))
        db.add(SleepLog(user_id=uid, date=ago(offset), bed=bed, wake=wake))

    spends = [
        ("Lunch", "food", 200, 650),
        ("Coffee", "food", 120, 300),
        ("Groceries", "food", 600, 1800),
        ("Metro", "transport", 60, 150),
        ("Cab", "transport", 200, 600),
        ("Pharmacy", "health", 150, 700),
        ("Movie night", "entertainment", 300, 900),
        ("New shirt", "shopping", 800, 2400),
        ("Stationery", "other", 100, 500),
    ]
    for offset in range(1, 181):
        for label, category, low, high in rng.sample(spends, rng.choice([1, 2, 2])):
            db.add(
                Expense(
                    user_id=uid,
                    date=ago(offset),
                    amount_minor=rng.randint(low, high) * scale,
                    currency=currency,
                    label=label,
                    category=category,
                )
            )

    db.add(Gratitude(user_id=uid, date=today, text="Coffee in the sun this morning"))
    thanks = [
        "Finished reading a whole chapter",
        "A long call with Mum",
        "The run felt easy for once",
        "Good dal for dinner",
        "Leo sent an old photo",
        "Cool breeze on the evening walk",
        "Cleared a task I'd put off",
    ]
    for offset in range(1, 14):
        db.add(Gratitude(user_id=uid, date=ago(offset), text=rng.choice(thanks)))
    entries = [
        "Good steady day. Got through the morning block without checking messages.",
        "Slow start, but the afternoon run fixed my mood.",
        "Spent too long on email. Tomorrow the hard thing goes first.",
        "Planned the Lisbon days with Leo. Looking forward to it.",
        "Tired but content. Slept early for a change.",
        "Shipped the thing I'd been circling for a week.",
    ]
    for offset in range(1, 90, 3):
        db.add(
            JournalEntry(
                user_id=uid,
                date=ago(offset),
                text=rng.choice(entries),
                updated_at=_at_noon(ago(offset)),
            )
        )

    # A twelve-day run now, and a longer one before the gap.
    for offset in range(1, 61):
        kept = offset <= 12 or 14 <= offset <= 34 or (offset > 35 and rng.random() < 0.7)
        db.add(DailyActivity(user_id=uid, date=ago(offset), kept=kept, actions_count=4 * kept))
        if kept:
            db.add(DayClose(user_id=uid, date=ago(offset), closed_at=_at_noon(ago(offset))))
    db.add(DailyActivity(user_id=uid, date=today, kept=False, actions_count=2))
    db.add(UserStreak(user_id=uid, current=12, longest=21, level="7–13", updated_at=utcnow()))


async def _habits(db: AsyncSession, rng: random.Random, uid: int, today: date) -> None:
    """Three months of ticks. Read and Stretch are left open today, to be ticked."""
    started = utcnow() - timedelta(days=90)
    for name, per_week, mask, rate, done_today in [
        ("Move", 4, None, 0.65, True),
        ("Read", 7, None, 0.85, False),
        ("Meditate", 5, None, 0.7, True),
        ("Stretch", 3, 0b0010101, 0.8, False),  # Monday, Wednesday, Friday
    ]:
        habit = Habit(
            user_id=uid,
            name=name,
            target_per_week=per_week,
            weekdays_mask=mask,
            created_at=started,
        )
        db.add(habit)
        await db.flush()
        for offset in range(0 if done_today else 1, 90):
            day = today - timedelta(days=offset)
            if mask is not None and not mask & (1 << day.weekday()):
                continue
            # The last few days are solid, so each habit shows a running streak.
            if offset <= 3 or rng.random() < rate:
                db.add(HabitLog(user_id=uid, habit_id=habit.id, date=day))


async def _planner(
    db: AsyncSession,
    rng: random.Random,
    uid: int,
    today: date,
    currency: str,
    scale: int,
) -> None:
    """Rows for the planner pages."""

    def ago(n: int) -> date:
        return today - timedelta(days=n)

    def ahead(n: int) -> date:
        return today + timedelta(days=n)

    async def add(row: Any) -> int:
        db.add(row)
        await db.flush()
        return int(row.id)

    def item(list_name: str, text: str, **extra: Any) -> None:
        db.add(ListItem(user_id=uid, list_name=list_name, text=text, **extra))

    # Health
    monday = ago(today.weekday())
    for exercise, muscle, done in [("Squats", "legs", True), ("Plank", "core", False)]:
        for _ in range(3):
            db.add(
                WorkoutSet(
                    user_id=uid, date=today, exercise=exercise, muscle=muscle, reps=12, done=done
                )
            )
    for offset, (exercise, muscle) in enumerate(
        [("Push-ups", "chest"), ("Rows", "back"), ("Lunges", "legs"), ("Press", "shoulders")]
    ):
        day = max(monday, ago(offset + 1))
        for _ in range(3):
            db.add(
                WorkoutSet(
                    user_id=uid, date=day, exercise=exercise, muscle=muscle, reps=10, done=True
                )
            )
    for group in ("vegetables", "vegetables", "fruit", "grains", "protein"):
        db.add(FoodPortion(user_id=uid, date=today, food_group=group))
    for offset, title, ingredients in [
        (0, "Lentil soup", ("Red lentils", "Carrots")),
        (1, "Paneer wraps", ("Paneer", "Whole-wheat rotis")),
        (2, "Vegetable pulao", ()),
        (4, "Rajma and rice", ()),
    ]:
        meal = await add(Meal(user_id=uid, date=ahead(offset), title=title))
        for text in ingredients:
            item("groceries", text, meal_id=meal)
    item("groceries", "Coffee beans")

    # Money and goals
    lisbon = await add(
        Jar(
            user_id=uid,
            name="Lisbon fund",
            target_minor=120000 * scale,
            saved_minor=78000 * scale,
            monthly_minor=15000 * scale,
        )
    )
    for name, target, saved, monthly in [
        ("Emergency fund", 300000, 165000, 10000),
        ("New laptop", 90000, 22000, 6000),
    ]:
        db.add(
            Jar(
                user_id=uid,
                name=name,
                target_minor=target * scale,
                saved_minor=saved * scale,
                monthly_minor=monthly * scale,
            )
        )
    for name, why, by, steps in [
        (
            "Run a 10K",
            "More energy for long days",
            ahead(90),
            [
                ("Run 3 km without stopping", 20),
                ("Run 5 km", 4),
                ("Run 8 km", None),
                ("Sign up for a race", None),
            ],
        ),
        (
            "Speak basic Portuguese",
            "Order food in Lisbon without pointing",
            ahead(16),
            [("Learn 50 words", 9), ("Practise ten phrases", 2), ("Order one meal", None)],
        ),
    ]:
        goal = await add(
            Goal(user_id=uid, name=name, why=why, target_date=by, created_at=_at_noon(ago(60)))
        )
        for position, (title, done_ago) in enumerate(steps, 1):
            db.add(
                Milestone(
                    user_id=uid,
                    goal_id=goal,
                    title=title,
                    position=position,
                    done=done_ago is not None,
                    done_on=ago(done_ago) if done_ago is not None else None,
                )
            )
    db.add(Goal(user_id=uid, name="See Lisbon", jar_id=lisbon, target_date=ahead(16)))
    db.add(
        Goal(
            user_id=uid,
            name="Cook five new dishes",
            why="Fewer takeaways",
            completed_on=ago(18),
            created_at=_at_noon(ago(80)),
        )
    )

    # People and home
    def born(in_days: int, year: int) -> date:
        coming = ahead(in_days)
        return date(year, coming.month, min(coming.day, 28))

    ids: dict[str, int] = {}
    for name, relation, birthday, every, called in [
        ("Ana", "Friend", date(1994, ahead(4).month, min(ahead(4).day, 28)), 7, 9),
        ("Leo", "Brother", born(40, 1996), 14, 3),
        ("Mum", "Mother", born(21, 1968), 3, 4),
        ("Priya", "Colleague", born(75, 1992), None, None),
    ]:
        ids[name] = await add(
            Person(
                user_id=uid,
                name=name,
                relation=relation,
                birthday=birthday,
                call_every_days=every,
                last_called=ago(called) if called is not None else None,
            )
        )
    item("gift", "Ceramics class", person_id=ids["Ana"])
    item("gift", "Blue pottery set", person_id=ids["Mum"])
    item("chores", "Take out recycling", person_id=ids["Leo"])
    item("chores", "Descale the kettle", person_id=ids["Ana"])
    dishes = await add(
        Chore(user_id=uid, title="Dishes", member_ids=[ids["Ana"], ids["Leo"]], turn=0)
    )
    await add(Chore(user_id=uid, title="Laundry", member_ids=[ids["Leo"], ids["Mum"]], turn=1))
    for offset in range(1, 6):
        who = ids["Ana"] if offset % 2 else ids["Leo"]
        db.add(ChoreLog(user_id=uid, chore_id=dishes, person_id=who, date=ago(offset)))
    for name, every, last in [
        ("Fern", 3, ago(4)),
        ("Basil", 2, ago(1)),
        ("Money plant", 5, ago(2)),
    ]:
        db.add(Plant(user_id=uid, kind="house", name=name, every_days=every, last_watered=last))
    for bed_no, name, every, harvest, planted, watered in [
        (1, "Tomatoes", 2, 80, 30, 2),
        (2, "Lettuce", 1, 45, 40, 1),
        (3, "Chillies", 3, 90, 85, 1),
        (5, "Coriander", 1, 30, 8, 0),
    ]:
        db.add(
            Plant(
                user_id=uid,
                kind="bed",
                name=name,
                every_days=every,
                harvest_days=harvest,
                bed_no=bed_no,
                planted_on=ago(planted),
                last_watered=ago(watered),
            )
        )

    # Reading
    book = await add(
        Book(
            user_id=uid,
            title="Pride and Prejudice",
            total_pages=432,
            current_page=142,
        )
    )
    for offset in range(84):
        if offset < 12 or rng.random() < 0.6:
            db.add(
                ReadingLog(user_id=uid, book_id=book, date=ago(offset), pages=rng.randint(6, 36))
            )
    shelf: list[tuple[str, int, str, dict[str, Any]]] = [
        ("Walden", 320, "want", {"queue_position": 1}),
        ("Frankenstein", 280, "want", {"queue_position": 2}),
        ("Siddhartha", 152, "want", {"queue_position": 3}),
    ]
    for title, pages, rating, finished in [
        ("Emma", 474, 4, 20),
        ("Gitanjali", 112, 5, 55),
        ("The Jungle Book", 277, 4, 120),
        ("Persuasion", 249, 5, 190),
        ("Kidnapped", 250, 3, 260),
    ]:
        extra = {"rating": rating, "finished_on": ago(finished), "current_page": pages}
        shelf.append((title, pages, "read", extra))
    for title, pages, status, extra in shelf:
        db.add(
            Book(
                user_id=uid,
                title=title,
                total_pages=pages,
                status=status,
                is_current=False,
                **extra,
            )
        )
    for front, back, level in [
        ("Bom dia", "Good morning", 3),
        ("Obrigado", "Thank you", 3),
        ("Por favor", "Please", 2),
        ("Quanto custa?", "How much is it?", 1),
        ("Onde fica?", "Where is it?", 0),
        ("A conta", "The bill", 0),
    ]:
        db.add(
            Card(user_id=uid, deck="language", front=front, back=back, level=level, xp=level * 10)
        )
    for front, back in [
        ("Where is the tram?", "Onde é o elétrico?"),
        ("A table for two", "Uma mesa para dois"),
        ("I'd like a coffee", "Queria um café"),
    ]:
        db.add(Card(user_id=uid, deck="phrase", front=front, back=back))

    # Study
    for name, exam, weekday, class_time, cards, homework in [
        (
            "Statistics",
            ahead(12),
            1,
            time(17),
            [
                ("Mean", "Sum divided by count", 3),
                ("Median", "Middle value", 2),
                ("Variance", "Average squared distance from the mean", 0),
            ],
            "Problem set 4",
        ),
        (
            "Portuguese",
            ahead(27),
            3,
            time(18, 30),
            [("Ser", "To be, for what lasts", 2), ("Estar", "To be, for now", 1)],
            "Write ten sentences",
        ),
    ]:
        subject = await add(
            Subject(user_id=uid, name=name, exam_date=exam, weekday=weekday, class_time=class_time)
        )
        for front, back, level in cards:
            db.add(
                Card(
                    user_id=uid,
                    deck="study",
                    subject_id=subject,
                    front=front,
                    back=back,
                    level=level,
                )
            )
        item("homework", homework, subject_id=subject)

    # Trips
    trip = await add(
        Event(
            user_id=uid,
            date=ahead(16),
            title="Lisbon",
            kind="trip",
            category="trips",
            budget_minor=9000 * scale,
        )
    )
    for day_no, names in [
        (
            1,
            [
                ("Hotel", 200, 500, "walk"),
                ("Old quarter", 700, 450, "transit"),
                ("Market", 300, 560, "transit"),
                ("Viewpoint", 750, 300, "walk"),
            ],
        ),
        (
            2,
            [
                ("Riverside", 150, 200, "walk"),
                ("Tile museum", 820, 640, "transit"),
                ("Bakery", 260, 260, "walk"),
            ],
        ),
    ]:
        for position, (name, x, y, mode) in enumerate(names, 1):
            db.add(
                Stop(
                    user_id=uid,
                    event_id=trip,
                    day_no=day_no,
                    position=position,
                    name=name,
                    stay_minutes=60,
                    x=x,
                    y=y,
                    mode=mode,
                )
            )
    for text, done in [("Passport", True), ("Comfortable shoes", False), ("Adapter", False)]:
        item("packing", text, event_id=trip, done=done)
    item("booking", "Flight, 16:40", event_id=trip)
    item("booking", "Hotel near the old quarter", event_id=trip)
    db.add(
        Event(
            user_id=uid,
            date=ago(45),
            title="Goa",
            kind="trip",
            category="trips",
            completed_on=ago(41),
        )
    )

    # Practice and reviews
    for offset in range(1, 28):
        if rng.random() < 0.7:
            kind = rng.choice(["yoga", "run", "breathing", "study"])
            minutes = {"yoga": 16, "run": 30, "breathing": 5, "study": 40}[kind]
            db.add(Practice(user_id=uid, date=ago(offset), kind=kind, minutes=minutes))
    for weeks, well, change in [
        (1, "Kept the morning focus block four days running.", "Stop working after nine."),
        (2, "Booked the Lisbon hotel and stayed under budget.", "Plan meals on Sunday."),
        (3, "Three runs, and the longest yet.", "Phone out of the bedroom."),
        (4, "Cleared the tax paperwork.", "Call Mum midweek too."),
    ]:
        db.add(
            Review(
                user_id=uid,
                week_start=monday - timedelta(days=7 * weeks),
                went_well=well,
                change_next=change,
                highlights_json=[well],
                created_at=_at_noon(monday - timedelta(days=7 * weeks - 6)),
            )
        )


async def _run(email: str) -> None:
    async with SessionLocal() as db:
        user = await auth_queries.get_user_by_email(db, email)
        if user is None and email != EMAIL:
            raise SystemExit(f"No account with email {email}")
        zone = TIMEZONE if user is None or email == EMAIL else user.timezone
        await seed(db, DEMO_PASSWORD, datetime.now(ZoneInfo(zone)).date(), email)
    await engine.dispose()
    print(f"Seeded {email}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill an account with demo data.")
    parser.add_argument("email", nargs="?", default=EMAIL, help="existing account to overwrite")
    asyncio.run(_run(parser.parse_args().email.strip().lower()))


if __name__ == "__main__":
    main()
