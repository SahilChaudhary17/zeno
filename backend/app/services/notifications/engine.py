"""What is due, and when the next thing will be.

Nothing runs on a timer here. `refresh` is called when a client asks, records whatever has come
due since, and says when the next moment is, so the caller can sleep until then. It is safe to
call twice: each thing and moment has one `dedupe_key`.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import get_args
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.notifications import NotificationKind
from app.custom_types.onboarding import DEFAULT_WATER_GLASSES
from app.orm import auth_queries
from app.orm import day_queries as queries
from app.orm.models import (
    Bill,
    Block,
    DailyActivity,
    Notification,
    Reminder,
    User,
    UserSettings,
)
from app.orm.upsert import insert_if_missing
from app.services.day import focus_timer
from app.services.day.clock import DAY_ENDS_AT
from app.services.streaks.service import current_streak
from app.services.tools.context import now_utc

KINDS: tuple[NotificationKind, ...] = get_args(NotificationKind)
LATE_REMINDERS = timedelta(days=7)  # older ones are no use any more
BLOCK_LEAD = timedelta(minutes=10)
# (time of day, share of the water target that should be drunk by then)
WATER_SLOTS = ((time(11), 0.25), (time(15), 0.5), (time(18), 0.75))
STREAK_AT = time(20)


@dataclass(frozen=True)
class Candidate:
    kind: NotificationKind
    key: str
    due: datetime  # naive UTC
    expires: datetime
    title: str
    body: str
    link: str = "/"


class _Clock:
    """The user's wall clock. `zoneinfo` settles daylight saving."""

    def __init__(self, timezone: str, settings: UserSettings) -> None:
        self.zone = ZoneInfo(timezone)
        self.start, self.end = settings.quiet_start, settings.quiet_end

    def utc(self, day: date, at: time) -> datetime:
        local = datetime.combine(day, at, tzinfo=self.zone)
        return local.astimezone(UTC).replace(tzinfo=None)

    def local(self, moment: datetime) -> datetime:
        return moment.replace(tzinfo=UTC).astimezone(self.zone)

    def quiet(self, moment: datetime) -> bool:
        at = self.local(moment).time()
        if self.start <= self.end:
            return self.start <= at < self.end
        return at >= self.start or at < self.end

    def after_quiet(self, day: date, at: time) -> datetime:
        """`at` on that day, or the end of quiet hours if `at` falls inside them."""
        moment = self.utc(day, at)
        if not self.quiet(moment):
            return moment
        ended = self.utc(day, self.end)
        return ended if ended >= moment else self.utc(day + timedelta(days=1), self.end)


async def _reminders(db: AsyncSession, user_id: int, now: datetime) -> list[Candidate]:
    rows = await db.scalars(
        select(Reminder).where(
            Reminder.user_id == user_id,
            Reminder.deleted_at.is_(None),
            Reminder.fired_at.is_(None),
            Reminder.at >= now - LATE_REMINDERS,
        )
    )
    # A moved reminder has a new time, so a new key, so it fires again.
    return [
        Candidate(
            "reminder",
            f"reminder:{r.id}:{r.at:%Y%m%d%H%M}",
            r.at,
            r.at + LATE_REMINDERS,
            "Reminder",
            r.text,
        )
        for r in rows
    ]


