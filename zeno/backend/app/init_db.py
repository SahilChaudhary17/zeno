import asyncio
from urllib.parse import urlsplit

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.configs.settings import get_settings


async def ensure_database() -> None:
    """Create the application database if it does not exist (dev convenience)."""
    url = get_settings().database_url
    name = urlsplit(url).path.lstrip("/")
    if not name.isidentifier():
        raise ValueError(f"Unsafe database name: {name!r}")
    server_url = url.rsplit("/", 1)[0] + "/"
    engine = create_async_engine(server_url)
    async with engine.connect() as conn:
        await conn.execute(
            text(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
        )
        await conn.commit()
    await engine.dispose()
    print(f"Database '{name}' ready")


if __name__ == "__main__":
    asyncio.run(ensure_database())
