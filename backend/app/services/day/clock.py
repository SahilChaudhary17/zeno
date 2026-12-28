"""Where one day ends and the next begins."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

DAY_ENDS_AT = time(4)  # until then, the evening before is still "today"


def closing_date(timezone: str, now: datetime | None = None) -> date:
    """The day an evening belongs to."""
    now = now or datetime.now(ZoneInfo(timezone))
    return (now - timedelta(hours=DAY_ENDS_AT.hour)).date()


def day_began(timezone: str, day: date) -> datetime:
    """When `day` took over from the one before, in naive UTC."""
    local = datetime.combine(day, DAY_ENDS_AT, tzinfo=ZoneInfo(timezone))
    return local.astimezone(UTC).replace(tzinfo=None)
