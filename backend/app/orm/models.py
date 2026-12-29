"""Account tables. All datetimes are naive UTC."""

from datetime import UTC, date, datetime, time
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.orm.base import Base

# SQLite (tests) only autoincrements INTEGER primary keys.
_PrimaryKey = BigInteger().with_variant(Integer, "sqlite")


_Date = date


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(_PrimaryKey, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    # None: the account signs in only with Google, until a password is set.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="user")
    display_name: Mapped[str] = mapped_column(String(80))
    nickname: Mapped[str | None] = mapped_column(String(40))
    country: Mapped[str] = mapped_column(String(2))
    timezone: Mapped[str] = mapped_column(String(64))
    locale: Mapped[str] = mapped_column(String(35))
    currency: Mapped[str] = mapped_column(String(3))
    telemetry_consent: Mapped[bool] = mapped_column(default=False)
    terms_accepted_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    last_active_at: Mapped[datetime] = mapped_column(default=utcnow)
    onboarded_at: Mapped[datetime | None]
    deleted_at: Mapped[datetime | None]

    @property
    def onboarded(self) -> bool:
        return self.onboarded_at is not None


class UserSession(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(_PrimaryKey, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    expires_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]


class UserIdentity(Base):
    """A way to sign in other than the password: one Google account per user, and per Zeno
    account. Matched by Google's permanent account ID (`subject`), never by email."""

    __tablename__ = "user_identities"
    __table_args__ = (
        UniqueConstraint("provider", "subject", name="uq_user_identities_provider_subject"),
        UniqueConstraint("user_id", "provider", name="uq_user_identities_user_id_provider"),
    )

    id: Mapped[int] = mapped_column(_PrimaryKey, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    provider: Mapped[str] = mapped_column(String(20))
    subject: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(254))  # as the provider last gave it
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    last_used_at: Mapped[datetime] = mapped_column(default=utcnow)


class OAuthFlow(Base):
    """One Google sign-in in progress, tied to one browser by a cookie. Short-lived and
    single-use: `started` waits for Google's answer; `link` and `signup` wait for the person's
    next step; `confirmed` lets a signed-in person set a first password."""

    __tablename__ = "oauth_flows"

    id: Mapped[int] = mapped_column(_PrimaryKey, primary_key=True)
    binding_hash: Mapped[str] = mapped_column(String(64), index=True)  # sha256 of the cookie
    state_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    intent: Mapped[str] = mapped_column(String(10))  # signin | link | reauth
    stage: Mapped[str] = mapped_column(String(10))  # started | link | signup | confirmed
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    code_verifier: Mapped[str | None] = mapped_column(String(128))
    nonce: Mapped[str | None] = mapped_column(String(64))
    subject: Mapped[str | None] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(254))
    name: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(index=True)


class UserSettings(Base):
    __tablename__ = "settings"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    wake_word_enabled: Mapped[bool] = mapped_column(default=False)
    spoken_replies: Mapped[bool] = mapped_column(default=False)
    voice: Mapped[str | None] = mapped_column(String(40))
    reply_language: Mapped[str] = mapped_column(String(10), default="en-IN")
    close_day_time: Mapped[time] = mapped_column(default=time(21, 0))
    quiet_start: Mapped[time] = mapped_column(default=time(22, 0))
    quiet_end: Mapped[time] = mapped_column(default=time(7, 0))
    notification_prefs_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    targets_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class LoginAttempt(Base):
    __tablename__ = "login_attempts"
    __table_args__ = (Index("ix_login_attempts_email_created_at", "email", "created_at"),)

    id: Mapped[int] = mapped_column(_PrimaryKey, primary_key=True)
    email: Mapped[str] = mapped_column(String(254))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


# Content tables (user-private). Every query filters by user_id.


class _Owned:
    id: Mapped[int] = mapped_column(_PrimaryKey, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))


def _by_user_date(table: str) -> Index:
    return Index(f"ix_{table}_user_id_date", "user_id", "date")


