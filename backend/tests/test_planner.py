"""The planner pages: their tools, read routes, undo, ownership and account controls."""

from datetime import timedelta
from typing import Any

from conftest import Sessions
from httpx import AsyncClient
from sqlalchemy import select
from test_auth import PASSWORD
from test_tools import TODAY, day, onboard, rejected, run, undo

from app.orm.models import Note, User
from app.seed import seed

PAGES = ["health", "wallet", "goals", "reading", "journal", "review", "people", "lifestyle"]


async def page(client: AsyncClient, name: str, query: str = "") -> dict[str, Any]:
    res = await client.get(f"/api/v1/pages/{name}{query}")
    assert res.status_code == 200, res.text
    return res.json()


async def ok(client: AsyncClient, tool: str, **args: Any) -> str:
    res = await run(client, tool, **args)
    assert res["outcome"] == "executed", res
    return res["batch_id"]


async def test_every_page_loads_empty_and_seeded(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    calendar = f"?start={TODAY}&end={TODAY + timedelta(days=6)}"
    for name in PAGES:
        await page(client, name)
    await page(client, "calendar", calendar)
    async with db() as session:
        await seed(session, "", TODAY, "alex@example.com")
    loaded = {name: await page(client, name) for name in PAGES}
    assert loaded["wallet"]["jars"] and loaded["goals"]["goals"][0]["milestones"]
    assert loaded["people"]["people"][0]["birthday_in"] == 4
    assert loaded["lifestyle"]["trips"][0]["routes"]["1"]["save_km"] > 0
    month = await page(client, "calendar", calendar)
    # Seeded as an event and on the person: listed once.
    assert [e["title"] for e in month["events"] if e["kind"] == "birthday"]
    assert not month["birthdays"]


async def test_health_tools_and_meal_grocery_link(client: AsyncClient) -> None:
    await onboard(client)
    await ok(client, "sleep.log", date=str(TODAY), bed="23:00", wake="07:00")
    await ok(client, "steps.add", count=1000)
    squats = {"exercise": "Squats", "muscle": "legs", "sets": 2, "reps": 10}
    await ok(client, "workout.add", date=str(TODAY), **squats)
    batch = await ok(client, "meal.plan", date=str(TODAY), title="Soup", ingredients=["Lentils"])
    health = await page(client, "health")
    assert health["steps"]["value"] == 1000 and len(health["sets"]) == 2
    assert [i["text"] for i in (await page(client, "people"))["lists"]["groceries"]] == ["Lentils"]
    await ok(client, "workout.set_done", set_ref=health["sets"][0]["id"], done=True)
    assert (await page(client, "health"))["muscles"] == {"legs": 1}
    assert (await undo(client, batch_id=batch)).status_code == 200
    assert (await page(client, "people"))["lists"]["groceries"] == []
    assert (await page(client, "health"))["meals"] == []


async def test_money_repeating_bill_and_jar(client: AsyncClient) -> None:
    await onboard(client)
    await ok(
        client,
        "bill.create",
        name="Rent",
        amount_minor=100,
        due_date=str(TODAY),
        repeats_monthly=True,
    )
    bill = (await page(client, "wallet"))["bills"][0]
    batch = await ok(client, "bill.mark_paid", bill_ref=bill["id"])
    assert len((await page(client, "wallet"))["bills"]) == 2
    await undo(client, batch_id=batch)
    assert [b["paid_at"] for b in (await page(client, "wallet"))["bills"]] == [None]
    await ok(client, "jar.create", name="Trip", target_minor=1000)
    jar = (await page(client, "wallet"))["jars"][0]
    await ok(client, "jar.deposit", jar_ref=jar["id"], amount_minor=250)
    await ok(client, "goal.create", name="Go", first_step="Book it")
    goal = (await page(client, "goals"))["goals"][0]
    assert goal["percent"] == 0
    await ok(client, "goal.update", goal_ref=goal["id"], jar_ref=jar["id"])
    assert (await page(client, "goals"))["goals"][0]["percent"] == 25


async def test_day_plan_places_tasks_without_overlap(client: AsyncClient) -> None:
    await onboard(client)
    tomorrow = str(TODAY + timedelta(days=1))
    busy = {"title": "Busy", "start": "08:00", "end": "10:00", "kind": "event"}
    await ok(client, "block.create", date=tomorrow, **busy)
    for title, minutes, top in [
        ("Big", 120, False),
        ("First", 30, True),
        ("a", 5, False),
        ("b", 10, False),
    ]:
        await ok(client, "task.create", title=title, minutes=minutes, top_three=top, date=tomorrow)
    batch = await ok(client, "day.plan", date=tomorrow)
    blocks = [(b["title"], b["start"]) for b in (await day(client, tomorrow))["blocks"]]
    assert blocks == [
        ("Busy", "08:00"),
        ("First", "10:00"),
        ("Big", "10:30"),
        ("Quick jobs", "12:30"),
    ]
    rejected(await run(client, "day.plan", date=tomorrow), "rule_violation:nothing_to_plan")
    await undo(client, batch_id=batch)
    assert len((await day(client, tomorrow))["blocks"]) == 1


async def test_people_rota_reading_and_review(client: AsyncClient) -> None:
    await onboard(client)
    for name in ("Ana", "Leo"):
        await ok(client, "person.add", name=name)
    ids = [p["id"] for p in (await page(client, "people"))["people"]]
    await ok(client, "chore.add", title="Dishes", person_refs=ids)
    chore = (await page(client, "people"))["chores"][0]
    await ok(client, "chore.pass", chore_ref=chore["id"])
    people = await page(client, "people")
    assert people["chores"][0]["turn"] == 1 and people["jobs_this_week"][str(ids[0])] == 1

    await ok(client, "book.add", title="Dune", total_pages=10, status="reading")
    book = (await page(client, "reading"))["books"][0]
    await ok(client, "reading.log_pages", book_ref=book["id"], pages=10, date=str(TODAY))
    assert (await page(client, "reading"))["finished_this_year"] == 1

    monday = TODAY - timedelta(days=TODAY.weekday())
    await ok(client, "review.save", week_start=str(monday), went_well="Slept well")
    assert (await page(client, "review"))["saved"][0]["went_well"] == "Slept well"
    rejected(
        await run(client, "review.save", week_start=str(monday - timedelta(days=14))),
        "rule_violation:wrong_week",
    )


async def test_other_users_rows_are_invisible(client: AsyncClient) -> None:
    await onboard(client)
    await ok(client, "jar.create", name="Mine", target_minor=1000)
    jar = (await page(client, "wallet"))["jars"][0]["id"]
    client.cookies.clear()
    res = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "kim@example.com",
            "password": "Password-123",
            "display_name": "Kim",
            "country": "US",
            "timezone": "Europe/London",
            "accept_terms": True,
            "age_confirmed": True,
        },
    )
    assert res.status_code == 201, res.text
    assert (await page(client, "wallet"))["jars"] == []
    rejected(await run(client, "jar.deposit", jar_ref=jar, amount_minor=1), "unknown_ref")
    rejected(await run(client, "jar.delete", jar_ref=jar), "unknown_ref")


