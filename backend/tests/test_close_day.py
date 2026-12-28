import uuid
from datetime import timedelta
from typing import Any
from zoneinfo import ZoneInfo

from httpx import AsyncClient
from test_tools import TZ, day, onboard, run

from app.services.companion import orchestrator
from app.services.day import close

DAY = close.closing_date(TZ)
NEXT = DAY + timedelta(days=1)


async def start(client: AsyncClient) -> dict[str, Any]:
    res = await client.post("/api/v1/close-day/start", json={"request_id": str(uuid.uuid4())})
    assert res.status_code == 200, res.text
    return res.json()


async def answer(client: AsyncClient, step: str, text: str | None, rid: str = "") -> dict[str, Any]:
    body = {"request_id": rid or str(uuid.uuid4()), "date": str(DAY), "step": step, "text": text}
    res = await client.post("/api/v1/close-day/answer", json=body)
    assert res.status_code == 200, res.text
    return res.json()


async def test_whole_talk_writes_and_closes(client: AsyncClient) -> None:
    await onboard(client)
    for title in ("Write report", "Gym session", "Call mum"):
        await run(client, "task.create", title=title, date=str(DAY))

    first = await start(client)
    assert first["step"] == "leftovers" and len(first["leftovers"]) == 3
    assert "Write report, Gym session and Call mum" in first["response"]["reply_text"]

    moved = await answer(client, "leftovers", "move the report to tomorrow and drop the gym")
    assert moved["step"] == "leftovers", moved
    assert [t["title"] for t in moved["leftovers"]] == ["Call mum"]
    done = await answer(client, "leftovers", "I did call mum")
    assert done["step"] == "grateful" and done["leftovers"] == []

    thanks = await answer(client, "grateful", "A quiet morning")
    assert thanks["step"] == "day"
    assert thanks["response"]["follow_up"] == "How did the day go?"
    assert (await answer(client, "day", "Long but good"))["step"] == "tomorrow"
    last = await answer(client, "tomorrow", "Finish the deck")
    assert last["step"] == "done" and "Day closed." in last["response"]["reply_text"]

    today = await day(client, DAY)
    assert today["closed"] is True
    assert [g["text"] for g in today["gratitude"]] == ["A quiet morning"]
    tomorrow = {t["title"]: t["top_three"] for t in (await day(client, NEXT))["tasks"]}
    assert tomorrow["Finish the deck"] is True and "Write report" in tomorrow

    card = (await client.get(f"/api/v1/close-day/{DAY}")).json()
    assert card["closed"] and card["tasks_done"] == 1 and card["gratitude"] == ["A quiet morning"]
    assert (await start(client))["step"] == "done"


async def test_skips_and_retry_writes_once(client: AsyncClient) -> None:
    await onboard(client)
    assert (await start(client))["step"] == "grateful"
    rid = str(uuid.uuid4())
    once = await answer(client, "grateful", "Coffee", rid)
    again = await answer(client, "grateful", "Coffee", rid)
    assert once == again
    assert len((await day(client, DAY))["gratitude"]) == 1
    assert (await answer(client, "day", "skip"))["step"] == "tomorrow"
    assert (await answer(client, "tomorrow", None))["step"] == "done"
    assert (await day(client, DAY))["closed"] is True


async def test_answer_rejects_other_days_and_day_close_stays_ui_only(client: AsyncClient) -> None:
    await onboard(client)
    body = {"request_id": str(uuid.uuid4()), "date": "2020-01-01", "step": "day", "text": "x"}
    assert (await client.post("/api/v1/close-day/answer", json=body)).status_code == 422


async def test_saying_close_my_day_starts_the_flow(client: AsyncClient) -> None:
    await onboard(client)
    for said in (
        "Hey Zeno, close my day",
        "Hey Zinu, close my day.",
        "let's wrap up the day",
        "मेरा दिन बंद करो",
    ):
        assert orchestrator.CLOSE_DAY.match(said), said
    assert not orchestrator.CLOSE_DAY.match("close the day after tomorrow's meeting")
    res = await client.post(
        "/api/v1/companion/text", json={"request_id": str(uuid.uuid4()), "text": "close my day"}
    )
    assert res.json()["flow"] == "close_day:start"


async def test_spoken_skips_asides_and_finishing_early(client: AsyncClient) -> None:
    """Replies heard in a real voice run."""
    await onboard(client)
    await start(client)
    assert (await answer(client, "grateful", "Like to skip that."))["step"] == "day"
    aside = await answer(client, "day", "In the next minute, remind me to drink water.")
    assert aside["step"] == "day", aside
    assert "How did the day go?" in aside["response"]["reply_text"]
    said = "The day went well and skip all the future questions and just close the day."
    last = await answer(client, "day", said)
    assert last["step"] == "done", last
    today = await day(client, DAY)
    assert today["closed"] is True and today["gratitude"] == []
    journal = (await client.get("/api/v1/pages/journal")).json()
    assert "The day went well" in str(journal) and "skip" not in str(journal)


async def test_a_talk_left_halfway_is_picked_up(client: AsyncClient) -> None:
    await onboard(client)
    await start(client)
    await answer(client, "grateful", "Coffee")
    again = await start(client)
    assert again["step"] == "day"
    assert again["response"]["reply_text"] == f"{close.RESUMING} {close.ASK['day']}"
    assert len((await day(client, DAY))["gratitude"]) == 1


def test_before_four_it_is_still_the_evening_before() -> None:
    from datetime import datetime

    zone = ZoneInfo(TZ)
    assert close.closing_date(TZ, datetime(2027, 1, 5, 3, 59, tzinfo=zone)).day == 4
    assert close.closing_date(TZ, datetime(2027, 1, 5, 4, 0, tzinfo=zone)).day == 5
