from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import LoginAttempt, User, UserSession, UserSettings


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
