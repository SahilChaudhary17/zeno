"""Account tables (AGENTS.md §8.4). All datetimes are naive UTC."""

from datetime import UTC, date, datetime, time
from typing import Any

from sqlalchemy import JSON, BigInteger, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.orm.base import Base

# SQLite (tests) only autoincrements INTEGER primary keys.
_PrimaryKey = BigInteger().with_variant(Integer, "sqlite")


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(_PrimaryKey, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="user")
    display_name: Mapped[str] = mapped_column(String(80))
    country: Mapped[str] = mapped_column(String(2))
    timezone: Mapped[str] = mapped_column(String(64))
    locale: Mapped[str] = mapped_column(String(35))
    currency: Mapped[str] = mapped_column(String(3))
    telemetry_consent: Mapped[bool] = mapped_column(default=False)
    terms_accepted_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    last_active_at: Mapped[datetime] = mapped_column(default=utcnow)
    onboarded_at: Mapped[datetime | None]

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
    completed_at: Mapped[datetime | None]
    deleted_at: Mapped[datetime | None]


class Habit(_Owned, Base):
    __tablename__ = "habits"
    __table_args__ = (Index("ix_habits_user_id", "user_id"),)

    name: Mapped[str] = mapped_column(String(40))
    target_per_week: Mapped[int]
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


class Event(_Owned, Base):
    __tablename__ = "events"
    __table_args__ = (_by_user_date("events"),)

    date: Mapped[date]
    title: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(10))
    deleted_at: Mapped[datetime | None]


class Note(_Owned, Base):
    __tablename__ = "notes"
    __table_args__ = (Index("ix_notes_user_id_created_at", "user_id", "created_at"),)

    text: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    deleted_at: Mapped[datetime | None]
