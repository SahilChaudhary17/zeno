from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import (
    LoginAttempt,
    OAuthFlow,
    User,
    UserIdentity,
    UserSession,
    UserSettings,
)


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    return await db.scalar(select(User).where(User.email == email))


async def get_settings_row(db: AsyncSession, user_id: int) -> UserSettings:
    return (await db.scalars(select(UserSettings).where(UserSettings.user_id == user_id))).one()


async def get_user_for_token(db: AsyncSession, token_hash: str, now: datetime) -> User | None:
    return await db.scalar(
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
            User.deleted_at.is_(None),
        )
    )


async def revoke_session(db: AsyncSession, token_hash: str, now: datetime) -> None:
    await db.execute(
        update(UserSession)
        .where(UserSession.token_hash == token_hash, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )


async def revoke_user_sessions(
    db: AsyncSession, user_id: int, now: datetime, *, keep: str | None = None
) -> None:
    query = update(UserSession).where(
        UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
    )
    if keep is not None:
        query = query.where(UserSession.token_hash != keep)
    await db.execute(query.values(revoked_at=now))


async def count_login_attempts(db: AsyncSession, email: str, since: datetime) -> int:
    count = await db.scalar(
        select(func.count())
        .select_from(LoginAttempt)
        .where(LoginAttempt.email == email, LoginAttempt.created_at >= since)
    )
    return count or 0


async def delete_login_attempts(
    db: AsyncSession, email: str, before: datetime | None = None
) -> None:
    query = delete(LoginAttempt).where(LoginAttempt.email == email)
    if before is not None:
        query = query.where(LoginAttempt.created_at < before)
    await db.execute(query)


async def get_identity(db: AsyncSession, provider: str, subject: str) -> UserIdentity | None:
    query = select(UserIdentity).where(
        UserIdentity.provider == provider, UserIdentity.subject == subject
    )
    return await db.scalar(query)


async def get_user_identity(db: AsyncSession, user_id: int, provider: str) -> UserIdentity | None:
    query = select(UserIdentity).where(
        UserIdentity.user_id == user_id, UserIdentity.provider == provider
    )
    return await db.scalar(query)


async def delete_expired_flows(db: AsyncSession, now: datetime) -> None:
    await db.execute(delete(OAuthFlow).where(OAuthFlow.expires_at <= now))


async def get_started_flow(db: AsyncSession, state_hash: str, now: datetime) -> OAuthFlow | None:
    query = select(OAuthFlow).where(
        OAuthFlow.state_hash == state_hash,
        OAuthFlow.stage == "started",
        OAuthFlow.expires_at > now,
    )
    return await db.scalar(query)


async def get_flow(
    db: AsyncSession, binding_hash: str, stages: tuple[str, ...], now: datetime
) -> OAuthFlow | None:
    """The newest live flow of this browser at one of `stages`."""
    query = (
        select(OAuthFlow)
        .where(
            OAuthFlow.binding_hash == binding_hash,
            OAuthFlow.stage.in_(stages),
            OAuthFlow.expires_at > now,
        )
        .order_by(OAuthFlow.id.desc())
        .limit(1)
    )
    return await db.scalar(query)
