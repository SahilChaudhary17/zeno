"""One Google Calendar event as the Zeno events it becomes. Pure: no I/O.

Only the title, the day and the times are kept. Times are the user's local clock. An all-day
event has no times and appears on each of its days (up to MAX_DAYS). A timed event appears on
its start day, shown until 23:59 if it runs past midnight. Declined, cancelled and
working-location entries are not imported.
"""

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

MAX_DAYS = 14
UNTITLED = "Busy"  # what Google shows for an event whose details aren't shared
TITLE_LENGTH = 80
_END_OF_DAY = time(23, 59)
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class Imported:
    external_id: str
    date: date
    title: str
    kind: str  # "birthday" for Google's birthday events, else "other"
    start: time | None
    end: time | None


def _declined(item: dict[str, Any]) -> bool:
    attendees = item.get("attendees") or []
    return any(
        isinstance(a, dict) and a.get("self") is True and a.get("responseStatus") == "declined"
        for a in attendees
    )


def _title(item: dict[str, Any]) -> str:
    title = _SPACES.sub(" ", str(item.get("summary") or "")).strip()
    return title[:TITLE_LENGTH].rstrip() or UNTITLED


def _local(moment: datetime, tz: ZoneInfo) -> datetime:
    """On the user's clock. Google always sends an offset; one without is taken as theirs."""
    return moment.replace(tzinfo=tz) if moment.tzinfo is None else moment.astimezone(tz)


def _clock(moment: datetime) -> time:
    return moment.time().replace(second=0, microsecond=0, tzinfo=None)


def to_imports(item: dict[str, Any], tz: ZoneInfo, first: date, last: date) -> list[Imported]:
    """The Zeno events for this Google event that fall on days `first` to `last`."""
    external_id = item.get("id")
    if not isinstance(external_id, str) or not external_id or len(external_id) > 1024:
        return []
    if item.get("status") == "cancelled" or item.get("eventType") == "workingLocation":
        return []
    if _declined(item):
        return []
    title = _title(item)
    kind = "birthday" if item.get("eventType") == "birthday" else "other"
    starts, ends = item.get("start") or {}, item.get("end") or {}
    if not isinstance(starts, dict) or not isinstance(ends, dict):
        return []
    # A malformed entry is skipped, not fatal to the sync.
    if "date" in starts:  # all day; Google's end date is the day after
        try:
            first_day = date.fromisoformat(str(starts["date"]))
            after = date.fromisoformat(str(ends.get("date") or starts["date"]))
        except (TypeError, ValueError):
            return []
        span = min(max((after - first_day).days, 1), MAX_DAYS)
        days = [first_day + timedelta(days=i) for i in range(span)]
        return [
            Imported(external_id, d, title, kind, None, None) for d in days if first <= d <= last
        ]
    if "dateTime" not in starts:
        return []
    try:
        begin = _local(datetime.fromisoformat(str(starts["dateTime"])), tz)
        finish = _local(datetime.fromisoformat(str(ends.get("dateTime") or starts["dateTime"])), tz)
    except (TypeError, ValueError):
        return []
    day = begin.date()
    if not first <= day <= last:
        return []
    start = _clock(begin)
    end: time | None = _END_OF_DAY if finish.date() > day else _clock(finish)
    if end is not None and end <= start:
        end = None
    return [Imported(external_id, day, title, kind, start, end)]
