"""Weekday schedules: the days a habit is meant for, stored as a bit mask (Monday = bit 0)."""

from collections.abc import Iterable
from datetime import date
from typing import Literal, get_args

Weekday = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAYS: tuple[Weekday, ...] = get_args(Weekday)


def to_mask(days: Iterable[Weekday]) -> int | None:
    """None means any day: no schedule, or all seven."""
    mask = 0
    for day in days:
        mask |= 1 << DAYS.index(day)
    return None if mask in (0, 0b1111111) else mask


def from_mask(mask: int | None) -> list[Weekday]:
    """In week order. Empty means any day."""
    if mask is None:
        return []
    return [day for i, day in enumerate(DAYS) if mask & (1 << i)]


def scheduled(mask: int | None, day: date) -> bool:
    return mask is None or bool(mask & (1 << day.weekday()))
