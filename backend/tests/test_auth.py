from datetime import timedelta
from typing import Any

import pytest
from conftest import Sessions
from httpx import AsyncClient, Response
from sqlalchemy import select, update

from app.orm.models import LoginAttempt, User, UserSession, utcnow
from app.services.auth.service import LOGIN_WINDOW

PASSWORD = "Correct-horse-battery1"
SIGNUP: dict[str, Any] = {
    "email": "alex@example.com",
    "password": PASSWORD,
    "display_name": "Alex",
    "country": "IN",
    "timezone": "Asia/Kolkata",
    "accept_terms": True,
    "age_confirmed": True,
}


async def signup(client: AsyncClient, **overrides: Any) -> Response:
    return await client.post("/api/v1/auth/signup", json=SIGNUP | overrides)


async def login(client: AsyncClient, password: str = PASSWORD, email: str = "") -> Response:
    body = {"email": email or SIGNUP["email"], "password": password}
    return await client.post("/api/v1/auth/login", json=body)


async def test_signup_logs_in_and_derives_currency(client: AsyncClient, db: Sessions) -> None:
    res = await signup(client, email="  Alex@Example.com ")

    assert res.status_code == 201
    user = res.json()["user"]
    assert (user["email"], user["currency"], user["locale"]) == ("alex@example.com", "INR", "en-IN")
    assert user["telemetry_consent"] is False
    assert "password" not in res.text
    cookie = res.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("httponly", "secure", "samesite=lax"))

    me = await client.get("/api/v1/me")
    assert me.status_code == 200
    assert me.json()["settings"]["close_day_time"] == "21:00"

    async with db() as session:
        row = (await session.scalars(select(User))).one()
        token = (await session.scalars(select(UserSession.token_hash))).one()
    assert row.password_hash.startswith("scrypt$") and PASSWORD not in row.password_hash
    assert token != client.cookies["zeno_session"]


async def test_signup_rejects_a_taken_email(client: AsyncClient) -> None:
    await signup(client)
    res = await signup(client, email="ALEX@example.com")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "email_taken"


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"password": "short"},
        {"display_name": "   "},
        {"country": "XX"},
        {"timezone": "Mars/Olympus"},
        {"accept_terms": False},
        {"age_confirmed": False},
        {"currency": "USD"},
        {"role": "admin"},
    ],
)
async def test_signup_validation(client: AsyncClient, overrides: dict[str, Any]) -> None:
    res = await signup(client, **overrides)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "invalid_request"
    assert PASSWORD not in res.text


async def test_login_does_not_reveal_which_part_was_wrong(client: AsyncClient) -> None:
    await signup(client)
    client.cookies.clear()

    wrong_password = await login(client, password="nope-nope")
    unknown_email = await login(client, email="nobody@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert (await login(client)).status_code == 200
    assert (await client.get("/api/v1/me")).status_code == 200


async def test_login_locks_after_five_failures_then_expires(
    client: AsyncClient, db: Sessions
) -> None:
    await signup(client)
    for _ in range(5):
        assert (await login(client, password="wrong-password")).status_code == 401

    locked = await login(client)
    assert locked.status_code == 429
    assert locked.json()["error"]["code"] == "too_many_attempts"

    async with db() as session:
        past = utcnow() - LOGIN_WINDOW - timedelta(seconds=1)
        await session.execute(update(LoginAttempt).values(created_at=past))
        await session.commit()
    assert (await login(client)).status_code == 200


async def test_successful_login_resets_the_failure_count(client: AsyncClient) -> None:
    await signup(client)
    for _ in range(2):
        for _ in range(4):
            assert (await login(client, password="wrong-password")).status_code == 401
        assert (await login(client)).status_code == 200


async def test_logout_revokes_the_session_on_the_server(client: AsyncClient) -> None:
    await signup(client)
    token = client.cookies["zeno_session"]

    assert (await client.post("/api/v1/auth/logout")).status_code == 204
    assert "zeno_session" not in client.cookies

    client.cookies.set("zeno_session", token)  # replaying the old cookie must fail
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_logout_all_revokes_every_session(client: AsyncClient) -> None:
    await signup(client)
    first = client.cookies["zeno_session"]
    client.cookies.clear()
    await login(client)

    assert (await client.post("/api/v1/auth/logout-all")).status_code == 204

    client.cookies.set("zeno_session", first)
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_expired_session_is_rejected(client: AsyncClient, db: Sessions) -> None:
    await signup(client)
    async with db() as session:
        await session.execute(
            update(UserSession).values(expires_at=utcnow() - timedelta(seconds=1))
        )
        await session.commit()
    res = await client.get("/api/v1/me")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "not_authenticated"


@pytest.mark.parametrize("path", ["signup", "login", "logout", "logout-all"])
async def test_writes_need_the_csrf_header(client: AsyncClient, path: str) -> None:
    del client.headers["X-Zeno-CSRF"]
    res = await client.post(f"/api/v1/auth/{path}", json=SIGNUP)
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "csrf_failed"


async def test_countries(client: AsyncClient) -> None:
    res = await client.get("/api/v1/auth/countries")
    assert {"code": "US", "currency": "USD"} in res.json()
    assert {"code": "BG", "currency": "EUR"} in res.json()


async def test_nickname_is_set_and_cleared(client: AsyncClient) -> None:
    await client.post("/api/v1/auth/signup", json=SIGNUP)
    res = await client.patch("/api/v1/me/settings", json={"nickname": " Lex "})
    assert res.json()["user"]["nickname"] == "Lex"
    res = await client.patch("/api/v1/me/settings", json={"nickname": ""})
    assert res.json()["user"]["nickname"] is None


async def test_signup_needs_only_email_password_and_consent(client: AsyncClient) -> None:
    body = {
        "email": "new.person@example.com",
        "password": "Long-enough-1",
        "accept_terms": True,
        "age_confirmed": True,
    }
    res = await client.post("/api/v1/auth/signup", json=body)
    assert res.status_code == 201, res.text
    user = res.json()["user"]
    assert (user["display_name"], user["country"], user["onboarded"]) == ("new.person", "IN", False)
