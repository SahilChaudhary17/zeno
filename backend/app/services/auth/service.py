import hashlib
import secrets
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.countries import COUNTRIES
from app.configs.demo import DEMO_EMAIL
from app.configs.settings import get_settings
from app.custom_types.auth import LoginRequest, SignupRequest
from app.errors.exceptions import (
    DemoAccountError,
    EmailTakenError,
    InvalidCredentialsError,
    TooManyAttemptsError,
)
from app.orm import auth_queries as queries
from app.orm.models import LoginAttempt, User, UserSession, UserSettings, utcnow
from app.services.auth.passwords import hash_password, verify_password
from app.services.companion import sessions as companion_sessions
from app.services.limits import service as limits

LOGIN_WINDOW = timedelta(minutes=15)


@dataclass
class AuthResult:
    user: User
    settings: UserSettings
    token: str


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _new_session(db: AsyncSession, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = utcnow() + timedelta(days=get_settings().session_ttl_days)
    db.add(UserSession(token_hash=_token_hash(token), user_id=user_id, expires_at=expires_at))
    return token


NEW_COUNTRY, NEW_TIMEZONE = "IN", "Asia/Kolkata"  # until onboarding asks


async def signup(db: AsyncSession, data: SignupRequest) -> AuthResult:
    if await queries.get_user_by_email(db, data.email):
        raise EmailTakenError
    await limits.take_signup(db)
    country_code = data.country or NEW_COUNTRY
    country = COUNTRIES[country_code]
    user = User(
        email=data.email,
        password_hash=await hash_password(data.password),
        display_name=data.display_name or data.email.split("@")[0][:80],
        country=country_code,
        timezone=data.timezone or NEW_TIMEZONE,
        locale=country.locale,
        currency=country.currency,
        terms_accepted_at=utcnow(),
        telemetry_consent=data.analytics_consent,
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError as exc:  # two signups raced for the same email
        await db.rollback()
        raise EmailTakenError from exc
    settings = UserSettings(user_id=user.id)
    db.add(settings)
    token = _new_session(db, user.id)
    await db.commit()
    return AuthResult(user, settings, token)


async def _register_attempt(db: AsyncSession, email: str) -> None:
    """Count this attempt before checking the password, so parallel guesses can't skip it."""
    now = utcnow()
    since = now - LOGIN_WINDOW
    await queries.delete_login_attempts(db, email, before=since)
    await db.commit()
    attempt = LoginAttempt(email=email, created_at=now)
    db.add(attempt)
    await db.commit()
    if await queries.count_login_attempts(db, email, since) > get_settings().login_max_attempts:
        await db.delete(attempt)  # refused attempts don't extend the lockout
        await db.commit()
        raise TooManyAttemptsError


async def login(db: AsyncSession, data: LoginRequest) -> AuthResult:
    # The demo password is public, so a lockout would only shut the demo to everyone else.
    if data.email != DEMO_EMAIL:
        await _register_attempt(db, data.email)
    user = await queries.get_user_by_email(db, data.email)
    valid = await verify_password(data.password, user.password_hash if user else None)
    if user is None or not valid or user.deleted_at:
        raise InvalidCredentialsError
    await queries.delete_login_attempts(db, data.email)
    user.last_active_at = utcnow()
    token = _new_session(db, user.id)
    settings = await queries.get_settings_row(db, user.id)
    await db.commit()
    return AuthResult(user, settings, token)


async def get_user_for_token(db: AsyncSession, token: str) -> User | None:
    now = utcnow()
    user = await queries.get_user_for_token(db, _token_hash(token), now)
    if user and user.last_active_at.date() != now.date():
        user.last_active_at = now
        await db.commit()
    return user


async def get_user_settings(db: AsyncSession, user: User) -> UserSettings:
    return await queries.get_settings_row(db, user.id)


async def logout(db: AsyncSession, token: str) -> None:
    user = await queries.get_user_for_token(db, _token_hash(token), utcnow())
    if user and not user.demo:  # on the demo, other visitors' conversations carry on
        await companion_sessions.end_for_token(db, _token_hash(token))
    await queries.revoke_session(db, _token_hash(token), utcnow())
    await db.commit()


async def revoke_other_sessions(db: AsyncSession, user: User, keep_token: str) -> None:
    """Sign out everywhere but here. The caller commits."""
    await companion_sessions.end_all(db, user.id)
    await queries.revoke_user_sessions(db, user.id, utcnow(), keep=_token_hash(keep_token))


async def logout_all(db: AsyncSession, user: User) -> None:
    if user.demo:  # it would sign other visitors out
        raise DemoAccountError
    await companion_sessions.end_all(db, user.id)
    await queries.revoke_user_sessions(db, user.id, utcnow())
    await db.commit()
