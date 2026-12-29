from conftest import Sessions
from httpx import AsyncClient
from sqlalchemy import select
from test_auth import SIGNUP, login, signup

from app.create_admin import create_admin
from app.custom_types.auth import SignupRequest
from app.orm.models import User


async def test_creates_an_admin_who_can_log_in(client: AsyncClient, db: Sessions) -> None:
    async with db() as session:
        assert "created" in await create_admin(session, SignupRequest(**SIGNUP))

    res = await login(client)
    assert res.status_code == 200
    assert res.json()["user"]["role"] == "admin"


async def test_promotes_an_existing_account_without_changing_its_password(
    client: AsyncClient, db: Sessions
) -> None:
    await signup(client)
    async with db() as session:
        data = SignupRequest(**SIGNUP | {"password": "Another-password1"})
        assert "promoted" in await create_admin(session, data)
        assert (await session.scalars(select(User.role))).all() == ["admin"]

    assert (await login(client)).status_code == 200
    assert (await client.get("/api/v1/me")).json()["user"]["role"] == "admin"
