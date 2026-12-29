"""Google Calendar import API contracts. Mirrored in frontend/src/shared/types/api.ts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_serializer


class CalendarOut(BaseModel):
    id: int
    name: str
    address: str  # Google's calendar ID, to tell apart two calendars with the same name
    color: str | None
    primary: bool
    selected: bool


class CalendarStatusOut(BaseModel):
    available: bool  # the server is set up for it
    connected: bool
    email: str | None = None
    status: Literal["active", "reconnect"] | None = None
    last_synced_at: datetime | None = None  # UTC
    failed: bool = False  # the last sync didn't finish
    auto_categorise: bool = False  # Sarvam sorts new imports into categories
    calendars: list[CalendarOut] = []

    @field_serializer("last_synced_at")
    def _utc(self, value: datetime | None) -> str | None:
        return value.strftime("%Y-%m-%dT%H:%M:%SZ") if value else None


class SyncOut(BaseModel):
    added: int = 0
    updated: int = 0
    removed: int = 0
    # Why nothing was fetched: not connected, needs reconnecting, synced moments ago, or a sync
    # is already running.
    skipped: Literal["not_connected", "reconnect", "recent", "running"] | None = None


class SyncRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    force: bool = False  # "Sync now": skip the 5-minute wait


class CalendarSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    auto_categorise: bool


class CalendarSelect(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected: bool


class DisconnectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    remove_events: bool  # remove imported events, except ones edited in Zeno
