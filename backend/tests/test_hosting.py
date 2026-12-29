"""Safeguards for a public deployment: limits across all users, cron purge, database URLs."""

from types import SimpleNamespace

import pytest
from httpx import AsyncClient

from app.configs.settings import get_settings
from app.orm.url import engine_args
from app.services.sarvam import client as sarvam
from tests.conftest import wav


def signup(email: str) -> dict[str, object]:
    return {
        "email": email,
        "password": "Correct horse battery 1",
        "display_name": "Test",
        "country": "IN",
        "timezone": "Asia/Kolkata",
        "accept_terms": True,
        "age_confirmed": True,
    }


async def join(client: AsyncClient, email: str = "a@example.com") -> int:
    return (await client.post("/api/v1/auth/signup", json=signup(email))).status_code


async def say(client: AsyncClient, request_id: str) -> dict[str, str]:
    body = {"request_id": request_id, "text": "add a task to call mum"}
    return (await client.post("/api/v1/companion/text", json=body)).json()


async def test_signups_are_capped_per_day(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "signups_per_day", 1)
    assert await join(client) == 201
    refused = await client.post("/api/v1/auth/signup", json=signup("b@example.com"))
    assert (refused.status_code, refused.json()["error"]["code"]) == (429, "signups_full")


async def test_companion_calls_are_capped_across_users(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "global_companion_calls_per_day", 1)
    await join(client)
    assert (await say(client, "request-0001"))["outcome"] == "executed"
    client.cookies.clear()
    await join(client, "b@example.com")
    assert (await say(client, "request-0002"))["outcome"] == "quota_exceeded"


async def test_global_voice_cap_costs_the_user_nothing(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "voice_seconds_per_day", 10)
    monkeypatch.setattr(get_settings(), "global_voice_seconds_per_day", 5)
    await join(client)

    async def speak(seconds: float, request_id: str) -> dict[str, object]:
        response = await client.post(
            "/api/v1/companion/transcribe",
            data={"request_id": request_id},
            files={"audio": ("clip.wav", wav(seconds), "audio/wav")},
        )
        return response.json()

    refused = await speak(8, "request-0001")
    assert refused["reply"]["outcome"] == "quota_exceeded"  # type: ignore[index]
    monkeypatch.setattr(get_settings(), "global_voice_seconds_per_day", 100)
    assert (await speak(10, "request-0002"))["transcript"]  # the user's 10 s are all there


async def test_sarvam_out_of_credit_reads_as_busy(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broke(_: str) -> dict[str, float]:
        raise sarvam.SarvamError("triage failed", SimpleNamespace(status_code=402))  # type: ignore[arg-type]

    monkeypatch.setattr(sarvam, "triage", broke)
    await join(client)
    assert "very busy" in (await say(client, "request-0001"))["reply_text"]


async def test_cron_purge_needs_the_secret(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def purge(secret: str) -> int:
        headers = {"Authorization": f"Bearer {secret}"}
        return (await client.get("/api/v1/cron/purge", headers=headers)).status_code

    monkeypatch.setattr(get_settings(), "cron_secret", None)
    assert await purge("None") == 401
    monkeypatch.setattr(get_settings(), "cron_secret", "s3cret")
    assert await purge("wrong") == 401
    assert await purge("s3cret") == 204


def test_neon_url_is_accepted_as_given() -> None:
    url, connect_args = engine_args(
        "postgresql://u:p%40ss@ep-x-pooler.example.neon.tech/db?sslmode=require&channel_binding=require"
    )
    assert url.drivername == "postgresql+asyncpg"
    assert url.password == "p@ss" and not url.query
    assert connect_args["ssl"] and connect_args["statement_cache_size"] == 0


def test_mysql_url_is_refused() -> None:
    with pytest.raises(RuntimeError, match="Postgres"):
        engine_args("mysql+aiomysql://root:root@localhost:3306/zeno")
