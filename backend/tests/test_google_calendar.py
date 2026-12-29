"""Google Calendar import, one way, end to end against a stand-in Google: connecting, what is
imported, keeping in step, Zeno's edits winning, choosing calendars and disconnecting."""

import json
import secrets
import uuid
from datetime import date, datetime, time, timedelta
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse
from zoneinfo import ZoneInfo

import httpx
import pytest
from conftest import Sessions
from cryptography.fernet import Fernet
from httpx import AsyncClient
from sqlalchemy import select, update
from test_google_auth import CLIENT_ID, ORIGIN, FakeGoogle, callback, start
from test_tools import TODAY, TZ, day, onboard, run, undo

from app.configs.settings import get_settings
from app.orm.models import Event, GoogleConnection, SarvamUsage, utcnow
from app.services.auth import google
from app.services.google_calendar import mapping
from app.services.sarvam import client as sarvam

CALENDAR_API = "https://calendar.test/calendar/v3"
LOCAL = ZoneInfo(TZ)
WINDOW = (TODAY - timedelta(days=7), TODAY + timedelta(days=90))


def at(day: date, hour: int, minute: int = 0, tz: ZoneInfo = LOCAL) -> dict[str, str]:
    return {"dateTime": datetime.combine(day, time(hour, minute), tz).isoformat()}


def meeting(event_id: str, title: str, day: date = TODAY, start: int = 9, end: int = 10) -> dict:
    return {
        "id": event_id,
        "status": "confirmed",
        "summary": title,
        "start": at(day, start),
        "end": at(day, end),
    }


class FakeCalendarGoogle(FakeGoogle):
    """Adds offline grants, refreshing, revoking and the Calendar API."""

    def __init__(self) -> None:
        super().__init__()
        self.calendars = [
            {
                "id": "primary-id",
                "summary": "sam@gmail.com",
                "primary": True,
                "backgroundColor": "#4285f4",
            },
            {"id": "holidays@group", "summary": "Holidays", "backgroundColor": "#0b8043"},
        ]
        self.events: dict[str, list[dict[str, Any]]] = {"primary-id": [], "holidays@group": []}
        self.refresh_tokens: set[str] = set()
        self.revoked: list[str] = []
        self.granted_scope: str | None = None  # None: everything asked for
        self.calendar_status = 200
        self.page_size = 2
        self.event_queries: list[dict[str, str]] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.startswith("/calendar/v3"):
            return self._calendar(request)
        if path.endswith("/revoke"):
            self.revoked.append(parse_qs(request.content.decode())["token"][0])
            return httpx.Response(200)
        form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        if form.get("grant_type") == "refresh_token":
            if (
                form["refresh_token"] not in self.refresh_tokens
                or form["refresh_token"] in self.revoked
            ):
                return httpx.Response(400, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"access_token": "access-" + form["refresh_token"]})
        scope = self._asked_scope(form.get("code", ""))
        res = super().handle(request)
        if res.status_code != 200 or scope is None or "calendar" not in scope:
            return res
        refresh = "refresh-" + secrets.token_urlsafe(8)
        self.refresh_tokens.add(refresh)
        body = json.loads(res.content) | {
            "refresh_token": refresh,
            "scope": self.granted_scope if self.granted_scope is not None else scope,
        }
        return httpx.Response(200, json=body)

    def _asked_scope(self, code: str) -> str | None:
        found = self.codes.get(code)
        return found[0].get("scope") if found else None

    def _calendar(self, request: httpx.Request) -> httpx.Response:
        token = request.headers.get("authorization", "").removeprefix("Bearer access-")
        if token not in self.refresh_tokens or token in self.revoked:
            return httpx.Response(401)
        if self.calendar_status != 200:
            return httpx.Response(self.calendar_status)
        if request.url.path.endswith("/calendarList"):
            return httpx.Response(200, json={"items": self.calendars})
        calendar_id = request.url.path.split("/calendars/")[1].removesuffix("/events")
        query = dict(request.url.params)
        self.event_queries.append(query)
        items = self.events[unquote(calendar_id)]
        offset = int(query.get("pageToken", 0))
        page = items[offset : offset + self.page_size]
        body: dict[str, Any] = {"items": page}
        if offset + self.page_size < len(items):
            body["nextPageToken"] = str(offset + self.page_size)
        return httpx.Response(200, json=body)


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeCalendarGoogle:
    fake = FakeCalendarGoogle()
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", CLIENT_ID)
    monkeypatch.setattr(settings, "google_client_secret", "test-secret")
    monkeypatch.setattr(settings, "public_origin", ORIGIN)
    monkeypatch.setattr(settings, "google_calendar_api", CALENDAR_API)
    monkeypatch.setattr(settings, "token_encryption_key", Fernet.generate_key().decode())
    monkeypatch.setattr(
        google, "_http", lambda: httpx.AsyncClient(transport=httpx.MockTransport(fake.handle))
    )
    monkeypatch.setattr(google, "_cache", google._KeyCache(keys={}, fetched_at=0.0))
    return fake


