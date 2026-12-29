import hashlib
import secrets
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.countries import COUNTRIES
from app.configs.settings import get_settings
from app.custom_types.auth import LoginRequest, SignupRequest
from app.errors.exceptions import EmailTakenError, InvalidCredentialsError, TooManyAttemptsError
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


def hash_token(token: str) -> str:
    """How a secret token is stored: only its SHA-256."""
    return hashlib.sha256(token.encode()).hexdigest()


def new_session(db: AsyncSession, user_id: int) -> str:
    """A signed-in session for this user. The caller commits."""
    token = secrets.token_urlsafe(32)
    expires_at = utcnow() + timedelta(days=get_settings().session_ttl_days)
    db.add(UserSession(token_hash=hash_token(token), user_id=user_id, expires_at=expires_at))
    return token


async def create_account(
    db: AsyncSession,
    *,
    email: str,
    password_hash: str | None,
    display_name: str,
    country: str,
    timezone: str,
) -> tuple[User, UserSettings]:
    """A new account with its settings, flushed but not committed. The caller has checked the
    Terms and age, and adds a session."""
    if await queries.get_user_by_email(db, email):
        raise EmailTakenError
    await limits.take_signup(db)
    region = COUNTRIES[country]
    user = User(
        email=email,
        password_hash=password_hash,
        display_name=display_name,
        country=country,
        timezone=timezone,
        locale=region.locale,
        currency=region.currency,
        terms_accepted_at=utcnow(),
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError as exc:  # two signups raced for the same email
        await db.rollback()
        raise EmailTakenError from exc
    settings = UserSettings(user_id=user.id)
    db.add(settings)
    return user, settings


async def signup(db: AsyncSession, data: SignupRequest) -> AuthResult:
    if await queries.get_user_by_email(db, data.email):
        raise EmailTakenError  # before hashing, which is slow on purpose
    user, settings = await create_account(
        db,
        email=data.email,
        password_hash=await hash_password(data.password),
        display_name=data.display_name,
        country=data.country,
        timezone=data.timezone,
    )
    token = new_session(db, user.id)
    await db.commit()
    return AuthResult(user, settings, token)


async def register_attempt(db: AsyncSession, email: str) -> None:
    """Count a password guess before checking it, so parallel guesses can't skip it; refuse it
    while this email is locked out."""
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
    await register_attempt(db, data.email)
    user = await queries.get_user_by_email(db, data.email)
    valid = await verify_password(data.password, user.password_hash if user else None)
    if user is None or not valid or user.deleted_at:
        raise InvalidCredentialsError
    await queries.delete_login_attempts(db, data.email)
    user.last_active_at = utcnow()
    token = new_session(db, user.id)
    settings = await queries.get_settings_row(db, user.id)
    await db.commit()
    return AuthResult(user, settings, token)


async def get_user_for_token(db: AsyncSession, token: str) -> User | None:
    now = utcnow()
    user = await queries.get_user_for_token(db, hash_token(token), now)
    if user and user.last_active_at.date() != now.date():
        user.last_active_at = now
        await db.commit()
    return user


async def get_user_settings(db: AsyncSession, user: User) -> UserSettings:
    return await queries.get_settings_row(db, user.id)


async def logout(db: AsyncSession, token: str) -> None:
    await companion_sessions.end_for_token(db, hash_token(token))
    await queries.revoke_session(db, hash_token(token), utcnow())
    await db.commit()


async def revoke_other_sessions(db: AsyncSession, user: User, keep_token: str) -> None:
    """Sign out everywhere but here. The caller commits."""
    await companion_sessions.end_all(db, user.id)
    await queries.revoke_user_sessions(db, user.id, utcnow(), keep=hash_token(keep_token))


async def logout_all(db: AsyncSession, user: User) -> None:
    await companion_sessions.end_all(db, user.id)
    await queries.revoke_user_sessions(db, user.id, utcnow())
    await db.commit()
