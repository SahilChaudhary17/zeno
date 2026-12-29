"""Auth API contracts. Mirrored in frontend/src/shared/types/api.ts."""

import re
from datetime import time
from functools import lru_cache
from typing import Annotated, Any, Literal
from zoneinfo import available_timezones

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
)

from app.configs.countries import COUNTRIES
from app.custom_types.telemetry import TouchIn


@lru_cache
def _timezones() -> frozenset[str]:
    return frozenset(available_timezones())


def supported_country(value: str) -> str:
    if value not in COUNTRIES:
        raise ValueError("country is not supported")
    return value


def known_timezone(value: str) -> str:
    if value not in _timezones():
        raise ValueError("unknown timezone")
    return value


Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]


# Mirrored in frontend/src/shared/lib/password.ts, which shows each one as it is typed.
_PASSWORD_NEEDS = (
    (r"[a-z]", "a lowercase letter"),
    (r"[A-Z]", "an uppercase letter"),
    (r"[0-9]", "a number"),
    (r"[^A-Za-z0-9]", "a symbol"),
)


def strong_password(value: str) -> str:
    """For a password being chosen. Signing in never checks this: older passwords still work."""
    missing = [name for pattern, name in _PASSWORD_NEEDS if not re.search(pattern, value)]
    if missing:
        raise ValueError(f"password needs {', '.join(missing)}")
    return value


NewPassword = Annotated[
    str, StringConstraints(min_length=8, max_length=128), AfterValidator(strong_password)
]


class SignupRequest(BaseModel):
    """Only what an account needs. Name and country are asked in onboarding."""

    model_config = ConfigDict(extra="forbid")

    email: Email
    password: NewPassword
    display_name: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None
    ) = None
    country: Annotated[str, AfterValidator(supported_country)] | None = None
    timezone: Annotated[str, AfterValidator(known_timezone)] | None = None
    accept_terms: Literal[True]
    age_confirmed: Literal[True]
    analytics_consent: bool = False  # the answer given to the banner
    attribution: TouchIn | None = None


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: Literal["user", "admin"]
    display_name: str
    nickname: str | None
    country: str
    timezone: str
    locale: str
    currency: str
    telemetry_consent: bool
    onboarded: bool
    demo: bool  # the shared demo account


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    wake_word_enabled: bool
    spoken_replies: bool
    voice: str | None
    reply_language: str
    close_day_time: time
    quiet_start: time
    quiet_end: time
    notification_prefs_json: dict[str, Any]
    targets_json: dict[str, Any]

    @field_serializer("close_day_time", "quiet_start", "quiet_end")
    def _hh_mm(self, value: time) -> str:
        return value.strftime("%H:%M")


class MeResponse(BaseModel):
    user: UserOut
    settings: SettingsOut


class CountryOut(BaseModel):
    code: str
    currency: str
