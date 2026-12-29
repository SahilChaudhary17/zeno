"""The only module that talks to Google's OAuth: the authorization URL, the code exchange, the
ID token check, and refreshing or revoking a calendar grant. Knows nothing about Zeno accounts.
Never logs codes or tokens.

Authorization code flow with PKCE (S256), `state` and `nonce`. The ID token is checked in full
even though it comes straight from Google over TLS: signature against Google's published keys,
issuer, audience, authorized party, expiry, issue time and nonce.
"""

import base64
import hashlib
import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from secrets import compare_digest
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt

from app.configs.settings import get_settings

log = logging.getLogger("zeno.google")

ISSUERS = frozenset({"https://accounts.google.com", "accounts.google.com"})
SIGN_IN_SCOPES = "openid email profile"
CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar.readonly"
# Read-only, and the account it belongs to (the ID token says which one).
CALENDAR_SCOPES = f"openid email {CALENDAR_SCOPE}"
CALLBACK_PATH = "/api/v1/auth/google/callback"
_LEEWAY_SECONDS = 60  # clock drift between Google and us
_KEYS_MAX_AGE_SECONDS = 60 * 60
_TIMEOUT = httpx.Timeout(10.0)


class GoogleError(Exception):
    """Google refused, didn't answer, or sent something that doesn't check out."""


class GrantRevokedError(GoogleError):
    """The person removed Zeno's access at Google, or it expired: they must connect again."""


@dataclass(frozen=True)
class GoogleAccount:
    subject: str  # Google's permanent account ID
    email: str
    email_verified: bool
    name: str | None
    auth_time: datetime | None  # naive UTC; only sent once the app is verified with Google


@dataclass(frozen=True)
class GoogleGrant:
    """What a code was exchanged for."""

    account: GoogleAccount
    refresh_token: str | None  # only when offline access was asked for and given
    scopes: frozenset[str]


@dataclass
class _KeyCache:
    keys: dict[str, Any]
    fetched_at: float


_cache = _KeyCache(keys={}, fetched_at=0.0)


def configured() -> bool:
    settings = get_settings()
    return bool(settings.google_client_id and settings.google_client_secret)


def redirect_uri() -> str:
    """Fixed by config, never taken from the request, so it can't be steered elsewhere."""
    return get_settings().public_origin.rstrip("/") + CALLBACK_PATH


def code_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def authorization_url(
    state: str,
    verifier: str,
    nonce: str,
    *,
    scopes: str = SIGN_IN_SCOPES,
    ask_auth_time: bool = False,
    offline: bool = False,
) -> str:
    """`offline`: also ask for a refresh token, so Zeno can read later without the person."""
    settings = get_settings()
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": scopes,
        "state": state,
        "nonce": nonce,
        "code_challenge": code_challenge(verifier),
        "code_challenge_method": "S256",
        # Always show the account chooser, so a shared browser doesn't pick someone silently.
        "prompt": "select_account",
    }
    if offline:
        params["access_type"] = "offline"
        # Google only sends a refresh token on the consent screen.
        params["prompt"] = "consent select_account"
    if ask_auth_time:
        params["claims"] = '{"id_token":{"auth_time":{"essential":true}}}'
    return f"{settings.google_auth_endpoint}?{urlencode(params)}"


def _http() -> httpx.AsyncClient:
    """Tests swap this for a client on a mock transport."""
    return httpx.AsyncClient(timeout=_TIMEOUT)


async def _signing_key(kid: str) -> Any:
    """Google's public key `kid`, refetched when unknown (keys rotate) or an hour old."""
    stale = time.monotonic() - _cache.fetched_at > _KEYS_MAX_AGE_SECONDS
    if kid not in _cache.keys or stale:
        try:
            async with _http() as http:
                res = await http.get(get_settings().google_jwks_url)
            res.raise_for_status()
            jwks = jwt.PyJWKSet.from_dict(res.json())
        except (httpx.HTTPError, ValueError, jwt.PyJWKSetError) as exc:
            raise GoogleError("keys unavailable") from exc
        _cache.keys = {k.key_id: k.key for k in jwks.keys if k.key_id}
        _cache.fetched_at = time.monotonic()
    if kid not in _cache.keys:
        raise GoogleError("unknown signing key")
    return _cache.keys[kid]


