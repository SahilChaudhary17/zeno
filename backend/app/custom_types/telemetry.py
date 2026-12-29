"""Telemetry contracts. The event union is the allow-list (§12.3)."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

_Id = Annotated[str, Field(pattern=r"^[0-9a-fA-F-]{8,36}$")]
# A route pattern, never a URL with IDs or a query.
_Route = Annotated[str, Field(max_length=40, pattern=r"^/[a-z:/-]*$")]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TouchIn(_Strict):
    """Campaign tags as they arrived. Cleaned by the server before anything is stored."""

    source: str | None = Field(default=None, max_length=200)
    medium: str | None = Field(default=None, max_length=200)
    campaign: str | None = Field(default=None, max_length=200)
    id: str | None = Field(default=None, max_length=200)
    term: str | None = Field(default=None, max_length=200)
    content: str | None = Field(default=None, max_length=200)
    referrer: str | None = Field(default=None, max_length=200)  # domain only


class _Touches(_Strict):
    first: TouchIn
    last: TouchIn


class _Event(_Strict):
    id: _Id


class _AppOpenedProps(_Strict):
    installed: bool


class _AppOpened(_Event):
    name: Literal["app_opened"]
    props: _AppOpenedProps


class _PageViewedProps(_Strict):
    page: _Route


class _PageViewed(_Event):
    name: Literal["page_viewed"]
    props: _PageViewedProps


ClientEvent = Annotated[_AppOpened | _PageViewed, Field(discriminator="name")]
_EVENT: TypeAdapter[ClientEvent] = TypeAdapter(ClientEvent)


def parse_event(raw: dict[str, Any]) -> ClientEvent | None:
    """None for anything off the list or carrying extra properties."""
    try:
        return _EVENT.validate_python(raw)
    except ValidationError:
        return None


class EventBatch(_Strict):
    session_id: _Id
    platform: Literal["web", "pwa-android", "pwa-ios", "pwa-desktop"] = "web"
    app_version: str | None = Field(default=None, max_length=20)
    events: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    touches: _Touches | None = None


class ErrorReport(_Strict):
    message: str = Field(min_length=1, max_length=500)
    route: _Route
    app_version: str | None = Field(default=None, max_length=20)
