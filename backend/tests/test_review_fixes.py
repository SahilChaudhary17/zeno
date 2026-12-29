"""Regressions: data loss on undo and overwrite, sessions, limits and export."""

import io
import uuid
from datetime import timedelta

import av
import pytest
from conftest import Sessions, wav
from httpx import AsyncClient
from sqlalchemy import event, select, update
from test_auth import PASSWORD, SIGNUP, login
from test_tools import TODAY, day, onboard, rejected, run, undo

from app.configs.settings import get_settings
from app.errors.exceptions import BadAudioError
from app.orm.models import (
    Book,
    CompanionTurn,
    DailyActivity,
    JournalEntry,
    Note,
    RateLimit,
    ToolExecution,
    User,
    UserStreak,
    utcnow,
)
from app.services.audio import duration
from app.services.privacy.purge import purge_deleted_accounts
from app.services.sarvam import client as sarvam


async def test_journal_appends_and_only_replaces_when_asked(
    client: AsyncClient, db: Sessions
) -> None:
    async def entry() -> str | None:
        async with db() as session:
            return await session.scalar(select(JournalEntry.text))

    await onboard(client)
    await run(client, "journal.write", text="long entry", date=str(TODAY))
    added = await run(client, "journal.write", text="one more line", date=str(TODAY))
    assert await entry() == "long entry\none more line"
    await undo(client, batch_id=added["batch_id"])
    assert await entry() == "long entry"
    await run(client, "journal.write", text="rewritten", date=str(TODAY), mode="replace")
    assert await entry() == "rewritten"
    rejected(
        await run(client, "journal.write", text="x" * 12_000, date=str(TODAY)),
        "rule_violation:journal_full",
    )


async def test_undoing_a_first_write_keeps_what_came_after(client: AsyncClient) -> None:
    await onboard(client)
    first = await run(client, "steps.add", count=2000)
    second = await run(client, "steps.add", count=3000)
    assert (await undo(client, batch_id=first["batch_id"])).status_code == 409
    assert (await day(client))["steps"]["value"] == 5000
    assert (await undo(client, batch_id=second["batch_id"])).status_code == 200
    assert (await undo(client, batch_id=first["batch_id"])).status_code == 200
    assert (await day(client))["steps"]["value"] == 0


async def test_undo_of_a_delete_is_refused_when_the_row_was_made_again(
    client: AsyncClient,
) -> None:
    await onboard(client)
    await run(client, "habit.create", name="Stretch", target_per_week=5)
    habit = (await day(client))["habits"][0]["id"]
    await run(client, "habit.log", habit_ref=habit, date=str(TODAY))
    unlogged = await run(client, "habit.unlog", habit_ref=habit, date=str(TODAY))
    await run(client, "habit.log", habit_ref=habit, date=str(TODAY))
    res = await undo(client, batch_id=unlogged["batch_id"])
    assert res.status_code == 409, res.text


