from typing import Any

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.base import Base


async def insert_if_missing(db: AsyncSession, model: type[Base], **values: Any) -> None:
    """Add the row unless a parallel request already has. No error, so nothing to roll back."""
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    await db.execute(insert(model).values(**values).on_conflict_do_nothing())
