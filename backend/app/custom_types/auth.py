"""Auth API contracts. Mirrored in frontend/src/shared/types/api.ts."""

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


@lru_cache
def _timezones() -> frozenset[str]:
    return frozenset(available_timezones())


def _supported_country(value: str) -> str:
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


class SignupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    password: str = Field(min_length=8, max_length=128)
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] = Field(
        max_length=80
    )
    country: Annotated[str, AfterValidator(_supported_country)]
    timezone: Annotated[str, AfterValidator(known_timezone)]
    accept_terms: Literal[True]
    age_confirmed: Literal[True]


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


GoogleIntent = Literal["signin", "link", "reauth", "calendar"]


class GooglePendingOut(BaseModel):
    """The step a Google sign-in is waiting on: the password of the account with this email,
    or the rest of a new account."""

    kind: Literal["link", "signup"]
    email: str
    name: str | None


class GoogleLinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1, max_length=128)


class GoogleSignupRequest(BaseModel):
    """A new account from Google: the email comes from Google, never from this request."""

    model_config = ConfigDict(extra="forbid")

    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] = Field(
        max_length=80
    )
    country: Annotated[str, AfterValidator(_supported_country)]
    timezone: Annotated[str, AfterValidator(known_timezone)]
    accept_terms: Literal[True]
    age_confirmed: Literal[True]


class GoogleUnlinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1, max_length=128)


class SignInMethodsOut(BaseModel):
    password: bool
    google_email: str | None  # the linked Google account, or None
    google_available: bool  # the server is set up for Google