class Book(_Owned, Base):
    __tablename__ = "books"
    __table_args__ = (Index("ix_books_user_id", "user_id"),)

    title: Mapped[str] = mapped_column(String(120))
    total_pages: Mapped[int]
    current_page: Mapped[int] = mapped_column(default=0)
    is_current: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    status: Mapped[str] = mapped_column(String(10), default="reading", server_default="reading")
    rating: Mapped[int | None]
    notes: Mapped[str | None] = mapped_column(String(1000))
    queue_position: Mapped[int] = mapped_column(default=0, server_default="0")
    finished_on: Mapped[_Date | None]
    deleted_at: Mapped[datetime | None]


class Day(_Owned, Base):
    __tablename__ = "days"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_days_user_id_date"),)

    date: Mapped[date]
    mood: Mapped[str | None] = mapped_column(String(10))


class Block(_Owned, Base):
    __tablename__ = "blocks"
    __table_args__ = (_by_user_date("blocks"),)

    date: Mapped[date]
    start: Mapped[time]
    end: Mapped[time]
    title: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(10))
    deleted_at: Mapped[datetime | None]


class Task(_Owned, Base):
    __tablename__ = "tasks"
    __table_args__ = (_by_user_date("tasks"),)

    date: Mapped[date]
    title: Mapped[str] = mapped_column(String(120))
    top_three: Mapped[bool] = mapped_column(default=False)
    estimate_minutes: Mapped[int | None]
    category: Mapped[str | None] = mapped_column(String(10))
    completed_at: Mapped[datetime | None]
    deleted_at: Mapped[datetime | None]


class Habit(_Owned, Base):
    __tablename__ = "habits"
    __table_args__ = (Index("ix_habits_user_id", "user_id"),)

    name: Mapped[str] = mapped_column(String(40))
    target_per_week: Mapped[int]
    # Which weekdays it is for, Monday = bit 0; None = any days (app.services.day.weekdays).
    weekdays_mask: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    archived_at: Mapped[datetime | None]


class HabitLog(_Owned, Base):
    __tablename__ = "habit_logs"
    __table_args__ = (
        UniqueConstraint("habit_id", "date", name="uq_habit_logs_habit_id_date"),
        _by_user_date("habit_logs"),
    )

    habit_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("habits.id", ondelete="CASCADE"))
    date: Mapped[date]


class FocusSession(_Owned, Base):
    __tablename__ = "focus_sessions"
    __table_args__ = (_by_user_date("focus_sessions"),)

    date: Mapped[date]
    minutes: Mapped[int]


class WaterLog(_Owned, Base):
    __tablename__ = "water_logs"
    __table_args__ = (_by_user_date("water_logs"),)

    date: Mapped[date]
    glasses: Mapped[int]


class StepsEntry(_Owned, Base):
    __tablename__ = "steps_entries"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_steps_entries_user_id_date"),)

    date: Mapped[date]
    count: Mapped[int]


class ReadingLog(_Owned, Base):
    __tablename__ = "reading_logs"
    __table_args__ = (_by_user_date("reading_logs"),)

    book_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("books.id", ondelete="CASCADE"))
    date: Mapped[date]
    pages: Mapped[int]


class Expense(_Owned, Base):
    __tablename__ = "expenses"
    __table_args__ = (_by_user_date("expenses"),)

    date: Mapped[date]
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    label: Mapped[str] = mapped_column(String(60))
    category: Mapped[str] = mapped_column(String(20))
    deleted_at: Mapped[datetime | None]


class Bill(_Owned, Base):
    __tablename__ = "bills"
    __table_args__ = (Index("ix_bills_user_id_due_date", "user_id", "due_date"),)

    name: Mapped[str] = mapped_column(String(60))
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    due_date: Mapped[date]
    paid_at: Mapped[datetime | None]
    repeats_monthly: Mapped[bool] = mapped_column(default=False, server_default=false())
    deleted_at: Mapped[datetime | None]


