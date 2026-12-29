"""The focus timer: one per user, kept here so the companion, the app and every tab see it.

It is stored as the user's `focus_timer` pref:
  {}                                                       no timer
  {"id", "date", "minutes", "ends_at"}                     running; `ends_at` is naive UTC
  {"id", "date", "minutes", "left"}                        paused, `left` seconds to go

Nothing runs when it ends. `settle` is called whenever the timer is looked at (the day, the
notification inbox, the companion's snapshot, a timer tool): a timer past its end is then logged
as a focus session and announced, once.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.day import FocusTimerOut
from app.orm import auth_queries
from app.orm.models import FocusSession, Notification, Pref, User
from app.orm.upsert import insert_if_missing

KEY = "focus_timer"
MAX_MINUTES = 240
MIN_LOGGED = 5  # shorter sessions aren't logged, as with `focus.log`
DAILY_CAP = 960  # the most focus a day holds, as with `focus.log`


@dataclass(frozen=True)
class Timer:
    id: str
    date: date
    minutes: int  # the whole length
    ends_at: datetime | None  # running
    left: int | None  # paused, in seconds

    @property
    def running(self) -> bool:
        return self.ends_at is not None

    def left_at(self, now: datetime) -> int:
        """Seconds still to go."""
        if self.ends_at is not None:
            return max(0, int((self.ends_at - now).total_seconds()))
        return self.left or 0

    def elapsed_at(self, now: datetime) -> int:
        return self.minutes * 60 - self.left_at(now)

    def as_json(self) -> dict[str, Any]:
        value: dict[str, Any] = {
            "id": self.id,
            "date": self.date.isoformat(),
            "minutes": self.minutes,
        }
        if self.ends_at is not None:
            value["ends_at"] = self.ends_at.isoformat()
        else:
            value["left"] = self.left
        return value


def read(value: dict[str, Any] | None) -> Timer | None:
    if not value or "minutes" not in value:
        return None
    ends = value.get("ends_at")
    return Timer(
        id=str(value["id"]),
        date=date.fromisoformat(value["date"]),
        minutes=int(value["minutes"]),
        ends_at=datetime.fromisoformat(ends) if ends else None,
        left=None if ends else int(value.get("left") or 0),
    )


def started(day: date, minutes: int, now: datetime) -> Timer:
    return Timer(now.isoformat(), day, minutes, now + timedelta(minutes=minutes), None)


async def pref_row(db: AsyncSession, user_id: int, *, lock: bool = False) -> Pref | None:
    query = select(Pref).where(Pref.user_id == user_id, Pref.key == KEY)
    return await db.scalar(query.with_for_update() if lock else query)


async def current(db: AsyncSession, user_id: int) -> Timer | None:
    row = await pref_row(db, user_id)
    return read(row.value_json) if row else None


async def focused_on(db: AsyncSession, user_id: int, day: date) -> int:
    total = await db.scalar(
        select(func.coalesce(func.sum(FocusSession.minutes), 0)).where(
            FocusSession.user_id == user_id, FocusSession.date == day
        )
    )
    return int(total or 0)


async def settle(db: AsyncSession, user: User, now: datetime) -> bool:
    """Finish a timer whose time is up: log it, clear it and say so. Flushes; the caller commits.
    Returns whether one was finished."""
    timer = await current(db, user.id)
    if timer is None or timer.ends_at is None or timer.ends_at > now:
        return False
    # Two requests may look at once (the day and the inbox): only one may log it.
    row = await pref_row(db, user.id, lock=True)
    timer = read(row.value_json) if row else None
    if row is None or timer is None or timer.ends_at is None or timer.ends_at > now:
        return False
    row.value_json = {}
    logged = timer.minutes >= MIN_LOGGED and (
        await focused_on(db, user.id, timer.date) + timer.minutes <= DAILY_CAP
    )
    if logged:
        db.add(FocusSession(user_id=user.id, date=timer.date, minutes=timer.minutes))
    settings = await auth_queries.get_settings_row(db, user.id)
    if settings.notification_prefs_json.get("focus", True):
        body = f"{timer.minutes} min of focus" + (", saved to your day." if logged else ".")
        await insert_if_missing(
            db,
            Notification,
            user_id=user.id,
            kind="focus",
            title="Focus session done",
            body=body,
            link="/",
            dedupe_key=f"focus:{timer.id}"[:80],
            due_at=timer.ends_at,
            created_at=now,
        )
    await db.flush()
    return True


def _utc(moment: datetime) -> str:
    return f"{moment.replace(tzinfo=None).isoformat(timespec='seconds')}Z"


def out(timer: Timer | None, now: datetime) -> FocusTimerOut | None:
    if timer is None:
        return None
    return FocusTimerOut(
        id=timer.id,
        date=timer.date,
        minutes=timer.minutes,
        running=timer.running,
        left_seconds=timer.left_at(now),
        ends_at=_utc(timer.ends_at) if timer.ends_at else None,
    )


def for_model(timer: Timer | None, now: datetime, zone: Any) -> dict[str, Any] | None:
    """The timer as the companion's snapshot shows it."""
    if timer is None:
        return None
    left = timer.left_at(now)
    value: dict[str, Any] = {
        "state": "running" if timer.running else "paused",
        "minutes": timer.minutes,
        "minutes_left": -(-left // 60),
        "minutes_done": timer.elapsed_at(now) // 60,
    }
    if timer.ends_at is not None:
        value["ends"] = timer.ends_at.replace(tzinfo=UTC).astimezone(zone).strftime("%H:%M")
    return value
