"""Sign in, sign up and link with Google: what each step of the flow means for Zeno accounts.

Every flow is tied to the browser that started it by a random cookie (only its hash is
stored), so a sign-in started elsewhere can't be finished here (login CSRF). Each step is
single-use and short-lived. Accounts are matched by Google's account ID, never by email: an
email that matches an existing account only offers to link it, after that account's password.
"""

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.auth import (
    GoogleIntent,
    GooglePendingOut,
    GoogleSignupRequest,
    SignInMethodsOut,
)
from app.errors.exceptions import (
    GoogleFlowExpiredError,
    GoogleUnavailableError,
    InvalidCredentialsError,
    NotAuthenticatedError,
    PasswordRequiredError,
    WrongPasswordError,
)
from app.orm import auth_queries as queries
from app.orm.models import OAuthFlow, User, UserIdentity, utcnow
from app.services.auth import google
from app.services.auth.passwords import verify_password
from app.services.auth.service import (
    AuthResult,
    create_account,
    hash_token,
    new_session,
    register_attempt,
)
from app.services.google_calendar import connection as calendar_connection
from app.services.limits.service import take_google_start

PROVIDER = "google"
STARTED_FOR = timedelta(minutes=10)  # to choose an account at Google and come back
PENDING_FOR = timedelta(minutes=15)  # to type the password, or finish signing up
CONFIRMED_FOR = timedelta(minutes=5)  # to set a first password after confirming with Google
FRESH_LOGIN = timedelta(minutes=5)  # how recent Google's own sign-in must be, when it says

# Where the browser lands after Google, by intent. `?google_error=` carries a short code.
HOME: dict[str, str] = {
    "signin": "/login",
    "link": "/profile",
    "reauth": "/profile",
    "calendar": "/settings",
}
_SIGNED_IN_ONLY = ("link", "reauth", "calendar")


@dataclass(frozen=True)
class Outcome:
    """Where to send the browser, and the session to set when someone signed in."""

    redirect: str
    session_token: str | None = None


def _fail(intent: str, code: str) -> Outcome:
    return Outcome(f"{HOME.get(intent, '/login')}?google_error={code}")


async def start(
    db: AsyncSession, intent: GoogleIntent, user: User | None, binding: str | None
) -> tuple[str, str]:
    """Google's URL for this sign-in, and the browser's binding token (reused if it has one,
    so a person mid-way through a pending step keeps it)."""
    if not google.configured() or (intent == "calendar" and not calendar_connection.available()):
        raise GoogleUnavailableError
    if intent in _SIGNED_IN_ONLY and user is None:
        raise NotAuthenticatedError
    await take_google_start(db)
    now = utcnow()
    await queries.delete_expired_flows(db, now)
    binding = binding or secrets.token_urlsafe(32)
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)  # 86 characters, within PKCE's 43 to 128
    nonce = secrets.token_urlsafe(32)
    db.add(
        OAuthFlow(
            binding_hash=hash_token(binding),
            state_hash=hash_token(state),
            intent=intent,
            stage="started",
            user_id=user.id if user else None,
            code_verifier=verifier,
            nonce=nonce,
            expires_at=now + STARTED_FOR,
        )
    )
    await db.commit()
    if intent == "calendar":
        url = google.authorization_url(
            state, verifier, nonce, scopes=google.CALENDAR_SCOPES, offline=True
        )
    else:
        url = google.authorization_url(state, verifier, nonce, ask_auth_time=intent == "reauth")
    return url, binding


async def callback(
    db: AsyncSession,
    *,
    binding: str | None,
    state: str | None,
    code: str | None,
    error: str | None,
    user: User | None,
) -> Outcome:
    """Google's answer. Whatever happens, the started step is used up."""
    now = utcnow()
    flow = await queries.get_started_flow(db, hash_token(state), now) if state else None
    if (
        flow is None
        or not binding
        or not secrets.compare_digest(flow.binding_hash, hash_token(binding))
    ):
        return _fail("signin", "expired")
    intent, verifier, nonce, started_by = flow.intent, flow.code_verifier, flow.nonce, flow.user_id
    await db.delete(flow)
    await db.commit()
    if error or not code:
        return _fail(intent, "cancelled" if error == "access_denied" else "failed")
    if intent != "signin" and (user is None or user.id != started_by):
        return _fail(intent, "expired")  # signed out, or someone else, since it started
    try:
        grant = await google.exchange(code, verifier or "", nonce or "")
    except google.GoogleError:
        return _fail(intent, "failed")
    account = grant.account
    if not account.email_verified:
        return _fail(intent, "unverified")
    if intent == "signin":
        return await _sign_in(db, account, binding, now)
    assert user is not None
    if intent == "link":
        return await _link_signed_in(db, user, account)
    if intent == "calendar":
        code = await calendar_connection.connect(db, user, grant)
        return Outcome("/settings?google=calendar") if code is None else _fail(intent, code)
    return await _confirm(db, user, account, binding, now)


async def _sign_in(
    db: AsyncSession, account: google.GoogleAccount, binding: str, now: datetime
) -> Outcome:
    identity = await queries.get_identity(db, PROVIDER, account.subject)
    if identity:
        user = await db.get(User, identity.user_id)
        if user is None or user.deleted_at:
            return _fail("signin", "closed")
        identity.email = account.email
        identity.last_used_at = user.last_active_at = now
        token = new_session(db, user.id)
        await db.commit()
        return Outcome("/", token)
    existing = await queries.get_user_by_email(db, account.email)
    if existing and existing.deleted_at:
        return _fail("signin", "closed")
    db.add(
        OAuthFlow(
            binding_hash=hash_token(binding),
            intent="signin",
            stage="link" if existing else "signup",
            user_id=existing.id if existing else None,
            subject=account.subject,
            email=account.email,
            name=account.name,
            expires_at=now + PENDING_FOR,
        )
    )
    await db.commit()
    return Outcome("/login/google" if existing else "/signup/google")