class GoogleConnection(_Owned, Base):
    """One user's read-only access to a Google account's calendars. One per user. The refresh
    token is stored only encrypted."""

    __tablename__ = "google_connections"
    __table_args__ = (UniqueConstraint("user_id", name="uq_google_connections_user_id"),)

    subject: Mapped[str] = mapped_column(String(255))  # the Google account, by its ID
    email: Mapped[str] = mapped_column(String(254))
    refresh_token_enc: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="active")  # active | reconnect
    last_synced_at: Mapped[datetime | None]
    sync_started_at: Mapped[datetime | None]  # set while a sync runs: one at a time
    last_error: Mapped[str | None] = mapped_column(String(40))
    # Sarvam picks a category for each newly imported event, from its title alone.
    auto_categorise: Mapped[bool] = mapped_column(default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class GoogleCalendar(_Owned, Base):
    """A calendar of the connected Google account. Only `selected` ones are imported."""

    __tablename__ = "google_calendars"
    __table_args__ = (
        UniqueConstraint(
            "connection_id", "calendar_id", name="uq_google_calendars_connection_calendar"
        ),
    )

    connection_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("google_connections.id", ondelete="CASCADE"), index=True
    )
    calendar_id: Mapped[str] = mapped_column(String(255))  # Google's ID
    name: Mapped[str] = mapped_column(String(120))
    color: Mapped[str | None] = mapped_column(String(9))
    primary: Mapped[bool] = mapped_column(default=False)
    selected: Mapped[bool] = mapped_column(default=False)


class Event(_Owned, Base):
    __tablename__ = "events"
    __table_args__ = (
        _by_user_date("events"),
        # One row per Google event and day: a multi-day event has one on each day.
        UniqueConstraint(
            "google_calendar_id", "external_id", "google_date", name="uq_events_google_event_day"
        ),
    )

    date: Mapped[date]
    title: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(10))
    deleted_at: Mapped[datetime | None]
    start: Mapped[time | None]
    end: Mapped[time | None]
    category: Mapped[str | None] = mapped_column(String(10))
    budget_minor: Mapped[int | None] = mapped_column(BigInteger)
    completed_on: Mapped[_Date | None]  # trips only: the day the user said it was done
    # Imported from Google: `source` "google", its calendar, Google's event ID and the day it
    # is on in Google (`date` can be moved in Zeno; this can't). Once edited in Zeno
    # (`edited_at`), Google's changes no longer apply to it.
    source: Mapped[str] = mapped_column(String(10), default="zeno", server_default="zeno")
    google_calendar_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("google_calendars.id", ondelete="SET NULL")
    )
    external_id: Mapped[str | None] = mapped_column(String(1024))
    google_date: Mapped[_Date | None]
    edited_at: Mapped[datetime | None]


class Note(_Owned, Base):
    __tablename__ = "notes"
    __table_args__ = (Index("ix_notes_user_id_created_at", "user_id", "created_at"),)

    text: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    deleted_at: Mapped[datetime | None]


class Gratitude(_Owned, Base):
    __tablename__ = "gratitude"
    __table_args__ = (_by_user_date("gratitude"),)

    date: Mapped[date]
    text: Mapped[str] = mapped_column(String(200))


class JournalEntry(_Owned, Base):
    __tablename__ = "journal_entries"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_journal_entries_user_id_date"),)

    date: Mapped[date]
    text: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow)


class DayClose(_Owned, Base):
    __tablename__ = "day_closes"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_day_closes_user_id_date"),)

    date: Mapped[date]
    closed_at: Mapped[datetime] = mapped_column(default=utcnow)


class Reminder(_Owned, Base):
    __tablename__ = "reminders"
    __table_args__ = (Index("ix_reminders_user_id_at", "user_id", "at"),)

    text: Mapped[str] = mapped_column(String(120))
    at: Mapped[datetime]  # naive UTC
    fired_at: Mapped[datetime | None]
    deleted_at: Mapped[datetime | None]


