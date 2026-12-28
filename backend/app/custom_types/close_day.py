"""Close the day. Mirrored in frontend/src/shared/types/api.ts."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.custom_types.companion import RequestId
from app.custom_types.day import TaskOut
from app.custom_types.tools import CompanionResponse

Step = Literal["leftovers", "grateful", "day", "tomorrow"]


class CloseDayStart(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: RequestId


class CloseDayAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: RequestId
    date: date
    step: Step
    # What the user said or typed. Nothing means the step is skipped.
    text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=12_000)] | None = None


class CloseDayReply(BaseModel):
    response: CompanionResponse
    date: date
    step: Step | Literal["done"]
    leftovers: list[TaskOut]  # still open on `date`


class Postcard(BaseModel):
    date: date
    closed: bool
    tasks_done: int
    tasks_total: int
    habits_done: int
    habits_total: int
    focus_minutes: int
    blocks: int
    water: int
    water_target: int
    steps: int
    pages_read: int
    spent_minor: int
    currency: str
    gratitude: list[str]
    score: int
    streak: int