async def connect(client: AsyncClient, fake: FakeCalendarGoogle, **claims: Any) -> str:
    started = await start(client, "calendar")
    assert started.status_code == 303
    return await callback(client, fake.approve(started.headers["location"], **claims))


async def status(client: AsyncClient) -> dict[str, Any]:
    res = await client.get("/api/v1/calendar/google")
    assert res.status_code == 200, res.text
    return res.json()


async def sync(client: AsyncClient, force: bool = True) -> dict[str, Any]:
    res = await client.post("/api/v1/calendar/google/sync", json={"force": force})
    assert res.status_code == 200, res.text
    return res.json()


async def titles(client: AsyncClient, when: date = TODAY) -> list[str]:
    return [e["title"] for e in (await day(client, when))["events"] if e["date"] == str(when)]


async def imported(db: Sessions) -> list[Event]:
    async with db() as session:
        return list(await session.scalars(select(Event).order_by(Event.date, Event.id)))


# --- mapping: one Google event as Zeno events -------------------------------------------------


def to(item: dict[str, Any]) -> list[mapping.Imported]:
    return mapping.to_imports(item, LOCAL, *WINDOW)


def test_timed_event_is_on_the_users_clock() -> None:
    tokyo = ZoneInfo("Asia/Tokyo")
    item = {
        "id": "e",
        "summary": "Standup",
        "start": at(TODAY, 18, tz=tokyo),
        "end": at(TODAY, 18, 30, tz=tokyo),
    }
    [one] = to(item)
    begin = datetime.combine(TODAY, time(18), tokyo).astimezone(LOCAL)
    assert (one.date, one.start, one.end) == (
        begin.date(),
        begin.time(),
        (begin + timedelta(minutes=30)).time(),
    )
    assert (one.title, one.kind) == ("Standup", "other")


def test_all_day_event_has_no_times_and_covers_each_day() -> None:
    item = {
        "id": "e",
        "summary": "Offsite",
        "start": {"date": str(TODAY)},
        "end": {"date": str(TODAY + timedelta(days=3))},
    }
    rows = to(item)
    assert [(r.date, r.start, r.end) for r in rows] == [
        (TODAY + timedelta(days=i), None, None) for i in range(3)
    ]


def test_long_all_day_event_is_capped() -> None:
    item = {
        "id": "e",
        "summary": "Sabbatical",
        "start": {"date": str(TODAY)},
        "end": {"date": str(TODAY + timedelta(days=60))},
    }
    assert len(to(item)) == mapping.MAX_DAYS


def test_event_past_midnight_ends_at_23_59() -> None:
    item = {
        "id": "e",
        "summary": "Late shift",
        "start": at(TODAY, 22),
        "end": at(TODAY + timedelta(days=1), 2),
    }
    [one] = to(item)
    assert (one.date, one.start, one.end) == (TODAY, time(22), time(23, 59))


@pytest.mark.parametrize(
    "extra",
    [
        {"status": "cancelled"},
        {"eventType": "workingLocation"},
        {"attendees": [{"self": True, "responseStatus": "declined"}]},
        {"start": {"dateTime": "not a time"}},
        {"start": {}},
        {"id": ""},
        {"id": "x" * 2000},
    ],
    ids=["cancelled", "working-location", "declined", "malformed", "no-start", "no-id", "long-id"],
)
def test_not_imported(extra: dict[str, Any]) -> None:
    assert to(meeting("e", "Thing") | extra) == []


def test_accepted_or_other_peoples_declines_still_import() -> None:
    attendees = [{"self": True, "responseStatus": "accepted"}, {"responseStatus": "declined"}]
    assert len(to(meeting("e", "Review") | {"attendees": attendees})) == 1


