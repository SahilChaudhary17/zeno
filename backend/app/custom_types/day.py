"""DaySnapshot, read by Home. Mirrored in frontend/src/shared/types/api.ts."""

from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_serializer

Mood = Literal["rough", "low", "okay", "good"]


class _Row(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BlockOut(_Row):
    id: int
    date: date
    start: time
    end: time
    title: str
    kind: Literal["focus", "habit", "free", "event"]

    @field_serializer("start", "end")
    def _hh_mm(self, value: time) -> str:
        return value.strftime("%H:%M")


class TaskOut(_Row):
    id: int
    date: date
    title: str
    top_three: bool
    done: bool
    estimate_minutes: int | None = None
    category: str | None = None


class HabitOut(_Row):
    id: int
    name: str
    target_per_week: int
    done_dates: list[date]  # within the Monday-Sunday week of the snapshot
    streak: int = 0  # consecutive ticked days ending today or yesterday


class BookOut(_Row):
    id: int
    title: str
    total_pages: int
    current_page: int


class BillOut(_Row):
    id: int
    name: str
    amount_minor: int
    currency: str
    due_date: date


class EventOut(_Row):
    id: int
    date: date
    title: str
    kind: Literal["trip", "birthday", "other"]


class NoteOut(_Row):
    id: int
    text: str
    created_at: datetime  # UTC

    @field_serializer("created_at")
    def _utc(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")


class Progress(BaseModel):
    value: int
    target: int


class MoneyOut(BaseModel):
    currency: str
    budget_minor: int | None
    spent_minor: int


class FocusOut(BaseModel):
    minutes: int
    sessions: int


class GratitudeOut(_Row):
    id: int
    text: str


class StreakOut(BaseModel):
    current: int
    longest: int


class HistoryDay(BaseModel):
    date: date
    focus_minutes: int
    mood: Mood | None


class DaySnapshot(BaseModel):
    date: date
    blocks: list[BlockOut]
    tomorrow: list[BlockOut]
    tasks: list[TaskOut]
    overdue_tasks: list[TaskOut]
    habits: list[HabitOut]
    water: Progress
    steps: Progress
    focus: FocusOut
    book: BookOut | None
    money: MoneyOut
    bills: list[BillOut]  # unpaid, soonest first
    events: list[EventOut]  # from the snapshot date on, soonest first
    notes: list[NoteOut]  # newest first
    mood: Mood | None
    gratitude: list[GratitudeOut]
    closed: bool
    score: int  # 0-100, §7.3
    streak: StreakOut
    history: list[HistoryDay]  # the last 7 days and the rest of this week
