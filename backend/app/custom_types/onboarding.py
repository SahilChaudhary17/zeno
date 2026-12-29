"""Onboarding contract. Mirrored in frontend/src/shared/types/api.ts."""

from datetime import time
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.custom_types.auth import known_timezone, supported_country
from app.custom_types.tools import MAX_COUNT, MAX_MONEY

DEFAULT_WATER_GLASSES = 8
DEFAULT_STEPS = 8000

_Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
_Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class BookIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: _Title
    total_pages: int = Field(ge=1, le=MAX_COUNT)
    current_page: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _page_within_book(self) -> Self:
        if self.current_page > self.total_pages:
            raise ValueError("current_page is past the end of the book")
        return self


class OnboardingRequest(BaseModel):
    """Step 1 (name, timezone) is required; a skipped step omits its fields."""

    model_config = ConfigDict(extra="forbid")

    display_name: _Name
    country: Annotated[str, AfterValidator(supported_country)] | None = None  # None: kept
    timezone: Annotated[str, AfterValidator(known_timezone)]
    water_glasses: int = Field(default=DEFAULT_WATER_GLASSES, ge=1, le=MAX_COUNT)
    steps: int = Field(default=DEFAULT_STEPS, ge=0, le=MAX_COUNT)
    daily_budget_minor: int | None = Field(default=None, ge=1, le=MAX_MONEY)
    book: BookIn | None = None
    close_day_time: time = time(21, 0)
    quiet_start: time = time(22, 0)
    quiet_end: time = time(7, 0)
    wake_word_enabled: bool = False
    telemetry_consent: bool = False
