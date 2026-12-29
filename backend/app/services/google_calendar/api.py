"""The only code that calls the Google Calendar API, read-only. Asks only for the fields Zeno
uses, so descriptions, locations and attendee lists never reach us. Never logs tokens."""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from urllib.parse import quote

import httpx

from app.configs.settings import get_settings
from app.services.auth import google

log = logging.getLogger("zeno.google")

MAX_PAGES = 10  # 2,500 events per calendar per sync is plenty for a 97-day window
_PAGE_SIZE = 250
_EVENT_FIELDS = (
    "nextPageToken,items(id,status,summary,eventType,start,end,attendees(self,responseStatus))"
)
_CALENDAR_FIELDS = "nextPageToken,items(id,summary,summaryOverride,primary,backgroundColor)"


@dataclass(frozen=True)
class RemoteCalendar:
    calendar_id: str
    name: str
    color: str | None
    primary: bool


async def _pages(access_token: str, url: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    headers = {"Authorization": f"Bearer {access_token}"}
    page_token: str | None = None
    for _ in range(MAX_PAGES):
        query = params | ({"pageToken": page_token} if page_token else {})
        try:
            async with google._http() as http:
                res = await http.get(url, params=query, headers=headers)
        except httpx.HTTPError as exc:
            raise google.GoogleError("calendar API unreachable") from exc
        if res.status_code in (401, 403):
            log.warning("google calendar refused: status %s", res.status_code)
            raise google.GrantRevokedError("calendar access refused")
        if res.status_code != 200:
            log.warning("google calendar failed: status %s", res.status_code)
            raise google.GoogleError("calendar API failed")
        try:
            body = res.json()
            items.extend(i for i in body.get("items", []) if isinstance(i, dict))
        except (ValueError, AttributeError) as exc:
            raise google.GoogleError("calendar API sent something else") from exc
        page_token = body.get("nextPageToken")
        if not page_token:
            break
    return items


async def calendars(access_token: str) -> list[RemoteCalendar]:
    url = f"{get_settings().google_calendar_api}/users/me/calendarList"
    items = await _pages(access_token, url, {"fields": _CALENDAR_FIELDS, "maxResults": 250})
    found = []
    for item in items:
        if not isinstance(item.get("id"), str):
            continue
        name = item.get("summaryOverride") or item.get("summary") or item["id"]
        found.append(
            RemoteCalendar(
                calendar_id=item["id"][:255],
                name=str(name)[:120],
                color=str(item["backgroundColor"])[:9] if item.get("backgroundColor") else None,
                primary=item.get("primary") is True,
            )
        )
    return found


async def events(
    access_token: str, calendar_id: str, time_min: datetime, time_max: datetime
) -> list[dict[str, Any]]:
    """Every event between the two times (aware), recurring ones as separate occurrences."""
    url = f"{get_settings().google_calendar_api}/calendars/{quote(calendar_id, safe='')}/events"
    params = {
        "singleEvents": "true",
        "orderBy": "startTime",
        "timeMin": time_min.isoformat(),
        "timeMax": time_max.isoformat(),
        "maxResults": _PAGE_SIZE,
        "fields": _EVENT_FIELDS,
    }
    return await _pages(access_token, url, params)