async def test_settings_export_and_delete(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    await ok(client, "note.add", text="hello")
    res = await client.patch("/api/v1/me/settings", json={"books_per_year": 12, "steps": 5000})
    assert res.json()["settings"]["targets_json"]["books_per_year"] == 12
    bad = await client.patch("/api/v1/me/settings", json={"day_start": "22:00"})
    assert bad.status_code == 422
    data = (await client.get("/api/v1/privacy/export")).json()
    assert data["data"]["notes"][0]["text"] == "hello" and "password_hash" not in data["account"]
    wrong = await client.request("DELETE", "/api/v1/privacy/account", json={"password": "nope"})
    assert wrong.status_code == 403
    password = PASSWORD
    changed = await client.post(
        "/api/v1/me/password",
        json={"current_password": password, "new_password": "Another-password1"},
    )
    if changed.status_code == 204:
        password = "Another-password1"
    assert changed.status_code == 204, changed.text
    done = await client.request("DELETE", "/api/v1/privacy/account", json={"password": password})
    assert done.status_code == 204, done.text
    assert (await client.get("/api/v1/me")).status_code == 401
    # Soft delete: the login is closed, the row and its content are kept.
    again = {"email": data["account"]["email"], "password": password}
    assert (await client.post("/api/v1/auth/login", json=again)).status_code == 401
    async with db() as session:
        user = (await session.scalars(select(User))).one()
        assert user.deleted_at is not None
        assert (await session.scalars(select(Note))).all()
