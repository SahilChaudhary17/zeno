"""Analytics, attribution and the admin reports."""

from httpx import AsyncClient
from sqlalchemy import select

from app.custom_types.telemetry import TouchIn, parse_event
from app.orm.models import AdminAuditLog, AttributionTouch, ClientError, TelemetryEvent, User
from app.services.telemetry.channels import classify
from tests.conftest import Sessions

PASSWORD = "Str0ng!pass"
CAMPAIGN = {"source": "Sarvam", "medium": "referral", "campaign": "yearend_hackathon"}


async def sign_up(client: AsyncClient, email: str = "a@example.com", **extra: object) -> None:
    body = {"email": email, "password": PASSWORD, "accept_terms": True, "age_confirmed": True}
    response = await client.post("/api/v1/auth/signup", json={**body, **extra})
    assert response.status_code == 201, response.text


def batch(*events: dict[str, object], **extra: object) -> dict[str, object]:
    return {"session_id": "0f0f0f0f-0000", "events": list(events), **extra}


PAGE = {"id": "aaaaaaaa-1", "name": "page_viewed", "props": {"page": "/wallet"}}


def test_channels_and_cleaning() -> None:
    cases = {
        "Direct": TouchIn(),
        "Organic Search": TouchIn(referrer="www.google.co.in"),
        "Organic Social": TouchIn(referrer="t.co"),
        "Paid Search": TouchIn(source="google", medium="cpc"),
        "Email": TouchIn(source="news", medium="email"),
        "Referral": TouchIn(source="sarvam", medium="referral"),
        "AI Assistant": TouchIn(referrer="chatgpt.com"),
        "Unassigned": TouchIn(source="poster"),
    }
    assert {name: classify(raw).channel for name, raw in cases.items()} == {n: n for n in cases}
    dirty = classify(TouchIn(source="someone@example.com", campaign="my <secret> note"))
    assert dirty.source is None and dirty.campaign is None


def test_only_listed_events_pass() -> None:
    assert parse_event(PAGE)
    assert parse_event({**PAGE, "name": "note_written"}) is None
    assert parse_event({**PAGE, "props": {"page": "/wallet", "text": "hello"}}) is None
    assert parse_event({**PAGE, "props": {"page": "/wallet?id=4"}}) is None


async def test_nothing_is_tied_to_an_account_without_consent(
    client: AsyncClient, db: Sessions
) -> None:
    await sign_up(client, attribution=CAMPAIGN)
    sent = await client.post("/api/v1/telemetry/batch", json=batch(PAGE))
    assert sent.status_code == 204
    async with db() as session:
        assert not (await session.scalars(select(TelemetryEvent))).all()
        [row] = (await session.scalars(select(AttributionTouch))).all()
    assert (row.kind, row.source, row.actor_id, row.visitor_id) == ("signup", "sarvam", None, None)


async def test_consent_stores_events_once_and_withdrawal_drops_them(
    client: AsyncClient, db: Sessions
) -> None:
    await sign_up(client, analytics_consent=True)
    body = batch(PAGE, touches={"first": CAMPAIGN, "last": {}})
    for _ in range(2):  # a retry adds nothing
        assert (await client.post("/api/v1/telemetry/batch", json=body)).status_code == 204
    async with db() as session:
        events = (await session.scalars(select(TelemetryEvent))).all()
        assert [e.name for e in events].count("page_viewed") == 1
    export = (await client.get("/api/v1/privacy/export")).json()
    assert {t["kind"] for t in export["data"]["attribution"]} == {"first", "last"}

    off = await client.patch("/api/v1/me/settings", json={"telemetry_consent": False})
    assert off.status_code == 200
    async with db() as session:
        assert not (await session.scalars(select(TelemetryEvent))).all()


async def test_error_reports_are_blanked(client: AsyncClient, db: Sessions) -> None:
    report = {"message": 'Bad value "buy milk" for a@b.com at 4111111', "route": "/wallet"}
    assert (await client.post("/api/v1/telemetry/error", json=report)).status_code == 204
    async with db() as session:
        [row] = (await session.scalars(select(ClientError))).all()
    assert "milk" not in row.message and "@" not in row.message and "4111" not in row.message


async def test_admin_reports(client: AsyncClient, db: Sessions) -> None:
    for _ in range(2):  # the same visitor, source and day is counted once
        await client.post("/api/v1/telemetry/visit", json=CAMPAIGN)
    await sign_up(client, "person@example.com", attribution=CAMPAIGN)
    assert (await client.get("/api/v1/admin/health")).status_code == 403

    client.cookies.clear()
    await sign_up(client, "boss@example.com")
    async with db() as session:
        boss = await session.scalar(select(User).where(User.email == "boss@example.com"))
        assert boss
        boss.role = "admin"
        await session.commit()

    sent = await client.post(
        "/api/v1/companion/text",
        json={"request_id": "0f0f0f0f-1111-4222-8333-444455556666", "text": "add 20 for tea"},
    )
    assert sent.status_code == 200, sent.text
    report = (await client.get("/api/v1/admin/acquisition")).json()
    [campaign] = [c for c in report["campaigns"] if c["source"] == "sarvam"]
    assert (campaign["visits"], campaign["signups"]) == (1, 1)
    said = (await client.get("/api/v1/admin/companion")).json()
    assert said["turns"] == 1 and said["outcomes"]
    assert "tea" not in str(said)  # results only, never the words
    for name in ("overview", "product", "health"):
        response = await client.get(f"/api/v1/admin/{name}")
        assert response.status_code == 200, response.text
    async with db() as session:
        assert len((await session.scalars(select(AdminAuditLog))).all()) == 5


async def test_a_bug_said_to_zeno_reaches_the_admin_without_a_name(
    client: AsyncClient, db: Sessions
) -> None:
    await sign_up(client)
    sent = await client.post(
        "/api/v1/companion/text",
        json={
            "request_id": "0f0f0f0f-1111-4222-8333-999999999999",
            "text": "Hey Zeno, report a bug: the calendar will not scroll",
        },
    )
    assert [e["tool"] for e in sent.json()["executed"]] == ["report.send"], sent.text
    async with db() as session:
        user = await session.scalar(select(User))
        assert user
        user.role = "admin"
        await session.commit()
    [report] = (await client.get("/api/v1/admin/health")).json()["reports"]
    assert (report["kind"], report["message"]) == ("bug", "the calendar will not scroll")
    assert "example.com" not in str(report)