async def _link_signed_in(db: AsyncSession, user: User, account: google.GoogleAccount) -> Outcome:
    taken = await queries.get_identity(db, PROVIDER, account.subject)
    if taken:
        return (
            Outcome("/profile?google=linked")
            if taken.user_id == user.id
            else _fail("link", "taken")
        )
    if await queries.get_user_identity(db, user.id, PROVIDER):
        return _fail("link", "already")
    db.add(
        UserIdentity(
            user_id=user.id, provider=PROVIDER, subject=account.subject, email=account.email
        )
    )
    await db.commit()
    return Outcome("/profile?google=linked")


async def _confirm(
    db: AsyncSession, user: User, account: google.GoogleAccount, binding: str, now: datetime
) -> Outcome:
    identity = await queries.get_user_identity(db, user.id, PROVIDER)
    if identity is None or identity.subject != account.subject:
        return _fail("reauth", "mismatch")
    if account.auth_time and now - account.auth_time > FRESH_LOGIN:
        return _fail("reauth", "stale")
    db.add(
        OAuthFlow(
            binding_hash=hash_token(binding),
            intent="reauth",
            stage="confirmed",
            user_id=user.id,
            expires_at=now + CONFIRMED_FOR,
        )
    )
    await db.commit()
    return Outcome("/profile?google=confirmed")


async def _pending_flow(db: AsyncSession, binding: str | None, stage: str) -> OAuthFlow:
    flow = await queries.get_flow(db, hash_token(binding), (stage,), utcnow()) if binding else None
    if flow is None:
        raise GoogleFlowExpiredError
    return flow


async def pending(db: AsyncSession, binding: str | None) -> GooglePendingOut:
    flow = None
    if binding:
        flow = await queries.get_flow(db, hash_token(binding), ("link", "signup"), utcnow())
    if flow is None or flow.email is None:
        raise GoogleFlowExpiredError
    return GooglePendingOut.model_validate(
        {"kind": flow.stage, "email": flow.email, "name": flow.name}
    )


async def link_with_password(db: AsyncSession, binding: str | None, password: str) -> AuthResult:
    """Prove the existing account is yours with its password, then link Google to it. Wrong
    guesses count towards the same lockout as the login form."""
    flow = await _pending_flow(db, binding, "link")
    user = await db.get(User, flow.user_id) if flow.user_id else None
    if user is None or user.deleted_at or flow.subject is None or flow.email is None:
        raise GoogleFlowExpiredError
    await register_attempt(db, user.email)
    if not await verify_password(password, user.password_hash):
        raise InvalidCredentialsError
    await queries.delete_login_attempts(db, user.email)
    subject, email = flow.subject, flow.email
    await db.delete(flow)
    if await queries.get_identity(db, PROVIDER, subject) or await queries.get_user_identity(
        db, user.id, PROVIDER
    ):
        await db.commit()
        raise GoogleFlowExpiredError  # linked some other way meanwhile
    db.add(UserIdentity(user_id=user.id, provider=PROVIDER, subject=subject, email=email))
    user.last_active_at = utcnow()
    token = new_session(db, user.id)
    settings = await queries.get_settings_row(db, user.id)
    await db.commit()
    return AuthResult(user, settings, token)


async def finish_signup(
    db: AsyncSession, binding: str | None, data: GoogleSignupRequest
) -> AuthResult:
    """A new account for the Google account of this flow. It has no password."""
    flow = await _pending_flow(db, binding, "signup")
    if flow.subject is None or flow.email is None:
        raise GoogleFlowExpiredError
    if await queries.get_identity(db, PROVIDER, flow.subject):
        await db.delete(flow)
        await db.commit()
        raise GoogleFlowExpiredError  # this Google account already has an account
    subject, email = flow.subject, flow.email
    user, settings = await create_account(
        db,
        email=email,
        password_hash=None,
        display_name=data.display_name,
        country=data.country,
        timezone=data.timezone,
    )
    await db.delete(flow)
    db.add(UserIdentity(user_id=user.id, provider=PROVIDER, subject=subject, email=email))
    token = new_session(db, user.id)
    await db.commit()
    return AuthResult(user, settings, token)


async def take_confirmation(db: AsyncSession, binding: str | None, user: User) -> bool:
    """Use up this browser's fresh Google confirmation for this user, if it has one."""
    if not binding:
        return False
    flow = await queries.get_flow(db, hash_token(binding), ("confirmed",), utcnow())
    if flow is None or flow.user_id != user.id:
        return False
    await db.delete(flow)
    return True


async def unlink(db: AsyncSession, user: User, password: str) -> None:
    """Remove Google sign-in. Needs the password, which also stays as the way to sign in."""
    if user.password_hash is None:
        raise PasswordRequiredError
    if not await verify_password(password, user.password_hash):
        raise WrongPasswordError
    identity = await queries.get_user_identity(db, user.id, PROVIDER)
    if identity:
        await db.delete(identity)
    await db.commit()


async def methods(db: AsyncSession, user: User) -> SignInMethodsOut:
    identity = await queries.get_user_identity(db, user.id, PROVIDER)
    return SignInMethodsOut(
        password=user.password_hash is not None,
        google_email=identity.email if identity else None,
        google_available=google.configured(),
    )
