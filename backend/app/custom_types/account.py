"""Settings and privacy requests. Mirrored in frontend/src/shared/types/api.ts."""

from datetime import time
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.custom_types.auth import known_timezone
from app.custom_types.notifications import NotificationKind
from app.custom_types.tools import MAX_COUNT, MAX_MONEY

_Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
_Amount = Annotated[int, Field(ge=1, le=MAX_MONEY)]
Lifestyle = Literal["yoga", "athlete", "garden", "student", "travel"]


class SettingsUpdate(BaseModel):
    """Only the fields sent are changed. A null budget or goal clears it."""

    model_config = ConfigDict(extra="forbid")

    display_name: _Name | None = None
    # An empty string clears it.
    nickname: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] | None = None
    timezone: Annotated[str, AfterValidator(known_timezone)] | None = None
    telemetry_consent: bool | None = None
    wake_word_enabled: bool | None = None
    water_glasses: Annotated[int, Field(ge=1, le=MAX_COUNT)] | None = None
    steps: Annotated[int, Field(ge=0, le=MAX_COUNT)] | None = None
    daily_budget_minor: _Amount | None = None
    monthly_budget_minor: _Amount | None = None
    books_per_year: Annotated[int, Field(ge=1, le=365)] | None = None
    day_start: time | None = None
    day_end: time | None = None
    close_day_time: time | None = None
    quiet_start: time | None = None
    quiet_end: time | None = None
    lifestyle: Lifestyle | None = None
    notification_prefs: dict[NotificationKind, bool] | None = None  # merged into what is stored


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # None only when the account has no password yet (made with Google): setting the first one
    # needs a fresh Google confirmation instead.
    current_password: str | None = Field(default=None, min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AccountDelete(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1, max_length=128)
