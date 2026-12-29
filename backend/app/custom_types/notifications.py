"""Notifications. Mirrored in frontend/src/shared/types/api.ts."""

from typing import Literal

from pydantic import BaseModel

NotificationKind = Literal["reminder", "block", "close_day", "bill", "water", "streak", "focus"]


class NotificationOut(BaseModel):
    id: int
    kind: NotificationKind
    title: str
    body: str
    link: str
    due_at: str  # UTC
    read: bool


class NotificationList(BaseModel):
    items: list[NotificationOut]  # newest first
    unread: int
    next_at: str | None  # when the client should ask again (UTC)
    prefs: dict[NotificationKind, bool]
