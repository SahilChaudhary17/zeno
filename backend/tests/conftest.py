import io
import os
import wave
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.configs.settings import get_settings
from app.main import app
from app.orm.base import Base
from app.orm.session import get_session
from app.orm.url import engine_args
from app.services.auth import google

Sessions = async_sessionmaker[AsyncSession]


def wav(seconds: float) -> bytes:
    """A real, silent recording of this length."""
    out = io.BytesIO()
    with wave.open(out, "wb") as clip:
        clip.setparams((1, 2, 8000, 0, "NONE", "none"))
        clip.writeframes(bytes(2 * round(8000 * seconds)))
    return out.getvalue()


@pytest.fixture(autouse=True)
def mock_sarvam(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests never call Sarvam, whatever the local `.env` says."""
    monkeypatch.setattr(get_settings(), "sarvam_mock", True)


@pytest.fixture(autouse=True)
def no_real_google(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests never use the local `.env`'s Google keys or reach Google: `fake_google` stands in."""
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", None)
    monkeypatch.setattr(settings, "google_client_secret", None)

    def refuse(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"a test tried to reach {request.url.host}")

    monkeypatch.setattr(
        google, "_http", lambda: httpx.AsyncClient(transport=httpx.MockTransport(refuse))
    )


@pytest.fixture
async def db(tmp_path: Path) -> AsyncIterator[Sessions]:
    """A fresh schema per test. SQLite by default; set TEST_DATABASE_URL to use Postgres."""
    url = os.environ.get("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    if url.startswith("postgres") and not str(make_url(url).database).endswith("_test"):
        raise RuntimeError("TEST_DATABASE_URL is wiped by tests: its name must end with _test")
    parsed, connect_args = engine_args(url)
    engine = create_async_engine(parsed, connect_args=connect_args, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def client(db: Sessions) -> AsyncIterator[AsyncClient]:
    async def override() -> AsyncIterator[AsyncSession]:
        async with db() as session:
            yield session

    app.dependency_overrides[get_session] = override
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="https://test",  # the session cookie is Secure
        headers={"X-Zeno-CSRF": "1"},
    ) as test_client:
        yield test_client
    app.dependency_overrides.clear()