class Notification(_Owned, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("user_id", "dedupe_key", name="uq_notifications_user_id_dedupe_key"),
    )

    kind: Mapped[str] = mapped_column(String(10))
    title: Mapped[str] = mapped_column(String(80))
    body: Mapped[str] = mapped_column(String(200))
    link: Mapped[str] = mapped_column(String(80))
    dedupe_key: Mapped[str] = mapped_column(String(80))  # one row per thing and moment
    due_at: Mapped[datetime]  # naive UTC
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    read_at: Mapped[datetime | None]


# Planner pages (user-private).


class WorkoutSet(_Owned, Base):
    __tablename__ = "workout_sets"
    __table_args__ = (_by_user_date("workout_sets"),)

    date: Mapped[_Date]
    exercise: Mapped[str] = mapped_column(String(60))
    muscle: Mapped[str] = mapped_column(String(10))
    reps: Mapped[int]
    done: Mapped[bool] = mapped_column(default=False)
    deleted_at: Mapped[datetime | None]


class SleepLog(_Owned, Base):
    __tablename__ = "sleep_logs"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_sleep_logs_user_id_date"),)

    date: Mapped[_Date]  # the morning you woke up
    bed: Mapped[time]
    wake: Mapped[time]


class FoodPortion(_Owned, Base):
    __tablename__ = "food_portions"
    __table_args__ = (_by_user_date("food_portions"),)

    date: Mapped[_Date]
    food_group: Mapped[str] = mapped_column(String(10))


class Meal(_Owned, Base):
    __tablename__ = "meals"
    __table_args__ = (_by_user_date("meals"),)

    date: Mapped[_Date]
    title: Mapped[str] = mapped_column(String(80))
    deleted_at: Mapped[datetime | None]


class Jar(_Owned, Base):
    __tablename__ = "jars"
    __table_args__ = (Index("ix_jars_user_id", "user_id"),)

    name: Mapped[str] = mapped_column(String(60))
    target_minor: Mapped[int] = mapped_column(BigInteger)
    saved_minor: Mapped[int] = mapped_column(BigInteger, default=0)
    monthly_minor: Mapped[int | None] = mapped_column(BigInteger)
    deleted_at: Mapped[datetime | None]


class Goal(_Owned, Base):
    __tablename__ = "goals"
    __table_args__ = (Index("ix_goals_user_id", "user_id"),)

    name: Mapped[str] = mapped_column(String(80))
    why: Mapped[str | None] = mapped_column(String(300))
    target_date: Mapped[_Date | None]
    notes: Mapped[str | None] = mapped_column(String(1000))
    jar_id: Mapped[int | None] = mapped_column(BigInteger)
    habit_id: Mapped[int | None] = mapped_column(BigInteger)
    completed_on: Mapped[_Date | None]  # reached; null while still being worked on
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    deleted_at: Mapped[datetime | None]


class Milestone(_Owned, Base):
    __tablename__ = "milestones"
    __table_args__ = (Index("ix_milestones_user_id_goal_id", "user_id", "goal_id"),)

    goal_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("goals.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(120))
    position: Mapped[int]
    done: Mapped[bool] = mapped_column(default=False)
    done_on: Mapped[_Date | None]
    deleted_at: Mapped[datetime | None]


class ListItem(_Owned, Base):
    """Every checklist in the app: chores, groceries, packing, gifts, bookings, homework."""

    __tablename__ = "list_items"
    __table_args__ = (Index("ix_list_items_user_id_list", "user_id", "list_name"),)

    list_name: Mapped[str] = mapped_column(String(10))
    text: Mapped[str] = mapped_column(String(120))
    person_id: Mapped[int | None] = mapped_column(BigInteger)  # assignee, or whose gift
    event_id: Mapped[int | None] = mapped_column(BigInteger)  # trip
    meal_id: Mapped[int | None] = mapped_column(BigInteger)
    subject_id: Mapped[int | None] = mapped_column(BigInteger)
    done: Mapped[bool] = mapped_column(default=False)
    deleted_at: Mapped[datetime | None]


class Card(_Owned, Base):
    """A flip card: language practice, study topics and travel phrases."""

    __tablename__ = "cards"
    __table_args__ = (Index("ix_cards_user_id_deck", "user_id", "deck"),)

    deck: Mapped[str] = mapped_column(String(10))
    subject_id: Mapped[int | None] = mapped_column(BigInteger)
    front: Mapped[str] = mapped_column(String(200))
    back: Mapped[str] = mapped_column(String(300))
    level: Mapped[int] = mapped_column(default=0)  # 0-3
    xp: Mapped[int] = mapped_column(default=0)
    deleted_at: Mapped[datetime | None]


class Review(_Owned, Base):
    __tablename__ = "reviews"
    __table_args__ = (UniqueConstraint("user_id", "week_start", name="uq_reviews_user_id_week"),)

    week_start: Mapped[_Date]
    went_well: Mapped[str | None] = mapped_column(String(500))
    change_next: Mapped[str | None] = mapped_column(String(500))
    highlights_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    stats_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)  # computed, not sent
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class Person(_Owned, Base):
    __tablename__ = "people"
    __table_args__ = (Index("ix_people_user_id", "user_id"),)

    name: Mapped[str] = mapped_column(String(60))
    relation: Mapped[str | None] = mapped_column(String(40))
    birthday: Mapped[_Date | None]
    call_every_days: Mapped[int | None]
    last_called: Mapped[_Date | None]
    deleted_at: Mapped[datetime | None]


