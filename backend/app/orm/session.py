import os
from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.configs.settings import get_settings
from app.orm.url import engine_args

url, connect_args = engine_args(get_settings().database_url)
# A serverless instance is frozen between requests, so it keeps no connections of its own:
# the database's pooler does that.
pooling: dict[str, Any] = (
    {"poolclass": NullPool} if os.environ.get("VERCEL") else {"pool_pre_ping": True}
)
engine = create_async_engine(url, connect_args=connect_args, **pooling)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