async def test_undo_takes_back_streak_credit(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    batches = [(await run(client, "water.add", glasses=1))["batch_id"] for _ in range(3)]
    assert (await day(client))["streak"] == {"current": 1, "longest": 1}
    await undo(client, batch_id=batches[0])
    assert (await day(client))["streak"] == {"current": 0, "longest": 0}
    async with db() as session:
        activity = (await session.scalars(select(DailyActivity))).one()
        assert (activity.actions_count, activity.kept) == (2, False)
        assert (await session.scalars(select(UserStreak))).one().level == "0"


async def test_a_finished_book_is_no_longer_current(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    await run(client, "book.set_current", title="Short", total_pages=10)
    book = (await day(client))["book"]["id"]
    done = await run(client, "reading.log_pages", book_ref=book, pages=10, date=str(TODAY))
    await run(client, "book.add", title="Next", total_pages=100, status="reading")
    assert (await day(client))["book"]["title"] == "Next"
    async with db() as session:
        assert not (await session.get_one(Book, book)).is_current
    assert done["outcome"] == "executed"


async def test_moving_a_task_respects_the_top_three(client: AsyncClient) -> None:
    await onboard(client)
    tomorrow = str(TODAY + timedelta(days=1))
    for title in ("a", "b", "c"):
        await run(client, "task.create", title=title, date=tomorrow, top_three=True)
    await run(client, "task.create", title="report", top_three=True)
    report = (await day(client))["tasks"][0]["id"]
    rejected(
        await run(client, "task.update", task_ref=report, date=tomorrow),
        "rule_violation:top_three_full",
    )
    moved = await run(client, "task.update", task_ref=report, date=tomorrow, top_three=False)
    assert moved["outcome"] == "executed"


async def test_password_change_signs_out_other_sessions(client: AsyncClient) -> None:
    await onboard(client)
    stolen = client.cookies["zeno_session"]
    client.cookies.clear()
    assert (await login(client, email=SIGNUP["email"])).status_code == 200
    mine = client.cookies["zeno_session"]
    body = {"current_password": PASSWORD, "new_password": "Another-password1"}
    assert (await client.post("/api/v1/me/password", json=body)).status_code == 204
    assert (await client.get("/api/v1/me")).status_code == 200
    assert client.cookies["zeno_session"] == mine
    client.cookies.clear()
    client.cookies.set("zeno_session", stolen)
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_export_marks_deleted_items(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "task.create", title="keep")
    await run(client, "task.create", title="drop")
    dropped = (await day(client))["tasks"][1]["id"]
    await run(client, "task.delete", task_ref=dropped)
    tasks = (await client.get("/api/v1/privacy/export")).json()["data"]["tasks"]
    assert {t["title"]: t["deleted_at"] is not None for t in tasks} == {"keep": False, "drop": True}


async def test_calls_per_minute_are_limited(client: AsyncClient, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "companion_calls_per_minute", 2)
    await onboard(client)

    async def say() -> int:
        body = {"request_id": str(uuid.uuid4()), "text": "drank a glass of water"}
        return (await client.post("/api/v1/companion/text", json=body)).status_code

    codes = [await say() for _ in range(3)]
    # The third can only pass if the minute turned over between calls.
    assert codes[:2] == [200, 200] and codes[2] == 429, codes


def recording(container: str, codec: str, seconds: float) -> bytes:
    """A silent clip encoded the way browsers record."""
    out = io.BytesIO()
    with av.open(out, "w", format=container) as media:
        stream = media.add_stream(codec, rate=48000)
        stream.codec_context.layout = "mono"
        for start in range(0, round(48000 * seconds), 960):
            frame = av.AudioFrame(format="s16", layout="mono", samples=960)
            frame.planes[0].update(bytes(frame.planes[0].buffer_size))
            frame.sample_rate, frame.pts = 48000, start
            media.mux(stream.encode(frame))
        media.mux(stream.encode(None))
    return out.getvalue()


@pytest.mark.parametrize(
    ("container", "codec"), [("webm", "libopus"), ("mp4", "aac"), ("ogg", "libopus")]
)
def test_length_is_measured_from_the_audio_itself(container: str, codec: str) -> None:
    assert duration.seconds_of(wav(8)) == 8.0
    assert duration.seconds_of(recording(container, codec, 12)) == pytest.approx(12, abs=0.1)


@pytest.mark.parametrize("data", [b"one", b"RIFF0000WAVEjunk", wav(0), wav(32)])
def test_unreadable_empty_or_long_audio_is_refused(data: bytes) -> None:
    with pytest.raises(BadAudioError):
        duration.seconds_of(data)


async def test_voice_time_is_the_measured_length_and_refunded_on_failure(
    client: AsyncClient, monkeypatch
) -> None:
    monkeypatch.setattr(get_settings(), "voice_seconds_per_day", 10)
    await onboard(client)

    async def voice(seconds: float) -> dict:
        res = await client.post(
            "/api/v1/companion/transcribe",
            data={"request_id": str(uuid.uuid4()), "seconds": "0"},  # no longer read
            files={"audio": ("a", wav(seconds), "audio/wav")},
        )
        assert res.status_code == 200, res.text
        return res.json()

    async def down(*args: object, **kwargs: object) -> None:
        raise sarvam.SarvamError("down")

    assert (await voice(11))["reply"]["outcome"] == "quota_exceeded"
    with monkeypatch.context() as broken:
        broken.setattr(sarvam, "transcribe", down)
        assert (await voice(8))["reply"]["outcome"] == "failed"
    assert (await voice(2))["transcript"]  # 2 s costs 2 s
    assert (await voice(8))["transcript"]
    assert (await voice(1))["reply"]["outcome"] == "quota_exceeded"


async def test_large_amounts_are_accepted_and_negative_money_is_not(client: AsyncClient) -> None:
    await onboard(client)
    spend = {"label": "house", "category": "other", "date": str(TODAY)}
    big = await run(client, "expense.add", amount_minor=750_000_000, **spend)
    assert big["outcome"] == "executed", big
    for amount in (-100, 0):
        rejected(await run(client, "expense.add", amount_minor=amount, **spend), "invalid_args")
    assert (await run(client, "water.add", glasses=45))["outcome"] == "executed"
    assert (await run(client, "steps.add", count=150_000))["outcome"] == "executed"


async def test_voice_quota_day_is_utc(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    res = await client.post(
        "/api/v1/companion/transcribe",
        data={"request_id": str(uuid.uuid4())},
        files={"audio": ("a", wav(2), "audio/wav")},
    )
    assert res.status_code == 200
    async with db() as session:
        query = select(RateLimit.window_start).where(RateLimit.bucket == "voice")
        start = (await session.scalars(query)).one()
    assert (start.hour, start.minute) == (0, 0)


async def test_no_database_connection_is_held_during_model_calls(
    client: AsyncClient, db: Sessions, monkeypatch
) -> None:
    await onboard(client)
    pool = db.kw["bind"].sync_engine.pool
    out, held = [0], []
    event.listen(pool, "checkout", lambda *_: out.__setitem__(0, out[0] + 1))
    event.listen(pool, "checkin", lambda *_: out.__setitem__(0, out[0] - 1))
    for name in ("triage", "complete"):
        real = getattr(sarvam, name)

        async def watched(*args, _real=real, **kwargs):
            held.append(out[0])
            return await _real(*args, **kwargs)

        monkeypatch.setattr(sarvam, name, watched)
    for text in ("drank a glass of water", "make it two"):
        body = {"request_id": str(uuid.uuid4()), "session_id": "session-1", "text": text}
        assert (await client.post("/api/v1/companion/text", json=body)).status_code == 200
    assert held and set(held) == {0}, held


async def test_deleted_accounts_are_erased_after_ninety_days(
    client: AsyncClient, db: Sessions
) -> None:
    await onboard(client)
    await run(client, "note.add", text="private")
    body = {"password": PASSWORD}
    assert (await client.request("DELETE", "/api/v1/privacy/account", json=body)).status_code == 204

    async with db() as session:
        assert await purge_deleted_accounts(session) == 0  # not yet due
        await session.execute(update(User).values(deleted_at=utcnow() - timedelta(days=91)))
        await session.commit()
        assert await purge_deleted_accounts(session) == 1
        for model in (User, Note, ToolExecution, CompanionTurn, DailyActivity):
            assert not (await session.scalars(select(model))).all(), model
