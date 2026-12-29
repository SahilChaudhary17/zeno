"""Sign in with Google end to end, against a stand-in for Google that signs real ID tokens and
checks PKCE, the client secret and the redirect URI the way Google does."""

import base64
import hashlib
import json
import secrets
import time
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import httpx
import jwt
import pytest
from conftest import Sessions
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import AsyncClient, Response
from jwt.algorithms import RSAAlgorithm
from sqlalchemy import func, select, update
from test_auth import PASSWORD, SIGNUP, login, signup

from app.configs.settings import get_settings
from app.orm.models import OAuthFlow, User, UserIdentity, utcnow
from app.services.auth import google

CLIENT_ID = "zeno-test.apps.googleusercontent.com"
CLIENT_SECRET = "test-secret"
ORIGIN = "https://test"
NEW_USER = {
    "display_name": "Sam",
    "country": "IN",
    "timezone": "Asia/Kolkata",
    "accept_terms": True,
    "age_confirmed": True,
}


class FakeGoogle:
    """Google's authorization, token and keys endpoints, in memory."""

    def __init__(self) -> None:
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.kid = "key-1"
        self.account: dict[str, Any] = {
            "sub": "google-111",
            "email": "sam@gmail.com",
            "email_verified": True,
            "name": "Sam Rao",
        }
        self.codes: dict[str, tuple[dict[str, str], dict[str, Any]]] = {}
        self.token_status = 200

    def approve(self, auth_url: str, **claims: Any) -> dict[str, str]:
        """The person picks their account: the query Google sends back to the callback."""
        params = {k: v[0] for k, v in parse_qs(urlparse(auth_url).query).items()}
        code = secrets.token_urlsafe(16)
        self.codes[code] = (params, claims)
        return {"state": params["state"], "code": code, "iss": "https://accounts.google.com"}

    def _id_token(self, params: dict[str, str], extra: dict[str, Any]) -> str:
        key = extra.pop("_key", self.key)  # another key: a forged signature
        now = int(time.time())
        claims = {
            "iss": "https://accounts.google.com",
            "aud": CLIENT_ID,
            "azp": CLIENT_ID,
            "iat": now,
            "exp": now + 3600,
            "nonce": params["nonce"],
            **self.account,
            **extra,
        }
        return jwt.encode(claims, key, algorithm="RS256", headers={"kid": self.kid})

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/certs"):
            jwk = json.loads(RSAAlgorithm.to_jwk(self.key.public_key()))
            return httpx.Response(200, json={"keys": [jwk | {"kid": self.kid, "alg": "RS256"}]})
        form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        found = self.codes.pop(form.get("code", ""), None)
        if self.token_status != 200 or found is None:
            return httpx.Response(self.token_status if found else 400, json={"error": "x"})
        params, extra = found
        digest = hashlib.sha256(form["code_verifier"].encode()).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
        valid = (
            form["client_secret"] == CLIENT_SECRET
            and form["client_id"] == CLIENT_ID
            and form["redirect_uri"] == params["redirect_uri"]
            and challenge == params["code_challenge"]
        )
        if not valid:
            return httpx.Response(400, json={"error": "invalid_grant"})
        return httpx.Response(200, json={"id_token": self._id_token(params, dict(extra))})


@pytest.fixture
def fake_google(monkeypatch: pytest.MonkeyPatch) -> FakeGoogle:
    fake = FakeGoogle()
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", CLIENT_ID)
    monkeypatch.setattr(settings, "google_client_secret", CLIENT_SECRET)
    monkeypatch.setattr(settings, "public_origin", ORIGIN)
    monkeypatch.setattr(
        google, "_http", lambda: httpx.AsyncClient(transport=httpx.MockTransport(fake.handle))
    )
    monkeypatch.setattr(google, "_cache", google._KeyCache(keys={}, fetched_at=0.0))
    return fake


async def start(client: AsyncClient, intent: str = "signin") -> Response:
    return await client.get(f"/api/v1/auth/google/start?intent={intent}")


