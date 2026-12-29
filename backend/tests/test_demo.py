"""The shared demo account."""

from datetime import timedelta

from conftest import Sessions
from httpx import AsyncClient
from sqlalchemy import func, select, update

from app.configs.demo import DEMO_EMAIL, DEMO_PASSWORD
from app.orm.models import CompanionTurn, Task, User, utcnow
from app.services.companion import context

DEMO = {"email": DEMO_EMAIL, "password": DEMO_PASSWORD}


async def enter(client: AsyncClient) -> dict:
    res = await client.post("/api/v1/auth/login", json=DEMO)
    assert res.status_code == 200, res.text
    return res.json()


async def count(db: Sessions, model: type) -> int:
    async with db() as session:
        return await session.scalar(select(func.count()).select_from(model)) or 0


async def add_task(client: AsyncClient, title: str) -> None:
    res = await client.post(
        "/api/v1/tools/execute",
        json={
            "request_id": f"00000000-0000-4000-8000-{len(title):012d}",
            "tool": "task.create",
            "args": {"title": title},
        },
    )
    assert res.json()["outcome"] == "executed", res.text


async def test_the_first_sign_in_makes_and_fills_it(client: AsyncClient, db: Sessions) -> None:
    me = await enter(client)
    assert me["user"]["demo"] and me["user"]["onboarded"]
    assert me["user"]["display_name"] == "Alex"
    wallet = (await client.get("/api/v1/pages/wallet")).json()
    assert all(m["spent_minor"] > 0 for m in wallet["months"])
    for name in ("goals", "health", "people", "reading", "journal", "lifestyle", "review"):
        assert (await client.get(f"/api/v1/pages/{name}")).status_code == 200, name
    tasks = await count(db, Task)
    await enter(client)
    assert await count(db, User) == 1 and await count(db, Task) == tasks


async def test_it_is_refilled_once_a_visitors_changes_go_quiet(
    client: AsyncClient, db: Sessions
) -> None:
    await enter(client)
    seeded = await count(db, Task)
    await add_task(client, "Left by a visitor")
    await enter(client)  # still being used: left alone
    assert await count(db, Task) == seeded + 1
    async with db() as session:
        an_hour_ago = utcnow() - timedelta(hours=1)
        await session.execute(update(CompanionTurn).values(created_at=an_hour_ago))
        await session.commit()
    await enter(client)
    assert await count(db, Task) == seeded


async def test_nobody_can_take_it_over(client: AsyncClient) -> None:
    res = await client.post(
        "/api/v1/auth/signup",
        json=DEMO | {"accept_terms": True, "age_confirmed": True},
    )
    assert res.json()["error"]["code"] == "email_taken"
    for _ in range(8):  # wrong guesses don't lock the others out
        wrong = await client.post("/api/v1/auth/login", json=DEMO | {"password": "Nope-nope1"})
        assert wrong.status_code == 401
    await enter(client)
    change = {"current_password": DEMO_PASSWORD, "new_password": "Another-password1"}
    refused = [
        await client.post("/api/v1/me/password", json=change),
        await client.request("DELETE", "/api/v1/privacy/account", json={"password": DEMO_PASSWORD}),
        await client.post("/api/v1/auth/logout-all"),
    ]
    assert [r.json()["error"]["code"] for r in refused] == ["demo_account"] * 3


async def test_its_limit_suggests_an_account_of_ones_own(client: AsyncClient) -> None:
    await enter(client)
    codes = []
    for _ in range(61):  # three people's worth of calls a minute
        res = await client.post("/api/v1/close-day/start", json={"request_id": "0" * 36})
        codes.append(res.status_code)
        if res.status_code == 429:
            break
    assert codes[-1] == 429 and res.json()["error"]["code"] == "demo_limit"


async def test_the_model_gets_a_handle_for_cards_and_trip_stops(
    client: AsyncClient, db: Sessions
) -> None:
    await enter(client)
    async with db() as session:
        user = await session.scalar(select(User))
        assert user
        snapshot, refs = await context.build(session, user)
    assert snapshot["cards"] and snapshot["trip_stops"]
    for row in (*snapshot["cards"], *snapshot["trip_stops"]):
        assert row["ref"] in refs.ids
    assert all(stop["trip"] for stop in snapshot["trip_stops"])