class Chore(_Owned, Base):
    __tablename__ = "chores"
    __table_args__ = (Index("ix_chores_user_id", "user_id"),)

    title: Mapped[str] = mapped_column(String(80))
    member_ids: Mapped[list[int]] = mapped_column(JSON, default=list)
    turn: Mapped[int] = mapped_column(default=0)
    deleted_at: Mapped[datetime | None]


class ChoreLog(_Owned, Base):
    __tablename__ = "chore_logs"
    __table_args__ = (_by_user_date("chore_logs"),)

    chore_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chores.id", ondelete="CASCADE"))
    person_id: Mapped[int] = mapped_column(BigInteger)
    date: Mapped[_Date]


class Plant(_Owned, Base):
    """House plants, and garden beds (kind `bed`, numbered 1-8)."""

    __tablename__ = "plants"
    __table_args__ = (Index("ix_plants_user_id", "user_id"),)

    kind: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(60))
    every_days: Mapped[int]
    last_watered: Mapped[_Date | None]
    planted_on: Mapped[_Date | None]
    harvest_days: Mapped[int | None]
    bed_no: Mapped[int | None]
    deleted_at: Mapped[datetime | None]


class Practice(_Owned, Base):
    """A finished yoga flow, breathing round, study session or run."""

    __tablename__ = "practices"
    __table_args__ = (_by_user_date("practices"),)

    date: Mapped[_Date]
    kind: Mapped[str] = mapped_column(String(10))
    minutes: Mapped[int]


class Pref(_Owned, Base):
    __tablename__ = "prefs"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_prefs_user_id_key"),)

    key: Mapped[str] = mapped_column(String(20))
    value_json: Mapped[dict[str, Any]] = mapped_column(JSON)


class Subject(_Owned, Base):
    __tablename__ = "subjects"
    __table_args__ = (Index("ix_subjects_user_id", "user_id"),)

    name: Mapped[str] = mapped_column(String(60))
    exam_date: Mapped[_Date | None]
    weekday: Mapped[int | None]  # 0 = Monday
    class_time: Mapped[time | None]
    deleted_at: Mapped[datetime | None]


class Stop(_Owned, Base):
    __tablename__ = "stops"
    __table_args__ = (Index("ix_stops_user_id_event_id", "user_id", "event_id"),)

    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("events.id", ondelete="CASCADE"))
    day_no: Mapped[int]
    position: Mapped[int]
    name: Mapped[str] = mapped_column(String(80))
    stay_minutes: Mapped[int]
    x: Mapped[int]  # hundredths of a km on the trip's own sketch map
    y: Mapped[int]
    mode: Mapped[str] = mapped_column(String(10))  # how you get here
    deleted_at: Mapped[datetime | None]


# Agent audit (user-private).


