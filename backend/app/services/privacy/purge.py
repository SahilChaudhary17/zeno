"""Permanent erasure of accounts that were deleted more than PURGE_AFTER ago."""

from datetime import timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.base import Base
from app.orm.models import LoginAttempt, SarvamUsage, User, utcnow
from app.services.telemetry import service as telemetry

PURGE_AFTER = timedelta(days=90)


async def purge_deleted_accounts(db: AsyncSession) -> int:
    """Erase every row of each due account. Usage counts stay, no longer tied to anyone."""
    due = (
        await db.execute(
            select(User.id, User.email).where(User.deleted_at <= utcnow() - PURGE_AFTER)
        )
    ).all()
    owned = [
        table
        for table in reversed(Base.metadata.sorted_tables)  # children before parents
        if "user_id" in table.c and table.name != SarvamUsage.__tablename__
    ]
    for user_id, email in due:
        for table in owned:
            await db.execute(delete(table).where(table.c.user_id == user_id))
        await db.execute(
            update(SarvamUsage).where(SarvamUsage.user_id == user_id).values(user_id=None)
        )
        await db.execute(delete(LoginAttempt).where(LoginAttempt.email == email))
        await telemetry.forget(db, user_id)
        await db.execute(delete(User).where(User.id == user_id))
        await db.commit()  # one account at a time, so a failure doesn't hold up the rest
    await telemetry.expire(db)
    return len(due)