def test_titles_birthdays_and_window() -> None:
    assert to(meeting("e", ""))[0].title == mapping.UNTITLED  # details not shared
    assert to(meeting("e", "  Plan\n  the   week  "))[0].title == "Plan the week"
    assert len(to(meeting("e", "x" * 200))[0].title) == mapping.TITLE_LENGTH
    birthday = {
        "id": "b",
        "summary": "Mum",
        "eventType": "birthday",
        "start": {"date": str(TODAY)},
        "end": {"date": str(TODAY + timedelta(days=1))},
    }
    assert to(birthday)[0].kind == "birthday"
    assert to(meeting("e", "Far off", TODAY + timedelta(days=200))) == []


# --- connecting -------------------------------------------------------------------------------


async def test_connect_asks_for_read_only_offline_access(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    started = await start(client, "calendar")
    query = parse_qs(urlparse(started.headers["location"]).query)
    assert query["scope"] == [f"openid email {google.CALENDAR_SCOPE}"]
    assert google.CALENDAR_SCOPE.endswith("calendar.readonly")
    assert query["access_type"] == ["offline"]
    assert query["prompt"] == ["consent select_account"]


async def test_connecting_imports_the_primary_calendar(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("m1", "Design review", start=14, end=15)]
    fake.events["holidays@group"] = [meeting("h1", "Holiday thing")]

    assert await connect(client, fake) == "/settings?google=calendar"

    info = await status(client)
    assert info["connected"] and info["status"] == "active" and info["email"] == "sam@gmail.com"
    assert info["last_synced_at"] is not None and info["failed"] is False
    assert [(c["name"], c["address"], c["primary"], c["selected"]) for c in info["calendars"]] == [
        ("sam@gmail.com", "primary-id", True, True),
        ("Holidays", "holidays@group", False, False),  # other calendars start unticked
    ]
    snapshot = await day(client)
    assert [(m["title"], m["start"], m["end"], m["source"]) for m in snapshot["meetings"]] == [
        ("Design review", "14:00", "15:00", "google")
    ]
    # Only the fields Zeno uses are asked for, within the 97-day window, one occurrence each.
    asked = fake.event_queries[0]
    assert asked["singleEvents"] == "true" and "description" not in asked["fields"]
    assert asked["timeMin"].startswith(str(WINDOW[0])) and asked["timeMax"].startswith(
        str(WINDOW[1] + timedelta(days=1))
    )
    async with db() as session:
        row = await session.scalar(select(GoogleConnection))
        assert row is not None and row.refresh_token_enc not in fake.refresh_tokens
        assert not any(t in row.refresh_token_enc for t in fake.refresh_tokens)


async def test_connect_needs_sign_in_and_setup(
    client: AsyncClient, fake: FakeCalendarGoogle, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert (await start(client, "calendar")).headers["location"].endswith("/login")
    await onboard(client)
    monkeypatch.setattr(get_settings(), "token_encryption_key", None)
    assert (
        (await start(client, "calendar"))
        .headers["location"]
        .endswith("/settings?google_error=unavailable")
    )
    assert (await status(client))["available"] is False


async def test_unticking_calendar_access_at_google_is_refused(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    fake.granted_scope = "openid email"
    assert await connect(client, fake) == "/settings?google_error=calendar_denied"
    assert (await status(client))["connected"] is False


async def test_works_with_any_google_account(client: AsyncClient, fake: FakeCalendarGoogle) -> None:
    await onboard(client)  # signs in with a password, no Google sign-in at all
    fake.account["email"] = "work@company.com"
    assert await connect(client, fake) == "/settings?google=calendar"
    assert (await status(client))["email"] == "work@company.com"


async def test_reconnecting_another_account_is_refused(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    await connect(client, fake)
    assert await connect(client, fake, sub="google-999") == "/settings?google_error=other_account"
    assert len(fake.revoked) == 1  # the unwanted new grant is withdrawn at once
    assert (await status(client))["email"] == "sam@gmail.com"


# --- keeping in step --------------------------------------------------------------------------


async def test_changes_and_removals_at_google_follow(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Standup"), meeting("b", "Lunch", start=12, end=13)]
    await connect(client, fake)

    fake.events["primary-id"] = [meeting("a", "Standup (moved)", start=10, end=11)]
    result = await sync(client)

    assert (result["added"], result["updated"], result["removed"]) == (0, 1, 1)
    assert await titles(client) == ["Standup (moved)"]
    assert (await sync(client))["updated"] == 0  # nothing changed: nothing written


async def test_many_pages_are_all_read(client: AsyncClient, fake: FakeCalendarGoogle) -> None:
    await onboard(client)
    fake.events["primary-id"] = [
        meeting(f"e{i}", f"Event {i}", start=8 + i, end=9 + i) for i in range(5)
    ]
    await connect(client, fake)
    assert len(await titles(client)) == 5


async def test_zeno_edit_wins(client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Standup")]
    await connect(client, fake)
    [row] = await imported(db)

    edit = await run(client, "event.update", event_ref=row.id, title="My standup")
    fake.events["primary-id"] = [meeting("a", "Standup (Google)")]
    await sync(client)
    assert await titles(client) == ["My standup"]

    fake.events["primary-id"] = []  # gone from Google: the edited one stays
    await sync(client)
    assert await titles(client) == ["My standup"]

    undone = await undo(client, batch_id=edit["batch_id"])
    assert undone.status_code == 200, undone.text
    fake.events["primary-id"] = [meeting("a", "Standup (Google)")]
    await sync(client)
    assert await titles(client) == ["Standup (Google)"]  # undone: follows Google again


async def test_moved_in_zeno_is_not_imported_again(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Standup")]
    await connect(client, fake)
    [row] = await imported(db)
    tomorrow = TODAY + timedelta(days=1)

    await run(client, "event.update", event_ref=row.id, date=str(tomorrow))
    assert (await sync(client))["added"] == 0  # still the one on Google's day

    assert await titles(client) == []
    assert await titles(client, tomorrow) == ["Standup"]
    [moved] = await imported(db)
    assert (moved.date, moved.google_date) == (tomorrow, TODAY)


async def test_deleted_in_zeno_stays_deleted(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Standup")]
    await connect(client, fake)
    [row] = await imported(db)
    await run(client, "event.delete", event_ref=row.id)

    fake.events["primary-id"] = [meeting("a", "Standup, renamed")]
    await sync(client)

    assert await titles(client) == []


async def test_sync_waits_five_minutes_unless_forced(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    await connect(client, fake)
    assert (await sync(client, force=False))["skipped"] == "recent"
    assert (await sync(client, force=True))["skipped"] is None


async def test_one_sync_at_a_time(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    await connect(client, fake)
    async with db() as session:
        await session.execute(update(GoogleConnection).values(sync_started_at=utcnow()))
        await session.commit()
    assert (await sync(client))["skipped"] == "running"
    async with db() as session:  # a sync that died long ago doesn't block forever
        await session.execute(
            update(GoogleConnection).values(sync_started_at=utcnow() - timedelta(minutes=5))
        )
        await session.commit()
    assert (await sync(client))["skipped"] is None


async def test_google_failing_keeps_nothing_half_done(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    await connect(client, fake)
    fake.calendars.append({"id": "new@group", "summary": "New one"})
    fake.calendar_status = 500

    res = await client.post("/api/v1/calendar/google/sync", json={"force": True})

    assert res.json()["error"]["code"] == "google_calendar_failed"
    info = await status(client)
    assert info["failed"] is True and info["status"] == "active"
    async with db() as session:
        row = await session.scalar(select(GoogleConnection))
        assert row is not None and row.sync_started_at is None  # lock freed


async def test_access_removed_at_google_asks_to_reconnect(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Standup")]
    await connect(client, fake)
    fake.revoked.extend(fake.refresh_tokens)  # the person removed Zeno at myaccount.google.com

    assert (await sync(client))["skipped"] == "reconnect"
    assert (await status(client))["status"] == "reconnect"
    assert await titles(client) == ["Standup"]  # what was imported stays

    assert await connect(client, fake) == "/settings?google=calendar"
    assert (await status(client))["status"] == "active"


async def test_not_connected_sync_is_a_quiet_no(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    assert (await sync(client, force=False))["skipped"] == "not_connected"


# --- choosing calendars and disconnecting -----------------------------------------------------


async def test_ticking_and_unticking_a_calendar(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    fake.events["holidays@group"] = [
        meeting("h1", "Bank holiday"),
        meeting("h2", "Festival", start=11, end=12),
    ]
    await connect(client, fake)
    holidays = (await status(client))["calendars"][1]

    on = await client.patch(
        f"/api/v1/calendar/google/calendars/{holidays['id']}", json={"selected": True}
    )
    assert on.json()["added"] == 2
    kept = next(e for e in await imported(db) if e.title == "Festival")
    await run(client, "event.update", event_ref=kept.id, title="Festival (going)")

    off = await client.patch(
        f"/api/v1/calendar/google/calendars/{holidays['id']}", json={"selected": False}
    )

    assert off.json()["removed"] == 1
    assert await titles(client) == ["Festival (going)"]  # edited in Zeno: kept
    [row] = await imported(db)
    assert (row.source, row.google_calendar_id) == ("zeno", None)


async def test_someone_elses_calendar_cannot_be_ticked(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    res = await client.patch("/api/v1/calendar/google/calendars/1", json={"selected": True})
    assert res.status_code == 404


@pytest.mark.parametrize("remove", [False, True])
async def test_disconnect(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions, remove: bool
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Standup"), meeting("b", "Lunch", start=12, end=13)]
    await connect(client, fake)
    lunch = next(e for e in await imported(db) if e.title == "Lunch")
    await run(client, "event.update", event_ref=lunch.id, title="Lunch with Mo")

    res = await client.request("DELETE", "/api/v1/calendar/google", json={"remove_events": remove})

    assert res.status_code == 204
    assert (await status(client))["connected"] is False
    assert len(fake.revoked) == 1  # access withdrawn at Google
    left = await imported(db)
    assert [e.title for e in left] == (
        ["Lunch with Mo"] if remove else ["Standup", "Lunch with Mo"]
    )
    assert all(e.source == "zeno" and e.google_calendar_id is None for e in left)


async def test_deleting_the_account_withdraws_google_access(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    from test_auth import PASSWORD

    await onboard(client)
    await connect(client, fake)
    res = await client.request("DELETE", "/api/v1/privacy/account", json={"password": PASSWORD})
    assert res.status_code == 204
    assert len(fake.revoked) == 1


async def test_export_leaves_out_the_grant(client: AsyncClient, fake: FakeCalendarGoogle) -> None:
    await onboard(client)
    await connect(client, fake)
    data = (await client.get("/api/v1/privacy/export")).json()
    assert "google_connections" not in data["data"]
    assert "refresh" not in json.dumps(data)


async def test_cron_syncs_people_who_have_not_opened_zeno(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await connect(client, fake)
    fake.events["primary-id"] = [meeting("a", "Standup")]
    assert (await client.get("/api/v1/cron/google-sync")).status_code == 401
    monkeypatch.setattr(get_settings(), "cron_secret", "s3cret-s3cret-s3cret")
    headers = {"Authorization": "Bearer s3cret-s3cret-s3cret"}

    await client.get("/api/v1/cron/google-sync", headers=headers)
    assert await titles(client) == []  # synced moments ago: not due

    async with db() as session:
        await session.execute(
            update(GoogleConnection).values(last_synced_at=utcnow() - timedelta(hours=13))
        )
        await session.commit()
    assert (await client.get("/api/v1/cron/google-sync", headers=headers)).status_code == 204
    assert await titles(client) == ["Standup"]


# --- Sarvam: categories for imports, and the companion -----------------------------------------


async def say(client: AsyncClient, text: str) -> dict[str, Any]:
    res = await client.post(
        "/api/v1/companion/text", json={"request_id": str(uuid.uuid4()), "text": text}
    )
    assert res.status_code == 200, res.text
    return res.json()


async def categories(db: Sessions) -> dict[str, str | None]:
    return {e.title: e.category for e in await imported(db)}


async def test_new_imports_are_sorted_into_categories(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [
        meeting("a", "Team standup"),
        meeting("b", "Dentist", start=11, end=12),
        meeting("c", "Lunch with Mo", start=13, end=14),
    ]
    await connect(client, fake)

    assert await categories(db) == {
        "Team standup": "work",
        "Dentist": "health",
        "Lunch with Mo": None,
    }
    assert (await status(client))["auto_categorise"] is True
    async with db() as session:  # counted, though no chat was going on
        operations = (await session.scalars(select(SarvamUsage.operation))).all()
    assert operations.count("categorise") == 1


async def test_sorting_can_be_turned_off(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Team standup")]
    await connect(client, fake)

    res = await client.patch("/api/v1/calendar/google", json={"auto_categorise": False})
    assert res.status_code == 200 and res.json()["auto_categorise"] is False
    fake.events["primary-id"].append(meeting("b", "Design review", start=15, end=16))
    await sync(client)

    # Already sorted events keep theirs; new ones stay unsorted.
    assert await categories(db) == {"Team standup": "work", "Design review": None}


async def test_sorting_failing_still_imports(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def down(titles: list[str]) -> list[str | None]:
        raise sarvam.SarvamError("down")

    monkeypatch.setattr(sarvam, "categorise", down)
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Team standup")]
    await connect(client, fake)

    assert await categories(db) == {"Team standup": None}
    assert (await status(client))["failed"] is False


def test_only_known_categories_are_taken() -> None:
    told = 'Sure! {"1": "work", "2": "delete everything", "3": null, "4": "HEALTH"}'
    assert sarvam._categories(told, 4) == ["work", None, None, None]
    assert sarvam._categories("no json here", 2) == [None, None]


async def test_a_category_fix_keeps_following_google(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    fake.events["primary-id"] = [meeting("a", "Team standup")]
    await connect(client, fake)
    [row] = await imported(db)

    await run(client, "event.update", event_ref=row.id, category="me")
    fake.events["primary-id"] = [meeting("a", "Team standup (room 4)")]
    await sync(client)

    [row] = await imported(db)
    assert (row.title, row.category, row.edited_at) == ("Team standup (room 4)", "me", None)


async def test_companion_syncs_when_asked(
    client: AsyncClient, fake: FakeCalendarGoogle, db: Sessions
) -> None:
    await onboard(client)
    assert (await say(client, "sync my google calendar"))["reply_text"] == (
        "Your Google Calendar isn't connected. You can connect it in Settings."
    )
    await connect(client, fake)
    fake.events["primary-id"] = [meeting("a", "Team standup")]

    said = await say(client, "sync my google calendar")

    assert said["outcome"] == "answer", said
    assert said["reply_text"] == "Synced your Google Calendar: 1 new."
    assert await titles(client) == ["Team standup"]
    assert (await say(client, "refresh my calendar"))["reply_text"] == (
        "Your Google Calendar is up to date."
    )


async def test_companion_syncs_beside_other_requests(
    client: AsyncClient, fake: FakeCalendarGoogle, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await connect(client, fake)
    fake.events["primary-id"] = [meeting("a", "Team standup")]
    told = {
        "type": "tool_calls",
        "tool_calls": [
            {"tool": "calendar.sync", "args": {}},
            {"tool": "task.create", "args": {"title": "Buy milk", "date": str(TODAY)}},
        ],
    }

    async def model(system: str, user: str, tools: list[Any], **_: Any) -> str:
        return json.dumps(told)

    monkeypatch.setattr(sarvam, "complete", model)
    said = await say(client, "sync my calendar and add a task to buy milk")

    assert said["outcome"] == "executed", said
    assert said["reply_text"].startswith("Synced your Google Calendar: 1 new. ")
    assert [e["tool"] for e in said["executed"]] == ["task.create"]


async def test_companion_says_how_the_connection_is(
    client: AsyncClient, fake: FakeCalendarGoogle
) -> None:
    await onboard(client)
    said = await say(client, "is my google calendar connected?")
    assert "isn't connected" in said["reply_text"]

    await connect(client, fake)
    said = await say(client, "is my google calendar connected?")
    assert said["reply_text"].startswith("Your Google Calendar is connected. Last synced 20")


async def test_model_sees_the_weeks_events_and_the_connection(
    client: AsyncClient, fake: FakeCalendarGoogle, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    tomorrow = TODAY + timedelta(days=1)
    # Twelve holidays come first: before, they filled the model's ten events.
    fake.events["holidays@group"] = [
        {
            "id": f"h{n}",
            "summary": f"Holiday {n}",
            "start": {"date": str(TODAY)},
            "end": {"date": str(TODAY + timedelta(days=1))},
        }
        for n in range(12)
    ]
    fake.events["primary-id"] = [meeting("a", "Team standup", day=tomorrow)]
    await connect(client, fake)
    holidays = (await status(client))["calendars"][1]
    await client.patch(
        f"/api/v1/calendar/google/calendars/{holidays['id']}", json={"selected": True}
    )
    seen: dict[str, Any] = {}

    async def model(system: str, user: str, tools: list[Any], **_: Any) -> str:
        seen.update(json.loads(user)["snapshot"])
        return json.dumps({"type": "answer", "answer": "You have Team standup."})

    monkeypatch.setattr(sarvam, "complete", model)
    await say(client, "what meetings do I have tomorrow?")

    standup = next(e for e in seen["events"] if e["title"] == "Team standup")
    assert standup["from_google"] is True and standup["category"] == "work"
    assert standup["date"] == str(tomorrow) and standup["start"] == "09:00"
    assert seen["google_calendar"] == {
        "connected": True,
        "needs_reconnect": False,
        "last_synced": seen["google_calendar"]["last_synced"],
        "last_sync_failed": False,
        "calendars": ["Primary", "Holidays"],
        "sorts_new_events": True,
    }
    assert "sam@gmail.com" not in json.dumps(seen)  # no account details reach the model