class CompanionSession(_Owned, Base):
    """A run of related companion messages. Holds no message text."""

    __tablename__ = "companion_sessions"
    __table_args__ = (Index("ix_companion_sessions_user_id_public_id", "user_id", "public_id"),)

    public_id: Mapped[str] = mapped_column(String(36))  # made by the browser
    started_at: Mapped[datetime] = mapped_column(default=utcnow)
    last_turn_at: Mapped[datetime] = mapped_column(default=utcnow)
    ended_at: Mapped[datetime | None]
    end_reason: Mapped[str | None] = mapped_column(String(10))  # closed|idle|limit|logout


class CompanionTurn(_Owned, Base):
    __tablename__ = "companion_turns"
    __table_args__ = (UniqueConstraint("user_id", "request_id", name="uq_companion_turns_request"),)

    request_id: Mapped[str] = mapped_column(String(36))
    source: Mapped[str] = mapped_column(String(10))
    session_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("companion_sessions.id", ondelete="CASCADE"), index=True
    )  # None for button (UI) writes
    transcript: Mapped[str | None] = mapped_column(Text)
    intent: Mapped[str | None] = mapped_column(String(12))
    confidence: Mapped[float | None]
    prompt_version: Mapped[str | None] = mapped_column(String(20))
    model_output_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    ref_map_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    outcome: Mapped[str] = mapped_column(String(15))
    response_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class ToolExecution(_Owned, Base):
    __tablename__ = "tool_executions"
    __table_args__ = (Index("ix_tool_executions_user_id_created_at", "user_id", "created_at"),)

    turn_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("companion_turns.id", ondelete="CASCADE"), index=True
    )
    batch_id: Mapped[str] = mapped_column(String(36), index=True)
    tool: Mapped[str] = mapped_column(String(40))
    tool_version: Mapped[int]
    args_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10))  # executed|rejected|undone|failed
    summary: Mapped[str | None] = mapped_column(String(200))
    rejection_code: Mapped[str | None] = mapped_column(String(40))
    inverse_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


# Ops.


class RateLimit(Base):
    """One counter per user, bucket and window. Counts only."""

    __tablename__ = "rate_limits"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    bucket: Mapped[str] = mapped_column(String(20), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(primary_key=True)  # naive UTC
    count: Mapped[int] = mapped_column(default=0)


class GlobalLimit(Base):
    """One counter per bucket and day, across all users. Counts only."""

    __tablename__ = "global_limits"

    bucket: Mapped[str] = mapped_column(String(20), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(primary_key=True)  # naive UTC
    count: Mapped[int] = mapped_column(default=0)


class SarvamUsage(Base):
    """One row per Sarvam call. Counts only; anonymised, not deleted, with the account."""

    __tablename__ = "sarvam_usage"
    __table_args__ = (Index("ix_sarvam_usage_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(_PrimaryKey, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    product: Mapped[str] = mapped_column(String(10))  # stt|triage|chat
    model: Mapped[str] = mapped_column(String(40))
    operation: Mapped[str] = mapped_column(String(20))
    units: Mapped[int]
    unit_type: Mapped[str] = mapped_column(String(10))  # seconds|chars|tokens
    latency_ms: Mapped[int]
    status: Mapped[str] = mapped_column(String(10))  # ok|error|mock
    est_cost_minor: Mapped[int | None]
    currency: Mapped[str | None] = mapped_column(String(3))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


# Derived, admin-safe (counts only).


class UserStreak(Base):
    __tablename__ = "user_streaks"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    current: Mapped[int] = mapped_column(default=0)
    longest: Mapped[int] = mapped_column(default=0)
    level: Mapped[str] = mapped_column(String(6), default="0")
    updated_at: Mapped[datetime] = mapped_column(default=utcnow)


class DailyActivity(Base):
    __tablename__ = "daily_activity"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    date: Mapped[_Date] = mapped_column(primary_key=True)
    kept: Mapped[bool] = mapped_column(default=False)
    actions_count: Mapped[int] = mapped_column(default=0)