async def _verified_claims(id_token: str, nonce: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        header = jwt.get_unverified_header(id_token)
    except jwt.InvalidTokenError as exc:
        raise GoogleError("malformed ID token") from exc
    if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
        raise GoogleError("unexpected ID token header")
    key = await _signing_key(header["kid"])
    try:
        claims: dict[str, Any] = jwt.decode(
            id_token,
            key,
            algorithms=["RS256"],
            audience=settings.google_client_id,
            leeway=_LEEWAY_SECONDS,
            options={"require": ["iss", "aud", "sub", "exp", "iat"]},
        )
    except jwt.InvalidTokenError as exc:
        raise GoogleError("ID token failed its checks") from exc
    if claims["iss"] not in ISSUERS:
        raise GoogleError("wrong issuer")
    if "azp" in claims and claims["azp"] != settings.google_client_id:
        raise GoogleError("wrong authorized party")
    if not compare_digest(str(claims.get("nonce", "")).encode(), nonce.encode()):
        raise GoogleError("nonce mismatch")
    return claims


async def exchange(code: str, verifier: str, nonce: str) -> GoogleGrant:
    """Trade the one-time code for the signed-in Google account, and any refresh token."""
    settings = get_settings()
    form = {
        "code": code,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": redirect_uri(),
        "grant_type": "authorization_code",
        "code_verifier": verifier,
    }
    try:
        async with _http() as http:
            res = await http.post(settings.google_token_endpoint, data=form)
    except httpx.HTTPError as exc:
        raise GoogleError("token endpoint unreachable") from exc
    if res.status_code != 200:
        log.warning("google token exchange refused: status %s", res.status_code)
        raise GoogleError("code refused")
    try:
        body = res.json()
        id_token = body["id_token"]
    except (ValueError, KeyError, TypeError) as exc:
        raise GoogleError("no ID token") from exc
    claims = await _verified_claims(id_token, nonce)
    email = claims.get("email")
    if not isinstance(email, str) or not email:
        raise GoogleError("no email")
    auth_time = claims.get("auth_time")
    account = GoogleAccount(
        subject=str(claims["sub"]),
        email=email.strip().lower(),
        email_verified=claims.get("email_verified") is True,
        name=(claims.get("name") or "").strip()[:80] or None,
        auth_time=(
            datetime.fromtimestamp(auth_time, UTC).replace(tzinfo=None)
            if isinstance(auth_time, int | float)
            else None
        ),
    )
    refresh = body.get("refresh_token")
    return GoogleGrant(
        account=account,
        refresh_token=refresh if isinstance(refresh, str) and refresh else None,
        scopes=frozenset(str(body.get("scope", "")).split()),
    )


async def access_token(refresh_token: str) -> str:
    """A short-lived access token from a stored refresh token. Used once, never stored."""
    settings = get_settings()
    form = {
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }
    try:
        async with _http() as http:
            res = await http.post(settings.google_token_endpoint, data=form)
    except httpx.HTTPError as exc:
        raise GoogleError("token endpoint unreachable") from exc
    if res.status_code == 400 and _error_code(res) == "invalid_grant":
        raise GrantRevokedError("refresh token no longer valid")
    if res.status_code != 200:
        log.warning("google token refresh refused: status %s", res.status_code)
        raise GoogleError("refresh refused")
    try:
        token = res.json()["access_token"]
    except (ValueError, KeyError, TypeError) as exc:
        raise GoogleError("no access token") from exc
    if not isinstance(token, str) or not token:
        raise GoogleError("no access token")
    return token


def _error_code(res: httpx.Response) -> str | None:
    try:
        error = res.json().get("error")
    except (ValueError, AttributeError):
        return None
    return error if isinstance(error, str) else None


async def revoke(token: str) -> None:
    """Withdraw a grant at Google. Best effort: a failure leaves it to expire unused."""
    try:
        async with _http() as http:
            res = await http.post(get_settings().google_revoke_endpoint, data={"token": token})
        if res.status_code not in (200, 400):  # 400: already revoked
            log.warning("google revoke refused: status %s", res.status_code)
    except httpx.HTTPError:
        log.warning("google revoke unreachable")
