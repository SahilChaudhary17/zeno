from datetime import date
from typing import Any

from conftest import Sessions
from httpx import AsyncClient
from sqlalchemy import func, select
from test_auth import SIGNUP, signup

from app.orm.models import Book, Task, User
from app.seed import EMAIL, seed

STEP_ONE: dict[str, Any] = {"display_name": "Sam", "timezone": "Europe/London"}
TODAY = date(2026, 12, 25)


async def complete(client: AsyncClient, **body: Any):
    return await client.post("/api/v1/onboarding/complete", json=STEP_ONE | body)


async def test_skipping_every_later_step_uses_defaults(client: AsyncClient, db: Sessions) -> None:
    assert (await signup(client)).json()["user"]["onboarded"] is False

    res = await complete(client)

    assert res.status_code == 200
    body = res.json()
    assert body["user"]["onboarded"] is True
    assert body["user"]["display_name"] == "Sam"
    assert body["user"]["telemetry_consent"] is False
    assert body["settings"]["targets_json"] == {
        "water_glasses": 8,
        "steps": 8000,
        "daily_budget_minor": None,
    }
    async with db() as session:
        assert await session.scalar(select(func.count()).select_from(Book)) == 0


async def test_onboarding_saves_answers_once(client: AsyncClient) -> None:
    await signup(client)
    book = {"title": "Emma", "total_pages": 300, "current_page": 30}
    res = await complete(client, water_glasses=6, book=book, wake_word_enabled=True)
    assert res.json()["settings"]["wake_word_enabled"] is True

    day = (await client.get(f"/api/v1/day/{TODAY}")).json()
    assert day["water"] == {"value": 0, "target": 6}
    assert {k: v for k, v in day["book"].items() if k != "id"} == book

    again = await complete(client)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "already_onboarded"


async def test_onboarding_validation(client: AsyncClient) -> None:
    await signup(client)
    for body in (
        {"timezone": "Mars/Olympus"},
        {"display_name": "  "},
        {"water_glasses": 0},
        {"book": {"title": "Emma", "total_pages": 10, "current_page": 11}},
        {"currency": "USD"},
    ):
        assert (await complete(client, **body)).status_code == 422, body


async def test_onboarding_and_day_need_a_session(client: AsyncClient) -> None:
    assert (await complete(client)).status_code == 401
    assert (await client.get(f"/api/v1/day/{TODAY}")).status_code == 401


async def test_day_shows_only_the_signed_in_users_data(client: AsyncClient, db: Sessions) -> None:
    async with db() as session:
        await seed(session, "Demo-password1", TODAY)
        await seed(session, "Demo-password1", TODAY)  # running twice must not duplicate
    await signup(client, email=SIGNUP["email"].replace("alex", "other"))

    other = (await client.get(f"/api/v1/day/{TODAY}")).json()
    for key in ("blocks", "tasks", "habits", "bills", "events", "notes", "overdue_tasks"):
        assert other[key] == [], key
    assert other["book"] is None and other["water"]["value"] == 0

    client.cookies.clear()
    await client.post("/api/v1/auth/login", json={"email": EMAIL, "password": "Demo-password1"})
    alex = (await client.get(f"/api/v1/day/{TODAY}")).json()
    assert [b["start"] for b in alex["blocks"]][:2] == ["07:00", "09:00"]
    assert len(alex["tasks"]) == 6 and len(alex["overdue_tasks"]) == 2
    assert alex["money"] == {"currency": "INR", "budget_minor": 300000, "spent_minor": 31000}
    assert alex["water"]["value"] == 3 and alex["focus"] == {
        "minutes": 50,
        "sessions": 1,
        "timer": None,
    }
    assert alex["book"]["title"] == "Pride and Prejudice"
    assert {"Ana's birthday", "Lisbon"} <= {e["title"] for e in alex["events"]}
    assert alex["mood"] is None and alex["history"][-1]["date"] == "2026-12-27"
    assert alex["streak"] == {"current": 12, "longest": 21}

    async with db() as session:
        assert await session.scalar(select(func.count()).select_from(User)) == 2
        # Refilled, not added to: today, late and coming tasks, then 34 past days of three.
        assert await session.scalar(select(func.count()).select_from(Task)) == 13 + 34 * 3


async def test_security_headers_and_request_id(client: AsyncClient) -> None:
    res = await client.get("/api/v1/health")
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["permissions-policy"] == "microphone=(self), geolocation=(self)"
    assert "default-src 'none'" in res.headers["content-security-policy"]
    assert "strict-transport-security" in res.headers
    assert res.headers["x-request-id"]

    del client.headers["X-Zeno-CSRF"]
    blocked = await client.post("/api/v1/auth/logout")
    assert blocked.status_code == 403 and "x-request-id" in blocked.headers