async def _nudges(
    db: AsyncSession, user: User, settings: UserSettings, clock: _Clock, now: datetime
) -> list[Candidate]:
    """Everything Zeno itself would say around now. Quiet hours hold these back, except the
    close-the-day time, which the user chose."""
    uid = user.id
    today = clock.local(now).date()
    days = [today - timedelta(days=1), today, today + timedelta(days=1)]
    found: list[Candidate] = []

    blocks = await db.scalars(
        select(Block).where(Block.user_id == uid, Block.date.in_(days), Block.deleted_at.is_(None))
    )
    for block in blocks:
        start = clock.utc(block.date, block.start)
        due = start - BLOCK_LEAD
        if not clock.quiet(due):
            found.append(
                Candidate(
                    "block",
                    f"block:{block.id}:{block.date}:{block.start:%H%M}",
                    due,
                    start,
                    "Coming up",
                    f"{block.title} at {block.start:%H:%M}",
                )
            )

    bills = await db.scalars(
        select(Bill).where(
            Bill.user_id == uid,
            Bill.due_date.in_(days),
            Bill.paid_at.is_(None),
            Bill.deleted_at.is_(None),
        )
    )
    for bill in bills:
        due = clock.after_quiet(bill.due_date, time(0))
        ends = clock.utc(bill.due_date + timedelta(days=1), time(0))
        found.append(
            Candidate(
                "bill",
                f"bill:{bill.id}:{bill.due_date}",
                due,
                ends,
                "Bill due today",
                bill.name,
                "/wallet",
            )
        )

    target = settings.targets_json.get("water_glasses") or DEFAULT_WATER_GLASSES
    for day in days:
        closed = await queries.day_closed(db, uid, day)
        if not closed:
            at = settings.close_day_time
            # A close time after midnight belongs to the day that is ending.
            on = day + timedelta(days=1) if at < DAY_ENDS_AT else day
            found.append(
                Candidate(
                    "close_day",
                    f"close:{day}",
                    clock.utc(on, at),
                    clock.utc(day + timedelta(days=1), DAY_ENDS_AT),
                    "Ready to close the day?",
                    "Three quick questions and your postcard.",
                    "/?close=1",
                )
            )

        drunk = await queries.water_glasses(db, uid, day)
        for slot, share in WATER_SLOTS:
            due = clock.utc(day, slot)
            if drunk < target * share and not clock.quiet(due):
                found.append(
                    Candidate(
                        "water",
                        f"water:{day}:{slot:%H}",
                        due,
                        due + timedelta(hours=1),
                        "Time for some water",
                        f"{drunk} of {target} glasses so far.",
                    )
                )

        due = clock.utc(day, STREAK_AT)
        kept = await db.scalar(
            select(DailyActivity.kept).where(
                DailyActivity.user_id == uid, DailyActivity.date == day
            )
        )
        if not kept and not closed and not clock.quiet(due):
            streak = await current_streak(db, uid, day - timedelta(days=1))
            if streak:
                found.append(
                    Candidate(
                        "streak",
                        f"streak:{day}",
                        due,
                        clock.after_quiet(day, clock.start),
                        "Your streak is at risk",
                        f"Close the day to keep your {streak}-day streak.",
                        "/?close=1",
                    )
                )
    return found


def enabled(settings: UserSettings) -> dict[NotificationKind, bool]:
    return {kind: settings.notification_prefs_json.get(kind, True) for kind in KINDS}


async def refresh(db: AsyncSession, user: User, now: datetime | None = None) -> datetime | None:
    """Record what has come due and commit. Returns the next moment something will."""
    if not user.onboarded:
        return None
    now = now or now_utc()
    # A focus timer that has run out is logged and announced at once, quiet hours or not: the
    # user started it. Its end is the next moment to look, whatever the toggle says.
    await focus_timer.settle(db, user, now)
    timer = await focus_timer.current(db, user.id)
    settings = await auth_queries.get_settings_row(db, user.id)
    wanted = enabled(settings)
    clock = _Clock(user.timezone, settings)
    candidates = await _reminders(db, user.id, now)
    candidates += await _nudges(db, user, settings, clock, now)

    upcoming: list[datetime] = [timer.ends_at] if timer and timer.ends_at else []
    for item in candidates:
        if not wanted[item.kind]:
            continue
        if item.due > now:
            upcoming.append(item.due)
        elif now < item.expires:
            body = item.body
            if item.kind == "reminder" and now - item.due >= timedelta(minutes=5):
                body = f"{body} (was due at {clock.local(item.due):%H:%M})"
            await insert_if_missing(
                db,
                Notification,
                user_id=user.id,
                kind=item.kind,
                title=item.title,
                body=body[:200],
                link=item.link,
                dedupe_key=item.key,
                due_at=item.due,
                created_at=now,
            )
    if wanted["reminder"]:
        fired = await db.scalars(
            select(Reminder).where(
                Reminder.user_id == user.id, Reminder.fired_at.is_(None), Reminder.at <= now
            )
        )
        for reminder in fired:
            reminder.fired_at = now
    await db.commit()
    # With nothing on today or tomorrow, look again after midnight: nudges are planned by day.
    tomorrow = clock.utc(clock.local(now).date() + timedelta(days=1), time(0, 1))
    return min([*upcoming, tomorrow])