async def google_round(
    client: AsyncClient, fake: FakeGoogle, intent: str = "signin", **claims: Any
) -> str:
    """Start, pick the account at Google, come back: the app path the browser lands on."""
    started = await start(client, intent)
    assert started.status_code == 303, started.text
    query = fake.approve(started.headers["location"], **claims)
    return await callback(client, query)


async def callback(client: AsyncClient, query: dict[str, str]) -> str:
    res = await client.get(f"/api/v1/auth/google/callback?{urlencode(query)}")
    assert res.status_code == 303
    assert res.headers["cache-control"] == "no-store"
    location = res.headers["location"]
    assert location.startswith(ORIGIN)
    return location.removeprefix(ORIGIN)


async def google_signup(client: AsyncClient, fake: FakeGoogle) -> Response:
    assert await google_round(client, fake) == "/signup/google"
    res = await client.post("/api/v1/auth/google/signup", json=NEW_USER)
    assert res.status_code == 201, res.text
    return res


async def methods(client: AsyncClient) -> dict[str, Any]:
    return (await client.get("/api/v1/me/sign-in-methods")).json()


# --- the redirect to Google --------------------------------------------------------------------


async def test_start_sends_a_pkce_request_with_fresh_secrets(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    first, second = await start(client), await start(client)

    query = parse_qs(urlparse(first.headers["location"]).query)
    assert query["client_id"] == [CLIENT_ID]
    assert query["redirect_uri"] == [f"{ORIGIN}/api/v1/auth/google/callback"]
    assert query["scope"] == ["openid email profile"]  # no calendar, no photo
    assert query["code_challenge_method"] == ["S256"]
    assert query["prompt"] == ["select_account"]
    assert "claims" not in query
    other = parse_qs(urlparse(second.headers["location"]).query)
    assert query["state"] != other["state"] and query["nonce"] != other["nonce"]
    cookie = first.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie
    assert "path=/api/v1" in cookie


async def test_start_without_keys_says_unavailable(client: AsyncClient) -> None:
    res = await start(client)
    assert res.headers["location"].endswith("/login?google_error=unavailable")


async def test_link_and_confirm_need_a_signed_in_user(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    for intent in ("link", "reauth"):
        assert (await start(client, intent)).headers["location"].endswith("/login")


async def test_starts_are_capped_across_everyone(
    client: AsyncClient, fake_google: FakeGoogle, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "google_starts_per_day", 1)
    assert (await start(client)).headers["location"].startswith("https://accounts.google.com")
    assert (await start(client)).headers["location"].endswith("/login?google_error=busy")


# --- new accounts ------------------------------------------------------------------------------


async def test_new_google_user_finishes_signing_up(
    client: AsyncClient, fake_google: FakeGoogle, db: Sessions
) -> None:
    assert await google_round(client, fake_google) == "/signup/google"
    pending = (await client.get("/api/v1/auth/google/pending")).json()
    assert pending == {"kind": "signup", "email": "sam@gmail.com", "name": "Sam Rao"}

    res = await client.post("/api/v1/auth/google/signup", json=NEW_USER)

    assert res.status_code == 201
    user = res.json()["user"]
    assert (user["email"], user["display_name"], user["currency"]) == (
        "sam@gmail.com",
        "Sam",
        "INR",
    )
    assert user["onboarded"] is False
    assert (await client.get("/api/v1/me")).status_code == 200
    assert await methods(client) == {
        "password": False,
        "google_email": "sam@gmail.com",
        "google_available": True,
    }
    async with db() as session:
        row = await session.scalar(select(User))
        assert row is not None and row.password_hash is None
    # The step is used up.
    again = await client.post("/api/v1/auth/google/signup", json=NEW_USER)
    assert again.json()["error"]["code"] == "google_expired"


async def test_signup_email_comes_from_google_only(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await google_round(client, fake_google)
    res = await client.post(
        "/api/v1/auth/google/signup", json=NEW_USER | {"email": "someone@else.com"}
    )
    assert res.status_code == 422


@pytest.mark.parametrize("missing", ["accept_terms", "age_confirmed"])
async def test_google_signup_still_needs_terms_and_age(
    client: AsyncClient, fake_google: FakeGoogle, missing: str
) -> None:
    await google_round(client, fake_google)
    res = await client.post("/api/v1/auth/google/signup", json=NEW_USER | {missing: False})
    assert res.status_code == 422


async def test_returning_google_user_goes_straight_in(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await google_signup(client, fake_google)
    await client.post("/api/v1/auth/logout")
    assert (await client.get("/api/v1/me")).status_code == 401

    assert await google_round(client, fake_google) == "/"

    assert (await client.get("/api/v1/me")).json()["user"]["email"] == "sam@gmail.com"


async def test_same_google_account_is_matched_by_id_not_email(
    client: AsyncClient, fake_google: FakeGoogle, db: Sessions
) -> None:
    await google_signup(client, fake_google)
    await client.post("/api/v1/auth/logout")

    # The Google account changed its address: still the same person.
    assert await google_round(client, fake_google, email="sam.rao@gmail.com") == "/"
    async with db() as session:
        identity = await session.scalar(select(UserIdentity))
        assert identity is not None and identity.email == "sam.rao@gmail.com"


async def test_password_login_does_not_work_without_a_password(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await google_signup(client, fake_google)
    await client.post("/api/v1/auth/logout")
    res = await login(client, password="anything", email="sam@gmail.com")
    assert res.json()["error"]["code"] == "invalid_credentials"


# --- an existing account with the same email ---------------------------------------------------


async def test_matching_email_links_only_after_its_password(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await signup(client)
    await client.post("/api/v1/auth/logout")
    fake_google.account["email"] = SIGNUP["email"]

    assert await google_round(client, fake_google) == "/login/google"
    assert (await client.get("/api/v1/me")).status_code == 401  # not signed in by email alone
    pending = (await client.get("/api/v1/auth/google/pending")).json()
    assert pending["kind"] == "link" and pending["email"] == SIGNUP["email"]

    wrong = await client.post("/api/v1/auth/google/link", json={"password": "nope-nope"})
    assert wrong.json()["error"]["code"] == "invalid_credentials"
    right = await client.post("/api/v1/auth/google/link", json={"password": PASSWORD})

    assert right.status_code == 200
    assert right.json()["user"]["email"] == SIGNUP["email"]
    assert (await methods(client))["google_email"] == SIGNUP["email"]
    await client.post("/api/v1/auth/logout")
    assert await google_round(client, fake_google) == "/"


async def test_link_password_guesses_share_the_login_lockout(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await signup(client)
    await client.post("/api/v1/auth/logout")
    fake_google.account["email"] = SIGNUP["email"]
    await google_round(client, fake_google)

    codes = [
        (await client.post("/api/v1/auth/google/link", json={"password": "wrong-one"})).status_code
        for _ in range(6)
    ]

    assert codes == [401] * 5 + [429]
    right = await client.post("/api/v1/auth/google/link", json={"password": PASSWORD})
    assert right.status_code == 429


async def test_closed_account_cannot_sign_in_with_google(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await signup(client)
    await client.request("DELETE", "/api/v1/privacy/account", json={"password": PASSWORD})
    fake_google.account["email"] = SIGNUP["email"]
    assert await google_round(client, fake_google) == "/login?google_error=closed"


# --- guardrails on Google's answer -------------------------------------------------------------


async def test_callback_from_another_browser_is_refused(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    started = await start(client)
    query = fake_google.approve(started.headers["location"])
    client.cookies.delete("zeno_google", path="/api/v1")  # an attacker's link, opened by a victim

    assert await callback(client, query) == "/login?google_error=expired"
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_state_is_single_use(client: AsyncClient, fake_google: FakeGoogle) -> None:
    started = await start(client)
    query = fake_google.approve(started.headers["location"])
    assert await callback(client, query) == "/signup/google"
    assert await callback(client, query) == "/login?google_error=expired"


async def test_unknown_state_is_refused(client: AsyncClient, fake_google: FakeGoogle) -> None:
    await start(client)
    assert (
        await callback(client, {"state": "made-up", "code": "x"}) == "/login?google_error=expired"
    )


async def test_old_flow_is_refused(
    client: AsyncClient, fake_google: FakeGoogle, db: Sessions
) -> None:
    started = await start(client)
    query = fake_google.approve(started.headers["location"])
    async with db() as session:
        await session.execute(update(OAuthFlow).values(expires_at=utcnow() - timedelta(seconds=1)))
        await session.commit()
    assert await callback(client, query) == "/login?google_error=expired"


async def test_cancel_at_google(client: AsyncClient, fake_google: FakeGoogle) -> None:
    started = await start(client)
    state = fake_google.approve(started.headers["location"])["state"]
    assert (
        await callback(client, {"state": state, "error": "access_denied"})
        == "/login?google_error=cancelled"
    )


async def test_answer_from_another_issuer_is_refused(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    started = await start(client)
    query = fake_google.approve(started.headers["location"]) | {"iss": "https://evil.example"}
    assert await callback(client, query) == "/login?google_error=failed"


async def test_refused_code_fails(client: AsyncClient, fake_google: FakeGoogle) -> None:
    fake_google.token_status = 400
    assert await google_round(client, fake_google) == "/login?google_error=failed"


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "someone-elses-client"},
        {"azp": "someone-elses-client"},
        {"iss": "https://evil.example"},
        {"nonce": "replayed"},
        {"exp": int(time.time()) - 3600},
        {"_key": rsa.generate_private_key(public_exponent=65537, key_size=2048)},
    ],
    ids=["audience", "authorized-party", "issuer", "nonce", "expired", "signature"],
)
async def test_bad_id_tokens_are_refused(
    client: AsyncClient, fake_google: FakeGoogle, claims: dict[str, Any]
) -> None:
    assert await google_round(client, fake_google, **claims) == "/login?google_error=failed"
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_unverified_google_email_is_refused(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    landed = await google_round(client, fake_google, email_verified=False)
    assert landed == "/login?google_error=unverified"


async def test_pending_step_expires(
    client: AsyncClient, fake_google: FakeGoogle, db: Sessions
) -> None:
    await google_round(client, fake_google)
    async with db() as session:
        await session.execute(update(OAuthFlow).values(expires_at=utcnow() - timedelta(seconds=1)))
        await session.commit()
    res = await client.get("/api/v1/auth/google/pending")
    assert res.status_code == 410
    signup_res = await client.post("/api/v1/auth/google/signup", json=NEW_USER)
    assert signup_res.json()["error"]["code"] == "google_expired"


# --- linking from Profile, and unlinking -------------------------------------------------------


async def test_link_from_profile(client: AsyncClient, fake_google: FakeGoogle) -> None:
    await signup(client)
    assert await google_round(client, fake_google, "link") == "/profile?google=linked"
    assert (await methods(client))["google_email"] == "sam@gmail.com"  # may differ from Zeno's


async def test_google_account_of_someone_else_cannot_be_linked(
    client: AsyncClient, fake_google: FakeGoogle, db: Sessions
) -> None:
    await google_signup(client, fake_google)
    await client.post("/api/v1/auth/logout")
    await signup(client)
    assert await google_round(client, fake_google, "link") == "/profile?google_error=taken"


async def test_link_needs_the_user_who_started_it(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await signup(client)
    started = await start(client, "link")
    query = fake_google.approve(started.headers["location"])
    await client.post("/api/v1/auth/logout")
    assert await callback(client, query) == "/profile?google_error=expired"


async def test_unlink_needs_a_password(client: AsyncClient, fake_google: FakeGoogle) -> None:
    await google_signup(client, fake_google)
    res = await client.request("DELETE", "/api/v1/auth/google", json={"password": "whatever"})
    assert res.json()["error"]["code"] == "password_required"
    assert (await methods(client))["google_email"] == "sam@gmail.com"


async def test_unlink_with_the_password(client: AsyncClient, fake_google: FakeGoogle) -> None:
    await signup(client)
    await google_round(client, fake_google, "link")

    wrong = await client.request("DELETE", "/api/v1/auth/google", json={"password": "wrong-one"})
    assert wrong.json()["error"]["code"] == "wrong_password"
    res = await client.request("DELETE", "/api/v1/auth/google", json={"password": PASSWORD})

    assert res.status_code == 204
    assert (await methods(client))["google_email"] is None


# --- a first password, and deleting the account ------------------------------------------------


async def test_first_password_needs_a_fresh_google_confirmation(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await google_signup(client, fake_google)
    body = {"new_password": "a-new-password"}

    refused = await client.post("/api/v1/me/password", json=body)
    assert refused.json()["error"]["code"] == "google_confirm_required"

    started = await start(client, "reauth")
    assert "auth_time" in parse_qs(urlparse(started.headers["location"]).query)["claims"][0]
    query = fake_google.approve(started.headers["location"])
    assert await callback(client, query) == "/profile?google=confirmed"
    assert (await client.post("/api/v1/me/password", json=body)).status_code == 204

    assert (await methods(client))["password"] is True
    await client.post("/api/v1/auth/logout")
    assert (
        await login(client, password="a-new-password", email="sam@gmail.com")
    ).status_code == 200


async def test_confirmation_is_single_use(client: AsyncClient, fake_google: FakeGoogle) -> None:
    await google_signup(client, fake_google)
    await google_round(client, fake_google, "reauth")
    await client.post("/api/v1/me/password", json={"new_password": "a-new-password"})
    # Now there is a password: changing it again needs the current one.
    res = await client.post("/api/v1/me/password", json={"new_password": "another-one"})
    assert res.json()["error"]["code"] == "wrong_password"


async def test_confirmation_must_be_the_linked_google_account(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await google_signup(client, fake_google)
    landed = await google_round(client, fake_google, "reauth", sub="google-999")
    assert landed == "/profile?google_error=mismatch"
    res = await client.post("/api/v1/me/password", json={"new_password": "a-new-password"})
    assert res.json()["error"]["code"] == "google_confirm_required"


async def test_old_google_sign_in_does_not_confirm(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await google_signup(client, fake_google)
    an_hour_ago = int(time.time()) - 3600
    landed = await google_round(client, fake_google, "reauth", auth_time=an_hour_ago)
    assert landed == "/profile?google_error=stale"


async def test_confirmation_expires(
    client: AsyncClient, fake_google: FakeGoogle, db: Sessions
) -> None:
    await google_signup(client, fake_google)
    await google_round(client, fake_google, "reauth")
    async with db() as session:
        await session.execute(update(OAuthFlow).values(expires_at=utcnow() - timedelta(seconds=1)))
        await session.commit()
    res = await client.post("/api/v1/me/password", json={"new_password": "a-new-password"})
    assert res.json()["error"]["code"] == "google_confirm_required"


async def test_google_only_account_deletes_with_its_new_password(
    client: AsyncClient, fake_google: FakeGoogle
) -> None:
    await google_signup(client, fake_google)
    refused = await client.request("DELETE", "/api/v1/privacy/account", json={"password": "x"})
    assert refused.json()["error"]["code"] == "password_required"

    await google_round(client, fake_google, "reauth")
    await client.post("/api/v1/me/password", json={"new_password": "a-new-password"})
    res = await client.request(
        "DELETE", "/api/v1/privacy/account", json={"password": "a-new-password"}
    )

    assert res.status_code == 204
    assert await google_round(client, fake_google) == "/login?google_error=closed"


async def test_export_has_no_secrets(
    client: AsyncClient, fake_google: FakeGoogle, db: Sessions
) -> None:
    await google_signup(client, fake_google)
    await start(client, "reauth")  # leaves a flow with a verifier and nonce
    data = (await client.get("/api/v1/privacy/export")).json()
    assert "oauth_flows" not in data["data"]
    assert data["data"]["user_identities"][0]["email"] == "sam@gmail.com"
    assert "password_hash" not in data["account"]
    async with db() as session:
        assert await session.scalar(select(func.count()).select_from(OAuthFlow)) == 1
