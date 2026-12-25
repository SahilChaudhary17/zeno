"""Create an admin account, or promote an existing one: `python -m app.create_admin EMAIL`.

The password is read from ADMIN_PASSWORD or prompted for, so it never lands in the repo
or in shell history. An existing account keeps its password.
"""

import argparse
import asyncio
import os
from getpass import getpass

from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.auth import SignupRequest
from app.orm import auth_queries as queries
from app.orm.session import SessionLocal, engine
from app.services.auth import service


async def create_admin(db: AsyncSession, data: SignupRequest) -> str:
    user = await queries.get_user_by_email(db, data.email)
    outcome = "promoted to admin (password unchanged)"
    if user is None:
        user = (await service.signup(db, data)).user
        outcome = "created"
    user.role = "admin"
    await service.logout_all(db, user)  # commits, and drops the session signup opened
    return f"Admin {data.email} {outcome}"


async def _run(data: SignupRequest) -> None:
    async with SessionLocal() as db:
        print(await create_admin(db, data))
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an admin account.")
    parser.add_argument("email")
    parser.add_argument("--name", default="Admin")
    parser.add_argument("--country", default="IN")
    parser.add_argument("--timezone", default="Asia/Kolkata")
    args = parser.parse_args()
    data = SignupRequest(
        email=args.email,
        password=os.environ.get("ADMIN_PASSWORD") or getpass("Admin password (8+ characters): "),
        display_name=args.name,
        country=args.country,
        timezone=args.timezone,
        accept_terms=True,
        age_confirmed=True,
    )
    asyncio.run(_run(data))


if __name__ == "__main__":
    main()
